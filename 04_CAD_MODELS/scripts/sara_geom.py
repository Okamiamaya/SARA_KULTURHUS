"""Shared geometry for all gate scripts (single source of dimensions).
Originally the GATE 03 generator header - Sara Kulturhus 1:150 massing (STL) + GA drawing set (PDF).

All geometry is in MODEL millimetres (1:150). Real metres = model mm x 0.15.
Inputs : 04_CAD_MODELS/DXF/SARA_150_FOOTPRINT.csv, SARA_150_SITE_CONTEXT.csv
Outputs: 04_CAD_MODELS/STL/*.stl, 02_ARCHITECTURAL_DRAWINGS/SARA_150_GA_SET.pdf
Run    : python build_gate03.py   (numpy, matplotlib)
Every number below comes from 01_RESEARCH/Dimension_Schedule.csv; change it there first.
"""
import csv, math, os
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon, Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
P = lambda *a: os.path.join(ROOT, *a)

# ---------------- adopted dimensions (model mm) ----------------
FP = [(float(r["x_mm"]), float(r["y_mm"])) for r in csv.DictReader(open(P("04_CAD_MODELS", "DXF", "SARA_150_FOOTPRINT.csv")))][:-1]
FP_L, FP_W = 808.4, 393.8                                   # D002/D003 (C)
F2F_REAL = [5.5, 4.5, 4.5, 4.5, 4.0] + [3.1] * 13 + [3.5, 4.5]  # F1..F20 floor-to-floor, m (D)
LV, z = {}, 0.0
for i, h in enumerate(F2F_REAL):
    LV[f"F{i+1}"] = z / 0.15; z += h
LV["ROOF"] = z / 0.15; LV["TOP"] = (z + 1.5) / 0.15          # 72.8 m -> 485.3 (B)
assert abs(LV["TOP"] - 485.33) < 0.05
PODIUM_TOP = LV["F5"]                                       # podium F1-F4 massing (LOD100, D)
TX0, TX1, TY0, TY1 = 7.0, 274.0, 65.0, 185.0                # tower 267 x 120 (D006, D), position from OSM hotel POI (C)
CORE = 26.7                                                 # CLT core N + S, 4.0 m (D)
BAY = (TX1 - TX0 - 2 * CORE) / 8                            # 8 modules per row -> 26.7 (4.0 m, D)
ROW = 54.0; CORR = TY1 - TY0 - 2 * ROW                      # 2 rows of 8.1 m modules + 1.8 m corridor (D)
SLAB, POST = 2.0, 3.0                                       # M01, M03 fabrication sizes
BASE_W, BASE_D, BASE_T = 1200.0, 800.0, 18.0               # D007
BX0, BY0 = -(BASE_W - FP_L) / 2, -(BASE_D - FP_W) / 2
NORTH = (109.5, 15.4)                                       # +X ~ bearing 008
CONCRETE = ["F5", "F6", "F19", "F20", "ROOF"]               # R010 (A)

# ---------------- geometry helpers ----------------
def area2(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))

def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

def triangulate(poly):
    """Ear clipping for a simple polygon; returns CCW triangles."""
    pts = list(poly) if area2(poly) > 0 else list(poly)[::-1]
    idx, out = list(range(len(pts))), []
    while len(idx) > 3:
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if cross(a, b, c) <= 1e-9:
                continue
            if any(cross(a, b, pts[j]) >= 0 and cross(b, c, pts[j]) >= 0 and cross(c, a, pts[j]) >= 0
                   for j in idx if j not in (i0, i1, i2)):
                continue
            out.append((a, b, c)); idx.pop(k); break
        else:  # only degenerate (collinear) vertices left: drop the flattest
            idx.pop(min(range(len(idx)), key=lambda k: abs(cross(pts[idx[k - 1]], pts[idx[k]], pts[idx[(k + 1) % len(idx)]]))))
    out.append(tuple(pts[i] for i in idx))
    return out

def prism(poly, z0, z1):
    pts = list(poly) if area2(poly) > 0 else list(poly)[::-1]
    tris = []
    for a, b, c in triangulate(pts):
        tris.append(((*a, z1), (*b, z1), (*c, z1)))
        tris.append(((*a, z0), (*c, z0), (*b, z0)))
    for i in range(len(pts)):
        p, q = pts[i], pts[(i + 1) % len(pts)]
        tris.append(((*p, z0), (*q, z0), (*q, z1)))
        tris.append(((*p, z0), (*q, z1), (*p, z1)))
    return tris

