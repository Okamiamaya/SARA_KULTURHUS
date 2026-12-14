"""Part-level 3D model -> GLB (glTF 2.0 binary), in METRES at model size (1 m in Blender = 1000 model mm),
so Blender imports it at the right size without a scale setting.
Built from sara_geom + 03_STRUCTURAL/Parts_List.csv + Part_Positions.csv, so it matches the physical parts.
Outputs (04_CAD_MODELS/3D/):
  SARA_150_DETAILED.glb                 as designed: podium perimeter walls are opaque 2 mm ply (C-WAL)
  SARA_150_DETAILED_GLAZED_PODIUM.glb   option (grade D, not yet in Parts_List): glazed podium with vertical timber fins
"""
import json, struct
from sara_geom import *

OUT = P("04_CAD_MODELS", "3D"); os.makedirs(OUT, exist_ok=True)
parts = {r["part_id"]: r for r in csv.DictReader(open(P("03_STRUCTURAL", "Parts_List.csv"), encoding="utf-8"))}
pos = list(csv.DictReader(open(P("03_STRUCTURAL", "Part_Positions.csv"), encoding="utf-8")))
L = lambda pid: float(parts[pid]["L"])

# ------------------------------------------------------------------ geometry helpers (model mm, z up)
def hexa(c):
    """8 corners (bottom 4 then top 4, same order) -> 12 outward triangles (convex solids only)."""
    f = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ctr = [sum(p[i] for p in c) / 8 for i in range(3)]; out = []
    for q in f:
        for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
            a, b, d = (c[i] for i in t)
            u = [b[i] - a[i] for i in range(3)]; v = [d[i] - a[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            m = [(a[i] + b[i] + d[i]) / 3 - ctr[i] for i in range(3)]
            out.append((a, b, d) if sum(n[i] * m[i] for i in range(3)) >= 0 else (a, d, b))
    return out

def bx(x0, y0, x1, y1, z0, z1):
    return hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])

