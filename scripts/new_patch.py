#!/usr/bin/env python3
"""Write a new patch file from a key, the game's current text and the new text.

Standard library only (Python 3.11+). Examples, from the repository root:

    # Rename a line (the usual case)
    python3 scripts/new_patch.py \
        --id pure-carinite --title "Pure Carinite stands out" \
        --description "Renames 'Carinite (Pure)' so it is easy to spot." \
        --key items_commodities_carinite_pure \
        --current "Carinite (Pure)" --value "!! Carinite (Pure) !!" --opt-in

    # Replace a few words inside a long text, without putting CIG's text in the repository
    python3 scripts/new_patch.py --id some-typo --title "..." --description "..." \
        --key some_mission_desc --current-sha256 <64 hex> \
        --op replace --find "recieve" --value "receive"

    # Write a key the game references but never wrote (it shows the raw @key): no current
    # text, so no hash; the guard is that stock lacks the key
    python3 scripts/new_patch.py --id some-prompt --title "..." --description "..." \
        --key some_key_the_game_lacks --op add --value "The text"

`--current` is the line exactly as the game has it today (the part after `=` in
`global.ini`, with `\\n` kept as the two characters backslash and n). Only its SHA-256 is
written to the file. With `--op add` there is no current text: leave out `--current`, and
the file is a `.patch2.toml` with `min_app = "1.11.0"` (older apps refuse the op). The same module turns an accepted issue into a patch
(`scripts/issue_to_patch.py`).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPS = ("set", "append", "prepend", "replace", "add")
# The first app release that reads op "add"; older ones refuse it as an unknown op.
MIN_APP_FOR_ADD = "1.11.0"


def file_name(pid: str, op: str) -> str:
    """The patch file name: `add` needs the schema 2 form, which older apps never read."""
    return f"{pid}.patch2.toml" if op == "add" else f"{pid}.patch.toml"


def toml_str(s: str) -> str:
    """A TOML basic string. JSON escaping is valid TOML once DEL is escaped too."""
    return json.dumps(s, ensure_ascii=False).replace("\x7f", "\\u007F")


def sha256_of(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def slug(s: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "-", s.strip().lower()).strip("-")
    return s[:60].strip("-")


def render(
    *,
    pid: str,
    title: str,
    description: str,
    key: str,
    op: str,
    value: str,
    sha: str = "",
    find: str | None = None,
    reference: str = "",
    game_min: str = "",
    optional: bool = False,
    comment: str = "",
) -> str:
    """The text of a one-entry patch file. An `add` entry has no hash and needs schema 2."""
    out: list[str] = []
    for line in comment.splitlines():
        out.append(f"# {line}".rstrip())
    out += [
        "schema = 2" if op == "add" else "schema = 1",
        f"id = {toml_str(pid)}",
        f"title = {toml_str(title)}",
        f"description = {toml_str(description)}",
    ]
    if op == "add":
        out.append(f"min_app = {toml_str(MIN_APP_FOR_ADD)}")
    if reference:
        out.append(f"reference = {toml_str(reference)}")
    if game_min:
        out.append(f"builds = {{ game_min = {toml_str(game_min)} }}")
    out += [
        "",
        "[[loc]]",
        f"id = {toml_str(slug(key) or 'entry')}",
        f"key = {toml_str(key)}",
        f"op = {toml_str(op)}",
    ]
    if op == "replace":
        out.append(f"find = {toml_str(find or '')}")
    out.append(f"value = {toml_str(value)}")
    if op != "add":
        out.append(f"expect_sha256 = {toml_str(sha)}")
    if optional and op != "add":
        out.append("optional = true")
    return "\n".join(out) + "\n"


def add_opt_in(root: Path, pid: str) -> None:
    """Add `pid` to `opt_in` in patch-repo.toml, keeping the rest of the file as it is."""
    path = root / "patch-repo.toml"
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^opt_in\s*=\s*\[(.*?)\]", text, flags=re.S | re.M)
    if not m:
        text = text.rstrip("\n") + f"\nopt_in = [{toml_str(pid)}]\n"
    else:
        items = re.findall(r'"([^"]*)"', m.group(1))
        if pid in items:
            return
        items.append(pid)
        new = "opt_in = [" + ", ".join(toml_str(i) for i in sorted(items)) + "]"
        text = text[: m.start()] + new + text[m.end() :]
    path.write_text(text, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--id", required=True, help="patch id; also the file name")
    ap.add_argument("--title", required=True)
    ap.add_argument("--description", required=True)
    ap.add_argument("--key", required=True, help="the global.ini key")
    cur = ap.add_mutually_exclusive_group()
    cur.add_argument("--current", help="the game's current text for the key (not with --op add)")
    cur.add_argument("--current-sha256", help="its SHA-256, when the text should not be typed here")
    ap.add_argument("--op", choices=OPS, default="set")
    ap.add_argument("--find", help="for --op replace: the words to replace")
    ap.add_argument("--value", required=True, help="the new text (or the text to add)")
    ap.add_argument("--reference", default="", help="a link that confirms the change")
    ap.add_argument("--game-min", default="", help="first game version it applies to, e.g. 4.10.0")
    ap.add_argument("--optional", action="store_true", help="the key may be absent in some builds")
    ap.add_argument("--opt-in", action="store_true", help="taste, not a fix: starts switched off")
    a = ap.parse_args()

    if a.op == "replace" and not a.find:
        ap.error("--op replace needs --find")
    if a.op == "add":
        if a.current is not None or a.current_sha256:
            ap.error("--op add takes no --current: stock has no text for the key")
        if a.find or a.optional:
            ap.error("--op add takes no --find or --optional")
        if not a.value:
            ap.error("--op add needs a --value that is not empty")
        sha = ""
    elif a.current is None and not a.current_sha256:
        ap.error("one of --current or --current-sha256 is required")
    else:
        sha = a.current_sha256 or sha256_of(a.current)
    path = ROOT / "patches" / file_name(a.id, a.op)
    for p in (path.with_name(f"{a.id}.patch.toml"), path.with_name(f"{a.id}.patch2.toml")):
        if p.exists():
            print(f"{p.relative_to(ROOT)} exists already", file=sys.stderr)
            return 1
    path.write_text(
        render(
            pid=a.id, title=a.title, description=a.description, key=a.key, op=a.op,
            value=a.value, sha=sha.lower(), find=a.find, reference=a.reference,
            game_min=a.game_min, optional=a.optional,
        ),
        encoding="utf-8",
    )
    if a.opt_in:
        add_opt_in(ROOT, a.id)
    print(f"wrote {path.relative_to(ROOT)}; now run: python3 scripts/validate.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
