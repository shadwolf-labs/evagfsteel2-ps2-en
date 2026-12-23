#!/usr/bin/env python3
"""
Play scripts by itself in the hidden emulator and note which text lines were on screen.

  autoplay.py OUTDIR MAXSECONDS_PER_SCRIPT SCRIPT ... | all      autoplay.py OUTDIR report
  autoplay.py OUTDIR story SEED SECONDS      real play from NEW GAME, no jumps, random choices
Presses on, picks menu entries at random, and jumps to labels whose text has not been seen (never into subroutines).
Results are added to OUTDIR/seen.json, stalls and crashes to OUTDIR/problems.tsv, a small picture of each new text
box to OUTDIR/SCRIPT/. Runs in fast-forward. Jumps skip what normally sets flags/pictures, so odd backgrounds are normal.
"""
import json, os, random, re, sys, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import tour, pcsx2_ctl, gos2
from PIL import Image

LOG = os.path.join(tour.ROOT, "captures", "pcsx2", "logs", "emulog.txt")


class Script:
    def __init__(self, s, name):
        raw = bytes(b ^ 0x80 if b else 0 for b in s.data[s.index(name)][16:])
        self.off, self.txt, i = [], [], 0
        while i < len(raw):
            if raw[i] == 0:
                i += 1
                continue
            j = raw.find(b"\0", i)
            j = len(raw) if j < 0 else j
            self.off.append(i); self.txt.append(raw[i:j].decode("cp932", "replace").strip()); i = j
        self.text = {k for k, t in enumerate(self.txt) if t.startswith("print")}
        subs = {t.split()[1] for t in self.txt if t.startswith("call ") and len(t.split()) > 1}
        self.labels = [(k, t[1:]) for k, t in enumerate(self.txt) if t.startswith("#") and t[1:] not in subs and "Skip" not in t]

    def at(self, ptr):
        import bisect
        return bisect.bisect_right(self.off, ptr - 0x500010) - 1

    def box(self, k):
        """text lines shown together when the pointer rests at line k"""
        out = []
        for i in range(k, max(-1, k - 40), -1):
            t = self.txt[i]
            if i in self.text:
                out.append(i)
            elif out and (t.startswith(("text.wait", "text.open", "text.cls", "#", "goto", "select"))):
                break
            elif i < k - 1 and t.startswith(("#", "goto", "text.wait")):
                break
        return out


def boot():
    p = pcsx2_ctl.Pcsx2(tour.DISC)
    p.wait_ready()
    tour.new_game(p, p.pine)
    p.key("O", hold=0.05, after=0.2)          # unlimited speed
    return p


def story(out, seed, secs, normal=False):
    """from NEW GAME on without any jump, random choices; new game again after an ending. Log: story_SEED.log"""
    f = os.path.join(out, "seen.json")
    seen = {k: set(v) for k, v in json.load(open(f)).items()} if os.path.exists(f) else {}
    S = gos2.Scripts(tour.DISC); rnd = random.Random(seed); log = open(os.path.join(out, f"story_{seed}.log"), "a", encoding="utf-8")
    def note(*x): print(f"{time.time()-t0:6.0f}s", *x, file=log, flush=True)
    t0 = time.time(); p = boot(); m = p.pine
    if normal: p.key("O", hold=.05, after=.2)
    n = None; c = None; last = -1; still = time.time(); task = 4; fresh = 0; stuck = 0; pick = None; ban = set()
    try:
        while time.time() - t0 < secs:
            tk = m.read32(tour.TASK)
            if tk != task: note("task", task, "->", tk); task = tk; still = time.time()
            if tk != 4:
                p.press("Circle" if tk != 7 else rnd.choice(("Cross", "Circle")), hold=.03, after=.15)
                if tk == 3 and time.time() - still > 5: tour.new_game(p, m); still = time.time()
                if time.time() - still > 60:
                    note("STUCK in task", tk); p.shot(os.path.join(out, f"stuck_{seed}_{stuck}.png")); stuck += 1; p.stop(); time.sleep(1); p = boot(); m = p.pine; still = time.time()
                continue
            now = bytes(m.read8(tour.NAME + i) for i in range(8)).split(b"\0")[0].decode("ascii", "replace")
            if now[:3] == "t99" and pick and time.time() - t0 < secs:      # game over: again from this script, without that choice
                ban.add(pick); note("GAME OVER after", pick, "from", n); time.sleep(.5); tour.start(p, m, n)
                w = time.time()
                while m.read32(tour.LOADED) != 1 and time.time() - w < 8: time.sleep(.01)
                pick = None; still = time.time(); continue
            if now != n and now + ".dat" in S.names:
                n = now; c = Script(S, n); got = seen.setdefault(n, set()); note("script", n)
            v = m.read32(tour.LINE); k = c.at(v)
            if v != last: last, still = v, time.time()
            cur = c.txt[k] if 0 <= k < len(c.txt) else ""
            b = [x for x in c.box(k) if x not in got] if cur.startswith(("text.wait", "select", "command", "timer.wait")) else []
            if b:
                time.sleep(.06)
                if m.read32(tour.LINE) == v:
                    got.update(b); fresh += len(b); q = os.path.join(out, "tmp.png"); p.shot(q); os.makedirs(os.path.join(out, n), exist_ok=True)
                    Image.open(q).convert("RGB").resize((400, 300)).save(os.path.join(out, n, f"{k:05d}.jpg"), quality=60)
            if cur.startswith("command"): p.press(rnd.choice(("Square", "Triangle", "Circle", "Triangle")), hold=.03, after=.03)
            elif cur.startswith("select"):
                num = max(1, len(re.findall('"[^"]*"', cur)))
                free = [i for i in range(num) if (n, k, i) not in ban] or list(range(num))
                i = rnd.choice(free)
                for _ in range(i): p.press("Down", hold=.03, after=.04)
                if m.read32(tour.LINE) == v: pick = (n, k, i)
                p.press("Circle", hold=.03, after=.05)
            else: p.press("Circle", hold=.03, after=.02)
            if time.time() - still > 40:
                note("STALL", n, "line", k, cur); p.shot(os.path.join(out, f"stuck_{seed}_{stuck}.png")); stuck += 1; p.stop(); time.sleep(1); p = boot(); m = p.pine; still = time.time(); n = None
    except Exception as e:
        note("ERROR", type(e).__name__, e, n, last); raise
    finally:
        note("end: new lines", fresh); json.dump({k: sorted(v) for k, v in seen.items()}, open(f, "w")); p.stop()