def beam(a, b, w):
    """Square bar w x w from point a to point b."""
    d = [b[i] - a[i] for i in range(3)]; n = math.sqrt(sum(x * x for x in d)); d = [x / n for x in d]
    ref = (0, 0, 1) if abs(d[2]) < 0.9 else (0, 1, 0)
    u = (d[1] * ref[2] - d[2] * ref[1], d[2] * ref[0] - d[0] * ref[2], d[0] * ref[1] - d[1] * ref[0])
    un = math.sqrt(sum(x * x for x in u)); u = [x / un * w / 2 for x in u]
    v = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
    vn = math.sqrt(sum(x * x for x in v)); v = [x / vn * w / 2 for x in v]
    ring = lambda p: [tuple(p[i] + s * u[i] + t * v[i] for i in range(3)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return hexa(ring(a) + ring(b))

def edge_panel(a, b, t0, t1, z0, z1, s0=0.0, s1=None):
    """Panel along footprint edge a->b, from inset t0 to t1 (mm inward), along-edge s0..s1, z0..z1."""
    dx, dy = b[0] - a[0], b[1] - a[1]; Ln = math.hypot(dx, dy); e = (dx / Ln, dy / Ln)
    inw = (-e[1], e[0]) if area2(FP) > 0 else (e[1], -e[0])          # inward normal
    s1 = Ln if s1 is None else s1
    p = lambda s, t: (a[0] + e[0] * s + inw[0] * t, a[1] + e[1] * s + inw[1] * t)
    q = [p(s0, t0), p(s1, t0), p(s1, t1), p(s0, t1)]
    return hexa([(*xy, z0) for xy in q] + [(*xy, z1) for xy in q])

# ------------------------------------------------------------------ materials: name -> (rgba, metallic, roughness)
MAT = {"MDF base": ((0.85, 0.83, 0.78, 1), 0, 0.9), "Glulam (basswood)": ((0.86, 0.69, 0.47, 1), 0, 0.7),
       "CLT (birch ply)": ((0.80, 0.63, 0.41, 1), 0, 0.7), "Floor ply": ((0.84, 0.74, 0.56, 1), 0, 0.8),
       "Concrete skim": ((0.62, 0.62, 0.60, 1), 0, 0.9), "Painted white walls": ((0.92, 0.91, 0.88, 1), 0, 0.8),
       "Glass (acrylic)": ((0.70, 0.85, 0.95, 0.16), 0, 0.05), "Mullion (dark vinyl)": ((0.12, 0.12, 0.13, 1), 0, 0.5),
       "PV (black styrene)": ((0.04, 0.05, 0.07, 1), 0.2, 0.3), "Transfer cladding (grey)": ((0.33, 0.34, 0.35, 1), 0, 0.6),
       "Brass truss": ((0.78, 0.60, 0.25, 1), 1, 0.35)}
G = {}                                                    # (collection, object) -> [material, tris]
def add(coll, obj, mat, tris): G.setdefault((coll, obj), [mat, []])[1].extend(tris)

# ------------------------------------------------------------------ BASE
add("BASE", "Base plate A-001", "MDF base", bx(BX0, BY0, BX0 + BASE_W, BY0 + BASE_D, -BASE_T, 0))

# ------------------------------------------------------------------ PODIUM frame
for r in pos:
    pid, x, y, z = r["part_id"], float(r["x"]), float(r["y"]), float(r["z"])
    h = POST / 2
    if pid.startswith("D-COL"): add("PODIUM", "Glulam columns D-COL", "Glulam (basswood)", bx(x - h, y - h, x + h, y + h, z, z + L(pid)))
    elif pid.startswith("D-PIL"): add("PODIUM", "Transfer pillars D-PIL", "Glulam (basswood)", bx(x - h, y - h, x + h, y + h, z, z + L(pid)))
    elif pid.startswith("E-PST"):
        f = pid[6:]; pl = L("E-PST-F6..F18") if f not in ("F19", "F20") else L(pid)
        add("TOWER", "Glulam posts E-PST", "Glulam (basswood)", bx(x - h, y - h, x + h, y + h, z, z + pl))
for f in ("F2", "F3", "F4", "F5"):
    add("PODIUM", "Podium slabs C-SLB", "Concrete skim" if f == "F5" else "Floor ply", prism(FP, LV[f] - SLAB, LV[f]))

def core(x0, z0, z1, coll, name):
    t = 1.5
    add(coll, name, "CLT (birch ply)", bx(x0, TY0, x0 + t, TY1, z0, z1) + bx(x0 + CORE - t, TY0, x0 + CORE, TY1, z0, z1)
        + bx(x0 + t, TY0, x0 + CORE - t, TY0 + t, z0, z1) + bx(x0 + t, TY1 - t, x0 + CORE - t, TY1, z0, z1))
for x0 in (TX0, TX1 - CORE):
    core(x0, 0, L("E-COR-SL-1"), "PODIUM", "CLT cores lower E-COR-L")
    core(x0, L("E-COR-SL-1"), L("E-COR-SL-1") + L("E-COR-SU-1"), "TOWER", "CLT cores upper E-COR-U")

# ------------------------------------------------------------------ TRANSFER (F5-F6)
zt = LV["F6"] - SLAB; zb = PODIUM_TOP; ch = 1.5
pil_y = sorted({round(float(r["y"]), 1) for r in pos if r["part_id"] == "D-PIL-F1"})
truss_y = pil_y if len(pil_y) == 4 else [TY0 + ch, TY0 + ROW, TY1 - ROW, TY1 - ch]
xa, xb = TX0 + CORE, TX1 - CORE
for y in truss_y:
    t = bx(xa, y - ch / 2, xb, y + ch / 2, zt - ch, zt) + bx(xa, y - ch / 2, xb, y + ch / 2, zb, zb + ch)
    for k, x in enumerate(TOWER_POST_X):
        t += beam((x, y, zb + ch), (x, y, zt - ch), 1.0)
        if k < 8:
            x2 = TOWER_POST_X[k + 1]
            t += beam((x, y, zb + ch), (x2, y, zt - ch), 1.0) if k % 2 == 0 else beam((x, y, zt - ch), (x2, y, zb + ch), 1.0)
    add("TRANSFER", "Brass trusses E-TRS", "Brass truss", t)
o = 1.0                                                   # cladding / glass thickness outside the tower line
def ring_band(z0, z1, coll, name, mat):
    add(coll, name, mat, bx(TX0, TY0 - o, TX1, TY0, z0, z1) + bx(TX0, TY1, TX1, TY1 + o, z0, z1)
        + bx(TX0 - o, TY0 - o, TX0, TY1 + o, z0, z1) + bx(TX1, TY0 - o, TX1 + o, TY1 + o, z0, z1))
ring_band(PODIUM_TOP, LV["F6"], "TRANSFER", "Transfer cladding F-TRC", "Transfer cladding (grey)")

# ------------------------------------------------------------------ TOWER frame
floors = [f"F{i}" for i in range(6, 21)] + ["ROOF"]
for f in floors:
    conc = f in CONCRETE
    add("TOWER", "Concrete slabs B-SLB" if conc else "CLT module floors E-SLB", "Concrete skim" if conc else "Floor ply",
        bx(xa, TY0, xb, TY1, LV[f] - SLAB, LV[f]))
hw = L("E-CWL") and float(parts["E-CWL"]["W"])          # wall height 18.67
for i in range(6, 19):
    z0 = LV[f"F{i}"]
    add("TOWER", "Corridor walls E-CWL", "Painted white walls", bx(xa, TY0 + ROW - 1, xb, TY0 + ROW, z0, z0 + hw) + bx(xa, TY1 - ROW, xb, TY1 - ROW + 1, z0, z0 + hw))
    for k in range(1, 8):
        x = TX0 + CORE + k * BAY
        add("TOWER", "Party walls E-PWL", "Painted white walls", bx(x - 0.5, TY0 + POST, x + 0.5, TY0 + POST + L("E-PWL"), z0, z0 + hw)
            + bx(x - 0.5, TY1 - POST - L("E-PWL"), x + 0.5, TY1 - POST, z0, z0 + hw))

# ------------------------------------------------------------------ TOWER facade
g0, g1 = LV["F6"], LV["F20"]
ring_band(g0, g1, "TOWER_FACADE", "Curtain wall glass F-GLZ", "Glass (acrylic)")
ring_band(LV["F20"], LV["ROOF"], "TOWER_FACADE", "PV band F-PV", "PV (black styrene)")
ring_band(LV["ROOF"], LV["TOP"], "TOWER_FACADE", "Parapet G-PAR", "Glulam (basswood)")
mw, mp = 0.5, 0.2                                         # vinyl mullion width, projection
mull = []
for x in [TX0, TX1] + [TX0 + CORE + k * BAY for k in range(9)]:
    mull += bx(x - mw / 2, TY0 - o - mp, x + mw / 2, TY0 - o, g0, g1) + bx(x - mw / 2, TY1 + o, x + mw / 2, TY1 + o + mp, g0, g1)
for y in (TY0, TY0 + ROW, TY1 - ROW, TY1):
    mull += bx(TX0 - o - mp, y - mw / 2, TX0 - o, y + mw / 2, g0, g1) + bx(TX1 + o, y - mw / 2, TX1 + o + mp, y + mw / 2, g0, g1)
for i in range(6, 21):
    z = LV[f"F{i}"]
    mull += bx(TX0 - o, TY0 - o - mp, TX1 + o, TY0 - o, z - mw / 2, z + mw / 2) + bx(TX0 - o, TY1 + o, TX1 + o, TY1 + o + mp, z - mw / 2, z + mw / 2)
    mull += bx(TX0 - o - mp, TY0 - o, TX0 - o, TY1 + o, z - mw / 2, z + mw / 2) + bx(TX1 + o, TY0 - o, TX1 + o + mp, TY1 + o, z - mw / 2, z + mw / 2)
add("TOWER_FACADE", "Mullions (vinyl on glass)", "Mullion (dark vinyl)", mull)

# ------------------------------------------------------------------ PODIUM facade: two variants
WALL_H = PODIUM_TOP - SLAB
edges = [(FP[i], FP[(i + 1) % len(FP)]) for i in range(len(FP))]
as_designed = [edge_panel(a, b, 0, 2.0, 0, WALL_H) for a, b in edges]
FIN_STEP, FIN_W, FIN_D, GL_T = 13.33, 1.0, 3.0, 1.0       # 2.0 m fin rhythm (grade D), fin 1 x 3 mm, glass 1 mm
glazed = {"Podium glass": [], "Podium timber fins": [], "Podium slab-edge bands": []}
for a, b in edges:
    Ln = math.dist(a, b)
    glazed["Podium glass"] += edge_panel(a, b, FIN_D, FIN_D + GL_T, 0, PODIUM_TOP)
    n = max(1, round(Ln / FIN_STEP))
    for k in range(n + 1):                               # ends included = corner posts
        s = min(max(k * Ln / n - FIN_W / 2, 0), Ln - FIN_W)
        glazed["Podium timber fins"] += edge_panel(a, b, 0, FIN_D, 0, PODIUM_TOP, s, s + FIN_W)
    for f in ("F2", "F3", "F4", "F5"):
        glazed["Podium slab-edge bands"] += edge_panel(a, b, 0, FIN_D, LV[f] - SLAB, LV[f])

# ------------------------------------------------------------------ GLB writer
def to_gl(p):                                             # model mm, z up -> glTF metres, y up (Blender gets x, y, z back)
    return (p[0] / 1000, p[2] / 1000, -p[1] / 1000)

def write_glb(path, groups):
    mats = sorted({m for m, _ in groups.values()}); mi = {m: i for i, m in enumerate(mats)}
    gl = {"asset": {"version": "2.0", "generator": "SARA_150 build_3d_detail.py"}, "scene": 0, "scenes": [{"nodes": []}],
          "nodes": [], "meshes": [], "accessors": [], "bufferViews": [], "buffers": [], "materials": []}
    for m in mats:
        rgba, met, rough = MAT[m]
        md = {"name": m, "doubleSided": True, "pbrMetallicRoughness": {"baseColorFactor": list(rgba), "metallicFactor": met, "roughnessFactor": rough}}
        if rgba[3] < 1: md["alphaMode"] = "BLEND"
        gl["materials"].append(md)
    blob = bytearray(); colls = {}
    for (coll, obj), (mat, tris) in groups.items():
        P_, N_ = [], []
        for t in tris:
            a, b, c = (to_gl(p) for p in t)
            u = [b[i] - a[i] for i in range(3)]; v = [c[i] - a[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            ln = math.sqrt(sum(x * x for x in n)) or 1.0; n = tuple(x / ln for x in n)
            P_ += [a, b, c]; N_ += [n, n, n]
        acc = []
        for arr, is_pos in ((P_, True), (N_, False)):
            off = len(blob); blob += struct.pack(f"<{len(arr) * 3}f", *[x for p in arr for x in p])
            gl["bufferViews"].append({"buffer": 0, "byteOffset": off, "byteLength": len(arr) * 12, "target": 34962})
            a = {"bufferView": len(gl["bufferViews"]) - 1, "componentType": 5126, "count": len(arr), "type": "VEC3"}
            if is_pos: a["min"] = [min(p[i] for p in arr) for i in range(3)]; a["max"] = [max(p[i] for p in arr) for i in range(3)]
            gl["accessors"].append(a); acc.append(len(gl["accessors"]) - 1)
        gl["meshes"].append({"name": obj, "primitives": [{"attributes": {"POSITION": acc[0], "NORMAL": acc[1]}, "material": mi[mat]}]})
        gl["nodes"].append({"name": obj, "mesh": len(gl["meshes"]) - 1}); colls.setdefault(coll, []).append(len(gl["nodes"]) - 1)
    root = []
    for coll, kids in colls.items():
        gl["nodes"].append({"name": coll, "children": kids}); root.append(len(gl["nodes"]) - 1)
    gl["nodes"].append({"name": "SARA_150", "children": root}); gl["scenes"][0]["nodes"] = [len(gl["nodes"]) - 1]
    while len(blob) % 4: blob += b"\0"
    gl["buffers"].append({"byteLength": len(blob)})
    js = json.dumps(gl, separators=(",", ":")).encode()
    while len(js) % 4: js += b" "
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
    return sum(len(t) for _, t in groups.values())

base = dict(G)
v1 = dict(base); v1[("PODIUM_FACADE", "Perimeter walls C-WAL (2 mm ply)")] = ["Floor ply", [t for p in as_designed for t in p]]
v2 = dict(base)
for k, mat in (("Podium glass", "Glass (acrylic)"), ("Podium timber fins", "Glulam (basswood)"), ("Podium slab-edge bands", "Glulam (basswood)")):
    v2[("PODIUM_FACADE", k + " (option)")] = [mat, glazed[k]]
for name, grp in (("SARA_150_DETAILED.glb", v1), ("SARA_150_DETAILED_GLAZED_PODIUM.glb", v2)):
    n = write_glb(os.path.join(OUT, name), grp)
    print(name, f"{len(grp)} objects, {n} triangles, {os.path.getsize(os.path.join(OUT, name)) / 1e6:.1f} MB")
