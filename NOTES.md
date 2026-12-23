# Technical notes - Koutetsu no Girlfriend 2nd (PS2, SLPM-65867)

First survey 2026-12-20 (from the Claude app, scripts in tools/survey/).

## Disc
- DVD, 686,720 sectors (1,406,402,560 bytes). SYSTEM.CNF BOOT2 = cdrom0:\SLPM_658.67;1, VER 1.02, NTSC.
  Exact Redump match (checked 2026-12-21 against libretro's copy of the list): CRC32 81914F5E, MD5
  f11179c780be3c77f8eb46d3aac3d7b3, SHA-1 a96cc087910dac7fdd4775f4291ae017d480262a. Same image as the reissue SLPM-66315.
- Files: SLPM_658.67 (1,302,172), MOD\ (IRX incl. CRI_ADXI, CDVDSTM), RES\001.AFS (982,945,792 at LBA 1311) +
  001.IDX (48,496), RES\002.AFS (2,160,640 at LBA 481265) + 002.IDX (5,840), RES\003.AFS (397,608,960 at LBA
  482320) + 003.IDX (92,976), RES\CACHE.DIR (54), RES\PEN.ICO.

## Archives: CRI AFS + .IDX name lists
- AFS: "AFS\0", u32 count, (u32 offset, u32 size) records. IDX: 16-byte header (u32 BE count?...), then 32-byte
  records: char name[16] ("t10000.dat"), u32 BE size, u32 BE offset (guess from the first records: t10000.dat
  size 0x0D84 offset 0x10 ...). Verify against the AFS table.
- 001.AFS: 1,515 entries (graphics/animation, first u32s look like sizes/dimensions - format to identify;
  pictures with Japanese text are in here).
- 002.AFS: **182 script files t1xxxx.dat** (1.9 MB).
- 003.AFS: 2,905 ADX voice clips (397 MB) - voiced lines (they have text on screen).

## Scripts (002.AFS) - easy format
- Each file: 16-byte header (u32 BE size at 0, rest 0), then the script text with **every byte XOR 0x80**;
  after XOR it is plain Shift-JIS text, lines separated by 00 00 (i.e. 0x80 0x80 before XOR).
- Commands: print"...", select "a","b" / select.ic, voice, call/goto/return, #labels, if/param[n], anime.*,
  bmp.load, bustup, music, se/se2, timer.wait ...; ; comments. Speaker in the text: `print"@c@[ケンスケ@]@n..."`
  (@c, @[ @] name brackets, @n new line); one sentence piece per print line.
- Size: 9,131 print strings = **~98,000 Japanese characters**, plus ~8,000 in select choices (many repeated) and
  chapter titles in the program (e.g. 序章：「帰ってきたエヴァンゲリオン」, 第１章：アスカとペンギンショー ...; ~1,460
  characters in SLPM_658.67). About 2 x Oh My Goddess PS2, with an easy text format.

## Related English work (reference only, never copy without permission)
- The PC version has a fan translation (Pearce Hillock) and the PSP "2nd -Portable-" one (mugi, Binaryfail,
  jjjewel, 2023). We translate ourselves.

## Checked 2026-12-21 (Claude Code; scripts in tools/survey/: afs_verify, script_extract, script_decode, script_boxes, script_stats)
- AFS: same layout as the Special Edition's (2048-aligned entries, zero padding, name directory of 48-byte records at
  the end). All three archives rebuild byte for byte. IDX records: char name[24], u32 BE size, u32 BE offset; header
  u32 BE = IDX length - 16. The IDX offsets are NOT AFS offsets (entries counted as if packed end to end from 16).
- 001.IDX / 002.IDX names and sizes = the AFS table exactly, so a changed script size probably has to be updated
  in the IDX too (guess: not yet known which one the game reads). 003.IDX is different: names .dat instead of
  .adx and other sizes (guess: left over from the PC version).
- Scripts: u32 BE at 0 = the whole file length (all 182). XOR + Shift-JIS decode/encode is identical for all 182.
  The text ends with one byte 0x7F raw (0xFF after XOR): keep it.
- Counts: 9,130 print pieces (6,060 different) = 92,000 Japanese characters without punctuation; grouped into
  6,672 text boxes, 4,342 different = **~59,000 different characters**. The t10001-t10081 files are the album: replays
  that repeat main-story text (translate once, reuse). Choices: 1,294, only 236 different.
- **Text is timed to the voice**: a box is often built from several print pieces with timer.wait between them
  (1,721 of 6,672 boxes, up to 13 pieces). The English must be split over the same pieces.
- Most boxes are under 30 Japanese characters; name line + 1 row usual, sometimes 2.
- A few lines are not in print: str1="..." variables in t1502 (56 such lines in all). The dump must include them.
- Lines starting with ; are developer comments or removed lines (;;print): never shown.
- Voices: 2,358 clips named directly by the scripts. Only 7 play with no text (5 different): v01302 Rei
  "Itetete, a!", v01601 Hikari "Kiritsu. Rei. Chakuseki." (stand/bow/sit), v01707c (?), v04001 Pen Pen, v06901
  Shinji/Toji cries. The first count is by script reading, not yet by ear.
- No movie files on the disc: scenes are pictures/animation moved by the script. The opening/ending still to look at.
- Chapters: 序章 ようこそ愛の新世界へ, 第一章 たのしい学園生活 ... 最終章 またいつか会える日まで (names in comments of tN100;
  shown as pictures title01, dai0-dai7 ... in 001.AFS).
- 001.AFS pictures: no compression seen; sizes fit 16-byte header + 32-bit pixels (1,228,816 = 640x480x4 + 16). Guess
  until one is decoded. Names: c* scenes, F?nnn_* character art, album*, dai* chapter cards, mq* maze (?), light*.

