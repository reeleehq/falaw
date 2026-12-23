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
        ({"beats": [{"id": "b1", "speaker": {"name": "Ada"}}]}, "speaker"),
        ({"beats": [{"id": ["b1"]}]}, "id"),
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


# --- who is who when names change ----------------------------------------------------------

VA, VB = Voice(name="a", voice_id="v-a"), Voice(name="b", voice_id="v-b")
A = Character(name="Ada", description="a", reference_image_url="a.png", voice=VA)
B = Character(name="Bo", description="b", reference_image_url="b.png", voice=VB)
DUO = Scene(
    title="Duo",
    characters=(A, B),
    shots=(Shot(id="s1", characters=("Ada", "Bo")),),
    beats=(
        Beat(id="1", speaker="Ada", line="I am a.", shot_id="s1"),
        Beat(id="2", speaker="Bo", line="I am b.", shot_id="s1"),
    ),
)


def _faces(scene):
    return {
        c.name: (c.reference_image_url, c.voice and c.voice.voice_id)
        for c in scene.characters
    }


def _with_names(scene, names):
    """``scene`` as a reply where everybody in ``names`` is called otherwise."""
    d = scene_to_dict(scene)
    for c in d["characters"]:
        c["name"] = names.get(c["name"], c["name"])
    for beat in d["beats"]:
        beat["speaker"] = names.get(beat["speaker"], beat["speaker"])
    for shot in d["shots"]:
        shot["characters"] = [names.get(n, n) for n in shot["characters"]]
    return d


@pytest.mark.parametrize(
    "names", [{"Ada": "Bo", "Bo": "Ada"}, {"Ada": "Bo", "Bo": "Cy"}]
)
def test_names_that_move_from_one_to_another_leave_the_faces_in_place(reply, names):
    reply(_with_names(DUO, names))
    edited = apply_note_to_scene(DUO, "change the names")
    assert _faces(edited) == {
        names["Ada"]: ("a.png", "v-a"),
        names["Bo"]: ("b.png", "v-b"),
    }
    assert [b.speaker for b in edited.beats] == [names["Ada"], names["Bo"]]


def test_a_name_taken_from_who_leaves_does_not_take_the_face(reply):
    d = _with_names(DUO, {"Ada": "Bo"})
    d["characters"], d["beats"] = d["characters"][:1], d["beats"][:1]
    reply(d)
    assert _faces(apply_note_to_scene(DUO, "x")) == {"Bo": ("a.png", "v-a")}


def test_a_name_given_to_a_newcomer_does_not_give_the_face(reply):
    d = _with_names(DUO, {"Ada": "Eve"})
    d["characters"] = [{"name": "Ada", "description": "a stranger"}, *d["characters"]]
    reply(d)
    assert _faces(apply_note_to_scene(DUO, "x")) == {
        "Ada": ("", None),
        "Eve": ("a.png", "v-a"),
        "Bo": ("b.png", "v-b"),
    }


def test_who_shares_a_voice_is_not_taken_for_the_other(reply):
    narrator = Character(name="Nar", voice=VA)
    scene = replace(DUO, characters=(narrator, A, B))
    d = _with_names(scene, {"Ada": "Eve"})
    d["characters"] = d["characters"][1:]
    reply(d)
    assert _faces(apply_note_to_scene(scene, "x")) == {
        "Eve": ("a.png", "v-a"),
        "Bo": ("b.png", "v-b"),
    }


def test_a_new_name_for_one_of_two_namesakes_leaves_the_lines_of_the_other(reply):
    guards = (replace(A, name="Guard"), replace(B, name="Guard"))
    beats = tuple(replace(b, speaker="Guard") for b in DUO.beats)
    scene = replace(DUO, characters=guards, beats=beats)
    d = scene_to_dict(scene)
    d["characters"][1]["name"], d["beats"][1]["speaker"] = "Sergeant", "Sergeant"
    reply(d)
    edited = apply_note_to_scene(scene, "x")
    assert [b.speaker for b in edited.beats] == ["Guard", "Sergeant"]
    assert _faces(edited) == {"Guard": ("a.png", "v-a"), "Sergeant": ("b.png", "v-b")}


