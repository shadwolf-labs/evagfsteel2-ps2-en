#!/usr/bin/env python3
"""boxcheck.py [DISC.iso]: add up everything each text box prints on the built disc (loops repeated) and report rows
wider than 504 pixels (the game would break them in mid-word) and boxes with more than 3 rows. Reads the disc, not our lists."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gos2, insert

BACK = str.maketrans({"_": " ", "^": ",", "{": ";", "`": '"'})
PR = re.compile(r'print\s*"([^"]*)"')


def rows(t):
    t = re.sub(r"@\[.*?@\]", "", t).replace("@N", "@n")
    return [insert.width([c for c in r.translate(BACK) if c in insert.WIDTH]) + 20 * sum(ord(c) > 0x2fff or c in "○●" for c in r)
            for r in t.split("@n")]


def called(L, t):
    """what a subroutine prints straight away, without branches (sobs, dots)"""
    if not t.startswith("call "):
        return []
    try:
        i = [l.strip() for l in L].index("#" + t.split()[1]) + 1
    except ValueError:
        return []
    out = []
    while i < len(L) and not L[i].strip().startswith(("return", "if", "goto", "text.wait", "#")):
        if L[i].strip().startswith(("text.open", "text.close")):
            out.append("@c")
        if PR.match(L[i].strip()):
            out.append(PR.match(L[i].strip()).group(1))
        i += 1
    return out


def main(disc):
    s = gos2.Scripts(disc); boxes = bad = 0
    for n, d in zip(s.names, s.data):
        L = [l for l in gos2.decode(d).split("\n")]
        ind = lambda l: len(l) - len(l.lstrip("\t"))
        cur, start, tabs, i, turns, body, prev = "", 0, 0, 0, 0, None, ""
        def done():
            nonlocal boxes, bad
            if not cur: return
            boxes += 1; r = rows(cur)
            if max(r) > 504 or len(r) > 3:
                bad += 1; print(f"{n}:{start} rows {r}: {cur}")
        for i, l in enumerate(L):
            t = l.strip(); m = re.match(r"c\d=(\d+)$", t)
            if m: turns, body, at = int(m.group(1)), "", ind(l)
            for x in ([PR.match(t).group(1)] if PR.match(t) else called(L, t)):
                if x.startswith("@c"): done(); cur, start, tabs = "", i, ind(l); x = x[2:]
                elif ind(l) < tabs and cur: tabs = ind(l)
                cur += x
                if body is not None and turns: body += x
            if t.startswith("loop") and body and turns:
                cur += body * (turns - 1); body, turns = None, 0
            elif t.startswith(("text.open", "text.close", "text.clear", "#", "return", "goto", "if ")):
                done(); cur, body = "", None
        done()
    print(f"{boxes} boxes, {bad} too wide or too long")
    return bad


sys.exit(1 if main(sys.argv[1] if len(sys.argv) > 1 else "test_j.iso") else 0)