def box(x0, y0, x1, y1, z0, z1):
    return prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)

def write_stl(path, name, tris):
    with open(path, "w") as f:
        f.write(f"solid {name}\n")
        for a, b, c in tris:
            u = [b[i] - a[i] for i in range(3)]; v = [c[i] - a[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            L = math.sqrt(sum(x * x for x in n)) or 1.0
            f.write("facet normal %.6f %.6f %.6f\n outer loop\n" % tuple(x / L for x in n))
            for p in (a, b, c):
                f.write("  vertex %.3f %.3f %.3f\n" % p)
            f.write(" endloop\nendfacet\n")
        f.write(f"endsolid {name}\n")

def span(poly, axis, value):
    """Min/max of the polygon along the other axis on the line axis=value."""
    hits = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        if (a[axis] - value) * (b[axis] - value) <= 0 and a[axis] != b[axis]:
            t = (value - a[axis]) / (b[axis] - a[axis])
            hits.append(a[1 - axis] + t * (b[1 - axis] - a[1 - axis]))
    return min(hits), max(hits)


# ---------------- drawing helpers (paper mm on A3) ----------------
class View:
    def __init__(s, ax, ox, oy, k): s.ax, s.ox, s.oy, s.k = ax, ox, oy, k
    def T(s, x, y): return (s.ox + x * s.k, s.oy + y * s.k)
    def poly(s, pts, **kw): s.ax.add_patch(Polygon([s.T(*p) for p in pts], closed=True, **kw))
    def rect(s, x0, y0, x1, y1, **kw): s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], **kw)
    def line(s, pts, **kw): s.ax.plot(*zip(*[s.T(*p) for p in pts]), **kw)
    def text(s, x, y, t, **kw): s.ax.text(*s.T(x, y), t, **kw)
    def dim(s, p1, p2, off, label=None, fs=5):
        a, b = s.T(*p1), s.T(*p2); dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
        nx, ny = -dy / L * off, dx / L * off
        A, B = (a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny)
        for p, q in ((a, A), (b, B)):
            s.ax.plot([p[0], q[0] + nx * 0.15], [p[1], q[1] + ny * 0.15], lw=0.25, color="k")
        s.ax.annotate("", xy=B, xytext=A, arrowprops=dict(arrowstyle="<|-|>", lw=0.35, mutation_scale=4))
        m = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        lab = label or f"{m:.1f}  ({m * 0.15:.1f} m)"
        ang = math.degrees(math.atan2(dy, dx)); ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
        s.ax.text((A[0] + B[0]) / 2 + nx * 0.35, (A[1] + B[1]) / 2 + ny * 0.35, lab, fontsize=fs,
                  ha="center", va="center", rotation=ang, bbox=dict(fc="white", ec="none", pad=0.3))

def page(pdf, no, title, scale, note=""):
    fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4)); ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 420); ax.set_ylim(0, 297); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Rectangle((10, 10), 400, 277, fill=False, lw=0.8))
    ax.add_patch(Rectangle((262, 10), 148, 30, fill=False, lw=0.6))
    ax.text(265, 33, f"{no}   {title}", fontsize=9, weight="bold")
    ax.text(265, 27, f"SARA KULTURHUS - 1:150 PHYSICAL MODEL   |   drawing scale {scale} of real (on A3)", fontsize=5.5)
    ax.text(265, 22, "Dimensions: MODEL mm at 1:150   (real m in brackets = mm x 0.15)", fontsize=5.5)
    ax.text(265, 17, "Grades: height B (CTBUH) | footprint C (OSM) | levels, tower size, grid D (estimate)", fontsize=5.5)
    ax.text(265, 12.5, "NOT official drawings - derived reconstruction, 2026-12-10", fontsize=5.5, style="italic")
    if note: ax.text(14, 14, note, fontsize=5.5, va="bottom", wrap=True)
    return fig, ax

def north_arrow(ax, x, y):
    L = math.hypot(*NORTH); ux, uy = NORTH[0] / L, NORTH[1] / L
    ax.annotate("", xy=(x + ux * 12, y + uy * 12), xytext=(x, y), arrowprops=dict(arrowstyle="-|>", lw=0.8))
    ax.text(x + ux * 15, y + uy * 15, "N", fontsize=8, weight="bold", ha="center", va="center")

