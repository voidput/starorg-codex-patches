---
name: review-patch
description: Review a patch file or a pull request in this repository against the repository rules, and report what is wrong or unverified. Use when asked to review, check or approve a patch or a pull request that adds one.
---

# Review a patch

Report findings; do not fix the patch unless asked. Never approve or merge a pull request
yourself: that is the maintainer's call.

## Steps

1. Get the change: `gh pr diff <n>` or read the file. Anything outside `patches/` and
   `patch-repo.toml` in a patch pull request is a finding.
2. Run `python3 scripts/validate.py` on the branch and quote its output. Run
   `scripts/check_with_app.sh` when `starorg-codex` is installed.
3. For each `[[loc]]` entry check, and say for each whether you **verified** it or could not:
   - **Key exists** in the current LIVE text and is the thing the title says it is.
   - **Guard matches**: `printf '%s' "<original text>" | sha256sum` equals `expect_sha256`.
     Without the original text you cannot verify this: say so.
   - **For `op = "add"`** (no hash): the key is **absent** from stock LIVE
     (`starorg-codex dev extract ... Data/Localization/english/global.ini`, then
     `grep -a -i -c -E '^@?<key>[=,]'` prints 0; an installed, enhanced file proves nothing),
     and the value matches the sibling keys the description names.
   - **New text**: true, one line, no adverts or links, original name still in it for a
     rename, short enough for a list row, no markup tags in names unless shown to work.
   - **No game prose** in the file, the description or the pull request text.
4. **Kind**: a rename or label is in `opt_in`; a fix has a `reference` you opened, and the
   page says what the patch says. An `add` that follows sibling keys is a fix without a link:
   check the keys it names instead.
5. **Clash**: no other patch changes the same key (`grep -rn "<key>" patches/`).
6. A pull request from the *Patch from issue* workflow has not run **Validate**: say that it
   must be closed and reopened before merge.

## Report

Lead with a verdict in one line (ready, or what blocks it). Then findings, most serious
first, each with the file and entry id. End with what was not checked, including "not seen
in the game" when that is so.
