#!/usr/bin/env python3
"""
Jump to scenes in the hidden emulator and play them by pressing Circle, with screenshots.

  tour.py OUTDIR SECONDS SCRIPT ...   (SCRIPT like t1101, t1101:label, or "all")
Each script is started from its first line by writing its name where the game keeps it (0x1B10BC) and clearing the
"script loaded" word (0x1B10B0) - what the game's own script.change does. Variables keep their values, so branches
can differ from real play. OUTDIR/log.tsv: script, how often the script line moved, last line pointer, screenshots.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(HERE, "ps2")]
import pcsx2_ctl  # noqa: E402

DISC = os.environ.get("TOUR_ISO", os.path.join(ROOT, "test_j.iso"))
NAME, LOADED, TASK, LINE, BUSY = 0x1B10BC, 0x1B10B0, 0x1A81B0, 0x1B12C4, 0x1A82D4


def start(p, m, name):
    for i, b in enumerate(name.encode() + b"\0"):
        m.write8(NAME + i, b)
    # the game has one file loader for everything: jumping while a picture loads puts the wrong file in the script's
    # place and crashes (the Japanese disc too). 0x1A82D4 = 0 means it is idle.
    idle, t0 = 0, time.time()
    while idle < 6 and time.time() - t0 < 10:
        idle = idle + 1 if m.read32(BUSY) == 0 else 0
        time.sleep(0.02)
    m.write32(LOADED, 0)


def goto(m, spec):
    """After the script is loaded, move its line pointer to a label."""
    name, label = spec.split(":")[:2]
    import gos2
    s = gos2.Scripts(DISC)
    d = s.data[s.index(name)]
    raw = bytes(b ^ 0x80 if b else 0 for b in d[16:])
    o = raw.index(b"\0#" + label.encode("cp932") + b"\0") + 1 + 16
    t0 = time.time()
    while m.read32(LOADED) != 1 and time.time() - t0 < 5:
        time.sleep(0.02)
    time.sleep(0.4)
    m.write32(LINE, 0x500000 + o)


def new_game(p, m):
    """Real NEW GAME until the first story script (t1101) runs."""
    t0 = time.time()
    while time.time() - t0 < 90:
        p.press("Circle", hold=0.05, after=0.4)
        if (m.read32(NAME), m.read8(NAME + 4)) == (int.from_bytes(b"t110", "little"), ord("1")):
            break
    for _ in range(8):
        p.press("Circle", hold=0.05, after=0.4)


def main(argv):
    out, secs, names = argv[0], float(argv[1]), argv[2:]
    if names == ["all"]:
        sys.path.insert(0, HERE)
        import gos2
        names = [n[:-4] for n in gos2.Scripts().names if n.startswith("t") and n[1:2].isdigit()]
    os.makedirs(out, exist_ok=True)
    p = pcsx2_ctl.Pcsx2(DISC)
    log = open(os.path.join(out, "log.tsv"), "a", encoding="utf-8")
    try:
        p.wait_ready()
        m = p.pine
        new_game(p, m)
        moves = 9
        for n in names:
            if moves < 3 or m.read32(TASK) != 4:   # stalled, or a menu got opened: start afresh (loading a state breaks the music)
                p.stop()
                p = pcsx2_ctl.Pcsx2(DISC)
                p.wait_ready()
                m = p.pine
                new_game(p, m)
            start(p, m, n.split(":")[0])
            if ":" in n:
                goto(m, n)
                n = re.sub(r"[^\w]", "-", n)
            t0, last, moves, k = time.time(), -1, 0, 0
            nextshot = t0 + 2
            while time.time() - t0 < secs:
                p.press("Circle", hold=0.05, after=0.15)
                v = m.read32(LINE)
                moves += v != last
                last = v
                if time.time() >= nextshot:
                    p.shot(os.path.join(out, f"{n}_{k}.png"))
                    k += 1
                    nextshot += max(2, (secs - 2) / 5)
            log.write(f"{n}\t{moves}\t{last}\t{k}\ttask {m.read32(TASK)}\n")
            log.flush()
    finally:
        p.stop()
        log.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) if len(sys.argv) > 3 else print(__doc__))
