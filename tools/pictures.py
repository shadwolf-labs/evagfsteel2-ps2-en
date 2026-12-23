#!/usr/bin/env python3
"""
English pictures (needs Pillow + numpy: run without -I).

  pictures.py preview [NAME ...]   work/pics_en/NAME.png (all, or only the named ones)
  apply(OUT.iso)                   used by insert.py build: writes every redrawn picture in place in 001.AFS

A picture is 16 bytes (u32 BE total size, width, height, stride) + RGBA, alpha 0..0x80; it is replaced by one of the
same size, so nothing on the disc moves. The Japanese is painted out first (the same way every time, always starting
from the original disc), then the English is drawn. Fonts: Times New Roman Bold (Windows) for the game's Mincho
lettering, Cabin Condensed Bold (tools/fonts) for its small labels.
"""
import os
import struct
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gos2  # noqa: E402

AFS, IDX, COUNT, S = 1311 * 2048, 1214 * 2048, 1515, 2048
SERIF = r"C:\Windows\Fonts\timesbd.ttf"
SANS = os.path.join(HERE, "fonts", "CabinCondensed-Bold.ttf")
HEAVY = r"C:\Windows\Fonts\ariblk.ttf"
HAND = r"C:\Windows\Fonts\comicbd.ttf"
OUT = os.path.join(ROOT, "work", "pics_en")


class Disc:
    def __init__(self):
        self.f = open(gos2.ISO, "rb")
        self.f.seek(IDX)
        x = self.f.read(16 + 32 * COUNT)
        self.f.seek(AFS + 8)
        t = self.f.read(8 * COUNT)
        self.where = {}
        for i in range(COUNT):
            n = x[16 + 32 * i:40 + 32 * i].split(b"\0")[0].decode("cp932")
            self.where[n[:-4]] = struct.unpack_from("<II", t, 8 * i)

    def raw(self, name):
        o, s = self.where[name]
        self.f.seek(AFS + o)
        return self.f.read(s)


class Pic:
    """float RGBA picture, alpha 0..1."""

    def __init__(self, raw):
        self.head = raw[:16]
        _, self.w, self.h, self.st = struct.unpack(">4I", self.head)
        n = 16 + self.st * self.h * 4
        self.tail = raw[n:]
        self.a = np.frombuffer(raw[16:n], np.uint8).reshape(self.h, self.st, 4).astype(np.float32)
        self.a[..., 3] /= 128.0
        self.orig = self.a.copy()

    def bytes(self):
        a = self.a.copy()
        a[..., 3] *= 128.0
        return self.head + np.clip(a + 0.5, 0, 255).astype(np.uint8).tobytes() + self.tail

    def image(self):
        a = self.a[:, :self.w].copy()
        a[..., 3] = np.clip(a[..., 3], 0, 1) * 255
        return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), "RGBA")

    # ---- painting out
    def lum(self):
        return self.a[..., :3].mean(-1)

    def clear(self, box, rgba=(0, 0, 0, 1)):
        x0, y0, x1, y1 = box
        self.a[y0:y1, x0:x1] = rgba

    def mask(self, box, test):
        m = np.zeros(self.a.shape[:2], bool)
        x0, y0, x1, y1 = [max(0, int(v)) for v in box]
        m[y0:y1, x0:x1] = test(self.a[y0:y1, x0:x1])
        return m

    def diffuse(self, m, grow=2, rounds=400):
        """Fill the masked pixels smoothly from their surroundings (coarse to fine)."""
        for _ in range(grow):
            p = np.pad(m, 1)
            m = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:] | \
                p[:-2, :-2] | p[2:, 2:] | p[:-2, 2:] | p[2:, :-2]
        if not m.any():
            return
        ys, xs = np.where(m)
        y0, y1 = max(0, ys.min() - 2), min(self.h, ys.max() + 3)
        x0, x1 = max(0, xs.min() - 2), min(self.w, xs.max() + 3)
        a, k = self.a[y0:y1, x0:x1], m[y0:y1, x0:x1]
        # first guess: grow the known pixels inwards
        v, known = a * (~k)[..., None], (~k).astype(np.float32)
        while (known == 0).any():
            pv, pk = np.pad(v, ((1, 1), (1, 1), (0, 0))), np.pad(known, 1)
            sv = pv[:-2, 1:-1] + pv[2:, 1:-1] + pv[1:-1, :-2] + pv[1:-1, 2:]
            sk = pk[:-2, 1:-1] + pk[2:, 1:-1] + pk[1:-1, :-2] + pk[1:-1, 2:]
            new = (known == 0) & (sk > 0)
            if not new.any():
                break
            v[new] = sv[new] / sk[new][:, None]
            known[new] = 1
        for _ in range(rounds):
            p = np.pad(v, ((1, 1), (1, 1), (0, 0)), "edge")
            v[k] = ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)[k]
        self.a[y0:y1, x0:x1] = np.where(k[..., None], v, a)

    def rowfill(self, box):
        """Fill a box row by row between its left and right neighbours (striped panels)."""
        x0, y0, x1, y1 = box
        t = np.linspace(0, 1, x1 - x0, dtype=np.float32)[None, :, None]
        l = self.a[y0:y1, x0 - 3:x0].mean(1)[:, None]
        r = self.a[y0:y1, x1:x1 + 3].mean(1)[:, None]
        self.a[y0:y1, x0:x1] = l * (1 - t) + r * t

    # ---- drawing
    def ink(self, cov, rgb):
        """Lay colour RGB over the picture with coverage 0..1."""
        cov = cov[..., None]
        al = self.a[..., 3:]
        na = cov + al * (1 - cov)
        self.a[..., :3] = np.where(na > 0, (np.array(rgb, np.float32) * cov + self.a[..., :3] * al * (1 - cov))
                                   / np.maximum(na, 1e-6), self.a[..., :3])
        self.a[..., 3:] = na

    def text(self, s, x, y, size, rgb=(255, 255, 255), font=SERIF, anchor="lm", sx=1.0, fit=None, slope=0.0,
             outline=None, stroke=0):
        """Text at x, y (Pillow anchor). sx squeezes it sideways, fit = widest allowed, slope = rise per pixel."""
        cov, over = text_cov(s, size, font, sx, fit, stroke)
        h, w = cov.shape
        ax = {"l": 0, "m": w / 2, "r": w}[anchor[0]]
        asc = over
        ay = {"m": asc["mid"], "s": asc["base"], "a": 0}[anchor[1]]
        big = np.zeros(self.a.shape[:2], np.float32)
        ox, oy = int(round(x - ax)), y - ay
        for i in range(w):
            cx = ox + i
            if not 0 <= cx < self.w:
                continue
            top = oy - slope * (cx - x)
            t0 = int(np.floor(top))
            fr = top - t0 if slope else 0.0
            if not slope:
                t0 = int(round(top))
            col = np.concatenate([cov[:, i], [0]]) * (1 - fr) + np.concatenate([[0], cov[:, i]]) * fr
            a, b = max(0, t0), min(self.h, t0 + h + 1)
            if b > a:
                big[a:b, cx] = np.maximum(big[a:b, cx], col[a - t0:b - t0])
        if outline:
            p = np.pad(big, 1)
            o = np.max([p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx]
                        for dy in (-1, 0, 1) for dx in (-1, 0, 1)], 0)
            self.ink(o, outline)
        self.ink(big, rgb)
        return w


