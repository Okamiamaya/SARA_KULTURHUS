"""GATE 08 audit: every deliverable opens, and the key numbers agree across files."""
import glob, re, zipfile
import pymupdf, openpyxl
from pptx import Presentation
from sara_geom import *
ROOT = P(); bad = []; n = 0
for f in sorted(glob.glob(os.path.join(ROOT, "**", "*.*"), recursive=True)):
    if "scripts" in f or "__pycache__" in f: continue
    e = f.rsplit(".", 1)[-1].lower(); n += 1
    try:
        if e == "pdf": assert pymupdf.open(f).page_count > 0
        elif e == "xlsx": openpyxl.load_workbook(f)
        elif e == "pptx": assert len(Presentation(f).slides) > 0
        elif e == "png": pymupdf.Pixmap(f)
        elif e == "dxf": t = open(f, encoding="utf-8").read(); assert t.count("POLYLINE") == t.count("SEQEND") and t.rstrip().endswith("EOF")
        elif e == "stl": t = open(f).read(); assert t.count("facet normal") == t.count("endfacet") > 0
        elif e in ("csv", "md", "h", "ino"): open(f, encoding="utf-8").read()
    except Exception as x: bad.append((f, repr(x)))
print(f"files checked {n}, failures {len(bad)}", bad)
# numeric agreement
txt = lambda f: open(f, encoding="utf-8").read()
pdft = lambda f: "".join(p.get_text() for p in pymupdf.open(f))
checks = {}
checks["height 485.3 = TOP"] = abs(LV["TOP"] - 485.3) < 0.05
checks["72.8 m = 485.3*0.15"] = abs(LV["TOP"] * 0.15 - 72.8) < 0.01
parts = list(csv.DictReader(open(P("03_STRUCTURAL", "Parts_List.csv"), encoding="utf-8")))
pos = list(csv.DictReader(open(P("03_STRUCTURAL", "Part_Positions.csv"), encoding="utf-8")))
pids = {p["part_id"] for p in parts}
def in_list(i):                                         # range IDs like E-PST-F6..F18 cover E-PST-F10
    if i in pids: return True
    m = re.match(r"(.*-F)(\d+)$", i)
    return bool(m) and any(re.fullmatch(re.escape(m.group(1)) + r"(\d+)\.\.F(\d+)", p) and int(re.fullmatch(re.escape(m.group(1)) + r"(\d+)\.\.F(\d+)", p).group(1)) <= int(m.group(2)) <= int(re.fullmatch(re.escape(m.group(1)) + r"(\d+)\.\.F(\d+)", p).group(2)) for p in pids)
checks[f"positions reference real IDs ({len(pos)} rows)"] = all(in_list(r["part_id"]) for r in pos)
cp = list(csv.DictReader(open(P("03_STRUCTURAL", "Cutting_Plan.csv"), encoding="utf-8")))
sheet_ids = {p["part_id"] for p in parts if p["material"] in ("MAT-PLY2", "MAT-CLT1.5", "MAT-BASS1", "MAT-ACR1", "MAT-STY1-BLK", "MAT-STY1-GRY", "MAT-CONC2")}
from collections import Counter
cc = Counter(r["part"].split("#")[0] for r in cp)
checks["every sheet part nested x qty"] = all(cc[i] == int(next(p["qty"] for p in parts if p["part_id"] == i)) for i in sheet_ids)
wb = openpyxl.load_workbook(P("06_ELECTRONICS", "SARA_150_ELECTRONICS.xlsx"))
led_n = sum(1 for r in wb["LED_Schedule"].iter_rows(min_row=2, values_only=True) if r[0])
zones_h = txt(P("06_ELECTRONICS", "Firmware", "SARA_150_FIRMWARE", "zones.h"))
pins_h = sorted(map(int, re.findall(r"\{\"[LS][^\"]*\", \"[^\"]*\", (\d+),", zones_h)))
pins_x = sorted(int(r[0]) for r in wb["Pin_Assignment"].iter_rows(min_row=2, values_only=True) if r[2] and str(r[2]).startswith(("L0", "SP")))
checks[f"LED schedule rows = 62 ({led_n})"] = led_n == 62
checks[f"zones.h pins = xlsx pins {pins_h}"] = pins_h == pins_x
tot = [r for r in openpyxl.load_workbook(P("05_MATERIALS", "SARA_150_BOM.xlsx"))["Budget"].iter_rows(values_only=True) if r[0] == "PROJECT TOTAL TWD"][0]
std = f"{tot[2]:,.0f}"
checks[f"budget {std} in Final_Report + pptx"] = std in pdft(P("08_PRESENTATION", "Final_Report.pdf")) and any(std in sh.text_frame.text for s in Presentation(P("08_PRESENTATION", "Presentation.pptx")).slides for sh in s.shapes if sh.has_text_frame)
checks["GATE05 report std ~ BOM"] = f"{round(tot[2], -1):,.0f}" in txt(P("01_RESEARCH", "GATE05_Report.md"))
man = pdft(P("07_CONSTRUCTION", "Construction_Manual.pdf"))
checks["manual has 11 phases"] = all(f"Phase {i:02d}" in man for i in range(1, 12))
missing = sorted(i for i in set(re.findall(r"\b[A-H]-\d{3}\b", man)) if i not in pids)
checks[f"manual base IDs exist {missing}"] = not missing
for k, v in checks.items(): print("PASS" if v else "FAIL", k)
