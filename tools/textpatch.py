#!/usr/bin/env python3
"""
English letters for Girlfriend of Steel 2nd: a new makeFont() in the program + 95 letters in font002.dat.

  textpatch.py OUT.iso     patch a same-size copy of the disc in place (program + font); the original is only read

makeFont(slot, text) (0x125510, 2,080 bytes) read text in 2-byte steps on a 21-pixel grid. Ours reads bytes:
single bytes 0x20-0x7E are drawn with their own widths, Japanese as before; @c @n @[ @] unchanged; the pen x
is now kept in pixels (0x1B0EE8 text / 0x1B0EF0 choices). The script reader eats spaces , ; and ", so those are
written as other bytes (STANDIN; gos2.english() converts). In the story box rows below the first are 20 pixels
apart (24 in the original, whose second row of speech is cut off by the screen edge); choices keep 24.
Letters: font slots 3699-3793 (Shift-JIS 9873-98D1: placeholders and rare kanji no script uses), widths in the
95 bytes of slot 3794.
"""
import glob
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
from mipsasm import assemble  # noqa: E402

ROOT = os.path.dirname(HERE)
ISO = glob.glob(os.path.join(ROOT, "*2nd (Japan).iso"))[0]
S = 2048
ELF_LBA, ELF_SIZE = 293, 1302172
FONT_POS, FONT_SIZE = 1311 * S + 653051904, 384016
FN, FN_SIZE = 0x125510, 0x125D58 - 0x125510
FIRST, WIDTHS = 3699, 3794
TTF, PX, BASE = os.path.join(HERE, "fonts", "CabinCondensed-Bold.ttf"), 19, 16   # size, baseline row

STANDIN = {" ": "_", ",": "^", ";": "{", '"': "`"}   # character -> byte used in the scripts