def text_cov(s, size, font, sx, fit, stroke=0, ss=4):
    f = ImageFont.truetype(font, int(size * ss))
    asc, desc = f.getmetrics()
    w = int(f.getlength(s)) + 2 * ss
    im = Image.new("L", (w + 2 * stroke * ss, asc + desc))
    ImageDraw.Draw(im).text((ss + stroke * ss, 0), s, 255, f, stroke_width=stroke * ss)
    tw = im.width / ss * sx
    if fit and tw > fit:
        tw = fit
    im = im.resize((max(1, round(tw)), round(im.height / ss)), Image.BOX if tw == im.width / ss else Image.LANCZOS)
    cap = f.getbbox("H", anchor="ls")
    base = asc / ss
    return np.asarray(im, np.float32) / 255, {"base": base, "mid": base + cap[1] / ss / 2}


WHITE, BLACK, RED = (255, 255, 255), (0, 0, 0), (255, 0, 0)
PICS = {}


def pic(*names):
    def deco(fn):
        for n in names:
            PICS[n] = fn
        return fn
    return deco


# ---------------------------------------------------------------- chapter cards
def lines(p, items, sx=0.72):
    """items: text, x, y (left, middle), size[, colour]"""
    p.clear((0, 0, p.st, p.h))
    for s, x, y, size, *c in items:
        rgb = c[0] if c else WHITE
        p.text(s, x, y, size, rgb, sx=sx)


def two(p, a, b, x, y, size, ca=WHITE, cb=RED, sx=0.72):
    """One line in two colours."""
    w = p.text(a, x, y, size, ca, sx=sx)
    p.text(b, x + w + size * 0.12, y, size, cb, sx=sx)


CARDS = {
    "dai0": lambda p: lines(p, [("PROLOGUE", 70, 62, 42), ("THE RETURN OF", 40, 170, 78),
                                ("EVANGELION", 40, 262, 110, RED)]),
    "dai1": lambda p: lines(p, [("CHAPTER 1", 70, 62, 42), ("HAPPY", 70, 170, 100), ("SCHOOL", 210, 285, 122),
                                ("DAYS", 330, 395, 122)]),
    "dai2": lambda p: lines(p, [("CHAPTER 2", 70, 62, 42), ("THE ADVENTURES OF", 70, 160, 66),
                                ("SHINJI", 70, 265, 130), ("AND HIS FRIENDS", 130, 375, 72)]),
    "dai3": lambda p: (lines(p, [("CHAPTER 3", 70, 62, 42), ("THE TACTICS OF", 70, 190, 80)]),
                       p.text("LOVE", 230, 320, 170, RED, sx=0.72)),
    "dai4": lambda p: lines(p, [("CHAPTER 4", 70, 62, 42), ("KAWORU", 70, 165, 110), ("AND THE", 250, 258, 64),
                                ("CONCERT", 220, 355, 108)]),
    "dai5": lambda p: (lines(p, [("CHAPTER 5", 70, 62, 42), ("SPENDING THE", 180, 180, 70)]),
                       p.text("NIGHT", 70, 290, 150, RED, sx=0.72), p.text("TOGETHER", 300, 395, 76, sx=0.72)),
    "dai6": lambda p: (lines(p, [("CHAPTER 6", 70, 62, 42), ("A", 70, 270, 90)]),
                       p.text("PARADISE", 130, 270, 124, RED, sx=0.72), p.text("FOR ADULTS", 270, 375, 74, sx=0.72)),
    "dai7": lambda p: (lines(p, [("CHAPTER 7", 70, 62, 42), ("THE FINAL", 60, 210, 110)]),
                       p.text("BATTLE", 130, 345, 154, RED, sx=0.72)),
}


