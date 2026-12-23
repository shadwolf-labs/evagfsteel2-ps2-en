#!/usr/bin/env python3
"""
The voice clips (003.AFS) are CRI ADX "type 8": each block's scale is XORed with a running number. ffmpeg ignores that
and gives noise. This finds the three key numbers and unscrambles clips.

  adxkey.py find FILE.adx ...         find the key (start, mult, add) from several clips
  adxkey.py wav IN.adx OUT.wav        unscramble (key below) and convert to 16 kHz mono wav with ffmpeg
"""
import struct
import subprocess
import sys

KEY = (18461, 20261, 21059)      # found 2026-12-21: the only one that fits, 8 of 8 clips


def frames(d):
    off = struct.unpack_from(">H", d, 2)[0] + 4
    n = (struct.unpack_from(">I", d, 12)[0] + 31) // 32
    return off, [struct.unpack_from(">H", d, off + 18 * i)[0] for i in range(n) if off + 18 * i + 18 <= len(d)]


def primes():
    s = bytearray([1]) * 0x8000
    for i in range(2, 182):
        if s[i]:
            s[i * i::i] = bytes(len(s[i * i::i]))
    return [i for i in range(0x4000, 0x8000) if s[i]][:1024]


def find(files):
    import numpy as np
    fr = [frames(open(f, "rb").read())[1][:400] for f in files]
    P = np.array(primes(), np.int64)
    # a true scale is below 0x2000, so bits 13-14 of a stored scale are the running number's own
    ref = fr[0]
    best = []
    A, S = np.meshgrid(P, P, indexing="ij")
    for mult in P:
        a, s = A.ravel(), S.ravel()
        x = s
        for v in ref:
            if v:
                ok = (x & 0x6000) == (v & 0x6000)
                a, s, x = a[ok], s[ok], x[ok]
                if not len(x):
                    break
            x = (x * mult + a) & 0x7fff
        for aa, ss in zip(a, s):
            def check(l):
                x = int(ss)
                for v in l:
                    if v and (x ^ v) & 0x6000:
                        return False
                    x = (x * int(mult) + int(aa)) & 0x7fff
                return True
            best.append((sum(map(check, fr)), int(ss), int(mult), int(aa)))
    return sorted(best, reverse=True)[:5]


def plain(d, key):
    s, m, a = key
    d = bytearray(d)
    off, f = frames(d)
    x = s
    for i, v in enumerate(f):
        if v:
            struct.pack_into(">H", d, off + 18 * i, (v ^ x) & 0x1fff)
        x = (x * m + a) & 0x7fff
    d[19] = 0
    return bytes(d)


def wav(src, dst, key=None):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "adx", "-i", "pipe:0", "-ar", "16000", "-ac", "1", dst],
                   input=plain(open(src, "rb").read(), key or KEY), check=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["find"]:
        print("clips matching, start, mult, add:", *find(a[1:]), sep="\n")
    elif a[:1] == ["wav"]:
        wav(a[1], a[2])
    else:
        print(__doc__)
