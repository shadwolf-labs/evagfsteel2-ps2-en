# Neon Genesis Evangelion: Girlfriend of Steel 2nd (PlayStation 2): English Translation

This is an English fan translation of *Shinseiki Evangelion: Koutetsu no Girlfriend 2nd* (新世紀エヴァンゲリオン
鋼鉄のガールフレンド2nd, Broccoli / Gainax 2005, SLPM-65867) for the Sony PlayStation 2, by **shadwolf-labs**. The
game is a visual novel set in a peaceful alternate timeline: Shinji's days at school with Asuka, his childhood
friend, the new transfer student Rei, and Kaworu.

**Also known as:** Koutetsu no Girlfriend 2nd. **Platform:** PlayStation 2 (PS2).

**Current version: 1.0** (22 December 2026). Download it from [Releases](../../releases/latest).

## Screenshots

![Title screen](screenshots/title.png)
![Dialogue](screenshots/dialogue.png)
![Choosing where to go](screenshots/choices.png)
![A scene at NERV](screenshots/dialogue2.png)
![The save list](screenshots/save.png)
![The staff credits](screenshots/credits.png)

## Translated

- All story dialogue and choices: more than 8,000 text boxes and choices, in every branch
- The title screen (keeping its logo, with a credit line), menus, buttons, chapter cards, the town map, and the
  save and load screens with all memory card messages
- Signs in the backgrounds that name a place or matter to the story
- Voiced lines that play without text on screen (songs are not subtitled)
- The staff credits: every role and name

Names follow the English releases of the TV series (Shinji Ikari, Asuka Langley Soryu, Rei Ayanami, Misato
Katsuragi ...), and the wording follows the ADV Films English release. Some puns that only work in Japanese were
rewritten, and some suggestive jokes are worded more mildly than in the Japanese.

## Patching

The patch applies to the Redump image of the game. The reissue (SLPM-66315) is the same image, so it works for
that too.

| Your copy (Redump) | Patch |
|---|---|
| `Shin Seiki Evangelion - Koutetsu no Girlfriend 2nd (Japan).iso` | `Girlfriend.of.Steel.2nd.English.v1.0.xdelta` |

Apply it to the `.iso` with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta
patcher. The patcher refuses a file that is not the right image.

Checksums of the `.iso`:

| | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| Before patching (Redump) | 1,406,402,560 | 81914F5E | f11179c780be3c77f8eb46d3aac3d7b3 | a96cc087910dac7fdd4775f4291ae017d480262a |
| After patching (English 1.0) | 1,406,402,560 | 3AB3F4FC | b68678027b4c6e7e5829ea3f28077de6 | 6c7934c61f46e442fbc64952ffce8509fdfa974b |

The patched game is meant to run on a real PlayStation 2 as well as in emulators. **Start a new game**: saves made
with the Japanese version continue at the wrong place.

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game (Python 3, Pillow, numpy).
No game data is included in this repository. Put the Redump `.iso` in the project folder and run
`python -X utf8 tools/export.py` once (it reads the Japanese script from your disc). Then
`python -X utf8 tools/insert.py build test_j.iso` makes the translated copy `test_j.iso`, and
`python -X utf8 tools/release.py v1.0` makes the patch. [`NOTES.md`](NOTES.md) describes the game's formats.

## Credits

Translation and tools by shadwolf-labs. Font: Cabin Condensed (SIL Open Font License, see
[`tools/fonts`](tools/fonts)).

*Neon Genesis Evangelion* and *Girlfriend of Steel 2nd* © GAINAX / Project Eva. · TV Tokyo · BROCCOLI. This is an
unofficial fan translation, not affiliated with the rights holders. Please own the original game.