@pic(*CARDS, "dai8", "dai0e", "daieva", "c082", "c233")
def card(p, name):
    if name in CARDS:
        CARDS[name](p)
        return
    bg = tuple(p.a[2, 2, :3]) + (1.0,)
    p.clear((0, 0, p.st, p.h), bg)
    if name == "dai8":
        p.text("FINAL CHAPTER", 320, 118, 42, sx=0.72, anchor="mm")
        p.text("UNTIL WE MEET AGAIN", 320, 242, 66, sx=0.72, anchor="mm")
    elif name == "dai0e":
        p.text("The story moves on", 320, 116, 34, font=SANS, anchor="mm")
        p.text("to the next day...", 320, 184, 34, font=SANS, anchor="mm")
    elif name == "daieva":
        p.text("Neon Genesis Evangelion", 592, 280, 21, font=SANS, anchor="rm")
        p.text("Girlfriend of Steel 2nd", 592, 312, 24, font=SANS, anchor="rm")
    elif name == "c082":
        p.text("THEN CAME", 60, 110, 90, sx=0.72)
        p.text("SUNDAY", 160, 235, 138, sx=0.72)
    else:
        p.text("TEN YEARS LATER", 320, 240, 82, sx=0.72, anchor="mm")


# ---------------------------------------------------------------- title screen
# text box on title_ps2_parts (green, selected), the same box on title_ps2 (orange), English
BUTTONS = [((108, 15, 196, 36), "START"), ((108, 63, 195, 85), "CONTINUE"),
           ((361, 15, 432, 32), "GALLERY"), ((421, 64, 490, 84), "DISPLAY")]


def button(p, box, s):
    """Replace the lettering in a striped button by S in the lettering's own colour."""
    x0, y0, x1, y1 = box
    a = p.a[y0:y1, x0:x1, :3]
    lum = a.sum(-1)
    rgb = np.median(a[lum >= np.percentile(lum, 88)], 0)
    p.rowfill(box)
    p.text(s, (x0 + x1) / 2, (y0 + y1) / 2 + .5, y1 - y0 + 1, tuple(rgb), font=SANS, anchor="mm", fit=x1 - x0 - 2)


@pic("title_ps2_parts")
def title_parts(p, _):
    for box, s in BUTTONS:
        button(p, box, s)


@pic("title_ps2")
def title(p, _):
    for (x0, y0, x1, y1), s in BUTTONS:
        button(p, (x0, y0 + 275, x1, y1 + 275), s)
    # copyright rows moved closer together ("TV Tokyo" for the Japanese name): the screen shows only 448 of the 480
    # lines, and the last ones are lost on many televisions
    white = tuple(p.a[470, 5, :3]) + (1.0,)
    p.clear((446, 388, 640, 414), white)
    row1, row2 = p.a[389:413].copy(), p.a[413:435].copy()
    p.clear((0, 378, p.st, 480), white)
    p.a[377:401], p.a[397:419] = np.minimum(p.a[377:401], row1), row2
    font = r"C:\Windows\Fonts\times.ttf"
    p.text("TV Tokyo", 454, 389, 20, (40, 40, 40), font=font)
    p.text("Translation by shadwolf-labs", 320, 426, 18, (40, 40, 40), font=font, anchor="mm")


# ---------------------------------------------------------------- in-game panels
@pic("system", "system2")
def system(p, _):
    for x0, y0, x1, y1, s in ((374, 166, 424, 188, "MOVE"), (166, 202, 216, 224, "LOOK"),
                              (424, 202, 474, 224, "TALK")):
        a = p.a[y0:y1, x0:x1, :3]
        lum = a.sum(-1)
        rgb = tuple(a[lum >= np.percentile(lum, 95)].mean(0))
        back = np.median(a[lum <= np.percentile(lum, 50)], 0)
        p.clear((x0, y0, x1, y1), tuple(back) + (1.0,))
        p.text(s, (x0 + x1) / 2, (y0 + y1) / 2, 19, rgb, font=SANS, anchor="mm")
    # the "loading" sprite: 94x79 at 544,298
    a = p.a[298:377, 544:638]
    rgb = np.median(a[a[..., 3] > .9][:, :3], 0)
    p.clear((544, 298, 638, 377), tuple(rgb) + (0.0,))
    p.text("Loading...", 591, 337, 22, tuple(rgb), font=SERIF, anchor="mm", fit=92)