# --- forms a model gives its answer ---------------------------------------------------------


def test_an_id_written_as_a_number_is_the_same_id(reply):
    reply({"shots": [{"id": 1}], "beats": [{"id": 1, "line": "Hm.", "shot_id": 1}]})
    scene = parse_screenplay("...")
    assert scene.shot(scene.beats[0].shot_id).id == "1"
    assert len(apply_note_to_scene(scene, "x").shots) == 1
    numbered = replace(
        scene, shots=(Shot(id=1),), beats=(Beat(id=1, line="Hm.", shot_id=1),)
    )
    reply({"beats": [{"id": 1, "line": "Hm!", "shot_id": 1}]})
    edited = apply_note_to_scene(numbered, "x")
    assert edited.shot(edited.beats[0].shot_id) == Shot(id="1")


def test_a_shot_that_is_kept_stays_beside_its_neighbour(reply):
    shots = tuple(Shot(id=i) for i in ("s1", "s2", "s3"))
    scene = Scene(title="x", shots=shots, beats=(Beat(id="b", shot_id="s2"),))
    reply({"shots": [{"id": i} for i in ("n1", "n2", "s1", "s3")]})
    edited = apply_note_to_scene(scene, "x")
    assert [s.id for s in edited.shots] == ["n1", "n2", "s1", "s2", "s3"]


def test_a_wrapped_scene_with_a_remark_is_unwrapped(reply):
    d = scene_to_dict(SCENE)
    d["beats"][0]["line"] = "Go."
    for remark in ("notes", "changes"):
        reply({"scene": d, remark: "I changed b1"})
        edited = apply_note_to_scene(SCENE, "x")
        assert (edited.beat("b1").line, edited.notes) == ("Go.", "slow")


def test_a_side_field_of_another_form_does_not_lose_the_reply(reply):
    d = scene_to_dict(SCENE)
    d["shots"][0].update(camera=["static", "push-in"], notes=[], characters="")
    d["beats"][0].update(line=False, notes={}, duration_s=10**400)
    d["environments"] = {}
    reply(d)
    assert apply_note_to_scene(SCENE, "x") == replace(
        SCENE, shots=(replace(SCENE.shots[0], camera="static, push-in"), SCENE.shots[1])
    )


def test_the_llm_is_told_that_what_it_leaves_out_goes(monkeypatch):
    prompts = []

    def answer(prompt, **_):
        prompts.append(prompt)
        return json.dumps(scene_to_dict(SCENE))

    monkeypatch.setattr(llm, "llm_complete", answer)
    apply_note_to_scene(SCENE, "x")
    assert "you leave out is removed" in prompts[0]


def _with_media(c, **changes):
    """Character ``c`` as a reply that keeps its media gives it."""
    d = scene_to_dict(replace(SCENE, characters=(c,)))["characters"][0]
    return {**d, **changes}


NAR = Character(name="Nar", voice=Voice(name="n", voice_id="v-9"))
EVE = Character(name="Eve", voice=Voice(name="n", voice_id="v-9"))
CY = Character(name="Cy", reference_image_url="https://media.example/cy.png")
TROUPE = replace(
    SCENE,
    characters=(ADA, CY),
    shots=(replace(SCENE.shots[0], characters=("Ada", "Cy")), SCENE.shots[1]),
    beats=(SCENE.beats[0], Beat(id="b3", speaker="Cy", line="Row.", shot_id="s2")),
)


