#!/usr/bin/env python3
"""Check every patch in this repository against the repository rules.

Standard library only (Python 3.11+). Run from the repository root:

    python3 scripts/validate.py

Exit code 0 when everything passes, 1 when anything fails. The app's own parser has the
last word on the file format: `scripts/check_with_app.sh` runs it in CI. This script
checks the rules that are specific to a patch repository and gives quicker, clearer errors.
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PATCH_LIMIT = 256 * 1024  # bytes per file, as in the app
REPO_FILES_LIMIT = 500
REPO_BYTES_LIMIT = 8 * 1024 * 1024

ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
VERSION_RE = re.compile(r"^\d+(\.\d+){1,3}$")

FILE_KEYS = {
    "schema", "id", "revision", "title", "description", "reference", "builds", "loc", "data",
    "min_app", "options",
}
# A file with options (schema 2) is named <id>.patch2.toml and carries min_app: app 1.8.0 and
# older take only <id>.patch.toml from a repository and never see it, so it is no error there.
SUFFIX = ".patch.toml"
SUFFIX2 = ".patch2.toml"
MIN_APP_FOR_OPTIONS = (1, 9, 0)
APP_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
OPTION_KEYS = {"id", "title", "description", "default"}
BUILDS_KEYS = {"game_min", "game_max", "change_min", "change_max"}
LOC_KEYS = {
    "id", "key", "op", "value", "find", "from", "from_part", "separator",
    "requires", "expect_sha256", "optional", "fill_name", "option",
}
OPS = {"set", "append", "prepend", "replace", "append_from"}
FROM_PARTS = {"generated", "stock", "final"}
REPO_KEYS = {"schema", "name", "description", "homepage", "opt_in"}


def bad_text(s: str) -> str | None:
    """Why a value cannot be written as one line of global.ini, or None."""
    for ch in s:
        if ch in "\r\n":
            return "holds a real line break; write the two characters \\n instead"
        if ord(ch) < 0x20 or ord(ch) == 0x7F:
            return f"holds the control character U+{ord(ch):04X}"
    return None


def check_patch(name: str, text: str) -> tuple[list[str], dict | None]:
    """Errors for one patch file, and the parsed file when it could be read."""
    try:
        p = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        return [f"not valid TOML: {e}"], None

    errs: list[str] = []
    for k in sorted(set(p) - FILE_KEYS):
        errs.append(f"unknown field {k!r}")
    v2 = name.endswith(SUFFIX2)
    want = 2 if v2 else 1
    if p.get("schema") != want:
        errs.append(
            f"schema must be {want} in a {SUFFIX2 if v2 else SUFFIX} file, found {p.get('schema')!r}"
        )
    uses_v2 = "options" in p or "min_app" in p or any(
        isinstance(l, dict) and "option" in l for l in p.get("loc", []) if isinstance(p.get("loc"), list)
    )
    if uses_v2 and not v2:
        errs.append(f"options, option and min_app need a {SUFFIX2} file with schema = 2 (older apps cannot read them)")
    if v2:
        m = p.get("min_app")
        if not isinstance(m, str) or not APP_VERSION_RE.match(m):
            errs.append("min_app is required in a .patch2.toml file: the oldest app version that reads it, such as 1.9.0")
        elif tuple(int(x) for x in m.split(".")) < MIN_APP_FOR_OPTIONS:
            errs.append(f"min_app must be {'.'.join(map(str, MIN_APP_FOR_OPTIONS))} or later: older apps cannot read options")
    options = p.get("options", [])
    option_ids: set[str] = set()
    if not isinstance(options, list):
        errs.append("options must be a list of [[options]] tables")
        options = []
    for i, o in enumerate(options):
        who = o.get("id") if isinstance(o, dict) and isinstance(o.get("id"), str) else f"options[{i}]"
        if not isinstance(o, dict):
            errs.append(f"{who}: must be a table")
            continue
        for k in sorted(set(o) - OPTION_KEYS):
            errs.append(f"option {who}: unknown field {k!r}")
        if not isinstance(o.get("id"), str) or not ID_RE.match(o["id"]):
            errs.append(f"option {who}: id is required (letters, digits, - and _)")
        elif o["id"] in option_ids:
            errs.append(f"option {who}: id is used twice")
        else:
            option_ids.add(o["id"])
        if not isinstance(o.get("title"), str) or not o["title"].strip():
            errs.append(f"option {who}: title is required")
        if "description" in o and not isinstance(o["description"], str):
            errs.append(f"option {who}: description must be text")
        if "default" in o and not isinstance(o["default"], bool):
            errs.append(f"option {who}: default must be true or false")

    rev = p.get("revision", 0)
    if isinstance(rev, bool) or not isinstance(rev, int) or not 0 <= rev <= 0xFFFFFFFF:
        errs.append("revision must be a whole number, 0 or more")

    pid = p.get("id")
    if not isinstance(pid, str) or not ID_RE.match(pid):
        errs.append("id must be non-empty and use only letters, digits, - and _")
    elif name not in (f"{pid}{SUFFIX}", f"{pid}{SUFFIX2}"):
        errs.append(f"file name must be {pid}{SUFFIX2 if v2 else SUFFIX} to match the id")

    for field in ("title", "description"):
        if not isinstance(p.get(field), str) or not p[field].strip():
            errs.append(f"{field} is required")

    builds = p.get("builds", {})
    if not isinstance(builds, dict):
        errs.append("builds must be a table")
        builds = {}
    for k in sorted(set(builds) - BUILDS_KEYS):
        errs.append(f"builds: unknown field {k!r}")
    for k in ("game_min", "game_max"):
        v = builds.get(k, "")
        if v and not (isinstance(v, str) and VERSION_RE.match(v)):
            errs.append(f"builds.{k}: {v!r} is not a game version such as 4.10.0")

    if "data" in p:
        errs.append("patches from a repository may change text only: remove [[data]]")

    loc = p.get("loc", [])
    if not isinstance(loc, list) or not loc:
        errs.append("at least one [[loc]] entry is required")
        loc = []

    seen_ids: set[str] = set()
    seen_keys: set[str] = set()
    for i, l in enumerate(loc):
        who = l.get("id") or f"loc[{i}]"
        if not isinstance(l.get("id"), str) or not ID_RE.match(l["id"]):
            errs.append(f"{who}: id is required (letters, digits, - and _)")
        elif l["id"] in seen_ids:
            errs.append(f"{who}: id is used twice in this file")
        else:
            seen_ids.add(l["id"])

        for k in sorted(set(l) - LOC_KEYS):
            errs.append(f"{who}: unknown field {k!r}")

        key = l.get("key")
        if not isinstance(key, str) or not key or re.search(r"[\s=]", key):
            errs.append(f"{who}: key is required and holds no spaces or '='")
        elif key.lower() in seen_keys:
            errs.append(f"{who}: key {key} is changed twice in this file")
        else:
            seen_keys.add(key.lower())

        op = l.get("op")
        if op not in OPS:
            errs.append(f"{who}: op must be one of {sorted(OPS)}")
            continue

        def need(field: str) -> None:
            if not isinstance(l.get(field), str):
                errs.append(f"{who}: op {op!r} needs {field}")

        if op in ("set", "append", "prepend"):
            need("value")
        elif op == "replace":
            need("find")
            need("value")
            if l.get("find") == "":
                errs.append(f"{who}: find must not be empty")
        elif op == "append_from":
            need("from")

        if op == "set" and l.get("value") == "":
            errs.append(f"{who}: value must not be empty")
        if l.get("from_part", "generated") not in FROM_PARTS:
            errs.append(f"{who}: from_part must be one of {sorted(FROM_PARTS)}")

        if l.get("fill_name"):
            errs.append(f"{who}: fill_name is not allowed in a repository patch")
        if "requires" in l:
            errs.append(f"{who}: requires names a [[data]] entry, which a repository patch cannot have")

        sha = l.get("expect_sha256")
        if sha is None:
            errs.append(
                f"{who}: expect_sha256 is required (the SHA-256 of the game's current text, "
                "so the patch retires when CIG changes the line)"
            )
        elif not isinstance(sha, str) or not SHA_RE.match(sha):
            errs.append(f"{who}: expect_sha256 must be 64 lower-case hex digits")

        if "optional" in l and not isinstance(l["optional"], bool):
            errs.append(f"{who}: optional must be true or false")

        if "option" in l and l["option"] not in option_ids:
            errs.append(f"{who}: option {l['option']!r} is not one of this file's [[options]]")

        for field in ("value", "find", "separator"):
            v = l.get(field)
            if isinstance(v, str) and (why := bad_text(v)):
                errs.append(f"{who}: {field} {why}")

    used = {l.get("option") for l in loc if isinstance(l, dict)}
    for o in sorted(option_ids - used):
        errs.append(f"option {o}: no entry uses it")

    return errs, p


def check_repo(root: Path) -> dict[str, list[str]]:
    """All problems, by file name. An empty dict means the repository passes."""
    problems: dict[str, list[str]] = {}

    def add(name: str, msg: str) -> None:
        problems.setdefault(name, []).append(msg)

    patch_dir = root / "patches"
    files = sorted(patch_dir.iterdir()) if patch_dir.is_dir() else []
    ids: dict[str, str] = {}
    keys: dict[str, str] = {}
    total = 0
    count = 0

    for path in files:
        name = path.name
        if path.is_dir() or not (name.endswith(SUFFIX) or name.endswith(SUFFIX2)):
            add(f"patches/{name}", "only *.patch.toml and *.patch2.toml files belong in patches/")
            continue
        count += 1
        size = path.stat().st_size
        total += size
        if size > PATCH_LIMIT:
            add(f"patches/{name}", f"larger than {PATCH_LIMIT} bytes")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            add(f"patches/{name}", "not valid UTF-8")
            continue
        errs, p = check_patch(name, text)
        for e in errs:
            add(f"patches/{name}", e)
        if not p:
            continue
        if isinstance(p.get("id"), str):
            if p["id"] in ids:
                add(f"patches/{name}", f"id {p['id']} is also the id of {ids[p['id']]}")
            ids[p["id"]] = name
        for l in p.get("loc", []) if isinstance(p.get("loc"), list) else []:
            k = l.get("key")
            if not isinstance(k, str):
                continue
            other = keys.get(k.lower())
            if other and other != name:
                add(f"patches/{name}", f"key {k} is also changed by {other}; one patch per key")
            keys.setdefault(k.lower(), name)

    if count > REPO_FILES_LIMIT:
        add("patches/", f"more than {REPO_FILES_LIMIT} patch files")
    if total > REPO_BYTES_LIMIT:
        add("patches/", f"more than {REPO_BYTES_LIMIT} bytes in total")

    meta = root / "patch-repo.toml"
    if not meta.is_file():
        add("patch-repo.toml", "missing")
        return problems
    try:
        m = tomllib.loads(meta.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        add("patch-repo.toml", f"not valid TOML: {e}")
        return problems
    for k in sorted(set(m) - REPO_KEYS):
        add("patch-repo.toml", f"unknown field {k!r}")
    if m.get("schema") != 1:
        add("patch-repo.toml", "schema must be 1")
    for field in ("name", "description"):
        if not isinstance(m.get(field), str) or not m[field].strip():
            add("patch-repo.toml", f"{field} is required")
    opt_in = m.get("opt_in", [])
    if not isinstance(opt_in, list) or not all(isinstance(x, str) for x in opt_in):
        add("patch-repo.toml", "opt_in must be a list of patch ids")
    else:
        for x in opt_in:
            if x not in ids:
                add("patch-repo.toml", f"opt_in names {x!r}, which is not a patch in patches/")
        if len(set(opt_in)) != len(opt_in):
            add("patch-repo.toml", "opt_in lists a patch twice")
    return problems


def main() -> int:
    problems = check_repo(ROOT)
    if not problems:
        n = len(list((ROOT / "patches").glob("*.patch.toml"))) + len(list((ROOT / "patches").glob("*.patch2.toml")))
        print(f"ok: {n} patch file(s) pass")
        return 0
    for name, errs in sorted(problems.items()):
        for e in errs:
            print(f"{name}: {e}")
    print(f"\n{sum(len(e) for e in problems.values())} problem(s)", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
