"""GATE 07: fabrication files.

* Nests every sheet part from 03_STRUCTURAL/Parts_List.csv onto real stock sheets (shelf packing, fixed grain direction
  for wood: part length runs along the sheet's long side).
* Writes one laser DXF per stock sheet: 04_CAD_MODELS/DXF/LASER/SARA_150_<material>_S<nn>.dxf
  layers CUT (red, through-cut), MARK (blue, low-power engrave: column/post/wall positions, mullion guides), LABEL (part IDs).
* Writes 03_STRUCTURAL/Cutting_Plan.csv (part -> sheet, x, y), Cut_Plan_Strips.csv (stick-by-stick),
  Nesting_Summary.csv (sheets per material, read by build_gate05.py) and 07_CONSTRUCTION/Cutting_Layouts.pdf.
All coordinates in model mm. The slab drawings double as assembly jigs (posts, columns and walls are engraved).
"""
from sara_geom import *

GAP, MARGIN = 2.0, 5.0              # part spacing (covers ~0.15 mm kerf + heat), sheet edge margin
CLEAR = 0.15                        # clearance added to core openings in slabs
SHEET = {"MAT-PLY2": (1220, 610), "MAT-CLT1.5": (600, 300), "MAT-BASS1": (600, 100), "MAT-ACR1": (600, 300),
         "MAT-STY1-BLK": (364, 257), "MAT-STY1-GRY": (364, 257)}
NEST_AS = {"MAT-CONC2": "MAT-PLY2"}
NO_GRAIN = {"MAT-ACR1", "MAT-STY1-BLK", "MAT-STY1-GRY"}   # may be rotated 90 deg when nesting  # concrete-look slabs are cut from 2 mm ply, cement skim added after
METHOD = {"MAT-PLY2": "laser", "MAT-CLT1.5": "laser", "MAT-BASS1": "laser", "MAT-ACR1": "laser (cast acrylic only)",
          "MAT-STY1-BLK": "hand knife (do not laser polystyrene)", "MAT-STY1-GRY": "hand knife (do not laser polystyrene)"}

parts = list(csv.DictReader(open(P("03_STRUCTURAL", "Parts_List.csv"), encoding="utf-8")))
pos = defaultdict(list)
for r in csv.DictReader(open(P("03_STRUCTURAL", "Part_Positions.csv"), encoding="utf-8")):
    pos[r["part_id"]].append((float(r["x"]), float(r["y"])))

def rect(w, h, x=0.0, y=0.0):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]

def cross(x, y, s=1.5):
    return [[(x - s, y), (x + s, y)], [(x, y - s), (x, y + s)]]

def geometry(p):
    """Return (w, h, cut_loops, mark_polylines) in local part coordinates (origin = lower-left of bbox)."""
    pid, L, W = p["part_id"], float(p["L"]), float(p["W"])
    if pid.startswith("C-SLB"):                                   # podium slab: footprint + core openings + column marks
        cut = [FP] + [rect(CORE + 2 * CLEAR, TY1 - TY0 + 2 * CLEAR, x0 - CLEAR, TY0 - CLEAR) for x0 in (TX0, TX1 - CORE)]
        marks = [m for k in ("D-COL-F1", "D-PIL-F1") for (x, y) in pos[k] for m in cross(x, y)]
        if pid.endswith("F5"): marks.append(rect(TX1 - TX0, TY1 - TY0, TX0, TY0) + [(TX0, TY0)])   # concrete-finish zone
        return FP_L, FP_W, cut, marks
    if pid.startswith(("E-SLB", "B-SLB")):                       # tower slab = floor jig
        ox, oy = TX0 + CORE, TY0
        marks = [rect(POST, POST, x - ox - POST / 2, y - oy - POST / 2) + [(x - ox - POST / 2, y - oy - POST / 2)]
                 for x in TOWER_POST_X for y in TOWER_POST_Y]
        for yc in (ROW - 0.5, TY1 - TY0 - ROW + 0.5):           # corridor wall centre lines
            marks.append([(0, yc), (L, yc)])
        for k in range(1, 8):                                    # party wall centre lines
            x = TX0 + CORE + k * BAY - ox
            marks += [[(x, POST), (x, ROW - 1.0)], [(x, TY1 - TY0 - ROW + 1.0), (x, TY1 - TY0 - POST)]]
        return L, W, [rect(L, W)], marks
    if pid == "E-PWL":                                           # party wall with 1.2 mm LED-strip notch at facade end
        n0, n1, d = 1.5, 10.5, 1.2
        return L, W, [[(0, 0), (L, 0), (L, W), (n1, W), (n1, W - d), (n0, W - d), (n0, W), (0, W)]], []
    if pid.startswith("F-GLZ"):                                  # glazing: mullion / floor guides for the vinyl tape
        marks = [[(0, LV[f"F{i}"] - LV["F6"]), (L, LV[f"F{i}"] - LV["F6"])] for i in range(7, 20)]
        if pid.endswith("EW"):
            marks += [[(x, 0), (x, W)] for x in [CORE + k * BAY for k in range(9)]]
        return L, W, [rect(L, W)], marks
    return L, W, [rect(L, W)], []