def test_lines_the_reply_does_not_give_follow_a_swap_of_names(reply):
    reply({"characters": [_with_media(ADA, name="Cy"), _with_media(CY, name="Ada")]})
    edited = apply_note_to_scene(TROUPE, "swap their names")
    assert [b.speaker for b in edited.beats] == ["Cy", "Ada"]
    assert edited.shots[0].characters == ("Cy", "Ada")


def test_a_line_whose_speaker_is_not_given_follows_a_chain_of_names(reply):
    reply(
        {
            "characters": [_with_media(ADA, name="Cy"), _with_media(CY, name="Dee")],
            "beats": [{"id": "b1", "line": "Late."}, {"id": "b3", "speaker": "Dee"}],
        }
    )
    edited = apply_note_to_scene(TROUPE, "rename both")
    assert [(b.speaker, b.line) for b in edited.beats] == [
        ("Cy", "Late."),
        ("Dee", "Row."),
    ]


def test_a_new_line_without_an_id_keeps_the_speaker_it_gives(reply):
    reply(
        {
            "characters": [_with_media(ADA, name="Cy"), _with_media(CY, name="Dee")],
            "beats": [{"speaker": "Cy", "line": "New."}],
        }
    )
    assert [b.speaker for b in apply_note_to_scene(TROUPE, "one line").beats] == ["Cy"]


@pytest.mark.parametrize(
    "voice", [{"name": "ada", "voice_id": "v-1", "style_notes": "low"}, None]
)
def test_a_new_name_is_seen_without_the_empty_fields_of_the_voice(reply, voice):
    given = {"name": "Adele", "reference_image_url": ADA.reference_image_url}
    reply({"characters": [{**given, **({"voice": voice} if voice else {})}]})
    adele = apply_note_to_scene(SCENE, "call her Adele").characters[0]
    assert (adele.name, adele.voice) == ("Adele", ADA.voice)


def test_a_picture_that_two_share_does_not_tell_them_apart(reply):
    twin = replace(ADA, name="Eda", voice=Voice(name="e", voice_id="v-2"))
    scene = replace(SCENE, characters=(ADA, twin), beats=(), shots=())
    reply(
        {
            "characters": [
                {"name": "Una", "reference_image_url": ADA.reference_image_url}
            ]
        }
    )
    (una,) = apply_note_to_scene(scene, "only Una").characters
    assert una.voice is None


def test_namesakes_of_voice_keep_their_own_words_when_the_order_changes(reply):
    scene = replace(
        SCENE,
        characters=(replace(NAR, description="old"), replace(EVE, description="young")),
        beats=(),
        shots=(),
    )
    voice = _with_media(NAR)["voice"]
    reply({"characters": [{"name": n, "voice": voice} for n in ("Eve", "Nar")]})
    edited = apply_note_to_scene(scene, "Eve first").characters
    assert [(c.name, c.description) for c in edited] == [
        ("Eve", "young"),
        ("Nar", "old"),
    ]


@pytest.mark.parametrize("value, text", [(7, "7"), (["a", "b"], "a, b")])
def test_a_new_shot_or_line_takes_a_number_or_a_list_as_text(reply, value, text):
    reply(
        {"shots": [{"description": value}], "beats": [{"line": value, "speaker": "Bo"}]}
    )
    edited = apply_note_to_scene(SCENE, "start again")
    (beat,) = edited.beats
    assert (beat.line, beat.speaker) == (text, "Bo") and beat.id
    assert text in [shot.description for shot in edited.shots]


def test_a_new_line_that_is_an_object_is_said_plainly(reply):
    reply({"beats": [{"line": {"a": 1}, "speaker": "Bo"}]})
    with pytest.raises(ValueError, match="no text in 'line'"):
        apply_note_to_scene(SCENE, "start again")


def test_no_name_is_not_the_name_none(reply):
    scene = replace(SCENE, beats=(replace(SCENE.beats[1], shot_id=None),))
    reply({"title": "Again"})
    assert apply_note_to_scene(scene, "retitle").beats[0].shot_id == ""


