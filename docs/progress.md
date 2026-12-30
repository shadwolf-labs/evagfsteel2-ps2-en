# Progress

## 2026-12-20 - survey (done from the Claude app, before Claude Code started)
- Finished: disc layout read, main containers identified, script/text located and sized where possible, effort
  estimated. Everything found is in NOTES.md; the survey scripts are in tools/survey/.
- Not done yet: Redump check, full text dump, anything in PCSX2.
- Next step: milestone 1 in docs/PLAN.md (start with "First steps" in CLAUDE_CODE_PROMPT.md).

## 2026-12-21 - caught up (Claude Code)
- Finished: read all notes here, the Special Edition's, Girlfriend of Steel PSX's (released v1.0) and Oh My Goddess
  PS2's NOTES. Redump check: exact match. All 3 archives rebuild identical and all 182 scripts round-trip (survey
  scripts, nothing written to a disc yet). Results in NOTES.md "Checked 2026-12-21".
- Copied from the Special Edition: tools/ps2, tools/capture, tools/fonts, run.py, contact.py. Set to this project's
  port 28142 and desktop eva_gos2_capture. Not run yet.
- What carries over: from the Special Edition the AFS code (afs.py, testdisc.py - need our 3 archives + IDX), the
  capture tools; from the PSX game docs/GLOSSARY.md (names approved by the user), docs/translation_brief.md (character
  voices), the Cabin font. What doesn't: script/picture formats (different engine), and the story text (different story).
- Survey corrections: the album files repeat story text, so ~59,000 different characters rather than ~98,000;
  there are no movie files, so subtitle work is about 5 clips.
- Not known yet: how the game draws text (letter widths, line length), whether it accepts longer scripts, picture format.
- Next step: private PCSX2 copy, find the text printer, first English line on screen (milestones 1-2), then the
  export/import tool and script/GoS2_script.xlsx.

## 2026-12-21 - first English on screen (milestones 1-2)
- Finished: private PCSX2 copy (captures/pcsx2, port 28142, hidden), Ghidra project, tools/gos2.py (script decode/encode,
  002.AFS + IDX rebuild, `put` into the test disc), tools/textpatch.py (new text routine + English letters),
  test_j.iso. Speech, names, choices seen in English in game (captures/t3/sheet.png). A script longer in bytes than its
  original loads fine as long as 002.AFS keeps its size.
- Didn't work: plain letters without the program change (empty box); spaces/commas inside quotes (the script reader
  drops them - solved with stand-ins).
- Not done yet: 002.AFS growing past its size (needs isopatch), print lines using variables (str1=...), memory card messages,
  chapter names, pictures. test_j.iso holds only a trial text in t1101, not a translation.
- Next step: export to script/GoS2_script.xlsx + batches, fit checker (68 letters x 2 rows, pieces), build tool;
  translation brief and glossary (new names); then translate.

## 2026-12-21 - unattended run (milestones 3-6)
- Finished: whole script in English (4,631 different lines, 8,040 boxes/choices, 0 left Japanese), memory card messages, 85 pictures
  (title + credit line, menus, chapter cards, map, staff credits, 34 signs), 2 voiced lines without text subtitled,
  script/GoS2_script.xlsx, test_j.iso. Original disc image re-hashed afterwards: unchanged.
- Seen in the hidden emulator: title, start of the game, load/gallery/memory card screens, all of chapter 1's script starts.
  A tour of the start of every story script is in captures/tour3 (log.tsv).
- Learned / didn't work: see NOTES.md "Added 2026-12-21, unattended run" (scrambled voices, scene jump, no save states).
- Not seen in game: save list with chapter names, most of the inside of each script (the tour only sees the first seconds).
  Nothing tried on a real PS2.
- For the user to decide: (?) names in GLOSSARY.md; the 30 uncertain credit names; whether the milder wording (DECISIONS 4) is
  fine; repo name.
- Next step: finish the in-game checks (maze remarks, counters, credits), then the user's review, two scenes at a time.

## 2026-12-21, night - proofreading and in-game checks
- Finished: 24 corrections from a proofreading pass over all 4,631 lines; Evangelion terms checked online (GLOSSARY.md, bottom); sign
  touch-ups; "I mustn't run away" gag written out row by row; test_j.iso and script/GoS2_script.xlsx rebuilt.
- Seen in the hidden emulator: the first seconds of all 100 story scripts to the endings and game overs (captures/tour3, tour3b), the
  maze remark, the toilet-count joke, "I mustn't run away" for 2-12 visits, the credits up to the second TV/voice card (captures/u3),
  both voice subtitles, format/create/save/overwrite/load, the save list with chapter names, a loaded chapter 6 save (captures/u6).
