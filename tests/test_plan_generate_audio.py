"""``plan_generate_audio`` / ``generate_audio`` — the ambient/SFX/music primitive (falaw#10).

The user this exists for leaves his editor to hunt city-night ambient beds;
the models that generate them were already in the registry with nothing able
to plan, cost, or cache a call. The load-bearing choices under test: kinds
route to PROMPT-driven models (the music category's first balanced entry is
lyrics-driven DiffRhythm — a bare prompt would make a structurally valid
call that runs, bills, and produces nothing asked for), plans are pure data
with a non-None cost, and planned/eager calls share one argument shape so
they collapse to the same cache entry.
"""

from __future__ import annotations

import pytest

from falaw import plan_generate_audio
from falaw.operations._plan import GENERATE_AUDIO_DEFAULTS


def test_the_issue_acceptance_case_plans_costed_with_no_network():
    p = plan_generate_audio("rain on a tin roof", kind="ambient", duration_s=12)
    assert p.tool == "generate_audio"
    assert p.output_kind == "audio"
    assert p.application == "fal-ai/stable-audio-3/small/sfx/text-to-audio"
    assert p.arguments == {
        "prompt": "rain on a tin roof",
        "duration": 12.0,
        "enable_prompt_expansion": False,  # the audio must match the recorded prompt
    }
    assert p.estimated_cost_usd == pytest.approx(0.0206)


def test_kinds_route_to_prompt_driven_models_only():
    """DiffRhythm generates songs from LYRICS; it must never be a default a
    bare prompt reaches — model_id= is the door for callers who bring the
    right arguments."""
    assert plan_generate_audio("x", kind="sfx").application == (
        "fal-ai/stable-audio-3/small/sfx/text-to-audio"
    )
    music = plan_generate_audio("gentle acoustic guitar", kind="music")
    assert music.application == "fal-ai/lyria2"
    assert "diffrhythm" not in {m for m in GENERATE_AUDIO_DEFAULTS.values()}
    with pytest.raises(ValueError, match="unknown kind"):
        plan_generate_audio("x", kind="dialogue")


def test_duration_reaches_only_models_that_take_one():
    ambient = plan_generate_audio("wind", kind="ambient", duration_s=7.4)
    assert ambient.arguments["duration"] == 7.4
    mm = plan_generate_audio(
        "wind", kind="sfx", duration_s=7.4, model_id="fal-ai/mmaudio-v2/text-to-audio"
    )
    assert mm.arguments["duration"] == 7  # mmaudio takes integer seconds
    music = plan_generate_audio("waltz", kind="music", duration_s=30)
    assert "duration" not in music.arguments  # estimator-only for lyria2
    assert music.estimated_cost_usd == pytest.approx(30 * 0.0033333, rel=0.01)


def test_explicit_model_id_pins_and_extra_threads():
    p = plan_generate_audio(
        "storm",
        kind="ambient",
        model_id="fal-ai/lyria2",
        extra={"negative_prompt": "voices"},
        metadata={"panel_id": "p01"},
    )
    assert p.application == "fal-ai/lyria2"
    assert p.arguments["negative_prompt"] == "voices"
    assert p.metadata == {"panel_id": "p01"}


def test_planned_and_eager_calls_share_one_argument_shape(monkeypatch):
    """Identical inputs must collapse to the same cache entry, which starts
    with byte-identical (application, arguments)."""
    captured = {}

    def fake_call_fal(application, arguments):
        captured.update({"application": application, "arguments": dict(arguments)})
        return {"audio": {"url": "https://fal.example/x.wav"}}

    import falaw.operations.audio as audio_ops

    monkeypatch.setattr(audio_ops, "call_fal", fake_call_fal)
    from falaw import generate_audio

    generate_audio("rain on a tin roof", kind="ambient", duration_s=12)
    plan = plan_generate_audio("rain on a tin roof", kind="ambient", duration_s=12)
    assert captured["application"] == plan.application
    assert captured["arguments"] == plan.arguments


def test_the_tool_is_registered_for_the_mcp_bridge():
    from falaw.registry import get_tool

    spec = get_tool("generate_audio")
    assert spec.input_schema["properties"]["kind"]["enum"] == [
        "ambient",
        "sfx",
        "music",
    ]


def test_the_generative_audio_models_are_all_priced():
    """The issue's last acceptance criterion — no None cost_estimate among
    the generative audio/music models (an unpriced model reads as free and
    clears any budget, the muvid#47 family)."""
    from falaw.registry import get_model

    for mid in (
        "fal-ai/mmaudio-v2/text-to-audio",
        "fal-ai/lyria2",
        "fal-ai/diffrhythm",
    ):
        assert get_model(mid).cost_estimate is not None, mid