def test_numbers_as_names_are_the_names(reply):
    scene = replace(SCENE, characters=(Character(name=1, description="one"),), beats=())
    reply({"characters": [{"name": 1}], "shots": [{"id": "s1", "characters": [1]}]})
    edited = apply_note_to_scene(scene, "keep")
    assert edited.characters[0].description == "one"
    assert edited.shots[0].characters == ("1",)


# --- a reply that gives part of the picture and voice, or none of it ------------------------


def _duo_with(*characters, speakers=()):
    """A scene of ``characters`` where each of ``speakers`` has a line, "1", "2"..."""
    beats = tuple(Beat(id=str(i), speaker=s) for i, s in enumerate(speakers, 1))
    names = tuple(c.name for c in characters)
    return Scene(
        title="x",
        characters=characters,
        shots=(Shot(id="s", characters=names),),
        beats=beats,
    )


BARE = Character(name="Bo", description="a boy")


def test_who_is_given_without_media_does_not_take_a_voice_that_is_left(reply):
    scene = _duo_with(A, NAR)
    reply({"characters": [{"name": "Ada", "description": "tall"}]})
    assert _faces(apply_note_to_scene(scene, "x")) == {"Ada": ("a.png", "v-a")}
    newcomer = {"name": "Zed", "reference_image_url": "", "voice": None}
    reply({"characters": [_with_media(A), newcomer]})
    assert _faces(apply_note_to_scene(scene, "x"))["Zed"] == ("", None)
    reply({"characters": [_with_media(BARE)]})
    edited = apply_note_to_scene(_duo_with(BARE, NAR), "no narrator")
    assert _faces(edited) == {"Bo": ("", None)}


@pytest.mark.parametrize(
    "other, left_out",
    [
        (Character(name="Nar", voice=VA), "reference_image_url"),
        (Character(name="Pic", reference_image_url="a.png"), "voice"),
    ],
)
def test_who_is_given_with_one_medium_keeps_the_other(reply, other, left_out):
    ada = _with_media(A)
    del ada[left_out]
    reply({"characters": [ada]})
    edited = apply_note_to_scene(_duo_with(other, A), "x")
    assert _faces(edited) == {"Ada": ("a.png", "v-a")}


@pytest.mark.parametrize("media", [{}, {"reference_image_url": "", "voice": None}])
@pytest.mark.parametrize("second", ["Ada", "Dee"])
def test_who_has_no_media_changes_names_with_who_has(reply, media, second):
    scene = _duo_with(A, BARE, speakers=("Ada", "Bo"))
    reply({"characters": [_with_media(A, name="Bo"), {"name": second, **media}]})
    edited = apply_note_to_scene(scene, "change the names")
    assert _faces(edited) == {"Bo": ("a.png", "v-a"), second: ("", None)}
    assert edited.characters[1].description == "a boy"
    assert [b.speaker for b in edited.beats] == ["Bo", second]
    assert edited.shots[0].characters == ("Bo", second)


def test_a_line_is_not_left_to_who_takes_the_name_of_its_speaker(reply):
    scene = _duo_with(A, CY, speakers=("Ada", "Cy"))
    characters = [_with_media(A, name="Cy")]
    reply({"characters": characters})
    with pytest.raises(ValueError, match="'Cy' to another.*beat '2'"):
        apply_note_to_scene(scene, "Cy leaves, Ada is called Cy")
    reply({"characters": characters, "beats": [{"id": "1"}]})
    (beat,) = apply_note_to_scene(scene, "x").beats
    assert beat.speaker == "Cy"


PIER = Environment(name="pier", reference_image_url="pier.png")
QUAY = Environment(name="quay", reference_image_url="quay.png")
PLACES = Scene(
    title="x",
    environments=(PIER, QUAY),
    shots=(Shot(id="1", environment="pier"), Shot(id="2", environment="quay")),
)