- Learned: jumping while the game's one file loader is busy (0x1A82D4 not 0) crashes it, on the Japanese disc too; tour.py waits for idle.
  Chapter names in the save list = picture save3, picked by the first digit of the text at 0x15A770 (set at a `savepoint`); that text
  itself is never shown. A save continues at the wrong spot on a disc with different script text (tried: English save on the Japanese
  disc), so: start a new game with each new build or with the patch.
- Not seen: later credit cards in game (previewed as pictures only), most of the text inside each script, anything on a real PS2.
- 30 staff name readings: 18 searched for online, nothing found; kept.
- Next step: the user's review (two scenes at a time), then a real-PS2 check. After that: README, patch, repo name.

## 2026-12-22 - automatic player, box check, release drafts
- tools/autoplay.py plays every script in fast-forward, picks menus at random, jumps to unseen labels, keeps a picture per new text box
  (captures/auto, seen.json, problems.tsv; `report` shows the coverage). "task 5" in problems.tsv = extra scenes ending in the album.
- tools/boxcheck.py reads the finished disc and adds up all that a box prints, loops and helper calls included. The fit check counted
  loops once: 5 boxes broke rows in mid-word (t10011, t1202 twice, t1401, t2104). Fixed in special() / batch_01 / batch_04.
- tools/release.py + vcdiff.py (from Oh My Goddess PS2): trial patch, 9 MB, checked to reproduce test_j.iso. README.md and .gitignore
  drafted (date, final checksums and screenshots still to fill in). Nothing committed or published.
- Real play from NEW GAME without jumps (random choices; retry after a game over): twice through every chapter to an ending (seeds 5
  and 6, seed 6 by way of chapter 5: t3201-t5201), no freeze, no crash. captures/auto/story_*.log.
- 8,032 of 9,190 text lines seen on screen (small picture each); not seen: mostly remarks that depend on earlier choices. All 7,361
  boxes on the disc pass boxcheck. Freezes in problems.tsv: only after jumps; the same scripts start cleanly and run in real play.
- Credits card 05: names ran into the drawing; smaller letters, moved left; seen in game.
- Test disc, trial patch (work/release) and README.md + screenshots/ up to date. To fill in at release: date, patched checksums.
- Next step (needs the user): review two scenes at a time, real-PS2 test, repo name, then release.

## 2026-12-22 (evening) - v1.0 RELEASED
- The user reviewed the game in PCSX2 ("Looks great, we'll release as v1.0"). Repository: github.com/shadwolf-labs/evagfsteel2-ps2-en
  (created by the user). Release disc = test_j.iso = clean build; checksums in README.md.
- tools/review.py opens the test disc in a normal window with sound and controller, on its own memory card.
- Clean-up after v1.0 (user's request): test pictures, scratch files, emulator states and the spare clean disc deleted (about 2 GB).
  Kept: original .iso, test_j.iso (= v1.0), work/release, work/disc, work/scr, out/, script/, tools/, captures/pcsx2 (with the review
  memory card).

## 2026-12-27 - caught up (notes read only, nothing built or released)
- Since v1.0: on 2026-12-24 the patch on GitHub was replaced by a smaller one, same name and version (1,974,813 bytes instead of
  8,938,365, according to Small patches\plan.json; GitHub itself not re-checked today). The one in work/release is the old, bigger one: don't upload it.
- Open: tools/release.py still uses the old vcdiff.py, not smallpatch.py; CLAUDE.md (patch rules) and tools/smallpatch.py are not
  committed; this folder is one README commit behind GitHub (pull before pushing). No real-PS2 test is recorded.
- Next step: nothing pending from the user's review; tidy the items above when the user agrees.

## 2026-12-27 - user report "didn't work on Batocera with PCSX2" (no details given)
- Downloaded the v1.0 patch from GitHub, applied it to the original: result identical to test_j.iso (SHA-1 6c7934c6...). In the hidden
  PCSX2 2.8.2 (Windows, fast boot) that copy reached the title, a new game and the first dialogue.
- Full BIOS boot (-slowboot) with our European BIOS: stops at the BIOS menu, and the untouched Japanese disc does exactly the same.
  Cause is a guess (BIOS region check). Batocera's wiki: its "SHOW BIOS BOOTLOGO" option (ps2.fullboot) off = more games boot.
- Not tested: Batocera itself / Linux PCSX2, a USA or Japanese BIOS. Next step: ask the reporter for details.