def test_default_sfx_is_not_non_commercial():
    """falaw#88: MMAudio's weights are CC BY-NC; it must stay opt-in."""
    assert "mmaudio" not in GENERATE_AUDIO_DEFAULTS["sfx"]
    assert "mmaudio" not in GENERATE_AUDIO_DEFAULTS["ambient"]


@pytest.mark.parametrize(
    "model_id, prompt_key, duration_key, price",
    [
        ("fal-ai/stable-audio-3/medium/text-to-audio", "prompt", "duration", 0.0376),
        ("mirelo-ai/sfx2.0/text-to-audio", "prompt", "duration", 0.010 * 4),
        ("fal-ai/elevenlabs/sound-effects/v2", "text", "duration_seconds", 0.002 * 4),
        ("sonilo/v1.1/text-to-sound-effects", "prompt", "duration", 0.0018 * 4),
    ],
)
def test_sfx_endpoints_are_priced_and_spelled_per_vendor(
    model_id, prompt_key, duration_key, price
):
    p = plan_generate_audio("door slam", kind="sfx", duration_s=4, model_id=model_id)
    assert p.arguments[prompt_key] == "door slam"
    assert p.arguments[duration_key] == 4
    assert p.estimated_cost_usd == pytest.approx(price)


def test_mirelo_quote_matches_the_bill_by_pinning_one_sample():
    p = plan_generate_audio(
        "x", kind="sfx", duration_s=2, model_id="mirelo-ai/sfx2.0/text-to-audio"
    )
    assert p.arguments["num_samples"] == 1


def test_extract_first_url_reads_list_shaped_audio():
    from falaw.plan import extract_first_url

    raw = {"audio": [{"url": "https://x/a.wav"}, {"url": "https://x/b.wav"}]}
    assert extract_first_url(raw) == "https://x/a.wav"
    assert extract_first_url({"audio": [], "audios": []}) is None


def test_no_duration_still_quotes_per_second_models_at_the_duration_sent():
    p = plan_generate_audio("x", kind="sfx", model_id="mirelo-ai/sfx2.0/text-to-audio")
    assert p.arguments["duration"] == 10.0  # not fal's 30 s default
    assert p.estimated_cost_usd == pytest.approx(0.10)


def test_extra_sample_count_is_billed():
    p = plan_generate_audio(
        "x",
        kind="sfx",
        duration_s=2,
        model_id="mirelo-ai/sfx2.0/text-to-audio",
        extra={"num_samples": 3},
    )
    assert p.estimated_cost_usd == pytest.approx(0.010 * 2 * 3)


def test_every_audio_spec_names_a_catalogued_model():
    from falaw import get_model
    from falaw.operations._plan import _AUDIO_ARGS

    for model_id in _AUDIO_ARGS:
        get_model(model_id)


def test_sonilo_response_yields_one_asset_not_two():
    from falaw.results import parse_response

    clip = {"url": "https://x/a.aac"}
    r = parse_response(
        {"audio": clip, "audios": [clip]}, application="sonilo", arguments={}
    )
    assert len(r.assets) == 1


# --- lyrics= (falaw#62): the one door to DiffRhythm ---------------------------

LYRICS = "[verse]\n[00:10.00]Moonlight spills through broken blinds\n[chorus]\n[00:20.00]La la"


def test_lyrics_route_music_to_diffrhythm_with_the_prompt_as_style():
    plan = plan_generate_audio("synth pop", kind="music", lyrics=LYRICS)
    assert plan.application == "fal-ai/diffrhythm"
    assert plan.arguments == {
        "style_prompt": "synth pop",
        "lyrics": LYRICS,
        "music_duration": "95s",
    }
    assert plan.estimated_cost_usd == pytest.approx(0.001 * 95)  # priced, not unknown


@pytest.mark.parametrize(
    "duration_s, expected, seconds",
    [
        (None, "95s", 95),
        (30, "95s", 95),
        (95, "95s", 95),
        (96, "285s", 285),
        (285, "285s", 285),
    ],
)
def test_the_duration_snaps_to_a_length_diffrhythm_makes_and_is_quoted_on_it(
    duration_s, expected, seconds
):
    plan = plan_generate_audio(
        "pop", kind="music", lyrics=LYRICS, duration_s=duration_s
    )
    assert plan.arguments["music_duration"] == expected
    assert plan.estimated_cost_usd == pytest.approx(0.001 * seconds)


def test_a_song_longer_than_diffrhythm_makes_is_refused_at_plan_time():
    with pytest.raises(ValueError, match="285"):
        plan_generate_audio("pop", kind="music", lyrics=LYRICS, duration_s=300)


def test_no_lyrics_leaves_every_existing_plan_exactly_as_it_was():
    plain = plan_generate_audio("gentle guitar", kind="music")
    assert plain.application == "fal-ai/lyria2"
    assert "lyrics" not in plain.arguments


