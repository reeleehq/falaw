"""A tool called again over MCP with the same arguments is not paid for again.

The server's instructions promise it, so each tool that spends is held to it here.
"""

from __future__ import annotations

import inspect
import itertools
import threading
import typing
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import replace
from types import SimpleNamespace

import pytest

import falaw
from falaw.bridges.mcp import FREE_TAG, register_tools
from falaw.registry import list_tools

SPENDING = [t for t in list_tools() if FREE_TAG not in t.tags]


class _Server:
    """Stands in for a ``FastMCP``: keeps the functions it is given."""

    def __init__(self):
        self.tools = {}

    def tool(self, fn, *, name, description, tags):
        self.tools[name] = fn


@pytest.fixture
def tools():
    server = _Server()
    register_tools(server)
    return server.tools


@pytest.fixture
def paid(monkeypatch):
    """The calls that reach fal; each is answered with another link."""
    import fal_client

    calls = []
    count = itertools.count()

    def subscribe(application, *, arguments, **_):
        calls.append(application)
        url = f"https://v3.fal.media/files/{next(count)}"
        image, video, audio = ({"url": url + ext} for ext in (".png", ".mp4", ".mp3"))
        return {"images": [image], "image": image, "video": video, "audio": audio}

    monkeypatch.setattr(fal_client, "subscribe", subscribe)
    return calls


IMAGE, AUDIO, VIDEO = (f"https://example.org/a.{e}" for e in ("png", "mp3", "mp4"))
CALLS = {
    "generate_image": dict(prompt="a fox"),
    "edit_image": dict(image_url=IMAGE, prompt="at night"),
    "generate_image_with_refs": dict(prompt="a fox", reference_image_urls=[IMAGE]),
    "upscale_image": dict(image_url=IMAGE),
    "remove_background": dict(image_url=IMAGE),
    "text_to_video": dict(prompt="a fox runs"),
    "image_to_video": dict(image_url=IMAGE, prompt="it runs"),
    "text_to_speech": dict(text="hello"),
    "generate_audio": dict(prompt="rain", kind="ambient"),
    "animate_face": dict(image_url=IMAGE, audio_url=AUDIO),
    "lipsync": dict(video_url=VIDEO, audio_url=AUDIO),
    "talking_avatar_from_text": dict(image_url=IMAGE, text="hello"),
    "voice_clone": dict(text="hello", reference_audio_url=AUDIO),
    "generate_image_with_control": dict(
        prompt="a fox", control=[{"mode": "depth", "image": IMAGE}]
    ),
    "composite_character_in_environment": dict(
        character_image_url=IMAGE, environment_image_url=IMAGE, prompt="a fox"
    ),
}
#: These went through the cache before (LLM calls, preproduction), or make no call.
CACHED_BEFORE = {
    "llm_complete",
    "parse_screenplay",
    "apply_note_to_beat",
    "apply_note_to_scene",
    "cast_character",
    "cast_voice",
    "establish_environment",
    "storyboard_shot",
}


def test_every_tool_that_spends_is_held_to_the_promise():
    direct = {
        t.name for t in SPENDING if "force" not in inspect.signature(t.func).parameters
    }
    assert direct == set(CALLS) | CACHED_BEFORE


@pytest.mark.parametrize("name", CALLS)
def test_a_repeat_is_free_and_refresh_pays_for_another_take(tools, paid, name):
    tool, arguments = tools[name], CALLS[name]
    first = tool(**arguments)
    calls = len(paid)
    assert calls and tool(**arguments) == first and len(paid) == calls
    another = tool(**arguments, refresh=True)
    assert another != first and len(paid) == 2 * calls
    assert tool(**arguments) == another and len(paid) == 2 * calls


def test_a_change_is_a_new_paid_call(tools, paid):
    tools["generate_image"](prompt="a fox")
    tools["generate_image"](prompt="a fox", quality="high")
    assert len(paid) == 2


def test_refresh_reaches_a_tool_that_always_used_the_cache(tools, paid):
    character = {"name": "Ann", "description": "tall"}
    for refresh, expected in ((False, 1), (False, 1), (True, 2), (False, 2)):
        with falaw.using_call_cache(refresh=refresh):
            falaw.cached_call_fal("fal-ai/flux/dev", character)
        assert len(paid) == expected


def test_a_failed_call_is_not_remembered(tools, paid, monkeypatch):
    import fal_client

    answer = fal_client.subscribe

    def fail(*args, **kwargs):
        raise RuntimeError("down")

    monkeypatch.setattr(fal_client, "subscribe", fail)
    with pytest.raises(Exception, match="down"):
        tools["generate_image"](prompt="a fox")
    monkeypatch.setattr(fal_client, "subscribe", answer)
    tools["generate_image"](prompt="a fox")
    assert len(paid) == 1