CHAPTERS = [("Prologue", "The Return of Evangelion"), ("Chapter 1", "Happy School Days"),
            ("Chapter 2", "Adventures of Shinji & Friends"), ("Chapter 3", "The Tactics of Love"),
            ("Chapter 4", "Kaworu and the Concert"), ("Chapter 5", "Spending the Night Together"),
            ("Chapter 6", "A Paradise for Adults"), ("Chapter 7", "The Final Battle"),
            ("Final Ch.", "Until We Meet Again")]


@pic("save3")
def save3(p, _):
    """9 rows of 29 px; left half (317 px) = selected slot, right half = the others."""
    cols = {}
    for k, x in ((0, 0), (1, 317)):
        for part, (a, b) in (("n", (0, 95)), ("t", (112, 317))):
            z = p.a[:, x + a:x + b]
            cols[k, part] = tuple(np.median(z[z[..., 3] > .95][:, :3], 0))
    p.a[..., 3] = 0
    for i, (n, t) in enumerate(CHAPTERS):
        for k, x in ((0, 0), (1, 317)):
            p.a[29 * i:29 * i + 29, x:x + 100, :3] = cols[k, "n"]
            p.a[29 * i:29 * i + 29, x + 100:x + 317, :3] = cols[k, "t"]
            p.text(n, x + 48, 29 * i + 14, 23, cols[k, "n"], anchor="mm", fit=92)
            p.text(t, x + 217, 29 * i + 14, 18, cols[k, "t"], anchor="mm", fit=192)


# ---------------------------------------------------------------- railway map
MAP = [  # box around the lettering, text centre, slope, English
    ((337, 47, 416, 90), (378, 69), "Sengokuhara Station"), ((413, 77, 470, 116), (441, 97), "Gora Station"),
    ((463, 128, 535, 174), (500, 151), "Kowakudani Station"), ((476, 204, 565, 252), (520, 228), "Shin-Miyanoshita Station"),
    ((514, 262, 600, 310), (557, 286), "Hakone-Yumoto Station"), ((136, 97, 212, 143), (174, 120), "New Kichijoji Station"),
    ((64, 152, 152, 204), (108, 179), "Tokyo-3 Station"), ((62, 216, 126, 262), (94, 240), "Togendai Station"),
    ((34, 295, 134, 353), (84, 325), "Artificial Evolution Lab. Sta."), ((86, 339, 160, 380), (124, 360), "GeoFront"),
    ((250, 255, 341, 304), (296, 280), "Hakone-en Bus Stop"), ((262, 320, 350, 366), (306, 344), "Moto-Hakone Bus Stop")]


def unletter(p, box):
    """Take the lettering off a green label: every column gets the label's own colour in that column back."""
    x0, y0, x1, y1 = box
    x0, x1, y0, y1 = x0 - 6, x1 + 6, y0 - 6, y1 + 6
    a = p.a[y0:y1, x0:x1, :3]
    lum, green = a.mean(-1), a[..., 1] >= a[..., 0] * 0.97
    ref = np.full((x1 - x0, 3), np.nan, np.float32)
    for x in range(x1 - x0):
        g = green[:, x] & (lum[:, x] > 52)
        if g.sum() >= 4:
            t = np.percentile(lum[g, x], 70)
            ref[x] = np.median(a[g & (lum[:, x] >= t), x], 0)
    ok = ~np.isnan(ref[:, 0])
    xs = np.arange(len(ref))
    ref = np.stack([np.interp(xs, xs[ok], ref[ok, c]) for c in range(3)], -1)
    k = np.ones(7) / 7
    ref = np.stack([np.convolve(np.pad(ref[:, c], 3, "edge"), k, "valid") for c in range(3)], -1)
    ink = (lum < 52) | (green & (lum < ref.mean(-1)[None] * 0.93))
    q = np.pad(ink, 1)
    ink = ink | ((q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]) & green)
    a[ink] = np.broadcast_to(ref[None], a.shape)[ink]


@pic("map01")
def map01(p, _):
    for box, (cx, cy), s in MAP:
        if s == "GeoFront":
            p.diffuse(p.mask(box, lambda a: a[..., :3].mean(-1) < 72), grow=2)
        else:
            unletter(p, box)
        p.text(s, cx, cy, 15, (10, 20, 10), font=SANS, anchor="mm", slope=0.36, fit=(box[2] - box[0]) * 1.2)
    for box, (x, y), s, anc in (((34, 86, 120, 101), (76, 93), "JSSDF Hospital", "mm"),
                                ((253, 149, 293, 164), (273, 153), "Owakudani", "mm"),
                                ((535, 352, 600, 369), (538, 360), "New Yokohama-3", "lm")):
        p.diffuse(p.mask(box, lambda a: a[..., :3].mean(-1) < 75), grow=2)
        p.text(s, x, y, 15, (10, 10, 5), font=SANS, anchor=anc, fit=80)
    p.diffuse(p.mask((478, 428, 537, 446), lambda a: a[..., :3].mean(-1) > 135), grow=2)
    p.text("Cancel", 507, 437, 17, (235, 240, 230), font=SANS, anchor="mm")


