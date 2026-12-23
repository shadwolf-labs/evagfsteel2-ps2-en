#!/usr/bin/env python3
"""
English into the scripts.

  insert.py fit FILE.tsv ...      check translated batches (id <TAB> English); prints every problem
  insert.py build [OUT.iso]       all of script/en/batch_*.tsv + names.tsv -> 002.AFS in the test disc
                                  (default test_j.iso; made from the original if missing), with textpatch

English of a unit: the same number of "|" pieces as the Japanese; rows are wrapped here (" / " forces a new row).
Room: 504 pixels a row; speech with a name 2 rows, without 3 rows, choices one row of 440 pixels.
"""
import glob
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import export  # noqa: E402
import gos2  # noqa: E402

ROW, CHOICE = 504, 440
WIDTH = json.load(open(os.path.join(HERE, "widths.json"), encoding="utf-8"))
OK = set(WIDTH)


def width(s):
    return sum(WIDTH[c] for c in s)


def layout(en, npieces, rows, row_px=ROW):
    """-> list of piece strings with @n where rows break. Raises ValueError with a plain message."""
    pieces = [p.strip() for p in en.split("|")]
    if len(pieces) != npieces:
        raise ValueError(f"{len(pieces)} pieces, the Japanese has {npieces}")
    bad = sorted({c for c in en if c not in OK and c != "|"})
    if bad:
        raise ValueError("characters the font doesn't have: " + " ".join(bad))
    out, x, row, first = [], 0, 1, True
    for p in pieces:
        s = ""
        for w in p.split():
            if w == "/":
                s += "@n"
                x, row, first = 0, row + 1, True
                continue
            need = width(w) + (0 if first else WIDTH[" "])
            if width(w) > row_px:
                raise ValueError("word wider than a row: " + w)
            if x + need > row_px:
                s += "@n"
                x, row, first, need = 0, row + 1, True, width(w)
            s += w if first else " " + w
            x += need
            first = False
        out.append(s)
    if row > rows:
        raise ValueError(f"{row} rows, only {rows} fit (about {(row - rows - 1) * row_px + x} pixels too long)")
    return out


def fit_unit(u, en):
    if not en.strip():
        raise ValueError("empty")
    n = u["ja"].count("|") + 1
    if u["kind"] == "choice":
        return layout(en, 1, 1, CHOICE)
    return layout(en, n, 2 if u["kind"] == "say" else 3)


def units():
    return json.load(open(os.path.join(ROOT, "script", "ja", "units.json"), encoding="utf-8"))


def read_tsv(path):
    d = {}
    for n, l in enumerate(open(path, encoding="utf-8-sig"), 1):
        l = l.rstrip("\r\n")
        if not l or l.startswith("#"):
            continue
        a, _, b = l.partition("\t")
        if a in d:
            raise SystemExit(f"{path}:{n}: {a} twice")
        d[a] = b
    return d


def fit(paths):
    U = {u["id"]: u for u in units()}
    bad = 0
    for p in paths:
        en = read_tsv(p)
        ja = os.path.join(ROOT, "script", "ja", os.path.basename(p))
        if os.path.exists(ja):
            want = [l.split("\t")[0] for l in open(ja, encoding="utf-8") if l[0] == "U"]
            for m in [i for i in want if i not in en]:
                print(m, "MISSING", U[m]["ja"])
                bad += 1
        for i, t in en.items():
            try:
                fit_unit(U[i], t)
            except (ValueError, KeyError) as e:
                print(f"{i}: {e}: {t}")
                bad += 1
        print(f"{os.path.basename(p)}: {len(en)} lines, {bad} problems so far")
    return bad


def english():
    en = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "script", "en", "batch_*.tsv"))):
        en.update(read_tsv(p))
    return en, read_tsv(os.path.join(ROOT, "script", "en", "names.tsv"))


def translate_script(lines, en, names, byja, stats):
    """New list of lines for one script."""
    out = list(lines)
    choice = {}
    for ev in export.parse(lines):
        if ev[0] in ("note", "label"):
            continue
        u = byja.get(export.key_of(ev))
        if u is None:
            continue
        t = en.get(u["id"])
        if t is None:
            stats["left"] += 1
            continue
        ps = [gos2.english(p) for p in fit_unit(u, t)]
        stats["done"] += 1
        if ev[0] == "box":
            for k, ((i, body, start), p) in enumerate(zip(ev[2], ps)):
                head = "@c" if start else ""
                if k == 0 and not start:
                    head = joint(lines, i, body)
                if k == 0 and ev[1]:
                    head += "@[" + gos2.english(names[ev[1]]) + "@]@n"
                m = export.PRINT.match(lines[i])
                out[i] = m.group(1) + '"' + head + p + '"' + m.group(3)
        elif ev[0] == "choice":
            choice.setdefault(ev[1], {})[ev[2]] = ps[0]
        else:
            m = export.STR.match(lines[ev[1]])
            out[ev[1]] = m.group(1) + '"' + ps[0] + '"' + m.group(3)
    for i, d in choice.items():
        k = iter(range(99))
        out[i] = re.sub(r'"([^"]*)"', lambda m: '"' + d.get(next(k), m.group(1)) + '"', lines[i])
    for i, l in enumerate(out):
        if l != lines[i] and len(l.encode("cp932")) > 250:
            raise SystemExit(f"script line too long: {l}")
    return out


