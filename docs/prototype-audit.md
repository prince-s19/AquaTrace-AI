# Prototype Audit Report (`DEC-006`)

- **Date**: `2026-12-30`
- **Auditor**: Prince S (temporary — all roles, `DEC-008`), assisted by read-only automated checks
- **Scope**: Read-only inspection of prototype files located **outside** the repository in `C:\Users\Prince S\Downloads\`. No prototype files were copied into the repository and no prototype code or data was modified or executed.
- **Files inspected**:
  1. `C:\Users\Prince S\Downloads\aquatrace_ocean_ai_main (2).ipynb` (SHA-256 prefix `0a57e02c58cc`, 25 cells, latest of 3 copies; earlier copies `aquatrace_ocean_ai_main.ipynb` [`187876a69e7d`, 16 cells] and `aquatrace_ocean_ai_main (1).ipynb` [`a6ae8d469a3c`, 21 cells] also checked for existence)
  2. `C:\Users\Prince S\Downloads\aquatrace_data-20260825T105324Z-1-001.zip` (8 CSV files under `aquatrace_data/raw_discharge/`, `raw_satellite/`, `raw_weather/`)
  3. `C:\Users\Prince S\Downloads\AquaTrace_AI_Project_Phase_1_Report.docx` (618 non-empty paragraphs)
  4. `C:\Users\Prince S\Downloads\AquaTrace_AI_Ocean_Edition_Final (2).docx` (137 non-empty paragraphs)
  - *Note*: `C:\Users\Prince S\Downloads\Project_phase_1_report.docx` was also checked and found to be an unrelated project report ("MindGuard AI — BERT + BiLSTM Powered", P1348); excluded from findings.

> **Line-number convention**: Notebook findings give both the **code cell + source line** (`Cell N:L###`) and the **raw JSON line** in `aquatrace_ocean_ai_main (2).ipynb` (`raw L####`). Report findings give the **non-empty paragraph index** (`P###`).

---

## 1. Provenance, randomness, and hardcoding

### 1.1 Simulated / randomly generated weather labelled as ERA5

| File & location | Finding |
|---|---|
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 4:L031–L039` | Queries `ECMWF/ERA5/MONTHLY` mean into `stats`, then **never uses `stats`**. |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 4:L048–L060` (`raw L668`) | Generates `temp`, `rainfall`, and `wind` from hardcoded seasonal templates plus `np.random.normal(...)` noise (e.g., `temp = 28 + np.random.normal(0, 1)`, `rainfall = 300 + np.random.normal(0, 50)`, `wind = 8 + np.random.normal(0, 1)`). |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 4:L067` (`raw L685`) | Generates `'humidity_percent': 70 + np.random.normal(0, 5)`. |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 4:L071–L072` | Stamps those random values as `'source': 'ERA5 Reanalysis (Copernicus Climate Change Service)'` and `'data_verified': True`. |

### 1.2 Hardcoded river discharge values labelled as USGS / government records

| File & location | Finding |
|---|---|
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 3:L018–L040` (`raw L480`) | Hardcodes `typical_range` tuples for 3 rivers (`ganges: (2000, 15000)`, `brahmaputra: (3000, 20000)`, `mahanadi: (1000, 15000)`). |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 3:L047–L058` (`raw L508`) | Computes `avg_discharge = np.mean(river_info['typical_range'])` (comment: `"Since live API access is limited, use published real data ranges"`), with no API call made. |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 12:L153–L159` | Hardcodes `discharge_data` for 5 sites (`sundarbans: 20000`, `visakhapatnam: 8000`, `digha: 8500`, `chennai: 0`, `mumbai: 0`) and prints `"verified"` (`L174`). |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 12:L180–L185` | Hardcodes single global weather constants (`temperature: 27.89`, `rainfall: 152.5`, `wind_speed: 7.30`, `humidity: 70.09`) and prints `"verified"` (`L193`). |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 16:L019, L029, L039` | Hardcodes discharge for 3 added sites (`kochi: 2000`, `paradip: 6000`, `sundarbans_north: 15000`). |

### 1.3 Hardcoded satellite values & silent zero-defaults

| File & location | Finding |
|---|---|
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 12:L096–L102` & `L132–L145` | Replaces `None` / extraction exceptions with `0` for `NDVI`, `NDWI`, `Turbidity`, `B4`, `B3`, `B2` (producing silent zero observations). |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 16:L001, L014–L045` (`raw L3990`) | Comment explicitly reads `# CELL 17: ADD 3 NEW LOCATIONS (No GEE needed - calculated from patterns)`. Hardcodes `ndvi`, `ndwi`, and `turbidity` for `kochi`, `paradip`, and `sundarbans_north`. |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 16:L097–L107` (`raw L4095`) | Hardcodes original 5 sites (`Sundarbans`, `Visakhapatnam`, `Digha`, `Chennai`, `Mumbai`); 4 of 5 have `0.0` for `ndvi`, `ndwi`, and `turbidity`. |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 20:L013–L027` (`raw L5697, L5699`) | Hardcodes all 8 sites (`ndvi_sentinel2`, `ndwi_sentinel2`, `turbidity_index`, `discharge_m3s`, `risk_score`). Seven of eight sites have `0.0` for all three satellite indices, yet `L074` prints `"Synthetic data: NONE (0%)"` and `L056` prints `"Status: 100% REAL"`. |