# ---------------------------------------------------------------- lettering inside event pictures
@pic("c071a1")
def kensuke(p, _):
    lum = p.a[..., :3].sum(-1)
    rgb = np.median(p.a[(p.a[..., 3] > .9) & (lum > np.percentile(lum[p.a[..., 3] > .9], 60))][:, :3], 0)
    p.a[..., :3], p.a[..., 3] = rgb, 0
    dark = tuple(rgb * 0.35)
    p.text("KENSUKE AIDA", p.w / 2 + 3, p.h / 2 + 4, 92, dark, font=HEAVY, anchor="mm", fit=p.w - 24, slope=0.03)
    p.text("KENSUKE AIDA", p.w / 2, p.h / 2, 92, tuple(rgb), font=HEAVY, anchor="mm", fit=p.w - 24, slope=0.03)


@pic("c156a1")
def note(p, _):
    m = p.a[..., 3] > .9
    rgb = np.median(p.a[m][:, :3], 0)
    p.a[..., :3], p.a[..., 3] = rgb, 0
    p.text("I'm going home. Don't call me!  Asuka", p.w / 2, p.h / 2, 38, tuple(rgb), font=HAND, anchor="mm",
           fit=p.w - 16, slope=0.09)


# ---------------------------------------------------------------- signs inside pictures
def at(cx, cy, w, h, deg=0.0):
    """Corners (start-top, end-top, end-bottom, start-bottom) of a text box; deg = clockwise turn, 90 = reading down."""
    r = np.deg2rad(deg)
    d, n = np.array([np.cos(r), np.sin(r)]) * w / 2, np.array([-np.sin(r), np.cos(r)]) * h / 2
    c = np.array([cx, cy], float)
    return [c - d - n, c + d - n, c + d + n, c - d + n]


def inside(p, quad):
    im = Image.new("1", (p.st, p.h))
    ImageDraw.Draw(im).polygon([tuple(map(float, q)) for q in quad], fill=1)
    return np.asarray(im)


def erase(p, quad, thr=60, grow=2, how=""):
    """Paint out whatever differs from the sign's own colour inside the box. how: "light" = the sign is white and
    mostly covered by lettering; "flat" = plain sign, fill with its one colour (something bright is close by)."""
    m = inside(p, quad)
    px = p.a[m][:, :3]
    if how == "light":
        lum = px.mean(-1)
        back = np.median(px[lum >= np.percentile(lum, 80)], 0)
        p.a[m & (np.abs(p.a[..., :3] - back).sum(-1) > thr)] = tuple(back) + (1.0,)
        return
    back = np.median(px, 0)
    if how == "flat":                          # each row from its left to its right neighbour
        q = np.array(quad)
        (x0, y0), (x1, y1) = np.floor(q.min(0)).astype(int), np.ceil(q.max(0)).astype(int)
        p.rowfill((x0, y0, min(x1, p.st - 4), y1))
        return
    p.diffuse(m & (np.abs(p.a[..., :3] - back).sum(-1) > thr), grow=grow, rounds=250)


