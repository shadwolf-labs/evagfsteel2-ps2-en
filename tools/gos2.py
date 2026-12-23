#!/usr/bin/env python3
"""
Disc access for Girlfriend of Steel 2nd: scripts of RES/002.AFS + 002.IDX.  The original image is only read.

  gos2.py check                     decode + encode + rebuild 002.AFS/002.IDX, compare with the disc
  gos2.py put OUT.iso NAME=FILE...  write UTF-8 script texts (t1101=work/x.txt) into the test disc OUT.iso
                                    (a copy of the original), rebuilding 002.AFS from the originals each time
Text form: one line per script line; the last byte 0x7F (decoded as U+F8F3) must stay at the end.
"""
import glob
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO = glob.glob(os.path.join(ROOT, "*2nd (Japan).iso"))[0]
AFS_LBA, AFS_SIZE, IDX_LBA, IDX_SIZE = 481265, 2160640, 1238, 5840
S = 2048


def decode(raw):
    return bytes(c ^ 0x80 for c in raw[16:]).decode("cp932").replace("\0\0", "\n")


def encode(text):
    body = bytes(c ^ 0x80 for c in text.replace("\n", "\0\0").encode("cp932"))
    return struct.pack(">I", len(body) + 16) + b"\0" * 12 + body


def english(s):
    """Player-visible English -> the bytes our letters use (textpatch.STANDIN). Not for a whole script line."""
    if any(c in s for c in "_^{`"):
        raise ValueError("characters _ ^ { ` can't be shown: " + s)
    return s.translate(str.maketrans({" ": "_", ",": "^", ";": "{", '"': "`"}))


def pad(b):
    return b + b"\0" * (-len(b) % S)


class Scripts:
    def __init__(self, iso=ISO):
        with open(iso, "rb") as f:
            f.seek(AFS_LBA * S)
            self.afs = f.read(AFS_SIZE)
            f.seek(IDX_LBA * S)
            self.idx = f.read(IDX_SIZE)
        n = struct.unpack_from("<I", self.afs, 4)[0]
        self.table = [struct.unpack_from("<II", self.afs, 8 + 8 * i) for i in range(n)]
        self.dir = struct.unpack_from("<II", self.afs, 8 + 8 * n)
        self.names = [self.idx[16 + 32 * i:40 + 32 * i].split(b"\0")[0].decode() for i in range(n)]
        self.data = [self.afs[o:o + s] for o, s in self.table]

    def index(self, name):
        return self.names.index(name if name.endswith(".dat") else name + ".dat")

    def build(self, replace):
        """replace = {index: raw file}; returns (afs, idx)."""
        data = [replace.get(i, d) for i, d in enumerate(self.data)]
        first = self.table[0][0]
        body, tab, idx, ipos = b"", b"", self.idx[:16], 16
        for i, d in enumerate(data):
            tab += struct.pack("<II", first + len(body), len(d))
            body += pad(d)
            idx += self.idx[16 + 32 * i:40 + 32 * i] + struct.pack(">II", len(d), ipos)
            ipos += len(d)
        head = b"AFS\0" + struct.pack("<I", len(data)) + tab + struct.pack("<II", first + len(body), self.dir[1])
        afs = head + b"\0" * (first - len(head)) + body
        afs += pad(self.afs[self.dir[0]:self.dir[0] + self.dir[1]])
        return afs, idx


def write(out, s, rep):
    """Put the rebuilt 002.AFS + 002.IDX into the disc copy OUT. A smaller archive is filled up with zeros."""
    if os.path.abspath(out) == os.path.abspath(ISO) or os.path.getsize(out) != os.path.getsize(ISO):
        raise SystemExit("OUT must be a same-size copy of the original, not the original")
    afs, idx = s.build(rep)
    if len(afs) > AFS_SIZE:
        raise SystemExit(f"002.AFS is now {len(afs)} bytes (was {AFS_SIZE}): needs isopatch")
    with open(out, "r+b") as w:
        w.seek(AFS_LBA * S)
        w.write(afs + b"\0" * (AFS_SIZE - len(afs)))
        w.seek(IDX_LBA * S)
        w.write(idx)
    print(f"002.AFS {len(afs):,} of {AFS_SIZE:,} bytes")


def main(argv):
    s = Scripts()
    if argv[:1] == ["check"]:
        rt = sum(encode(decode(d)) == d for d in s.data)
        afs, idx = s.build({})
        print("scripts identical", rt, "of", len(s.data), "| AFS", afs == s.afs, "| IDX", idx == s.idx)
        return 0 if rt == len(s.data) and afs == s.afs and idx == s.idx else 1
    if argv[:1] == ["put"]:
        out = os.path.abspath(argv[1])
        if out == os.path.abspath(ISO) or os.path.getsize(out) != os.path.getsize(ISO):
            raise SystemExit("OUT must be a same-size copy of the original, not the original")
        rep = {}
        for a in argv[2:]:
            name, _, path = a.partition("=")
            rep[s.index(name)] = encode(open(path, encoding="utf-8", newline="").read())
        write(out, s, rep)
        print("written", len(rep), "scripts to", out)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
