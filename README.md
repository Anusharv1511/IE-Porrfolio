# Industrial Engineering & Operations Analytics Portfolio

Three standalone, re-runnable projects demonstrating headcount modeling, discrete event simulation, and SQL-backed cost/OEE analytics — built around a real, personally-conducted analysis of a 5-cell flange machining facility — plus a **live interactive Streamlit app** that unifies all three.

**🔗 Live app:** `https://<your-app-name>.streamlit.app` *(fill in after deploying — see `project4_streamlit_app/PROJECT_4_APP_GUIDE.md` for the 5-step free deployment)*

> **What this is (and isn't):** These are **independent portfolio projects** built to demonstrate industrial engineering and operations-analytics skills. They are **seeded from a real, personally-conducted facility analysis** (measured cycle times, verified 150 flanges/day output, documented forklift-routing redesign) but **extended with clearly labeled synthetic and public generalized data**. They are **not a claim of professional work product from any employer**, and no employer's proprietary data appears here. The $22–25/hr loaded labor rate is an explicit, adjustable assumption throughout.

**Ground-truth seed data used across all three projects:** 5 identical machining cells × 5 stations in series (Antirust Dip 10 s, Facing/Turning 2,060 s — bottleneck, Drilling 520 s, Deburring 5 s, Shrink Wrap 260 s); 2 shifts/day, 250 production days/year; verified 30 flanges/day/cell = 150/day facility-wide; pallets of 20 large / 35 small flanges; one shared forklift; a layout redesign that eliminated 569 s of non-value-added forklift travel per trip. Every project also accepts arbitrary user-supplied line data via its config file.

---

## Project 1 — Labor & Shift Scaling Model (`project1_labor_shift_scaling/`)

A pandas-based headcount and shift-economics model: given a target daily volume, it computes takt time, identifies the bottleneck, sizes machines and operators per station, and compares 1/2/3-shift structures on total daily labor cost and cost-per-unit. A sensitivity sweep at +10/20/30% demand growth finds the exact volume (**≈172 units/day, +15%**) at which adding a 3rd shift becomes cheaper than running overtime on two. Fully config-driven — swap in any line by editing `config.yaml`.

## Project 2 — Discrete Event Simulation: Capacity & Buffer Sizing (`project2_des_buffer_sizing/`)

A SimPy simulation of the 5-station line with finite inter-station buffers, triangular ±10% cycle-time noise, and 10 replications per scenario across buffer sizes {1, 2, 3, 5, 10}. Finding: the seed line is so imbalanced that buffers add pure WIP with zero throughput gain (Facing/Turning runs at 99.9% utilization and caps output at 30.3/day/cell regardless), so improvement money belongs at the bottleneck — while a second, balanced-line config demonstrates the same code surfacing the classic diminishing-returns buffer curve when balance and variability make buffers matter.

## Project 3 — Cost-per-Unit & OEE Dashboard, SQL-backed (`project3_oee_dashboard/`)

A transparent synthetic 90-day dataset (generation rules fully documented, seeded from the real cycle times) is loaded into SQLite, where pure SQL — including window functions — computes OEE (Availability × Performance × Quality) by day and by cell, labor cost-per-good-unit with rolling 7-day trends, and a downtime Pareto (top cause: **forklift wait, 27.2%**, echoing the facility's real material-handling constraint). Results export as Tableau/Power BI-ready CSVs plus static dashboard renders (the labeled fallback, since neither BI tool is installable in this environment). **Part B is a generalization test:** the UCI **AI4I 2020 Predictive Maintenance** public dataset (10,000 records) is mapped onto the *identical* schema and run through the *identical* SQL and dashboard pipeline — kept strictly separate and side-by-side labeled, never blended — proving the tool isn't overfit to one small hand-collected case.

## Project 4 — Interactive Portfolio App, Streamlit (`project4_streamlit_app/`)

A multi-page Streamlit web app that turns Projects 1–3 into a single live, shareable tool: Page 1 exposes the labor model's inputs (demand, labor rate, shift length, shift structure) as real-time controls; Page 2 runs the actual SimPy simulation on demand with an editable station table and buffer scenarios; Page 3 rebuilds the OEE/cost/Pareto dashboard natively in Plotly from the same SQLite databases and SQL queries, with a Part A / Part B dataset toggle. The pages **import the existing project code unchanged** — the app is a front end, not a rewrite. Deploys free to Streamlit Community Cloud from a single root `requirements.txt`; `PROJECT_4_APP_GUIDE.md` covers local run, deployment, and a scripted 5-minute interview demo walkthrough.

---

## Mapping to the Tesla "Industrial Engineer, Energy" (Megafactory, Brookshire TX) job requirements

| JD requirement (quoted phrase) | Where demonstrated |
|---|---|
| "headcount modeling" | Project 1: per-station operator/machine sizing at any volume; one-per-machine vs. shared staffing policies |
| "shift scaling and cost strategy" | Project 1: 1/2/3-shift comparison, OT-vs-3rd-shift crossover at ≈172 units/day, +10/20/30% growth sweep |
| "capacity / buffer-sizing models" | Project 2: buffer-size scenarios vs. throughput/WIP/utilization; Project 1's installed-capacity feasibility checks |
| "discrete event simulation" | Project 2: SimPy engine, stochastic cycle times, replications, warm-up handling, blocking/starving mechanics |
| "cost-per-unit economics" | Projects 1 & 3: labor cost-per-unit by shift structure; daily cost-per-good-unit trend and variance in SQL |
| "labor cost structures" | Project 1: loaded rates, OT premiums and caps, headcount-by-shift economics (all explicit assumptions) |
| "Python" | All four projects (pandas, SimPy, matplotlib, Streamlit, Plotly; config-driven, commented, re-runnable) |
| "SQL" | Project 3: schema design + analytical queries with joins, aggregation, and window functions (rolling averages, cumulative Pareto); Project 4 runs the same queries live |
| "Tableau / Power BI" | Project 3: tidy CSV exports built for direct Tableau Public / Power BI ingestion, plus rendered dashboard views; Project 4: interactive Plotly dashboards demonstrating the same BI skill set live in the browser |

---

## Running everything

```bash
pip install -r requirements.txt

# Project 4 — interactive app (run from the repo root)
streamlit run project4_streamlit_app/app.py

# Project 1
cd project1_labor_shift_scaling && python labor_model.py

# Project 2
cd ../project2_des_buffer_sizing && python simulation.py
python simulation.py --config config_balanced_demo.yaml --tag balanced

# Project 3 — Part A
cd ../project3_oee_dashboard && python generate_data.py && python load_and_query.py

# Project 3 — Part B (requires part_b/ai4i2020.csv, UCI AI4I 2020 dataset)
python part_b/map_ai4i.py
python load_and_query.py --data part_b/data --db oee_ai4i.db \
    --label "Part B: UCI AI4I 2020 public dataset" --tag ai4i
python compare_dashboards.py
```

Each project folder contains its own `PROJECT_N_CASE_STUDY.md` (or `PROJECT_4_APP_GUIDE.md` for the app) with the business problem, methodology, explicit assumptions, results with actual numbers, and a "use it with your own data" guide.