### 1.4 External archive CSVs (`aquatrace_data-20260825T105324Z-1-001.zip`)

| Archive file | Rows | Provenance columns | Observation |
|---|---:|---|---|
| `aquatrace_data/raw_discharge/ganges_discharge.csv` | 366 | **None** (`[]`) | Identical microsecond timestamp on every row (`2025-08-24 08:58:27.823851` to `2026-08-24 08:58:27.823851`), indicating script-generated date index rather than gauge records. |
| `aquatrace_data/raw_discharge/brahmaputra_discharge.csv` | 366 | **None** | Same pattern (`08:59:38.805032`). |
| `aquatrace_data/raw_discharge/mahanadi_discharge.csv` | 366 | **None** | Same pattern (`09:00:39.743965`). |
| `aquatrace_data/raw_weather/bay_of_bengal_weather.csv` | 366 | **None** (`[]`) | Identical microsecond timestamp (`09:24:11.300159`) at single point `(20.0, 88.0)`. |
| `aquatrace_data/raw_satellite/coastal_water_quality.csv` | 1,830 | **None** (`[]`) | Daily rows across 5 sites (`chennai`, `digha`, `mumbai`, `sundarbans`, `visakhapatnam`), matching 366 days × 5 sites (implausible for optical cloud-free Sentinel-2, which has ~5-day revisit). |
| `aquatrace_data/raw_satellite/ocean_currents.csv` | 1,830 | **None** | Identical microsecond timestamp (`09:27:41.873371`). |

---

## 2. Target leakage and ceiling clipping

### 2.1 Deterministic target reconstruction (leakage)

