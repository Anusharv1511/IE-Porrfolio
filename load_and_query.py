# Project 3 Case Study — Cost-per-Unit & OEE Dashboard (SQL-backed)

**Deliverables:**
- `config.yaml` + `generate_data.py` — transparent synthetic-data generator (Part A)
- `sql/schema.sql` + `sql/queries.sql` — the shared schema and all analytical SQL
- `load_and_query.py` — SQLite build → SQL execution → Tableau/Power BI-ready CSV exports → static dashboard render
- `part_b/map_ai4i.py` — public-dataset mapping (Part B)
- `compare_dashboards.py` — side-by-side view of the two cases
- `outputs/` — all query exports (CSV) and dashboard PNGs

**Dashboard tooling note:** Tableau Public / Power BI are not installable in this build environment, so the shipped dashboards are the clearly labeled static fallback (`dashboard_seed.png`, `dashboard_ai4i.png`, `dashboard_side_by_side.png`). The `outputs/*.csv` files are the exact, tidy inputs to rebuild the same views in Tableau or Power BI — one connection, no reshaping.

---

## Part A — Seed case

### 1. OEE methodology

OEE = **Availability × Performance × Quality**, with the textbook definitions:

- **Availability** = run time ÷ planned production time (downtime is the loss)
- **Performance** = (units produced × ideal cycle time) ÷ run time (slow cycles and minor stops are the loss)
- **Quality** = good units ÷ total units (scrap/rework is the loss)

The ideal cycle time is the engineering standard for the constraint: 2,060 s (Facing/Turning), so OEE here measures the line against its bottleneck's best demonstrated pace — the standard constraint-based convention for a serial cell. **Cost per unit** = total daily loaded labor cost ÷ good units.

### 2. How the synthetic dataset was constructed (and why it's synthetic)

The underlying facility study produced verified *rates* (cycle times, 30 flanges/day/cell best-day output, 2 shifts, 5 cells) but not a 90-day operational log — so a daily history was **generated, not observed**, and is labeled synthetic everywhere it appears. All generation rules live in `config.yaml` and `generate_data.py` (seeded RNG, seed = 7, fully reproducible):