ASM = """
    addiu sp, sp, -176
    sq ra, 0(sp)
    sq s0, 16(sp)
    sq s1, 32(sp)
    sq s2, 48(sp)
    sq s3, 64(sp)
    sq s4, 80(sp)
    sq s5, 96(sp)
    sq s6, 112(sp)
    sq s7, 128(sp)
    sq fp, 144(sp)
    move s1, a0
    jal getTextureSlotAddr
    move s0, a1
    li t0, 0x10000F00          # 16-byte picture header (512 x 480, 32-bit)
    sw t0, 0(v0)
    lui t0, 2
    sw t0, 4(v0)
    sw t0, 12(v0)
    li t0, 0xE0010000
    sw t0, 8(v0)
    lui fp, 0x1B
    addiu fp, fp, 0x0EE8       # pen position: x, row
    addiu s2, v0, 16
    addiu t0, zero, 0xC
    bne s1, t0, setend
    lui t1, 7
    ori t1, t1, 0x8000
    addu s2, s2, t1            # choices: second half of the buffer
    addiu fp, fp, 8
setend:
    lui t1, 7
    ori t1, t1, 0x8000
    addu s3, s2, t1
    lw s4, 0(fp)
    lw s5, 4(fp)
    move s6, zero              # 1 = name (yellow)
    move s7, zero              # x where the name starts
next:
    lbu t0, 0(s0)
    beq t0, zero, done
    lbu t1, 1(s0)
    sltiu t2, t0, 0x80
    beq t2, zero, wide
    addiu t2, zero, 0x40
    bne t0, t2, narrow
    addiu t2, zero, 0x63
    beq t1, t2, clear
    addiu t2, zero, 0x6E
    beq t1, t2, newline
    addiu t2, zero, 0x5B
    beq t1, t2, name
    addiu t2, zero, 0x5D
    beq t1, t2, nameend
    nop
narrow:
    addiu s0, s0, 1
    sltiu t2, t0, 0x20
    bne t2, zero, next
    addiu t2, zero, 0x7F
    beq t0, t2, next
    lui t3, %hi(WIDTHTAB)
    addu t3, t3, t0
    lbu t8, %lo(WIDTHTAB)(t3)
    addiu t4, t0, GLYPH0
    b draw
    addiu t9, zero, 32         # colour set: soft edges
wide:
    beq t1, zero, done
    addiu s0, s0, 2
    sltiu t2, t1, 0x40
    bne t2, zero, special
    addiu t3, t0, -0x81
    sltiu t2, t3, 3
    bne t2, zero, haverow
    addiu t2, t0, -0x88
    addiu t3, t0, -0x85
    sltiu t2, t2, 17
    beq t2, zero, special
    nop
haverow:
    sll t4, t3, 7
    sll t3, t3, 6
    addu t4, t4, t3
    addu t4, t4, t1
    b widedraw
    addiu t4, t4, -0x40
special:
    lui t2, 0x15
    addiu t2, t2, 0x6F30       # the game's 19 extra kanji
    move t4, zero
sploop:
    lbu t3, 0(t2)
    bne t3, t0, spnext
    lbu t3, 1(t2)
    beq t3, t1, widedraw
    addiu t4, t4, 576
    addiu t4, t4, -576
spnext:
    addiu t4, t4, 1
    sltiu t3, t4, 19
    bne t3, zero, sploop
    addiu t2, t2, 2
    b next
    nop
widedraw:
    addiu t8, zero, 21
    move t9, zero
draw:
    addu t2, s4, t8
    sltiu t2, t2, 513
    bne t2, zero, fits
    nop
    move s4, zero
    addiu s5, s5, 1
fits:
    sltiu t2, s5, 19
    beq t2, zero, next
    sll t2, t4, 6              # glyph * 100
    sll t3, t4, 5
    addu t2, t2, t3
    sll t3, t4, 2
    addu t2, t2, t3
    lui t3, 0x58
    addu t2, t2, t3
    addiu t2, t2, 16
    sll t3, s5, 4              # row * 24 lines
    sll t5, s5, 3
    addu t3, t3, t5
    lui t5, 0x1B
    lw t6, 0x0F08(t5)          # story text box open: rows below the first at 2 + row * 20,
    beq t6, zero, rowdone      # so that two rows of speech stay on the screen
    addiu t6, zero, 0xB
    bne s1, t6, rowdone
    nop
    beq s5, zero, rowdone
    sll t6, s5, 2
    subu t3, t3, t6
    addiu t3, t3, 2
rowdone:
    sll t3, t3, 11
    sll t5, s4, 2
    addu t3, t3, t5
    addu t3, t3, s2
    addu s4, s4, t8
    sll t5, s6, 4
    addu t9, t9, t5
    la t5, COLOURS
    addu t9, t9, t5
    addiu t4, zero, 20
gline:
    addiu t5, zero, 5
gbyte:
    lbu t6, 0(t2)
    addiu t2, t2, 1
    addiu t7, zero, 4
gpix:
    andi t8, t6, 3
    beq t8, zero, gskip
    sll t8, t8, 2
    addu t8, t8, t9
    lw t8, 0(t8)
    sw t8, 0(t3)
gskip:
    srl t6, t6, 2
    addiu t7, t7, -1
    bne t7, zero, gpix
    addiu t3, t3, 4
    addiu t5, t5, -1
    bne t5, zero, gbyte
    nop
    addiu t4, t4, -1
    bne t4, zero, gline
    addiu t3, t3, 1968         # next line: 2048 - 80
    b next
    nop
clear:
    move a0, s2
    move a1, zero
    jal memset
    subu a2, s3, s2
    jal sync
    nop
    move s4, zero
    move s5, zero
    addiu t0, zero, 0xB
    bne s1, t0, skip2
    lui t0, 0x1B
    sw zero, 0x0F20(t0)        # no name plate
skip2:
    b next
    addiu s0, s0, 2
newline:
    move s4, zero
    addiu s5, s5, 1
    b next
    addiu s0, s0, 2
name:
    lui t0, 0x1B
    addiu t1, zero, 1
    sw t1, 0x0F20(t0)
    sw zero, 0x0F24(t0)
    addiu s6, zero, 1
    move s7, s4
    b next
    addiu s0, s0, 2
nameend:
    subu t1, s4, s7            # plate width in 21-pixel units, rounded up
    addiu t1, t1, 20
    addiu t2, zero, 21
    divu t1, t2
    mflo t1
    lui t0, 0x1B
    sw t1, 0x0F24(t0)
    move s6, zero
    b next
    addiu s0, s0, 2
done:
    sw s4, 0(fp)
    jal sync
    sw s5, 4(fp)
    move v0, zero
    lq ra, 0(sp)
    lq s0, 16(sp)
    lq s1, 32(sp)
    lq s2, 48(sp)
    lq s3, 64(sp)
    lq s4, 80(sp)
    lq s5, 96(sp)
    lq s6, 112(sp)
    lq s7, 128(sp)
    lq fp, 144(sp)
    jr ra
    addiu sp, sp, 176
sync:
    addiu sp, sp, -16
    sd ra, 0(sp)
    jal FlushCache
    move a0, zero
    move a0, zero
    jal sceGsSyncPath
    move a1, zero
    jal FlushCache
    move a0, zero
    ld ra, 0(sp)
    jr ra
    addiu sp, sp, 16
.align 4
COLOURS:                       # by dot level 0-3: Japanese, Japanese name, letters, letters in a name
    .word 0, 0x80606060, 0x80707070, 0x80808080
    .word 0, 0x80006060, 0x80007070, 0x80008080
    .word 0, 0x2A808080, 0x55808080, 0x80808080
    .word 0, 0x2A008080, 0x55008080, 0x80008080
"""


