# Decisions

User decisions of 2026-12-20 are in docs/PLAN.md ("Decisions made by the user"). Decisions taken
while working unattended go here, each with how to reverse it.

## 2026-12-21
1. English letters: Cabin Condensed Bold 19 px (as in Girlfriend of Steel PSX), the game's own text colours. Reverse: TTF/PX/COLOURS in
   tools/textpatch.py.
2. Rows of speech 20 pixels apart instead of 24 so the second row is not cut off by the screen edge. Reverse: the
   "story text box open" block in tools/textpatch.py.

## 2026-12-21, unattended run ("proceed as far as possible without me")
3. Whole script translated in 12 batches (script/en/batch_*.tsv). New names marked (?) in GLOSSARY.md. Reverse: edit the line, rebuild.
4. Suggestive jokes about the junior-high characters are worded MILDER than the Japanese (about 40 lines, marked "milder than the
   Japanese" in script/GoS2_script.xlsx). This is a departure from a plain translation: the user should know.
5. Puns that don't survive translation were rewritten (marked "joke rewritten").
6. Title buttons: START / NEW GAME, CONTINUE / LOAD, GALLERY / ALBUM, DISPLAY / SCREEN SIZE. "Translation by shadwolf-labs" added,
   copyright rows moved up. Reverse: title functions in tools/pictures.py.
7. Signs in backgrounds: English where they name a place or the story refers to them (34 pictures); posters, shelves and other scenery
   stay Japanese, as in Girlfriend of Steel PSX. Reverse: remove the name from SIGNS in tools/pictures.py.
8. Staff credits in English inside the pictures; 30 name readings are guesses (marked in the Credits sheet).
9. t1502's maze remarks: the Japanese prints variables, which the game can't do; ours prints the remarks. t3104's visit counter is
   left out. Reverse: special() in tools/insert.py.
10. Two voiced lines without Japanese text got a subtitle in the game's own box (t1106 "Stand! Bow! Sit!", t1104/t10005 "Ow, ow, ow... Ah!").
    Grunts and Pen Pen get none. Reverse: special().
11. Name plate 綾波 = "Rei". Reverse: script/en/names.tsv.

## User's answers, 2026-12-21 (evening)
- Decision 4 (milder wording): approved.
- Uncertain credit names: the user doesn't know them either; look them up where possible, otherwise keep.
- (?) names: check against Evangelion resources online for accuracy in the show's universe, then go with the result.

## 2026-12-22, unattended
12. Dots that appear one by one in a loop print "." per turn instead of "..." (Kaworu's invitation, Pied Piper). Reverse: special().
13. t3104's "I mustn't run away" is written out per visit (3 to 9 times). Replaces the t3104 part of item 9. Reverse: special().
14. README draft mentions the milder jokes and rewritten puns openly. Reverse: delete the sentence.