def build(out):
    import pictures
    import progtext
    import textpatch
    if not os.path.exists(out):
        shutil.copyfile(gos2.ISO, out)
    textpatch.apply(out)
    progtext.apply(out)
    pictures.apply(out)
    s = gos2.Scripts()
    en, names = english()
    byja = {(u["kind"], u["speaker"], u["ja"]): u for u in units()}
    stats = {"done": 0, "left": 0}
    rep = {}
    for i, d in enumerate(s.data):
        lines = gos2.decode(d).split("\n")
        new = translate_script(lines, en, names, byja, stats)
        new = special(s.names[i][:-4], new, en, byja)
        # developers' comment lines are never shown: keep the line (same timing: the game steps line by line) but
        # only its ';', which makes room for longer English
        new = [";" if l.lstrip(" \t").startswith(";") and "\uf8f3" not in l else l for l in new]
        rep[i] = gos2.encode("\n".join(new))
    gos2.write(out, s, rep)
    print(f"boxes/choices in English {stats['done']}, still Japanese {stats['left']}; {len(rep)} scripts changed")


def joint(lines, i, body):
    """How a print without @c goes on from the text before it: its own @n, a space, or nothing (box was emptied)."""
    if body.startswith("@n"):
        return "@n"
    for l in reversed(lines[:i]):
        l = l.strip()
        if l.startswith(("#", "text.open", "text.close", "text.clear")):
            return "_" if "TOILE_PRINT_COUNT" in l else ""
        if l.startswith("print"):
            return "" if re.fullmatch(r'print\s*"@c[\uff08]?"', l) else "_"
        if l.startswith("call TOILE_PRINT_COUNT"):
            return "_"
    return ""


def special(name, lines, en, byja):
    """Lines that print a variable. The game can't: it shows the variable's name (in Japanese the letters are missing
    from the font, so nothing is seen)."""
    out = list(lines)
    if name == "t1502":
        # the maze's remarks: str1-str4 are set before "call NowAccount", c1 = the place. Print them by place instead.
        texts, cur = {}, {}
        for l in lines:
            m = re.match(r'(str[1-4])="(.*)"$', l)
            if m:
                cur[m.group(1)] = m.group(2)
            m = re.match(r"c1=(\d+)$", l)
            if m and cur:
                texts[int(m.group(1))] = cur
                cur = {}
        out = []
        for l in lines:
            m = re.match(r'(\t+)print "@c",(str[1-4])$', l)
            if not m:
                out.append(l)
                continue
            for c1, d in texts.items():
                out += [f"{m.group(1)}if c1=={c1}", f'{m.group(1)}\tprint "@c{d[m.group(2)]}"']
    # voiced but without text on the Japanese disc (what is said: four Whisper models + the makers' own notes)
    if name == "t1106":                            # their own text for it is there, switched off
        i = next(k for k, l in enumerate(out) if l.strip() == "voice.play v01601")
        assert out[i + 1].strip() == "timer.wait 360"
        out[i + 1:i + 2] = ["text.open", 'print "@c@[Hikari@]@nStand!"', "timer.wait 130", 'print "_Bow!"',
                            "timer.wait 120", 'print "_Sit!"', "timer.wait 110", "text.close"]
    if name in ("t1104", "t10005"):
        i = next(k for k, l in enumerate(out) if l.startswith("voice.play v01302"))
        out[i + 1:i + 1] = ["text.open", 'print "@c@[Rei@]@nOw^_ow^_ow..._Ah!"']
    if name == "t1202":                            # the author's name "○○○○" appears letter by letter: no spaces in it
        k = [i for i, l in enumerate(out) if l.strip() == 'print "_○"']
        assert len(k) == 4, len(k)
        for i in k[1:]:
            out[i] = out[i].replace("_", "")
    if name == "t3104":
        # "I mustn't run away," once per visit: the Japanese loop would break rows in mid-word, so write each count out,
        # three to a row (three rows are all the box shows); the "(N times)" that followed was below the box anyway
        a = next(k for k, l in enumerate(out) if l.strip() == "c1=countSchool[4]-1") - 1
        z = next(k for k, l in enumerate(out) if "countSchool[4]," in l)
        assert out[a].strip() == 'print "@c"' and z - a == 7, (out[a], z - a)
        say = "I_mustn't_run_away"
        new = []
        for n in range(3, 10):
            rows = [[say] * min(3, n - r) for r in range(0, n, 3)]
            text = "^@n".join("^_".join(r) for r in rows) + "..."
            new += [f"\tif countSchool[4]{'>=' if n == 9 else '=='}{n}", f'\t\tprint "@c{text}"']
        out[a:z + 1] = new
    # dots that appear one after another in a loop: one dot per turn (the English "..." per turn made the box overflow)
    for first, turns, rest in ((r"Should_I_accept_Kaworu's_invitation", "c1=9",
                                ("@nMe^_up_on_stage_at_a_concert^", "_letting_people_hear_my_cello...?")),
                               ("Pied_Piper_of_", "c1=15", ("@nWhat_was_it_again?",))):
        for k in range(len(out)):
            if first not in out[k] or not out[k].lstrip().startswith("print"):
                continue
            p = [i for i in range(k + 1, k + 20) if out[i].lstrip().startswith("print")][:1 + len(rest)]
            if not any(l.strip() == turns for l in out[k:p[0]]):
                continue
            assert out[p[0]].count('"_..."') == 1 and re.search(r'\.\.\.\??"', out[k])
            out[k] = out[k].replace('...?"', '?_"').replace('..."', '"')
            out[p[0]] = out[p[0]].replace("_...", ".")
            for i, t in zip(p[1:], rest):
                out[i] = re.sub('"[^"]*"', lambda m: '"' + t + '"', out[i])
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["fit"] and len(a) > 1:
        sys.exit(1 if fit(a[1:]) else 0)
    elif a[:1] == ["build"]:
        build(os.path.abspath(a[1] if len(a) > 1 else os.path.join(ROOT, "test_j.iso")))
    else:
        print(__doc__)
        sys.exit(2)
