"""GATE 08: final integration - construction manual, schedule (CPM), QA checklist, detail sheets, renderings,
final report, presentation, and the brief's PART 17 file tree (derived copies/splits of earlier outputs).
Run after build_gate03..07. Text documents are HTML rendered to PDF with PyMuPDF Story.
"""
import re, shutil, glob
import pymupdf
from openpyxl import Workbook
from pptx import Presentation
from pptx.util import Inches, Pt
from sara_geom import *

DATE = "2026-12-11"
R = lambda *a: P(*a)

# ------------------------------------------------------------------ helpers
CSS = """body{font-family:sans-serif;font-size:9pt;line-height:1.3} h1{font-size:16pt;color:#1f3b57} h2{font-size:12pt;color:#1f3b57;margin-top:10pt}
h3{font-size:10pt;margin-top:6pt} table{border-collapse:collapse;width:100%} td,th{border:1px solid #999;padding:2px 4px;font-size:8pt;vertical-align:top}
th{background:#dde4ea} .small{font-size:7.5pt;color:#555} li{margin-bottom:1pt}"""

def html_pdf(path, body, img_dir=None):
    story = pymupdf.Story(html=f"<html><body>{body}</body></html>", user_css=CSS, archive=pymupdf.Archive(img_dir) if img_dir else None)
    w = pymupdf.DocumentWriter(path); box = pymupdf.paper_rect("a4"); where = box + (40, 45, -40, -45)
    more = True
    while more:
        dev = w.begin_page(box); more, _ = story.place(where); story.draw(dev); w.end_page()
    w.close()

def md_html(md):
    """Minimal markdown -> HTML (headings, tables, bullets, bold, code, strike) for our own reports."""
    out, table, lst = [], [], False
    def inline(t):
        t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t); t = re.sub(r"~~(.+?)~~", r"<s>\1</s>", t)
        t = re.sub(r"`(.+?)`", r"<code>\1</code>", t); t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
        return re.sub(r"\[(.+?)\]\((.+?)\)", r"\1 (\2)", t)
    def flush():
        nonlocal table
        if table:
            rows = [r for r in table if not re.match(r"^\|[\s\-:|]+\|$", r)]
            h = "".join(f"<th>{inline(c.strip())}</th>" for c in rows[0].strip("|").split("|"))
            b = "".join("<tr>" + "".join(f"<td>{inline(c.strip())}</td>" for c in r.strip("|").split("|")) + "</tr>" for r in rows[1:])
            out.append(f"<table><tr>{h}</tr>{b}</table>"); table = []
    for line in md.splitlines():
        if line.startswith("|"): table.append(line); continue
        flush()
        if re.match(r"^\s*[-*] ", line) or re.match(r"^\s*\d+\. ", line):
            if not lst: out.append("<ul>"); lst = True
            out.append("<li>" + inline(re.sub(r"^\s*([-*]|\d+\.) ", "", line)) + "</li>"); continue
        if lst: out.append("</ul>"); lst = False
        m = re.match(r"^(#{1,3}) (.*)", line)
        if m: out.append(f"<h{len(m.group(1))}>{inline(m.group(2))}</h{len(m.group(1))}>")
        elif line.strip(): out.append(f"<p>{inline(line)}</p>")
    flush()
    if lst: out.append("</ul>")
    return "\n".join(out)

def table(head, rows):
    return "<table><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"

def pdf_pages(src, dst, pages):
    s = pymupdf.open(src); d = pymupdf.open(); [d.insert_pdf(s, from_page=p, to_page=p) for p in pages]; d.save(dst)

def pdf_png(src, page_no, dst, dpi=110):
    pymupdf.open(src)[page_no].get_pixmap(dpi=dpi).save(dst)

parts = list(csv.DictReader(open(R("03_STRUCTURAL", "Parts_List.csv"), encoding="utf-8")))
qty = {p["part_id"]: int(p["qty"]) for p in parts}
size = {p["part_id"]: f'{float(p["L"]):.1f} x {float(p["W"]):.1f} x {p["T"]}' for p in parts}
cols_n = qty["D-COL-F1"]; pil_n = qty["D-PIL-F1"]
span = TX1 - TX0 - 2 * CORE

# podium fixing cleat positions: 6 convex corners spread around the footprint, inset 12 mm along the bisector
def inside(pt, poly):
    x, y = pt; c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c
cand = []
for i, v in enumerate(FP):
    a, b = FP[i - 1], FP[(i + 1) % len(FP)]
    u1 = ((a[0] - v[0]) / math.dist(a, v), (a[1] - v[1]) / math.dist(a, v)); u2 = ((b[0] - v[0]) / math.dist(b, v), (b[1] - v[1]) / math.dist(b, v))
    bis = (u1[0] + u2[0], u1[1] + u2[1]); n = math.hypot(*bis) or 1
    p = (v[0] + 12 * bis[0] / n, v[1] + 12 * bis[1] / n)
    if inside(p, FP) and not (TX0 - 5 <= p[0] <= TX1 + 5 and TY0 - 5 <= p[1] <= TY1 + 5): cand.append(p)
