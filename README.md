# NeuraHack 2026 — Water Loss & Leak Prioritization Command Platform

Deployable CPU-only operator decision-support platform for water utility non-revenue water (NRW) triage, bilingual (Bangla / Banglish / English) citizen-report deduplication, sensor-freshness gating, human case workflow, and causal temporal diagnostics.

## Quick start

> **Important:** The quantized INT8 multilingual ONNX model (`model_int8.onnx`, 113.01 MiB) is stored with **Git LFS**. Ensure Git LFS is installed before or after cloning:
>
> ```bash
> git lfs install
> git lfs pull
> ```

Launch the operator desk from [`codex/`](codex/README.md):

```bash
cd codex
docker compose up --build -d --wait
```

Or run locally with Python 3.11 / 3.12 (`cd codex && pip install -r requirements.txt && pytest -q`).

## Compute, Guardrails & Composable Fusion Architecture

```mermaid
flowchart LR
  L1["Offline GPU Forge\n(water_loss_banglish_onnx_pipeline-v4.ipynb)\nTrain Bangla-Banglish E5 (CoSENTLoss)\nExport model_int8.onnx | Eval LightGBM offline"] --> L2["100% CPU Docker Runtime\n(codex/)\nFastAPI + SQLite WAL + ONNX INT8 / TF-IDF\nDeterministic Policy 1.0.2 + Prometheus / k6"]
  L2 --> L3["Optional Async Bilingual Handoff\n(app/handoff.py + app/llm.py)\nGEMINI_MODE race/single/off (10s deadline)\nReceives 5 discrete flags -> Returns {style, order} only"]
  L3 -- "Strict enum validation or local template fallback" --> L2
```

- **Three clean compute layers:** GPU fine-tuning/quantization runs offline (`pipeline-v4.ipynb`); production serves 100% on CPU (`docker compose up --build`, zero GPU/CUDA or API keys required); Gemini is strictly optional and on-demand for bilingual layout selection (`style`/`order`), with every number, `[n]` evidence citation, `Human review required` pill, dispatch hold, and non-punitive phrase rendered deterministically by Python from the frozen snapshot.
- **Composable `B+C` policy (`Policy 1.0.2`):** Instead of mutually exclusive scenario branches, Scenario A (`billing_batch` / `gap < 0`), Scenario B (report deduplication compression + flood `callback`), Scenario C (per-DMA freshness + separate `quality_overlay` timestamp), and Scenario D (`demand_growth` + sustained night flow + Upper CUSUM) compose cleanly on any replay order and block unsafe dispatch via `eligible_crews=[]` + `start_work_block` (`HTTP 409 Conflict`).

## System design, scoring, decisions, and reporting flowchart

