---
name: add-patch
description: Write a new text patch for this repository from a text key and a wanted change, check it and prepare a pull request. Use when someone asks to add, propose or write a patch, rename or label an item, or fix a mistake in the game's text.
---

# Add a patch

## What you need first

Ask for whatever is missing. Do not guess any of these.

1. **Key**: the `global.ini` key, exact.
2. **Current text**: what the game has for that key today, exact (line breaks as the two
   characters `\n`). If the person has a game install, read it:
   `grep -a -m1 "^<key>=" "<install>/LIVE/Data/Localization/english/global.ini"`. That file
   may already be enhanced by the app; prefer the *original* text from the app's Strings
   screen. If the text is long, take only its SHA-256.
3. **The change**: the whole new text (`set`), or the words to replace (`replace`), or text
   to add (`append`, `prepend`).
4. **Kind**: a fix (needs a source link) or a rename/label (opt-in).

**Missing string** (the game shows a raw `@key`): there is no current text. Show the key is
absent from stock first: `starorg-codex dev extract --channel LIVE --out <tmp>
Data/Localization/english/global.ini`, then `grep -a -i -c -E '^@?<key>[=,]' <tmp>/global.ini`
must print 0 (an installed `global.ini` may be enhanced: absence there proves nothing about
stock). Take the wording from the game's sibling keys (`grep -a -i '^<common prefix>'`); if
none fits, ask for a source. Then use `--op add` below.

## Steps

1. Check that no patch changes the key already: `grep -rn "<key>" patches/`.
2. Pick an id: short, lower case, words joined by `-`. It is also the file name.
3. Write the file with the script (never by hand for the hash):

   ```sh
   python3 scripts/new_patch.py --id <id> --title "<title>" --description "<why>" \
     --key <key> --current "<current text>" --value "<new text>" \
     [--op replace --find "<words>"] [--reference <https link>] [--game-min 4.10.0] [--opt-in]
   ```

   Use `--current-sha256 <hash>` in place of `--current` when you only have the hash.
   For a missing string: `--op add --value "<text>"` and no `--current`; it writes
   `patches/<id>.patch2.toml` with `min_app = "1.11.0"` and no hash. Not `--opt-in`.
4. For a fix, open the source link and confirm it says what the patch says. Put a one-line
   comment above the entry naming the source, as the existing patches do. For an `add`
   that follows sibling keys, name those keys in the description and the comment instead.
5. Run `python3 scripts/validate.py`. Fix what it reports. Run
   `scripts/check_with_app.sh` when `starorg-codex` is on the PATH.
6. Tell the person how to try it: StarOrg Codex -> Patches -> Import the file, Apply, start
   the game.
7. Only when asked: branch `patch/<id>`, commit `feat(patch): <id>`, push, and open a pull
   request with the template filled in. State plainly whether it was seen in the game.

## Things that go wrong

- **Guard does not match**: the current text was copied from an enhanced file, or with a
  trailing space or a real line break. Get the original text again.
- **Rename hides meaning**: keep the original name inside the new one
  (`!! Carinite (Pure) !!`, not `GOOD STUFF`), so search and other tools still find it.
- **Colour or markup tags** (`<EM4>` and the like) are only known to work in some places.
  Do not use them in item or commodity names unless the person has seen it work in the game.
- **Long rows**: inventory and kiosk rows cut long names. Keep additions short.