@pytest.mark.parametrize("quay", [QUAY, Environment(name="quay")])
def test_shots_stay_in_their_place_when_places_swap_names(reply, quay):
    scene = replace(PLACES, environments=(PIER, quay))
    swapped = [
        {"name": "quay", "reference_image_url": "pier.png"},
        {"name": "pier", "reference_image_url": quay.reference_image_url},
    ]
    for given in ({}, {"shots": [{"id": "1"}, {"id": "2", "environment": "pier"}]}):
        reply({"environments": swapped, **given})
        edited = apply_note_to_scene(scene, "swap")
        assert [s.environment for s in edited.shots] == ["quay", "pier"]
        assert edited.environments[0].reference_image_url == "pier.png"


def test_a_shot_is_not_left_to_the_place_that_takes_its_name(reply):
    reply({"environments": [{"name": "quay", "reference_image_url": "pier.png"}]})
    with pytest.raises(ValueError, match="'quay' to another.*shot '2'"):
        apply_note_to_scene(PLACES, "x")


def test_the_cast_and_speaker_a_reply_gives_are_taken_in_a_swap(reply):
    d = _with_names(DUO, {"Ada": "Bo", "Bo": "Ada"})
    d["shots"][0]["characters"], d["beats"] = ["Bo"], [{"id": "2", "speaker": "Ada"}]
    reply(d)
    edited = apply_note_to_scene(DUO, "swap")
    assert edited.shots[0].characters == ("Bo",)
    assert [b.speaker for b in edited.beats] == ["Ada"]


def test_an_odd_value_does_not_count_as_a_speaker_or_a_cast(reply):
    d = _with_names(DUO, {"Ada": "Bo", "Bo": "Ada"})
    d["beats"][0]["speaker"], d["shots"][0]["characters"] = False, ""
    reply(d)
    edited = apply_note_to_scene(DUO, "swap")
    assert [b.speaker for b in edited.beats] == ["Bo", "Ada"]
    assert edited.shots[0].characters == ("Bo", "Ada")


def test_lines_of_namesakes_stay_with_the_first(reply):
    first, second = replace(A, name="G"), replace(B, name="G")
    scene = _duo_with(first, second, speakers=("G",))
    reply({"characters": [_with_media(second, name="Sgt"), _with_media(first)]})
    assert apply_note_to_scene(scene, "x").beats[0].speaker == "G"


def test_a_line_not_given_follows_the_last_name_of_a_chain(reply):
    characters = [_with_media(A, name="Bo"), _with_media(B, name="Cy")]
    reply(
        {"characters": characters, "beats": [{"id": "1"}, {"id": "2", "line": "Hm."}]}
    )
    edited = apply_note_to_scene(DUO, "x")
    assert [b.speaker for b in edited.beats] == ["Bo", "Cy"]


def test_a_number_is_the_name_of_a_speaker_a_cast_and_a_place(reply):
    scene = Scene(
        title="x",
        characters=(replace(A, name=1),),
        environments=(replace(PIER, name=2),),
        shots=(Shot(id="s", characters=(1,), environment=2),),
        beats=(Beat(id="b", speaker=1, shot_id="s"),),
    )
    reply({"characters": [], "environments": []})
    kept = apply_note_to_scene(scene, "x")
    assert (len(kept.characters), len(kept.environments)) == (1, 1)
    places = [{"name": "pier", "reference_image_url": "pier.png"}]
    reply({"characters": [_with_media(A)], "environments": places})
    edited = apply_note_to_scene(scene, "x")
    assert edited.beats[0].speaker == "Ada"
    assert edited.shots[0].characters == ("Ada",)
    assert edited.shots[0].environment == "pier"


@pytest.mark.parametrize("value", [7, ["Bo", "Ada"]])
def test_a_new_line_and_shot_with_an_odd_speaker_or_framing_get_an_id(reply, value):
    reply({"shots": [{"framing": value}], "beats": [{"speaker": value, "line": "Hm."}]})
    edited = parse_screenplay("...")
    assert edited.shots[0].id and edited.beats[0].id


