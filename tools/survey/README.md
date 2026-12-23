# Survey scripts (2026-12-20)

Quick, throw-away scripts used for the first look at the disc from the Claude app. Kept so the findings in
NOTES.md can be re-checked; replace them with proper tools. Run with `python -X utf8 -I`.
- isols.py DISC               list ISO9660 files (.iso, or .bin MODE2/2352)
- isocat.py DISC LBA SIZE OUT  copy one file out by sector + size
- sj.py FILE [N]              print runs of plain Shift-JIS text in a file
- sjscan.py ISO               Shift-JIS density per file of a whole disc (slow: ~1 min per GB)
- afs.py ISO LBA              summarise a CRI AFS archive (entry count, first-bytes "magic" groups)
- afsget.py ISO LBA i,j,.. OUT  extract AFS entries
- cvmls.py ISO LBA LIST.txt   list the ISO inside a CRI CVM (ROFS) container (ISO starts 0x1800 into the CVM)
- cvmget.py ISO LBA OUTDIR lba:size:name ...   extract files from a CVM
- tkscan.py ISO               (Tokubetsu-hen only) classify BIND.AFS entries, LZSS-decode, count text
- afs_verify.py ISO           (2nd only, 2026-12-21) AFS vs IDX, rebuild all three archives in memory, compare
- script_extract.py ISO DIR   (2nd only) write the 182 scripts of 002.AFS to DIR; then script_decode.py DIR (-> .txt),
  script_stats.py DIR (counts, commands, speakers), script_boxes.py DIR (round trip, boxes, clips without text)
