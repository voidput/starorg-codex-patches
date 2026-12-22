#!/usr/bin/env python3
"""Turn a "Propose a patch" issue into a patch file.

Used by `.github/workflows/patch-from-issue.yml`. Reads the issue from the environment
(`ISSUE_BODY`, `ISSUE_NUMBER`), writes `patches/<id>.patch.toml` (`<id>.patch2.toml` for
an `add`), adds the id to `opt_in`
when the issue says it is a rename or label, and prints the id.

The issue body is untrusted text. It is only ever parsed as form fields and written as
TOML strings; nothing from it is run or used as a path beyond the checked id.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from new_patch import OPS, ROOT, add_opt_in, file_name, render, sha256_of, slug  # noqa: E402

ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,60}$")
SHA_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def fields(body: str) -> dict[str, str]:
    """Issue form answers by heading. GitHub renders each as `### Label` and the answer."""
    out: dict[str, str] = {}
    label = None
    lines: list[str] = []

    def flush() -> None:
        if label is not None:
            v = "\n".join(lines).strip()
            out[label] = "" if v == "_No response_" else v

    for line in body.replace("\r\n", "\n").split("\n"):
        if line.startswith("### "):
            flush()
            label, lines = line[4:].strip().lower(), []
        elif label is not None:
            lines.append(line)
    flush()
    return out


def unfence(v: str) -> str:
    """Drop a code fence GitHub adds for `render:` fields, keeping the text inside."""
    m = re.match(r"^```[^\n]*\n(.*?)\n?```$", v, flags=re.S)
    return m.group(1) if m else v


class Refused(Exception):
    pass


def build(body: str, number: str) -> tuple[str, str, bool]:
    """(patch id, file text, opt-in) for an issue, or `Refused` with the reason."""
    f = fields(body)

    def get(label: str) -> str:
        return unfence(f.get(label, "")).strip("\n")

    key = get("text key").strip()
    if not key or re.search(r"[\s=]", key):
        raise Refused("Text key is empty or holds spaces or '='.")

    op = (get("change").split() or ["set"])[0].lower()
    if op not in OPS:
        raise Refused(f"Change must be one of {', '.join(OPS)}.")

    current = get("current text, or its sha-256")
    if op == "add":
        if current.strip():
            raise Refused(
                "Change is add, but Current text is filled. add is for a key the game never "
                "wrote, so there is no current text: leave it empty."
            )
        sha = ""
    elif not current:
        raise Refused("Current text is empty.")
    else:
        sha = current.strip().lower() if SHA_RE.match(current.strip()) else sha256_of(current)

    value = get("new text")
    find = get("words to replace")
    if op == "replace" and not find:
        raise Refused("Change is replace, but Words to replace is empty.")
    if op in ("set", "add") and not value:
        raise Refused("New text is empty.")
    if op == "add" and find:
        raise Refused("Change is add, but Words to replace is filled: add writes the whole text.")
    if op == "add" and not re.match(r"^[A-Za-z0-9_.-]+$", key.removeprefix("@")):
        raise Refused("For add, Text key must be a plain key: letters, digits, _, - and . only.")
    for name, v in (("New text", value), ("Words to replace", find)):
        if "\n" in v:
            raise Refused(f"{name} holds a line break. Write \\n where the game text has one.")

    title = get("short title").strip()
    if not title:
        raise Refused("Short title is empty.")
    pid = get("patch id").strip() or slug(title)
    if not ID_RE.match(pid):
        raise Refused("Patch id may use only letters, digits, - and _ (60 at most).")
    if any((ROOT / "patches" / f"{pid}{suffix}").exists() for suffix in (".patch.toml", ".patch2.toml")):
        raise Refused(f"A patch with the id {pid} exists already. Pick another id.")

    why = " ".join(get("why").split())
    reference = get("source").strip().split()[0] if get("source").strip() else ""
    if reference and not re.match(r"^https://\S+$", reference):
        reference = ""
    game_min = get("first game version").strip()
    if game_min and not re.match(r"^\d+(\.\d+){1,3}$", game_min):
        raise Refused("First game version must look like 4.10.0.")
    opt_in = get("kind").lower().startswith("rename")

    text = render(
        pid=pid, title=title, description=why or title, key=key, op=op, value=value,
        sha=sha, find=find or None, reference=reference, game_min=game_min,
        comment=f"From issue #{number}.",
    )
    return pid, text, opt_in


def main() -> int:
    body = os.environ.get("ISSUE_BODY", "")
    number = os.environ.get("ISSUE_NUMBER", "0")
    if not number.isdigit():
        print("ISSUE_NUMBER is not a number", file=sys.stderr)
        return 2
    try:
        pid, text, opt_in = build(body, number)
    except Refused as e:
        print(str(e), file=sys.stderr)
        return 1
    op = (fields(body).get("change", "").split() or ["set"])[0].lower()
    (ROOT / "patches" / file_name(pid, op)).write_text(text, encoding="utf-8")
    if opt_in:
        add_opt_in(ROOT, pid)
    print(pid)
    return 0


if __name__ == "__main__":
    sys.exit(main())