# --- pictures and voices that are given unevenly --------------------------------------------


@pytest.mark.parametrize("second", ["Bo", "Zed"])
def test_a_picture_alone_moves_the_name_before_a_bare_name_does(reply, second):
    scene = _duo_with(A, *((BARE,) if second == "Bo" else ()))
    given = {"Bo": "Bo", "Zed": "Eve"}[second]
    items = [{"name": given, "reference_image_url": "a.png"}, {"name": "Ada"}]
    reply({"characters": items})
    edited = apply_note_to_scene(scene, "x")
    assert _faces(edited) == {given: ("a.png", "v-a"), "Ada": ("", None)}


def test_two_with_one_voice_both_keep_it_when_one_is_renamed(reply):
    voice = _with_media(NAR)["voice"]
    reply({"characters": [{"name": "Nar"}, {"name": "Eva", "voice": voice}]})
    edited = apply_note_to_scene(_duo_with(NAR, EVE), "call Eve Eva")
    assert _faces(edited) == {"Nar": ("", "v-9"), "Eva": ("", "v-9")}


def test_a_voice_said_to_be_none_is_not_one_left_out(reply):
    mute = Character(name="Bo", reference_image_url="a.png")
    reply({"characters": [_with_media(A, name="Bo"), _with_media(mute, name="Ada")]})
    edited = apply_note_to_scene(_duo_with(A, mute), "swap")
    assert _faces(edited) == {"Bo": ("a.png", "v-a"), "Ada": ("a.png", None)}
    reply({"characters": [_with_media(mute, name="Ada")]})
    edited = apply_note_to_scene(_duo_with(A, mute), "Ada leaves, Bo is called Ada")
    assert _faces(edited) == {"Ada": ("a.png", None)}


def test_a_newcomer_does_not_get_the_face_of_who_lost_the_name(reply):
    reply({"characters": [_with_media(A, name="Bo"), {"name": "Zed"}]})
    edited = apply_note_to_scene(replace(DUO, beats=()), "x")
    assert _faces(edited) == {"Bo": ("a.png", "v-a"), "Zed": ("", None)}


def test_a_new_name_without_media_is_a_new_character(reply):
    reply({"characters": [_with_media(A), {"name": "Ben"}]})
    ben = apply_note_to_scene(_duo_with(A, BARE), "x").characters[1]
    assert ben == Character(name="Ben")


def test_two_who_could_have_the_new_name_are_not_guessed_between(reply):
    items = [_with_media(A, name="Bo"), {"name": "Dee"}, {"name": "Zed"}]
    reply({"characters": items})
    with pytest.raises(ValueError, match="'Bo' to another"):
        apply_note_to_scene(_duo_with(A, BARE, speakers=("Bo",)), "x")


def test_the_first_namesake_keeps_the_lines_when_only_the_second_is_given(reply):
    first, second = replace(A, name="G"), replace(B, name="G")
    reply({"characters": [_with_media(second, name="Sgt")]})
    edited = apply_note_to_scene(_duo_with(first, second, speakers=("G",)), "x")
    assert edited.beats[0].speaker == "G"
    assert _faces(edited) == {"G": ("a.png", "v-a"), "Sgt": ("b.png", "v-b")}


def test_the_name_of_a_speaker_who_is_not_listed(reply):
    scene = _duo_with(A, speakers=("Ada", "Nar"))
    reply({"characters": [_with_media(A, name="Nar")]})
    with pytest.raises(ValueError, match="'Nar' to another.*beat '2'"):
        apply_note_to_scene(scene, "call Ada Nar")
    reply({"characters": [_with_media(A), {"name": "Nar", "description": "old"}]})
    edited = apply_note_to_scene(scene, "describe the narrator")
    assert [b.speaker for b in edited.beats] == ["Ada", "Nar"]
