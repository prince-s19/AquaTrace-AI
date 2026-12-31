# Site Coordinates Working Table (`DEC-024`)

- **Date updated**: `2026-12-31`
- **Status**: Working file only — **not promoted to `data/reference/sites.csv`**.
- **Rule (`DEC-018`, `DEC-024`)**: Every coordinate below is a **sourced candidate** from public reference pages, kept as **`sourced, imagery check pending`**. Zero rows are marked imagery-checked by Prince S, and zero rows are written into `data/reference/sites.csv` until imagery checks, exact shoreline snapping, and GloFAS grid-cell / gauge matches are completed.

---

## Summary counts

- Total sites: **24** (`6` river mouths + `6` estuaries + `4` mangroves + `4` urban open coast + `4` rural open coast)
- **`sourced, imagery check pending`**: **24**
- **`imagery-checked by Prince S`**: **0**
- **`needs search`**: **0**

---

## Spatial & bounds checks flagged for Prince S before promoting to `sites.csv`

1. **Thoothukudi port (`8.7500° N, 78.1800° E`) falls outside `LON_MIN = 79.0`** in `data/reference/schema.py` (`0.82°` west, Gulf of Mannar). Do not edit `schema.py` silently; approve a new `LON_MIN` (e.g., `78.0`) and log it in `docs/decision-log.md`.
2. **Ganjam HQ (`19.38° N, 85.07° E`) overlaps Rushikulya mouth (`19.3778° N, 85.0708° E`)** (`< 0.5 km` apart). During imagery check, move the **Ganjam rural open coast** point to an open sandy shoreline away from the Rushikulya mouth so 5 km buffers do not overlap.
3. **Srikakulam HQ (`18.30° N, 83.90° E`) is inland** from the coast. During imagery check, snap **Srikakulam rural open coast** onto an open rural beach away from Vamsadhara/Kalingapatnam (`18.3419° N, 84.1310° E`).
4. **Godavari (Kakinada) (`~16.72° N, 81.85° E` delta reference)** has multiple distributaries (`16°43′–16°58′ N, 81°45′–82°15′ E`). Pin one specific main outfall on Sentinel-2 imagery.
5. **Bidyadhari (`21.9188° N, 88.6889° E` / `22.1478° N, 88.7386° E`)** is an inner tidal channel merging into the Matla/Raimangal estuarine network rather than an open-sea mouth; confirm which mangrove-channel point to monitor.
6. **Puri coast (`19.81° N, 85.83° E`)**: town-level reference; snap to a rural shoreline stretch outside the main urban beach if intended as rural open coast.
7. **Chilika lagoon mouth (`~19.66°–19.71° N, 85.50°–85.54° E`)**: tidal inlet shifts dynamically; pin against the current Sentinel-2 scene.

---

## Working table (24 sites — all sourced, imagery check pending)

