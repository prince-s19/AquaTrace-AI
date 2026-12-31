# Site Coordinates Working Table (`DEC-024`)

- **Date updated**: `2026-12-31`
- **Status**: Working file only — **not promoted to `data/reference/sites.csv`**.
- **Rule (`DEC-018`, `DEC-024`)**: Every coordinate below is a **sourced candidate** from public reference pages, kept as **`sourced, imagery check pending`**. Zero rows are marked imagery-checked by Prince S, and zero rows are written into `data/reference/sites.csv` until imagery checks, `LON_MIN` decision for Thoothukudi, and GloFAS grid-cell / gauge matches are approved.

---

## Summary counts & spatial separation check

- Total sites: **24** (`6` river mouths + `6` estuaries + `4` mangroves + `4` urban open coast + `4` rural open coast)
- **`sourced, imagery check pending`**: **24**
- **`imagery-checked by Prince S`**: **0**
- **`needs search`**: **0**
- **5 km buffer overlap check** (Python `3.12` Haversine, `R = 6371.0 km`): **`0` overlapping pairs** across all 24 candidates (closest pair: **Hooghly ↔ Rasulpur = `14.1 km`**, above the `10.0 km` minimum).

### Items remaining for Prince S's approval before promoting to `data/reference/sites.csv`

1. **Thoothukudi port (`8.7500° N, 78.1800° E`) falls outside `LON_MIN = 79.0`** in `data/reference/schema.py` (`0.82°` west, Gulf of Mannar). Approve widening `LON_MIN` (e.g., to `78.0`) and log it in `docs/decision-log.md`.
2. **Imagery check sign-off** for all 24 shoreline points below (especially confirming exact outfall/inlet pixels for **Godavari**, **Chilika**, **Bidyadhari**, and **Bhitarkanika**, and rural open-coast pixels for **Ganjam — Sonapur Beach**, **Srikakulam — Baruva Beach**, **Puri — Balukhand Beach**, and **Nagapattinam — Velankanni**).
3. **`buffer_km`**: Confirm **`5`** km (per Word blueprint v1.0 Section 5.2).
4. **Nearest GloFAS 0.1° grid cell / river gauge + `distance_to_cell_km`**: Compute deterministically from the downloaded GloFAS grid in B3/Phase 1 (or record as pending match during B2 promotion).

---

## Working table (24 sites — all sourced, imagery check pending)

