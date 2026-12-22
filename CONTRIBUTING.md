# Contributing

Thank you for helping. A patch is a small TOML file; you do not need to know Rust or build
the app.

## The quick way: an issue

Open [Propose a patch](../../issues/new?template=patch.yml) and fill in the form. A maintainer
reads it and adds the `accepted` label; a workflow then writes the patch file and opens the
pull request. If the form cannot be turned into a patch, the workflow says why in a comment.

## The direct way: a pull request

You need Python 3.11 or newer. Nothing to install.

1. **Find the key and the current text.** In StarOrg Codex, open **Strings**, search for the
   text, and note the key and the *original* text. (Or look in
   `Data/Localization/english/global.ini` of a game install without enhancements applied.)
2. **Write the patch.**

   ```sh
   python3 scripts/new_patch.py \
     --id pure-carinite \
     --title "Pure Carinite stands out" \
     --description "Renames 'Carinite (Pure)' so it is easy to spot." \
     --key items_commodities_carinite_pure \
     --current "Carinite (Pure)" \
     --value "!! Carinite (Pure) !!" \
     --opt-in
   ```

   `--current` is used only to compute the guard (`expect_sha256`); it is not written to the
   file. For a long text, change a few words with `--op replace --find "..." --value "..."`.
   Leave out `--opt-in` for a fix. For a key the game never wrote, see
   [Adding a string the game never wrote](#adding-a-string-the-game-never-wrote).
3. **Check it.**

   ```sh
   python3 scripts/validate.py
   scripts/check_with_app.sh        # optional: needs the starorg-codex command-line tool
   ```
4. **Try it in the game** when you can: StarOrg Codex -> Patches -> Import the file, Apply,
   start the game. Say in the pull request whether you did.
5. **Open the pull request.** One patch per pull request.

## Rules

The validator enforces these; the reasons are here.

- **Text only.** No `[[data]]` entries and no `fill_name`. A repository patch may change what
  a line says, nothing else.
- **Every entry is guarded** with `expect_sha256`, the SHA-256 of the game's current text.
  When CIG changes the line, the patch retires instead of overwriting the new text. The one
  exception is `add` (below): its guard is that the key is absent, and it takes no hash.
- **None of the game's prose in this repository.** Short names are fine. For a description or
  a mission text, use `replace` with the few words that change, and the hash as the guard.
- **One patch per key** across the repository.
- **One line.** Where the game text has a line break, write the two characters `\n`
  (in TOML: `"first\\nsecond"`).
- **Fixes need a source**: a link in `reference` that confirms the right text. An `add` whose
  wording follows the game's own sibling keys needs none (below).
- **Renames and labels are opt-in**: list the id in `opt_in` in `patch-repo.toml`.
- **File name is the id**: `patches/<id>.patch.toml`, id in letters, digits, `-` and `_`.
  A patch with options is `patches/<id>.patch2.toml` (below); one id, one file.
- **Limits**: 256 KiB per file, 500 files, 8 MiB in all.

Not accepted: jokes at someone's expense, adverts, links, text that hides or misstates what
an item or a mission is, or anything that gives an advantage by misleading other players.

## The patch format

```toml
schema = 1
id = "name-fixes"                      # also the file name
title = "Item names CIG swapped"       # shown in the app's Patches list
description = "What it fixes and how you know."
reference = "https://starcitizen.tools/..."   # optional; expected for a fix
builds = { game_min = "4.10.0" }       # optional; game_max too

[[loc]]
id = "antium-helmet-jet"               # unique in the file
key = "item_Name_qrt_specialist_heavy_helmet_01_01_12"
op = "set"                             # set | replace | append | prepend | add (below)
value = "Antium Helmet Jet"
expect_sha256 = "b6305533..."          # SHA-256 of the game's current text
optional = true                        # optional: the key may be absent in some builds
```

Two patches here, `name-fixes` and `quest-items`, are copies of patches built into the app.
They carry `revision = N`: the app uses the copy in place of its own when the copy's revision
is higher, so raise `revision` by one whenever you change one of them. A built-in patch that
changes game data or fills names from data stays in the app only. Other patches need no
`revision`.

`replace` also takes `find = "..."`. The full format is the app's
[own patch format](https://github.com/voidput/starorg-codex/blob/main/docs/decisions/own-patch-format.md).

## Adding a string the game never wrote

Sometimes the game refers to a key that its `global.ini` never defines, and shows the raw key
on screen (`@ui_interactor_use_example_seat`). `op = "add"` writes that key. It needs
StarOrg Codex 1.11.0 or later; older apps refuse the op, so the file is a `.patch2.toml`:

```toml
schema = 2
id = "example-seat-prompt"
title = "Example seat prompt shows text, not a raw key"
description = "The game shows @ui_interactor_use_example_seat: the string was never written. The text follows the game's other seat prompts (Enter Pilot Seat, Enter Engineer Seat)."
min_app = "1.11.0"

[[loc]]
id = "example-seat"
key = "ui_interactor_use_example_seat"
op = "add"
value = "Enter Example Seat"
```

Or `python3 scripts/new_patch.py --id ... --title ... --description ... --key ... --op add --value "..."`
(no `--current`).

- **The guard is the absence.** While stock lacks the key, the entry adds it. Once CIG adds
  it, with any text, the entry stops by itself and the game's text wins. So `add` takes no
  `expect_sha256`, `find`, `from` or `optional`; the validator refuses them.
- **The key** is a plain one: letters, digits, `_`, `-` and `.`, as the game shows it after
  the `@` (no `,P` flag suffix).
- **The value** is one line, not empty, and holds no game variables (`~mission(...)`), no
  format specifiers (`%s`), no unbalanced `<EMn>` tags, no raw `@key` and no "placeholder".
  A literal `%` goes at the end or before `\n` or two spaces. The app drops a value that
  breaks these; the validator says so first.
- **Show the key is absent** in a game install without enhancements (the installed
  `global.ini` may be the app's enhanced copy). With the command-line tool:

  ```sh
  starorg-codex dev extract --channel LIVE --out /tmp/stock Data/Localization/english/global.ini
  grep -a -i -c -E '^@?<key>[=,]' /tmp/stock/global.ini      # 0: stock has no such key
  ```

  Or search the key on the app's **Strings** screen. Say in the pull request which build
  you checked.
- **It is a fix**, not a rename: it is not listed in `opt_in`. When the wording follows the
  game's own sibling keys (the other seat prompts, the other parts of one notification), those
  keys are the evidence and no `reference` link is needed: name them in `description` and in
  a comment above the entry (short names only, as always). When the wording cannot be read off
  the game's own text, it needs a `reference` like any other fix.

## Options

A patch can have parts a person switches on and off on their own, under the patch's own
switch in the app's Patches screen. Use them for one theme with separable choices (short
names, and a mark on the one that matters), not to bundle unrelated changes.

Options need StarOrg Codex 1.9.0 or later. Such a file is named `<id>.patch2.toml`, uses
`schema = 2` and says `min_app = "1.9.0"`: app 1.8.0 and older read only `*.patch.toml` from a
repository, so they never see it (no error there), and an app older than `min_app` skips it
with a note.

```toml
schema = 2
id = "cave-minerals"
title = "Cave minerals: Pure Carinite stands out"
description = "For the caves that hold Carinite (Pure). Each part is its own option."
min_app = "1.9.0"

[[options]]
id = "mark"
title = "Mark Carinite (Pure) with !!"
description = "Optional longer text."
default = true                 # on until switched off; false: off until switched on

[[options]]
id = "short"
title = "Short names for the other cave minerals"

[[loc]]
id = "carinite-pure"
option = "mark"                # applies only while that option is on
key = "items_commodities_carinite_pure"
op = "set"
value = "!! Carinite (Pure) !!"
expect_sha256 = "..."
```

An entry without `option` applies whenever the patch is on. Every option must be used by an
entry. The repository rules (guards, one patch per key, `opt_in` for taste) apply as before;
`opt_in` switches the whole patch, `default` each option. `scripts/new_patch.py` writes one-line
patches only: write a file with options by hand and run `scripts/validate.py`.
`scripts/check_with_app.sh` needs a 1.9.0 or later tool to check a `.patch2.toml` file.

## Reviewing

For maintainers, and for anyone reading a pull request:

1. `python3 scripts/validate.py` and the **Validate** workflow pass. A pull request opened by
   the *Patch from issue* workflow does not start **Validate** by itself: close and reopen it.
2. The key exists in the current LIVE build and the guard matches its text. Check with the
   app (Strings screen) or `sha256sum` over the exact text. For an `add`: the key is absent
   from stock LIVE, and the value matches the sibling keys the description names.
3. Read the new text as a player would. Is it true? Is it one line? Does it fit where the
   game shows it (inventory rows are short)?
4. A fix has a source you opened and read (or, for an `add`, sibling keys you looked up). A
   rename or label is in `opt_in`.
5. Merge with **squash**.

## Retiring a patch

When CIG fixes a line, the patch stops applying by itself (the guard no longer matches).
Remove the file in a pull request that says which game version fixed it.