```mermaid
flowchart TD
  subgraph S1["1. Input Ingestion, Schema Validation & 28-Day Backcast (codex/app/data.py)"]
    direction TB
    IN_SRC["Data Sources: Organizer Data_Pack.zip (55 baseline rows, 8 DMAs, Scenarios A-E) + Live CSV Upload"]
    IN_VAL["Schema & Integrity Gate: Draft 2020-12 JSON Schema check | UTC timestamps, finite numbers, valid dma_id | Strip ground_truth_tag | Reject bad rows to audit log | Conflict -> HTTP 409"]
    IN_HIST["Deterministic 28d Backcast: Seed sha256('20261204'+dma_id) | 14 symmetric perturbations (+-2% flow/consumption, +-5% gap) with 0 <= night_flow < inflow/24 | Partial anchor skips inflow & gap | origin='generated'"]
    IN_SRC --> IN_VAL --> IN_HIST
  end

  subgraph S2["2. Atomic Snapshot Store & Causal Cutoff (codex/app/service.py)"]
    direction TB
    ST_WAL["SQLite WAL + BEGIN IMMEDIATE Lock (10s) | Filter inputs at ts <= as_of | Keep Scenario C quality_overlay (quality_effective_at) separate from raw meter ts | Save immutable snapshot (SNAPSHOT_FORMAT=8)"]
  end

  IN_HIST --> ST_WAL

  subgraph S3["3. Four Intelligence Roles & Citizen Report Processing (app/intelligence.py, diagnostics.py, matcher.py, embedder.py)"]
    direction TB
    R1["Role 1 Temporal & Causal Diagnostics: Clean 28d Median/MAD (>=7d) -> high_flow >= max(10% med, 1.0, 3*MAD), high_gap >= max(25% |med|, 10, 3*MAD) | Detect persistence, demand growth, billing batch, repair recovery | Evidence-only OLS, Upper CUSUM & prior-fit IsolationForest (withheld on degraded data)"]
    R2["Role 2 Pressure & Freshness: Reconcile per-sensor feed (live | stale | offline | unknown) by observation timestamp | Open med/high pressure event <=6h adds +10 corroboration ONLY on live feed & clean meter"]
    R3["Role 3 Citizen Reports & ONNX v4: 6h window + NFC/Bangla digits | Resolve DMA via hint + gazetteer + GeoJSON polygons | Union-Find duplicate_of + analyst merge/separate | Local CPU ONNX v4 INT8 (>=0.713, 3.08ms/msg) primary vs TF-IDF (>=0.70) fallback | Suggests <=80 pairs to human analyst (0 auto-merges)"]
    R4["Role 4 Service Impact, SLA & Roster: impact (hospital 60, clinic 45, school 30 + pop <= 100) | SLA urgency (20..100 by remaining hours) | age (open_days*100/14) | Verify crew skill, active UTC shift & max_jobs capacity"]
  end

  ST_WAL --> R1
  ST_WAL --> R2
  ST_WAL --> R3
  ST_WAL --> R4

  subgraph S4["4. Candidate Actions, Policy 1.0.2 Scoring & Dispatch Holds (codex/app/intelligence.py)"]
    direction TB
    CAN["Action Scoring (Evidence Points): billing (85 / 50 review) | acoustic (70..100, low/review if stale) | verify (50 review) | callback (75 flood-review / 45) | telemetry (80 review if missing/stale) | demand (45) | recovery (40) | review (25) | Reopen closed telemetry/callback only if trigger > closed_at"]
    DEC{"Ranker Outage?"}
    NORM["Policy 1.0.2 Score: 0.40*evidence + 0.25*impact + 0.20*sla + 0.15*age"]
    FALL["SLA Emergency Fallback: fallback=True | Sort by sla asc, -age, id | Forces review"]
    HOLD["Degraded Hold Gate: If review_required & acoustic -> clear eligible_crews=[] & override next_step to verify telemetry before survey"]
    CAN --> DEC
    DEC -- "No" --> NORM --> HOLD
    DEC -- "Yes" --> FALL --> HOLD
  end

  R1 --> CAN
  R2 --> CAN
  R3 --> CAN
  R4 --> CAN

  subgraph S5["5. Human Decisions, Blind Scoring & Bilingual Guardrailed Handoff (service.py, handoff.py, llm.py, evaluation.py)"]
    direction TB
    WF["Operator Desk & Case Lifecycle: Shift queue, drawer, map, replay lab & 12-pair blind evaluation | Human transition assign -> acknowledge -> act (blocked by start_work_block on hold) -> escalate/close -> /api/audit & /metrics"]
    HO["Bilingual EN/BN Handoff & LLM Guardrail: Optional Gemini (race|single|off) receives ONLY 5 coarse flags & picks {style, order} via strict JSON schema | Fallback local template | Deterministic EN/BN prose, 'Human review required' flag, clickable [n] evidence citations & non-punitive wording"]
    WF --> HO
  end

  HOLD --> WF
```

## Key Benchmarks & Component Trade-offs

Full details and methodology live in [`codex/README.md`](codex/README.md).

### 1. Citizen Report Deduplication: `ONNX v4` (Primary) vs. `TF-IDF` (Fallback)

| Benchmark | `ONNX v4` (`0.713` cutoff) | `TF-IDF` (`0.70` fallback) | Operational takeaway |
|---|---:|---:|---|
| **Scenario B masked-link** (10 reports / 45 pairs) | **`4/4` direct**, **`6/6` transitive**, `14` unannotated (`24` total) | `3/4` direct, `3/6` transitive, `0` unannotated (`6` total) | `ONNX v4` catches cross-script reposts (`RPT-B-0001`/`RPT-B-0003`: **`0.911`** vs `0.024`) |
| **Blind 12-pair Bangla/Banglish set** (`BN-LINGUIST-01`) | **`4/4` recall (`1.000`)**, **`0.500` precision**, `2` uncertain flagged separately | **`0/4` recall (`0.000`)**, `0` suggestions | High cross-script recall with human **`Confirm repost` / `Keep separate`** confirmation required |
| **Held-out validation & CPU speed** | **`ROC-AUC 0.9228`**, **`F1 0.8785`**, `84.64%` P / `89.94%` R, **`3.08 ms`** single | Lexical fallback (`0` ML runtime dependency) | Serves **`235.81 RPS` / `8.76 ms` p95** with zero external LLM calls or complaint PII egress |

### 2. Temporal Diagnostics (`CUSUM` / `IsolationForest`) & `LightGBM` Trade-offs

