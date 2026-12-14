"""GATE 06: lighting zones, LED schedule, power / voltage-drop calc, pin map, circuit drawings, firmware header.

Writes 06_ELECTRONICS/SARA_150_ELECTRONICS.xlsx, 06_ELECTRONICS/Circuit_Diagram.pdf
and 06_ELECTRONICS/Firmware/SARA_150_FIRMWARE/zones.h (pins + caps used by the .ino -> one source of truth).
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from sara_geom import *

V = 12.0
STRIP = dict(name="12 V 2835 SMD strip, 120 LED/m, 8 mm, CRI>90", a_per_m=0.80, cut=25.0)   # 9.6 W/m, 3 LEDs+R per 25 mm (20 mA)
LAMP = dict(vf=3.0, i=0.0091, r=330, per_string=3)                                       # 0603 pre-wired warm white
AWG = {20: 0.0333, 26: 0.1339, 30: 0.3386}                                               # ohm/m copper
BUDGET_A, PSU_A = 2.5, 5.0
# id, name, gpio, CCT, kind, strip mm or lamp count, floors, location, max duty, connector, route one-way m (hub->load), AWG
Z = [
 ("L01", "Cultural centre public lobby", 16, "3000K", "strip", 600, "F1", "foyer ceiling, 3 x 200", 0.40, "J2", 0.6, 26),
 ("L02", "Exhibition spaces", 17, "4000K", "strip", 600, "F2-F3", "gallery ceilings, 4 x 150", 0.40, "J3", 0.7, 26),
 ("L03", "Cultural centre interiors", 18, "3000K", "strip", 900, "F2-F4", "library/theatre foyers, 6 x 150", 0.40, "J4", 0.7, 26),
 ("L04A", "Hotel rooms F6-F9", 19, "2700K", "strip", 1600, "F6-F9", "8 rows x 200 (1 cut unit/room)", 0.25, "J8-3", 0.3 + (LV["F8"] / 1000), 26),
 ("L04B", "Hotel rooms F10-F13", 21, "2700K", "strip", 1600, "F10-F13", "8 rows x 200", 0.25, "J8-4", 0.3 + (LV["F12"] / 1000), 26),
 ("L04C", "Hotel rooms F14-F18", 22, "2700K", "strip", 2000, "F14-F18", "10 rows x 200", 0.25, "J8-5", 0.3 + (LV["F16"] / 1000), 26),
 ("L05", "Hotel public F19-F20 + crown", 23, "2700K", "strip", 800, "F19-F20", "4 x 200 (restaurant, spa)", 0.35, "J8-6", 0.3 + (LV["F20"] / 1000), 26),
 ("L06", "Exterior facade lighting", 25, "3000K", "strip", 1000, "podium", "grazing strip behind fascia, 5 x 200", 0.40, "J5", 0.8, 26),
 ("L07", "Roof / terrace", 26, "2700K", "strip", 400, "F4 + podium roof", "N terrace pergola 200 + roof edge 200", 0.40, "J6", 0.8, 26),
 ("L08", "Site / landscape lamps", 27, "3000K", "lamp", 12, "site", "12 lamps = 4 strings x 3 x 0603", 1.00, "J7", 0.9, 30),
 ("SP1", "Spare channel 1", 32, "-", "none", 0, "-", "unpopulated (future: snow/accent)", 0.0, "J9-1", 0, 26),
 ("SP2", "Spare channel 2", 33, "-", "none", 0, "-", "unpopulated", 0.0, "J9-2", 0, 26),
]
BTN_MODE, BTN_DIM, STATUS_LED = 13, 14, 2

def amps(z):
    if z[4] == "strip": return z[5] / 1000 * STRIP["a_per_m"]
    if z[4] == "lamp": return (z[5] // LAMP["per_string"]) * LAMP["i"]
    return 0.0

rows = []
for z in Z:
    i100 = amps(z); icap = i100 * z[8]; R = AWG[z[11]]
    drop100 = 2 * z[10] * R * i100; dropcap = 2 * z[10] * R * icap
    rows.append([z[0], z[1], z[2], z[3], z[4], z[5], round(i100, 3), round(i100 * V, 2), int(z[8] * 100), round(icap, 3), round(icap * V, 2),
                 f"{z[11]} AWG, {z[10]:.2f} m", round(drop100, 3), round(100 * drop100 / V, 1), round(dropcap, 3)])
I100 = sum(r[6] for r in rows); ICAP = sum(r[9] for r in rows)
I_LOGIC = 0.25 * 5 / V / 0.88                                 # ESP32 ~250 mA @5 V through 88 % buck
I_NORMAL_MAX = min(ICAP, BUDGET_A) + I_LOGIC
main_drop = 2 * 0.5 * AWG[20] * (BUDGET_A + I_LOGIC)
assert I_NORMAL_MAX < 0.6 * PSU_A, "PSU margin < 40 %"
lamp_r = (V - LAMP["per_string"] * LAMP["vf"]) / LAMP["i"]

# ---- LED / segment schedule ----
led, n = [], 1
def seg(zone, floor, room, pos, typ, note=""):
    global n; led.append([f"LED{n:03d}", floor, room, pos, typ, zone, note]); n += 1
for i in range(6, 19):
    f = f"F{i}"; zone = "L04A" if i <= 9 else "L04B" if i <= 13 else "L04C"
    for row, (rooms, y) in (("E", ("M01-M08", TY0 + 5)), ("W", ("M09-M16", TY1 - 5))):
        seg(zone, f, f"hotel rooms {rooms}", f"x {TX0 + CORE:.1f}..{TX0 + CORE + 200:.1f}, y {y:.0f}, ceiling z {LV[f'F{i+1}'] - SLAB:.1f}",
            "strip 200 mm (8 cut units)", "1 cut unit (3 LEDs) per room; party walls notched 1 mm over strip")
for k in range(4): seg("L05", "F19" if k < 2 else "F20", "restaurant" if k < 2 else "spa", f"tower row {'EW'[k % 2]}", "strip 200 mm")
for k in range(3): seg("L01", "F1", "public lobby", f"foyer ceiling run {k + 1}", "strip 200 mm", "position fixed when podium plan sourced")
for k in range(4): seg("L02", "F2-F3", "exhibition", f"gallery run {k + 1}", "strip 150 mm", "position fixed when podium plan sourced")
for k in range(6): seg("L03", "F2-F4", "interiors", f"run {k + 1}", "strip 150 mm", "position fixed when podium plan sourced")
for k in range(5): seg("L06", "podium", "facade", f"fascia run {k + 1}", "strip 200 mm")
for k, w in enumerate(("N terrace pergola", "podium roof edge")): seg("L07", "F4/roof", w, w, "strip 200 mm")
for k in range(12): seg("L08", "site", f"street lamp {k + 1}", "per site plan (GATE 09)", "0603 warm white pre-wired", f"string {k // 3 + 1}")

pins = [[z[2], "OUTPUT (LEDC PWM 5 kHz, 10-bit)", z[0], f"Q{k + 1} AO3400A low-side", z[9], "not a strapping pin; WROOM-32 only (16/17 = PSRAM on WROVER)" if z[2] in (16, 17) else "not a strapping pin"]
        for k, z in enumerate(Z)]
pins += [[BTN_MODE, "INPUT_PULLUP", "BTN MODE", "12 mm tact switch to GND", "J10", "short = next mode, long 1.5 s = all off"],
         [BTN_DIM, "INPUT_PULLUP", "BTN DIM", "12 mm tact switch to GND", "J10", "cycles master 100/60/30 %"],
         [STATUS_LED, "OUTPUT", "STATUS", "on-board LED", "-", "blinks on fault; strapping pin, output only after boot"]]

# ---- workbook ----
out_dir = P("06_ELECTRONICS"); os.makedirs(out_dir, exist_ok=True)
wb = Workbook(); H = Font(bold=True, color="FFFFFF"); F = PatternFill("solid", fgColor="44546A")
def sheet(ws, hdr, data, w):
    ws.append(hdr); [setattr(c, "font", H) or setattr(c, "fill", F) for c in ws[1]]
    for r in data: ws.append(r)
    for i, x in enumerate(w): ws.column_dimensions[chr(65 + i)].width = x
    ws.freeze_panes = "A2"
ws = wb.active; ws.title = "Zones_Power"
sheet(ws, ["Zone", "Name", "GPIO", "CCT", "Type", "Strip mm / lamps", "I @100 % (A)", "P @100 % (W)", "Max duty %", "I @cap (A)", "P @cap (W)",
           "Wire", "Drop @100 % (V)", "Drop %", "Drop @cap (V)"], rows, [6, 30, 6, 7, 7, 10, 10, 10, 9, 9, 9, 16, 11, 8, 11])
for r in [[], ["TOTAL LEDs @100 % (fault case)", "", "", "", "", "", round(I100, 2), round(I100 * V, 1)],
          ["TOTAL @per-channel caps", "", "", "", "", "", "", "", "", round(ICAP, 2), round(ICAP * V, 1)],
          [f"Firmware global budget limit", "", "", "", "", "", "", "", "", BUDGET_A, BUDGET_A * V],
          ["Logic (ESP32 via buck)", "", "", "", "", "", "", "", "", round(I_LOGIC, 3)],
          ["MAX NORMAL LOAD", "", "", "", "", "", "", "", "", round(I_NORMAL_MAX, 2), round(I_NORMAL_MAX * V, 1)],
          [f"PSU 12 V {PSU_A} A (60 W) with OCP -> load {100 * I_NORMAL_MAX / PSU_A:.0f} %, margin {100 * (1 - I_NORMAL_MAX / PSU_A):.0f} %"],
          [f"Main lead 20 AWG 0.5 m drop {main_drop:.3f} V ({100 * main_drop / V:.1f} %). Fuse 5 A T (slow) after jack. "
           f"Fault at 100 % ({I100:.1f} A) -> PSU OCP / fuse trips: safe."],
          [f"Strip: {STRIP['name']}: {STRIP['a_per_m']} A/m, cut every {STRIP['cut']:.0f} mm (3 LEDs + on-strip resistor, 20 mA)."],
          [f"L08 lamps: (12 V - 3 x {LAMP['vf']} V) / {LAMP['i'] * 1000:.1f} mA = {lamp_r:.0f} ohm -> use {LAMP['r']} ohm, "
           f"{LAMP['i'] ** 2 * LAMP['r'] * 1000:.0f} mW (1/4 W part)."]]:
    ws.append(r)
ws = wb.create_sheet("LED_Schedule"); sheet(ws, ["LED ID", "Floor", "Room", "Position (model mm)", "Type", "Circuit zone", "Note"], led, [8, 8, 22, 46, 24, 8, 50])
ws = wb.create_sheet("Pin_Assignment"); sheet(ws, ["GPIO", "Mode", "Signal", "Driver / device", "Connector", "Note"], pins, [6, 30, 10, 26, 10, 60])
conn = [["J1", "DC jack 5.5/2.1 panel", "+12 V in", "base side panel"], ["F1", "5x20 fuse holder, 5 A T", "after J1", "hub board"],
        ["J2-J7", "JST-XH 2-pin", "pin1 +12 V, pin2 zone return (MOSFET drain)", "hub -> podium zones L01,L02,L03,L06,L07,L08"],
        ["J8", "JST-XH 6-pin", "1-2 +12 V, 3 L04A, 4 L04B, 5 L04C, 6 L05", "inside S core at F5 split (tower unplugs)"],
        ["J9", "JST-XH 3-pin", "1 SP1, 2 SP2, 3 +12 V", "hub, spare"], ["J10", "JST-XH 3-pin", "1 BTN_MODE, 2 BTN_DIM, 3 GND", "buttons on base front edge"],
        ["USB", "ESP32 micro-USB/USB-C", "programming + debug", "reachable through base side hatch"]]
ws = wb.create_sheet("Connectors"); sheet(ws, ["Ref", "Part", "Pinout", "Location"], conn, [8, 26, 50, 50])
wb.save(os.path.join(out_dir, "SARA_150_ELECTRONICS.xlsx"))

# ---- firmware header (generated) ----
fw = P("06_ELECTRONICS", "Firmware", "SARA_150_FIRMWARE"); os.makedirs(fw, exist_ok=True)
with open(os.path.join(fw, "zones.h"), "w", encoding="utf-8") as f:
    f.write("// GENERATED by 04_CAD_MODELS/scripts/build_gate06.py - do not edit by hand.\n#pragma once\n#include <Arduino.h>\n\n")
    f.write("struct Zone { const char* id; const char* name; uint8_t pin; float ampsFull; float maxDuty; };\n\n")
    f.write(f"static const Zone ZONES[] = {{\n")
    for z in Z: f.write(f'  {{"{z[0]}", "{z[1]}", {z[2]}, {amps(z):.3f}f, {z[8]:.2f}f}},\n')
    f.write("};\nstatic const uint8_t ZONE_COUNT = sizeof(ZONES) / sizeof(ZONES[0]);\n")
    f.write(f"static const float POWER_BUDGET_A = {BUDGET_A:.2f}f;\nstatic const uint8_t PIN_BTN_MODE = {BTN_MODE}, PIN_BTN_DIM = {BTN_DIM}, PIN_STATUS = {STATUS_LED};\n")

# ---- drawings ----
def box_(ax, x, y, w, h, t, fc="#f2f2f2", fs=6):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec="k", lw=0.6)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs)
def arrow(ax, a, b, t="", c="k"):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", lw=0.6, color=c))
    if t: ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 1.5, t, fontsize=4.5, ha="center", color=c)
def res(ax, x, y, L=10, vert=False, t=""):
    pts = [(i * L / 8, (0, 1.2, -1.2)[i % 3] if 0 < i < 8 else 0) for i in range(9)]
    xs, ys = zip(*[((x + q, y - p) if vert else (x + p, y + q)) for p, q in pts]); ax.plot(xs, ys, lw=0.6, color="k")
    if t: ax.text(x + (3 if vert else L / 2), y - (L / 2 if vert else -2.5), t, fontsize=4.5, ha="left" if vert else "center")
def line(ax, *pts, c="k", lw=0.6): ax.plot(*zip(*pts), lw=lw, color=c)
def gnd(ax, x, y):
    for k, w in enumerate((3, 2, 1)): line(ax, (x - w, y - k), (x + w, y - k))

with PdfPages(os.path.join(out_dir, "Circuit_Diagram.pdf")) as pdf:
    # page 1 - system block diagram
    fig, ax = page(pdf, "EL-BLK", "ELECTRONICS SYSTEM BLOCK DIAGRAM", "n/a")
    box_(ax, 20, 220, 40, 20, "PSU 12 V 5 A\n60 W, OCP\n(wall adapter)", "#fde9c9")
    box_(ax, 75, 220, 30, 20, "J1 DC jack\nF1 5 A T fuse\nTVS SMBJ15A\n470 uF 25 V")
    box_(ax, 120, 220, 30, 20, "12 V BUS\n(hub board,\nbase cavity)", "#ffe0e0")
    box_(ax, 120, 180, 30, 20, "MP1584 buck\n12 -> 5.0 V 3 A")
    box_(ax, 120, 130, 30, 35, "ESP32-DevKitC\nWROOM-32E\n12 x LEDC PWM\nWi-Fi AP\n'SARA150'", "#e0ecff")
    box_(ax, 70, 130, 35, 20, "BTN MODE (13)\nBTN DIM (14)\nJ10, to GND", "#eeeeee")
    box_(ax, 70, 100, 35, 15, "Phone / laptop\nhttp://192.168.4.1", "#eeeeee")
    arrow(ax, (60, 230), (75, 230)); arrow(ax, (105, 230), (120, 230), "+12 V")
    arrow(ax, (135, 220), (135, 200)); arrow(ax, (135, 180), (135, 165), "5 V")
    arrow(ax, (105, 140), (120, 140)); arrow(ax, (105, 108), (120, 135), "Wi-Fi", "#1f5f8b")
    yy = 255
    for k, z in enumerate(Z):
        y = 250 - k * 16
        box_(ax, 175, y - 5, 28, 10, f"Q{k + 1} AO3400A\nGPIO {z[2]}", "#f2f2f2", 5)
        box_(ax, 215, y - 5, 85, 10, f"{z[0]}  {z[1]}  [{z[3]}]  {z[9]}", "#fff7d6" if z[4] != "none" else "#eeeeee", 5)
        line(ax, (150, 150), (165, 150), (165, y), (175, y), c="#1f5f8b", lw=0.4)
        line(ax, (203, y), (215, y), lw=0.5)
    line(ax, (135, 240), (135, 268), (310, 268), (310, 70), c="#c00000", lw=0.8); ax.text(312, 150, "+12 V to every zone (+)", fontsize=5, rotation=90, color="#c00000")
    ax.text(20, 60, f"Normal max load {I_NORMAL_MAX:.2f} A ({I_NORMAL_MAX * V:.0f} W) = {100 * I_NORMAL_MAX / PSU_A:.0f} % of PSU. "
            f"All-LED fault {I100:.1f} A -> fuse/OCP trips.\nLow-side switching: zone (-) returns to MOSFET drain; MOSFET source to GND. "
            "Tower zones L04A-C, L05 through J8 (unplugs with tower).", fontsize=6)
    pdf.savefig(fig); plt.close(fig)

    # page 2 - schematic: input + one driver channel (x12) + lamp string
    fig, ax = page(pdf, "EL-SCH", "SCHEMATIC: POWER INPUT, DRIVER CHANNEL (x12), LAMP STRING", "n/a")
    line(ax, (30, 240), (45, 240)); ax.text(20, 240, "J1 +12", fontsize=6, va="center")
    box_(ax, 45, 236, 14, 8, "F1 5A T", fs=5); line(ax, (59, 240), (140, 240))
    line(ax, (75, 240), (75, 228)); ax.add_patch(Polygon([(72, 228), (78, 228), (75, 223)], closed=True, fc="w", ec="k", lw=0.6)); line(ax, (72, 222), (78, 222))
    ax.text(80, 225, "D1 SMBJ15A (TVS)", fontsize=5); line(ax, (75, 222), (75, 214)); gnd(ax, 75, 214)
    line(ax, (100, 240), (100, 230)); line(ax, (96, 230), (104, 230)); line(ax, (96, 228), (104, 228)); line(ax, (100, 228), (100, 214)); gnd(ax, 100, 214)
    ax.text(106, 229, "C1 470 uF 25 V", fontsize=5); ax.text(130, 243, "+12 V BUS", fontsize=6, color="#c00000")
    line(ax, (30, 214), (30, 200)); ax.text(20, 214, "J1 GND", fontsize=6); gnd(ax, 30, 200)
    # driver channel
    ox, oy = 40, 120
    ax.text(ox, oy + 70, "DRIVER CHANNEL n (identical for Q1..Q12)", fontsize=7, weight="bold")
    ax.text(ox - 5, oy + 30, "GPIO n", fontsize=6, ha="right", va="center"); line(ax, (ox, oy + 30), (ox + 5, oy + 30)); res(ax, ox + 5, oy + 30, 12, t="R1 220 ohm")
    line(ax, (ox + 17, oy + 30), (ox + 45, oy + 30))
    line(ax, (ox + 30, oy + 30), (ox + 30, oy + 22)); res(ax, ox + 30, oy + 22, 12, True, "R2 100 k (gate pull-down: OFF at boot)"); line(ax, (ox + 30, oy + 10), (ox + 30, oy + 5)); gnd(ax, ox + 30, oy + 5)
    line(ax, (ox + 45, oy + 22), (ox + 45, oy + 38), lw=1.0); line(ax, (ox + 48, oy + 22), (ox + 48, oy + 38), lw=1.0)
    line(ax, (ox + 48, oy + 36), (ox + 58, oy + 36), (ox + 58, oy + 55)); line(ax, (ox + 48, oy + 24), (ox + 58, oy + 24), (ox + 58, oy + 5)); gnd(ax, ox + 58, oy + 5)
    ax.text(ox + 62, oy + 30, "Qn AO3400A\nN-MOSFET SOT-23\nVds 30 V, Id 5.7 A\nRds(on) < 48 mOhm @ Vgs 2.5 V", fontsize=5, va="center")
    ax.text(ox + 60, oy + 8, "S -> GND", fontsize=4.5); ax.text(ox + 60, oy + 52, "D -> zone (-)", fontsize=4.5)
    box_(ax, ox + 50, oy + 55, 16, 12, "LED strip\nzone n", "#fff7d6", 5); line(ax, (ox + 58, oy + 67), (ox + 58, oy + 75)); ax.text(ox + 60, oy + 74, "+12 V BUS", fontsize=5, color="#c00000")
    # lamp string
    lx, ly = 230, 120
    ax.text(lx, ly + 70, "L08 SITE LAMP STRING (x4 in parallel on Q10)", fontsize=7, weight="bold")
    line(ax, (lx, ly + 62), (lx, ly + 55)); ax.text(lx + 2, ly + 62, "+12 V", fontsize=5, color="#c00000")
    res(ax, lx, ly + 55, 10, True, f"{LAMP['r']} ohm  ({LAMP['i'] * 1000:.1f} mA)")
    y = ly + 45
    for k in range(3):
        ax.add_patch(Polygon([(lx - 3, y), (lx + 3, y), (lx, y - 5)], closed=True, fc="#fff7d6", ec="k", lw=0.6)); line(ax, (lx - 3, y - 5), (lx + 3, y - 5))
        ax.text(lx + 5, y - 2.5, f"0603 WW lamp {k + 1}  Vf {LAMP['vf']} V", fontsize=4.5); line(ax, (lx, y - 5), (lx, y - 9)); y -= 9
    line(ax, (lx, y), (lx, ly + 10)); ax.text(lx + 2, ly + 10, "-> Q10 drain (J7)", fontsize=5)
    ax.text(30, 55, f"Values: R1 limits gate-charge current from 3.3 V GPIO (peak < 15 mA). R2 holds every channel OFF while the ESP32 boots/resets (safe start).\n"
            f"No LED is ever driven from a GPIO directly. Strips contain their own series resistors (3 LEDs + R per 25 mm cut unit at 12 V).", fontsize=6)
    pdf.savefig(fig); plt.close(fig)

    # page 3 - wiring routes on base plan
    fig, ax = page(pdf, "EL-WIR", "WIRING ROUTES + HUB LOCATION (base cavity)", "1:500 of real",
                   "Wires run inside the 40 mm base cavity, rise through CLT cores (hollow) and podium wall cavities. No wire visible on facades.")
    v = View(ax, 30 - BX0 * 0.3, 45 - BY0 * 0.3, 0.3)
    v.rect(BX0, BY0, BX0 + BASE_W, BY0 + BASE_D, fill=False, lw=0.8); v.poly(FP, fc="#f5ecd9", ec="k", lw=0.6); cores(v)
    hub = (420.0, -110.0)
    v.rect(hub[0] - 50, hub[1] - 30, hub[0] + 50, hub[1] + 30, fc="#e0ecff", ec="k"); v.text(hub[0] - 45, hub[1], "HUB BOARD\nESP32 + Q1-Q12\n(under base plate)", fontsize=5, va="center")
    holes = {"H1 tower riser (S core) -> J8": (TX0 + CORE / 2, (TY0 + TY1) / 2), "H2 podium F1-F4 zones (N core)": (TX1 - CORE / 2, (TY0 + TY1) / 2),
             "H3 podium east zones": (560.0, 120.0), "H4 site lamps ring": (BX0 + 60, BY0 + 60)}
    for t, (x, y) in holes.items():
        v.line([hub, (x, y)], color="#c00000", lw=0.6, ls="--"); ax.add_patch(plt.Circle(v.T(x, y), 2.0, fc="w", ec="#c00000", lw=0.8)); v.text(x + 8, y + 8, t, fontsize=5, color="#c00000")
    v.text(BX0 + 10, BY0 + BASE_D - 30, "Holes: 8 mm through base plate. J1 jack + USB + buttons on south base edge.", fontsize=5.5)
    north_arrow(ax, 395, 260); pdf.savefig(fig); plt.close(fig)

print(f"I100 {I100:.2f} A, Icap {ICAP:.2f} A, normal max {I_NORMAL_MAX:.2f} A ({100 * I_NORMAL_MAX / PSU_A:.0f}% of PSU), LEDs/segments {len(led)}, lamp R {lamp_r:.0f}")
for r in rows: print(r[0], r[6], "A", r[9], "A cap", r[13], "% drop")
