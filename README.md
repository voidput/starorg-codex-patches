# StarOrg Codex patches

Text fixes and optional renames for Star Citizen, read by
[StarOrg Codex](https://github.com/voidput/starorg-codex) between app releases.

> **Status: being set up.** The app does not read this repository yet. The plan is in the
> app's spec, [Patch repos](https://github.com/voidput/starorg-codex/blob/dev/docs/plans/specs/patch-repos.md)
> ([tracking issue](https://github.com/voidput/starorg-codex/issues/63)). Until then, any file
> in `patches/` can be used by hand: copy it into the app's own patches folder
> (Patches -> Import).

A patch changes one or more lines of the game's text file (`global.ini`) on your own
computer. It cannot run code or change game data. Each patch is guarded by the SHA-256 of the
text it expects, so it stops applying by itself when CIG changes that line. A patch can also
write a line the game refers to but never wrote (it shows a raw `@key` on screen); that one
stops by itself once CIG adds the line
([how](CONTRIBUTING.md#adding-a-string-the-game-never-wrote)).

## What is here

| Path | What |
|---|---|
| `patches/*.patch.toml` | The patches, one file each |
| `patches/*.patch2.toml` | Patches with options (StarOrg Codex 1.9.0 and later; older apps skip them) |
| `patch-repo.toml` | The repository's name, and `opt_in`: the patches that start switched off |
| `scripts/` | `validate.py` (rules), `new_patch.py` (write a patch), `check_with_app.sh` (the app's own parser) |
| `.claude/` , `CLAUDE.md` | Rules and skills for people who contribute with Claude Code |

Two kinds of patch:

- **Fix**: a mistake in the game's text (a wrong name, a typo, a description on the wrong
  mission, a raw `@key` where a string is missing). On by default.
- **Rename or label**: a matter of taste that makes something easier to spot. Listed in
  `opt_in`, so it is off until a person switches it on.

## Contribute

- **No git needed**: open a [Propose a patch](../../issues/new?template=patch.yml) issue. When
  a maintainer accepts it, the pull request is written for you.
- **With git**: see [CONTRIBUTING.md](CONTRIBUTING.md). In short: `python3 scripts/new_patch.py ...`,
  `python3 scripts/validate.py`, open a pull request.
- **With Claude Code**: open this repository and ask for a patch; the `add-patch` skill
  walks through it.

## License

MIT, see [LICENSE](LICENSE). Star Citizen and its text belong to Cloud Imperium; this is an
unofficial fan project and holds none of the game's text beyond short names.