def patch_elf(elf):
    ext = {"getTextureSlotAddr": 0x125DC0, "memset": 0x118338, "FlushCache": 0x103260, "sceGsSyncPath": 0x101150,
           "GLYPH0": FIRST - 0x20, "WIDTHTAB": 0x580010 + WIDTHS * 100 - 0x20}
    code, _ = assemble(ASM, FN, ext, ee=True)
    if len(code) > FN_SIZE:
        raise SystemExit(f"makeFont too long: {len(code)} > {FN_SIZE}")
    o = FN - 0x100000 + 0x80
    assert elf[o:o + 4] == struct.pack("<I", 0x27BDFE80), "not the original makeFont"
    return elf[:o] + code + b"\0" * (FN_SIZE - len(code)) + elf[o + FN_SIZE:], len(code)


def letters():
    """[(advance, 100-byte glyph)] for 0x20-0x7E."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(TTF, PX)
    out = []
    for c in range(0x20, 0x7F):
        ch = {ord(v): k for k, v in STANDIN.items()}.get(c, chr(c))
        im = Image.new("L", (20, 20))
        left = f.getbbox(ch, anchor="ls")[0]
        ImageDraw.Draw(im).text((max(0, -left), BASE), ch, font=f, fill=255, anchor="ls")
        px = im.load()
        g = bytearray(100)
        for y in range(20):
            for x in range(20):
                g[y * 5 + x // 4] |= min(3, (px[x, y] * 3 + 127) // 255) << (x % 4 * 2)
        out.append((min(20, round(f.getlength(ch) + max(0, -left))), bytes(g)))
    return out


def patch_font(font):
    b = bytearray(font)
    L = letters()
    for i, (_, g) in enumerate(L):
        o = 16 + (FIRST + i) * 100
        b[o:o + 100] = g
    o = 16 + WIDTHS * 100
    b[o:o + 100] = bytes(w for w, _ in L) + b"\0" * 5
    return bytes(b)


def apply(out):
    if os.path.abspath(out) == os.path.abspath(ISO) or os.path.getsize(out) != os.path.getsize(ISO):
        raise SystemExit("OUT must be a same-size copy of the original")
    with open(ISO, "rb") as f:
        f.seek(ELF_LBA * S)
        elf, n = patch_elf(f.read(ELF_SIZE))
        f.seek(FONT_POS)
        font = patch_font(f.read(FONT_SIZE))
    with open(out, "r+b") as w:
        w.seek(ELF_LBA * S)
        w.write(elf)
        w.seek(FONT_POS)
        w.write(font)
    print(f"makeFont: {n} of {FN_SIZE} bytes; letters written; -> {out}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    apply(sys.argv[1])