def scale_bar(ax, x, y, k, real_m=(0, 10, 20, 50)):
    for a, b in zip(real_m[:-1], real_m[1:]):
        ax.add_patch(Rectangle((x + a / 0.15 * k, y), (b - a) / 0.15 * k, 1.5, fc="k" if real_m.index(a) % 2 == 0 else "w", ec="k", lw=0.4))
    for m in real_m:
        ax.text(x + m / 0.15 * k, y + 2.5, f"{m} m", fontsize=4.5, ha="center")


# ---------------- stock lengths for strip materials (GATE 05 catalogue) ----------------
STOCK_LEN = {"MAT-BASS3x3": 600.0, "MAT-BRASS-SQ1.5": 305.0, "MAT-BRASS-R1": 305.0, "MAT-BRASS-R3": 305.0}
KERF = 0.5

def nest(lengths, stock, kerf=KERF):
    """First-fit decreasing; returns list of bins (each a list of cut lengths)."""
    bins = []
    for L in sorted(lengths, reverse=True):
        if L + kerf > stock: raise ValueError(f"part {L} longer than stock {stock}")
        for b in bins:
            if stock - sum(b) - kerf * len(b) >= L + kerf: b.append(L); break
        else: bins.append([L])
    return bins

def tower_plan(v, lw=0.6, ls="--"):
    v.rect(TX0, TY0, TX1, TY1, fill=False, lw=lw, ls=ls, ec="#1f5f8b")

def cores(v):
    for x0 in (TX0, TX1 - CORE):
        v.rect(x0, TY0, x0 + CORE, TY1, fc="#e8d3a6", ec="k", lw=0.5, hatch="////")


# ---------------- tower post grid (shared by GATE 04 parts and GATE 07 slab marks) ----------------
# End posts sit flush against the CLT core walls instead of straddling them.
TOWER_POST_X = [min(max(TX0 + CORE + k * BAY, TX0 + CORE + POST / 2), TX1 - CORE - POST / 2) for k in range(9)]
TOWER_POST_Y = [TY0 + POST / 2, TY1 - POST / 2]

# ---- podium glazed facade with timber fins: DEFINITIONS ONLY, not yet used by any generator (adoption unfinished, 2026-12-14) ----
# layers from the footprint line inward: timber slab-edge band 1.0 | fin 3.0 deep | acrylic 1.0 | slab edge
BND_T, FIN_D, GL_T, FIN_W, FIN_STEP = 1.0, 3.0, 1.0, 1.0, 13.33      # FIN_STEP 13.33 mm = 2.0 m
SLAB_INSET = BND_T + FIN_D + GL_T                                     # 5.0: podium slabs stop behind the glass
# (when adopted) STOCK_LEN["MAT-BASS1x3"] = 600.0   # 1 x 3 mm fin strip - NOT active: glazed podium not yet built into gates 04-08

def offset_poly(poly, d):
    """Inward (mitred) offset of a simple polygon; returned CCW, vertex i = start of edge i of FPC."""
    pts = list(poly) if area2(poly) > 0 else list(poly)[::-1]
    n, lines, out = len(pts), [], []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]; L = math.dist(a, b); e = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        lines.append(((a[0] - e[1] * d, a[1] + e[0] * d), e))
    for i in range(n):
        (p1, e1), (p2, e2) = lines[i - 1], lines[i]
        den = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(den) < 1e-6: out.append(p2); continue
        t = ((p2[0] - p1[0]) * e2[1] - (p2[1] - p1[1]) * e2[0]) / den
        out.append((p1[0] + e1[0] * t, p1[1] + e1[1] * t))
    return out

FPC = list(FP) if area2(FP) > 0 else list(FP)[::-1]                  # footprint, CCW: facade edge i = FPC[i] -> FPC[i+1]
FP_SLAB = offset_poly(FP, SLAB_INSET)                                 # podium slab outline (laser)
FP_GLASS = offset_poly(FP, BND_T + FIN_D + GL_T / 2)                  # glazing centre line
EDGES = [(FPC[i], FPC[(i + 1) % len(FPC)]) for i in range(len(FPC))]

def fin_positions(Ln):
    """Fin centres along a facade edge of length Ln: one at the start corner, then every ~FIN_STEP (end corner = next edge)."""
    n = max(1, round(Ln / FIN_STEP))
    return [min(max(k * Ln / n, FIN_W / 2), Ln - FIN_W / 2) for k in range(n)]

FIN_COUNT = sum(len(fin_positions(math.dist(a, b))) for a, b in EDGES)
