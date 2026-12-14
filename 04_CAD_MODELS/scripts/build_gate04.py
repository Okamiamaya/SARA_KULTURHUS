"""GATE 04: structural part breakdown (LOD 200/300) for the 1:150 model.

Outputs (model mm):
  03_STRUCTURAL/Parts_List.csv        every part: ID, module, material code, L x W x T, qty, position, group, install step
  03_STRUCTURAL/Part_Positions.csv    x,y,z of every repeated stick part (columns, pillars, posts), for jigs/CAD
  03_STRUCTURAL/Cutting_Schedule.csv  strip parts nested into stock; sheet parts summed by area
  03_STRUCTURAL/Structural_Drawings.pdf  exploded axonometric + tower typical-floor assembly
Material codes (MAT-*) are placeholders resolved to products in GATE 05.
"""
from sara_geom import *

OUT = P("03_STRUCTURAL"); os.makedirs(OUT, exist_ok=True)
COL_GRID = 2 * BAY                             # podium column grid 53.4 mm = 8.0 m (D) - aligned with tower bays
H = lambda a, b: round(LV[b] - LV[a] - SLAB, 2)   # clear storey height under the upper slab

parts, positions = [], []
def add(pid, comp, mod, mat, L, W, T, qty, pos, grp, step, note=""):
    parts.append(dict(part_id=pid, component=comp, module=mod, material=mat, L=round(L, 2), W=round(W, 2), T=T,
                      qty=qty, position=pos, assembly_group=grp, install_step=step, note=note))

# ---- A  base (foundation system) ----
add("A-001", "Base top plate", "A", "MAT-MDF18", BASE_W, BASE_D, 18, 1, "z -18..0", "A Base", 1)
add("A-002", "Base frame long rail", "A", "MAT-PINE18x40", BASE_W, 40, 18, 2, "under A-001, long edges", "A Base", 1, "frame = 40 mm electronics cavity (GATE 10)")
add("A-003", "Base frame cross rail", "A", "MAT-PINE18x40", BASE_D - 36, 40, 18, 3, "ends + middle", "A Base", 1)
add("A-004", "M3 threaded insert + M3x30 screw", "A", "MAT-M3", 0, 0, 0, 6, "through A-001 into podium wall cleats", "A Base", 9, "podium removable from base")
add("A-005", "Podium fixing cleat (ripped from pine offcut)", "A", "MAT-PINE18x40", 20, 12, 12, 6, "inside podium at 6 corners, see Construction Manual Phase 03", "A Base", 8, "takes the A-004 threaded insert")

# ---- podium: slabs, walls, columns ----
fp_area = abs(area2(FP)) / 2; core_hole = 2 * CORE * (TY1 - TY0)
for f, step in (("F2", 4), ("F3", 5), ("F4", 6), ("F5", 7)):
    add(f"C-SLB-{f}", f"Podium slab {f} (footprint polygon, 2 core openings)", "C", "MAT-PLY2", FP_L, FP_W, SLAB, 1,
        f"top at z {LV[f]:.1f}", "C Podium", step,
        f"net area {(fp_area - core_hole) / 100:.0f} cm2; laser-cut from SARA_150_FOOTPRINT.dxf" + ("; tower zone gets concrete finish (R010)" if f == "F5" else ""))
for i in range(len(FP)):
    a, b = FP[i], FP[(i + 1) % len(FP)]
    add(f"C-WAL-{i + 1:02d}", "Podium perimeter wall panel", "C", "MAT-PLY2", math.dist(a, b), PODIUM_TOP - SLAB, 2.0, 1,
        f"edge v{i}-v{(i + 1) % len(FP)}", "C Podium", 8, "facade cladding added in GATE 06")

def inside(pt, poly, clear):
    x, y = pt; c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
        L = math.dist((x1, y1), (x2, y2)); t = max(0, min(1, ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / L ** 2))
        if math.dist((x, y), (x1 + t * (x2 - x1), y1 + t * (y2 - y1))) < clear: return False
    return c

