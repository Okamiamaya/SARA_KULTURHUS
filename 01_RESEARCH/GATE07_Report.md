# GATE 07: Fabrication Approval

Generator: `04_CAD_MODELS/scripts/build_gate07.py`. It reads `03_STRUCTURAL/Parts_List.csv` and `Part_Positions.csv`, so the cut files follow every dimension change.

## Outputs
| File | Content |
|---|---|
| `04_CAD_MODELS/DXF/LASER/SARA_150_<MAT>_Snn.dxf` | **18 laser files**, one per stock sheet. Layers: **CUT** (red, through), **MARK** (blue, low-power engrave), **LABEL** (part IDs). Units mm, R12. |
| `07_CONSTRUCTION/Cutting_Layouts.pdf` | 18 preview pages: cut lines, marks and IDs per sheet |
| `03_STRUCTURAL/Cutting_Plan.csv` | 277 sheet parts → sheet, x, y, method |
| `03_STRUCTURAL/Cut_Plan_Strips.csv` | 43 sticks, stick by stick (cuts, offcut) for basswood 3×3 and brass |
| `03_STRUCTURAL/Sheet_Files.csv`, `Nesting_Summary.csv` | per-sheet yield and entity count; BOM now buys from these |

**Stock per material:**

| Material | Stock sheets | Parts |
|---|---:|---:|
| 2 mm ply | 4 | 37 |
| 1.5 mm CLT ply | 3 | 16 |
| 1 mm basswood | 7 | 212 |
| 1 mm acrylic | 2 | 4 |
| Black styrene | 1 | 4 |
| Grey styrene | 1 | 4 |

All DXFs were re-read by a validator: balanced polylines and every vertex inside the sheet. They have **not** been opened in LightBurn/RDWorks or CAD.

## Built-in jigs (engraved MARK layer)
- **Podium slabs C-SLB:** a cross at all 65 columns and 20 transfer pillars, CLT core openings with +0.15 mm clearance, and the concrete-finish zone engraved on F5.
- **Tower slabs E-SLB / B-SLB:** 18 post squares, 2 corridor-wall lines and 14 party-wall lines on every floor. **The slab is its own assembly jig.**
- **Glazing F-GLZ:** floor and mullion guide lines for the vinyl tape. Engrave at film-only power, so the marks go on the protective film and not the acrylic.
- **Party walls E-PWL:** 9 × 1.2 mm notch for the LED strip (Gate 06) cut in.

## 12.3 Fabrication methods
| Method | Used for | Not used for / why |
|---|---|---|
| **Laser cutting** | 2.0/1.5 mm ply, 1 mm basswood, cast acrylic | Polystyrene (melts, toxic fumes) and PVC (chlorine): **never laser** |
| **Hand knife + steel rule** | Styrene F-PV/F-TRC, low-tier fallback for everything (print the layouts at 1:1) | — |
| **Chopper + stop block** | 610 × 3×3 basswood (4 lengths), brass Ø1 webs | — |
| **Razor saw + mitre box** | Brass 1.5 sq chords, pine frame | — |
| **Soldering** | 4 brass F5 trusses on a paper jig (truss elevation printed 1:1) | — |
| **Yard panel saw** | MDF 1200 × 800 base | — |
| CNC milling | — | Unnecessary: laser covers every sheet part |
| 3D printing | — | No part needs it; the brief favours real materials. Optional for lamp or tree fixtures only |
| Resin casting | — | No repeated complex part |
| Wood lamination | CLT look comes from 3-ply birch | No extra lamination needed |
| Acrylic bending | — | Tower facades are flat |

## 12.4 Tolerances
| Item | Target | Check |
|---|---|---|
| Laser cut, ply / basswood / acrylic | ±0.10 mm (kerf compensated in laser software, ~0.1–0.15) | Caliper on the first part of each sheet |
| Hand-cut sheet | ±0.30 mm | Caliper |
| Strip length (chopper) | ±0.10 mm; all pieces of one ID within 0.05 mm of each other | Batch caliper check of every 10th piece |
| Slab level per storey | ±0.20 mm | Height gauge from base |
| Cumulative tower height (485.3) | ±1.0 mm (0.2%) | Rule at TOP |
| **Tower verticality** | **≤ 0.5 mm over 348.7 mm (1:700)**, all 4 faces | Engineer square + feeler; check after every 3 floors |
| Core wall squareness | 90° ±0.3° | Square |
| Column / post on mark | ±0.30 mm | Visual against the engraving |
| Base flatness | ≤ 0.5 mm over the 1440 mm diagonal | Straight edge + feeler |
| Podium slab flatness | ≤ 0.3 mm per 100 mm | Straight edge |
| Glazing joint to slab edge | ≤ 0.3 mm visible gap | Visual / feeler |
| LED strip cut | On the copper cut mark only (25 mm units) | Visual |

## Problems found and fixed
1. **Tower end posts overlapped the core walls** by 1.5 mm, because they were centred on the core face. They are now flush, defined once in `sara_geom.TOWER_POST_X`. Gate 04 parts were regenerated.
2. **Curtain-wall sheets (292 mm) didn't fit 300 mm acrylic** once the 5 mm margins were kept. Fix: grainless materials may rotate 90°. Wood stays grain-locked: part length runs along the sheet length.
3. **The packer wasted space above short parts** (a 5th ply sheet with 1 part). Fix: vertical stacking within shelves → 4 ply sheets, the minimum, since each 808 × 394 slab needs its own sheet.
4. **The BOM over-bought.** It now uses real nesting: acrylic 4 → 3, basswood 10 → 9, CLT ply 4 (3 + 1 spare). Standard budget is **≈ TWD 24,810**.

## Open items
- DXFs need a first-article test in the laser shop's software: import, check scale (mm), and run a test cut on scrap.
- CLT1.5_S03 holds only 13% of a sheet; ask the shop to cut just that area.

## Gate result
**Passes.** Every sheet part has a cut file, every strip has a stick, and every quantity flows back to the BOM.

**Next (Gate 08, Final integration):** step-by-step construction manual (Phases 01–11), landscape BOM placement, final inspection checklist, and the integrated report/presentation.
