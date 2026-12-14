# GATE 02: Dimension Approval

Files:
- `Dimension_Schedule.csv`: D, L and M rows giving the real size, the 1:150 size, source, grade and the adopted model size
- `04_CAD_MODELS/DXF/SARA_150_FOOTPRINT.dxf` and `.csv`: building outline at 1:150 in mm, long axis on X

## Key numbers (1:150)
| Item | Real | Model | Grade |
|---|---|---|---|
| Height | 72.8 m | **485.3 mm** | B (master) |
| Footprint | 121.3 × 59.1 m | **808 × 394 mm** | C (OSM) |
| Podium F1–F4 | 19.0 m | 126.7 mm | D |
| Hotel stack F6–F18 | 13 × 3.1 m | 13 × 20.7 mm | D |
| Base board | 180 × 120 m | **1200 × 800 mm** | D (model decision) |

The level stack adds up to exactly 72.8 m (485.3 mm); see the CHK row.

## Problems found and fixes
1. **OSM tags the building height as 80 m.** It is rejected and has no effect on the master height of 72.8 m.
2. **No tower footprint has been published.** The D estimate is about 40 × 18 m (267 × 120 mm). **RESOLVED 2026-12-10 (user decision):** the 267 × 120 mm estimate is adopted. It stays grade D and is labelled "estimated" on every drawing. Because the tower is a separate module, it can be rebuilt later if measured dimensions arrive.
3. **All floor-to-floor heights are D assumptions** chosen to add up to 72.8 m. Fix: count the façade bands in a straight-on elevation photo and scale them to 72.8 m (grade C) before cutting any parts.
4. **Member sizes (slab, CLT, glulam, mullion) are D.** The fabrication sizes are already chosen to meet minimum workable thickness, and each oversize is recorded in the schedule.
5. **The DXF is a minimal R12 polyline.** It is valid by the DXF spec but has not been opened in a CAD app here. The CSV of vertices is the fallback.

## Gate result
**Passes with conditions.** Plan dimensions are fixed (C) and the height is fixed (B). The tower footprint and the measurements from façade photos must be confirmed before Gate 03 drawings are drawn to final.

**Next (Gate 03):** massing model and GA plans, elevations and sections built on these numbers.
