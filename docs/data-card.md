# AquaTrace AI: Ocean Edition — Data Card

- **Version**: `0.2.0` (`2026-12-31`, `DEC-039`)
- **Study window**: `2025-01-01` to `2025-12-31` (`12` monthly snapshots × `24` coastal sites = `288` rows)
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Limitations & Honest Data Boundaries (Read First)

- **No microplastic particle detection**: Sentinel-2 optical imagery cannot detect individual microplastic particles.
- **No in-situ field data yet (`data/field/` = 0 rows)**: All `288` site-month rows are currently **Level 0 (`level_0_proxy`)** uncalibrated optical proxy records — **not** NTU turbidity measurements and **not** particle concentrations.
- **No river gauge access yet (`H4`)**: All `24` sites are honestly recorded as `no_gauge_access` in `release/provenance/*.missing.json`; river discharge comes exclusively from Copernicus **GloFAS v4.0** reanalysis.
- **Cloud loss**: `46` of `288` site-months (`16.0%`) lack a valid cloud-free (`<= 40%`) Sentinel-2 composite and are preserved honestly as `null` — never zero-filled.
- **No evaporation variable in B3 ERA5**: B3 downloaded `2m_temperature`, `10m_u_component_of_wind`, `10m_v_component_of_wind`, and `total_precipitation` (`DEC-036`).
- **Scheduled data, not live**: Freshness is `"Updated monthly (scheduled)"`.

---

## 2. Verified Real Data Sources & Licences (`DEC-018`)

| Source | Provider / Endpoint | Product | Licence / Attribution | Provenance Receipt |
|---|---|---|---|---|
| **Weather** | Copernicus CDS (`cds.climate.copernicus.eu`) | `reanalysis-era5-single-levels-monthly-means` (4 vars) | CC BY 4.0 / C3S licence | `bay_of_bengal_era5_2025-01-01_2025-12-31.provenance.json` (`346,505` B, SHA256 verified) |
| **River discharge** | Copernicus EWDS (`ewds.climate.copernicus.eu`) | `cems-glofas-historical` v4.0 (`avg_dis`, LISFLOOD) | CEMS-FLOODS licence | `bay_of_bengal_glofas_2025-01-01_2025-12-31.provenance.json` (`15,712,699` B, SHA256 verified) |
| **Optical imagery** | Copernicus CDSE STAC + Sentinel Hub Statistical API | `sentinel-2-l2a` (SCL-masked monthly median `B02/B03/B04/B05/B08`) | Contains modified Copernicus Sentinel data (ESA) | 24 `*_s2l2a_stac_*.provenance.json` receipts + `optical_stats_provenance.json` |
| **River gauges** | India-WRIS / GRDC | N/A (`no_gauge_access`) | N/A | 24 `*_gauge_*.missing.json` records |

- **Downloader commit hash**: `489a7f93bae8c09890a8687f9fc4a8abe8239dec` (`DEC-030`).
- **Sites (`24`, visually verified `DEC-028`)**: 6 river mouths, 6 estuaries (Chilika lagoon mouth documented exception, `DEC-024`), 4 mangroves (Bidyadhari tidal bank note, `DEC-028`), 4 urban open coast (including Thoothukudi port, `DEC-025`), 4 rural open coast.

---

## 3. Verified Scientific References (Appendix C only)

- **Biermann, Clewley, Martinez-Vicente & Topouzelis (2020)**, *Scientific Reports* 10:5364, DOI `10.1038/s41598-020-62298-z` *(Verified)*.
- **van Sebille et al. (2020)**, *Environmental Research Letters* 15:023003, DOI `10.1088/1748-9326/ab6d7d` *(Verified)*.
- **Nechad, Ruddick & Park (2010)**, *Remote Sensing of Environment* 114(4):854–866, DOI `10.1016/j.rse.2009.11.022` *(Verified)*.
- **Banik et al. (2024)**, *Environmental Pollution* 342:123036 *(Verified corrected citation)*.

*Excluded unverified prototype references*: Kumar et al. (2022), Xu et al. (2021), Ravi et al. (2018) (`AGENT.md` Section 4).