# ---------------- expand instances per stock material ----------------
items = defaultdict(list)
for p in parts:
    mat = NEST_AS.get(p["material"], p["material"])
    if mat not in SHEET: continue
    w, h, cut, marks = geometry(p)
    W_, H_ = SHEET[mat]
    if mat in NO_GRAIN and (w > W_ - 2 * MARGIN or h > H_ - 2 * MARGIN):    # rotate 90 deg: (x, y) -> (y, w - x)
        rot = lambda pts, w=w: [(y, w - x) for x, y in pts]
        cut, marks, w, h = [rot(c) for c in cut], [rot(m) for m in marks], h, w
    for i in range(int(p["qty"])):
        items[mat].append(dict(id=p["part_id"] + (f"#{i + 1}" if int(p["qty"]) > 1 else ""), w=w, h=h, cut=cut, marks=marks))

def pack(its, W, H):
    """Shelf packing, items sorted by height. Returns list of sheets, each a list of (item, x, y)."""
    sheets = []
    for it in sorted(its, key=lambda t: (-t["h"], -t["w"])):
        if it["w"] > W - 2 * MARGIN or it["h"] > H - 2 * MARGIN:
            raise ValueError(f"{it['id']} {it['w']:.1f}x{it['h']:.1f} does not fit {W}x{H}")
        done = False
        for s in sheets:
            for sh in s["shelves"]:
                for col in sh["cols"]:                           # stack on top of shorter parts already in this shelf
                    if it["w"] <= col["w"] and col["used"] + it["h"] <= sh["h"]:
                        s["parts"].append((it, col["x"], sh["y"] + col["used"])); col["used"] += it["h"] + GAP; done = True; break
                if done: break
                if it["h"] <= sh["h"] and sh["x"] + it["w"] <= W - MARGIN:
                    s["parts"].append((it, sh["x"], sh["y"])); sh["cols"].append(dict(x=sh["x"], w=it["w"], used=it["h"] + GAP))
                    sh["x"] += it["w"] + GAP; done = True; break
            if done: break
            if s["top"] + it["h"] <= H - MARGIN:
                s["shelves"].append(dict(y=s["top"], h=it["h"], x=MARGIN + it["w"] + GAP, cols=[dict(x=MARGIN, w=it["w"], used=it["h"] + GAP)]))
                s["parts"].append((it, MARGIN, s["top"])); s["top"] += it["h"] + GAP; done = True; break
        if not done:
            sheets.append(dict(shelves=[dict(y=MARGIN, h=it["h"], x=MARGIN + it["w"] + GAP, cols=[dict(x=MARGIN, w=it["w"], used=it["h"] + GAP)])], parts=[(it, MARGIN, MARGIN)], top=MARGIN + it["h"] + GAP))
    return [s["parts"] for s in sheets]

# ---------------- DXF (R12) ----------------
def write_dxf(path, layers):
    out = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC",
           "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", str(len(layers))]
    for name, d in layers.items():
        out += ["0", "LAYER", "2", name, "70", "0", "62", str(d["color"]), "6", "CONTINUOUS"]
    out += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    for name, d in layers.items():
        for pts, closed in d["polys"]:
            out += ["0", "POLYLINE", "8", name, "66", "1", "10", "0", "20", "0", "30", "0", "70", "1" if closed else "0"]
            for x, y in pts: out += ["0", "VERTEX", "8", name, "10", f"{x:.3f}", "20", f"{y:.3f}", "30", "0"]
            out += ["0", "SEQEND", "8", name]
        for x, y, hgt, t in d["texts"]:
            out += ["0", "TEXT", "8", name, "10", f"{x:.3f}", "20", f"{y:.3f}", "30", "0", "40", f"{hgt:.2f}", "1", t]
    out += ["0", "ENDSEC", "0", "EOF"]
    open(path, "w", encoding="ascii").write("\n".join(out) + "\n")

def check_dxf(path, W, H):
    """Re-read our own DXF: balanced POLYLINE/SEQEND, every vertex inside the sheet. Returns entity counts."""
    tok = open(path, encoding="ascii").read().split("\n")
    pairs = list(zip(tok[0::2], tok[1::2]))
    n_poly = sum(1 for c, v in pairs if c == "0" and v == "POLYLINE"); n_seq = sum(1 for c, v in pairs if c == "0" and v == "SEQEND")
    assert n_poly == n_seq and pairs[-1] == ("0", "EOF"), path
    in_vertex = False
    for c, v in pairs:
        if c == "0": in_vertex = v == "VERTEX"
        elif in_vertex and c == "10": assert -0.01 <= float(v) <= W + 0.01, (path, v)
        elif in_vertex and c == "20": assert -0.01 <= float(v) <= H + 0.01, (path, v)
    return n_poly

laser_dir = P("04_CAD_MODELS", "DXF", "LASER"); os.makedirs(laser_dir, exist_ok=True)
for f in os.listdir(laser_dir):
    if f.endswith(".dxf"): os.remove(os.path.join(laser_dir, f))       # regenerate cleanly