| # | Stratum | Site name | Candidate Lat (°N) | Candidate Lon (°E) | Nearest site (Haversine) | Status | Source (public reference, retrieved `2026-12-31`) | Review / Exception note |
|---:|---|---|---:|---:|---|---|---|---|
| 1 | `large_river_mouth` | Hooghly | `21.6806` | `87.9564` | Rasulpur (`14.1 km`) | sourced, imagery check pending | Prince S (`2026-12-31`); corroborates Wikipedia (`21°40′50″ N, 87°57′23″ E`) | — |
| 2 | `large_river_mouth` | Mahanadi (False Point) | `20.2953` | `86.7108` | Bhitarkanika (`51.1 km`) | sourced, imagery check pending | Prince S (`2026-12-31`); corroborates Wikipedia (`20°17′43″ N, 86°42′39″ E`) | Headland/lighthouse ~`20.33, 86.74` (GeoNames) |
| 3 | `large_river_mouth` | Godavari (Kakinada) | `16.8313` | `82.3367` | Visakhapatnam port (`139.4 km`) | sourced, imagery check pending | Wikipedia (Coringa / Godavari Estuary reference) | Refined from broad delta; spit ref `16.9899, 82.3291` (Sea-Seek) |
| 4 | `large_river_mouth` | Krishna (Machilipatnam) | `15.7350` | `80.9200` | Pennar (`153.4 km`) | sourced, imagery check pending | Wikipedia (`15°44′06″ N, 80°55′12″ E`, near Hamsaladeevi) | — |
| 5 | `large_river_mouth` | Subarnarekha | `21.5550` | `87.3919` | Rasulpur (`57.9 km`) | sourced, imagery check pending | Wikipedia (`21°33′18″ N, 87°23′31″ E`, near Kirtania/Talsari) | — |
| 6 | `large_river_mouth` | Rasulpur | `21.7914` | `87.8908` | Hooghly (`14.1 km`) | sourced, imagery check pending | WaterwayMap (`21°47′29″ N, 87°53′27″ E`, Purba Medinipur) | Replaces Digha (`DEC-024`) |
| 7 | `estuary_or_creek` | Rushikulya | `19.3778` | `85.0708` | Ganjam — Sonapur (`42.7 km`) | sourced, imagery check pending | Briefvoy / Wikimapia (`19°22′40″ N, 85°04′15″ E`, near Potagarh) | Clear of Ganjam (Sonapur Beach) |
| 8 | `estuary_or_creek` | Vamsadhara | `18.3419` | `84.1310` | Srikakulam — Baruva (`77.5 km`) | sourced, imagery check pending | Mapcarta / Wikipedia (`18°20′31″ N, 84°07′52″ E`, Kalingapatnam) | — |
| 9 | `estuary_or_creek` | Gosthani | `17.8954` | `83.4543` | Visakhapatnam port (`28.4 km`) | sourced, imagery check pending | Wikipedia (`17°53′43″ N, 83°27′15″ E`, Bheemunipatnam) | — |
| 10 | `estuary_or_creek` | Pennar | `14.5833` | `80.1333` | Chennai — Ennore (`149.5 km`) | sourced, imagery check pending | Wikipedia (`14°35′00″ N, 80°08′00″ E`, near Utukuru/Nellore) | — |
| 11 | `estuary_or_creek` | Cauvery (Poompuhar) | `11.1439` | `79.8550` | Pichavaram (`33.0 km`) | sourced, imagery check pending | Wikipedia (`11°08′38″ N, 79°51′18″ E`, Poompuhar) | — |
| 12 | `estuary_or_creek` | Chilika lagoon mouth | `19.6850` | `85.5200` | Rushikulya (`58.2 km`) | sourced, imagery check pending | Wikivoyage / Latitude.to (midpoint of `19.66–19.71° N, 85.50–85.54° E`, Satapada/Arakhakuda) | Exception: lagoon, not a true estuary (`DEC-024`); dynamic inlet |
| 13 | `mangrove_coast` | Bidyadhari | `21.9188` | `88.6889` | Matla (`41.2 km`) | sourced, imagery check pending | IWAI (`21°55′07.7″ N, 88°41′20.0″ E`, lower estuary / Matla confluence) | Tidal channel; confirm exact mangrove point |
| 14 | `mangrove_coast` | Matla | `21.5511` | `88.6403` | Bidyadhari (`41.2 km`) | sourced, imagery check pending | IWAI (`21°33′04″ N, 88°38′25″ E`, seaward estuary terminus) | — |
| 15 | `mangrove_coast` | Bhitarkanika | `20.7308` | `86.8664` | Mahanadi (`51.1 km`) | sourced, imagery check pending | Wikipedia (`20°43′51″ N, 86°51′59″ E`, national park reference) | Snap to mangrove shoreline on imagery |
| 16 | `mangrove_coast` | Pichavaram | `11.4317` | `79.7808` | Cauvery (`33.0 km`) | sourced, imagery check pending | Marine Regions / 2markers (`11°25′54″ N, 79°46′51″ E`) | — |
| 17 | `urban_open_coast` | Visakhapatnam port | `17.6959` | `83.2873` | Gosthani (`28.4 km`) | sourced, imagery check pending | Delta Groups / MagicPort (Visakhapatnam Port) | — |
| 18 | `urban_open_coast` | Chennai (Ennore) | `13.2516` | `80.3268` | Pennar (`149.5 km`) | sourced, imagery check pending | Wikipedia (`13°15′06″ N, 80°19′37″ E`, Kamarajar / Ennore Port) | — |
| 19 | `urban_open_coast` | Puducherry | `11.9340` | `79.8290` | Pichavaram (`56.1 km`) | sourced, imagery check pending | Wikipedia (`11°56′02″ N, 79°49′44″ E`, Puducherry coast) | — |
| 20 | `urban_open_coast` | Thoothukudi port | `8.7500` | `78.1800` | Nagapattinam (`281.8 km`) | sourced, imagery check pending | V.O. Chidambaranar Port / VOceanShip (`8.75° N, 78.18° E`) | **Outside `LON_MIN=79.0`** — approve bound widening |
| 21 | `rural_open_coast` | Ganjam (Sonapur Beach) | `19.1136` | `84.7760` | Srikakulam — Baruva (`32.0 km`) | sourced, imagery check pending | Mapcarta (`19°06′49″ N, 84°46′34″ E`, Pati Sonapur Beach) | Moved off Ganjam HQ (`19.38, 85.07`) to avoid Rushikulya overlap; note Bahuda mouth nearby |
| 22 | `rural_open_coast` | Srikakulam (Baruva Beach) | `18.8815` | `84.5963` | Ganjam — Sonapur (`32.0 km`) | sourced, imagery check pending | Wikipedia (`18°52′54″ N, 84°35′47″ E`, Baruva Beach) | Moved off inland Srikakulam HQ (`18.30, 83.90`) |
| 23 | `rural_open_coast` | Nagapattinam (Velankanni) | `10.6819` | `79.8437` | Cauvery (`51.4 km`) | sourced, imagery check pending | Wikipedia (Velankanni coast) | Open coast south of Nagapattinam harbour |
| 24 | `rural_open_coast` | Puri (Balukhand Beach) | `19.8619` | `86.0477` | Chilika (`58.6 km`) | sourced, imagery check pending | Wikipedia (Balukhand–Konark Wildlife Sanctuary coast) | Protected rural shoreline east of Puri town |

---

## Dropped / replaced candidates (for traceability, `DEC-024`)

- **Brahmaputra–Meghna**: dropped (overlaps Hooghly and Sundarbans systems).
- **Paradip**: removed from urban group (about 4–5 km from the Mahanadi mouth).
- **Digha**: replaced by Rasulpur river mouth.