- **Upper `CUSUM` + `OLS` (`codex/app/diagnostics.py`, active evidence-only):** Accumulates multi-day deviations above the clean 28-day median/MAD baseline (`sigma = max(1.4826 * MAD, 0.5)`, `0.5 * sigma` slack), cleanly separating sustained leaks (`DMA-GUL-014` `9.74 σ`, `DMA-MDP-007` `31.32 σ`, Scenario D `67.12 σ`) from stable (`DMA-DHN-003` `0.0 σ`) and billing-spike (`DMA-JTR-002` `0.0 σ`) cases at only `~1.11 ms` overhead (`9.71 ms` vs `8.60 ms` baseline), without changing deterministic ranks.
- **`IsolationForest` (`codex/app/diagnostics.py`, active evidence-only):** Fits causally on clean prior 28-day history (`20` trees, `maxsize=64` cache) to check joint `(night_flow, gap, consumption)` outliers without Gaussian assumptions or leaking future rows. Because the 28-day synthetic backcast has narrow `±2%`/`±5%` variation, it over-flags `5/6` normal DMAs (`-0.0038` to `-0.0505`) and increases warm queue compute latency (`8.60 ms` -> `35.81 ms` warm / `180.08 ms` cold), so it is kept strictly informational rather than gating dispatch.
- **`LightGBM` (`patches/04_lightgbm_experiment.patch`, discarded offline experiment):** On `125` held-out synthetic 8-DMA episodes (`27` replay-available features), `LGBMRanker` reached **`NDCG@3 = 0.9994` (`Top-1 = 1.000`, `0` inversions)** and `LGBMRegressor` reached **`NDCG@3 = 0.9978` (`0` inversions)** vs `0.8990` / `0.816` (`53` inversions) for deterministic Policy `1.0.2` at `~0.42 ms` CPU inference — proving learned ranking works well *when large labeled operational logs exist*. However, on live `Data_Pack` out-of-distribution checks, both models inverted the opening shift (`DMA-MDP-007` above `DMA-GUL-014`), ignored Scenario C stale/offline holds, and under-ranked Scenario A billing audits, so **`codex/` intentionally retains deterministic Policy `1.0.2`** for safety.

## UI Walkthrough & Screenshots

All live screens from `codex/` (`1440×980` Chrome render against Docker build `desk-v4.1`) are documented in full inside [`codex/README.md`](codex/README.md#ui-screenshots-and-element-by-element-walkthrough):

| View | Preview | What it controls |
|---|---|---|
| **Shift queue & crew comparison** | ![Shift Queue](codex/docs/screenshots/01-shift-queue.png) | Side-by-side GUL (`85.29`) vs MDP (`61.05`) acoustic rank cards, filterable priority queue, scenario replay buttons, KPI clock/crew status, and opening Evidence drawer |
| **Diagnostics, Bangla brief & citations** | ![Evidence Drawer](codex/docs/screenshots/02-evidence-drawer.png) | Dual `Night flow` / `Balance gap` trend chart (with `Generated day` shading), evidence-only `OLS` / `Upper CUSUM` (`9.740 σ`) / `IsolationForest`, factor bars, Bangla brief, clickable `Evidence references`, and case transitions |
| **Stacked `B+C` & `ONNX v4` clustering** | ![Scenario B+C](codex/docs/screenshots/03-scenario-bc-onnx-review.png) | Degraded sensor queue (`Low · Review` + `Verify telemetry`), `Service callback` on flat metrics, `Crew capacity` / `Role health`, and `ONNX v4` candidate duplicate inspection (`Confirm repost` / `Keep separate`) |
| **Guardrailed bilingual handoff** | ![Bilingual Handoff](codex/docs/screenshots/04-bilingual-handoff-modal.png) | Side-by-side EN/BN modal with `Human Review Required` badge, synchronized dispatch holds, and clickable `[1]`, `[3] [4]`, `[5] [6]` links into frozen snapshot `Evidence at handoff` records |
| **Offline DMA map & Audit & Replay lab** | ![DMA Map](codex/docs/screenshots/05-dma-map.png) | GeoJSON boundary + centroid map (`DMA map`), human case ownership/work holds + audit JSON export (`Cases & audit`), and CSV schema validation rejects (`Replay lab`) — see [`06-cases-audit.png`](codex/docs/screenshots/06-cases-audit.png) & [`07-replay-lab.png`](codex/docs/screenshots/07-replay-lab.png) |

## Repository contents

- [`codex/`](codex/README.md) — Complete FastAPI operator app, ONNX Runtime INT8 embedder, bundled [`Data_Pack.zip`](codex/data/Data_Pack.zip), SQLite snapshot/audit store, scenario replays (`A`–`E`), UI, tests (`41 passed`), screenshots, and validation/load-test docs ([`codex/docs/`](codex/docs)).
- [`onnx_embed_bundle_v4/`](onnx_embed_bundle_v4) — Exported multilingual INT8 ONNX embedding bundle & tokenizer.
- [`synthetic_data/`](synthetic_data) & [`synth_data.zip`](synth_data.zip) — Multilingual training/evaluation corpus, CoSENT pairs, weather/telemetry generators, and offline LightGBM datasets.
- [`water_loss_banglish_onnx_pipeline-v4.ipynb`](water_loss_banglish_onnx_pipeline-v4.ipynb) — Final ONNX fine-tuning & INT8 quantization notebook.
