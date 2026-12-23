#!/usr/bin/env python3
"""
Export all player-visible script text as units (one unit = one text box, choice or message string), repeats merged.

  export.py            writes script/ja/units.json (every unit with all its places) and script/ja/batch_NN.tsv
                       (story order, with scene notes as context) + script/ja/names.tsv (speakers with counts)

Batch rows:  id <TAB> kind <TAB> speaker <TAB> japanese       kinds: say (named), nar (no name), choice, msg
  "|" = the text appears in timed pieces (the English needs the same number of pieces), " / " = the original's row break.
  rows starting with # are context only (stage directions, places, repeated lines).
parse() is also used by insert.py, so the places stay in step.
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gos2  # noqa: E402

JP = re.compile(r"[\u3005\u3041-\u30ff\u4e00-\u9fff]")
PRINT = re.compile(r'^(\s*print\s*)"([^"]*)"(.*)$', re.S)
STR = re.compile(r'^(\s*str\d\s*=\s*)"([^"]*)"(.*)$')
SEL = re.compile(r"^\s*select(\.ic)?\s")
NAME = re.compile(r"^@\[(.*?)@\]")
BATCH_CHARS = 5600


def order(name):
    """Story files first, the album (t10xxx, replays) last."""
    n = name[1:-4]
    return (len(n.rstrip("b")) == 5, n)


def parse(lines):
    """Yield ('box', speaker, [(line, prefix, text)...]) / ('choice', line, k, text) / ('msg', line, text) /
    ('note', line, text) for one script (list of its lines)."""
    box = None                                   # [speaker, pieces]
    for i, l in enumerate(lines):
        t = l.strip(" \t\u3000\uf8f3")
        if not t:
            continue
        if t[0] == ";":
            if box is None or True:
                c = t.lstrip(";").strip(" \t\u3000-=*")
                if t[1:2] not in (";", "/") and JP.search(c) and not re.match(r"(print|voice|select|text)", c):
                    yield ("note", i, c)
            continue
        m = PRINT.match(l)
        if m:
            txt = m.group(2)
            start = "@c" in txt
            body = re.sub(r"^\s*@c", "", txt)
            if start or box is None:
                if box:
                    yield ("box", box[0], box[1])
                n = NAME.match(body)
                box = [n.group(1) if n else "", []]
                if n:
                    body = body[n.end():]
            box[1].append((i, body, start))
            continue
        k = re.match(r"#|[A-Za-z_0-9.]+", t)
        k = k.group() if k else ""
        if box and (k in ("text.open", "text.clear", "text.close", "#", "return", "goto", "call", "load", "select",
                          "select.ic") or k == "text.wait"):
            # text.wait: the next print without @c would add to the box; keep it as a new unit (continuation)
            if k != "text.wait":
                yield ("box", box[0], box[1])
                box = None
        m = STR.match(l)
        if m and JP.search(m.group(2)):
            yield ("msg", i, m.group(2))
        if SEL.match(l):
            for j, s in enumerate(re.findall(r'"([^"]*)"', l)):
                if JP.search(s) or s.strip():
                    yield ("choice", i, j, s)
        if k == "#":
            yield ("label", i, t)
    if box:
        yield ("box", box[0], box[1])


def clean(s):
    return s.replace("@n", " / ").strip(" \u3000")


def key_of(ev):
    if ev[0] == "box":
        ps = [clean(b[1]) for b in ev[2]]
        ps[0] = re.sub(r"^/ ", "", ps[0])
        return ("say" if ev[1] else "nar", ev[1], "|".join(ps))
    if ev[0] == "choice":
        return ("choice", "", ev[3])
    return ("msg", "", clean(ev[2]))


def main():
    s = gos2.Scripts()
    files = sorted(range(len(s.names)), key=lambda i: order(s.names[i]))
    units = collections.OrderedDict()
    rows = []                                      # (file, kind, ...)
    names = collections.Counter()
    for fi in files:
        fn = s.names[fi][:-4]
        rows.append((fn, "#", f"===== file {fn} ====="))
        for ev in parse(gos2.decode(s.data[fi]).split("\n")):
            if ev[0] == "note":
                rows.append((fn, "#", ev[2]))
                continue
            if ev[0] == "label":
                continue
            k = key_of(ev)
            if not re.search(r"\w", k[2]) and not JP.search(k[2]) and not re.sub(r"[|/ ]", "", k[2]):
                continue                              # empty box
            if k[1]:
                names[k[1]] += 1
            place = [fn, [p[0] for p in ev[2]]] if ev[0] == "box" else [fn, ev[1], ev[2]] if ev[0] == "choice" else [fn, ev[1]]
            if k in units:
                units[k]["places"].append(place)
                rows.append((fn, "=", k))
            else:
                units[k] = {"id": f"U{len(units):04d}", "kind": k[0], "speaker": k[1], "ja": k[2], "places": [place]}
                rows.append((fn, "+", k))
    out = os.path.join(gos2.ROOT, "script", "ja")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "units.json"), "w", encoding="utf-8") as w:
        json.dump(list(units.values()), w, ensure_ascii=False, indent=0)
    with open(os.path.join(out, "names.tsv"), "w", encoding="utf-8", newline="\n") as w:
        w.writelines(f"{n}\t{c}\n" for n, c in names.most_common())
    for f in os.listdir(out):
        if f.startswith("batch_"):
            os.remove(os.path.join(out, f))
    # batches: whole files, about BATCH_CHARS new characters each
    by, size = collections.OrderedDict(), collections.Counter()
    for r in rows:
        by.setdefault(r[0], []).append(r)
        if r[1] == "+":
            size[r[0]] += len(JP.findall(r[2][2]))
    groups, cur, n = [], [], 0
    for fn in by:
        if cur and n + size[fn] > BATCH_CHARS * 1.15 or (cur and fn == "t1105"):
            groups.append(cur)
            cur, n = [], 0
        cur.append(fn)
        n += size[fn]
    groups.append(cur)
    for g, fns in enumerate(groups):
        g = "00a" if g == 0 else f"{g - 1:02d}"     # 00a = the prologue, the style sample
        lines, new, last = [], 0, None
        for fn in fns:
            body = by[fn]
            if not any(r[1] == "+" for r in body):
                continue
            for r in body:
                if r[1] == "#":
                    line = "# " + r[2]
                else:
                    u = units[r[2]]
                    line = "\t".join((u["id"], u["kind"], u["speaker"], u["ja"]))
                    if r[1] == "=":
                        line = f"# (repeat {u['id']}) {u['speaker']}: {u['ja']}"
                    else:
                        new += 1
                if line != last:
                    lines.append(line)
                last = line
        with open(os.path.join(out, f"batch_{g}.tsv"), "w", encoding="utf-8", newline="\n") as w:
            w.write("\n".join(lines) + "\n")
        print(f"batch_{g}: {fns[0]}-{fns[-1]} {new} units, {sum(size[f] for f in fns)} chars, {len(lines)} rows")
    c = collections.Counter(u["kind"] for u in units.values())
    print(len(units), dict(c), "places", sum(len(u["places"]) for u in units.values()))


if __name__ == "__main__":
    main()