## Program and text (2026-12-21) - the program still has its function names
- SLPM_658.67 loads at 0x100000 (file offset = address - 0x100000 + 0x80), $gp 0x1A2770, .bss 0x19A780-0x1E3280.
  Ghidra: tools/re/ghidra_analyze.bat, _export.bat -> out/ghidra/export (decomp.c, functions.tsv). Game code
  is about 0x11F000-0x12F000 and 0x150000-0x153000: command_* = one function per script command.
- Script runner runScript 0x126AB0, loadScript 0x126ED0: file at 0x500000 (up to 0x580000 where the font starts), max 255 bytes per
  script line and per argument, max 256 labels per file. Arguments are split at space, tab and comma; ';' ends the
  line, even inside quotes. So those (and the double quote) need stand-ins: tools/gos2.py english(): space _ comma ^ semicolon { quote `.
- Font: font002.dat (001.AFS entry 1160, loaded at 0x580000 by loadFont): 16-byte header, then 20x20 glyphs, 2 bits per
  dot, 100 bytes each. Glyph = row * 192 + low byte - 0x40; rows 0-2 = 81-83, row 3 = 19 extra kanji (table at
  0x156F30), rows 3-19 = 88-98. Full-width letters are in row 1 (82xx).
- makeFont(slot, text) 0x125510 draws letters into a 512-wide picture (slot 0xB = speech, memory card messages; 0xC =
  choices). Codes: @c clear, @n new row, @[ @] name (yellow + name plate). REPLACED by tools/textpatch.py (976 of 2,120
  bytes): letters with their own widths, Japanese still works. Seen in game 2026-12-21 (captures/t3): speech, name
  plate, two rows, two-piece line, choice list, Japanese lines.
- Room: 512 pixels per row, about 68 letters at 19 px; name + 2 rows in the box. Name plate and choice window widths follow the text
  (choice window = letters / 2 * 21 + 20 pixels, a good fit for ours).
- The original's 2nd speech row is cut off at the bottom of the picture in PCSX2 (448 of 480 lines shown); ours is moved up 6 pixels.
- Title "screen size" option (0x1DE388) = 1 puts the text 29 lines higher (wide-screen layout).
- Memory card messages: Shift-JIS strings 0x199A00-0x19A640, chapter names (save list) 0x15A771-0x165E00, 512 bytes apart.
- Title menu buttons are pictures with Japanese + small English; the logo has "NEON GENESIS EVANGELION the IRON MAIDEN 2nd".

## Added 2026-12-21, unattended run
- **Voice clips are scrambled** (ADX header byte 19 = 8): every 18-byte block's first word is XORed with a running number,
  start 18461, x20261, +21059 (15 bits). ffmpeg ignores it and gives noise. tools/adxkey.py `wav IN.adx OUT.wav`. The key was
  found by trying all CRI primes: the only one that fits, 8 of 8 clips. Speech recognition without it is worthless.
- Untexted clips on clean audio (large-v3, large-v2, kotoba, anime-whisper): v01601 = "Kiritsu! Rei! Chakuseki!" (all four), v01302
  = "Ita, itata... a!" (large-v3, anime; matches the makers' note). v01707c, v04001, v06901, v06902 = grunts/squawks, no words.
- Build: `python -X utf8 tools/insert.py build test_j.iso` (14 s): textpatch (font, printer), progtext (memory card), pictures, scripts.
  `insert.py fit FILE.tsv` checks that English fits. `python tools/pictures.py preview NAME...` -> work/pics_en.
- Script oddities handled in insert.py: developers' comments are cut to ";" (makes room, same line count); `joint()` puts
  a space/new row where a print goes on without @c; `special()`: t1502 maze remarks, t3104 counters, the two voice subtitles.
- `print` never prints variables: it shows the variable's NAME (letters the Japanese font lacks, so presumably a blank there).
- `if` blocks go by tab indentation.
- Text lines: stand-ins, 255 bytes at most.
- Variables: script name 0x1B10BC, "loaded" 0x1B10B0 (0 = load it), screen number 0x1A81B0 (3 title, 4 story, 5 album, 6 memory
  card check, 7 save, 8 load), its step 0x1A81B4, script line pointer 0x1B12C4.
- **Scene jump** (tools/tour.py): write the name + 0 to "loaded" + screen 4. Works from a properly started new game. Does NOT
  work right after loading an emulator save state (the game then hangs at the first `music` line: disc streaming), nor
  reliably straight from the title screen.
- PINE takes one connection at a time: use `p.pine` of the Pcsx2 object. Circle = confirm, Cross = cancel.
- Saves store script line positions: a save from the Japanese disc or an older build continues at the wrong
  spot (tried 2026-12-21). Start a new game after a rebuild.
- Pictures: 16-byte header (u32 BE total, width, height, row length) + RGBA, alpha 0-0x80; replaced at the same size.
  Bottom ~32 of the 480 lines are not visible.
- Chapter names 0x15A770-0x165E00 are not drawn anywhere found (the save list uses the picture save3): left. staffa-staffh, staffg2
  are used by no script: left.

## Added 2026-12-22
- The file loader's busy flag is 0x1A82D4 (0 = idle). Script variables: names at 0x1C16E0 + i*0x100, values at 0x1D16E0 + i*4.
- on.skip / #StartSkip in t1101 is a PC leftover (ESC key): the flag is set but nothing in the PS2 program reads it. Jumping there hangs.
- "oyoyo" subroutines print a sob into the box before the next text; loops print dots. boxcheck.py counts both, insert.py fit does not.
- t6101, t7101, t7102 run on timers without NEXT. LOOK/MOVE/TALK over text only happens after our jumps, never in real play.
- t100xx = album scenes. 保健室 = school nurse's office, 救護室 = NERV's infirmary.
