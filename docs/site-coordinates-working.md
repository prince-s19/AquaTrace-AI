# Site Coordinates Working Table (`DEC-024`)

- **Date**: `2026-12-31`
- **Status**: Working file only — **not promoted to `data/reference/sites.csv`**.
- **Rule (`DEC-018`, `DEC-024`)**: Do not enter invented or unchecked coordinates into `data/reference/sites.csv`. Every coordinate must carry its upstream source and pass satellite imagery verification before promotion.

---

## Summary counts

- Total sites: **24** (`6` river mouths + `6` estuaries + `4` mangroves + `4` urban open coast + `4` rural open coast)
- **`sourced, imagery check pending`**: **2** (Hooghly, Mahanadi False Point)
- **`needs search`**: **22**

> **Bounds heads-up (not changed yet)**: `data/reference/schema.py` currently uses screening longitude bounds `[79.0, 93.0]`. Once **Thoothukudi port** has a sourced coordinate verified, check whether `LON_MIN` needs widening (logged in `docs/decision-log.md`) to include the Gulf of Mannar coast cleanly. Do not edit validator bounds until the sourced coordinate is confirmed.

---

## Working table (24 sites)

| # | Stratum | Site name | Latitude | Longitude | Status | Source | Exception / Note |
|---:|---|---|---:|---:|---|---|---|
| 1 | `large_river_mouth` | Hooghly | `21.6806` | `87.9564` | sourced, imagery check pending | Supplied by Prince S (`2026-12-31`); upstream source URL/record to attach before promotion | — |
| 2 | `large_river_mouth` | Mahanadi (False Point) | `20.2953` | `86.7108` | sourced, imagery check pending | Supplied by Prince S (`2026-12-31`); upstream source URL/record to attach before promotion | — |
| 3 | `large_river_mouth` | Godavari (Kakinada) | — | — | needs search | — | — |
| 4 | `large_river_mouth` | Krishna (Machilipatnam) | — | — | needs search | — | — |
| 5 | `large_river_mouth` | Subarnarekha | — | — | needs search | — | — |
| 6 | `large_river_mouth` | Rasulpur | — | — | needs search | — | Replaces Digha (`DEC-024`) |
| 7 | `estuary_or_creek` | Rushikulya | — | — | needs search | — | — |
| 8 | `estuary_or_creek` | Vamsadhara | — | — | needs search | — | — |
| 9 | `estuary_or_creek` | Gosthani | — | — | needs search | — | — |
| 10 | `estuary_or_creek` | Pennar | — | — | needs search | — | — |
| 11 | `estuary_or_creek` | Cauvery (Poompuhar) | — | — | needs search | — | — |
| 12 | `estuary_or_creek` | Chilika lagoon mouth | — | — | needs search | — | Exception: lagoon, not a true estuary (`DEC-024`) |
| 13 | `mangrove_coast` | Bidyadhari | — | — | needs search | — | — |
| 14 | `mangrove_coast` | Matla | — | — | needs search | — | — |
| 15 | `mangrove_coast` | Bhitarkanika | — | — | needs search | — | — |
| 16 | `mangrove_coast` | Pichavaram | — | — | needs search | — | — |
| 17 | `urban_open_coast` | Visakhapatnam port | — | — | needs search | — | — |
| 18 | `urban_open_coast` | Chennai (Ennore) | — | — | needs search | — | — |
| 19 | `urban_open_coast` | Puducherry | — | — | needs search | — | — |
| 20 | `urban_open_coast` | Thoothukudi port | — | — | needs search | — | Urban 4th port (`DEC-024`); check `LON_MIN` once sourced |
| 21 | `rural_open_coast` | Ganjam | — | — | needs search | — | — |
| 22 | `rural_open_coast` | Srikakulam | — | — | needs search | — | — |
| 23 | `rural_open_coast` | Nagapattinam | — | — | needs search | — | — |
| 24 | `rural_open_coast` | Puri | — | — | needs search | — | Rural 4th site (`DEC-024`) |

---

## Dropped / replaced candidates (for traceability, `DEC-024`)

- **Brahmaputra–Meghna**: dropped (overlaps Hooghly and Sundarbans systems).
- **Paradip**: removed from urban group (about 4–5 km from the Mahanadi mouth).
- **Digha**: replaced by Rasulpur river mouth.
