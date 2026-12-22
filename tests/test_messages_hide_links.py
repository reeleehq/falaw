"""No message of falaw repeats a URL whole: a signed link is a working key (falaw#195)."""

from __future__ import annotations

import socket
import ssl
import sys
import time
import types
import urllib.error
import warnings

import pytest

from falaw.cache import materialize_asset
from falaw.content import ConditionalOutcome, content_ref_for_url
from falaw.errors import FalAssetFetchError, failure_kind, hide_links, url_host

URL = "https://user:SECRET@cdn.example/k/SECRET/clip.mp4?token=SECRET"
PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 20


def _refuses(url):
    raise ConnectionError(f"Max retries exceeded with url: {url}")


def _dies_half_way(url):
    yield PNG
    raise ConnectionError(f"{url} closed the connection")


def _is_empty(url):
    return iter(())


def _lies(url):
    raise AssertionError("not reached")


_lies.conditional_fetch = lambda url, validators: ConditionalOutcome(not_modified=True)


def _refuses_a_question(url):
    raise AssertionError("not reached")


_refuses_a_question.conditional_fetch = lambda url, validators: _refuses(url)


@pytest.mark.parametrize(
    "transport", [_refuses, _refuses_a_question, _dies_half_way, _is_empty, _lies]
)
def test_a_failed_fetch_names_the_host_and_keeps_the_url_on_the_error(transport):
    with pytest.raises(FalAssetFetchError) as caught:
        content_ref_for_url(URL, fetcher=transport)
    assert "SECRET" not in str(caught.value) + repr(caught.value)
    assert "cdn.example" in str(caught.value)
    assert caught.value.url == URL


def test_serving_a_stored_copy_does_not_repeat_the_url():
    """Both fallbacks: the stored bytes, and the file made from them."""
    from falaw.content import default_content_store

    ref = content_ref_for_url(URL, fetcher=lambda url: iter([PNG]))
    path = materialize_asset(URL, fetcher=lambda url: iter([PNG]))

    def gone(url):
        yield from ()
        raise AssertionError("not reached")

    def not_found(url, validators):
        raise urllib.error.HTTPError(url, 404, f"no {url}", {}, None)

    gone.conditional_fetch = not_found
    with warnings.catch_warnings(record=True) as said:
        warnings.simplefilter("always")
        assert content_ref_for_url(URL, fetcher=gone) == ref
        default_content_store().delete_blob(ref.content_hash)
        assert materialize_asset(URL, fetcher=gone) == path
    texts = [str(w.message) for w in said]
    assert len(texts) == 2 and all(
        "cdn.example" in t and "HTTP 404" in t for t in texts
    )
    assert "SECRET" not in "".join(texts)


def test_a_refused_call_does_not_repeat_its_input_links(monkeypatch):
    """fal echoes the input it refuses; the message drops the link, ``detail`` keeps it."""
    # Other tests leave a stub in sys.modules["fal_client"]: reach the real one.
    monkeypatch.delitem(sys.modules, "fal_client", raising=False)
    fal_client = pytest.importorskip("fal_client")
    import httpx

    from falaw.errors import translate

    answer = f'{{"detail": [{{"loc": ["body", "image_url"], "input": "{URL}"}}]}}'
    response = httpx.Response(
        422, text=answer, request=httpx.Request("POST", "https://queue.fal.run/x")
    )
    raw = fal_client.client.FalClientHTTPError(
        message=answer, status_code=422, response_headers={}, response=response
    )
    error = translate(raw, application="fal-ai/x")
    assert type(error).__name__ == "FalBadRequest"
    assert "SECRET" not in str(error)
    assert "image_url" in str(error) and "cdn.example" in str(error)
    assert "SECRET" in error.detail


@pytest.mark.parametrize(
    "url, shown",
    [
        ("http://[::1]:8000/SECRET", "::1"),
        ("https://cdn.example:8443/SECRET", "cdn.example"),
        ("http://[::1/SECRET", "an unreadable link"),
        ("data:image/png;base64,SECRET", "an unreadable link"),
        ("file:///srv/SECRET.png", "a local file"),
        ("", "an unreadable link"),
    ],
)
def test_url_host(url, shown):
    assert url_host(url) == shown


def test_failure_kind_and_hide_links_keep_what_helps():
    assert failure_kind(urllib.error.URLError(TimeoutError(URL))) == "TimeoutError"
    assert failure_kind(urllib.error.URLError(URL)) == "URLError"
    assert (
        failure_kind(ssl.SSLCertVerificationError(1, URL)) == "SSLCertVerificationError"
    )
    assert failure_kind(socket.gaierror(8, URL)) == "gaierror"
    assert failure_kind(urllib.error.HTTPError(URL, 599, URL, {}, None)) == "HTTP 599"
    assert hide_links(f"see {URL}, or not") == "see (a link to cdn.example), or not"
    assert hide_links("no link here") == "no link here"


@pytest.mark.parametrize(
    "text",
    [
        r"https://cdn.example/a.png?X-Date=1\u0026token=SECRET",
        r"https:\/\/cdn.example\/a?token=SECRET",
        "https://cdn.example/a?name=it's&sig=SECRET",
        "https://cdn.example/a?<b>=SECRET",
        "HTTPS%3A%2F%2Fcdn.example%2Fa%3Ftoken%3DSECRET",
        "x" * 40 + "https://cdn.example/a?token=SECRET",
    ],
)
def test_the_whole_link_goes_however_it_is_written(text):
    assert hide_links(f'{{"input": "{text}"}}').endswith('(a link to cdn.example)"}')