cx, cy = FP_L / 2, FP_W / 2
cand.sort(key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
CLEATS = [cand[round(i * len(cand) / 6) % len(cand)] for i in range(6)]
to_base = lambda p: (p[0] - BX0, p[1] - BY0)           # building coords -> from base SW corner
HOLES = {"H1 tower riser (S core)": (TX0 + CORE / 2, (TY0 + TY1) / 2), "H2 podium riser (N core)": (TX1 - CORE / 2, (TY0 + TY1) / 2),
         "H3 podium east zones": (560.0, 120.0), "H4 site lamp ring": (BX0 + 60, BY0 + 60)}

# ------------------------------------------------------------------ phases (PART 13)
PH = [
 dict(no="01", t="Research and Planning", h=6, dep=[], goal="Freeze the reference data and the model scope before any material is bought.",
      mat="-", tools="PC", ids="-", sizes="-", how="Review GATE 01-02 reports", asm="-", fix="-",
      steps=["Read GATE01-GATE07 reports; accept or replace every grade-D value (levels, tower size, podium grid).",
             "If better data arrives (bygglov drawings, photos), edit sara_geom.py / Dimension_Schedule.csv and rerun build_gate03..08.",
             "Confirm model scope: base 1200 x 800 mm, building 808 x 394 mm, height 485.3 mm."],
      qc="Every row of Dimension_Schedule.csv has a grade; open items are listed in GATE reports.", err="Changing a number in one file only - always rerun the generators.",
      done="Scope signed off; no unresolved conflict in the reference data."),
 dict(no="02", t="CAD Development and File Check", h=4, dep=["01"], goal="Have checked, shop-ready files.",
      mat="-", tools="PC, laser-shop software", ids="all", sizes="see Parts_List.csv", how="Run generators; open DXFs at the shop", asm="-", fix="-",
      steps=["Run build_gate03.py ... build_gate08.py in order (python 3.10+, numpy, matplotlib, openpyxl, pymupdf, python-pptx).",
             "At the laser shop, import one DXF (e.g. SARA_150_PLY2_S01.dxf): confirm units = mm and that the sheet outline is 1220 x 610.",
             "Set layers: CUT = cut, MARK = light engrave (film-only power on acrylic), LABEL = engrave or skip.",
             "Test-cut a 20 x 20 square from scrap of each material; set kerf compensation so it measures 20.0 +/-0.1."],
      qc="Test squares within +/-0.1 mm.", err="DXF imported as inches (parts 25.4x too big).", done="All 18 DXFs accepted by the shop."),
 dict(no="03", t="Foundation (base)", h=5, dep=["02"], goal="A flat, rigid base with a 40 mm electronics cavity and fixing points.",
      mat="MAT-MDF18, MAT-PINE18x40, MAT-M3, PVA", tools="Panel saw (yard), razor saw, drill 3.4/8 mm, countersink, clamps, straight edge",
      ids="A-001, A-002 (2), A-003 (3), A-004 (6), A-005 (6)", sizes=f"A-001 1200 x 800 x 18; A-002 1200 x 40 x 18; A-003 {BASE_D - 36:.0f} x 40 x 18; A-005 20 x 12 x 12",
      how="Yard-cut MDF; saw pine per Cut plan (battens 1200+cleats | 1200 | 764+764 | 764)", asm="Frame glued under plate", fix="PVA + clamps 2 h",
      steps=["Have the yard cut A-001 to 1200 x 800 (check both diagonals: equal within 1 mm).",
             "Cut A-002 x2 (1200) and A-003 x3 (764); rip 6 cleats A-005 (20 x 12 x 12) from the first batten's offcut.",
             "Glue the frame under A-001: long rails on the long edges, cross rails at both ends and the middle. Clamp on a flat floor, 2 h.",
             "Drill the wiring holes (8 mm) through A-001, measured from the base's SW corner: " +
             "; ".join(f"{k} at x {to_base(v)[0]:.1f}, y {to_base(v)[1]:.1f}" for k, v in HOLES.items()) + ".",
             "Drill 6 cleat screw holes (3.4 mm, countersunk from below), centres measured from the SW corner: " + "; ".join(f"({to_base(c)[0]:.1f}, {to_base(c)[1]:.1f})" for c in CLEATS) + ".",
             f"Trace the building outline onto the base using laser part C-SLB-F2 as a template, aligned so its SW bbox corner is at ({-BX0:.1f}, {-BY0:.1f}); "
             "with a needle, prick every engraved column cross through the slab into the base (F1 column positions).",
             "Press a threaded insert A-004 into each cleat A-005 (5-min epoxy) and screw the 6 cleats onto the base from below; they stay screwed during Phase 04.",
             "Cut a 120 x 60 mm hatch in the south rail area for the J1 jack, USB access and the buttons (J10)."],
      qc="Flatness <= 0.5 mm over the 1440 mm diagonal; outline traced within 0.5 mm.", err="Gluing the frame on an uneven floor (base twists). Drilling holes from the wrong corner.",
      done="Base flat, holes drilled, outline traced, cavity open from below."),
 dict(no="04", t="Cultural Centre (podium)", h=22, dep=["03", "LSR"], goal="Podium structure F1-F5 with lower CLT cores, columns, slabs and walls.",
      mat="MAT-BASS3x3, MAT-PLY2, MAT-CLT1.5, PVA, CA", tools="Chopper with stop block, engineer square, tweezers, weights",
      ids=f"E-COR-SL/NL (lower cores), D-COL-F1..F4 ({cols_n}/storey), D-PIL-F1..F4 ({pil_n}/storey), C-SLB-F2..F5, C-WAL-01..{len(FP):02d}, A-005",
      sizes=f"D-COL-F1 {size['D-COL-F1']}; D-COL-F2..F4 {size['D-COL-F2']}; C-SLB 808.4 x 393.8 x 2; lower core walls {size['E-COR-SL-1']}",
      how="Chop columns in 4 batches (34.7 / 28.0 mm); laser slabs/walls", asm="Storey by storey on the engraved marks", fix="PVA for wood-wood, CA tack for columns",
      steps=["Cover the traced outline with baking paper (cut around the 6 screwed cleats): nothing in the podium may glue to the base.",
             "Glue the lower CLT cores square (4 walls each, check 90 deg) and stand them on the traced core rectangles.",
             f"Stand the F1 columns ({cols_n} x 34.7 mm) and transfer pillars ({pil_n} x 34.7 mm) on the pricked marks, PVA on their tops only.",
             "Lower C-SLB-F2 over the cores (the core openings locate it) onto the columns; weight lightly for 1 h. Check level.",
             "Storeys F2-F5: stand 28.0 mm columns on the engraved crosses of the slab below, then place C-SLB-F3, -F4, -F5. Square every storey.",
             "Before closing each storey: stick the L01/L02/L03 LED strips under the slab above and feed the wires down to H2/H3 (Phase 09).",
             f"Glue the perimeter walls C-WAL-01..{len(FP):02d} to the slab edges and to the cleats, NOT to the paper or base.",
             "Unscrew the cleats from below, lift the podium off, remove the paper, screw it back: the podium is now a removable unit.",
             "Skim the F5 concrete zone (engraved rectangle) with fine cement 0.3 mm, sand 600 when dry."],
      qc="Each slab level +/-0.2 mm; podium top at 126.7 +/-0.4 mm; columns on marks +/-0.3 mm.",
      err="Columns of mixed length (batch-check every 10th). Glue on the base (podium must unscrew). Forgetting LED strips before closing a storey.",
      done="Podium lifts off the base as one unit and screws back with 6 M3 screws."),
 dict(no="05", t="Hotel Tower", h=30, dep=["LSR", "09a"], goal="Removable tower F5-roof, vertical within 0.5 mm, with room lighting installed floor by floor.",
      mat="MAT-BRASS-*, MAT-BASS3x3, MAT-BASS1, MAT-PLY2, MAT-CLT1.5, solder, PVA, CA", tools="Soldering iron, ASM-002 printed 1:1, square, height gauge",
      ids="E-TRS-CH/VT/DG, B-SLB-F6/F19/F20/ROOF, E-SLB-F7..F18, E-PST-*, E-CWL, E-PWL, E-COR-SU/NU (upper cores), H-DWL-01",
      sizes=f"slab {span:.1f} x 120 x 2; post 18.7 (F6-F18), 21.3 (F19), 28.0 (F20); party wall {size['E-PWL']}; upper core walls {size['E-COR-SU-1']}",
      how="Solder trusses on a 1:1 paper jig; build each floor on its own engraved slab", asm="Stack F6 -> roof between the upper cores", fix="Solder (brass), PVA (wood), CA (posts)",
      steps=["Solder 4 trusses: 2 chords (213.6) + 9 verticals + 8 diagonals each; paint dark grey.",
             "Glue the trusses to the underside of B-SLB-F6 on the corridor/facade wall lines; cement-skim F6, F19, F20 and ROOF slabs.",
             "Floor N (F6..F18): glue 18 posts on the engraved squares, then the 2 corridor walls and 14 party walls (notch up, at facade side).",
             "Stick the two 200 mm L04 strips under slab N+1 (cut only on the copper marks), solder 30 AWG leads, route them to the S core.",
             "Place slab N+1 on the posts. Every 3 floors: check verticality on all 4 faces with the square (<= 0.5 mm over the tower height so far).",
             "F19, F20: same with 21.3 / 28.0 posts and the L05 strips; then the ROOF slab and parapet G-PAR.",
             "Glue the upper CLT cores (348.7 mm walls) to the slab ends - they set the final vertical line. Glue the 4 brass dowels H-DWL into the core bottoms (2 per core, 10 mm protruding).",
             "Drill 4 x 3 mm vent holes in the parapet and the F5 transfer cladding (heat, GATE 06)."],
      qc="TOP at 485.3 +/-1.0 mm from base; verticality <= 0.5 mm; every room strip lights before the next slab is placed.",
      err="Cutting a strip between copper pads (dead segment). Twisting the stack (check diagonals). CA near acrylic later (fogging).",
      done="Tower drops onto the lower cores on its dowels, stands vertical, all L04/L05 segments work on the bench supply."),
 dict(no="06", t="Facade", h=8, dep=["05"], goal="Glass curtain wall, PV band and transfer cladding with clean joints.",
      mat="MAT-ACR1, MAT-VINYL05, MAT-STY1-BLK/GRY, canopy glue", tools="Burnisher, fresh scalpel, lint-free cloth, gloves",
      ids="F-GLZ-EW (2), F-GLZ-NS (2), F-PV-*, F-TRC-*", sizes=f"F-GLZ-EW {size['F-GLZ-EW']}; F-GLZ-NS {size['F-GLZ-NS']}",
      how="Laser acrylic with film-only engraving of mullion guides; hand-cut styrene", asm="Tape mullions, peel film, glue to slab edges", fix="Canopy glue (no CA)",
      steps=["Apply 0.5 mm vinyl along the engraved guides (floor lines, bays) on the OUTER film side; trim with a fresh blade.",
             "Peel the inner film only where glue goes; dry-fit each sheet; glue to slab edges with canopy glue, tape until set.",
             "Fit the black PV band F20-ROOF and the grey F5 transfer cladding (primed and painted).",
             "Peel the outer protective film last, after all handling."],
      qc="Visible joint <= 0.3 mm; no glue fogging; mullions straight within 0.2 mm.", err="Using CA near acrylic. Peeling film too early.", done="Tower envelope closed and clean."),
 dict(no="07", t="Roof and Terrace", h=4, dep=["04", "05"], goal="Podium roof, F4 north terrace and roof details.",
      mat="Roof/terrace lot (BOM-07), cement skim, L07 strip", tools="Scalpel, tweezers", ids="BOM-07 lot, L07 segments LED061-062", sizes="terrace deck strips 0.5 mm",
      how="Hand", asm="On C-SLB-F5 / north side", fix="PVA",
      steps=["Lay deck strips on the F4 north terrace zone (extent to be confirmed from photos); add the pergola from 1 x 1 basswood offcuts.",
             "Fit the PV arrays on the podium roof (black styrene offcuts) per photos; stick L07 strips at the terrace pergola and roof edge."],
      qc="Nothing loose; terrace edges straight.", err="Blocking the tower dowel area on F5.", done="Roof complete; L07 lights."),
 dict(no="08", t="Interior", h=6, dep=["04"], goal="Readable interiors where lit and visible.",
      mat="Scale figures, offcuts", tools="Tweezers", ids="BOM-08", sizes="figures 11.7 mm (1.75 m)",
      how="Hand", asm="Before closing walls", fix="PVA dots",
      steps=["Place figures in the lobby and galleries; keep LED strip lines clear.",
             "Paint party walls and corridor walls matt white (inside rooms) for even light."],
      qc="No light leaks between hotel rooms.", err="Gluing figures over strip pads.", done="Interiors set."),
 dict(no="09", t="Electronics", h=14, dep=["02"], goal="Hub board, firmware and zone wiring, each zone tested on its own.",
      mat="BOM-10/11", tools="Soldering iron, multimeter, USB cable, bench 12 V supply", ids="Q1-Q12, J1-J10, LED001-LED062",
      sizes="see SARA_150_ELECTRONICS.xlsx", how="Perfboard, JST-XH", asm="Hub under base plate", fix="Screws/standoffs, hot-melt strain relief",
      steps=["(09a, bench) Build the hub: J1 -> F1 5 A T -> TVS + 470 uF -> 12 V bus; MP1584 set to 5.0 V BEFORE connecting the ESP32.",
             "Fit 12 channels: GPIO -> 220 ohm -> AO3400A gate, 100 k gate-to-GND; drain -> zone (-) connector, source -> GND.",
             "Flash SARA_150_FIRMWARE (Arduino IDE 2, board 'ESP32 Dev Module'); check Serial '[wifi] AP SARA150 up'; change AP_PASS.",
             "Test each channel with a 200 mm strip: web UI zone toggle, modes 1-6, both buttons; measure current at the caps.",
             "(09b, install) Strips are fitted during Phases 04/05/07. Route podium wires down H2/H3, tower wires down H1 to J8, lamps to H4.",
             "Mount the hub under the base plate near the hatch; strain-relieve every lead; label all connectors."],
      qc="Every LED ID in LED_Schedule lights on its zone only; total current in ALL ON <= 2.6 A; no part > 45 C after 30 min.",
      err="Powering the ESP32 before setting the buck to 5 V. Cutting strips off the copper marks. Reversed strip polarity.",
      done="All 10 zones independently controllable from buttons and web UI."),
 dict(no="10", t="Final Assembly", h=8, dep=["06", "07", "08", "09"], goal="Integrated model with landscape and hidden wiring.",
      mat="Landscape BOM-09, cement skim, paint", tools="Brushes, tweezers", ids="BOM-09, L08 lamps", sizes="trees 40-60 mm; lamps per site plan",
      how="Hand", asm="Podium on base (6 x M3), tower on dowels, plug J8", fix="Screws, dowels, PVA (landscape)",
      steps=["Skim the plaza with fine cement (0.5 mm) around the outline; paint roads per GA-001 (Kanalgatan, Torggatan, Trädgårdsgatan).",
             "Plant trees, benches, lamps (L08 wired in 4 strings of 3 with 330 ohm).",
             "Screw the podium to the base; plug J8 inside the S core; lower the tower onto its dowels.",
             "Tidy all wires in the cavity; close the hatch."],
      qc="No visible wire; tower removable without tools; base flat.", err="Cement on the building edge (mask the outline).", done="Model complete."),
 dict(no="11", t="Testing", h=4, dep=["10"], goal="Verify against the QA checklist.",
      mat="-", tools="Multimeter, square, caliper, thermometer", ids="all", sizes="-", how="Checklist", asm="-", fix="-",
      steps=["Run the Final Inspection Checklist (07_CONSTRUCTION/Quality_Checklist.pdf) section by section.",
             "Thermal: ALL ON for 30 min, measure slab F18 and the hub; must stay below 45 C.",
             "Maintenance test: remove tower, unscrew podium, swap one strip segment and the ESP32, reassemble in < 15 min."],
      qc="All checklist items ticked.", err="-", done="Signed checklist."),
]
TASKS = [("P01", "Research & planning", 6, [], 0), ("P02", "CAD & file check", 4, ["P01"], 0),
         ("PRC", "Procurement (lead time)", 0, ["P02"], 10), ("LSR", "Laser cutting at shop (lead time)", 0, ["PRC"], 5),
         ("P03", "Foundation", 5, ["PRC"], 0), ("P09a", "Electronics bench build", 8, ["PRC"], 0),
         ("P04", "Cultural centre", 22, ["P03", "LSR"], 0), ("P05", "Hotel tower (+ room LEDs)", 30, ["LSR", "P09a"], 0),
         ("P08", "Interior", 6, ["P04"], 0), ("P06", "Facade", 8, ["P05"], 0), ("P07", "Roof & terrace", 4, ["P04", "P05"], 0),
         ("P09b", "Electronics install & wiring", 6, ["P04", "P05"], 0), ("P10", "Final assembly + landscape", 8, ["P06", "P07", "P08", "P09b"], 0),
         ("P11", "Testing & QA", 4, ["P10"], 0)]
H_PER_DAY = 2.0
dur = {t[0]: (t[2] / H_PER_DAY if t[2] else t[4]) for t in TASKS}
es, ef = {}, {}
for tid, _, _, deps, _ in TASKS:
    es[tid] = max([ef[d] for d in deps], default=0); ef[tid] = es[tid] + dur[tid]
finish = max(ef.values())
crit, cur = [], max(ef, key=ef.get)                      # walk back along the binding predecessor
while cur:
    crit.append(cur); deps = next(t[3] for t in TASKS if t[0] == cur)
    cur = max(deps, key=lambda d: ef[d]) if deps else None
crit = crit[::-1]
hours_total = sum(t[2] for t in TASKS)
solo_days = hours_total / H_PER_DAY + 15                 # one builder: work is serial, plus 10 + 5 lead days

# ------------------------------------------------------------------ renderings
rdir = R("08_PRESENTATION", "Renderings"); os.makedirs(rdir, exist_ok=True)
GEO = {"BASE": (box(BX0, BY0, BX0 + BASE_W, BY0 + BASE_D, -18, 0), "#d9d4c7"), "PODIUM": (prism(FP, 0, PODIUM_TOP), "#c8a46e"),
       "TRANSFER": (box(TX0, TY0, TX1, TY1, PODIUM_TOP, LV["F6"]), "#555555"), "TOWER": (box(TX0, TY0, TX1, TY1, LV["F6"], LV["TOP"]), "#9fc3d6")}
VIEWS = [("01_birds_eye", 35, -125, None), ("02_front_east", 8, -95, None), ("03_rear_west", 8, 85, None), ("04_side_south", 8, -178, None),
         ("05_tower_closeup", 12, -110, (TX0 - 40, TX1 + 40, TY0 - 60, TY1 + 60, 100, 500))]
def render(name, elev, az, zoom, night=False):
    fig = plt.figure(figsize=(8, 6), facecolor="#0b1020" if night else "white"); ax = fig.add_axes([0, 0, 1, 1], projection="3d")
    ax.computed_zorder = False; ax.set_facecolor("#0b1020" if night else "white")
    for k, (t, c) in GEO.items():
        col = {"BASE": "#20242c", "PODIUM": "#3a2e1e", "TRANSFER": "#15161a", "TOWER": "#16233a"}[k] if night else c
        ax.add_collection3d(Poly3DCollection(t, facecolor=col, edgecolor=(0, 0, 0, 0.2), linewidths=0.2))
    if night:                                                # lit rooms: warm bands on the E/W faces, random per floor/row
        import random; random.seed(7)
        for i in range(6, 21):
            z0, z1 = LV[f"F{i}"] + 3, LV[f"F{i + 1}"] - 3 if i < 20 else LV["ROOF"] - 3
            for y in (TY0 - 0.3, TY1 + 0.3):
                for b in range(8):
                    if random.random() < 0.55:
                        x0 = TX0 + CORE + b * BAY + 2
                        ax.add_collection3d(Poly3DCollection([[(x0, y, z0), (x0 + BAY - 4, y, z0), (x0 + BAY - 4, y, z1), (x0, y, z1)]], facecolor="#ffc46b", edgecolor="none"))
        ax.add_collection3d(Poly3DCollection([[(0, -0.5, 2), (FP_L, -0.5, 2), (FP_L, -0.5, 12), (0, -0.5, 12)]], facecolor="#ffb04f", edgecolor="none", alpha=0.6))
    if zoom:
        ax.set_xlim(zoom[0], zoom[1]); ax.set_ylim(zoom[2], zoom[3]); ax.set_zlim(zoom[4], zoom[5])
        ax.set_box_aspect((zoom[1] - zoom[0], zoom[3] - zoom[2], zoom[5] - zoom[4]))
    else:
        ax.set_xlim(BX0, BX0 + BASE_W); ax.set_ylim(BY0, BY0 + BASE_D); ax.set_zlim(-18, 500); ax.set_box_aspect((BASE_W, BASE_D, 518))
    ax.view_init(elev, az); ax.set_axis_off()
    fig.text(0.02, 0.02, f"SARA 1:150 - {name.replace('_', ' ')} - LOD 100 massing render (not photoreal)", fontsize=7, color="w" if night else "k")
    fig.savefig(os.path.join(rdir, f"SARA_150_RENDER_{name}.png"), dpi=130, facecolor=fig.get_facecolor()); plt.close(fig)
for v in VIEWS: render(*v)
render("06_night_view", 18, -115, None, night=True)
pdf_png(R("03_STRUCTURAL", "Structural_Drawings.pdf"), 0, os.path.join(rdir, "SARA_150_RENDER_07_exploded_axonometric.png"))
pdf_png(R("03_STRUCTURAL", "Structural_Drawings.pdf"), 1, os.path.join(rdir, "SARA_150_RENDER_08_timber_floor_jig.png"))
pdf_png(R("06_ELECTRONICS", "Circuit_Diagram.pdf"), 0, os.path.join(rdir, "SARA_150_FIG_circuit_block.png"))
pdf_png(R("02_ARCHITECTURAL_DRAWINGS", "SARA_150_GA_SET.pdf"), 1, os.path.join(rdir, "SARA_150_FIG_site_plan.png"))
pdf_png(R("02_ARCHITECTURAL_DRAWINGS", "SARA_150_GA_SET.pdf"), 6, os.path.join(rdir, "SARA_150_FIG_sections.png"))

# gantt
fig, ax = plt.subplots(figsize=(10, 5))
for i, (tid, name, h, deps, lead) in enumerate(TASKS):
    ax.barh(i, dur[tid], left=es[tid], color="#c0392b" if tid in crit else ("#95a5a6" if lead else "#5d8aa8"))
    ax.text(ef[tid] + 0.5, i, f"{name} ({h} h)" if h else f"{name} ({lead} d)", va="center", fontsize=7)
ax.set_yticks(range(len(TASKS))); ax.set_yticklabels([t[0] for t in TASKS], fontsize=7); ax.invert_yaxis()
ax.set_xlabel(f"calendar days ({H_PER_DAY:.0f} work-h/day; red = critical path)"); ax.set_xlim(0, finish * 1.35)
ax.set_title(f"SARA 1:150 schedule - {hours_total} work-hours, critical path {finish:.0f} days (2 builders) / ~{solo_days:.0f} days (1 builder)", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(rdir, "SARA_150_FIG_gantt.png"), dpi=130); plt.close(fig)

# ------------------------------------------------------------------ construction manual + schedule + checklist
cdir = R("07_CONSTRUCTION"); os.makedirs(cdir, exist_ok=True)
body = [f"<h1>SARA KULTURHUS 1:150 - Construction Manual</h1><p class=small>Generated {DATE} by build_gate08.py from the project data. All sizes in MODEL mm (1:150). "
        f"Part IDs refer to 03_STRUCTURAL/Parts_List.csv; cut files in 04_CAD_MODELS/DXF/LASER; cut lists in 03_STRUCTURAL/Cut_Plan_Strips.csv.</p>",
        "<h2>Schedule</h2><img src='SARA_150_FIG_gantt.png' width=500>",
        table(["Task", "Name", "Work h", "Depends on", "Start day", "End day"], [[t[0], t[1], t[2] or f"{t[4]} d lead", ", ".join(t[3]) or "-", f"{es[t[0]]:.0f}", f"{ef[t[0]]:.0f}"] for t in TASKS]),
        f"<p>Total work: <b>{hours_total} h</b>. Critical path ({' -> '.join(crit)}): <b>{finish:.0f} days</b> with 2 builders; about <b>{solo_days:.0f} days</b> for one builder "
        f"at {H_PER_DAY:.0f} h/day (work is serial). Biggest delay risks: procurement of 1220 x 610 2 mm birch ply, laser-shop queue, tower verticality rework. "
        "Keep 20 % float: target completion ~" + f"{solo_days * 1.2:.0f} days for one builder.</p>"]
for ph in PH:
    body.append(f"<h2>Phase {ph['no']} - {ph['t']}</h2>")
    body.append(table(["Item", "Content"], [["1 Purpose", ph["goal"]], ["2 Materials", ph["mat"]], ["3 Tools", ph["tools"]], ["4 Part IDs", ph["ids"]],
                                            ["5 Part sizes (mm)", ph["sizes"]], ["6 Processing", ph["how"]], ["7 Assembly", ph["asm"]], ["8 Fixing", ph["fix"]],
                                            ["9 Est. hours", f"{ph['h']} h"], ["10 Quality check", ph["qc"]], ["11 Common mistakes", ph["err"]], ["12 Done when", ph["done"]]]))
    body.append("<h3>Operation sequence</h3><ol>" + "".join(f"<li>{s}</li>" for s in ph["steps"]) + "</ol>")
html_pdf(os.path.join(cdir, "Construction_Manual.pdf"), "\n".join(body), rdir)

QA = {
 "15.1 Architectural": ["Overall height 485.3 +/-1.0 mm (72.8 m)", "Footprint 808.4 x 393.8 +/-1.0 mm vs SARA_150_FOOTPRINT", "Tower 267 x 120 mm at the south end, cores N+S",
                        "Podium top +126.7 mm; F5 transfer band +126.7..+153.3", "Facade: 13 module floors visible, mullions on bays, black PV band F20", "Building placed on base per GA-001 (offset 195.8 / 203.1)"],
 "15.2 Structural": ["Tower verticality <= 0.5 mm on all 4 faces", "Base flatness <= 0.5 mm over the diagonal", "No loose column, post or wall (gentle push test)",
                     "Columns on engraved marks +/-0.3 mm", "Tower seats on 4 dowels without rocking", "Podium fixed by 6 x M3, removable"],
 "15.3 Electronics": ["Each of LED001-LED062 lights on its own zone only", "Zones L01-L08 independently ON/OFF (buttons + web UI)", "All 7 modes work; long-press = OFF",
                      "ALL ON current <= 2.6 A at 12 V", "No surface > 45 C after 30 min ALL ON", "No visible wire; all connectors labelled", "Tower unplugs at J8; ESP32 replaceable"],
 "15.4 Appearance": ["Timber surfaces sanded, no glue marks", "Concrete skim even, no cracks", "Acrylic clear, no fogging, film removed", "Joints <= 0.3 mm", "No dust/fingerprints"]}
qa_rows = [[sec, "[ &nbsp; ]", item, ""] for sec, items in QA.items() for item in items]
html_pdf(os.path.join(cdir, "Quality_Checklist.pdf"), f"<h1>Final Inspection Checklist</h1><p class=small>Tick each item; write the measured value. Tolerances from GATE07_Report.</p>"
         + table(["Section", "OK", "Check", "Measured / note"], qa_rows) + "<p>Inspector: ____________ &nbsp; Date: ____________</p>")
pdf_pages(R("03_STRUCTURAL", "Structural_Drawings.pdf"), os.path.join(cdir, "Assembly_Drawings.pdf"), [0, 1])

# ------------------------------------------------------------------ detail sheets DT-001..010
DT = [
 ("DT-001", "Timber column-beam joint", "Glulam post-and-beam, steel-plate connections (FAQ)", "D-COL on C-SLB marks", "column 3.0 x 3.0; slab 2.0", "chopper; laser marks", "basswood / birch ply", "PVA + CA tack, butt joint on engraved cross"),
 ("DT-002", "CLT wall panel", "Cross-laminated core and shear walls (FAQ)", "E-COR-*", "1.5 mm 3-ply; long wall 120 wide", "laser", "1.5 mm birch ply (plies read as CLT)", "PVA butt joints, square-checked"),
 ("DT-003", "Floor build-up", "CLT module floor / concrete slabs F5, F6, F19, F20, roof", "E-SLB / B-SLB / C-SLB", "2.0 mm (+0.3 mm cement skim on B-SLB)", "laser + skim", "birch ply + polymer cement", "Sits on posts/columns, PVA"),
 ("DT-004", "Glass curtain wall", "Unitised glazing, vertical/horizontal mullions", "F-GLZ-EW/NS", "1.0 mm; mullion 0.5 mm", "laser + film-only engraving", "cast acrylic + vinyl tape", "Canopy glue to slab edges (no CA)"),
 ("DT-005", "Roof build-up", "Concrete roof slab + PV (FAQ)", "B-SLB-ROOF, G-PAR, PV offcuts", "slab 2.0; parapet 10 high", "laser / hand", "ply + cement skim + styrene", "PVA"),
 ("DT-006", "Timber-concrete-steel transfer", "Steel trusses on glulam pillars at F5 (FAQ)", "E-TRS, D-PIL, B-SLB-F6", "truss depth 24.7; chords 1.5 sq; webs 1.0", "solder on paper jig", "brass", "Solder; CA to slab"),
 ("DT-007", "Hotel tower facade", "Glass + module bays 4.0 m (D)", "F-GLZ + E-PST", "bay 26.7; floor 20.7", "as DT-004", "acrylic, basswood", "as DT-004"),
 ("DT-008", "Entrance", "Ground-floor foyer (position not sourced)", "C-WAL panel opening (to cut when photos fix it)", "door 14 x 6.7", "knife", "ply", "PVA"),
 ("DT-009", "Cultural centre roof + terrace", "F4 north terrace, pine deck, glulam pergola (FAQ)", "BOM-07 lot", "deck strips 0.5 mm", "hand", "basswood", "PVA"),
 ("DT-010", "LED installation", "-", "L04 strip under slab N+1; E-PWL notch 9 x 1.2", "strip 8 wide, 25 mm cut units", "cut on copper marks", "12 V 2835 strip, 30 AWG", "strip adhesive + CA dot; wires to S core"),
]
gdir = R("02_ARCHITECTURAL_DRAWINGS")
html_pdf(os.path.join(gdir, "Details.pdf"), "<h1>Detail Schedule DT-001 - DT-010</h1><p class=small>Detail cards: real construction concept (source), model part, 1:150 size, processing, material, fixing. "
         "Graphic details are the sections SEC-003 and drawings ASM-001/002; drawn detail sheets are a listed limitation.</p>"
         + table(["ID", "Detail", "Original concept", "Model parts", "1:150 size (mm)", "Processing", "Material", "Fixing"], [list(d) for d in DT]))
ga = R("02_ARCHITECTURAL_DRAWINGS", "SARA_150_GA_SET.pdf")
pdf_pages(ga, os.path.join(gdir, "Site_Plan.pdf"), [1]); pdf_pages(ga, os.path.join(gdir, "Floor_Plans.pdf"), [2, 3])
pdf_pages(ga, os.path.join(gdir, "Elevations.pdf"), [4, 5]); pdf_pages(ga, os.path.join(gdir, "Sections.pdf"), [6, 7])
pdf_pages(R("06_ELECTRONICS", "Circuit_Diagram.pdf"), R("06_ELECTRONICS", "Wiring_Diagram.pdf"), [2])

# ------------------------------------------------------------------ workbooks required by PART 17
def csv_book(dst, sheets):
    wb = Workbook(); wb.remove(wb.active)
    for name, src in sheets:
        ws = wb.create_sheet(name)
        for r in csv.reader(open(src, encoding="utf-8")): ws.append(r)
    wb.save(dst)
csv_book(R("01_RESEARCH", "Reference_Database.xlsx"), [("Reference", R("01_RESEARCH", "Reference_Database.csv")), ("Dimensions", R("01_RESEARCH", "Dimension_Schedule.csv"))])
csv_book(R("03_STRUCTURAL", "Cutting_Schedule.xlsx"), [("Summary", R("03_STRUCTURAL", "Cutting_Schedule.csv")), ("Strips", R("03_STRUCTURAL", "Cut_Plan_Strips.csv")),
                                                       ("Sheet_parts", R("03_STRUCTURAL", "Cutting_Plan.csv")), ("Sheets", R("03_STRUCTURAL", "Sheet_Files.csv"))])
md = lambda f: md_html(open(R("01_RESEARCH", f), encoding="utf-8").read())
html_pdf(R("01_RESEARCH", "Source_List.pdf"), md("GATE01_Report.md"))
html_pdf(R("03_STRUCTURAL", "Structural_Analysis.pdf"), md("GATE04_Report.md"))

# ------------------------------------------------------------------ final report + presentation
import openpyxl
bud = {r[0]: r[1:4] for r in openpyxl.load_workbook(R("05_MATERIALS", "SARA_150_BOM.xlsx"))["Budget"].iter_rows(min_row=2, values_only=True) if r and r[0]}
tot = bud["PROJECT TOTAL TWD"]
pdir = R("08_PRESENTATION"); os.makedirs(pdir, exist_ok=True)
rep = [f"<h1>Sara Kulturhus 1:150 - Technical Report</h1><p class=small>{DATE}. Integrated from GATE 01-08; every number below is generated from the project files.</p>",
 "<h2>1 Project introduction</h2><p>A 1:150 physical model of Sara Kulturhus / The Wood Hotel (Skelleftea, White Arkitekter, 2021) with a real-material structure and a 10-zone programmable lighting system.</p>",
 "<img src='SARA_150_RENDER_01_birds_eye.png' width=420>",
 "<h2>2 Architectural background</h2><p>20 storeys, 72.8 m (CTBUH), one of the tallest timber buildings. A glulam/CLT cultural centre (F1-F4) carries a hotel of prefabricated CLT modules (F6-F18) between two CLT cores; steel transfer trusses at F5 and concrete slabs at F5/F6 (plant noise) and F19/F20/roof (wind sway) (official FAQ).</p>",
 f"<h2>3 Design analysis</h2><p>Footprint 121.3 x 59.1 m traced from OpenStreetMap (grade C); tower 40 x 18 m at the south end (grade C position / D size); floor-to-floor heights are D estimates closing exactly to 72.8 m.</p><img src='SARA_150_FIG_site_plan.png' width=420>",
 f"<h2>4 Structural system</h2><p>Model structure mirrors the real system types: {cols_n} glulam columns per podium storey, {pil_n} transfer pillars, 4 brass trusses, CLT cores split at F5 so the tower lifts off. {len(parts)} part IDs, {sum(qty.values())} pieces.</p><img src='SARA_150_RENDER_07_exploded_axonometric.png' width=420>",
 "<h2>5 Scale conversion</h2><p>Model = real / 150. Height 485.3 mm, footprint 808.4 x 393.8 mm, base 1200 x 800 mm. Members below workable size are enlarged and recorded (posts 3 x 3, CLT 1.5, glazing 1.0 mm).</p><img src='SARA_150_FIG_sections.png' width=420>",
 "<h2>6 Material selection</h2><p>Basswood, 3-ply birch (CLT look), birch ply with a real 0.3 mm polymer-cement skim for concrete, cast acrylic glazing, soldered brass for steel.</p>",
 "<h2>7 Fabrication process</h2><p>18 nested laser sheets with engraved assembly marks (slabs are their own jigs), 43 strip sticks, 11 construction phases.</p><img src='SARA_150_FIG_gantt.png' width=420>",
 "<h2>8 Electronics</h2><p>ESP32 (WROOM-32E), 12 low-side AO3400A channels, 12 V 2835 strips (2700/3000/4000 K), 5 kHz PWM, 7 modes, local Wi-Fi UI. Normal max 2.54 A on a 12 V 5 A supply (51 %). Firmware compiles clean on ESP32 core 4.0.0.</p><img src='SARA_150_FIG_circuit_block.png' width=420>",
 f"<h2>9 Budget (TWD, estimates)</h2>" + table(["", "Low", "Standard", "High"], [[k] + [f"{v:,.0f}" for v in vals] for k, vals in bud.items() if isinstance(vals[0], (int, float))]),
 "<h2>10 Final results</h2><p>Complete, internally consistent documentation set: drawings, parts, cut files, BOM, circuit, firmware, manual, checklist. The physical model itself has not been built yet; results of Phase 11 testing are to be added.</p><img src='SARA_150_RENDER_06_night_view.png' width=420>",
 "<h2>11 Limitations</h2><ul><li>No official drawings: footprint C, tower size and all levels D; podium interior, roof steps, terrace extent and entrance position unsourced.</li>"
 "<li>Module count 208 vs 205 published.</li><li>Prices unverified (grade E).</li><li>DXFs validated by script only; firmware compiled but not run on hardware.</li>"
 "<li>STEP export not produced (no CAD kernel); STL + DXF provided instead. Detail sheets are cards, not drawn details.</li><li>Renders are LOD 100 massing, not photoreal.</li></ul>",
 "<h2>12 Future improvements</h2><ul><li>Obtain bygglov drawings from Skelleftea kommun -> upgrade grades to A and rerun the generators.</li><li>Measure podium roof steps and facade bands from photos.</li>"
 "<li>Per-room addressable lighting (WS2812-class) for the hotel.</li><li>STEP export via CadQuery/FreeCAD from sara_geom.py.</li></ul>"]
html_pdf(os.path.join(pdir, "Final_Report.pdf"), "\n".join(rep), rdir)

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.33), Inches(7.5)
def slide(title, bullets, img=None):
    s = prs.slides.add_slide(prs.slide_layouts[5]); s.shapes.title.text = title
    s.shapes.title.text_frame.paragraphs[0].font.size = Pt(28)
    tb = s.shapes.add_textbox(Inches(0.5), Inches(1.4), Inches(5.6 if img else 12), Inches(5.5)).text_frame; tb.word_wrap = True
    for i, b in enumerate(bullets):
        p = tb.paragraphs[0] if i == 0 else tb.add_paragraph(); p.text = b; p.font.size = Pt(15)
    if img: s.shapes.add_picture(os.path.join(rdir, img), Inches(6.3), Inches(1.3), width=Inches(6.8))
