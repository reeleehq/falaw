"""Scenes made or edited by an LLM: the reply is laid over what is there, never instead of it."""

import json
from dataclasses import replace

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
    whole = scene_to_dict(SCENE)
    for d in (whole, _reply_like(), {"scene": whole}, {"title": None}):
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
    assert edited.characters == (ADA,)  # she still speaks
    assert edited.environments == SCENE.environments  # s1 plays there
    assert [s.id for s in edited.shots] == ["s1", "s2"]  # b1 plays in s1: at its place


def test_a_character_who_is_removed_leaves_the_shots_too(reply):
    scene = replace(SCENE, shots=(replace(SCENE.shots[0], characters=("Ada", "Bo")),))
    d = scene_to_dict(scene)
    d["characters"] = d["characters"][:1]
    for shots in (d["shots"], None):
        reply({**d, "shots": shots})
        edited = apply_note_to_scene(scene, "remove Bo")
        assert [c.name for c in edited.characters] == ["Ada"]
        assert edited.shot("s1").characters == ("Ada",)


def test_a_new_name_keeps_the_picture_and_the_voice(reply):
    d = scene_to_dict(SCENE)
    d["characters"][0]["name"], d["environments"][0]["name"] = "Eve", "jetty"
    reply(d)  # the shots and beats still use the old names
    edited = apply_note_to_scene(SCENE, "call her Eve, and it is a jetty")
    assert edited.characters == (replace(ADA, name="Eve"), SCENE.characters[1])
    assert edited.environments == (replace(SCENE.environments[0], name="jetty"),)
    assert edited.shot("s1").characters == ("Eve",)
    assert edited.shot("s1").environment == "jetty"
    assert edited.beat("b1").speaker == "Eve"


def test_a_newcomer_does_not_take_the_face_of_who_leaves(reply):
    d = scene_to_dict(SCENE)
    newcomer = {"name": "Cy", "voice": scene_to_dict(SCENE)["characters"][0]["voice"]}
    d["characters"] = [newcomer]
    d["beats"][0]["speaker"] = "Cy"
    reply(d)
    assert apply_note_to_scene(SCENE, "Cy instead").characters == (
        Character(name="Cy"),
    )


def test_beats_that_share_an_id_keep_their_own_fields(reply):
    twins = (
        Beat(id="b", speaker="Ada", line="No.", shot_id="s1", emotion="calm"),
        Beat(id="b", speaker="Ada", line="No.", shot_id="s2", duration_s=5.0),
    )
    scene = replace(SCENE, beats=twins)
    d = scene_to_dict(scene)
    for beats in (
        d["beats"],
        [{k: b[k] for k in ("id", "speaker", "line")} for b in d["beats"]],
    ):
        reply({**d, "beats": beats})
        assert apply_note_to_scene(scene, "as it is") == scene


@pytest.mark.parametrize(
    "given", ["3s", "", -2, 0, True, [2], float("nan"), float("inf")]
)
def test_what_is_no_duration_is_not_taken(reply, given):
    d = scene_to_dict(SCENE)
    d["beats"][0]["duration_s"] = given
    reply(d)
    assert apply_note_to_scene(SCENE, "x") == SCENE


def test_a_whole_number_of_seconds_is_the_same_duration(reply):
    d = scene_to_dict(SCENE)
    d["beats"][1]["duration_s"] = 4
    reply(d)
    duration = apply_note_to_scene(SCENE, "x").beat("b2").duration_s
    assert duration == 4.0 and isinstance(duration, float)


@pytest.mark.parametrize(
    "given, match",
    [
        ({}, "not a scene"),
        ({"error": "I cannot"}, "not a scene"),
        ({"characters": ["Ada"]}, "characters"),
        ({"characters": [{"description": "tall"}]}, "without a name"),
        ({"beats": "none"}, "beats"),
        ({"beats": [{"id": "b1", "speaker": ["Ada"]}]}, "speaker"),
        ({"shots": [{"id": "s1", "characters": "Ada"}]}, "characters"),
        ({"shots": [{"id": "s1", "characters": [{"name": "Ada"}]}]}, "characters"),
    ],
)
def test_a_reply_that_is_no_scene_is_an_error(reply, given, match):
    reply(given)
    with pytest.raises(ValueError, match=match):
        apply_note_to_scene(SCENE, "x")


def test_a_new_shot_without_an_id_gets_one(reply):
    d = scene_to_dict(SCENE)
    d["shots"] = [*d["shots"], {"description": "gulls", "framing": "close"}]
    reply(d)
    new = apply_note_to_scene(SCENE, "add gulls").shots[2]
    assert new.id.startswith("002-close-") and new.description == "gulls"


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
