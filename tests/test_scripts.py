"""Tests for the repository scripts. Run: uv run --with pytest pytest"""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import issue_to_patch  # noqa: E402
import new_patch  # noqa: E402
import validate  # noqa: E402

SHA = "b510e52cd1c8084c59731f0a777a9ccb28f084c58d8b17fc56de1b49158df71d"

GOOD = f"""
schema = 1
id = "sample"
title = "Sample"
description = "A sample."

[[loc]]
id = "one"
key = "some_key"
op = "set"
value = "New"
expect_sha256 = "{SHA}"
"""


def errs(text: str, name: str = "sample.patch.toml") -> list[str]:
    return validate.check_patch(name, text)[0]


def test_good_patch_passes():
    assert errs(GOOD) == []


def test_this_repository_passes():
    assert validate.check_repo(validate.ROOT) == {}


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (("schema = 1", "schema = 2"), "schema must be 1"),
        (('id = "sample"', 'id = "other"'), "file name must be other.patch.toml"),
        ((f'expect_sha256 = "{SHA}"', ""), "expect_sha256 is required"),
        ((f'expect_sha256 = "{SHA}"', 'expect_sha256 = "ABC"'), "64 lower-case hex"),
        (('op = "set"', 'op = "delete"'), "op must be one of"),
        (('value = "New"', 'value = ""'), "value must not be empty"),
        (('value = "New"', 'value = "a\\nb"'), "real line break"),
        (('key = "some_key"', 'key = "some key"'), "no spaces"),
        (('op = "set"', 'op = "set"\nfill_name = true'), "fill_name is not allowed"),
        (('op = "set"', 'op = "set"\nrequires = "x"'), "requires names a [[data]] entry"),
        (('op = "set"', 'op = "set"\ncolour = "red"'), "unknown field 'colour'"),
        (('op = "set"', 'op = "replace"'), "needs find"),
    ],
)
def test_bad_patch_is_refused(change, expected):
    old, new = change
    assert old in GOOD
    found = errs(GOOD.replace(old, new))
    assert any(expected in e for e in found), found


def test_revision_is_a_whole_number():
    ok = GOOD.replace('id = "sample"', 'id = "sample"\nrevision = 2')
    assert errs(ok) == []
    for bad in ("-1", '"2"', "1.5", "true"):
        text = GOOD.replace('id = "sample"', f'id = "sample"\nrevision = {bad}')
        assert any("revision" in e for e in errs(text)), bad


def test_data_entries_are_refused():
    text = GOOD + '\n[[data]]\nid = "d"\nrecord = "r"\nfield = "f"\nexpect = "a"\nset = "b"\n'
    assert any("text only" in e for e in errs(text))


def test_game_text_line_break_as_two_characters_is_fine():
    assert errs(GOOD.replace('value = "New"', 'value = "a\\\\nb"')) == []


def repo(tmp_path: Path, patches: dict[str, str], opt_in: str = "[]") -> Path:
    (tmp_path / "patches").mkdir()
    for name, text in patches.items():
        (tmp_path / "patches" / name).write_text(text, encoding="utf-8")
    (tmp_path / "patch-repo.toml").write_text(
        f'schema = 1\nname = "T"\ndescription = "T."\nopt_in = {opt_in}\n', encoding="utf-8"
    )
    return tmp_path


def test_two_patches_may_not_change_one_key(tmp_path):
    other = GOOD.replace('id = "sample"', 'id = "other"')
    root = repo(tmp_path, {"sample.patch.toml": GOOD, "other.patch.toml": other})
    problems = validate.check_repo(root)
    assert any("also changed by" in e for e in sum(problems.values(), []))


def test_opt_in_must_name_a_patch(tmp_path):
    root = repo(tmp_path, {"sample.patch.toml": GOOD}, opt_in='["nope"]')
    assert any("not a patch" in e for e in validate.check_repo(root)["patch-repo.toml"])


def test_other_files_in_patches_are_refused(tmp_path):
    root = repo(tmp_path, {"sample.patch.toml": GOOD, "notes.txt": "x"})
    assert "patches/notes.txt" in validate.check_repo(root)


def test_render_round_trips_awkward_text():
    value = 'He said "hi" \\n C:\\path <EM4>x</EM4> é'
    text = new_patch.render(
        pid="p", title='T "q"', description="D", key="k", op="replace",
        value=value, find="a\\nb", sha=SHA,
    )
    p = tomllib.loads(text)
    assert p["loc"][0]["value"] == value
    assert p["loc"][0]["find"] == "a\\nb"
    assert p["title"] == 'T "q"'
    assert validate.check_patch("p.patch.toml", text)[0] == []


def test_add_opt_in_keeps_the_file_and_sorts(tmp_path):
    (tmp_path / "patch-repo.toml").write_text(
        '# note\nschema = 1\nname = "T"\ndescription = "T."\nopt_in = ["zed"]\n', encoding="utf-8"
    )
    new_patch.add_opt_in(tmp_path, "abc")
    new_patch.add_opt_in(tmp_path, "abc")
    text = (tmp_path / "patch-repo.toml").read_text(encoding="utf-8")
    assert text.startswith("# note\n")
    assert tomllib.loads(text)["opt_in"] == ["abc", "zed"]