def main(a):
    out = a[0]; os.makedirs(out, exist_ok=True)
    f = os.path.join(out, "seen.json")
    seen = {k: set(v) for k, v in json.load(open(f)).items()} if os.path.exists(f) else {}
    S = gos2.Scripts(tour.DISC)
    allnames = [n[:-4] for n in S.names if n.startswith("t") and n[1:2].isdigit()]
    if a[1] == "story":
        story(out, int(a[2]), float(a[3])); return
    if a[1] == "report":
        tot = got = 0
        for n in allnames:
            c = Script(S, n); g = len(seen.get(n, set()) & c.text); tot += len(c.text); got += g
            print(f"{n}:{g}/{len(c.text)}", end="  ")
        print(f"\nseen {got} of {tot} text lines"); return
    names = allnames if a[2:] == ["all"] else a[2:]
    df = os.path.join(out, f"done_{a[1]}.json"); done = json.load(open(df)) if os.path.exists(df) else []
    prob = open(os.path.join(out, "problems.tsv"), "a", encoding="utf-8")
    rnd = random.Random(1); p = boot(); m = p.pine
    def save(): json.dump({k: sorted(v) for k, v in seen.items()}, open(f, "w"))
    try:
        end = time.time() + float(os.environ.get("AUTO_TOTAL", "3300"))   # stops by itself, emulator included
        for n in names:
            if time.time() > end: break
            if n in done: continue
            if m.read32(tour.TASK) != 4: p.stop(); p = boot(); m = p.pine
            c = Script(S, n); got = seen.setdefault(n, set()); tried = {}; t0 = time.time(); shots = 0
            os.makedirs(os.path.join(out, n), exist_ok=True)
            first = True; stalls = 0
            while time.time() - t0 < float(a[1]) and c.text - got:
                target = None
                if not first:                 # label just before unseen text, least tried first
                    cand = {}
                    for x in c.text - got:
                        l = [k for k, _ in c.labels if k < x]
                        if l: cand[l[-1]] = 1
                    cand = [k for k in cand if tried.get(k, 0) < 3]
                    if not cand: break
                    target = min(cand, key=lambda k: (tried.get(k, 0), k)); tried[target] = tried.get(target, 0) + 1
                try:
                    tour.start(p, m, n); w = time.time()
                    while m.read32(tour.LOADED) != 1 and time.time() - w < 8: time.sleep(.01)
                    if target is not None:
                        time.sleep(.15); m.write32(tour.LINE, 0x500010 + c.off[target])
                    first = False; last = -1; still = time.time(); new = time.time(); name4 = n.encode()[:4]
                    while time.time() - t0 < float(a[1]):
                        v = m.read32(tour.LINE); k = c.at(v)
                        if m.read32(tour.TASK) != 4: raise RuntimeError(f"task {m.read32(tour.TASK)}")
                        if bytes(m.read8(tour.NAME + i) for i in range(len(n) + 1)) != n.encode() + b"\0": break
                        if v != last: last, still = v, time.time()
                        cur = c.txt[k] if k >= 0 else ""
                        b = [x for x in c.box(k) if x not in got] if cur.startswith(("text.wait", "select", "command", "timer.wait")) else []
                        if b and m.read32(tour.LINE) == v:
                            time.sleep(.06)
                            if m.read32(tour.LINE) == v:
                                got.update(b); new = time.time()
                                q = os.path.join(out, "tmp.png"); p.shot(q)
                                Image.open(q).convert("RGB").resize((400, 300)).save(os.path.join(out, n, f"{k:05d}.jpg"), quality=60); shots += 1
                        if cur.startswith("command"): p.press(rnd.choice(("Square", "Triangle", "Circle")), hold=.03, after=.03)
                        elif cur.startswith("select"):
                            for _ in range(rnd.randrange(rnd.choice((3, 9)))): p.press("Down", hold=.03, after=.03)
                            p.press("Circle", hold=.03, after=.03)
                        else: p.press("Circle", hold=.03, after=.02)
                        if time.time() - still > 12:
                            prob.write(f"{n}\tstall\tline {k}\t{cur}\tfrom {target}\n"); prob.flush(); raise RuntimeError("stalled, emulator restarted")
                        if time.time() - new > 15: break
                    if stalls > 3: raise RuntimeError("many stalls")
                except Exception as e:
                    prob.write(f"{n}\t{type(e).__name__}\t{e}\tline {c.at(last)}\tfrom {target}\n"); prob.flush()
                    p.stop(); time.sleep(1); p = boot(); m = p.pine; stalls = 0
            done.append(n); json.dump(done, open(df, "w"))
            save(); print(n, f"{len(got & c.text)}/{len(c.text)}", f"{time.time()-t0:.0f}s", shots, flush=True)
    finally:
        save(); p.stop(); prob.close()


if __name__ == "__main__":
    main(sys.argv[1:])
