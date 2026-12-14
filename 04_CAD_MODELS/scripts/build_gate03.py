"""GATE 03: massing STL + GA drawing PDF. Dimensions come from sara_geom.py."""
from sara_geom import *

# ---------------- 3D massing ----------------
PARTS = {
    "BASE":     (box(BX0, BY0, BX0 + BASE_W, BY0 + BASE_D, -BASE_T, 0), "#cfc8bb"),
    "PODIUM":   (prism(FP, 0, PODIUM_TOP), "#c8a46e"),
    "TRANSFER": (box(TX0, TY0, TX1, TY1, PODIUM_TOP, LV["F6"]), "#555555"),
    "TOWER":    (box(TX0, TY0, TX1, TY1, LV["F6"], LV["TOP"]), "#9fc3d6"),
}
os.makedirs(P("04_CAD_MODELS", "STL"), exist_ok=True)
for k, (t, _) in PARTS.items():
    write_stl(P("04_CAD_MODELS", "STL", f"SARA_150_{k}.stl"), k, t)

# site context
ROADS, BLDGS = defaultdict(list), defaultdict(list)
for r in csv.DictReader(open(P("04_CAD_MODELS", "DXF", "SARA_150_SITE_CONTEXT.csv"), encoding="utf-8")):
    (ROADS if r["kind"] == "road" else BLDGS)[(r["way_id"], r["type"], r["name"])].append((float(r["x_mm"]), float(r["y_mm"])))
ROAD_W = {"secondary": 1.4, "residential": 1.0, "living_street": 0.8, "pedestrian": 0.8, "service": 0.5}

# ---------------- elevation / section painters ----------------
def elevation(v, h_of, pod, tow, long_face, label):
    """h_of maps model coordinate -> horizontal; pod/tow are (min,max) extents along that coordinate."""
    h0, h1 = sorted(map(h_of, pod)); t0, t1 = sorted(map(h_of, tow))
    v.line([(h0 - 15, 0), (h1 + 15, 0)], lw=1.2, color="k")
    v.rect(h0, 0, h1, PODIUM_TOP, fc="#c8a46e", ec="k", lw=0.6)
    for f in ("F2", "F3", "F4"):
        v.line([(h0, LV[f]), (h1, LV[f])], lw=0.25, ls=":", color="k")
    v.rect(t0, PODIUM_TOP, t1, LV["F6"], fc="#777777", ec="k", lw=0.5)
    v.rect(t0, LV["F6"], t1, LV["TOP"], fc="#d6e8f2", ec="k", lw=0.6)
    v.rect(t0, LV["F20"], t1, LV["ROOF"], fc="#222222", ec="k", lw=0.4)          # PV facade F20 (R012)
    for i in range(6, 20):
        v.line([(t0, LV[f"F{i}"]), (t1, LV[f"F{i}"])], lw=0.2, color="#1f5f8b")
    if long_face:
        for x in (t0 + CORE, t1 - CORE):
            v.line([(x, LV["F6"]), (x, LV["F20"])], lw=0.5, color="k")
        for i in range(1, 8):
            x = t0 + CORE + i * BAY
            v.line([(x, LV["F6"]), (x, LV["F20"])], lw=0.2, color="#1f5f8b")
    v.dim((h1 + 6, 0), (h1 + 6, LV["TOP"]), -6, f"{LV['TOP']:.1f}  (72.8 m)")
    v.dim((h0 - 4, 0), (h0 - 4, PODIUM_TOP), 6)
    v.dim((t0, LV["TOP"] + 4), (t1, LV["TOP"] + 4), 4)
    v.dim((h0, -10), (h1, -10), -4)
    for f in ("F1", "F5", "F6", "F19", "F20", "TOP"):
        v.text(t1 + 3, LV[f], f"{f} +{LV[f]:.1f}", fontsize=4.2, va="center", color="#1f5f8b")
    v.text(h0, LV["TOP"] + 14, label, fontsize=8, weight="bold")