| File & location | Finding |
|---|---|
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 6:L053–L057` (`raw L988`) | Defines target as `microplastic_risk_score = (water_turbidity_score * 40) + (transport_potential / transport_potential.max() * 35) + (monsoon_intensity * 25)`. |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 6:L063–L065` & `Cell 7:L022–L027` | Includes **all three** target-defining inputs (`water_turbidity_score`, `transport_potential`, `monsoon_intensity`) inside `feature_cols` passed directly to `XGBRegressor`. |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 12:L255–L263` (`raw L3017`) | Computes `risk_score` directly via the same deterministic formula (`40% turbidity + 35% transport + 25% monsoon`) clipped to `[0, 120]`, **without calling any trained ML model** despite printing `"STEP 7: RUN XGBOOST MODEL"` (`L237`). |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 16:L061–L071` | Recomputes target with the same formula using constant `wind_speed = 7.3` and `rainfall = 152.5` (`monsoon_intensity = 1.525`). |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 17:L024–L033` | Feeds `water_turbidity_score`, `transport_potential`, and constant `monsoon_intensity` (`152.5 / 100`) into `X` to predict `y = df['risk_score']`. |

### 2.2 Ceiling clipping at `120.0` (`5 of 8` sites)

From `aquatrace_ocean_ai_main (2).ipynb` `Cell 17 Out 4:O041–O048` and `Cell 20:L022` (`raw L5699`):

| Site | `risk_score` (Cell 17 CSV) | `risk_score` (Cell 20 hardcoded) | Clipped at ceiling `120.0`? |
|---|---:|---:|---|
| `Sundarbans` | `120.0` | `120.0` | **Yes** |
| `Visakhapatnam` | `120.0` | `120.0` | **Yes** |
| `Digha` | `120.0` | `120.0` | **Yes** |
| `Sundarbans_North` | `120.0` | `120.0` | **Yes** |
| `Paradip` | `120.0` | `120.0` | **Yes** |
| `Kochi` | `106.8` | `109.2` | No *(internal mismatch: `106.8` vs `109.2`)* |
| `Chennai` | `58.1` | `58.1` | No |
| `Mumbai` | `58.1` | `58.1` | No *(note: Arabian Sea coast, outside Bay of Bengal scope)* |

- **Count at ceiling `120.0`**: **`5` of `8` sites** (`62.5%`). The scale cannot rank those five sites.
- **Scale inconsistency**: Code prints `"/100"` labels (`Cell 6:L060`, `Cell 12:L245`, `Cell 13:L188`) while clipping at `120.0`.

---

## 3. Environment and validation audit

### 3.1 Python & library version mismatches

| Source | Stated version / environment |
|---|---|
| `aquatrace_ocean_ai_main (2).ipynb` `Cell 17 Out 1/3/5` (`raw L4197–L4205`) | **Actual runtime**: **Python `3.13`** (`/usr/local/lib/python3.13/dist-packages/sklearn/metrics/_regression.py:1266`). Exact library versions (`xgboost`, `scikit-learn`, `pandas`, `numpy`) are **not printed or locked** in notebook outputs. |
| `AquaTrace_AI_Project_Phase_1_Report.docx`, Table 4.2 (`P285`) | States **Python `3.13` (Google Colab runtime)**; lists library names only (`XGBoost`, `scikit-learn`, `ee`, `pandas`, `NumPy`, `Matplotlib`, `Seaborn`, `Plotly`, `requests`) without version numbers. |
| `AquaTrace_AI_Ocean_Edition_Final (2).docx` (`P68`) | States **`Python 3.10`**, `XGBoost 2.0`, `Pandas 2.0`, `NumPy 1.24`, `Scikit-learn 1.3` — **conflicts** with the actual Python `3.13` runtime traceback. |
| `aquatrace_ocean_ai_main (2).ipynb` `Cell 15:L131, L179` | Template `setup.py` / `requirements.txt` states `python_requires=">=3.9"` and `xgboost>=1.7.0` (unpinned). |

### 3.2 Undefined metrics (`LOOCV` single-point `R²`) & in-sample evaluation bugs

| File & location | Finding |
|---|---|
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 17:L040–L041` | Fits `StandardScaler` on the **entire** dataset `X` before cross-validation (preprocessing leakage). |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 17:L064` (`raw L4436`) | Calls `cross_val_score(model, X_scaled, y, cv=loo, scoring='r2')` with `LeaveOneOut()`. Single-point folds cannot define `R²`. Output emits **24 `UndefinedMetricWarning`s** (8 folds × 3 models: 11 in `Out 1`, 9 in `Out 3`, 4 in `Out 5`, 48 substring occurrences because each warning prints twice). |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 17 Out 4:O015–O031` | Printed comparison table shows **`R² Score: NaN`** for all three models (`Linear Regression`, `Random Forest`, `XGBoost`), **`BEST MODEL: Linear Regression`** (due to `max()` on `NaN` keys), and **`Improvement: +nan%`**. |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 17:L067–L073` & `Cell 18:L042–L047` | Fits on full `(X_scaled, y)` and evaluates **in-sample** (`Linear RMSE=11.0219`, `Random Forest RMSE=6.0228`, `XGBoost RMSE=0.0227`, `MAE=0.0135`), yet `Cell 18:L171–L198` and `Cell 19:L210` claim `"483× better than Linear Regression"` and `"near-zero error on unseen data"`. |
| `aquatrace_ocean_ai_main (2).ipynb`, `Cell 11:L308`, `Cell 12:L271`, `Cell 19:L256`, `Cell 20:L077` | Hardcodes `"R² = 1.000 (100%)"` despite `NaN` in `Cell 17` output. *(Note: `AquaTrace_AI_Project_Phase_1_Report.docx` `P494` already acknowledged that single-point LOOCV `R²` does not support `1.000`.)* |

---

## 4. Citation metadata verification (against Word blueprint v1.0 Appendix C & `AGENT.md` Section 4)

> Per `AGENT.md` Section 3 Rule 10, no reference may be cited in this rebuild unless verified against its DOI or a publisher record.

### 4.1 Citations flagged as unfindable or wrong metadata (`DO NOT CITE` as written)

| Prototype report location | Citation in prototype report | Status vs. Appendix C / `AGENT.md` Section 4 |
|---|---|---|
| `Ocean_Edition_Final (2).docx` `P122` | R. Kumar et al. (2022), *J. Hazard. Mater.*, vol. 421, p. 126788 | **Not found** (`AGENT.md` Section 4) — **do not cite**. |
| `Ocean_Edition_Final (2).docx` `P133` | H. Xu et al. (2021), *Environ. Sci. Technol.*, vol. 55, no. 16, pp. 11271–11281 | **Not found** (`AGENT.md` Section 4) — **do not cite**. |
| `Ocean_Edition_Final (2).docx` `P135` | K. Ravi et al. (2018), *Ocean Sci.*, vol. 14, no. 2, pp. 251–269 | **Not found** (`AGENT.md` Section 4) — **do not cite**. |
| `Ocean_Edition_Final (2).docx` `P123` | P. Banik et al. (2024), *Environ. Pollut.*, **vol. 348, p. 118235** | **Incorrect volume/page** (`AGENT.md` Section 4). Correct record in Appendix C (and `STUDENT_PROJECT_LITERATURE_SURVEY_AquaTrace_AI.docx` `P72–P73`): **`Environmental Pollution 342:123036`**. |

### 4.2 Other references in `AquaTrace_AI_Project_Phase_1_Report.docx` (`P605–P618`)

| Report ref | Reference | Appendix C status (Word blueprint v1.0, p. 26) |
|---|---|---|
| `[1]` `P606` | Jambeck et al. (2015), *Science* 347(6223):768–771 | **To verify** |
| `[2]` `P607` | Eriksen et al. (2014/2015), 5 trillion plastic pieces | Not listed in Appendix C — verify DOI before citing |
| `[3]` `P608` | Rochman et al., *Rethinking microplastics as a diverse contaminant suite* | Not listed in Appendix C — verify DOI before citing |
| `[4]` `P609` | Drusch et al. (2012), *Remote Sens. Environ.* 120:25–36 | **To verify** |
| `[5]` `P610` | Rouse et al. (1974), ERTS Symposium, NASA SP-351 | Not listed in Appendix C — verify record before citing |
| `[6]` `P611` | McFeeters (1996), *Int. J. Remote Sens.* 17(7):1425–1432 | **To verify** |
| `[7]` `P612` | Gorelick et al. (2017), *Remote Sens. Environ.* 202:18–27 | Not listed in Appendix C — verify DOI before citing |
| `[8]` `P613` | Breiman (2001), *Machine Learning* 45(1):5–32 | **To verify** |
| `[9]` `P614` | Chen & Guestrin (2016), *KDD ’16*, pp. 785–794 | **To verify** |
| `[10]` `P615` | Kohavi (1995), *IJCAI ’95*, pp. 1137–1145 | Not listed in Appendix C — verify record before citing |
| `[11]` `P616` | Hersbach et al. (2020), *Q. J. R. Meteorol. Soc.* 146:1999–2049 | **To verify** |
| `[12]` `P617` | USGS NWIS (`waterdata.usgs.gov`) | Data portal (not applicable as peer-reviewed citation) |
| `[13]` `P618` | Copernicus C3S ERA5 (`cds.climate.copernicus.eu`) | Data portal (pair with Hersbach et al. 2020 once verified) |

### 4.3 Additional references in `Ocean_Edition_Final (2).docx` (`P119–P137`) not in Appendix C

Hossain et al. (2020, `P119`), Jamal et al. (`P120`), Al Nahian et al. (`P121`), Ghosh et al. (2021, `P124`), Sunitha et al. (`P125`), Koelmans et al. (2018, `P128`), Van Cauwenberghe & Janssen (2014, `P129`), Mishra & Rath (2018, `P134`), Friedman et al. (2009, `P137`). **None of these are in Appendix C**; do not carry them into the rebuild unless individually verified against publisher records / DOIs.

---

## 5. Summary of required safeguards for the rebuild (B2–B10)

Every fault above maps to a mandatory test or gate in the rebuild:
1. **Simulation / RNG guard** (`B6/B10`): Blocks any `np.random` / `random` / seasonal template in data-producing code.
2. **Provenance requirement** (`B3`): Every raw file carries checksum, URL, retrieval timestamp, licence, and product version; zero hardcoded satellite/discharge dicts; zero silent zero-fallback on failed extraction.
3. **Target & scale separation** (`B7/B10`): Documented target ladder (Levels 0, 1, 2); no arbitrary `120.0` ceiling with `"/100"` labels; rank tie/saturation check.
4. **Leakage audit gate** (`B6/B10`): Blocks any predictor that deterministically reconstructs the target; preprocessing (`StandardScaler`, etc.) fitted strictly inside each CV training fold.
5. **Spatial validation & honest metrics** (`B8`): Spatial block CV primary; LOOCV aggregated errors only (never per-fold `R²`); exact commit hash + Colab run record (`DEC-013`).
6. **Version pins & locks** (`B1`, done): Python `3.12.10` and Node.js `v26.15.1` pinned and verified; every library locked with hashes.
7. **Citation verification** (ongoing): Strictly follow verified Appendix C records; ban Kumar (2022), Xu (2021), and Ravi (2018); use `Banik et al. (2024), Environ. Pollut. 342:123036`.