slide("Sara Kulturhus 1:150", ["Architectural reconstruction + interactive physical model", "Skelleftea, White Arkitekter, 2021 - 20 storeys, 72.8 m", f"Integrated documentation, {DATE}"], "SARA_150_RENDER_01_birds_eye.png")
slide("The building", ["Glulam + CLT cultural centre F1-F4", "Hotel: prefab CLT modules F6-F18 between 2 CLT cores", "Steel transfer trusses F5; concrete slabs F5/F6, F19/F20/roof", "Sources graded A-D; no official drawings found"], "SARA_150_FIG_site_plan.png")
slide("Scale & dimensions", ["1:150: height 485.3 mm, footprint 808 x 394 mm", "Base 1200 x 800 mm with 40 mm electronics cavity", "Levels: D estimates closing to 72.8 m", "Members enlarged to workable sizes, recorded"], "SARA_150_FIG_sections.png")
slide("Structure", [f"{len(parts)} part IDs / {sum(qty.values())} pieces", "Real system types reproduced in real materials", "CLT cores split at F5: tower lifts off", "Slabs engraved as their own assembly jigs"], "SARA_150_RENDER_07_exploded_axonometric.png")
slide("Materials & budget", ["Basswood, 3-ply birch (CLT), birch ply + cement skim", "Cast acrylic glazing, soldered brass trusses", f"Budget TWD {tot[0]:,.0f} / {tot[1]:,.0f} / {tot[2]:,.0f} (low/std/high)", "Prices are estimates - verify before buying"], "SARA_150_RENDER_08_timber_floor_jig.png")
slide("Lighting system", ["ESP32 + 12 MOSFET channels, 10 zones", "2700 / 3000 / 4000 K by use", "7 modes, buttons + local Wi-Fi UI", "2.54 A max normal load, 51 % of PSU", "Firmware compiles clean (ESP32 core 4.0.0)"], "SARA_150_FIG_circuit_block.png")
slide("Night view", ["Hotel rooms lit per floor band", "Facade grazing light on the podium", "Thermal limit: < 45 C after 30 min"], "SARA_150_RENDER_06_night_view.png")
slide("Fabrication & schedule", ["18 laser sheets, 43 strip sticks", f"{hours_total} work-hours; critical path {finish:.0f} days (2 builders)", f"~{solo_days:.0f} days for one builder", "11 phases, each with QC and done-criteria"], "SARA_150_FIG_gantt.png")
slide("Limitations & next steps", ["Podium interior, roof steps, terrace: unsourced", "Module count 208 vs 205", "Get bygglov drawings -> grade A -> rerun generators", "Build, then run the Final Inspection Checklist"])
prs.save(os.path.join(pdir, "Presentation.pptx"))
print("phases", len(PH), "| hours", hours_total, "| critical", "->".join(crit), f"{finish:.0f} d | solo ~{solo_days:.0f} d | cleats", [tuple(round(c, 1) for c in to_base(p)) for p in CLEATS])
