"""GATE 05: material catalogue -> complete BOM (theory / processing / waste / purchase / packs) -> 3-tier TWD budget.

Reads 03_STRUCTURAL/Parts_List.csv (GATE 04). Writes 05_MATERIALS/SARA_150_BOM.xlsx
(sheets: Material_Spec, BOM, Budget). PRICES ARE ESTIMATES (see PRICE_BASIS) - confirm before buying.
"""
import math
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from sara_geom import *

PRICE_BASIS = ("Estimate (grade E): typical Taiwan retail for model-supply shops / lumber yards / online marketplaces, "
               "Dec 2026, NOT checked against live listings. All TWD. Imported items: convert at purchase-date rate.")

# code: (BOM group, name, spec, stock size, unit, per-pack, supplier type, (low, std, high) TWD per pack, application)
CAT = {
 "MAT-MDF18":      ("BOM-01", "MDF board E1", "18 mm, cut to 1200 x 800 at yard", (1200, 800), "pc", 1, "Lumber yard (with cutting)", (500, 700, 1800), "A-001 base plate (high: 18 mm birch ply)"),
 "MAT-PINE18x40":  ("BOM-01", "Pine batten, planed", "18 x 40 mm x 1820 mm (6 ft)", 1820, "pc", 1, "Lumber yard / DIY store", (60, 80, 120), "A-002/003 base frame"),
 "MAT-M3":         ("BOM-01", "M3 threaded insert + M3x30 screw", "brass knurled insert for wood, 10 sets", None, "pack", 10, "Hardware / maker shop", (80, 120, 180), "A-004 podium-to-base fixing"),
 "MAT-BASS3x3":    ("BOM-02", "Basswood strip", "3.0 x 3.0 mm x 600 mm, straight-grain", 600, "pc", 1, "Model-supply shop", (10, 15, 25), "Columns, pillars, tower posts"),
 "MAT-PLY2":       ("BOM-04", "Birch plywood 3-ply", "2.0 mm, 1220 x 610 mm, laser grade", (1220, 610), "sheet", 1, "Model/laser plywood supplier", (300, 450, 650), "Podium slabs + walls, tower timber slabs"),
 "MAT-CLT1.5":     ("BOM-02", "Birch plywood 3-ply (CLT look)", "1.5 mm, 600 x 300 mm - visible plies read as CLT", (600, 300), "sheet", 1, "Model/laser plywood supplier", (80, 120, 180), "E-COR CLT core walls"),
 "MAT-BASS1":      ("BOM-08", "Basswood sheet", "1.0 mm x 100 x 600 mm", (600, 100), "sheet", 1, "Model-supply shop", (40, 55, 80), "Corridor/party walls, parapet"),
 "MAT-CONC2":      ("BOM-03", "Birch ply 2.0 mm + cement skim", "2.0 mm ply substrate (from MAT-PLY2 offcut) + MAT-CEM skim", None, "-", 1, "(uses MAT-PLY2 + MAT-CEM)", (0, 0, 0), "B-SLB concrete slabs"),
 "MAT-CEM":        ("BOM-03", "Fine cement-based skim", "Low: unsanded grout grey 1 kg | Std: polymer-modified fine grout 1 kg + acrylic medium | High: microcement kit 1 kg", None, "kit", 1, "Tile/DIY store; art supply", (150, 350, 900), "Concrete slabs edge/face, F5 tower zone, plaza paving"),
 "MAT-ACR1":       ("BOM-06", "Cast acrylic (PMMA) clear", "1.0 mm, 600 x 300 mm, protective film both sides", (600, 300), "sheet", 1, "Acrylic shop / laser service", (100, 150, 220), "F-GLZ curtain wall"),
 "MAT-VINYL05":    ("BOM-06", "Vinyl pinstripe tape", "0.5 mm wide x 10 m, dark grey (verify colour on photos)", 10000, "roll", 1, "Graphic/model supply", (120, 200, 300), "Mullions on acrylic"),
 "MAT-STY1-BLK":   ("BOM-05", "Polystyrene sheet black", "1.0 mm, B4 257 x 364 mm", (364, 257), "sheet", 1, "Model shop (Tamiya-type plastic plate)", (80, 120, 160), "F-PV band F20"),
 "MAT-STY1-GRY":   ("BOM-05", "Polystyrene sheet white, painted grey", "1.0 mm, B4 257 x 364 mm", (364, 257), "sheet", 1, "Model shop", (80, 120, 160), "F-TRC transfer cladding"),
 "MAT-BRASS-SQ1.5":("BOM-02", "Brass square rod", "1.5 x 1.5 mm x 305 mm", 305, "pc", 1, "Model/hobby metal (K&S-type)", (50, 70, 100), "E-TRS chords"),
 "MAT-BRASS-R1":   ("BOM-02", "Brass round rod", "1.0 mm dia x 305 mm", 305, "pc", 1, "Model/hobby metal", (25, 40, 60), "E-TRS webs"),
 "MAT-BRASS-R3":   ("BOM-02", "Brass round rod", "3.0 mm dia x 305 mm", 305, "pc", 1, "Model/hobby metal", (50, 70, 100), "H-DWL locating dowels"),
}
SHEET_YIELD = 0.60          # nesting yield used until GATE 07 real nesting
_ns = P("03_STRUCTURAL", "Nesting_Summary.csv")
NESTED = {r["material"]: int(r["sheets"]) for r in csv.DictReader(open(_ns, encoding="utf-8"))} if os.path.exists(_ns) else {}
SPARE = {"MAT-PLY2": 1, "MAT-ACR1": 1, "MAT-CLT1.5": 1, "MAT-BASS1": 2, "MAT-STY1-BLK": 0, "MAT-STY1-GRY": 0}
STRIP_SPARE_PCT = 0.10