def write(p, quad, s, rgb, font=SANS, alpha=1.0, outline=None):
    """Text warped into the box: as high as the box, squeezed if too long, centred if short."""
    q = np.array(quad, float)
    w = (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3])) / 2
    h = (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2
    k = 4
    f = ImageFont.truetype(font, 200)
    l, t, r, b = f.getbbox(s)
    cap = f.getbbox("Hy") if any(c in "gjpqy," for c in s) else f.getbbox("H")
    t, b = cap[1], cap[3]
    im = Image.new("L", (r - l, b - t))
    ImageDraw.Draw(im).text((-l, -t), s, 255, f)
    tw = min(w * k, im.width * h * k / im.height)
    im = im.resize((max(1, round(tw)), round(h * k)), Image.LANCZOS)
    box = Image.new("L", (round(w * k) + 8, round(h * k) + 8))
    box.paste(im, ((box.width - im.width) // 2, 4))
    src = [(4, 4), (box.width - 4, 4), (box.width - 4, box.height - 4), (4, box.height - 4)]
    big = 3
    A, y = [], []
    for (X, Y), (u, v) in zip(q * big, src):
        A += [[X, Y, 1, 0, 0, 0, -u * X, -u * Y], [0, 0, 0, X, Y, 1, -v * X, -v * Y]]
        y += [u, v]
    co = np.linalg.solve(np.array(A), np.array(y))
    out = box.transform((p.st * big, p.h * big), Image.PERSPECTIVE, tuple(co), Image.BILINEAR)
    cov = np.asarray(out.resize((p.st, p.h), Image.BOX), np.float32) / 255 * alpha
    if outline:
        z = np.pad(cov, 1)
        o = np.max([z[1 + dy:z.shape[0] - 1 + dy, 1 + dx:z.shape[1] - 1 + dx]
                    for dy in (-1, 0, 1) for dx in (-1, 0, 1)], 0)
        p.ink(o, outline)
    p.ink(cov, rgb)


NAVY, DARK, GOLD = (38, 48, 110), (45, 45, 50), (170, 135, 50)
ARIAL = r"C:\Windows\Fonts\arialbd.ttf"
# picture: [(box to clean or None, box of the text or None, English, colour, font)]
RED_SIGN, BLUE_SIGN = (255, 70, 80), (130, 175, 255)
SIGNS = {
    "MA001": [(at(328, 23, 240, 46), at(323, 13, 214, 17), "Artificial Evolution", DARK, SERIF),
              (None, at(323, 35, 120, 15), "Laboratory", DARK, SERIF),
              (at(221, 69, 54, 15), at(221, 69, 48, 10), "GeoFront", DARK, SERIF),
              (at(439, 69, 42, 15), at(439, 69, 40, 10), "Togendai", DARK, SERIF)],
    "MA004": [(at(391, 79, 38, 30, -6), at(391, 79, 34, 20, -6), "NEW", DARK, ARIAL),
              (at(495, 58, 38, 34, -6), at(495, 58, 38, 20, -6), "KICHI", DARK, ARIAL)],
    "MA005": [(at(184, 112, 232, 38, 90), at(184, 118, 205, 24, 90), "Sengokuhara", DARK, SANS)],
    "MA009": [(at(407, 137, 108, 24), at(407, 137, 106, 14), "Hakone-Yumoto Sta.", (75, 120, 125), ARIAL)],
    "MB002": [(at(462, 113, 104, 26, -1), at(462, 113, 100, 14, -1), "Izu-Hakone Bus", WHITE, SANS),
              (at(461, 160, 84, 32, -1), at(461, 160, 82, 19, -1), "Hakone-en", DARK, ARIAL),
              (at(462, 206, 102, 24, -1), at(462, 206, 100, 15, -1), "Hakone Tozan Rwy.", WHITE, SANS)],
    "MB003": [(at(111, 79, 210, 44), at(111, 79, 200, 24), "Hakone Tozan Railway", WHITE, SANS),
              (at(105, 135, 160, 30), at(107, 135, 190, 19), "For Odawara Station", DARK, SANS),
              (at(107, 217, 204, 70), at(109, 217, 200, 32), "Moto-Hakone", DARK, ARIAL),
              (at(111, 317, 210, 42), at(111, 317, 180, 24), "Izu-Hakone Bus", WHITE, SANS)],
    "MB007": [(at(448, 86, 46, 28), at(448, 86, 44, 17), "Kojiri", DARK, ARIAL),
              (at(602, 122, 54, 17), at(602, 122, 50, 12), "Bus Info", DARK, ARIAL)],
    "MG004": [(at(72, 74, 156, 62), at(72, 76, 124, 34), "Home Ec", (190, 200, 205), SERIF)],
    "MH007": [(at(292, 49, 440, 44, -2), at(292, 48, 350, 27, -2), "CINEMA TOKYO-3", (45, 50, 35), SERIF)],
    "MN002": [(at(534, 236, 224, 44, 90), at(534, 236, 210, 24, 90), "Artificial Evolution Lab.", GOLD, SERIF)],
    "c028": [(at(534, 236, 224, 44, 90), at(534, 236, 210, 24, 90), "Artificial Evolution Lab.", GOLD, SERIF)],
    "c065": [(at(519, 240, 216, 40, 90), at(519, 240, 200, 22, 90), "Artificial Evolution Lab.", (120, 110, 45), SERIF)],
    "MN010": [(at(548, 113, 88, 18), at(548, 113, 70, 12), "Incline", (120, 125, 150), SANS)],
    "MQ002": [(at(255, 69, 156, 38), at(255, 77, 140, 26), "GeoFront", BLUE_SIGN, SANS),
              (at(255, 98, 74, 18), None, "", None, None),
              (at(255, 146, 94, 17), at(255, 145, 62, 13), "GeoFront", BLUE_SIGN, SANS),
              (at(353, 146, 32, 17), at(350, 145, 42, 11), "Surface", BLUE_SIGN, SANS)],
    "MQ004": [(at(384, 84, 174, 40, -1), at(384, 94, 160, 29, -1), "GeoFront", RED_SIGN, SANS),
              (at(380, 120, 92, 18), None, "", None, None),
              (at(380, 171, 102, 22, 1), at(380, 171, 70, 14, 1), "GeoFront", RED_SIGN, SANS),
              (at(505, 176, 40, 20, 1), at(503, 176, 48, 12, 1), "Surface", RED_SIGN, SANS)],
    "MQ008": [(at(208, 152, 50, 40, 3), at(208, 154, 52, 17, 8), "Cafeteria", (60, 150, 60), SANS),
              (at(320, 180, 92, 42, 4), at(320, 183, 84, 19, 4), "Public Bath", (120, 185, 120), SANS)],
    "mq010b": [(at(284, 244, 44, 18, -1), at(284, 244, 40, 12, -1), "IN USE", (200, 50, 50), ARIAL)],
    "MQ025": [(at(310, 165, 148, 26), at(310, 165, 128, 16), "Dr. Akagi's Lab", (40, 40, 45), SERIF),
              (at(310, 264, 36, 16), at(310, 264, 34, 12), "OUT", (200, 40, 40), ARIAL)],
    "MQ034": [(at(338, 151, 130, 28), at(338, 151, 112, 17), "Standby Room", (45, 45, 50), SERIF)],
    "mm010": [(at(437, 111, 66, 38, 10), at(437, 113, 58, 21, 9), "POINT", (150, 85, 80), HEAVY)],
    "mm011": [(at(370, 193, 64, 36, -73), at(369, 194, 56, 20, -73), "POINT", (150, 105, 95), HEAVY)],
    "mm013": [(at(336, 187, 72, 38, -9), at(336, 186, 62, 22, -9), "POINT", (105, 100, 125), HEAVY)],
    "mm014": [(at(427, 200, 150, 38, 88), at(427, 200, 134, 24, 88), "JUNCTION", (145, 130, 135), HAND)],
    "e001": [(at(197, 200, 298, 56, 90), at(197, 200, 280, 30, 90), "Second New Osaka Jr. High", (190, 150, 60), SERIF)],
    "E002": [(at(192, 138, 74, 190), at(192, 78, 86, 30), "Shinji", (215, 230, 225), HAND),
             (None, at(192, 120, 70, 30), "Ikari", (215, 230, 225), HAND)],
    "c017a1": [(at(24, 94, 48, 188), at(24, 60, 40, 22), "Rei", (200, 215, 215), HAND),
               (None, at(24, 92, 46, 17), "Aya-", (200, 215, 215), HAND),
               (None, at(24, 116, 46, 17), "nami", (200, 215, 215), HAND)],
    "c084b": [(at(125, 36, 62, 20, -7), at(125, 36, 66, 11, -7), "Fun Exploring!", (235, 90, 170), SANS),
              (at(131, 57, 100, 34, -7), at(131, 57, 94, 19, -7), "SECRET MAP", (200, 30, 40), HEAVY),
              (at(134, 78, 90, 22, -7), at(134, 78, 84, 12, -7), "Hakone & NERV", (30, 120, 60), SANS),
              (at(146, 143, 110, 20, -9), at(146, 143, 102, 11, -9), "All the Ruins & Tunnels!", (60, 90, 190), SANS)],
}
SIGNS["MD009"] = [(at(321, 193, 346, 46, -2), at(321, 193, 318, 30, -2), "MUSIC FAIR NOW ON", (190, 65, 45), SERIF)]
SIGNS["MD009N"] = SIGNS["MD009"]
SIGNS["c027"] = [(at(316, 190, 344, 42, 1), at(316, 190, 310, 27, 1), "MUSIC FAIR NOW ON", (250, 215, 60), SERIF)]
for _n, _c in (("MF001", ((135, 78), (249, 67), (369, 58), (508, 50))),
               ("mf001n", ((96, 81), (225, 71), (363, 62), (511, 54)))):
    _d, _g = (0, 5) if _n == "MF001" else (-4, 12)
    SIGNS[_n] = [(at(x + _d, y, w + _g, w, -5), at(x, y, w - 4, w * .52, -5), t, NAVY, ARIAL)
                 for (x, y), w, t in zip(_c, (62, 66, 72, 84), ("SEN", "GOKU", "HARA", "STA."))]


@pic(*SIGNS, "MA006", "c214")
def signs(p, name):
    if name == "MA006":        # gold letters on a white gable with beams
        m = inside(p, at(377, 135, 200, 44))
        a = p.a[..., :3]
        p.diffuse(m & (a[..., 0] - a[..., 2] > 45) & (a[..., 0] > 110), grow=2, rounds=250)
        write(p, at(377, 135, 186, 24), "GORA STATION", (225, 180, 60), SERIF, outline=(110, 70, 40))
        return
    if name == "c214":         # notice board: who goes where
        p.clear((104, 66, 534, 274), tuple(np.median(p.a[70:270, 110:530, :3].reshape(-1, 3), 0)) + (1.0,))
        rows = [("Project E2: Pilot Transfers", ""), ("Asuka Langley Soryu", "Nurburgring, A.E. Laboratory"),
                ("Toji Suzuhara", "Yucca Mountain, Nevada, A.E. Laboratory"),
                ("Kensuke Aida", "Central Africa A.E. Laboratory"),
                ("Rei Ayanami", "Bordiex National, France, A.E. Laboratory"),
                ("Kaworu Nagisa", "Sputnik A.E. Laboratory"), ("Shinji Ikari", "Hakone A.E. Laboratory, Headquarters")]
        for i, (a, b) in enumerate(rows):
            y = 84 + 29 * i
            if i:
                p.text(a, 114, y, 17, (30, 30, 35), fit=146)
                p.text(b, 270, y, 16, (30, 30, 35), font=r"C:\Windows\Fonts\times.ttf", fit=256)
            else:
                p.text(a, 319, y, 22, (30, 30, 35), anchor="mm")
        erase(p, at(324, 14, 232, 28), how="light", thr=40)
        write(p, at(322, 15, 200, 20), "BULLETIN BOARD", (90, 90, 95), ARIAL)
        return
    if name == "c065":         # news caption: soft white strip, dark letters
        x0, y0, x1, y1 = 40, 290, 372, 324
        p.a[y0:y1, x0:x1, :3] = p.a[y0:y1, x0:x1, :3] * 0.04 + 235 * 0.96
        write(p, at(206, 307, 316, 19), "Live from the Artificial Evolution Laboratory", (55, 75, 120), SANS)
    how = "light" if name in ("MA004", "MF001", "mf001n") else "flat" if name in ("MQ002", "MQ004") else ""
    for box, _q, _s, _c, _f in SIGNS[name]:
        if box:
            erase(p, box, how=how, thr=45 if name[:2] in ("MM", "mm") or name in ("MA009", "MN010", "MQ008") else 60)
    for _b, q, s, rgb, font in SIGNS[name]:
        if q:
            write(p, q, s, rgb, font)


# ---------------------------------------------------------------- staff credits
def credits():
    d = {}
    for l in open(os.path.join(ROOT, "script", "en", "credits.tsv"), encoding="utf-8").read().split("\n")[1:]:
        if l:
            c, rr, nx, y, g, ink, jr, jn, r, n, _ = l.split("\t")
            d.setdefault("staff_" + c, []).append((int(rr), int(nx), int(y), int(g), ink, jr, jn, r, n))
    return d


CREDITS = credits()


@pic(*CREDITS)
def staff(p, name):
    m = np.zeros(p.a.shape[:2], bool)
    for rr, nx, y, g, ink, jr, jn, r, n in CREDITS[name]:
        light = (lambda a: a[..., :3].min(-1) > 60) if name in LIT_ON_BLACK else \
                (lambda a: a[..., :3].min(-1) > 125)
        test = light if ink == "w" else (lambda a: a[..., :3].max(-1) < 110)
        h = 13
        if jr:
            m |= p.mask((rr - g * len(jr) - 6, y - h, rr + 6, y + h), test)
        if jn:
            w = g * 1.08 * len(jn)
            box = (nx - w / 2 - 8, y - h, nx + w / 2 + 8, y + h) if n[0] == "^" else (nx - 18, y - h, nx + w + 8, y + h)
            m |= p.mask(box, test)
    p.diffuse(m, grow=2, rounds=250)
    dr, dn = SHIFT.get(name, (0, 0))
    for rr, nx, y, g, ink, jr, jn, r, n in CREDITS[name]:
        nx, rr = NAME_X.get((name, nx), nx + dn), rr + dr
        rgb, out = (WHITE, BLACK) if ink == "w" else (BLACK, None)
        size = SIZE.get(name, 13 if g == 10 else 17)
        if r:
            p.text(r, rr, y, size, rgb, anchor="rm", outline=out)
        if n[0] == "^":
            p.text(n[1:], nx, y, size, rgb, anchor="mm", outline=out)
        else:
            p.text(n, nx, y, size, rgb, anchor="lm", outline=out, fit=608 - nx)


# English names are longer than Japanese ones: columns moved off the drawings (role, name); single columns by old x
SHIFT = {"staff_01": (-20, -20), "staff_03": (-20, -20), "staff_05": (-19, -35), "staff_08": (-40, -40),
         "staff_10": (-10, -10)}
SIZE = {"staff_05": 15}                           # smaller, so the names end before the drawing
NAME_X = {("staff_10", 446): 470, ("staff_14", 160): 130}
LIT_ON_BLACK = {"staff_00", "staff_01", "staff_02", "staff_03", "staff_05", "staff_07", "staff_08", "staff_09",
                "staff_11", "staff_13", "staff_14", "staff_17", "staff_18", "staff_19", "staff_22", "staff_24",
                "staff_25", "staff_27"}


# ----------------------------------------------------------------
def one(n):
    d = Disc()
    raw = d.raw(n)
    p = Pic(raw)
    PICS[n](p, n)
    b = p.bytes()
    assert len(b) == len(raw) and b[:16] == raw[:16], n
    return n, d.where[n], p, b


def build(names=None):
    names = list(names or PICS)
    if len(names) < 4:
        yield from map(one, names)
        return
    with ProcessPoolExecutor(4) as ex:
        yield from ex.map(one, names)


def apply(iso):
    if os.path.abspath(iso) == os.path.abspath(gos2.ISO):
        raise SystemExit("not into the original")
    k = 0
    with open(iso, "r+b") as f:
        for _n, (o, _s), _p, b in build():
            f.seek(AFS + o)
            f.write(b)
            k += 1
    print(f"{k} pictures in English")


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        os.makedirs(OUT, exist_ok=True)
        for n, _w, p, _b in build(sys.argv[2:]):
            p.image().save(os.path.join(OUT, n + ".png"))
        print("ok")
    else:
        print(__doc__)