plan, summary, layouts = [], [], []
for mat, its in items.items():
    W, H = SHEET[mat]
    sheets = pack(its, W, H)
    for n, placed in enumerate(sheets, 1):
        sid = f"{mat.replace('MAT-', '')}_S{n:02d}"
        lay = {"CUT": dict(color=1, polys=[], texts=[]), "MARK": dict(color=5, polys=[], texts=[]), "LABEL": dict(color=3, polys=[], texts=[])}
        lay["MARK"]["polys"].append((rect(W, H), True))                  # stock outline for alignment (do not cut)
        used = 0.0
        for it, x, y in placed:
            for loop in it["cut"]: lay["CUT"]["polys"].append(([(x + a, y + b) for a, b in loop], True))
            for m in it["marks"]: lay["MARK"]["polys"].append(([(x + a, y + b) for a, b in m], False))
            th = min(2.5, it["h"] * 0.25)
            if th >= 1.2: lay["LABEL"]["texts"].append((x + 1.0, y + 1.0, th, it["id"]))
            used += it["w"] * it["h"]
            plan.append(dict(part=it["id"], material=mat, sheet=sid, x=round(x, 2), y=round(y, 2), w=round(it["w"], 2), h=round(it["h"], 2), method=METHOD[mat]))
        path = os.path.join(laser_dir, f"SARA_150_{sid}.dxf"); write_dxf(path, lay)
        ents = check_dxf(path, W, H)
        yld = 100 * used / (W * H)
        summary.append(dict(sheet=sid, material=mat, stock=f"{W}x{H}", parts=len(placed), bbox_yield_pct=round(yld), polylines=ents, method=METHOD[mat], file=os.path.basename(path)))
        layouts.append((sid, mat, W, H, placed, yld))

with open(P("03_STRUCTURAL", "Cutting_Plan.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=plan[0].keys()); w.writeheader(); w.writerows(plan)
with open(P("03_STRUCTURAL", "Nesting_Summary.csv"), "w", encoding="utf-8", newline="") as f:
    rows = [dict(material=m, sheets=sum(1 for s in summary if s["material"] == m), stock=f"{SHEET[m][0]}x{SHEET[m][1]}",
                 parts=sum(s["parts"] for s in summary if s["material"] == m)) for m in SHEET if any(s["material"] == m for s in summary)]
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
with open(P("03_STRUCTURAL", "Sheet_Files.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=summary[0].keys()); w.writeheader(); w.writerows(summary)

# strip cut plan, stick by stick
strip_rows = []
for mat, stock in STOCK_LEN.items():
    pcs = [(float(p["L"]), p["part_id"]) for p in parts if p["material"] == mat for _ in range(int(p["qty"]))]
    bins = []
    for L, pid in sorted(pcs, reverse=True):
        for b in bins:
            if stock - sum(c for c, _ in b) - KERF * len(b) >= L + KERF: b.append((L, pid)); break
        else: bins.append([(L, pid)])
    for i, b in enumerate(bins, 1):
        groups = defaultdict(int)
        for L, pid in b: groups[(L, pid)] += 1
        strip_rows.append(dict(material=mat, stick=i, stock_mm=stock, cuts="; ".join(f"{q} x {L:.1f} ({pid})" for (L, pid), q in groups.items()),
                               used_mm=round(sum(c for c, _ in b) + KERF * len(b), 1), offcut_mm=round(stock - sum(c for c, _ in b) - KERF * len(b), 1)))
with open(P("03_STRUCTURAL", "Cut_Plan_Strips.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=strip_rows[0].keys()); w.writeheader(); w.writerows(strip_rows)

# preview PDF (one page per sheet, scaled to A3)
os.makedirs(P("07_CONSTRUCTION"), exist_ok=True)
with PdfPages(P("07_CONSTRUCTION", "Cutting_Layouts.pdf")) as pdf:
    for sid, mat, W, H, placed, yld in layouts:
        k = min(380 / W, 220 / H)
        fig, ax = page(pdf, f"CUT-{sid}", f"{mat} {W} x {H} mm - {len(placed)} parts, bbox yield {yld:.0f}%", f"{k:.3f} x model",
                       f"Method: {METHOD[mat]}. Red = cut, blue = engrave marks (posts/columns/walls/mullion guides). File: SARA_150_{sid}.dxf")
        v = View(ax, 20, 50, k)
        v.rect(0, 0, W, H, fill=False, ec="#1f5f8b", lw=0.6, ls="--")
        for it, x, y in placed:
            for loop in it["cut"]: v.poly([(x + a, y + b) for a, b in loop], fill=False, ec="#c00000", lw=0.5)
            for m in it["marks"]: v.line([(x + a, y + b) for a, b in m], color="#1f5f8b", lw=0.2)
            if it["h"] * k > 2.5: v.text(x + 1, y + 1, it["id"], fontsize=min(5, it["h"] * k * 0.8), color="#2a7a2a")
        pdf.savefig(fig); plt.close(fig)

for r in rows: print(r)
print(f"{len(summary)} DXF sheets, {len(plan)} sheet parts placed, {len(strip_rows)} sticks")