# non-geometric lines: (group, name, spec, qty, unit, (low, std, high) per unit, basis/use)
EXTRA = [
 ("BOM-05", "Podium cladding allowance", "timber veneer / scribed basswood 0.6-1.0 mm, ~0.25 m2 (pattern GATE 06)", 1, "lot", (300, 600, 1200), "C-WAL facade finish - quantity firmed in GATE 06"),
 ("BOM-07", "Roof PV / terrace detail", "black styrene offcuts + 1:150 deck strip 0.5 mm", 1, "lot", (100, 200, 400), "GA-006 roof"),
 ("BOM-08", "1:150 scale figures", "pack ~100, unpainted/painted", 1, "pack", (250, 400, 800), "interior + plaza"),
 ("BOM-09", "1:150 trees (birch/pine look)", "40-60 mm tall, est. 20 pcs (D, count from site photos)", 20, "pc", (15, 30, 60), "site"),
 ("BOM-09", "1:150 street lamps (non-lit)", "est. 12 pcs (D)", 12, "pc", (15, 25, 40), "site; lit versions in GATE 06"),
 ("BOM-09", "1:150 benches", "est. 8 pcs (D)", 8, "pc", (10, 15, 30), "Guldtorget / plaza"),
 ("BOM-09", "Road / paving paint", "matte acrylic grey x2, white x1 (markings)", 3, "bottle", (60, 90, 150), "roads, markings"),
 ("BOM-09", "Snow effect (optional)", "fine white model snow 100 g", 1, "pack", (0, 150, 300), "winter variant"),
 ("BOM-10", "ESP32-DevKitC (WROOM-32E, 38-pin)", "NOT WROVER (GPIO16/17 needed)", 1, "pc", (180, 250, 450), "controller"),
 ("BOM-10", "MP1584EN buck module", "12 -> 5.0 V, 3 A (1 + 1 spare)", 2, "pc", (30, 45, 80), "logic supply"),
 ("BOM-10", "AO3400A N-MOSFET SOT-23", "30 V 5.7 A logic-level; 12 used", 20, "pc", (2, 3, 6), "Q1-Q12 low-side drivers"),
 ("BOM-10", "SOT-23 to DIP adapter PCB", "pack 20", 1, "pack", (40, 60, 100), "MOSFET mounting on perfboard"),
 ("BOM-10", "Resistor kit 1/4 W", "220 R x12 gate, 100 k x12 pull-down, 330 R x4 lamps", 1, "kit", (80, 120, 200), "driver + lamp strings"),
 ("BOM-10", "LED strip 12 V 2835 120/m 2700K CRI>90", "5 m roll; need 6.4 m (hotel 5.2, public 0.8, roof 0.4)", 2, "roll", (150, 250, 450), "L04A-C, L05, L07"),
 ("BOM-10", "LED strip 12 V 2835 120/m 3000K CRI>90", "5 m roll; need 2.5 m (L01, L03, L06)", 1, "roll", (150, 250, 450), "L01, L03, L06"),
 ("BOM-10", "LED strip 12 V 2835 120/m 4000K CRI>90", "5 m roll; need 0.6 m (L02)", 1, "roll", (150, 250, 450), "L02 exhibition"),
 ("BOM-10", "0603 warm-white LED, pre-wired", "pack 20 (12 used)", 1, "pack", (150, 220, 350), "L08 site lamps"),
 ("BOM-10", "Protection: fuse holder 5x20 + 5 A T fuses x3, SMBJ15A TVS, 470 uF 25 V", "", 1, "set", (80, 120, 200), "input protection"),
 ("BOM-10", "Tactile switch 12 mm + caps", "x2 (+2 spare)", 4, "pc", (8, 12, 25), "BTN MODE / BTN DIM"),
 ("BOM-10", "Perfboard 7 x 9 cm", "x2 (hub + spare)", 2, "pc", (20, 30, 50), "hub board"),
 ("BOM-10", "PSU 12 V 5 A (60 W) with OCP", "5.5/2.1 mm plug, certified (BSMI)", 1, "pc", (250, 350, 700), "only mains-side part; never open"),
 ("BOM-11", "Silicone wire 20 AWG red/black", "1 m each", 2, "m", (20, 30, 50), "PSU jack -> hub"),
 ("BOM-11", "Silicone wire 26 AWG, 4 colours", "10 m each (zone runs ~6 m + risers)", 1, "set", (200, 300, 450), "zone feeds"),
 ("BOM-11", "Kynar wire-wrap 30 AWG", "2 colours x 15 m", 1, "set", (150, 250, 350), "per-floor taps in tower, lamps"),
 ("BOM-11", "JST-XH kit (2/3/6-pin housings, pre-crimped leads)", "6 x 2-pin, 2 x 3-pin, 1 x 6-pin pairs", 1, "kit", (150, 250, 400), "J2-J10"),
 ("BOM-11", "DC jack panel-mount 5.5/2.1", "", 1, "pc", (20, 40, 60), "J1"),
 ("BOM-11", "Heat-shrink + female headers", "assortment; 2 x 19-pin socket for ESP32", 1, "set", (80, 130, 200), "removable controller"),
 ("BOM-13", "Digital multimeter", "with continuity + mA range", 1, "pc", (300, 600, 1500), "testing"),
 ("BOM-12", "PVA wood glue", "aliphatic, 120-250 ml", 1, "bottle", (80, 150, 250), "wood-wood"),
 ("BOM-12", "CA glue", "medium + thin, 20 g each", 2, "bottle", (80, 150, 220), "posts, brass-wood, quick tacks"),
 ("BOM-12", "Epoxy 5-min", "2 x 15 ml", 1, "set", (100, 180, 300), "dowels, inserts, metal"),
 ("BOM-12", "Clear canopy glue (non-fogging)", "PVA-based, for acrylic", 1, "bottle", (150, 250, 350), "acrylic to wood (no CA near glass - fogging)"),
 ("BOM-12", "Solder + flux", "Sn60/40 or lead-free 0.8 mm + paste flux", 1, "set", (100, 200, 300), "brass trusses"),
 ("BOM-12", "Primer + matte varnish", "grey primer spray; water-based matte clear", 2, "can", (150, 250, 400), "brass, styrene; final protection"),
 ("BOM-12", "Sandpaper / sanding sticks", "240 / 400 / 600 grit", 1, "set", (60, 100, 200), "all"),
 ("BOM-12", "Laser cutting service", "ply 2.0/1.5, acrylic 1.0, basswood 1.0 (~1-2 h machine time)", 1, "lot", (0, 1500, 3000), "low tier = hand cutting"),
 ("BOM-13", "Cutting mat A2 + 600 mm steel rule", "", 1, "set", (0, 700, 1200), "reusable tool"),
 ("BOM-13", "Scalpel + 100 blades", "#11 blades", 1, "set", (200, 400, 600), "reusable tool"),
 ("BOM-13", "Strip chopper (cut-off tool)", "repeatable stop, for 610 x 3x3 cuts", 1, "pc", (0, 700, 1600), "reusable tool (low tier: razor saw + stop block)"),
 ("BOM-13", "Razor saw + mitre box", "", 1, "set", (300, 500, 900), "reusable tool"),
 ("BOM-13", "Engineer square + digital caliper", "150 mm square; 150 mm caliper", 1, "set", (400, 800, 1500), "QA verticality/dimensions"),
 ("BOM-13", "Soldering iron (temp. controlled)", "60 W", 1, "pc", (0, 900, 2000), "brass + electronics"),
 ("BOM-13", "Clamps / tweezers / pin vise", "", 1, "set", (200, 400, 700), "reusable tool"),
]
CONTINGENCY = 0.15

