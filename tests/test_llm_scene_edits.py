"""Scenes made or edited by an LLM: the reply is laid over what is there, never instead of it."""

import json

import pytest

from falaw import apply_note_to_scene, parse_screenplay
from falaw.operations import llm
from falaw.scene import (
    Beat,
    Character,
    Environment,
    Scene,
    Shot,
    Voice,
    scene_to_dict,
)

ADA = Character(
    name="Ada",
    description="sixty, silver braid",
    reference_image_url="https://media.example/ada.png?sig=abc",
    voice=Voice(name="ada", voice_id="v-1", style_notes="low"),
    style_notes="never hurries",
)
SCENE = Scene(
    title="The Ferry",
    style="woodcut",
    characters=(ADA, Character(name="Bo", description="a boy")),
    environments=(
        Environment(
            name="pier",
            description="wet planks",
            reference_image_url="https://media.example/pier.png",
            time_of_day="dawn",
            lighting="fog",
        ),
    ),
    shots=(
        Shot(id="s1", description="the pier", environment="pier", characters=("Ada",)),
        Shot(id="s2", description="the boat", framing="wide", notes="hold"),
    ),
    beats=(
        Beat(id="b1", speaker="Ada", line="It is late.", shot_id="s1", duration_s=2.5),
        Beat(id="b2", action="The boat leaves.", shot_id="s2", duration_s=4.0),
    ),
    notes="slow",
)


@pytest.fixture
def reply(monkeypatch):
    """``reply(d)``: the LLM answers with the JSON of ``d``."""

    def set_reply(d):
        monkeypatch.setattr(llm, "llm_complete", lambda *a, **k: json.dumps(d))

    return set_reply


def _reply_like():
    """The scene as a model that keeps to the screenplay schema gives it back."""
    d = scene_to_dict(SCENE)
    return {
        "title": d["title"],
        "style": d["style"],
        "characters": [
            {k: c[k] for k in ("name", "description")} for c in d["characters"]
        ],
        "environments": [
            {k: e[k] for k in ("name", "description", "time_of_day")}
            for e in d["environments"]
        ],
        "shots": [{k: v for k, v in s.items() if k != "notes"} for s in d["shots"]],
        "beats": [
            {k: v for k, v in b.items() if k not in ("duration_s", "notes")}
            for b in d["beats"]
        ],
    }


def test_a_note_that_changes_nothing_changes_nothing(reply):
    for d in (scene_to_dict(SCENE), _reply_like(), {}):
        reply(d)
        assert apply_note_to_scene(SCENE, "as it is") == SCENE


def test_a_note_keeps_the_cast_and_the_durations_it_does_not_mention(reply):
    d = _reply_like()
    d["beats"][0]["line"] = "It is far too late."
    d["characters"][0]["description"] = "sixty, soaked"
    reply(d)
    edited = apply_note_to_scene(SCENE, "make it rain on her")
    assert edited.beat("b1").line == "It is far too late."
    assert edited.beat("b1").duration_s == 2.5
    ada = edited.character("Ada")
    assert ada.description == "sixty, soaked"
    assert (ada.reference_image_url, ada.voice, ada.style_notes) == (
        ADA.reference_image_url,
        ADA.voice,
        ADA.style_notes,
    )
    assert edited.environment("pier") == SCENE.environment("pier")
    assert edited.shot("s2").notes == "hold"


def test_a_link_or_voice_that_a_reply_changes_is_not_taken(reply):
    d = scene_to_dict(SCENE)
    d["characters"][0]["reference_image_url"] = "https://media.example/ada.png"
    d["characters"][0]["voice"] = {"name": "ada", "voice_id": "v-2"}
    d["environments"][0]["reference_image_url"] = ""
    reply(d)
    assert apply_note_to_scene(SCENE, "warmer") == SCENE


def test_a_note_can_set_every_word_and_the_durations(reply):
    d = scene_to_dict(SCENE)
    d["beats"][1]["duration_s"] = 1.5
    d["beats"][0]["emotion"] = "tired"
    d["shots"][1]["characters"] = ["Bo"]
    d["environments"][0]["lighting"] = ""
    d.update(title="The Last Ferry", style="ink", notes="brisk")
    reply(d)
    edited = apply_note_to_scene(SCENE, "faster")
    assert edited.beat("b2").duration_s == 1.5
    assert edited.beat("b1").emotion == "tired"
    assert edited.shot("s2").characters == ("Bo",)
    assert edited.environment("pier").lighting == ""
    assert (edited.title, edited.style, edited.notes) == (
        "The Last Ferry",
        "ink",
        "brisk",
    )


def test_a_null_is_not_an_edit(reply):
    d = scene_to_dict(SCENE)
    for entity in (d, *d["characters"], *d["environments"], *d["shots"], *d["beats"]):
        for k in entity:
            if k not in ("name", "id", "beats", "shots", "characters", "environments"):
                entity[k] = None
    reply(d)
    assert apply_note_to_scene(SCENE, "x") == SCENE


def test_beats_can_be_added_moved_and_removed(reply):
    d = scene_to_dict(SCENE)
    d["beats"] = [
        d["beats"][1],
        {"id": "b3", "speaker": "Cy", "line": "Wait!", "shot_id": "s2"},
        {"action": "Silence.", "shot_id": "s2"},
    ]
    d["characters"] = [*d["characters"], {"name": "Cy", "description": "out of breath"}]
    reply(d)
    edited = apply_note_to_scene(SCENE, "cut her line, add a latecomer")
    assert [b.line or b.action for b in edited.beats] == [
        "The boat leaves.",
        "Wait!",
        "Silence.",
    ]
    assert edited.beats[2].id.startswith("002-narration-")
    assert edited.character("Cy") == Character(name="Cy", description="out of breath")


def test_what_a_reply_leaves_out_goes_unless_something_still_needs_it(reply):
    d = scene_to_dict(SCENE)
    d["characters"], d["environments"], d["shots"] = [], [], d["shots"][1:]
    reply(d)
    edited = apply_note_to_scene(SCENE, "Bo is no longer in it")
    assert edited.characters == (ADA,)
    assert edited.environments == SCENE.environments
    assert {s.id for s in edited.shots} == {"s1", "s2"}


@pytest.mark.parametrize(
    "given, expected",
    [
        ({"title": "The Ferry", "style": "woodcut"}, ("The Ferry", "woodcut")),
        ({"title": "The Ferry"}, ("The Ferry", "photo")),
        ({}, ("A Boat Story", "photo")),
    ],
)
def test_the_caller_s_title_and_style_win(reply, given, expected):
    reply({"title": "A Boat Story", "style": "photo", "beats": []})
    scene = parse_screenplay("INT. BOAT", **given)
    assert (scene.title, scene.style) == expected


def test_a_screenplay_without_a_title_is_untitled(reply):
    reply({"title": None, "beats": [{"speaker": "Ada", "line": "Hm."}]})
    scene = parse_screenplay("...")
    assert scene.title == "Untitled" and scene.style == ""
    assert scene.beats[0].line == "Hm." and scene.beats[0].id.startswith("000-ada-")
