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

## Repository contents

- [`codex/`](codex/README.md) — Complete FastAPI operator app, ONNX Runtime embedder, SQLite snapshot/audit store, scenario replays (`A`–`E`), UI, tests (`41 passed`), and validation/load-test docs ([`codex/docs/`](codex/docs)).
- [`onnx_embed_bundle_v4/`](onnx_embed_bundle_v4) — Exported multilingual INT8 ONNX embedding bundle & tokenizer.
- [`synthetic_data/`](synthetic_data) & [`synth_data.zip`](synth_data.zip) — Multilingual training/evaluation corpus, CoSENT pairs, weather/telemetry generators, and offline LightGBM experiments.
- [`water_loss_banglish_onnx_pipeline-v4.ipynb`](water_loss_banglish_onnx_pipeline-v4.ipynb) — Final ONNX fine-tuning & INT8 quantization notebook (plus earlier `v3` notebook).
- [`patches/`](patches) — Independently reversible patches (`01_bug_fixes.patch` through `05_guardrail_hardening.patch`, plus standalone offline LightGBM experiment `04_lightgbm_experiment.patch`).
- [`Data_Pack.zip`](Data_Pack.zip) & [`NeuraHack_2026___AI_Hackathon_Problem_Statement.md`](NeuraHack_2026___AI_Hackathon_Problem_Statement.md) — Challenge data pack and specification.