parts = list(csv.DictReader(open(P("03_STRUCTURAL", "Parts_List.csv"), encoding="utf-8")))
for p in parts:
    for k in ("L", "W", "T"): p[k] = float(p[k])
    p["qty"] = int(p["qty"])
fp_net = abs(area2(FP)) / 2 - 2 * CORE * (TY1 - TY0)

def part_area(p):
    return fp_net if p["part_id"].startswith("C-SLB") else p["L"] * p["W"]

bom = []
def bom_line(code, theo, theo_u, proc, n_pack, note):
    g, name, spec, stock, unit, per, sup, price, app = CAT[code]
    bom.append(dict(group=g, code=code, name=name, spec=spec, theory=theo, theory_unit=theo_u, processing=proc,
                    purchase=n_pack, unit=unit, use=app, price=price, note=note))

# strips (nested)
for code in ("MAT-BASS3x3", "MAT-BRASS-SQ1.5", "MAT-BRASS-R1", "MAT-BRASS-R3"):
    L = [p["L"] for p in parts if p["material"] == code for _ in range(p["qty"])]
    bins = nest(L, STOCK_LEN[code]); n = math.ceil(len(bins) * (1 + STRIP_SPARE_PCT))
    bom_line(code, round(sum(L)), "mm", f"{len(bins)} sticks nested (kerf {KERF})", n, f"{len(L)} pieces; +{STRIP_SPARE_PCT:.0%} spare sticks")