def test_a_python_caller_still_gets_another_take(tools, paid):
    tools["generate_image"](prompt="a fox")
    falaw.generate_image("a fox")
    falaw.generate_image("a fox")
    assert len(paid) == 3


def test_a_repeat_while_the_first_call_runs_waits_for_it(tools, paid, monkeypatch):
    import fal_client

    answer = fal_client.subscribe
    started, go_on = threading.Event(), threading.Event()

    def slow(*args, **kwargs):
        started.set()
        assert go_on.wait(10)
        return answer(*args, **kwargs)

    monkeypatch.setattr(fal_client, "subscribe", slow)
    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(tools["text_to_video"], prompt="a fox")
        assert started.wait(10)
        second = pool.submit(tools["text_to_video"], prompt="a fox")
        go_on.set()
        assert first.result(10) == second.result(10)
    assert len(paid) == 1


@pytest.fixture
def slow_first(monkeypatch, paid):
    """``(started, go_on)``: the first call waits for ``go_on``, the others do not."""
    import fal_client

    answer = fal_client.subscribe
    started, go_on = threading.Event(), threading.Event()

    def subscribe(*args, **kwargs):
        reply = answer(*args, **kwargs)
        if len(paid) == 1:
            started.set()
            assert go_on.wait(10)
        return reply

    monkeypatch.setattr(fal_client, "subscribe", subscribe)
    return started, go_on


def test_a_repeat_waits_for_a_refresh_that_runs(tools, paid, slow_first):
    started, go_on = slow_first
    tool = tools["text_to_video"]
    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(tool, prompt="a fox", refresh=True)
        assert started.wait(10)
        second = pool.submit(tool, prompt="a fox")
        go_on.set()
        assert first.result(10) == second.result(10)
    assert len(paid) == 1


def test_a_refresh_is_not_overwritten_by_the_call_it_replaces(tools, paid, slow_first):
    started, go_on = slow_first
    tool = tools["text_to_video"]
    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(tool, prompt="a fox")
        assert started.wait(10)
        second = pool.submit(tool, prompt="a fox", refresh=True)
        go_on.set()
        assert first.result(10) != second.result(10)
        assert tool(prompt="a fox") == second.result(10)
    assert len(paid) == 2


def test_each_account_has_its_own_results(tools, paid, monkeypatch):
    import fal_client

    subscribe = fal_client.subscribe
    monkeypatch.setattr(
        fal_client,
        "SyncClient",
        lambda key: SimpleNamespace(subscribe=subscribe),
        raising=False,
    )
    seen = []
    for key in ("AAA", "BBB", "AAA", "BBB"):
        with falaw.using_fal_credentials(key):
            seen.append(tools["text_to_video"](prompt="a fox"))
    assert len(paid) == 2
    assert seen[0] == seen[2] != seen[1] == seen[3]


def test_a_subscriber_may_make_the_same_call_on_a_hit(paid):
    def again(event):
        if event.kind == "cache_hit":
            falaw.cached_call_fal("fal-ai/x", {})

    falaw.cached_call_fal("fal-ai/x", {})
    falaw.cached_call_fal("fal-ai/x", {}, on_event=again)
    assert len(paid) == 1


def test_outside_the_context_an_error_is_remembered_as_before(paid, monkeypatch):
    import fal_client

    answers = [{"output": "", "error": "boom"}]
    monkeypatch.setattr(fal_client, "subscribe", lambda *a, **k: answers.pop(0))
    for _ in range(2):
        assert falaw.cached_call_fal("fal-ai/x", {})["error"] == "boom"


def test_an_answer_with_an_error_is_not_remembered(tools, monkeypatch):
    import fal_client

    video = {"url": "https://v3.fal.media/files/a.mp4"}
    failed = {"video": None, "error": "boom", "seed": 42}
    answers = [failed, {"video": video}]
    monkeypatch.setattr(fal_client, "subscribe", lambda *a, **k: answers.pop(0))
    assert not tools["text_to_video"](prompt="a fox")["assets"]
    assert tools["text_to_video"](prompt="a fox")["assets"]


