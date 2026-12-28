# Kunitori Zunou Battle: Nobunaga no Yabou — English Translation

A fan translation of **Kunitori Zunou Battle: Nobunaga no Yabou** (国盗り頭脳バトル 信長の野望, Koei,
2008) for the Nintendo DS into English. It is a turn-based board game spin-off of *Nobunaga's
Ambition*: officers move from space to space across a map of Sengoku-era Japan, take castles, towns
and mines for their yield, and use skills and trump cards against up to three rival clans. The game
was only released in Japan. The patched game calls itself *Kunitori Brain Battle: Nobunaga's Ambition*.

> **This is a full machine translation.** All of the game's text was translated from
> Japanese by an AI model, not by a human translator, and it has not been
> proofread by a fluent Japanese speaker. Expect occasional mistranslations, awkward
> phrasing and inconsistent terms. Corrections are welcome.

> **Beta.** Versions 0.9.x are beta releases: the whole game is in English and the menus, battles,
> councils and results have been checked in an emulator, but the four campaigns have not been played
> from start to end. Please report text that is cut off, overlaps or reads wrongly (a screenshot helps).

This repository contains the English text and the tools that build the patch.
It does **not** contain the game, any of its data, or the Japanese script — you need
your own copy of the game.

## Screenshots

| | | |
|:-:|:-:|:-:|
| ![Title menu](docs/screenshots/01_title.png) | ![Scenario select](docs/screenshots/02_scenario_select.png) | ![Stage select](docs/screenshots/03_stage_select.png) |
| Title menu | Scenario select | Stage select |
| ![Story scene](docs/screenshots/04_story.png) | ![Victory condition](docs/screenshots/05_victory_condition.png) | ![Battle](docs/screenshots/06_battle.png) |
| Story scene | Victory condition | Battle |
| ![March](docs/screenshots/07_march.png) | ![Trump card](docs/screenshots/08_trump_card.png) | ![Officer biography](docs/screenshots/09_officer.png) |
| March phase | Playing a trump card | Officer biography |

## What's translated

- All story scenes of the four campaigns (Oda Nobunaga, Takeda Shingen, Uesugi Kenshin, Date
  Masamune), the events, the tutorial and the help pages
- Menus, rules, council, results, player records, and the officers' lines in battle
- Names: 255 officers, castles, towns and other spaces, stage titles, skills, trump cards, court
  ranks and titles, and the 256 officer biographies
- Graphics: title logo, menus, buttons, banners, stage titles, skill names, labels, and the
  province names on the 15 battle maps, redrawn at build time
- The name entry screen opens on the Latin letters; the game's title in the DS menu is in English

Not translated: the text inside the movies, the Nintendo Wi-Fi Connection setup, and the small
version of the game that Download Play sends to a second console.

## Applying the patch (players)

1. Download the release zip (`Kunitori_Zunou_Battle_English_v<version>.zip`) from the Releases
   page. It contains the patch, `kunitori_en_v<version>.xdelta`, and a README.txt.
2. You need an unmodified dump of the Japanese game (game code `YNVJ`):

   | | |
   |---|---|
   | Size  | 33,554,432 bytes |
   | CRC32 | `091F201A` |
   | MD5   | `5c2ed08d815e02de208f50758d92d975` |
   | SHA-1 | `49688a085a0c1591b3c650ee65e7b6dcd122016e` |

3. Apply it with an xdelta tool, e.g. [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher)
   or the command line:

   ```
   xdelta3 -d -s kunitori.nds kunitori_en_v<version>.xdelta kunitori_en_v<version>.nds
   ```

## Building from source

Requirements: Python 3.10+, `xdelta3`, and three fonts for the redrawn graphics:

| Font file | Usual package |
|---|---|
| `NotoSerifCJK-Black.ttc` | Arch: `noto-fonts-cjk` · Debian/Ubuntu: `fonts-noto-cjk-extra` |
| `NotoSans-CondensedBlack.ttf` | Arch: `noto-fonts-extra` · Debian/Ubuntu: `fonts-noto-extra` |
| `NimbusRoman-BoldItalic.otf` | Arch: `gsfonts` · Debian/Ubuntu: `fonts-urw-base35` |

They are found by file name in the system's font folders, or in a folder `fonts/` in the repository.

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp /path/to/your/dump.nds kunitori.nds             # must match the checksums above
.venv/bin/python tools/build.py                    # writes build/kunitori_en.nds + .xdelta
```

`tools/build.py` checks the ROM's SHA-1 and the English text (line lengths, control codes) and
redraws the graphics from the ROM's own pictures. `build/` and `work/` are never committed. The
same ROM, sources, fonts and library versions give a byte-identical patch.

To make a release package, run `.venv/bin/python tools/package.py <version>` after building:
it writes `release/Kunitori_Zunou_Battle_English_v<version>.zip` with the versioned xdelta patch
and a plain-text README.txt (notice, patching instructions, clean and patched ROM checksums, known
issues, credits). The ROM itself is never packaged.

## Repository layout

| Path | Contents |
|---|---|
| `tl/msg/NNNN.txt` | English for each message file, by message number (703 biographies, 704 menus and battle lines, 773 and up scenes) |
| `tl/arm9.txt` | English for the strings in the game program, by address |
| `tl/names/*.json` | English officer and place names, stage and other titles |
| `tools/build.py` | Builds the patched ROM and the patch |
| `tools/tl.py` | Reads, checks and shows translations (`show`, `check`, `add`, `stats`) |
| `tools/msg.py`, `link.py`, `font.py` | Message, archive and font formats |
| `tools/names.py`, `arm9.py` | Names in fixed records; program strings and code patches |
| `tools/draw.py`, `icons.py`, `maps.py`, `gfx.py`, `cells.py`, `fonts.py` | Redraw English into the game's graphics |
| `tools/bufcheck.py`, `msg_roundtrip.py` | Checks: text against the program's buffer sizes; message format round trip |
| `tools/package.py` | Makes the release zip (patch + README.txt with checksums) |
| `tools/emu/` | Development helpers (headless melonDS automation) |
| other `tools/*.py` | Development helpers (text packs, disassembly, surveys) |
| `docs/screenshots/` | README screenshots |

## Known issues

- Machine translation: some lines will read oddly, and terms may vary between scenes.
- Some labels and long names are abbreviated to fit the original boxes (for example "Str.", or
  "Sakakibara Y." in the banner before a fight).
- In the officer encyclopedia the tabs follow the Japanese syllables, so voiced names sit under the
  plain one (for example names with G under K), and long names touch the icon beside them.
- Multiplayer battles are untested (they need a second console), and Nintendo Wi-Fi Connection
  has been shut down. A guest who joins by Download Play sees Japanese.
- Tested in melonDS only, not on a real console.

Please report bugs and mistranslations as
[GitHub issues](https://github.com/damon-daemon/kunitori-zunou-battle-english/issues), with a
screenshot and where it happened.

## Credits

- Translation and hacking: [damon-daemon](https://github.com/damon-daemon)
- Kunitori Zunou Battle: Nobunaga no Yabou © Koei Tecmo. This is an unofficial fan project, not
  affiliated with or endorsed by Koei Tecmo. Please support the official releases.

## License

The tools, documentation and English translation text in this repository
are released under the [MIT License](LICENSE). This covers only original work in
this repository: the game itself and all of its content (code, Japanese text,
graphics, audio) are copyright Koei Tecmo and are not included or licensed here.