storeys = [("F1", "F2"), ("F2", "F3"), ("F3", "F4"), ("F4", "F5")]
grid = [(TX0 + i * COL_GRID, TY0 + j * COL_GRID) for i in range(-1, 17) for j in range(-2, 7)]
cols = [p for p in grid if inside(p, FP, 8) and not (TX0 - 2 <= p[0] <= TX1 + 2 and TY0 - 2 <= p[1] <= TY1 + 2)]
pil_x = [TX0 + CORE + k * 2 * BAY for k in range(5)]
pil_y = [TY0 + POST / 2, TY0 + ROW, TY1 - ROW, TY1 - POST / 2]
pils = [(x, y) for x in pil_x for y in pil_y]
for n, (lo, hi) in enumerate(storeys):
    add(f"D-COL-{lo}", f"Podium glulam column {lo}-{hi}", "D", "MAT-BASS3x3", H(lo, hi), POST, POST, len(cols),
        "grid 53.4 mm, see Part_Positions.csv", "D Podium timber", 3 + n, "grid is D estimate; also carries model slabs")
    add(f"D-PIL-{lo}", f"Transfer glulam pillar {lo}-{hi} (under F5 trusses)", "D", "MAT-BASS3x3", H(lo, hi), POST, POST, len(pils),
        "under truss nodes, see Part_Positions.csv", "D Podium timber", 3 + n, "FAQ: trusses stand on glulam pillars")
    for tag, pts in (("COL", cols), ("PIL", pils)):
        positions += [dict(part_id=f"D-{tag}-{lo}", x=round(x, 1), y=round(y, 1), z=round(LV[lo], 1)) for x, y in pts]

# ---- CLT cores: lower (fixed in podium) + upper (part of removable tower) ----
for seg, z0, z1, grp, step in (("L", 0, PODIUM_TOP, "C Podium", 2), ("U", PODIUM_TOP, LV["ROOF"], "E Tower", 20)):
    for c in ("S", "N"):
        add(f"E-COR-{c}{seg}-1", f"CLT core {c} long wall ({'lower' if seg == 'L' else 'upper'})", "E", "MAT-CLT1.5", z1 - z0, TY1 - TY0, 1.5, 2,
            f"z {z0:.1f}..{z1:.1f}", grp, step, "hollow core = vertical wiring chase")
        add(f"E-COR-{c}{seg}-2", f"CLT core {c} end wall ({'lower' if seg == 'L' else 'upper'})", "E", "MAT-CLT1.5", z1 - z0, CORE - 3.0, 1.5, 2,
            f"z {z0:.1f}..{z1:.1f}", grp, step)
add("H-DWL-01", "Brass locating dowel tower->podium cores", "H", "MAT-BRASS-R3", 20, 3, 3, 4, "2 per core at F5", "H Connections", 30)

# ---- F5 steel transfer trusses ----
TD = LV["F6"] - SLAB - LV["F5"]; span_len = TX1 - TX0 - 2 * CORE; web_v = TD - 3.0
add("E-TRS-CH", "F5 transfer truss chord", "E", "MAT-BRASS-SQ1.5", span_len, 1.5, 1.5, 8, "4 trusses x 2 chords on module wall lines", "E Tower", 10, f"truss depth {TD:.1f}")
add("E-TRS-VT", "F5 transfer truss vertical", "E", "MAT-BRASS-R1", web_v, 1.0, 1.0, 4 * 9, "every bay node", "E Tower", 10)
add("E-TRS-DG", "F5 transfer truss diagonal", "E", "MAT-BRASS-R1", math.hypot(BAY, web_v), 1.0, 1.0, 4 * 8, "one per bay, alternating", "E Tower", 10, "solder; paint dark grey")

