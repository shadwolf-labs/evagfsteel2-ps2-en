#!/usr/bin/env python3
"""
Memory card messages and save title inside the program (SLPM_658.67). Each message keeps its place and its room.

  progtext.py check       room and width of every message
  apply(OUT.iso)          used by insert.py build
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gos2  # noqa: E402

ELF_LBA, BASE = 293, 0x100000 - 0x80
ROW = 420
YES = "@n@[○ Yes   × No@]"
SAFE = "@nDo not remove the memory card (PS2)."
# address: (room in bytes, English); @c = empty the box, @n = new row, @[ @] = highlighted
TEXT = {
    0x199A00: (64, "@cCould not check the@nmemory card (PS2)."),
    0x199A40: (112, "@cChecking the memory card (PS2)." + SAFE),
    0x199AB0: (128, "@cNo memory card (PS2) found.@nPlease insert one into@nMEMORY CARD slot 1."),
    0x199B30: (64, "@cThe memory card (PS2)@nis not formatted."),
    0x199B70: (112, "@cFormatting the memory card (PS2)." + SAFE),
    0x199BE0: (64, "@cThe memory card (PS2)@nhas been formatted."),
    0x199C20: (64, "@cCould not format the@nmemory card (PS2)."),
    0x199C60: (64, "@cFormatting canceled."),
    0x199CA0: (96, "@cThe Girlfriend of Steel 2nd@ngame data is damaged."),
    0x199D00: (144, "@cCreating the Girlfriend of Steel 2nd@ngame data." + SAFE),
    0x199D90: (96, "@cThe Girlfriend of Steel 2nd@ngame data has been created."),
    0x199DF0: (96, "@cCould not create the@nGirlfriend of Steel 2nd game data."),
    0x199E50: (96, "@cThe Girlfriend of Steel 2nd@ngame data was not created."),
    0x199EB0: (112, "@cNot enough free space on the@nmemory card (PS2).@nSaving needs at least 100 KB."),
    0x199F20: (96, "@cLoading game data." + SAFE),
    0x199F80: (48, "@cGame data loaded."),
    0x199FB0: (48, "@cCould not load the game data."),
    0x199FE0: (48, "@cLoading canceled."),
    0x19A010: (48, "@cChoose the data to load."),
    0x19A040: (96, "@cThere is no Girlfriend of Steel 2nd@ngame data."),
    0x19A0A0: (48, "@cSaving canceled."),
    0x19A0D0: (48, "@cChoose where to save."),
    0x19A100: (96, "@cSaving game data." + SAFE),
    0x19A160: (48, "@cCould not save the game data."),
    0x19A190: (48, "@cGame data saved."),
    0x19A1C0: (32, "@cSaving canceled."),
    0x19A1E0: (80, "@cSaving." + SAFE),
    0x19A230: (32, "@cCould not save."),
    0x19A250: (32, "@cSaved."),
    0x19A270: (64, "@cFormat the memory card (PS2)?" + YES),
    0x19A2B0: (112, "@cCreate Girlfriend of Steel 2nd@ngame data?" + YES),
    0x19A320: (80, "@cLoad this game data?" + YES),
    0x19A370: (80, "@cSave the game data here?" + YES),
    0x19A3C0: (64, "@cOverwrite the existing data?" + YES),
    0x19A400: (64, "@cStop saving?" + YES),
    0x19A440: (64, "@cStop loading?" + YES),
    0x19A480: (112, "@cSaving needs at least 100 KB@nof free space.@nStart the game anyway?" + YES),
    0x19A4F0: (64, "@cSave your progress so far?" + YES),
    0x19A530: (80, "@cSave your progress so far?" + YES),
    # shown by the console's own memory card screen: full-width letters only; row break after 11 characters as before
    0x19A640: (64, "Ｇｉｒｌｆｒｉｅｎｄ　ｏｆ　Ｓｔｅｅｌ　２ｎｄ"),
}


def raw(s):
    if s[0] != "@":
        return s.encode("cp932")
    return gos2.english(s).encode("cp932")


def check():
    w = json.load(open(os.path.join(HERE, "widths.json"), encoding="utf-8"))
    bad = 0
    for a, (room, s) in TEXT.items():
        n = len(raw(s)) + 1
        rows = [r.replace("@c", "").replace("@[", "").replace("@]", "") for r in s.split("@n")] if s[0] == "@" else []
        wide = max([sum(w.get(c, 21) for c in r) for r in rows] or [0])
        if n > room or wide > ROW:
            bad += 1
            print(hex(a), n, "of", room, "bytes;", wide, "pixels", s)
    print(len(TEXT), "messages,", bad, "too long")
    return bad


def apply(iso):
    if os.path.abspath(iso) == os.path.abspath(gos2.ISO):
        raise SystemExit("not into the original")
    if check():
        raise SystemExit(1)
    with open(gos2.ISO, "rb") as f:
        f.seek(ELF_LBA * 2048)
        elf = f.read(0x19A700 - BASE)
    with open(iso, "r+b") as f:
        for a, (room, s) in TEXT.items():
            old = elf[a - BASE:a - BASE + room]
            # must be one whole Japanese string followed only by zeros
            end = old.index(0)
            assert elf[a - BASE - 1] == 0 and end > 10 and not any(old[end:]), hex(a)
            f.seek(ELF_LBA * 2048 + a - BASE)
            f.write(raw(s).ljust(room, b"\0"))


if __name__ == "__main__":
    sys.exit(1 if check() else 0)