pine = [p["L"] for p in parts if p["material"] == "MAT-PINE18x40" for _ in range(p["qty"])]
bins = nest(pine, 1820, 3.0)
bom_line("MAT-PINE18x40", round(sum(pine)), "mm", f"{len(bins)} battens: " + " | ".join("+".join(f"{x:.0f}" for x in b) for b in bins), len(bins), "3 mm saw kerf")
bom_line("MAT-MDF18", 1200 * 800 / 1e6, "m2", "cut at yard", 1, "")
bom_line("MAT-M3", 6, "sets", "6 used", 1, "")

# sheets (area / yield, but never fewer than one sheet per oversize part)
conc_area = sum(part_area(p) * p["qty"] for p in parts if p["material"] == "MAT-CONC2")
for code in ("MAT-PLY2", "MAT-CLT1.5", "MAT-BASS1", "MAT-ACR1", "MAT-STY1-BLK", "MAT-STY1-GRY"):
    ps = [p for p in parts if p["material"] == code or (code == "MAT-PLY2" and p["material"] == "MAT-CONC2")]
    a = sum(part_area(p) * p["qty"] for p in ps)
    sw, sh = CAT[code][3]; sa = sw * sh
    for p in ps:
        if not ((p["L"] <= sw and p["W"] <= sh) or (p["L"] <= sh and p["W"] <= sw)) and not p["part_id"].startswith("C-SLB"):
            raise ValueError(f"{p['part_id']} {p['L']}x{p['W']} does not fit {code} {sw}x{sh}")
    big = sum(p["qty"] for p in ps if p["part_id"].startswith("C-SLB"))     # 808x394 slabs: one per sheet
    if code in NESTED:                                   # GATE 07 real nesting wins over the area estimate
        n = NESTED[code] + SPARE.get(code, 0); basis = f"GATE 07 nesting: {NESTED[code]} sheets (see 03_STRUCTURAL/Sheet_Files.csv)"
    else:
        n = max(math.ceil(a / (sa * SHEET_YIELD)), big) + SPARE.get(code, 0); basis = f"area/{SHEET_YIELD:.0%} yield" + (f", min {big} (1 slab/sheet)" if big else "")
    bom_line(code, round(a / 1e6, 4), "m2", basis,
             n, f"incl. {SPARE.get(code, 0)} spare" + ("; includes concrete-slab substrate" if code == "MAT-PLY2" else ""))
