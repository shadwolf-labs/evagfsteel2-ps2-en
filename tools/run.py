#!/usr/bin/env python3
"""
Play a list of steps in the hidden private PCSX2 and take screenshots (captures/OUT/NNN.png).

Usage: run.py IMAGE OUTDIR STEP ...  [--state N] (load save-state slot N first)
Steps:  wait:SECONDS          shot:NAME            press:BUTTON[+BUTTON] (Cross, Circle, Start, Up ...)
        tap:BUTTON:COUNT:GAP  (press COUNT times, GAP seconds apart, screenshot after each: NAME_k)
        save:SLOT  load:SLOT  turbo:on|off (unlimited speed toggle)
        every:SECONDS:TOTAL:BUTTON   (press BUTTON every SECONDS for TOTAL seconds, shot each time; BUTTON may be -)
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "ps2"))
import pcsx2_ctl  # noqa: E402


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    image, out = argv[0], argv[1]
    steps = argv[2:]
    os.makedirs(out, exist_ok=True)
    p = pcsx2_ctl.Pcsx2(image)
    n = 0
    try:
        p.wait_ready()
        for st in steps:
            kind, _, arg = st.partition(":")
            if kind == "wait":
                time.sleep(float(arg))
            elif kind == "shot":
                p.shot(os.path.join(out, f"{n:03d}_{arg}.png"))
                n += 1
            elif kind == "press":
                p.press(*arg.split("+"))
            elif kind == "tap":
                b, cnt, gap = arg.split(":")
                for k in range(int(cnt)):
                    p.press(b)
                    time.sleep(float(gap))
                    p.shot(os.path.join(out, f"{n:03d}_{b}{k}.png"))
                    n += 1
            elif kind == "every":
                gap, total, b = arg.split(":")
                t0 = time.time()
                k = 0
                while time.time() - t0 < float(total):
                    if b != "-":
                        p.press(b)
                    time.sleep(float(gap))
                    p.shot(os.path.join(out, f"{n:03d}_e{k}.png"))
                    n += 1
                    k += 1
            elif kind == "save":
                p.save_state(int(arg))
            elif kind == "load":
                p.load_state(int(arg))
            elif kind == "turbo":
                p.key("O")
            else:
                raise SystemExit(f"unknown step {st}")
    finally:
        p.stop()
    print(n, "screenshots ->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
