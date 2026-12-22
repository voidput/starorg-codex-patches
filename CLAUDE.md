# Rules for agents in this repository

This repository holds text patches for Star Citizen, read by StarOrg Codex. Everything here
ends up in other people's game text, so be exact and never guess.

## Hard rules

- **Never invent a key, a current text or a hash.** The key and the game's current text come
  from the person, from a `global.ini` they point you to, or from the StarOrg Codex Strings
  screen. If you do not have them, ask.
- **Compute `expect_sha256` with the script** (`scripts/new_patch.py --current ...`) or
  `printf '%s' "<text>" | sha256sum`. Never type one from memory.
- **`op = "add"` only for a key stock lacks**, shown absent in an unenhanced `global.ini`
  (CONTRIBUTING.md, "Adding a string the game never wrote"). It has no hash and lives in a
  `.patch2.toml` with `min_app = "1.11.0"`.
- **Text only.** No `[[data]]`, no `fill_name`, no `requires`.
- **Do not paste the game's prose into the repository**, into a pull request or into an
  issue. Short names are fine. For long text use `op = "replace"` with the few words that
  change.
- **A rename or label goes in `opt_in`** in `patch-repo.toml`. A fix does not, and needs a
  `reference` link that you have opened and that says what the patch says. An `add` whose
  text follows the game's own sibling keys needs no link: it names those keys instead.
- **One patch per pull request**, one patch per key.
- **Run `python3 scripts/validate.py` before you say a patch is done**, and report its
  output as it is. Run `scripts/check_with_app.sh` too when `starorg-codex` is installed.
- **Say what was not checked.** If nobody looked at the result in the game, the pull request
  says "not checked in the game".
- Never push to `main`. Never force-push. Commit and push only when the person asks.
- Do not add an AI attribution line to commits or pull requests.
- Do not edit `scripts/` or `.github/` as part of adding a patch.

## Layout

- `patches/<id>.patch.toml`: one patch each. The file name is the id.
- `patches/<id>.patch2.toml`: a patch with options (schema 2, `min_app`); older apps skip it.
- `patch-repo.toml`: repository name and the `opt_in` list.
- `scripts/validate.py`: the repository rules. `scripts/new_patch.py`: writes a patch.
  `scripts/issue_to_patch.py`: the same from an issue form (used by the workflow).
  `scripts/check_with_app.sh`: the app's own parser.
- `tests/`: `uv run --with pytest pytest` (or `python3 -m pytest`).

## Skills

- `add-patch`: write a new patch from a key and a wanted text, check it, open a pull request.
- `review-patch`: review a patch file or a pull request against the rules.

Full rules and the format: [CONTRIBUTING.md](CONTRIBUTING.md).