| # | Stratum | Site name | Candidate Lat (°N) | Candidate Lon (°E) | Status | Source (public reference, retrieved `2026-12-31`) | Review / Exception note |
|---:|---|---|---:|---:|---|---|---|
| 1 | `large_river_mouth` | Hooghly | `21.6806` | `87.9564` | sourced, imagery check pending | Prince S (`2026-12-31`); corroborates Wikipedia (`21°40′50″ N, 87°57′23″ E`) | — |
| 2 | `large_river_mouth` | Mahanadi (False Point) | `20.2953` | `86.7108` | sourced, imagery check pending | Prince S (`2026-12-31`); corroborates Wikipedia (`20°17′43″ N, 86°42′39″ E`) | Headland/lighthouse ~`20.33, 86.74` (GeoNames) |
| 3 | `large_river_mouth` | Godavari (Kakinada) | `16.7200` | `81.8500` | sourced, imagery check pending | Wikipedia (Godavari River delta outfall reference) | Pin exact main distributary mouth on imagery |
| 4 | `large_river_mouth` | Krishna (Machilipatnam) | `15.7350` | `80.9200` | sourced, imagery check pending | Wikipedia (`15°44′06″ N, 80°55′12″ E`, near Hamsaladeevi) | — |
| 5 | `large_river_mouth` | Subarnarekha | `21.5550` | `87.3919` | sourced, imagery check pending | Wikipedia (`21°33′18″ N, 87°23′31″ E`, near Kirtania/Talsari) | — |
| 6 | `large_river_mouth` | Rasulpur | `21.7914` | `87.8908` | sourced, imagery check pending | WaterwayMap (`21°47′29″ N, 87°53′27″ E`, Purba Medinipur) | Replaces Digha (`DEC-024`); ~14 km from Hooghly |
| 7 | `estuary_or_creek` | Rushikulya | `19.3778` | `85.0708` | sourced, imagery check pending | Briefvoy / Wikimapia (`19°22′40″ N, 85°04′15″ E`, near Potagarh) | Overlaps Ganjam HQ if unshifted |
| 8 | `estuary_or_creek` | Vamsadhara | `18.3419` | `84.1310` | sourced, imagery check pending | Mapcarta / Wikipedia (`18°20′31″ N, 84°07′52″ E`, Kalingapatnam) | — |
| 9 | `estuary_or_creek` | Gosthani | `17.8954` | `83.4543` | sourced, imagery check pending | Wikipedia (`17°53′43″ N, 83°27′15″ E`, Bheemunipatnam) | — |
| 10 | `estuary_or_creek` | Pennar | `14.5833` | `80.1333` | sourced, imagery check pending | Wikipedia (`14°35′00″ N, 80°08′00″ E`, near Utukuru/Nellore) | — |
| 11 | `estuary_or_creek` | Cauvery (Poompuhar) | `11.1439` | `79.8550` | sourced, imagery check pending | Wikipedia (`11°08′38″ N, 79°51′18″ E`, Poompuhar) | — |
| 12 | `estuary_or_creek` | Chilika lagoon mouth | `19.6850` | `85.5200` | sourced, imagery check pending | Wikivoyage / Latitude.to (midpoint of `19.66–19.71° N, 85.50–85.54° E`, Satapada/Arakhakuda) | Exception: lagoon, not a true estuary (`DEC-024`); dynamic inlet |
| 13 | `mangrove_coast` | Bidyadhari | `21.9188` | `88.6889` | sourced, imagery check pending | IWAI (`21°55′07.7″ N, 88°41′20.0″ E`, lower estuary / Matla confluence) | Tidal channel; confirm exact mangrove point |
| 14 | `mangrove_coast` | Matla | `21.5511` | `88.6403` | sourced, imagery check pending | IWAI (`21°33′04″ N, 88°38′25″ E`, seaward estuary terminus) | — |
| 15 | `mangrove_coast` | Bhitarkanika | `20.7308` | `86.8664` | sourced, imagery check pending | Wikipedia (`20°43′51″ N, 86°51′59″ E`, national park reference) | Snap to mangrove shoreline on imagery |
| 16 | `mangrove_coast` | Pichavaram | `11.4317` | `79.7808` | sourced, imagery check pending | Marine Regions / 2markers (`11°25′54″ N, 79°46′51″ E`) | — |
| 17 | `urban_open_coast` | Visakhapatnam port | `17.6959` | `83.2873` | sourced, imagery check pending | Delta Groups / MagicPort (Visakhapatnam Port) | — |
| 18 | `urban_open_coast` | Chennai (Ennore) | `13.2516` | `80.3268` | sourced, imagery check pending | Wikipedia (`13°15′06″ N, 80°19′37″ E`, Kamarajar / Ennore Port) | — |
| 19 | `urban_open_coast` | Puducherry | `11.9340` | `79.8290` | sourced, imagery check pending | Wikipedia (`11°56′02″ N, 79°49′44″ E`, Puducherry coast) | — |
| 20 | `urban_open_coast` | Thoothukudi port | `8.7500` | `78.1800` | sourced, imagery check pending | V.O. Chidambaranar Port / VOceanShip (`8.75° N, 78.18° E`) | **Outside `LON_MIN=79.0`** — approve bound update before promotion |
| 21 | `rural_open_coast` | Ganjam | `19.3800` | `85.0700` | sourced, imagery check pending | Wikipedia (Ganjam HQ reference) | **Overlaps Rushikulya mouth** — shift to rural beach on imagery |
| 22 | `rural_open_coast` | Srikakulam | `18.3000` | `83.9000` | sourced, imagery check pending | Longitude-Latitude-Maps (Srikakulam HQ reference) | **Inland HQ** — snap to rural shoreline on imagery |
| 23 | `rural_open_coast` | Nagapattinam | `10.7700` | `79.8300` | sourced, imagery check pending | Longitude-Latitude-Maps (`10°46′ N, 79°50′ E`) | Verify open-coast pixel away from harbour if intended rural |
| 24 | `rural_open_coast` | Puri | `19.8100` | `85.8300` | sourced, imagery check pending | Longitude-Latitude-Maps (`19°48′ N, 85°49′ E`) | Snap to rural beach stretch outside town |

---

## Dropped / replaced candidates (for traceability, `DEC-024`)

- **Brahmaputra–Meghna**: dropped (overlaps Hooghly and Sundarbans systems).
- **Paradip**: removed from urban group (about 4–5 km from the Mahanadi mouth).
- **Digha**: replaced by Rasulpur river mouth.