cem_vol = (conc_area + 267 * 120 + (BASE_W * BASE_D - abs(area2(FP)) / 2) * 0.5 / 0.3) * 0.3 / 1000   # cm3: 0.3 mm skim slabs, 0.5 mm plaza
bom_line("MAT-CEM", round(cem_vol), "cm3", f"~{cem_vol * 1.9 / 1000:.2f} kg mixed (density 1.9)", 1, "0.3 mm skim on concrete slabs + F5 zone; 0.5 mm plaza paving on base")
mull = 2 * (10 * (LV["F20"] - LV["F6"]) + 15 * (TX1 - TX0)) + 2 * 15 * (TY1 - TY0 + 2)
bom_line("MAT-VINYL05", round(mull), "mm", "+10% handling", math.ceil(mull * 1.1 / 10000), "E/W: 10 verticals + 15 floor lines; N/S: 15 floor lines")

# ---- workbook ----
wb = Workbook(); hdr = Font(bold=True, color="FFFFFF"); fill = PatternFill("solid", fgColor="44546A")
def sheet(ws, header, rows, widths):
    ws.append(header)
    for c in ws[1]: c.font, c.fill = hdr, fill
    for r in rows: ws.append(r)
    for i, w in enumerate(widths): ws.column_dimensions[chr(65 + i)].width = w
    ws.freeze_panes = "A2"

ws = wb.active; ws.title = "Material_Spec"
sheet(ws, ["Material ID", "BOM group", "Name", "Specification", "Stock size", "Application", "Supplier type"],
      [[k, v[0], v[1], v[2], (f"{v[3][0]} x {v[3][1]} mm" if isinstance(v[3], tuple) else f"{v[3]} mm" if v[3] else "-"), v[8], v[6]] for k, v in CAT.items()],
      [16, 9, 30, 60, 16, 40, 30])

ws = wb.create_sheet("BOM")
rows, tot = [], {0: 0, 1: 0, 2: 0}
for b in sorted(bom, key=lambda r: r["group"]):
    pr = b["price"]; rows.append([b["group"], b["code"], b["name"], b["spec"], b["theory"], b["theory_unit"], b["processing"],
                                  b["purchase"], b["unit"], b["use"], pr[1], pr[1] * b["purchase"], b["note"]])
    for i in range(3): tot[i] += pr[i] * b["purchase"]
for g, name, spec, q, unit, pr, use in EXTRA:
    rows.append([g, "-", name, spec, q, unit, "-", q, unit, use, pr[1], pr[1] * q, ""])
    for i in range(3): tot[i] += pr[i] * q
rows.sort(key=lambda r: r[0])
sheet(ws, ["Group", "Material ID", "Name", "Spec", "Theoretical qty", "Unit", "Processing / nesting", "Purchase qty", "Pack unit",
           "Use", "Unit price TWD (std)", "Subtotal TWD (std)", "Note"], rows, [9, 16, 30, 50, 14, 7, 34, 11, 9, 36, 12, 12, 40])
ws.append([]); ws.append(["", "", PRICE_BASIS])

ws = wb.create_sheet("Budget")
groups = sorted({r[0] for r in rows})
def tier_sum(i, grp):
    s = sum(b["price"][i] * b["purchase"] for b in bom if b["group"] == grp)
    return s + sum(pr[i] * q for g, _, _, q, _, pr, _ in EXTRA if g == grp)
brows = [[g] + [tier_sum(i, g) for i in range(3)] for g in groups]
mat = [sum(r[i + 1] for r in brows if r[0] not in ("BOM-10", "BOM-11", "BOM-13")) for i in range(3)]
ele = [sum(r[i + 1] for r in brows if r[0] in ("BOM-10", "BOM-11")) for i in range(3)]
tool = [sum(r[i + 1] for r in brows if r[0] == "BOM-13") for i in range(3)]
sub = [mat[i] + ele[i] + tool[i] for i in range(3)]
cont = [round(s * CONTINGENCY) for s in sub]
brows += [[], ["Materials total"] + mat, ["Electronics total"] + ele, ["Tools total"] + tool,
          [f"Contingency {CONTINGENCY:.0%}"] + cont, ["PROJECT TOTAL TWD"] + [sub[i] + cont[i] for i in range(3)], [], [PRICE_BASIS]]
sheet(ws, ["Category", "Low (hand-cut, own tools)", "Standard (laser service)", "High precision"], brows, [34, 24, 24, 20])
for r in ws.iter_rows(min_row=2):
    for c in r[1:]: c.number_format = "#,##0"
os.makedirs(P("05_MATERIALS"), exist_ok=True)
out = P("05_MATERIALS", "SARA_150_BOM.xlsx"); wb.save(out)
print("saved", out)
for r in brows:
    if r: print(r)