def test_the_context_keeps_the_options_of_the_call(monkeypatch):
    import fal_client

    keys = []

    class Client:
        def __init__(self, key):
            keys.append(key)

        def subscribe(self, application, **_):
            raise RuntimeError("down")

    monkeypatch.setattr(fal_client, "SyncClient", Client, raising=False)
    noted = len(falaw.journal.recent(1000))
    with falaw.using_call_cache(), pytest.raises(Exception, match="down"):
        falaw.call_fal("fal-ai/x", {}, api_key="theirs", journal_errors=False)
    assert keys == ["theirs"]
    lines = []

    def subscribe(application, *, with_logs, on_queue_update, **_):
        lines.append((with_logs, on_queue_update is not None))
        return {}

    monkeypatch.setattr(fal_client, "subscribe", subscribe)
    with falaw.using_call_cache():
        falaw.call_fal("fal-ai/x", {}, with_logs=False)
    assert lines == [(False, True)]
    assert len(falaw.journal.recent(1000)) == noted


def test_a_plan_that_keeps_off_the_cache_does_so_in_the_context(paid):
    plan = falaw.Plan(calls=(falaw.plan_generate_image("a fox"),))
    with falaw.using_call_cache():
        for _ in range(2):
            falaw.execute_plan(plan, use_cache=False, fetch_bytes=False)
    assert len(paid) == 2


def test_a_tool_keeps_a_switch_of_its_own():
    def with_refresh(prompt: str, *, refresh: bool = False):
        return refresh

    def with_any(prompt: str, **more):
        return more

    server = _Server()
    for func in (with_refresh, with_any):
        spec = replace(SPENDING[0], name=func.__name__, func=func)
        register_tools(server, tools=[spec])
    assert server.tools["with_refresh"]("x", refresh=True) is True
    assert server.tools["with_any"]("x", refresh=True, seed=1) == {"seed": 1}
    parameters = inspect.signature(server.tools["with_any"]).parameters
    assert list(parameters) == ["prompt", "refresh", "more"]


def test_every_tool_that_spends_offers_a_way_to_pay_again(tools):
    for spec in list_tools():
        tool = tools[spec.name]
        parameters = inspect.signature(tool).parameters
        own = inspect.signature(spec.func).parameters
        added = [name for name in parameters if name not in own]
        if spec in SPENDING:
            assert added == ([] if "force" in own else ["refresh"]), spec.name
            assert typing.get_type_hints(tool).get("refresh", bool) is bool
        else:
            assert added == [], spec.name


def test_the_served_schema_has_the_switch():
    pytest.importorskip("fastmcp")
    import asyncio

    server = falaw.bridges.mcp.build_mcp_server()
    served = {t.name: t for t in asyncio.run(server.list_tools())}
    switch = served["generate_image"].parameters["properties"]["refresh"]
    assert switch["type"] == "boolean" and switch["default"] is False
    assert "new paid call" in switch["description"]
    assert "refresh" not in served["render_scene"].parameters["properties"]


@pytest.mark.parametrize("kind", ["queued", "done", "error"])
def test_outside_the_context_a_subscriber_may_make_the_same_call(
    monkeypatch, fresh_locks, kind
):
    import fal_client

    tries = []

    def subscribe(application, *, arguments, on_queue_update=None, **_):
        tries.append(application)
        if kind == "error" and len(tries) == 1:
            raise RuntimeError("down")
        return {"output": "x"}

    monkeypatch.setattr(fal_client, "subscribe", subscribe)
    again = []

    def once_more(event):
        if event.kind == kind and not again:
            again.append(event)
            falaw.cached_call_fal("fal-ai/x", {}, on_event=once_more)

    def run():
        try:
            falaw.cached_call_fal("fal-ai/x", {}, on_event=once_more)
        except Exception:
            assert kind == "error"

    assert _ends(run)


def test_outside_the_context_two_calls_at_once_pay_twice_as_before(paid, monkeypatch):
    import fal_client

    answer, both = fal_client.subscribe, threading.Barrier(2, timeout=10)

    def subscribe(*args, **kwargs):
        both.wait()
        return answer(*args, **kwargs)

    monkeypatch.setattr(fal_client, "subscribe", subscribe)
    with ThreadPoolExecutor(2) as pool:
        calls = [pool.submit(falaw.cached_call_fal, "fal-ai/x", {}) for _ in range(2)]
        assert calls[0].result(10) != calls[1].result(10)
    assert len(paid) == 2