- **Calendar:** 90 weekday production days from 2026-03-02.
- **Planned time:** 1,040 net min/cell/day (2 × 9 h paid − 2 × 20 min breaks), matching Project 1's calendar.
- **Downtime:** six causes drawn per cell-day with stated probabilities and uniform duration ranges — including **"Forklift wait,"** which encodes the facility's real, documented constraint of one forklift shared across 5 cells (the same constraint whose layout redesign eliminated 569 s of non-value-added travel per pallet trip).
- **Output:** units = ⌊(run time ÷ 2,060 s) × performance factor⌋, performance ~ Normal(0.98, 0.015) clipped to [0.88, 1.0].
- **Scrap:** Binomial(units, 1.5%).
- **Labor:** 2 operators/cell/shift × 2 shifts × 9 paid h at $23.50/hr loaded (the stated $22–25 assumption's midpoint).

The resulting series averages **139.7 units/day facility-wide (max 144)** — deliberately a few percent below the verified 150/day, because 150 was the *full-availability* rate and the whole point of OEE is that average days carry downtime and performance losses.

### 3. The SQL, in plain language

All metrics are computed **in the database** (SQLite; the SQL is standard enough for Postgres) — pandas only ferries CSVs in and results out. `sql/queries.sql` contains five named queries:

1. **`oee_by_cell_day`** — joins nothing, just computes A, P, Q, and their product for every cell-day straight from the production table.
2. **`oee_daily`** — rolls cells up to a facility day (weighting by planned time so a cell down for maintenance counts proportionally), then a **window function** (`AVG ... OVER (ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)`) adds the rolling 7-day OEE.
3. **`cost_per_unit_daily`** — joins production to labor on (date, cell), divides total labor dollars by good units, and adds a rolling 7-day average plus a rolling 7-day range as a simple variance-analysis signal.
4. **`oee_by_cell`** — period roll-up per cell to show which cell drags the facility.
5. **`downtime_pareto`** — sums minutes by cause and uses a cumulative-sum window function to produce the Pareto's cumulative-% line.

### 4. What the dashboard reveals (seed case)

- **Period OEE = 90.9%** (A 95.8% × P 96.3% × Q 98.6%) — stable around a 91% band, comfortably above the 85% world-class reference line, as expected for a deliberately well-behaved synthetic baseline.
- **Labor cost per good unit averages $30.73** (range $29.58–$32.79). This triangulates cleanly with Project 1: $28.20/unit at the full 150/day rate, drifting up as good output averages ~140 — cost per unit is output-leverage in action.
- **The downtime Pareto's top cause is Forklift wait: 27.2% of all downtime minutes (5,310 min across 390 events)**, ahead of tooling changes (20.8%) and changeovers (20.4%). The top three causes are 68% of downtime. Operationally, that says the highest-value countermeasure is material-handling flow — precisely the conclusion the real facility study reached with its layout redesign, which this synthetic world was built to echo. Unplanned maintenance is fourth in minutes but with only 34 events; it's the long-duration/low-frequency tail that buffer and maintenance strategy should watch.

---

## Part B — Generalization test on a public dataset

### Which dataset and why

**UCI AI4I 2020 Predictive Maintenance Dataset** (10,000 machining records; also distributed on Kaggle as "Machine Predictive Maintenance Classification"). It was chosen over SECOM because it contains explicit, labeled **failure events with five failure modes** (tool wear, heat dissipation, power, overstrain, random) — the raw material a downtime Pareto needs — plus a product-type field usable as a line identifier. It is real published data at a scale (10,000 units) far beyond the hand-collected seed case.

### The mapping (the actual skill on display)

AI4I was never designed for OEE reporting, so fitting it into the fixed Part A schema required documented transformations — the kind of schema-adaptation work every real "plug our messy data into the standard model" task involves:

| AI4I field | Shared-schema field | Transformation / assumption |
|---|---|---|
| `UDI` (sequence) | `prod_date` | No timestamps exist; the 10,000 sequential records are grouped in order into 90 equal "days" (~111 units/day). Sequence order is the only temporal signal available — stated, not hidden. |
| `Type` (L/M/H) | `cell_id` | Three product lines: "Line L/M/H". |
| record count | `units_produced` | Per day-line. |
| `Machine failure` | `units_scrapped` + downtime event | The unit in process at failure is assumed scrapped, and each failure generates one downtime event. |
| `TWF/HDF/PWF/OSF/RNF` | `downtime.cause` + `minutes` | AI4I has no repair durations, so an **assumed MTTR per failure mode** is applied (tool wear 25, heat 45, power 30, overstrain 40, random 35 min). |
| — | `planned_time_min` | **Assumed** 960 min (2 × 8 h) per line-day. |
| — | `ideal_cycle_time_sec` | **Calibrated** per line to the 95th-percentile observed daily rate (standard practice when no engineering time standard exists). Calibrated values: Line L 722 s, Line M 1,368 s, Line H 3,388 s. |
| — | labor | **Stand-in assumption**, clearly stated: 3 operators/line/shift × 2 shifts × 8 h at $23.50/hr loaded. AI4I has no cost fields, so cost-per-unit here demonstrates the *pipeline*, not a finding about the source facility. |

After `map_ai4i.py` writes the three schema-conformant CSVs, **the identical `schema.sql`, `queries.sql`, and `load_and_query.py` run unchanged** — the only differences are file paths and a label.

### What Part B shows that Part A can't

- **The tool is not overfit to one small hand-collected case.** The same five queries produced sensible results on a 10,000-record public dataset with a completely different loss structure: period OEE **73.5%** (A 94.7% × P 80.8% × Q 96.6%) — performance-limited, where the seed case was availability-flavored.
- **The Pareto flips:** the top cause becomes **Heat dissipation failure (37.6% of downtime minutes)**, then overstrain (28.5%) and power (20.7%) — matching AI4I's published failure-mode frequencies (HDF is its most common mode). A maintenance engineer reading this dashboard would target cooling, not forklifts.
- **It surfaces real structure in the data:** the daily view catches a failure-dense stretch around day 39–41 of the sequence (OEE trough of 57.6% on "2020-02-27", cost-per-unit spike to $37.19 the day before) — visible as the dip in the Part B panels of `dashboard_side_by_side.png`. Line H shows the weakest performance component (66%), driven by its low volume against a high calibrated standard — exactly the kind of per-line diagnostic the `oee_by_cell` query exists for.
- **Separation is maintained throughout:** the two cases live in separate databases (`oee_seed.db`, `oee_ai4i.db`), separate CSV exports (`*_seed.csv` vs `*_ai4i.csv`), and separate labeled dashboard columns. Nothing is blended or averaged across them at any point.

---

## How to swap in real facility data

Produce three CSVs matching `sql/schema.sql` — `production.csv` (one row per cell-day), `downtime.csv` (one row per event), `labor.csv` (one row per cell-day) — then:

```
python load_and_query.py --data path/to/your/csvs --db your_facility.db \
    --label "Your facility" --tag yours
```

Every metric, export, and dashboard panel regenerates. If your source data doesn't naturally fit the schema, `part_b/map_ai4i.py` is a worked example of writing the adapter.

## Limitations

- Cost-per-unit covers **labor only**; materials, energy, and depreciation are out of scope (and would slot into the same schema as additional cost tables).
- Part A's data is synthetic — useful for demonstrating the pipeline and for its documented resemblance to the studied facility, but not evidence about that facility's actual OEE.
- Part B's MTTR, planned-time, and labor values are stand-ins; the OEE *levels* there are illustrative, while the *relative* structure (Pareto ordering, per-line comparison, temporal clustering) comes from the real data.
