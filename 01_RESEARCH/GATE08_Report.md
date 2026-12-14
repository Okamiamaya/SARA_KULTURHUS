# GATE 08: Final Integration

Generator: `04_CAD_MODELS/scripts/build_gate08.py`. Audit: `audit_gate08.py`. Both read the outputs of Gates 03–07, so the documents can't drift from the data.

**To rebuild everything**, run `build_gate03.py` → `build_gate04.py` → `build_gate05.py` → `build_gate06.py` → `build_gate07.py` → `build_gate08.py` → `audit_gate08.py` (Python 3.10, with numpy, matplotlib, openpyxl, pymupdf and python-pptx).

## New outputs
| File | Content |
|---|---|
| `07_CONSTRUCTION/Construction_Manual.pdf` | Schedule, then Phases 01–11. Each phase has the 12 items from PART 13 plus a numbered operation sequence. |
| `07_CONSTRUCTION/Quality_Checklist.pdf` | 24 checks across the four parts of PART 15, with boxes to tick and space for measured values |
| `07_CONSTRUCTION/Assembly_Drawings.pdf` | ASM-001 exploded view, ASM-002 1:1 floor jig |
| `02_ARCHITECTURAL_DRAWINGS/Details.pdf` | DT-001 to DT-010 detail cards |
| `02_ARCHITECTURAL_DRAWINGS/Site_Plan / Floor_Plans / Elevations / Sections.pdf` | Split from the GA set |
| `08_PRESENTATION/Renderings/` | 6 massing renders (bird's-eye, E, W, S, tower close-up, night) and 6 figures (exploded view, jig, circuit, site, sections, Gantt) |
| `08_PRESENTATION/Final_Report.pdf` | Technical report covering the 12 report items in PART 16 |
| `08_PRESENTATION/Presentation.pptx` | 9 slides, 16:9 |
| `01_RESEARCH/Reference_Database.xlsx`, `Source_List.pdf` | Workbook and PDF forms of the Gate 01 data |
| `03_STRUCTURAL/Cutting_Schedule.xlsx`, `Structural_Analysis.pdf` | All the cut lists in one workbook; the Gate 04 analysis as a PDF |
| `06_ELECTRONICS/Wiring_Diagram.pdf` | EL-WIR, split from the circuit set |

## Schedule (critical path)
- **Total work:** 111 h at 2 h per day.
- **Critical path:** research → CAD → procurement (10 days) → laser shop (5 days) → tower → facade → final assembly → testing.
- **Duration:** **45 days** with 2 builders (podium and electronics run in parallel); **about 70 days** for one builder. Add 20% float.
- **Main risks:**
  - Getting 1220 × 610 2 mm birch ply.
  - The laser shop's queue.
  - Reworking the tower if it is out of vertical. It is checked every 3 floors to catch this early.

## Additions made during integration
1. **Podium fixing cleats A-005 (6 pcs).** Gate 04 listed the M3 inserts but gave them nothing to fix into. The cleats are now in the parts list, the BOM (taken from the pine offcut, no extra cost) and the manual. Their positions are computed from the footprint corners, and the manual gives them as base coordinates.
2. **Keeping the podium removable.** The manual now has the podium built over baking paper on screwed cleats, so nothing glues to the base. The podium is then unscrewed and lifted off, and the brief's maintainability rule is met.
3. **Wiring holes H1–H4** are now dimensioned from the base's SW corner.

## Audit (`audit_gate08.py`)
**All 77 deliverable files open** (PDF, XLSX, PPTX, PNG, DXF, STL, CSV, firmware). All 10 consistency checks pass:

| Check | Result |
|---|---|
| Height 485.3 mm = 72.8 m ÷ 150 | PASS |
| 610 position rows → all IDs in the parts list | PASS |
| Every sheet part nested exactly `qty` times | PASS |
| LED schedule 62 rows | PASS |
| Firmware pins = Pin_Assignment (12 channels) | PASS |
| Budget 24,809 identical in BOM, Final Report and Presentation; GATE05 report matches | PASS |
| Manual has Phases 01–11; every base part ID cited exists | PASS |

## Not delivered or not verified (honest list)
- **No STEP or 3D CAD source file.** There is no CAD kernel in this environment; STL and DXF are provided instead.
- **Detail sheets are cards, not drawings.** The graphic detail is in SEC-003 and ASM-001/002.
- **Renders are LOD 100 massing views**, not photorealistic.
- **Nothing has been tested on real hardware:** the physical model is not built, the firmware has not run on an ESP32, and the DXFs have not been tested in laser software.
- **Data still graded D/E:** levels, tower size, podium interior, roof steps, terrace, entrance, and prices.
- **Hotel module count:** the model has 208 modules; the published figure is 205.

## Gate result
**Passes.** All 8 gates are complete and the documentation set is consistent across files. The next steps are physical: procurement, a laser test cut, and building Phases 03–11, then Phase 11 records its results against the checklist.

## Addendum (2026-12-12): part-level 3D model
`04_CAD_MODELS/scripts/build_3d_detail.py` builds the model from `Parts_List.csv` and `Part_Positions.csv`, writing to `04_CAD_MODELS/3D/`. Files are GLB in **metres at model size**, so Blender (File → Import → glTF 2.0) needs no scale setting.

**What the model contains:**
- **Podium:** 340 glulam columns and pillars, 4 slabs (F5 concrete), and the lower CLT cores.
- **Transfer level:** brass trusses and grey cladding.
- **Tower:** 270 posts, 16 slabs (concrete at F6/F19/F20/ROOF), corridor and party walls, and the upper CLT cores.
- **Tower facade:** acrylic curtain wall with vinyl mullions on the bay and floor lines, PV band, and parapet.
- **Collections:** objects are grouped as BASE / PODIUM / TRANSFER / TOWER / TOWER_FACADE / PODIUM_FACADE.

**Two files:**

| File | Podium facade |
|---|---|
| `SARA_150_DETAILED.glb` | **As designed.** Opaque 2 mm ply C-WAL, same as the Parts_List. 18 objects, 12,856 triangles. |
| `SARA_150_DETAILED_GLAZED_PODIUM.glb` | **Option (grade D, not in the Parts_List).** Glazing with vertical timber fins (1 × 3 mm, every 13.3 mm = 2.0 m) and timber slab-edge bands. 20 objects, 16,024 triangles. |

**Verification:** both files were imported in Blender 5.3 (`blender_render_check.py`). The bounding box came out as 1.200 × 0.800 × 0.503 m (base −18 mm to TOP 485.3 mm), which is correct. Renders are RENDER_09–11.

**Limits:**
- Fin rhythm and mullion pattern are grade D. The tower mullions follow the Gate 07 engraving guides.
- Podium openings, the entrance and the roof steps are not modelled.
