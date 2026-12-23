#!/usr/bin/env python3
"""script/GoS2_script.xlsx: the whole script (Japanese, English, where used), rebuilt from script/ja and script/en.
Run without -I (openpyxl)."""
import csv
import json
import os
import re
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gos2  # noqa: E402
import insert  # noqa: E402
import progtext  # noqa: E402

KIND = {"say": "dialogue", "nar": "narration"}


def ids(s):
    out = set()
    for a in s.split():
        x, _, y = a.partition("-")
        out |= {f"U{n:04d}" for n in range(int(x), int(y or x) + 1)}
    return out


SOFT = ids("465-467 471-472 477 479 483 649 651-653 851 881 1204 1206 1910 2044 2644 3704 3753 3852 3860 3899 3917 4021 "
           "4041 4273 4585 4589-4592")
UNSURE = ids("182 821 280-283 290-292 531-536 550 1108 1110-1113 1211 1679-1681 1693 1883-1884 1904 2061 2170-2173 2405 "
             "2433 3322 3462 3475 3613 4121 4258-4259 4575")
JOKE = ids("2796 2944 2969-2970 3185 3243-3245 3325 3490")


def sheet(wb, title, head, widths, rows):
    ws = wb.create_sheet(title)
    ws.append(head)
    for r in rows:
        ws.append(["'" + c if isinstance(c, str) and c.startswith("=") else c for c in r])
    for c, w in zip("ABCDEFGHIJ", widths):
        ws.column_dimensions[c].width = w
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="7A2E12")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def clean(s):
    return re.sub(r"\s*\n\s*", "\n", s.replace("|/", "\n").replace("|", "\n").replace("/", "\n")).strip()


def main():
    en, names = insert.english()
    U = json.load(open(os.path.join(ROOT, "script", "ja", "units.json"), encoding="utf-8"))
    wb = Workbook()
    wb.remove(wb.active)
    rows = []
    for u in U:
        i = u["id"]
        note = "; ".join(t for s, t in ((SOFT, "milder than the Japanese"), (UNSURE, "obscure joke or wordplay (looked at twice)"),
                                        (JOKE, "joke rewritten")) if i in s)
        where = ", ".join(s for s in dict.fromkeys(p[0] for p in u["places"]))
        rows.append([i, where, KIND.get(u["kind"], u["kind"]), u["speaker"], names.get(u["speaker"], ""),
                     u["ja"].replace("|", "\n"), clean(en.get(i, "")), note])
    rows.append(["-", "t1106", "voice only", "ヒカリ", "Hikari", "起立。礼。着席。", "Stand! Bow! Sit!", "no text on the Japanese disc"])
    rows.append(["-", "t1104, t10005", "voice only", "綾波", "Rei", "いてててっ、あっ", "Ow, ow, ow... Ah!", "no text on the Japanese disc"])
    sheet(wb, "Script", ["ID", "Where (script)", "Type", "Speaker (Japanese)", "Speaker", "Japanese", "English", "Note"],
          (8, 18, 11, 14, 14, 52, 60, 26), rows)
    sheet(wb, "Names", ["Japanese", "English"], (24, 24), sorted(names.items()))
    with open(gos2.ISO, "rb") as f:
        f.seek(progtext.ELF_LBA * 2048)
        elf = f.read(1302172)
    msg = []
    for a, (room, t) in sorted(progtext.TEXT.items()):
        o = a - progtext.BASE
        ja = elf[o:o + room].split(b"\0")[0].decode("cp932", "replace")
        msg.append([hex(a)] + [re.sub(r"@[c\[\]]", "", x).replace("@n", "\n").strip() for x in (ja, t)])
    sheet(wb, "Memory card messages", ["Address", "Japanese", "English"], (12, 50, 50), msg)
    with open(os.path.join(ROOT, "script", "en", "credits.tsv"), encoding="utf-8-sig") as f:
        cr = [[r["card"], r["ja_role"], r["role"].lstrip("^"), r["ja_name"], r["name"].lstrip("^"),
               "reading uncertain" if "(?)" in (r["note"] or "") else r["note"]] for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)]
    sheet(wb, "Credits", ["Card", "Role (Japanese)", "Role", "Name (Japanese)", "Name", "Note"], (7, 30, 34, 30, 34, 20), cr)
    p = os.path.join(ROOT, "script", "GoS2_script.xlsx")
    wb.save(p)
    print(p, {ws.title: ws.max_row - 1 for ws in wb}, "without English:", sum(not r[6] for r in rows))
    print("uncertain credit readings:", [(r[0], r[3], r[4]) for r in cr if r[5] == "reading uncertain"])


if __name__ == "__main__":
    main()
