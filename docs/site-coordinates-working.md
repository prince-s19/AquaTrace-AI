# Site Coordinates Working Table (`DEC-024`, Browser Visual Verification Complete)

- **Date updated**: `2026-12-31`
- **Status**: **All 24 sites visually verified on OpenStreetMap (`z13–z15`) + Google Maps Satellite spot-checks (`#2`, `#3`, `#7`, `#12`)**. Awaiting Prince S's confirmation to promote into `data/reference/sites.csv` (and GloFAS cell / gauge matching in B3).
- **Bounds check (`DEC-025`, `LAT [5.0, 24.5]`, `LON [78.0, 93.0]`)**: **`24 / 24` inside bounds (`0` out of bounds).**
- **5 km buffer overlap check** (Python `3.12` Haversine, `R = 6371.0 km`): **`0` overlapping pairs**. Closest pairs (`< 35 km`):
  - Hooghly ↔ Rasulpur: **`14.1 km`** (no overlap)
  - Gosthani ↔ Visakhapatnam port: **`27.6 km`** (no overlap)
  - Ganjam (Sonapur Beach) ↔ Srikakulam (Baruva Beach): **`31.8 km`** (no overlap)
  - Cauvery (Poompuhar) ↔ Pichavaram: **`33.0 km`** (no overlap)

---

## Final 24 visually verified coordinates

