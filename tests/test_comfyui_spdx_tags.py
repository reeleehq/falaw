"""The ComfyUI licence screen reads SPDX tags against the shared vocabulary (falaw#115)."""

from falaw.comfyui.licences import screen_licences


def _screen(tmp_path, text):
    pack = tmp_path / "pack"
    pack.mkdir()
    (pack / "LICENSE").write_text(text)
    return screen_licences(tmp_path, commit_of=lambda p: "abc123")


def test_a_valid_spdx_tag_makes_a_licence_determinable(tmp_path):
    assert _screen(tmp_path, "SPDX-License-Identifier: BSD-3-Clause\n").passed


def test_a_tag_outside_the_vocabulary_is_undeterminable(tmp_path):
    screen = _screen(tmp_path, "SPDX-License-Identifier: Totally-Made-Up-1.0\n")
    assert screen.undeterminable == ("pack",)


def test_an_invalid_tag_outweighs_a_matching_title(tmp_path):
    text = "MIT License\n\nSPDX-License-Identifier: Totally-Made-Up-1.0\n"
    assert _screen(tmp_path, text).undeterminable == ("pack",)


def test_an_agpl_tag_is_still_restricted(tmp_path):
    assert _screen(tmp_path, "SPDX-License-Identifier: AGPL-3.0-only\n").agpl_packs == (
        "pack",
    )


def test_a_licenseref_tag_is_not_a_determinable_licence(tmp_path):
    screen = _screen(tmp_path, "SPDX-License-Identifier: LicenseRef-Proprietary-NC\n")
    assert screen.undeterminable == ("pack",)


def test_a_tag_in_a_comment_and_a_with_exception_are_read(tmp_path):
    assert _screen(
        tmp_path, "/* SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception */\n"
    ).passed


def test_a_tag_overrides_a_title_that_matched_before(tmp_path):
    assert _screen(
        tmp_path, "MIT License\nSPDX-License-Identifier: LicenseRef-Proprietary\n"
    ).undeterminable == ("pack",)


def test_tag_ids_are_case_insensitive(tmp_path):
    assert _screen(tmp_path, "SPDX-License-Identifier: mit\n").passed


def test_a_decorated_agpl_tag_past_the_title_is_still_restricted(tmp_path):
    text = "MIT License\n" + "\n".join(f"line {i}" for i in range(20))
    text += "\n * SPDX-License-Identifier: AGPL-3.0-only *\n"
    assert _screen(tmp_path, text).agpl_packs == ("pack",)


# The screen's verdict per id, pinned: the vocabulary comes from looks (falaw#173),
# so a change to looks' data that widens or narrows what passes fails here, as a
# reviewed edit, rather than silently moving the gate. Non-commercial ids pass
# today because the screen only refuses the AGPL family and unreadable licences.
PINNED_VERDICTS = {
    "MIT": True,
    "Apache-2.0": True,
    "BSD-3-Clause": True,
    "GPL-3.0-only": True,
    "GPL-2.0-or-later": True,
    "LGPL-3.0-or-later": True,
    "CC-BY-NC-4.0": True,
    "CC-BY-NC-SA-4.0": True,
    "AGPL-3.0-only": False,
    "AGPL-3.0-or-later": False,
    "SSPL-1.0": False,
    "BSD-4-Clause": False,
}


def test_each_ids_verdict_is_pinned(tmp_path):
    got = {}
    for i, spdx in enumerate(PINNED_VERDICTS):
        root = tmp_path / str(i)
        root.mkdir()
        got[spdx] = _screen(root, f"SPDX-License-Identifier: {spdx}\n").passed
    assert got == PINNED_VERDICTS


def test_the_vocabulary_the_screen_reads_is_pinned():
    """Every id looks names, so a dropped or added id is a reviewed edit here too."""
    from falaw.licences import SPDX_IDS

    assert sorted(SPDX_IDS) == sorted(PINNED_VOCABULARY)


PINNED_VOCABULARY = (
    "0BSD",
    "AGPL-3.0-only",
    "AGPL-3.0-or-later",
    "Apache-2.0",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "BlueOak-1.0.0",
    "CC-BY-4.0",
    "CC-BY-NC-4.0",
    "CC-BY-NC-SA-4.0",
    "CC-BY-SA-4.0",
    "CC0-1.0",
    "CDDL-1.0",
    "EPL-2.0",
    "GPL-2.0-only",
    "GPL-2.0-or-later",
    "GPL-3.0-only",
    "GPL-3.0-or-later",
    "ISC",
    "LGPL-2.1-only",
    "LGPL-2.1-or-later",
    "LGPL-3.0-only",
    "LGPL-3.0-or-later",
    "MIT",
    "MIT-0",
    "MPL-2.0",
    "Python-2.0",
    "SSPL-1.0",
    "Unlicense",
    "WTFPL",
)