@pytest.mark.parametrize(
    "answer, is_result",
    [
        ({"images": ["https://x.test/a.png"]}, True),
        ({"image": "https://x.test/a.png"}, True),
        ({"response": "hi"}, True),
        ({"choices": [{"message": {"content": "hi"}}]}, True),
        ({"images": [], "seed": 42, "prompt": "a fox"}, False),
        ({"detail": [{"url": "https://x.test/help"}], "text": ""}, False),
        ({"error_url": "https://x.test/help"}, False),
        ({"output": {"video": None}, "text": "  "}, False),
        ({"video": None, "image_url": "https://x.test/in.png", "text": "hi"}, False),
        ({"detailed_image": {"url": "https://x.test/a.png"}}, True),
    ],
)
def test_what_counts_as_a_result_beside_an_error(answer, is_result):
    from falaw.cache import _is_only_an_error

    arguments = {"prompt": "a fox"}
    if "image_url" in answer:  # given back
        arguments = {"image_url": answer["image_url"], "text": answer["text"]}
    assert _is_only_an_error({**answer, "error": "late"}, arguments) is not is_result


def test_a_key_given_to_the_call_has_its_own_results(paid, monkeypatch):
    import fal_client

    subscribe = fal_client.subscribe
    monkeypatch.setattr(
        fal_client,
        "SyncClient",
        lambda key: SimpleNamespace(subscribe=subscribe),
        raising=False,
    )
    with falaw.using_call_cache():
        seen = [
            falaw.call_fal("fal-ai/x", {}, api_key=key) for key in ("A", "B", "A", "B")
        ]
    assert len(paid) == 2 and seen[0] == seen[2] != seen[1] == seen[3]


@pytest.mark.parametrize("switch", ["force", "refresh"])
def test_a_switch_of_its_own_reaches_the_direct_verbs(paid, switch):
    def with_force(prompt: str, *, force: bool = False):
        return falaw.generate_image(prompt)

    def with_refresh(prompt: str, *, refresh: bool = False):
        return falaw.generate_image(prompt)

    def always(prompt: str, *, force: bool = True):
        return falaw.generate_image(prompt)

    server = _Server()
    func = with_force if switch == "force" else with_refresh
    for name, tool in (("shoot", func), ("always", always)):
        register_tools(server, tools=[replace(SPENDING[0], name=name, func=tool)])
    for is_on, expected in ((False, 1), (False, 1), (True, 2), (False, 2)):
        server.tools["shoot"]("a fox", **{switch: is_on})
        assert len(paid) == expected
    server.tools["always"]("a fox")
    assert len(paid) == 3


@pytest.fixture
def fresh_locks(monkeypatch):
    """A lock that a failing test leaves behind does not stop the others."""
    from weakref import WeakValueDictionary

    monkeypatch.setattr("falaw.cache._locks", WeakValueDictionary())


def _ends(function) -> bool:
    thread = threading.Thread(target=function, daemon=True)
    thread.start()
    thread.join(10)
    return not thread.is_alive()


def test_a_subscriber_may_call_the_same_tool_from_within_its_call(tools, paid, fresh_locks):
    again = []

    def once_more(event):
        if event.kind == "done" and not again:
            again.append(event)
            tools["generate_image"](prompt="a fox")

    falaw.events.subscribe(once_more)
    try:
        assert _ends(lambda: tools["generate_image"](prompt="a fox"))
    finally:
        falaw.events.unsubscribe(once_more)
    n_paid = len(paid)
    tools["generate_image"](prompt="a fox")
    assert again and len(paid) == n_paid


def test_calls_that_ask_for_each_other_do_not_wait_for_ever(paid, fresh_locks):
    both = threading.Barrier(2, timeout=10)

    def ask(mine, other):
        asked = []

        def cross(event):
            if event.kind == "done" and not asked:
                asked.append(event)
                both.wait()
                with falaw.using_call_cache():
                    falaw.cached_call_fal(other, {})

        with falaw.using_call_cache():
            falaw.cached_call_fal(mine, {}, on_event=cross)

    def run():
        with ThreadPoolExecutor(2) as pool:
            for call in [pool.submit(ask, "x/a", "x/b"), pool.submit(ask, "x/b", "x/a")]:
                call.result()

    assert _ends(run)


def test_an_explicit_refresh_takes_its_turn_in_the_context(paid, slow_first):
    started, go_on = slow_first

    def call(**kwargs):
        with falaw.using_call_cache():
            return falaw.cached_call_fal("fal-ai/x", {}, **kwargs)

    with ThreadPoolExecutor(2) as pool:
        pool.submit(call)
        assert started.wait(10)
        forced = pool.submit(call, refresh=True)
        with pytest.raises(FutureTimeout):
            forced.result(0.3)
        go_on.set()
        assert call() == forced.result(10)
    assert len(paid) == 2


def test_an_async_tool_gets_no_switch_that_does_nothing():
    async def shoot(prompt: str):
        return prompt

    server = _Server()
    register_tools(server, tools=[replace(SPENDING[0], name="shoot", func=shoot)])
    assert list(inspect.signature(server.tools["shoot"]).parameters) == ["prompt"]