@pytest.mark.parametrize(
    "kwargs, match",
    [
        ({"kind": "sfx"}, "kind='music'"),
        ({"kind": "music", "model_id": "fal-ai/lyria2"}, "extra="),
    ],
)
def test_lyrics_that_cannot_be_sung_are_refused_not_dropped(kwargs, match):
    with pytest.raises(ValueError, match=match):
        plan_generate_audio("x", lyrics=LYRICS, **kwargs)


def test_the_eager_and_planned_calls_share_one_argument_shape():
    from falaw.operations._plan import resolve_generate_audio

    plan = plan_generate_audio("pop", kind="music", lyrics=LYRICS, duration_s=200)
    application, arguments, _ = resolve_generate_audio(
        "pop", kind="music", lyrics=LYRICS, duration_s=200
    )
    assert (application, arguments) == (plan.application, plan.arguments)


def test_the_tool_schema_advertises_lyrics():
    from falaw import get_tool

    assert "lyrics" in get_tool("generate_audio").input_schema["properties"]


def test_the_eager_call_sends_diffrhythms_wire_arguments(monkeypatch):
    """Recorded-shape fixture: DiffRhythm's response is an ``audio`` file; no network."""
    import falaw.operations.audio as audio

    sent = []

    def fake_call_fal(application, arguments, **_):
        sent.append((application, arguments))
        return {"audio": {"url": "https://v3.fal.media/files/x/output.wav"}}

    monkeypatch.setattr(audio, "call_fal", fake_call_fal)
    result = audio.generate_audio("synth pop", kind="music", lyrics=LYRICS)
    assert sent == [
        (
            "fal-ai/diffrhythm",
            {"style_prompt": "synth pop", "lyrics": LYRICS, "music_duration": "95s"},
        )
    ]
    assert result.first.url.endswith("output.wav")


def test_extra_cannot_move_what_the_quote_is_computed_on():
    for extra in (
        {"music_duration": "285s"},
        {"lyrics": "other"},
        {"style_prompt": "x"},
    ):
        with pytest.raises(ValueError, match="extra="):
            plan_generate_audio("pop", kind="music", lyrics=LYRICS, extra=extra)


@pytest.mark.parametrize(
    "application, name",
    [
        ("fal-ai/mmaudio-v2/text-to-audio", "duration"),
        ("fal-ai/stable-audio-3/small/sfx/text-to-audio", None),
        ("mirelo-ai/sfx2.0/text-to-audio", "duration"),
        ("sonilo/v1.1/text-to-sound-effects", "duration"),
        ("fal-ai/elevenlabs/sound-effects/v2", "duration_seconds"),
    ],
)
def test_extra_cannot_set_the_duration_argument_of_any_endpoint(application, name):
    from falaw.operations._plan import _AUDIO_ARGS

    name = name or _AUDIO_ARGS[application].duration
    assert name  # every endpoint here bills on a duration argument
    with pytest.raises(ValueError, match="duration_s instead"):
        plan_generate_audio("rain", model_id=application, extra={name: 99})
    # the sibling argument that is not the duration stays free
    plan_generate_audio("rain", model_id=application, extra={"seed": 1})


def test_diffrhythm_without_lyrics_is_refused_not_sent_to_fail():
    with pytest.raises(ValueError, match="lyrics="):
        plan_generate_audio("pop", kind="music", model_id="fal-ai/diffrhythm")
    # lyrics through extra= (the caller's own spelling) is allowed
    plan = plan_generate_audio(
        "pop", kind="music", model_id="fal-ai/diffrhythm", extra={"lyrics": LYRICS}
    )
    assert plan.arguments["lyrics"] == LYRICS


@pytest.mark.parametrize("bad", ["", "   ", 123, ["a"]])
def test_lyrics_must_be_a_non_empty_string(bad):
    with pytest.raises(ValueError, match="non-empty string"):
        plan_generate_audio("pop", kind="music", lyrics=bad)


@pytest.mark.parametrize("bad", [0, -5, float("nan"), float("inf"), "30", True])
def test_a_nonsense_duration_is_refused_not_quietly_snapped(bad):
    with pytest.raises(ValueError, match="duration_s"):
        plan_generate_audio("pop", kind="music", lyrics=LYRICS, duration_s=bad)


def test_existing_kinds_are_pinned_to_what_they_always_planned():
    music = plan_generate_audio("guitar", kind="music")
    assert (music.application, music.arguments) == (
        "fal-ai/lyria2",
        {"prompt": "guitar"},
    )
    sfx = plan_generate_audio("rain", kind="sfx", duration_s=4)
    assert sfx.application == "fal-ai/stable-audio-3/small/sfx/text-to-audio"
    assert sfx.arguments == {
        "prompt": "rain",
        "enable_prompt_expansion": False,
        "duration": 4.0,
    }
