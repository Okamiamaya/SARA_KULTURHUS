# GATE 01 — Research Approval (Sara Kulturhus 1:150)

Data: `Reference_Database.csv` (R001–R022). Grades: A = official, B = professional publication, C = derived, D = model assumption.

## 1. Confirmed building composition
| Part | Levels | Structure (source grade A unless noted) |
|---|---|---|
| Cultural centre (podium) | F1–F4 | Glulam columns/beams, CLT cores + shear walls; south foyer glulam trusses with steel tie rods |
| Transfer / plant | F5–F6 | Steel trusses on glulam pillars carry the hotel; concrete slabs (acoustic) |
| The Wood Hotel modules | F6–F18 | 205 prefab CLT room modules (B), glulam post at each corner, loads to N + S CLT cores |
| Top floors | F19–F20 + roof | Concrete slabs added as mass against wind sway; F20 spa with black PV facade |
| North terrace | F4 | Pine decking, glulam pergola |

So the building is **not all timber**. The model has to show steel at F5 and concrete at F5–6, F19, F20 and the roof.

## 2. Photo reference sources (IMG IDs; links only, images not downloaded)
| IMG | Source | Views | Use |
|---|---|---|---|
| IMG001 | [designboom 2021](https://www.designboom.com/architecture/white-arkitekter-tallest-timber-building-completed-skelleftea-sweden-09-08-2021/) | Exterior day/night, interior | Elevations, lighting |
| IMG002 | [Dezeen 2021](https://www.dezeen.com/2021/10/08/sara-kulturhus-skelleftea-sweden-white-arkitekter/amp/) | Exterior, foyer | Elevations, interior |
| IMG003 | [Archello project](https://archello.com/project/sara-cultural-centre) | Gallery + some drawings | Plans/sections if present |
| IMG004 | [Archello CLT detail](https://archello.com/news/detail-clt-structure-of-the-sara-cultural-centre-skelleftea) | Structural detail | DT-001/002/006 |
| IMG005 | [Metropolis](https://metropolismag.com/projects/sara-kulturhus-mass-timber/) | Tower vs podium | Massing |
| IMG006 | [e-architect](https://www.e-architect.com/sweden/sara-cultural-centre-in-skelleftea) | Mixed | Cross-check |
| IMG007 | [Domus](https://domusweb.it/en/architecture/gallery/2021/10/26/sara-kulturhus-worlds-second-tallest-wooden-skyscraper-in-sweden.html) | Gallery | Cross-check |

None of these images are scale drawings. Any dimension taken from them is grade C.

## 3. Gate check
**Done:** core facts, structural system map, material locations, lift and core layout, source list, photo sources.

**Open (blocks Gate 02):**
1. ~~Height conflict~~ **RESOLVED 2026-12-10:** master height = **72.8 m (CTBUH) → 485.3 mm** at 1:150. The ~75 m figure is kept only as a cross-check. Revisit only if an official section drawing is found.
2. **No published footprint, grid or floor heights.** *Fix:* get the footprint from Lantmäteriet or OpenStreetMap, floor heights from the height ÷ floor-band count, and the module width from the façade bay count (grade C). Ask White Arkitekter, Skellefteå kommun (bygglov drawings are public records in Sweden) or Derome for drawings, which would be grade A.
3. whitearkitekter.com refused automated fetch (403). The project page needs to be checked by hand.

**Result:** Gate 01 passes with conditions. Facts are enough to start Gate 02, but no plan dimension may be marked A until drawings are found.

**Next (Gate 02):** derive the footprint and floor levels, build the Dimension Schedule (real → 1:150, grade, fabrication size).