def section(v, h_of, pod, tow, cut_tower_long, label, show_podium=True):
    h0, h1 = sorted(map(h_of, pod))
    v.line([(h0 - 15, 0), (h1 + 15, 0)], lw=1.2, color="k")
    v.rect(h0 - 10, -BASE_T, h1 + 10, 0, fc="#cfc8bb", ec="k", lw=0.4)      # base board
    if show_podium:
        v.rect(h0, 0, h0 + 1.5, PODIUM_TOP, fc="k"); v.rect(h1 - 1.5, 0, h1, PODIUM_TOP, fc="k")
        for f in ("F2", "F3", "F4", "F5"):
            v.rect(h0, LV[f] - SLAB, h1, LV[f], fc="#555555" if f in CONCRETE else "#c8a46e", ec="k", lw=0.2)
    if tow is None:
        return
    t0, t1 = sorted(map(h_of, tow))
    for i in range(6, 21):
        f = f"F{i}"
        v.rect(t0, LV[f] - SLAB, t1, LV[f], fc="#555555" if f in CONCRETE else "#c8a46e", ec="k", lw=0.2)
    v.rect(t0, LV["ROOF"] - SLAB, t1, LV["ROOF"], fc="#555555", ec="k", lw=0.2)
    v.rect(t0, LV["ROOF"], t1, LV["TOP"], fill=False, ec="k", lw=0.4)
    v.rect(t0, LV["F6"], t0 + 1.5, LV["ROOF"], fc="k"); v.rect(t1 - 1.5, LV["F6"], t1, LV["ROOF"], fc="k")
    zt0, zt1 = LV["F5"], LV["F6"] - SLAB                                      # steel transfer truss (R009)
    n = 10; pts = [(t0 + (t1 - t0) * i / n, zt0 if i % 2 == 0 else zt1) for i in range(n + 1)]
    v.line(pts, lw=0.6, color="#b03030"); v.line([(t0, zt0), (t1, zt0)], lw=0.6, color="#b03030"); v.line([(t0, zt1), (t1, zt1)], lw=0.6, color="#b03030")
    if cut_tower_long:                                                        # cores at both ends + module joints
        for a in (t0, t1 - CORE):
            v.rect(a, 0, a + CORE, LV["ROOF"], fill=False, ec="#8a6a2a", lw=0.5, hatch="////")
        for i in range(1, 8):
            x = t0 + CORE + i * BAY
            v.line([(x, LV["F6"]), (x, LV["F19"])], lw=0.3, color="#8a6a2a")
    else:                                                                     # two module rows + corridor
        for x in (t0 + ROW, t1 - ROW):
            v.line([(x, LV["F6"]), (x, LV["F19"])], lw=0.4, color="#8a6a2a")
    for f in ("F1", "F5", "F6", "F19", "F20", "ROOF", "TOP"):
        v.text(h1 + 4, LV[f], f"{f} +{LV[f]:.1f} ({LV[f] * 0.15:.1f} m)", fontsize=4.2, va="center")
    v.dim((h0 - 6, 0), (h0 - 6, LV["TOP"]), 6)
    v.text(h0, LV["TOP"] + 10, label, fontsize=8, weight="bold")

