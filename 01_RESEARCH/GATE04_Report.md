# GATE 04: Structural Approval (LOD 200/300 part breakdown)

Generator: `04_CAD_MODELS/scripts/build_gate04.py`. All gates now share `sara_geom.py`, the single source of every dimension. Gate 03 was re-run after the refactor and its output is unchanged.

## 1. Real structure → model structure
| Real element (source) | Where | Model part | Shown as |
|---|---|---|---|
| Glulam post-and-beam (FAQ, A) | Podium F1–F4 | D-COL 3×3 basswood on a 53.4 mm (8.0 m) grid | Real structure: carries the model slabs |
| CLT cores + shear walls (A) | Lifts/stairs N + S; podium | E-COR 1.5 mm, hollow | Real structure + wiring chase |
| Glulam pillars under trusses (A) | F1–F5 below tower | D-PIL 3×3, 20 per storey | Real structure |
| Steel transfer trusses (A) | F5 | E-TRS brass: 4 trusses, 1.5 sq chords, Ø1 webs | Real structure, soldered |
| Concrete slabs (A) | F5 (tower zone), F6, F19, F20, roof | B-SLB / concrete finish (material in Gate 05) | Real slabs |
| CLT hotel modules, glulam corner posts (A) | F6–F18 | E-SLB + E-PST 3×3 + E-CWL/E-PWL 1.0 walls | Simplified: one shared post per corner, not a doubled module box |
| Glass curtain wall, PV band (A) | Tower | F-GLZ 1 mm acrylic, F-PV black | Envelope only |
| Podium beams, CLT floor panels, roof joists | Podium | Not modelled | Hidden behind cladding |

## 2. Outputs
| File | Content |
|---|---|
| `03_STRUCTURAL/Parts_List.csv` | **74 part IDs, 979 pieces**, each with material code, L×W×T, qty, position, assembly group and install step. IDs are unique (checked by assert). |
| `03_STRUCTURAL/Part_Positions.csv` | 610 x,y,z positions for every column, pillar and post. The count matches the quantities exactly. |
| `03_STRUCTURAL/Cutting_Schedule.csv` | Strips nested first-fit into 600 mm sticks (0.5 mm kerf); sheets summed by area, with the largest part per material |
| `03_STRUCTURAL/Structural_Drawings.pdf` | ASM-001 exploded assembly + install sequence; ASM-002 tower floor at **1:1 model size** (print 100% → jig) |

Key quantities:
- 3×3 basswood: 610 pieces, 15.3 m, **27 sticks** at 95% yield
- brass: 4 sq-1.5 sticks, 4 Ø1 rods, 1 Ø3 rod
- 2 mm ply: 1.55 m² (largest part: 808 × 394 podium slab)
- 1.5 mm CLT sheet: 0.27 m² (largest part: 349 × 120)
- 1 mm basswood: 0.28 m²
- 1 mm acrylic: 0.23 m² (largest part: 292 × 267)
- concrete-look slabs: 0.10 m²
- MDF 18 mm: 1200 × 800
- pine 18×40: 4.7 m

## 3. Model structural logic
- **3 separable units:** base (with 40 mm electronics cavity) ← M3 screws → podium ← 4 brass dowels → tower. The CLT cores are split at F5 so the tower lifts off for maintenance (Part 10.3).
- **Tower verticality:** each floor is built on the ASM-002 1:1 jig. The 18 posts per floor stack on the same plan positions, and the two continuous upper cores (348.7 mm one-piece walls) set the vertical line.
- Concrete slabs at F19, F20 and the roof put extra weight at the top of the model too. Check the tower's stability on its dowels in Gate 07.

## 4. Problems and fixes
1. **610 small 3×3 cuts.** Use a chopper with a stop block. Only 4 distinct lengths (34.7, 28.0, 18.7, 21.3/28.0).
2. **Podium column grid is D.** It is driven by model slab support (≤ 53 mm span for 2 mm ply), not by real data.
3. **Module count is still 208 vs 205** (open item carried from Gate 03).
4. Material codes (MAT-*) are placeholders and must become specific products in Gate 05. The CLT1.5 sheet must be ≥ 120 × 349 mm, which rules out common 100 mm-wide basswood strips.

## Gate result
**Passes.** Every part has an ID, a size and a quantity traceable to `sara_geom.py`, and the strip stock quantities are computed. Sheet nesting is left for Gate 07, once Gate 05 has fixed the sheet sizes.

**Next (Gate 05, Materials):** map each MAT code to a specific product, size, supplier type and TWD price, and build the full BOM with waste, purchase and pack quantities.