def issue(**over: str) -> str:
    f = {
        "Kind": "Rename or label (starts switched off)",
        "Text key": "items_commodities_carinite_pure",
        "Current text, or its SHA-256": "Carinite (Pure)",
        "Change": "set (replace the whole text)",
        "Words to replace": "_No response_",
        "New text": "!! Carinite (Pure) !!",
        "Short title": "Pure Carinite stands out",
        "Patch id": "_No response_",
        "Why": "Easy to miss in a full inventory.",
        "Source": "_No response_",
        "First game version": "_No response_",
    }
    f.update(over)
    return "\n\n".join(f"### {k}\n\n{v}" for k, v in f.items())


def test_issue_becomes_a_valid_patch():
    pid, text, opt_in = issue_to_patch.build(issue(), "7")
    assert pid == "pure-carinite-stands-out"
    assert opt_in is True
    p = tomllib.loads(text)
    assert p["loc"][0]["expect_sha256"] == SHA
    assert p["loc"][0]["value"] == "!! Carinite (Pure) !!"
    assert text.startswith("# From issue #7.\n")
    assert validate.check_patch(f"{pid}.patch.toml", text)[0] == []


def test_issue_may_give_the_hash_instead_of_the_text():
    _, text, _ = issue_to_patch.build(issue(**{"Current text, or its SHA-256": SHA.upper()}), "7")
    assert tomllib.loads(text)["loc"][0]["expect_sha256"] == SHA


def test_issue_fix_is_not_opt_in():
    assert issue_to_patch.build(issue(Kind="Fix (a mistake in the game's text)"), "7")[2] is False


@pytest.mark.parametrize(
    ("over", "expected"),
    [
        ({"Text key": "a b"}, "Text key"),
        ({"New text": "_No response_"}, "New text is empty"),
        ({"Change": "replace (some words inside the text)"}, "Words to replace is empty"),
        ({"Patch id": "../../etc"}, "Patch id may use only"),
        ({"Patch id": "pure-carinite"}, "exists already"),
        ({"New text": "a\nb"}, "line break"),
        ({"First game version": "latest"}, "First game version"),
    ],
)
def test_issue_is_refused_with_a_reason(over, expected):
    with pytest.raises(issue_to_patch.Refused, match=expected):
        issue_to_patch.build(issue(**over), "7")


def test_issue_text_cannot_inject_toml():
    evil = 'x"\n[[data]]\nid = "d"'
    with pytest.raises(issue_to_patch.Refused):
        issue_to_patch.build(issue(**{"New text": evil}), "7")
    _, text, _ = issue_to_patch.build(issue(**{"Short title": 'T" \nid = "z', "Patch id": "safe"}), "7")
    p = tomllib.loads(text)
    assert p["id"] == "safe" and "data" not in p


OPTS = f"""
schema = 2
id = "cave"
title = "Cave"
description = "Two options."
min_app = "1.9.0"

[[options]]
id = "short"
title = "Short names"

[[options]]
id = "mark"
title = "Mark"
default = false

[[loc]]
id = "s"
option = "short"
key = "k1"
op = "set"
value = "S"
expect_sha256 = "{SHA}"

[[loc]]
id = "m"
option = "mark"
key = "k2"
op = "set"
value = "M"
expect_sha256 = "{SHA}"
"""


def test_a_patch_with_options_passes_as_patch2():
    assert errs(OPTS, "cave.patch2.toml") == []


@pytest.mark.parametrize(
    ("name", "change", "expected"),
    [
        ("cave.patch.toml", None, "need a .patch2.toml file"),
        ("cave.patch2.toml", ('min_app = "1.9.0"\n', ""), "min_app is required"),
        ("cave.patch2.toml", ('min_app = "1.9.0"', 'min_app = "1.8.0"'), "1.9.0 or later"),
        ("cave.patch2.toml", ("schema = 2", "schema = 1"), "schema must be 2"),
        ("cave.patch2.toml", ('option = "mark"', 'option = "nope"'), "not one of this file's"),
        ("cave.patch2.toml", ('id = "mark"', 'id = "short"'), "id is used twice"),
        ("cave.patch2.toml", ('option = "mark"\n', ""), "option mark: no entry uses it"),
        ("cave.patch2.toml", ('default = false', 'default = "no"'), "true or false"),
    ],
)
def test_options_rules(name, change, expected):
    text = OPTS if change is None else OPTS.replace(*change)
    found = errs(text, name)
    assert any(expected in e for e in found), found


def test_one_id_in_both_files_is_refused(tmp_path):
    plain = GOOD.replace('id = "sample"', 'id = "cave"').replace('key = "some_key"', 'key = "k9"')
    root = repo(tmp_path, {"cave.patch.toml": plain, "cave.patch2.toml": OPTS})
    problems = validate.check_repo(root)
    assert any("also the id of" in e for e in sum(problems.values(), [])), problems