# ---- tower slabs, posts, walls ----
tower_levels = [f"F{i}" for i in range(6, 21)] + ["ROOF"]
for f in tower_levels:
    conc = f in CONCRETE
    add(("B" if conc else "E") + f"-SLB-{f}", f"Tower slab {f}" + (" (concrete)" if conc else " (CLT module floor)"), "B" if conc else "E",
        "MAT-CONC2" if conc else "MAT-PLY2", span_len, TY1 - TY0, SLAB, 1, f"top at z {LV[f]:.1f}, between cores", "E Tower", 11 + tower_levels.index(f) // 4)
post_x = TOWER_POST_X
post_y = TOWER_POST_Y
for f in tower_levels[:-1]:
    up = tower_levels[tower_levels.index(f) + 1]
    positions += [dict(part_id=f"E-PST-{f}", x=round(x, 1), y=round(y, 1), z=round(LV[f], 1)) for x in post_x for y in post_y]
storey_h = {}
for f in tower_levels[:-1]:
    up = tower_levels[tower_levels.index(f) + 1]; storey_h.setdefault(H(f, up), []).append(f)
for h, fl in storey_h.items():
    add(f"E-PST-{fl[0]}" + (f"..{fl[-1]}" if len(fl) > 1 else ""), "Tower glulam facade post", "E", "MAT-BASS3x3", h, POST, POST, 18 * len(fl),
        f"18 per floor on {', '.join(fl) if len(fl) < 4 else fl[0] + '-' + fl[-1]}", "E Tower", 12, "visible behind glass; carries model slabs")
mod_floors = [f"F{i}" for i in range(6, 19)]
hm = H("F6", "F7")
add("E-CWL", "Corridor wall (module back walls)", "E", "MAT-BASS1", span_len, hm, 1.0, 2 * len(mod_floors), "2 per module floor F6-F18", "E Tower", 12, "light barrier rooms/corridor")
add("E-PWL", "Module party wall", "E", "MAT-BASS1", ROW - 1.0 - POST, hm, 1.0, 14 * len(mod_floors), "7 per row, 2 rows, F6-F18", "E Tower", 12, "per-room light isolation (LED zones)")

# ---- facade / roof shells (structural carriers only; finish in GATE 06) ----
gl_h = LV["F20"] - LV["F6"]
add("F-GLZ-EW", "Tower curtain wall sheet E/W", "F", "MAT-ACR1", TX1 - TX0, gl_h, 1.0, 2, "F6..F20, long faces", "F Facade", 21)
add("F-GLZ-NS", "Tower curtain wall sheet N/S", "F", "MAT-ACR1", TY1 - TY0 + 2, gl_h, 1.0, 2, "F6..F20, end faces over cores", "F Facade", 21)
add("F-PV-EW", "F20 PV facade band E/W", "F", "MAT-STY1-BLK", TX1 - TX0, LV["ROOF"] - LV["F20"], 1.0, 2, "F20..ROOF", "F Facade", 21)
add("F-PV-NS", "F20 PV facade band N/S", "F", "MAT-STY1-BLK", TY1 - TY0 + 2, LV["ROOF"] - LV["F20"], 1.0, 2, "F20..ROOF", "F Facade", 21)
add("F-TRC-EW", "F5 plant/transfer cladding E/W", "F", "MAT-STY1-GRY", TX1 - TX0, TD + SLAB, 1.0, 2, "F5..F6", "F Facade", 21)
add("F-TRC-NS", "F5 plant/transfer cladding N/S", "F", "MAT-STY1-GRY", TY1 - TY0 + 2, TD + SLAB, 1.0, 2, "F5..F6", "F Facade", 21)
add("G-PAR-EW", "Tower roof parapet E/W", "G", "MAT-BASS1", TX1 - TX0, LV["TOP"] - LV["ROOF"], 1.0, 2, "ROOF..TOP", "G Roof", 22)
add("G-PAR-NS", "Tower roof parapet N/S", "G", "MAT-BASS1", TY1 - TY0 + 2, LV["TOP"] - LV["ROOF"], 1.0, 2, "ROOF..TOP", "G Roof", 22)

# ---- write parts + positions ----
with open(os.path.join(OUT, "Parts_List.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=parts[0].keys()); w.writeheader(); w.writerows(sorted(parts, key=lambda r: (r["install_step"], r["part_id"])))
with open(os.path.join(OUT, "Part_Positions.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["part_id", "x", "y", "z"]); w.writeheader(); w.writerows(positions)
ids = [p["part_id"] for p in parts]; assert len(ids) == len(set(ids)), "duplicate part IDs"
for p in parts:   # positions file must agree with quantities
    n = sum(1 for q in positions if q["part_id"] == p["part_id"] or (p["part_id"].startswith("E-PST-") and q["part_id"].startswith("E-PST-") and q["part_id"][6:] in p["position"]))
    if p["part_id"].startswith(("D-COL", "D-PIL")): assert n == p["qty"], p["part_id"]

# ---- cutting schedule ----
rows = []
strips = defaultdict(list)
for p in parts:
    if p["material"] in ("MAT-BASS3x3", "MAT-BRASS-SQ1.5", "MAT-BRASS-R1", "MAT-BRASS-R3"):
        strips[p["material"]] += [(p["L"], p["part_id"])] * p["qty"]
for mat, items in strips.items():
    STOCK = STOCK_LEN[mat]; bins = nest([L for L, _ in items], STOCK)
    total = sum(L for L, _ in items)
    rows.append(dict(material=mat, kind="strip", parts=len(items), net=f"{total:.0f} mm", stock=f"{STOCK:.0f} mm stick",
                     stock_qty=len(bins), yield_pct=f"{100 * total / (len(bins) * STOCK):.0f}", max_part=f"{max(L for L, _ in items):.1f} mm"))
sheets = defaultdict(lambda: [0.0, 0, 0.0, 0.0])
for p in parts:
    if p["material"] in strips or p["material"] in ("MAT-M3",) or p["material"].startswith("MAT-PINE"): continue
    a = p["L"] * p["W"] * p["qty"]
    if p["part_id"].startswith("C-SLB"): a = (fp_area - core_hole) * p["qty"]
    s = sheets[p["material"]]; s[0] += a; s[1] += p["qty"]; s[2] = max(s[2], max(p["L"], p["W"])); s[3] = max(s[3], min(p["L"], p["W"]))
for mat, (a, n, lmax, wmax) in sheets.items():
    rows.append(dict(material=mat, kind="sheet", parts=n, net=f"{a / 1e6:.3f} m2", stock="GATE 05",
                     stock_qty="", yield_pct="", max_part=f"{lmax:.0f} x {wmax:.0f} mm"))
pine = [p for p in parts if p["material"].startswith("MAT-PINE")]
rows.append(dict(material="MAT-PINE18x40", kind="strip", parts=sum(p["qty"] for p in pine), net=f"{sum(p['L'] * p['qty'] for p in pine):.0f} mm",
                 stock="GATE 05", stock_qty="", yield_pct="", max_part=f"{max(p['L'] for p in pine):.0f} mm"))
with open(os.path.join(OUT, "Cutting_Schedule.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)

# ---- drawings: exploded axonometric + typical floor assembly ----
def boxes(lst, c):
    return [(t, c) for b in lst for t in [box(*b)]]
EX = {"base": -120, "podium": 0, "tower": 110, "facade": 220}
layers = []
layers += [(box(BX0, BY0, BX0 + BASE_W, BY0 + BASE_D, -18 + EX["base"], EX["base"]), "#cfc8bb", "A  base plate + frame (cavity)")]
for f in ("F2", "F3", "F4", "F5"):
    layers.append((prism(FP, LV[f] - SLAB, LV[f]), "#c8a46e" if f != "F5" else "#b89a6a", ""))
layers.append((prism(FP, 0, 0.01), "#c8a46e", "C/D  podium: slabs F2-F5 on 53.4 mm column grid"))
for (x, y) in cols[::1]:
    layers.append((box(x - 1.5, y - 1.5, x + 1.5, y + 1.5, 0, LV["F5"] - SLAB), "#8a6a2a", ""))
for x0 in (TX0, TX1 - CORE):
    layers.append((box(x0, TY0, x0 + CORE, TY1, 0, PODIUM_TOP), "#e8d3a6", ""))
    layers.append((box(x0, TY0, x0 + CORE, TY1, PODIUM_TOP + EX["tower"], LV["ROOF"] + EX["tower"]), "#e8d3a6", ""))
layers.append((box(TX0 + CORE, TY0, TX1 - CORE, TY1, LV["F5"] + EX["tower"], LV["F6"] - SLAB + EX["tower"]), "#b03030", "E  F5 steel transfer trusses"))
for f in tower_levels:
    layers.append((box(TX0 + CORE, TY0, TX1 - CORE, TY1, LV[f] - SLAB + EX["tower"], LV[f] + EX["tower"]), "#555555" if f in CONCRETE else "#c8a46e", ""))
layers.append((box(TX0 - 20, TY0 - 60, TX1 + 20, TY0 - 59, LV["F6"] + EX["facade"], LV["F20"] + EX["facade"]), "#9fc3d6", "F  curtain-wall sheets (slide on last)"))

with PdfPages(os.path.join(OUT, "Structural_Drawings.pdf")) as pdf:
    fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
    ax3 = fig.add_axes([0.0, 0.08, 0.75, 0.9], projection="3d"); ax3.computed_zorder = False
    for t, c, lab in layers:
        ax3.add_collection3d(Poly3DCollection(t, facecolor=c, edgecolor=(0, 0, 0, 0.25), linewidths=0.2))
    ax3.set_xlim(BX0, BX0 + BASE_W); ax3.set_ylim(BY0 - 100, BY0 + BASE_D); ax3.set_zlim(-140, 720)
    ax3.set_box_aspect((BASE_W, BASE_D + 100, 860)); ax3.view_init(22, -120); ax3.set_axis_off()
    leg = [l for _, _, l in layers if l]
    fig.text(0.74, 0.80, "ASM-001  EXPLODED STRUCTURAL ASSEMBLY", fontsize=10, weight="bold")
    seq = ["1  A base frame + plate", "2  C lower CLT cores (z 0-126.7)", "3-6  D columns + transfer pillars per storey, then slab",
           "7  C-SLB-F5 podium roof (concrete finish under tower)", "8  C perimeter wall panels", "9  A M3 screws: podium <-> base",
           "-- tower sub-assembly built separately on jig --", "10  E F5 brass trusses (4)", "11  B-SLB-F6 concrete slab on trusses",
           "12  E posts + corridor/party walls + slab, floor by floor F6..F20", "20  E upper CLT cores glued to slab ends",
           "21  F glazing / PV band / transfer cladding", "22  G parapet", "30  H dowels: tower drops onto lower cores (removable)"]
    for i, t in enumerate(seq):
        fig.text(0.74, 0.76 - i * 0.025, t, fontsize=6.5)
    fig.text(0.74, 0.36, "Exploded offsets (model mm): base -120, tower +110, facade +220.\nColours: tan timber, dark grey concrete (R010),\nred steel (R009), hatched-buff CLT cores, blue glass.", fontsize=6.5)
    fig.text(0.02, 0.04, f"Parts: {len(parts)} part IDs, {sum(p['qty'] for p in parts)} pieces. Podium columns {len(cols)} per storey (grid D). "
             "Units: model mm 1:150. NOT official structure - model structure mirrors real system types from FAQ (A).", fontsize=7)
    pdf.savefig(fig); plt.close(fig)

    fig, ax = page(pdf, "ASM-002", "TOWER TYPICAL FLOOR ASSEMBLY (F6-F18)", "1:150 = MODEL 1:1",
                   "Model at full size: print at 100% on A3 and use as assembly jig. Posts 3x3, walls 1.0, slab 2.0 mm.")
    v = View(ax, 40 - (TX0 + CORE) * 1.0, 120 - TY0, 1.0)
    v.rect(TX0 + CORE, TY0, TX1 - CORE, TY1, fc="#f3e6cc", ec="k", lw=0.6)
    for y0 in (TY0 + ROW - 1.0, TY1 - ROW):
        v.rect(TX0 + CORE, y0, TX1 - CORE, y0 + 1.0, fc="#8a6a2a", ec="none")
    for x in post_x[1:-1]:
        for y0 in (TY0 + POST, TY1 - ROW + 1.0):
            v.rect(x - 0.5, y0, x + 0.5, y0 + ROW - 1.0 - POST, fc="#8a6a2a", ec="none")
    for x in post_x:
        for y in post_y:
            v.rect(x - 1.5, y - 1.5, x + 1.5, y + 1.5, fc="k", ec="none")
    v.dim((TX0 + CORE, TY0 - 6), (TX1 - CORE, TY0 - 6), -5, f"E-SLB {span_len:.1f}")
    v.dim((TX0 + CORE, TY0 - 2), (TX0 + CORE + BAY, TY0 - 2), -3)
    v.dim((TX1 - CORE + 6, TY0), (TX1 - CORE + 6, TY1), -6)
    v.dim((TX1 - CORE + 2, TY0 + POST), (TX1 - CORE + 2, TY0 + ROW - 1.0), -3, f"E-PWL {ROW - 1 - POST:.1f}")
    ax.text(40, 265, "Black = E-PST posts 3x3 (18/floor)   Brown lines = E-CWL corridor walls (2) + E-PWL party walls (14)   Tan = slab", fontsize=6.5)
    pdf.savefig(fig); plt.close(fig)

print(f"{len(parts)} part IDs, {sum(p['qty'] for p in parts)} pieces; podium columns/storey {len(cols)}, pillars {len(pils)}")
for r in rows: print(r)
