## What changes

<!-- Which text, and what it reads after the patch. -->

## Why

<!-- For a fix: a link that confirms the right text. For an `add` that follows the game's own
sibling keys: those keys, and the build where the key is absent. For a rename or label: who it helps. -->

## Checks

- [ ] `python3 scripts/validate.py` passes
- [ ] The key and the current text were read from the game (StarOrg Codex -> Strings), not guessed
- [ ] The patch holds no passage of the game's text: guards are `expect_sha256` (an `add` has none)
- [ ] A rename or label is listed in `opt_in` in `patch-repo.toml`
- [ ] Seen in the game, or says "not checked in the game" above
