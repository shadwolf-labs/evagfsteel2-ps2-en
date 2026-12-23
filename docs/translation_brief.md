# Translation brief - Girlfriend of Steel 2nd (PS2)

*Shinseiki Evangelion: Koutetsu no Girlfriend 2nd*: a light-hearted visual novel in the peaceful alternate school
world of TV episode 26. Shinji (hero, narrator) lives with his parents; Asuka is his bossy childhood friend; Rei is a
LIVELY, cheerful, scatterbrained transfer student (not the quiet Rei of the series; later scenes can turn serious);
Kaworu arrives as a dreamy, flirtatious transfer student who adores Shinji; Misato is their sexy, fun homeroom teacher, Ritsuko the
school nurse; Gendo and Yui work at the lab. NERV, the Evas and Adam come in later. Comedy, parody and romance, with some sad and serious routes.
Work folder: the project folder
Write ONLY your own script\en\batch_NN.tsv. No emulator, no disc builds, no other files changed, no web, no agents of your own.

## Input: script\ja\batch_NN.tsv (story order; read it with Read, in parts)
id <TAB> kind <TAB> speaker <TAB> japanese. Lines starting with # are context (stage directions, places, choices, lines already
translated elsewhere): do not translate them, but use them.
- say = spoken, voiced line with the speaker's name plate. nar = no name plate: Shinji's thoughts, narration, a place name, or Shinji's
  spoken side of a small conversation. choice = menu choice. msg = message.
- "|" separates pieces that appear one after another in time with the voice. " / " is the original's row break.

## Output: one row per input id, in the same order: id <TAB> English (UTF-8, no header)
- **The same number of "|" pieces as the Japanese**, each roughly the matching part of the sentence so text and voice stay together. If English order
  must differ, put a natural chunk in each piece; no piece may be empty unless the Japanese piece is. The pieces are joined with one space.
- Room: say = 2 rows of about 65 letters in ALL its pieces together; nar = 3 rows; choice = one row of about 55 letters, best under 35.
  Wrapping is automatic. Use " / " only where a new row is really wanted (poems, lists, jokes).
- Characters: plain ASCII, except _ ^ { ` @ | \ (never). Also ♪ ★ ○ × ￥ if the Japanese has them. "..." for …… (three dots, however long the original).
  Straight quotes. No Japanese characters, no curly quotes, no long dashes (use - or ...).
- Check: `python -X utf8 tools\insert.py fit script\en\batch_NN.tsv` until it reports 0 problems and nothing MISSING.

## Style
- Example of finished work, follow its tone: script\en\batch_00a.tsv (Japanese: script\ja\batch_00a.tsv).
- Names and terms: docs\GLOSSARY.md, exactly; name plates in script\en\names.tsv. ADV Films wording (1996-2004 English release).
- Natural, lively late-1990s anime-dub English, concise. Read the scene before translating it; Japanese drops subjects, so work out who is meant.
- Drop -san/-kun/-chan as ADV did. Shinji polite, hesitant. Asuka loud, bossy, teasing, sprinkles German. Rei chatty and bright. Kaworu poetic, calm,
  suggestive. Misato breezy, teasing. Ritsuko dry. Kaji smooth. Gendo terse. Toji brash, casual ("gonna", "outta"; no fake accent); センセ
  (his name for Shinji) = "my man", "pal". Kensuke a military/camera nut. Hikari proper. Old teacher: long-winded. Toku: folksy, polite.
- Choices and place names: short, no full stop ("Library", "Leave the library", "Behind the pool"). Place sentences: "This is the library."
- Jokes and puns: make a joke that works in English rather than explaining. Sound words: English equivalents.
- Translate faithfully, including flirtation and innuendo, without making anything stronger or more explicit than the Japanese.
- No profanity stronger than "damn"/"hell".

## When done, reply in under 200 words: number of lines, new recurring names/terms you had to choose (Japanese = English), and the ids you are really unsure of.