# ---------------- PDF ----------------
os.makedirs(P("02_ARCHITECTURAL_DRAWINGS"), exist_ok=True)
pdf_path = P("02_ARCHITECTURAL_DRAWINGS", "SARA_150_GA_SET.pdf")
with PdfPages(pdf_path) as pdf:
    # 0. axonometric massing
    fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
    ax3 = fig.add_axes([0.02, 0.1, 0.96, 0.85], projection="3d"); ax3.computed_zorder = False
    for k, (t, c) in PARTS.items():
        ax3.add_collection3d(Poly3DCollection(t, facecolor=c, edgecolor=(0, 0, 0, 0.15), linewidths=0.2))
    ax3.set_xlim(BX0, BX0 + BASE_W); ax3.set_ylim(BY0, BY0 + BASE_D); ax3.set_zlim(-BASE_T, 500)
    ax3.set_box_aspect((BASE_W, BASE_D, 518)); ax3.view_init(28, -125); ax3.set_axis_off()
    fig.text(0.03, 0.05, "AX-001  MASSING AXONOMETRIC (LOD 100)  -  base 1200 x 800, podium 808 x 394 x 126.7, "
             "tower 267 x 120 to +485.3 model mm. Viewed from SE.  Grey = F5 steel/concrete transfer.  Podium drawn as one volume: "
             "real stepped roofline not yet measured (Gate 03 open item).", fontsize=7)
    pdf.savefig(fig); plt.close(fig)

    # 1. GA-001/002 site + overall plan, 1:500
    fig, ax = page(pdf, "GA-001/002", "SITE PLAN + OVERALL BUILDING PLAN", "1:500",
                   "Roads/neighbours: OpenStreetMap (grade C). Base board = model window.")
    v = View(ax, 30 - BX0 * 0.3, 45 - BY0 * 0.3, 0.3)
    clip = Rectangle(v.T(BX0, BY0), BASE_W * 0.3, BASE_D * 0.3, transform=ax.transData)
    for (wid, typ, nm), pts in BLDGS.items():
        ax.add_patch(Polygon([v.T(*p) for p in pts], closed=True, fc="#eeeeee", ec="#999999", lw=0.3)).set_clip_path(clip)
    for (wid, typ, nm), pts in ROADS.items():
        ln, = ax.plot(*zip(*[v.T(*p) for p in pts]), lw=ROAD_W.get(typ, 0.4), color="#888888")
        ln.set_clip_path(clip)
    labelled = set()
    for (wid, typ, nm), pts in ROADS.items():
        mid = pts[len(pts) // 2]
        if nm and nm not in labelled and BX0 < mid[0] < BX0 + BASE_W and BY0 < mid[1] < BY0 + BASE_D:
            v.text(*mid, nm, fontsize=4.5, color="#555555"); labelled.add(nm)
    v.rect(BX0, BY0, BX0 + BASE_W, BY0 + BASE_D, fill=False, lw=0.8)
    v.poly(FP, fc="#c8a46e", ec="k", lw=0.8); tower_plan(v, 0.8, "-"); cores(v)
    v.text(TX0 + 20, (TY0 + TY1) / 2, "HOTEL TOWER\n(est. size, D)", fontsize=5)
    v.text(450, 250, "SARA KULTURHUS\npodium F1-F4", fontsize=6)
    v.dim((BX0, BY0), (BX0 + BASE_W, BY0), -5); v.dim((BX0, BY0), (BX0, BY0 + BASE_D), 5)
    v.dim((0, -12), (FP_L, -12), -4); v.dim((FP_L + 12, 0), (FP_L + 12, FP_W), -4)
    v.dim((TX0, TY1 + 8), (TX1, TY1 + 8), 3); v.dim((TX1 + 8, TY0), (TX1 + 8, TY1), -3)
    north_arrow(ax, 395, 260); scale_bar(ax, 300, 50, 0.3)
    pdf.savefig(fig); plt.close(fig)

    # 2. GA-003 ground floor + GA-006 roof, 1:500
    fig, ax = page(pdf, "GA-003 / GA-006", "GROUND FLOOR PLAN + ROOF PLAN", "1:500",
                   "Podium interior partitions, columns and doors: no published plan found - NOT drawn (brief rules 1-2). "
                   "Only verified elements shown.")
    v = View(ax, 25, 160, 0.3)
    v.poly(FP, fc="#f5ecd9", ec="k", lw=0.9); cores(v); tower_plan(v)
    v.text(TX0, TY0 - 14, "CLT cores S + N: lifts 4-7 / stairs to hotel (R011)", fontsize=4.5)
    v.text(380, 200, "GA-003  GROUND FLOOR F1  (+0.0)\nfoyer, theatres, library, galleries - layout pending source", fontsize=6)
    v.dim((0, -8), (FP_L, -8), -4)
    v = View(ax, 25, 40, 0.3)
    v.poly(FP, fc="#d9c3a0", ec="k", lw=0.9)
    v.rect(TX0, TY0, TX1, TY1, fc="#222222", ec="k")
    v.text(TX0 + 5, TY1 + 6, "Tower roof +475.3 (concrete slab, R010); F20 spa", fontsize=4.5)
    v.text(380, 200, f"GA-006  ROOF PLAN\npodium roof +{PODIUM_TOP:.1f} ({PODIUM_TOP * 0.15:.1f} m)\n"
                     "PV 120 kW on roofs (R016) - array layout pending photo check\nN terrace F4 (R014) - extent pending", fontsize=6)
    north_arrow(ax, 395, 260); scale_bar(ax, 300, 48, 0.3)
    pdf.savefig(fig); plt.close(fig)

    # 3. GA-005 hotel typical floor, 1:200
    fig, ax = page(pdf, "GA-005", "HOTEL TYPICAL FLOOR F6-F18", "1:200",
                   f"16 modules/floor x 13 floors = 208 vs 205 published (Archello, B): 3 positions differ - unresolved. "
                   f"Module {BAY:.1f} x {ROW:.1f} mm ({BAY * 0.15:.1f} x {ROW * 0.15:.1f} m) is an estimate (D).")
    k = 0.75; v = View(ax, 60 - TX0 * k, 90 - TY0 * k, k)
    cores(v)
    n = 1
    for y0 in (TY0, TY1 - ROW):
        for i in range(8):
            x0 = TX0 + CORE + i * BAY
            v.rect(x0, y0, x0 + BAY, y0 + ROW, fc="#f3e6cc", ec="k", lw=0.5)
            v.text(x0 + BAY / 2, y0 + ROW / 2, f"M{n:02d}", fontsize=5, ha="center", va="center"); n += 1
            for cx, cy in ((x0, y0), (x0 + BAY, y0), (x0, y0 + ROW), (x0 + BAY, y0 + ROW)):
                cx = min(max(cx, x0 + POST / 2), x0 + BAY - POST / 2); cy = min(max(cy, y0 + POST / 2), y0 + ROW - POST / 2)
                v.rect(cx - POST / 2, cy - POST / 2, cx + POST / 2, cy + POST / 2, fc="#8a6a2a", ec="none")
    v.text((TX0 + TX1) / 2, TY0 + ROW + CORR / 2, "CORRIDOR", fontsize=5, ha="center", va="center")
    v.text(TX0 + CORE / 2, (TY0 + TY1) / 2, "CLT\nCORE S", fontsize=5, ha="center", va="center")
    v.text(TX1 - CORE / 2, (TY0 + TY1) / 2, "CLT\nCORE N", fontsize=5, ha="center", va="center")
    v.dim((TX0, TY0 - 6), (TX1, TY0 - 6), -6)
    v.dim((TX0, TY0 - 2), (TX0 + CORE, TY0 - 2), -3)
    v.dim((TX0 + CORE, TY0 - 2), (TX0 + CORE + BAY, TY0 - 2), -3)
    v.dim((TX1 + 6, TY0), (TX1 + 6, TY1), -8)
    v.dim((TX1 + 2, TY0), (TX1 + 2, TY0 + ROW), -3); v.dim((TX1 + 2, TY0 + ROW), (TX1 + 2, TY0 + ROW + CORR), -3)
    ax.text(60, 230, "Glulam corner posts in every module (R005/R007): model 3.0 x 3.0 mm basswood (M03).\n"
                     "Module floor = 2.0 mm (M01). Loads go through module roofs to CLT cores N + S (FAQ).", fontsize=6)
    north_arrow(ax, 395, 260); scale_bar(ax, 60, 50, k, (0, 5, 10, 20))
    pdf.savefig(fig); plt.close(fig)

    # 4-5. elevations, 1:500
    X, Y = (0.0, FP_L), (0.0, FP_W)
    for pair in ((("EL-003", "EAST ELEVATION", lambda x: x, X, (TX0, TX1), True), ("EL-001", "NORTH ELEVATION", lambda y: y, Y, (TY0, TY1), False)),
                 (("EL-004", "WEST ELEVATION", lambda x: FP_L - x, X, (TX0, TX1), True), ("EL-002", "SOUTH ELEVATION", lambda y: FP_W - y, Y, (TY0, TY1), False))):
        fig, ax = page(pdf, " / ".join(p[0] for p in pair), " + ".join(p[1] for p in pair), "1:600",
                       "Tower glazing: curtain wall with module-bay mullions (D). Black band = F20 PV facade (R012). "
                       "Podium cladding pattern and stepped heights pending photo measurement.")
        ox = 25
        for no, nm, h, ext, tw, longf in pair:
            v = View(ax, ox + 10, 75, 0.25)
            elevation(v, h, ext, tw, longf, f"{no}  {nm}")
            ox += (ext[1] - ext[0]) * 0.25 + 50
        pdf.savefig(fig); plt.close(fig)

    # 6. sections 001 / 002, 1:500
    fig, ax = page(pdf, "SEC-001 / SEC-002", "LONGITUDINAL + TRANSVERSE SECTIONS", "1:600",
                   "Dark grey = concrete slabs F5, F6, F19, F20, roof (R010, A). Red = steel transfer truss F5 (R009, A). "
                   "Hatched = CLT cores. Tan = timber slabs. Levels are D estimates.")
    yc = (TY0 + TY1) / 2; xc = (TX0 + TX1) / 2
    section(View(ax, 30, 75, 0.25), lambda x: x, span(FP, 1, yc), (TX0, TX1), True, f"SEC-001  cut at y = {yc:.0f} (tower centreline)")
    section(View(ax, 285 - span(FP, 0, xc)[0] * 0.25, 75, 0.25), lambda y: y, span(FP, 0, xc), (TY0, TY1), False, f"SEC-002  cut at x = {xc:.0f}")
    pdf.savefig(fig); plt.close(fig)

    # 7. SEC-003 tower structure 1:300 + SEC-004 podium 1:500
    fig, ax = page(pdf, "SEC-003 / SEC-004", "TOWER STRUCTURAL SECTION + CULTURAL CENTRE SECTION", "1:300 / 1:500")
    v = View(ax, 40 - TY0 * 0.5, 30, 0.5)
    section(v, lambda y: y, (TY0, TY1), (TY0, TY1), False, "SEC-003  tower, transverse  (1:300)", show_podium=True)
    notes = [("ROOF", "Roof: concrete slab (wind mass) + PV"), ("F20", "F20 spa: concrete slab, PV facade"),
             ("F19", "F19: concrete slab (wind mass)"), ("F12", "F6-F18: 13 levels prefab CLT modules\n3.1 m (D) = 20.7 mm; glulam corner posts 3x3"),
             ("F6", "F6: concrete slab (plant noise)"), ("F5", "F5: steel trusses on glulam posts\n+ concrete slab (transfer)"),
             ("F3", "F1-F4: glulam post-and-beam,\nCLT cores + shear walls")]
    for lv, t in notes:
        a = v.T(TY1, LV[lv] - 4); ax.annotate(t, xy=a, xytext=(a[0] + 55, a[1]), fontsize=5, va="center",
                                               arrowprops=dict(arrowstyle="-", lw=0.3))
    xs = 600.0
    section(View(ax, 230 - span(FP, 0, xs)[0] * 0.3, 75, 0.3), lambda y: y, span(FP, 0, xs), None, False,
            f"SEC-004  cultural centre, cut at x = {xs:.0f}  (1:500)")
    ax.text(230, 120, "Podium interior (stages, galleries, library) not\nyet sourced - only slabs and envelope shown.", fontsize=5.5)
    pdf.savefig(fig); plt.close(fig)

print("STL:", ", ".join(f"SARA_150_{k}.stl ({len(t)} tris)" for k, (t, _) in PARTS.items()))
print("PDF:", pdf_path)
print("Levels (model mm):", {k: round(v, 1) for k, v in LV.items() if k in ("F2", "F5", "F6", "F19", "F20", "ROOF", "TOP")})