| # | Stratum | Site name | Final Lat (°N) | Final Lon (°E) | Action | Viewer verified | Visual confirmation / audit note |
|---:|---|---|---:|---:|---|---|---|
| 1 | `large_river_mouth` | Hooghly | `21.6806` | `87.9564` | Kept (`OK`) | OSM z13+z11 | Mid-channel estuary water between Purba Medinipur and Sagar Island |
| 2 | `large_river_mouth` | Mahanadi (False Point) | `20.2953` | `86.7108` | Kept (`OK`) | OSM z13 + GMaps Sat | North-bank tip at Mahanadi mouth; satellite confirms active sediment-plume channel |
| 3 | `large_river_mouth` | Godavari (Kakinada) | `16.8313` | `82.3518` | Snapped *(was `16.8313, 82.3367`)* | OSM z15 + GMaps Sat | Bay of Bengal shoreline junction at base of Hope Island / Kakinada Bay spit *(main Gautami mouth ~12–15 km S/SW)* |
| 4 | `large_river_mouth` | Krishna (Machilipatnam) | `15.7350` | `80.9200` | Kept (`OK`) | OSM z13 | Inside main Krishna distributary mouth channel near Nagayalanka |
| 5 | `large_river_mouth` | Subarnarekha | `21.5550` | `87.3919` | Kept (`OK`) | OSM z13 | Nearshore water directly outside Subarnarekha mouth (~1.1 km SSE of constriction) |
| 6 | `large_river_mouth` | Rasulpur | `21.7914` | `87.8908` | Kept (`OK`) | OSM z13 | Exact north-bank shoreline tip at Rasulpur mouth *(replaces Digha, `DEC-024`)* |
| 7 | `estuary_or_creek` | Rushikulya | `19.3980` | `85.0940` | Snapped *(was `19.3778, 85.0708`)* | GMaps Sat + OSM z15 | Dead-center inside active Rushikulya ocean mouth breach near Gokharakuda / Purunabandha |
| 8 | `estuary_or_creek` | Vamsadhara | `18.3419` | `84.1310` | Kept (`OK`) | OSM z13 | Inside Vamsadhara mouth bay/lagoon north of Kalingapatnam |
| 9 | `estuary_or_creek` | Gosthani | `17.8954` | `83.4543` | Kept (`OK`) | OSM z13 | Directly inside Gosthani mouth at Bheemunipatnam |
| 10 | `estuary_or_creek` | Pennar | `14.5790` | `80.1910` | Snapped *(was `14.5833, 80.1333`)* | OSM z15 | Inside Pennar River mouth channel ~120 m west of open Bay of Bengal barrier opening |
| 11 | `estuary_or_creek` | Cauvery (Poompuhar) | `11.1439` | `79.8550` | Kept (`OK`) | OSM z13 | Exact shoreline/mouth at Poompuhar |
| 12 | `estuary_or_creek` | Chilika lagoon mouth | `19.6940` | `85.5645` | Snapped *(was `19.6850, 85.5200`)* | GMaps Sat + OSM z15 | Active ocean breach water at Sea Mouth Point off Manikapatna / Arakhakuda *(exception: lagoon, `DEC-024`)* |
| 13 | `mangrove_coast` | Bidyadhari | `21.9188` | `88.7176` | Snapped *(was `21.9188, 88.6889`)* | OSM z15 | East mangrove bank edge near Sajnekhali WLS / Gosaba. **Note for Prince S**: OSM labels this wide tidal channel *Matla* (~35+ km inland from outer coast) — confirm interior mangrove channel is intended. |
| 14 | `mangrove_coast` | Matla | `21.5812` | `88.7205` | Snapped *(was `21.5511, 88.6403`)* | OSM z15 | Southern outer mangrove shoreline (eastern bank, Sunderbans National Park / Gosaba island) |
| 15 | `mangrove_coast` | Bhitarkanika | `20.7490` | `87.0025` | Snapped *(was `20.7308, 86.8664`)* | OSM z15 | Outer Bay of Bengal mangrove delta shoreline facing Gahirmatha Marine Sanctuary |
| 16 | `mangrove_coast` | Pichavaram | `11.4317` | `79.7808` | Kept (`OK`) | OSM z13 | Inner western backwater creek edge at Pichavaram mangroves |
| 17 | `urban_open_coast` | Visakhapatnam port | `17.6915` | `83.3060` | Snapped *(was `17.6959, 83.2873`)* | OSM z15 | Outer harbour east breakwater / seawall shoreline facing open Bay of Bengal |
| 18 | `urban_open_coast` | Chennai (Ennore) | `13.2516` | `80.3516` | Snapped *(was `13.2516, 80.3268`)* | OSM z15 | Open Bay of Bengal water ~100–120 m SE of Kamarajar / Ennore Port eastern breakwater tip |
| 19 | `urban_open_coast` | Puducherry | `11.9340` | `79.8365` | Snapped *(was `11.9340, 79.8290`)* | OSM z15 | Promenade Beach / Goubert Avenue shoreline directly east of town centre |
| 20 | `urban_open_coast` | Thoothukudi port | `8.7500` | `78.1800` | Kept (`OK`) | OSM z13 | Southern shoreline edge of Thoothukudi port peninsula (`LON_MIN=78.0`, `DEC-025`) |
| 21 | `rural_open_coast` | Ganjam (Sonapur Beach) | `19.1060` | `84.7831` | Snapped *(was `19.1136, 84.7760`)* | OSM z15 | Open sandy Bay of Bengal waterline east of Bahuda / Sonapur barrier spit |
| 22 | `rural_open_coast` | Srikakulam (Baruva Beach) | `18.8815` | `84.5963` | Kept (`OK`) | OSM z13 | Directly on open sandy beach shoreline at Baruva Beach |
| 23 | `rural_open_coast` | Nagapattinam (Velankanni) | `10.6819` | `79.8540` | Snapped *(was `10.6819, 79.8437`)* | OSM z15 | Sandy Velankanni Beach waterline east of town centre |
| 24 | `rural_open_coast` | Puri (Balukhand Beach) | `19.8490` | `86.0550` | Snapped *(was `19.8619, 86.0477`)* | OSM z15 | Open sandy Bay of Bengal waterline south of Balukhand Konark WLS (across NH316) |

---

## Traceability

- All adjusted coordinates were read directly from their `openstreetmap.org/?mlat=...&mlon=...#map=15/...` URLs (and cross-checked on Google Maps Satellite for dynamic mouths `#7` and `#12`) during the `2026-12-31` browser verification session.
- **Dropped / replaced candidates (`DEC-024`)**: Brahmaputra–Meghna (dropped), Paradip (removed from urban), Digha (replaced by Rasulpur).
- **Pending before closing B2**: Prince S confirmation to promote these 24 verified coordinates into `data/reference/sites.csv` (and confirm `#13 Bidyadhari` interior channel note + exact GloFAS cell matching during B3).