@pytest.mark.parametrize(
    "text",
    [
        "A" * 500_000,
        "https://x/" + "." * 500_000 + "a",
        "https:" + "\\" * 500_000 + "a",
        "https://x/" + "\\" * 500_000 + "a",
        "https://x/" + "a://b" * 100_000,
        "Key " + "a" * 500_000 + "/",
        "key " * 125_000,
    ],
    ids=["letters", "dots", "slashes", "slashes in a link", "links", "a key", "keys"],
)
def test_a_long_answer_takes_no_time(text):
    started = time.perf_counter()
    hide_links(text)
    assert time.perf_counter() - started < 5


@pytest.mark.parametrize(
    "text, shown",
    [
        (
            f"<Url>{URL}</Url><Code>7</Code>",
            "<Url>(a link to cdn.example)</Url><Code>7</Code>",
        ),
        (
            f"'GET {URL}\\nReason: quota'",
            "'GET (a link to cdn.example)\\nReason: quota'",
        ),
        (r"https://cdn.example\SECRET/a", "(a link to an unreadable link)"),
        (
            "Key fal-ai/flux-pro/v1.1-ultra is not a known model",
            "Key fal-ai/flux-pro/v1.1-ultra is not a known model",
        ),
        ("bearer SECRET-0123456789abcdef!", "bearer (hidden)"),
        ("Key 0123abcd-SECRET:4567", "Key (hidden)"),
    ],
)
def test_what_is_around_a_link_or_a_key_is_kept(text, shown):
    assert hide_links(text) == shown


def test_url_host_of_what_is_no_host():
    assert url_host("https://cdn.example\\SECRET/a") == "an unreadable link"
    assert url_host("https://cdn.example%2FSECRET") == "an unreadable link"
    assert url_host(3) == "an unreadable link"


def test_a_download_that_fails_names_the_host():
    from falaw.content import using_url_fetcher
    from falaw.results import Asset

    with using_url_fetcher(_refuses), pytest.raises(FalAssetFetchError) as caught:
        Asset(url=URL, kind="image").download()
    assert "SECRET" not in str(caught.value) and "cdn.example" in str(caught.value)


KEY = "SECRET-0123456789abcdef"


@pytest.mark.parametrize(
    "failure", [f"could not download {URL}", f"Illegal header value b'Key {KEY}\\n'"]
)
def test_what_is_said_of_a_failed_call_holds_neither_link_nor_key(monkeypatch, failure):
    """The error event and the journal's text, for an error falaw has no type for. The
    journal's context keeps the arguments, to run the call again."""
    import falaw.core as core

    noted = []
    journal = types.SimpleNamespace(append=lambda **entry: noted.append(entry["text"]))
    monkeypatch.setattr(core, "_default_journal", lambda: journal)

    def subscribe(application, **_kwargs):
        raise RuntimeError(failure)

    monkeypatch.setattr(
        core, "fal_client_for", lambda key: types.SimpleNamespace(subscribe=subscribe)
    )
    events = []
    with pytest.raises(RuntimeError):
        core.call_fal("fal-ai/x", {}, on_event=events.append)
    said = [e.message for e in events if e.kind == "error"] + noted
    assert len(said) == 2 and "SECRET" not in "".join(said)


def test_fals_own_error_does_not_repeat_a_link():
    from falaw.core import _describe_provider_error, _error_message

    fals = {"error_type": "download", "error": f"Failed to fetch {URL}"}
    assert "SECRET" not in _describe_provider_error(fals)
    said = _error_message(RuntimeError("no"), fals)
    assert "cdn.example" in said and "SECRET" not in said


def test_a_key_pasted_with_its_newline_is_cleaned(monkeypatch):
    import falaw.core as core

    made = []
    fake = types.SimpleNamespace(SyncClient=lambda key: made.append(key))
    monkeypatch.setattr(core, "_import_fal_client", lambda: fake)
    core.fal_client_for(f"{KEY}\n")
    assert made == [KEY]


def test_the_price_list_is_asked_with_the_key_cleaned():
    from falaw.pricing import fetch_model_prices

    sent = []
    fetch_model_prices(
        ["fal-ai/x"],
        api_key=f"{KEY}\n",
        http_get=lambda url, params, headers: sent.append(headers) or {"prices": []},
    )
    assert sent[0] == {"Authorization": f"Key {KEY}"}


def test_the_account_check_repeats_neither_link_nor_key(monkeypatch):
    httpx = pytest.importorskip("httpx")
    from falaw.account import health_check

    sent = []

    def post(self, url, headers=None, **_kwargs):
        sent.append(headers)
        raise httpx.ConnectError(f"no route to {URL}")

    monkeypatch.setattr(httpx.Client, "post", post)
    status = health_check(api_key=f"{KEY}\n")
    assert sent == [{"Authorization": f"Key {KEY}"}]
    assert "SECRET" not in status.error and "cdn.example" in status.error


def test_an_avatar_with_no_voice_does_not_repeat_what_came_back(monkeypatch):
    from falaw.operations import avatar

    silent = types.SimpleNamespace(first=None, raw={"input": URL})
    monkeypatch.setattr(avatar, "text_to_speech", lambda *a, **k: silent)
    with pytest.raises(RuntimeError) as caught:
        avatar.talking_avatar_from_text("Hello.", "http://x/face.jpg")
    assert "SECRET" not in str(caught.value) and "cdn.example" in str(caught.value)


def test_a_link_without_its_scheme_is_named_without_its_query():
    from falaw.local import _to_local

    with pytest.raises(FileNotFoundError) as caught:
        _to_local("cdn.example/a.mp4?token=SECRET")
    assert "SECRET" not in str(caught.value) and "cdn.example/a.mp4" in str(
        caught.value
    )
