# NeuraHack Water Operations

A CPU-only, local decision-support platform for the organizer’s synthetic city water utility (WASA-style Non-Revenue Water and leak prioritization). Open the shift queue to compare the top acoustic investigations side by side, inspect multi-role supporting and conflicting evidence, deduplicate multilingual Bangla/Banglish/English reports with analyst confirmation, enforce telemetry and crew-shift safety holds, and replay all challenge scenarios (`A`–`E` and `B+C`) against immutable, auditable snapshots.

> **Clone note (Git LFS):** The quantized INT8 multilingual ONNX model (`model_int8.onnx`, `113.01 MiB`) is stored with **Git LFS**. Run `git lfs install` and `git lfs pull` before running the app or tests from a fresh clone.

---

## 90-second judge evidence map

| Rubric | Judge action | Direct evidence |
|---|---|---|
| **Intelligence and fusion · 25** | Open the ranked **Shift queue**, inspect GUL vs. MDP factors, then run **Replay lab → Role ablation** | [Intelligence & fusion](waterops/app/intelligence.py) · [Role ablation](waterops/docs/ABLATION.md) · [Blind review results](waterops/docs/BLIND_REVIEW_RESULTS.md) |
| **Operator app and case workflow · 20** | Assign `CREW-N1` in **Shift queue**, inspect evidence, and step through **Cases & audit** (`/api/audit`) | [Case workflow](waterops/app/service.py) · [UI & drawer](waterops/app/static/desk.js) · [Operator walkthrough](waterops/docs/VALIDATION.md) |
| **Data ingest and scenarios · 15** | Trigger **Run invalid ingest**, check `origin` provenance in the drawer, and run **Replay B+C → What changed?** | [Schema & backcast](waterops/app/data.py) · [Snapshot comparison](waterops/app/comparison.py) · [Scenario evidence](waterops/docs/VALIDATION.md) |
| **Resilience and safe behavior · 15** | Replay **C** to see stale/offline crew holds, review report matches, and toggle **Disable ranker / ONNX** | [Fallback matcher](waterops/app/matcher.py) · [Bilingual handoff](waterops/app/handoff.py) · [Resilience guide](waterops/docs/FALSE_POSITIVES.md) |
| **Deployment, observability and load test · 15** | Start with Compose from `waterops/`, inspect `/health`, `/ready`, and `/metrics`, and review the 10/25/50-VU k6 trials | [Compose & service](waterops/compose.yaml) · [API & health](waterops/app/main.py) · [Load & restart report](waterops/docs/LOAD_TEST.md) |
| **Documentation and problem understanding · 10** | Review the architecture flowchart, 28-day backcast scale assumption, UI tour, and false-positive boundaries | [Architecture & provenance](waterops/docs/VALIDATION.md#architecture-and-provenance) · [False positives](waterops/docs/FALSE_POSITIVES.md) · [Blind worksheet](waterops/docs/REPORT_REVIEW.md) |

---

## Compute, LLM guardrail, and composable fusion strategy

### Three-layer compute & LLM separation

Keeping model training offline and keeping optional LLM calls off the hot queue path prevents deployment fragility, load-test timeouts, and unverified numbers. The platform splits responsibilities strictly across three layers:

```mermaid
flowchart LR
  L1["1. Offline Training & Export\n(water_loss_banglish_onnx_pipeline-v4.ipynb)\nTrain Bangla-Banglish E5 (CoSENTLoss)\nExport model_int8.onnx | Eval LightGBM offline"] --> L2["2. 100% CPU Docker Runtime\n(waterops/ — docker compose up --build)\nFastAPI + SQLite WAL + ONNX INT8 / TF-IDF\nDeterministic Policy 1.0.2 + Prometheus / k6"]
  L2 --> L3["3. Optional On-Demand Handoff\n(waterops/app/handoff.py + llm.py)\nGEMINI_MODE race/single/off (10s deadline)\nReceives 5 discrete flags -> Returns {style, order} only"]
  L3 -- "Validates strictly or falls back" --> L2
```

- **Offline Training & Export ([`water_loss_banglish_onnx_pipeline-v4.ipynb`](water_loss_banglish_onnx_pipeline-v4.ipynb)):** Fine-tunes `kazalbrur/bangla-embed-e5-small-banglish` with `CoSENTLoss` (portable offline training), validates zero train/Scenario-B leakage, quantizes to CPU `model_int8.onnx` (`qint8`), and separately benchmarks LightGBM offline (evaluated and discarded from production). Docker runtime runs strictly on standard CPU.
- **100% CPU Runtime (`waterops/`):** One `docker compose up --build` inside `waterops/` starts FastAPI, SQLite WAL (`SNAPSHOT_FORMAT = 8`), CPU ONNX Runtime INT8 (with zero-dependency character 3–5-gram `TF-IDF` fallback), causal statistical diagnostics (`OLS` / `CUSUM` / prior-fit `IsolationForest`), deterministic Policy `1.0.2`, Prometheus `/metrics`, and `k6` verification. Zero API keys are needed to boot or operate.
- **Architectural Bilingual Guardrail (`waterops/app/handoff.py`, `waterops/app/llm.py`):** External Gemini calls only run on demand (`POST /api/handoff/{key}?snapshot_id=...`) with a `10` second default deadline (`GEMINI_TIMEOUT_SECONDS`, `1–30 s`). Instead of letting an LLM generate free prose and filtering numbers afterward, **Gemini never sees citizen complaint text, actor names, or numeric readings** — it sees only 5 coarse metadata tags (`action`, `case_status`, `review_required`, `pressure`, integer `reports`) and selects two allowlisted layout enums (`style`: `shift` | `brief`; `order`: `readings_first` | `reports_first`) validated via `additionalProperties: false` and Python set equality. Every English/Bangla number, `Human review required` notice, dispatch hold, clickable `[n]` evidence reference, and non-punitive sentence is rendered locally from the frozen snapshot, falling back cleanly to the local template whenever `GEMINI_MODE=off`, credentials are missing, or a timeout/mismatch occurs.

### Composable Role Fusion (`Policy 1.0.2`) & Why `B+C` Stacks Safely

Instead of brittle scenario switches (`if B / elif C`), independent evidence predicates evaluate per DMA and compose orthogonally:

```mermaid
flowchart TD
  R["Independent Role Outputs per DMA"] --> SA["Scenario A · Billing Check\nbilling_batch or gap < 0\n-> Meter audit (85 / 50 review)"]
  R --> SD["Scenario D · Heat vs Persistent Leak\ndemand_growth (>=5% flow+gap small)\n+ persistent 2d + Upper CUSUM evidence"]
  R --> SB["Scenario B · Report Flood Gate\n10 raw -> 6 groups (ONNX / TF-IDF)\nservice_groups >= 3 & flat\n-> callback (75), review_required=True"]
  R --> SC["Scenario C · Per-DMA Freshness Gate\nstale/offline/overlay keeps raw ts\ncancels pressure boost, spawns telemetry (80)"]
  SA & SD & SB & SC --> POL["Policy 1.0.2 Score = 0.40*E + 0.25*I + 0.20*SLA + 0.15*Age\nDegraded / Review Gate -> acoustic eligible_crews=[] & HTTP 409 on act"]
```

- **Scenario A (Billing Spike):** `billing_batch` or `inflow_kl - metered_consumption_kl < 0` generates `Meter and billing review` (`85`/`50` pts) instead of misrouting crews to physical leaks.
- **Scenario B (Anti-Viral Report Deduplication):** Exact gazetteer + GeoJSON matching routes ambiguous locations to `unresolved_reports`, Union-Find (`duplicate_of`) + analyst approvals + CPU `ONNX v4` (`0.713`, `TF-IDF` `0.70` fallback) compress burst spam (`10 raw -> 6 groups`, up to 80 review pairs for **`Confirm repost` / `Keep separate`**), and `>= 3` service groups alongside flat meter baselines trigger verification-first **`Service callback`** (`75` pts, `review_required=True`).
- **Scenario C (Per-DMA Freshness):** Preserves original midnight meter timestamps while recording `quality_effective_at` separately for `quality_overlay`, downgrades only affected DMAs (`DMA-GUL-014` stale `3h 28m`, `DMA-MDP-007` offline `7h 55m`) while keeping `DMA-DHN-003` (`live`), cancels pressure corroboration bonuses, and opens **`Verify telemetry`** (`80` pts).
- **Scenario D (Combined Stress):** `demand_growth` (`>= 5%` consumption & inflow rise with small night-flow change) surfaces `Monitor demand` (`45` pts) alongside sustained `persistent` acoustic loss (`+10` pts) and evidence-only `Upper CUSUM` (`67.12 σ` on Mirpur D).
- **Composable `B+C` Execution:** Replaying `B` and `C` together in any order applies Dhanmondi's flood-callback gate and Gulshan/Mirpur's sensor holds simultaneously without mutually exclusive branches; any `review_required=True` acoustic action strips `eligible_crews = []` and raises **`HTTP 409 Conflict`** via `start_work_block` if an acknowledged survey attempts to start work.

---

## System architecture and decision pipeline

The runtime executes inside `waterops/` as a single CPU FastAPI + SQLite WAL application (`waterops/app/main.py`, `waterops/app/service.py`) around an atomic snapshot contract (`SNAPSHOT_FORMAT = 8`, `POLICY = "1.0.2"`):

```mermaid
flowchart TD
  subgraph S1["1. Input Ingestion, Schema Validation & 28-Day Backcast (waterops/app/data.py, service.py)"]
    direction TB
    IN_SRC["Data Sources: Organizer Data_Pack.zip (55 baseline rows across 8 DMAs, 2 polygons, Scenarios A-E) + Live CSV Upload (dma_metrics, citizen_reports, pressure_events)"]
    IN_VAL["Validation & Isolation Gate: Parse CSV/JSON against 10 Draft 2020-12 schemas | Check UTC timestamps, finite numbers, valid coordinates & master dma_id | Strip ground_truth_tag | Reject malformed/unknown-DMA rows to audit log | Duplicate -> counter; Key conflict -> HTTP 409"]
    IN_HIST["Deterministic 28d Baseline Backcast: Seed per DMA sha256('20261204'+dma_id) | Generate 14 symmetric paired perturbations (+-2% consumption/night_flow, +-5% gap) with guard 0 <= night_flow < inflow/24 | Partial anchor omits inflow & gap | Mark origin='generated' (224 rows)"]
    IN_SRC --> IN_VAL --> IN_HIST
  end

  subgraph S2["2. Atomic Snapshot Store & Replay Cutoff (waterops/app/service.py)"]
    direction TB
    ST_WAL["Serialized SQLite WAL Transaction (BEGIN IMMEDIATE, timeout=10s) | Filter all metrics, pressure events & work orders strictly at ts <= as_of (causal cutoff) | Keep Scenario C quality_overlay (quality_effective_at) separate from observation ts | Increment revision & save immutable JSON snapshot (SNAPSHOT_FORMAT=8)"]
  end

  IN_HIST --> ST_WAL

  subgraph S3["3. Four Parallel Evidence Roles + Causal Diagnostics (waterops/app/)"]
    direction TB
    subgraph R1["Role 1: Temporal & Statistical Diagnostics"]
      direction TB
      R1_MED["28d Causal Median / MAD Baseline: Uses clean midnight rows (flags=['ok'], prior non-elevated, overlay > row ts, min 7 days) | Night flow elevated if delta >= max(10% med, 1.0 kL/h, 3*MAD) | Gap elevated if delta >= max(25% |med|, 10 kL/d, 3*MAD)"]
      R1_SIG["Pattern Flags: persistent (2 consecutive high days) | demand_growth (>=5% inflow & consumption jump, <5% flow delta) | billing (billing_batch flag) | discrepancy (negative gap) | recovery (ok reading after leak_repaired closure)"]
      R1_DIA["Evidence-Only Diagnostics (Zero Rank Impact): OLS slopes over elapsed calendar days | Upper CUSUM (sigma = max(1.4826*MAD, 0.5), slack = 0.5*sigma) | Bounded IsolationForest (n=20, maxsize=64 cache, prior clean fit) | Withheld if current flags stale/estimated/interpolated"]
      R1_MED --> R1_SIG --> R1_DIA
    end

    subgraph R2["Role 2: Pressure & Freshness"]
      direction TB
      R2_SEN["Sensor Feed Reconciliation: Rank per-sensor reports by (observed_at, severity, source) -> live | stale | offline | unknown | Keep last_live_at & age_minutes"]
      R2_COR["Corroboration Gate: corroborates=True only when an active open medium/high pressure event (<=6h) sits on a live sensor newer than any degraded event & latest meter is non-degraded"]
      R2_SEN --> R2_COR
    end

    subgraph R3["Role 3: Citizen Reports & ONNX v4 Matcher"]
      direction TB
      R3_LOC["6h Window & Location Attribution: Keep reports in [as_of-6h, as_of] | Normalize Unicode NFC & Bangla digits 0-9 | Resolve DMA via hint + longest gazetteer alias + GeoJSON ray-casting | Ambiguous/0 matches -> unresolved_reports"]
      R3_CLS["Symptom & Analyst Overrides: Tag 'water service' vs 'drainage ambiguity' vs 'unclear' | Resolve explicit duplicate_of chains via Union-Find | Apply analyst merge/separate reviews & block transitive merges across separated pairs"]
      R3_MAT["CPU ONNX v4 vs TF-IDF Fallback: Primary local model_int8.onnx (1024-dim, CPUExecutionProvider, LRU 2048 cache, cutoff >= 0.713, 3.08ms/msg) | Fallback char 3-5g TF-IDF (>=0.70) if toggled off/unavailable | Never calls external LLM API | Up to 80 pairs in 45m window proposed to analyst (no auto-merge)"]
      R3_LOC --> R3_CLS --> R3_MAT
    end

    subgraph R4["Role 4: Impact, SLA & Crew Roster"]
      direction TB
      R4_IMP["Service & SLA Scoring: impact = min(100, max_site[hospital 60, clinic 45, school 30] + 10*extra + 30*pop/max_pop) | SLA urgency: 100(<=0h), 80(<=24h), 60(<=48h), 40(<=72h), 20(>72h) | age = min(100, open_days*100/14)"]
      R4_CRW["Crew Shift & Booking Check: Match required skill (acoustic_survey, etc.) + shift_start <= as_of < shift_end + status=='available' + active bookings < max_jobs_per_shift"]
      R4_IMP --> R4_CRW
    end
  end

  ST_WAL --> R1_MED
  ST_WAL --> R2_SEN
  ST_WAL --> R3_LOC
  ST_WAL --> R4_IMP

  subgraph S4["4. Candidate Policy 1.0.2, Weighted Scoring & Dispatch Safety Holds (waterops/app/intelligence.py)"]
    direction TB
    CAN_GEN["Generate Eligible Actions & Evidence Points: billing (85 if billing_batch; 50 low/review if negative gap) | acoustic (70 + 10 each for persistent, live corroboration, service reports; low/review if degraded) | verify (50 review if 1 metric high) | callback (75 flood-review if >=3 groups & flat & !stale; 45 otherwise) | telemetry (80 low/review if missing/stale meter or stale/offline sensor) | demand (45) | recovery (40) | review (25)"]
    CAN_REO["Closed Case Re-open & Outage Guard: Re-open closed callback/telemetry under distinct case_id ONLY if trigger_ts > closed_at | Any unavailable role forces confidence='low' & review_required=True | Bind clickable Evidence References to snapshot records"]
    DEC_OUT{"Ranker Component Outage?"}
    SC_MAIN["Policy 1.0.2 Priority Formula: score = 0.40*evidence + 0.25*impact + 0.20*sla + 0.15*age | Rank descending by (score, evidence, earliest sla, id)"]
    SC_FALL["SLA Emergency Fallback Ranker: fallback=True | Rank strictly by remaining sla_hours ascending, then age & id | Forces human review"]
    HOLD_CHK{"Degraded Telemetry or Review Gate Active on Acoustic Action?"}
    HOLD_YES["Dispatch Hold Enforced: Clear eligible_crews=[] | Override next_step to verify telemetry/field reading first | Set physical_confidence='low'"]
    HOLD_NO["Crew Eligible: Retain matched available crews (e.g. CREW-N1) for coordinator selection"]

    CAN_GEN --> CAN_REO --> DEC_OUT
    DEC_OUT -- "No (Normal)" --> SC_MAIN --> HOLD_CHK
    DEC_OUT -- "Yes (Outage)" --> SC_FALL --> HOLD_CHK
    HOLD_CHK -- "Yes (Scenario C / Stale / Missing / Outage)" --> HOLD_YES
    HOLD_CHK -- "No (Healthy Evidence)" --> HOLD_NO
  end

  R1_DIA --> CAN_GEN
  R2_COR --> CAN_GEN
  R3_MAT --> CAN_GEN
  R4_CRW --> CAN_GEN

  subgraph S5["5. Human Case Workflow, Blind Review & Guardrailed Bilingual Handoff (service.py, handoff.py, llm.py, evaluation.py)"]
    direction TB
    UI_OUT["Operator Console, Snapshot Diff & Map (/api/queue, /api/comparison, /api/evaluation): Shift queue + GUL vs MDP comparison | Dual trend chart + OLS/CUSUM/IF panel | Offline DMA map | Analyst Merge/Separate & 12-pair blind scorer"]
    WF_TR["Human-Owned Case State Machine (POST /api/cases/{id}/transitions): Optimistic snapshot_id + idempotent request_id | open -> assign (locks crew reservation) -> acknowledge -> act (blocked by start_work_block if review_required or off-shift) -> escalate / close | Persists full evidence snapshot to /api/audit & /metrics"]
    HO_START["Bilingual Handoff Request (POST /api/handoff/{id}?snapshot_id=...)"]
    HO_MODE{"GEMINI_MODE != 'off' & Key Available?"}
    HO_GEM["Gemini Enum Layout Selector (Race/Single): Receives ONLY 5 coarse metadata tags (action, status, review_required, pressure, report count) | JSON schema additionalProperties=false, temp=0 | Strips thought parts & checks exact {style, order} enum"]
    HO_TPL["Deterministic Local Layout Fallback: Used when mode='off', key missing, timeout, or schema/type/attribute check fails"]
    HO_FIN["Grounded EN/BN Guardrail Renderer: All metrics, next steps, crew holds & 'Human review required' badges rendered locally from snapshot | Binds clickable [n] citations to report/pressure/meter/WO refs | Adds 'Generic safeguard:' banner on outage | Verified non-punitive wording"]

    UI_OUT --> WF_TR
    UI_OUT --> HO_START
    WF_TR --> HO_START
    HO_START --> HO_MODE
    HO_MODE -- "Yes" --> HO_GEM --> HO_FIN
    HO_MODE -- "No / Invalid / Timeout" --> HO_TPL --> HO_FIN
  end

  HOLD_YES --> UI_OUT
  HOLD_NO --> UI_OUT
```

- **Snapshot isolation & auditability:** Every replay, CSV import, analyst merge decision, outage toggle, or human case transition executes inside a serialized SQLite `BEGIN IMMEDIATE` transaction (`timeout=10s`), increments the snapshot revision, and persists an immutable JSON snapshot. Both `GET /api/queue` and `GET /api/decisions/{id}` support `?snapshot_id=...` so list, detail, comparison (`waterops/app/comparison.py`), and bilingual handoff views (`waterops/app/handoff.py`) always read a consistent state.
- **Event-time & quality-overlay separation:** All roles filter strictly by `ts <= as_of`. Quality overlays (`Scenario C`) record `quality_effective_at` separately from meter `ts`, keeping the original midnight readings intact while preventing future rows or evaluation labels (`ground_truth_tag`) from leaking into live features.

---

## Four intelligence roles and fusion policy (`1.0.2`)

1. **Role 1 — Temporal / NRW anomaly ([`waterops/app/intelligence.py`](waterops/app/intelligence.py), [`waterops/app/diagnostics.py`](waterops/app/diagnostics.py)):**
   - Computes 28-day causal median and median absolute deviation (MAD) baselines from clean eligible midnight days (`data_quality_flags == ["ok"]`, excluding prior elevated days and overlays effective `<= current_ts`).
   - Triggers **elevated night flow** at `delta_flow >= max(0.10 * median, 1.0 kL/h, 3 * MAD)` and **widened balance gap** (`inflow_kl - metered_consumption_kl`) at `delta_gap >= max(0.25 * abs(median), 10 kL/day, 3 * MAD)`. Requires at least 7 eligible prior days.
   - Detects **persistence** (same indicator elevated on consecutive UTC days), **demand growth** (preceding-day inflow and consumption up `>= 5%`, night-flow change `< 5%`, gap delta `<= max(5, 15% of previous abs gap)`), **billing signatures** (`billing_batch` flag or negative gap), and **recovery monitoring** (`ok` near-baseline reading following a `leak_repaired` closure).
   - **Ported statistical evidence (`waterops/app/diagnostics.py`):** Exposes causal OLS slopes over actual elapsed calendar days (`kL/h/day` and `kL/d/day`), one-sided upper CUSUM (`σ`) initialized from eligible prior days through the replay cutoff, and a bounded (`maxsize=64`) prior-fit `IsolationForest` strictly as non-ranking evidence in the drawer. On `opening`, `CUSUM` cleanly separates sustained shifts (`DMA-GUL-014` `9.74 σ`, `DMA-MDP-007` `31.32 σ`, `D` `67.12 σ`) from stable (`DMA-DHN-003` `0.0 σ`) and billing (`DMA-JTR-002` `0.0 σ`) cases. Note that `IsolationForest(contamination="auto")` on 28 uniform backcast points increases `build_queue` latency (`8.60 ms` → `35.81 ms` warm / `180.08 ms` cold) and flags 5/6 normal DMAs as outliers (`-0.0038` to `-0.0505`), whereas `OLS+CUSUM` alone adds ~`1.11 ms` (`9.71 ms`) with zero false positives.
2. **Role 2 — Pressure & freshness ([`waterops/app/intelligence.py`](waterops/app/intelligence.py)):**
   - Evaluates open (`ts_end` absent or `> as_of`) vs. historical pressure events (`PE-4401` medium open event on `DMA-GUL-014`; ended high-severity event on `DMA-MDP-007`) and reconciles per-sensor feed status (`live`, `stale`, `offline`, `unknown`) by observation timestamp.
   - Grants a `+10` acoustic corroboration bonus only when an open `medium`/`high` event is within 6 hours on a `live` sensor with non-degraded metering; any later `stale`/`offline` status cancels corroboration, keeps acoustic actions on hold, and creates `verify telemetry` actions (`80` evidence points).
3. **Role 3 — Multilingual citizen reports & deduplication ([`waterops/app/intelligence.py`](waterops/app/intelligence.py), [`waterops/app/matcher.py`](waterops/app/matcher.py), [`waterops/app/embedder.py`](waterops/app/embedder.py)):**
   - Filters reports to `[as_of - 6h, as_of]`, applies Unicode NFC normalization + Bengali numeral conversion (`০–৯` → `0–9`), resolves location via explicit `dma_id_hint`, longest-match `landmark_gazetteer.csv` aliases, and ray-casting against `dma_boundaries.geojson`, routing ambiguous/conflicting reports (`"Mirpur"`) to `unresolved_reports`.
   - Resolves explicit `duplicate_of` edges first, respects analyst `merge` / `separate` decisions (blocking transitive merges across analyst-separated pairs), and runs the **CPU ONNX v4 INT8** sentence embedder (`0.713` cosine threshold, 45-minute window, up to 80 candidates/DMA) to propose candidate reposts for **human analyst review**. Automatically falls back to character 3–5-gram **TF-IDF** (`0.70` threshold) if ONNX is disabled or unavailable.
4. **Role 4 — Service impact, SLA & crew constraints ([`waterops/app/intelligence.py`](waterops/app/intelligence.py)):**
   - Scores potential service exposure (`hospital=60`, `clinic=45`, `school=30`, `+10` per extra site, `+30 * population_est / 61000`, capped at `100`), active SLA urgency (`100` overdue/`≤0h`, `80` `≤24h`, `60` `≤48h`, `40` `≤72h`, `20` `>72h`), and fractional open-work age (`min(100, open_days * 100 / 14)`).
   - Enforces crew skill, active UTC shift window (`CREW-N1` Dec 1 16:00–Dec 2 02:00 UTC, max 2 jobs), roster status (`CREW-N2` busy), and concurrent booking conflict (`409`).
5. **Deterministic fusion policy (`1.0.2`) & fallback ranker:**
   - Combines action evidence (`acoustic=70..100`, `billing=85/50`, `telemetry=80`, `callback=75/45`, `verify=50`, `demand=45`, `recovery=40`, `review=25`) via `0.40 * evidence + 0.25 * impact + 0.20 * sla + 0.15 * age`.
   - At the opening shift (`2025-12-01T18:00:00Z`), `DMA-GUL-014:acoustic` (`Mohammadpur Beribadh`, gap `72 kL/day`) ranks #1 at **85.29** ahead of `DMA-MDP-007:acoustic` (`Mirpur-10 Block A`, gap `160 kL/day`) at **61.05** because Mohammadpur has active pressure corroboration (`PE-4401`), recent reports, higher site exposure (clinic + school), shorter remaining SLA (`36h` vs `72h`), and longer open work (`WO-8831`).
   - Any degraded feed/meter, missing required input, or failed role forces `review_required=True`, lowers confidence, strips `eligible_crews` on acoustic actions, and enforces `start_work_block` against execution. Disabling the ranker switches cleanly to SLA-urgency ordering (`fallback=True`).

---

## Data pack, synthetic backcast, and offline training corpora

### 1. Organizer `Data_Pack.zip` & runtime 28-day backcast (`waterops/app/data.py`)

- **Bundled source:** [`waterops/data/Data_Pack.zip`](waterops/data/Data_Pack.zip) (SHA-256 `99130d2d3519fb9639084c9ba8d3fd4ea1bdf6a6272268bff91acb3bceb75a9a`) holds `29` substantive files: `1` README, `10` Draft 2020-12 JSON schemas, `11` starter/validation files (`55` baseline CSV rows across `8` files, `2` GeoJSON polygons, `6` `invalid_ingest.csv` error cases, `2` `holdout_injection.csv` rows), and `7` scenario payloads across `A`–`E`.
- **Deterministic 28-day backcast:** Because `dma_metrics.csv` provides only 4 days for 3 DMAs and 1 day for 5 DMAs (`17` rows total), `app/data.py:history()` extends each DMA **28 days before its earliest supplied observation** (`224` generated rows, `241` total pre-replay rows) using per-DMA seed `sha256("20261204" + dma_id)` with 14 paired symmetric perturbations (`±2%` consumption, `±5%` gap, `±2%` night flow), enforcing `0 <= night_flow_kl_h < inflow_kl / 24`. Generated rows carry `origin="generated"` and `generator_version="backcast-1"`. If an anchor row omits optional `inflow_kl`, `history()` generates night-flow and consumption baselines only and leaves generated `inflow_kl` and `water_balance_gap` unavailable without borrowing values from later rows.

### 2. Offline synthetic multilingual & telemetry training corpora

To train and stress-test the multilingual embedder and offline ranking experiments without touching the organizer's `Scenario B` burst during training, a three-stream synthetic corpus ([`synth_data.zip`](synth_data.zip) / [`synthetic_data/`](synthetic_data)) was constructed offline under strict privacy and non-punitive guardrails (zero phone numbers, emails, account IDs, or theft/illegal wording):

- **Stream 1 — Multilingual citizen complaint corpus (5 batches, 150 clusters, 1,200 messages):**
  - `dhaka_nrw_synth_batch_01.json` through `05.json`: `30` distinct incident clusters per batch × `8` diverse messages per cluster (`1,200` unique messages total) spanning `10` classes (`pipe_burst` `19`, `valve_joint_leak` `18`, `underground_leak` `16`, `billing_dispute` `15`, `low_pressure` `15`, `no_water_outage` `14`, `water_quality` `14`, `heat_demand_drop` `14`, `viral_rumor_unverified` `13`, `scheduled_maintenance` `12`) across the 8 organizer DMAs (`16`–`23` clusters each).
  - Every cluster includes all 8 linguistic/channel variants: formal Bangla hotline, colloquial Dhaka mobile Bangla, phonetic Banglish (`noisy_lang_tag: "en"`), 5–11 word code-mixed SMS shorthand, formal English, inline Bangla-English mixed social posts, viral repost mutations, and control-room paraphrases, plus `120` explicit hard-negative pairs (`24`/batch targeting same-DMA different-cause, same-symptom different-DMA, confusable neighboring DMAs, and heatwave vs. leak) and `89` deduplicated / `107` merged gazetteer alias expansions.
- **Stream 2 — 90-day weather-conditioned telemetry (`737` rows):**
  - `synthetic_dma_metrics_90d.json` (`720` generated rows across 8 DMAs + `17` starter rows) paired with deterministic Dhaka weather (`synthetic_dhaka_weather_90d.json`: daily `tmax`, humidity, rainfall, and Friday commercial/residential multipliers). Used solely for offline experiments; not loaded by the runtime desk.
- **Stream 3 — 5,000-episode ranking/regression corpus (`4,000` train / `1,000` val):**
  - `synthetic_lightgbm_ranking_train.json` (`4,000` rows = `500` consecutive 8-DMA shifts) and `synthetic_lightgbm_ranking_val.json` (`1,000` rows = `125` 8-DMA shifts) across 8 synthetic regimes (`40%` normal/hot ops, `25%` gradual/burst/heat leaks, `15%` billing artifacts, `10%` report floods with flat telemetry, `10%` stale/offline sensors).

---

## Role 3 `ONNX v4` embedder: training, quantization, and held-out benchmarks

The CPU embedder shipped in `waterops/data/onnx_v4/` (`model_int8.onnx`, `tokenizer.json`, `bundle_meta.json`, `scenario_b_benchmark.json`) — also exported in [`onnx_embed_bundle_v4/`](onnx_embed_bundle_v4) — was trained and exported offline in [`water_loss_banglish_onnx_pipeline-v4.ipynb`](water_loss_banglish_onnx_pipeline-v4.ipynb):

1. **Base architecture & freezing:** Loaded `kazalbrur/bangla-embed-e5-small-banglish` (`1024`-dim normalized embeddings, `"passage: "` prefix, `max_length=128`, `ACCEPTS_TOKEN_TYPE_IDS=False` in exported inference wrapper). Froze token embeddings and the bottom 6 encoder layers (`11,188,864 / 118,048,000` parameters trainable = `9.5%`) to preserve pretrained Bangla–English semantic alignment while adapting domain pairs.
2. **Leakage-free fold separation & DMA correction:** Corrected organizer DMA assignments (`Mohammadpur Beribadh → DMA-GUL-014`, `Mirpur-10 → DMA-MDP-007`; dropped unmapped Gulshan-2 seed texts), merged seed clusters, all 5 synthetic batches, explicit hard negatives, and starter `citizen_reports.csv` chains into a Union-Find graph (`277` connected components), and split strictly at the component level before generating pairs (`SEED=42`). Audited the final tables for **0** shared normalized texts, **0** shared unordered pairs, and **0** Scenario B text collisions across **11,000** training pairs (`35%` positive, `45%` hard negative, `20%` easy negative) and **1,481** validation pairs.
3. **CoSENTLoss fine-tuning & validation gate:** Trained for `3` epochs (`batch_size=8`, `lr=2e-5`, `warmup_ratio=0.15`, `weight_decay=0.01`, `CoSENTLoss(scale=20.0)`):
   - Zero-shot base PyTorch: `ROC-AUC = 0.7903`, `best_F1 = 0.4242` (`th=0.500`), positive mean `0.4328` vs. hard-negative `0.3520` (margin `0.0808`).
   - Fine-tuned PyTorch: `ROC-AUC = 0.9279`, `best_F1 = 0.8895` (`th=0.680`), positive mean `0.7964` vs. hard-negative `0.6677` (margin `0.1286`) — passed auto-rollback guard.
4. **ONNX FP32 export & selective INT8 quantization:** Wrapped Transformer + Pooling + Normalize with an explicit `eps=1e-12` L2 normalization node so empty/emoji inputs never emit `NaN`, exported a self-contained FP32 graph (`449.97 MB`), and benchmarked dynamic quantization (`MatMul`/`Gemm`) on CPU:
   - `quint8` (`113.01 MB`): `min_parity = 0.96687` (rejected — below `0.97` parity gate).
   - **`qint8` (`113.01 MB`, selected as `model_int8.onnx`):** `min_parity = 0.97437`, `mean_parity = 0.98124`, batch-8 latency `26.17 ms`, `0` NaN/Inf, NFC/NFD cosine parity `1.000000`.
5. **Calibrated INT8 CPU metrics (`bundle_meta.json`):** `ROC-AUC = 0.9228`, `best_F1 = 0.8785` (`th=0.690`), calibrated cutoff **`recommended_dup_threshold = 0.713`** (`0.6 * best_f1_th + 0.4 * interquartile_midpoint`), validation candidate precision **`84.64%`**, recall **`89.94%`**, single-report CPU latency **`3.08 ms`**, 16-report burst **`43.48 ms`** (`2.72 ms/report`).
6. **Held-out retrieval & blind human review results (`ONNX v4` at `0.713` vs. `TF-IDF` at `0.70`):**

| Benchmark | `ONNX v4` (`0.713` cutoff) | `TF-IDF` (`0.70` fallback) | Operational takeaway |
|---|---:|---:|---|
| **Scenario B masked-link** ([`scenario_b_benchmark.json`](waterops/data/onnx_v4/scenario_b_benchmark.json)) | **`4/4` direct**, **`6/6` transitive**, `14` unannotated (`24` total) | `3/4` direct, `3/6` transitive, `0` unannotated (`6` total) | `ONNX v4` lifts Bangla–English `RPT-B-0001`/`RPT-B-0003` from **`0.024`** to **`0.911`** |
| **Blind 12-pair Bangla/Banglish set** ([`BLIND_REVIEW_RESULTS.md`](waterops/docs/BLIND_REVIEW_RESULTS.md), [`evaluation.py`](waterops/app/evaluation.py)) | **`4/4` recall (`1.000`)**, **`0.500` precision** (`4/8`), `2` uncertain flagged separately | **`0/4` recall (`0.000`)**, `0` suggestions | High cross-script recall with **suggestion-only analyst approval** (`Confirm repost` / `Keep separate`) |

### Why local CPU `ONNX v4` over `TF-IDF` or external LLM APIs

The matcher in [`waterops/app/matcher.py`](waterops/app/matcher.py) and [`waterops/app/embedder.py`](waterops/app/embedder.py) intentionally selects local **INT8 `ONNX v4`** (`CPUExecutionProvider`) as primary, retains **`TF-IDF`** strictly as an offline lexical fallback (`NEURAHACK_MATCHER=tfidf` or error/disabled outage toggle), and **never calls external LLM APIs** (such as Gemini) for report deduplication, clustering, or queue ranking:

1. **Cross-script semantic recall (`ONNX v4` vs. `TF-IDF`):** Citizen complaints mix Bangla script (`অল্প চাপ`), Romanized Banglish (`pani kom`, `pipeline fete geche`), and English (`weak water pressure`). Character 3–5-gram `TF-IDF` fails across scripts (`0.024` vs. `0.911` on `RPT-B-0001`/`RPT-B-0003`; `0/4` vs. `4/4` blind recall). `ONNX v4` matches meaning across scripts while keeping `TF-IDF` available cleanly on failure (`matcher_fallback=True`).
2. **Privacy, prompt-injection resistance, and PII isolation (`ONNX v4` vs. external API):** Live citizen submissions can contain personal phone numbers/emails or adversarial text. Keeping all report embeddings in local CPU memory ensures raw complaints never leave the container, whereas external LLM calls would risk third-party data egress and prompt injection.
3. **Deterministic latency and load resilience (`ONNX v4` vs. external API):** Cached normalized INT8 inference (`lru_cache(maxsize=2048)`, `3.08 ms` single / `2.72 ms` per report in burst) supports the measured **`235.81 RPS` at `8.76 ms` queue p95** under 50 VUs and works completely offline (`GEMINI_MODE=off`, zero credentials, zero token cost or upstream rate limits).

---

## Optional `LightGBM` shadow experiment (evaluated and discarded)

An isolated CPU experiment (`lightgbm==4.7.0`, evaluated externally and kept out of the runtime dependencies and queue path) tested replacing or shadowing deterministic policy `1.0.2`:

- **Group correction & strict feature allowlist:** In `synthetic_lightgbm_ranking_*.json`, each `episode_id` appears once (`4,000` train / `1,000` val), yielding zero pairwise comparisons if grouped by `episode_id`. Grouping by the generator's consecutive 8-DMA blocks gave `500` clean 8-DMA training shifts and `125` held-out validation shifts. Seventeen fields were excluded (generator targets `regime`, `recommended_action`, `relevance_grade`, `priority_score`, IDs, and features unavailable in `Data_Pack` such as `dhaka_tmax_c`, `consumption_temp_residual`, `pressure_drop_kpa`, and continuous report category shares), leaving **27 strictly replay-available features**.
- **Synthetic validation vs. real `Data_Pack` safety gates:**
  - *Synthetic 125-shift validation:* Deterministic `1.0.2` baseline (`NDCG@3 = 0.8990`, `Top-1 = 0.816`, `53` leak/non-leak inversions) vs. `LGBMRegressor` (`NDCG@3 = 0.9978`, `Top-1 = 0.984`, `0` inversions, `RMSE = 2.206`, `0.151 s` train, `0.429 ms` / 8-DMA inference) vs. `LGBMRanker` (`NDCG@3 = 0.9994`, `Top-1 = 1.000`, `0` inversions, `0.177 s` train, `0.421 ms` / 8-DMA inference).
  - *Live `Data_Pack` shadow replay failures:* Both LightGBM models inverted the opening shift (`DMA-MDP-007` `95.55` above `DMA-GUL-014` `93.44`), stayed nearly blind to Scenario C `stale`/`offline` degradation (`DMA-MDP-007` `95.36` / `DMA-GUL-014` `90.68` regressor; unchanged `7.89 / 7.89` ranker), and under-ranked Scenario A billing audits (`9.09` vs. `95.55`). **Decision: discard learned-ranker promotion** and retain audited deterministic policy `1.0.2`.

---

## Run, CLI & Live Demo Walkthrough

Run from [`waterops/`](waterops). The organizer's unmodified archive is bundled in [`waterops/data/Data_Pack.zip`](waterops/data/Data_Pack.zip):

```powershell
cd waterops
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Use Python 3.11 or 3.12 (`waterops/app/templates/index.html`, `waterops/app/static/desk.css`, `waterops/app/static/desk.js`, `waterops/app/static/review.js`). Native state is in `waterops/state/desk.sqlite3`. Set `NEURAHACK_PACK` and `NEURAHACK_DB` to override paths. In Compose, run `docker compose up --build` (defined in `waterops/Dockerfile` and `waterops/compose.yaml`), which serves on **`http://127.0.0.1:8000`** by default (set `NEURAHACK_PORT` — for example `NEURAHACK_PORT=8774` — if port `8000` is already in use). The app runs on CPU and needs no API key. [Operator desk](http://127.0.0.1:8000) · [Readiness](http://127.0.0.1:8000/ready) · [API documentation](http://127.0.0.1:8000/docs)

### CLI & Operator Tools

- **Shift queue** compares the top acoustic candidates side by side with search, action, confidence/review filters, crew capacity roster, and role health.
- **Evidence drawer** shows weighted ranking factors, supporting/conflicting signals, dual measurement trends, causal `OLS` / `CUSUM` / `IsolationForest` statistical diagnostics with provenance/units, and expandable snapshot source references.
- **Replay toolbar** runs `A`–`E` and `B+C` directly from the console.
- **DMA map** renders an interactive Web Mercator (`EPSG:3857`) OpenStreetMap Dhaka street basemap (`/api/map-tiles/{z}/{x}/{y}.png` bounded proxy with automatic offline schematic grid fallback, drag pan, wheel zoom, `+`/`−`/`Reset view`, and `OpenStreetMap Dhaka` toggle) overlaid with the supplied polygons, 8 centroids, and critical sites.
- **Cases & audit** provides filterable audit timeline, decision-time evidence, JSON export, and read-only historical snapshots.
- **Replay lab** accepts meter/report/pressure CSVs under strict schema checks, logs rejects, manages component outage toggles, and surfaces comparison diffs.
- **CLI (`waterops/app/cli.py`):** `python -m app.cli status`, `python -m app.cli replay B C`, `python -m app.cli replay E --closure-only`, `python -m app.cli ingest citizen_reports reports.csv`.

### Five-Minute Live Demo Steps

1. Open GUL and MDP from the ranked shift queue. Compare their evidence (`85.29` vs. `61.05`, gap `72` vs. `160 kL/day`) and eligible crew (`CREW-N1`).
2. Open **Replay lab** and choose **B** or **C**. Return to **Shift queue** to open the affected DMA. `B+C` can be run in one click or in either order.
3. On a clean opening shift, select an eligible acoustic recommendation and choose **CREW-N1** before recording an assignment. After C, acoustic actions require fresh verification (`work_block`).
4. Replay **E:closure**, then **E** to advance from recorded repair (`20:15 UTC`) to midnight recovery (`00:00 UTC`). Click **Reset demo** to restore opening state.
5. Run **invalid ingest** to inspect the six schema rejections, and toggle report/ONNX/ranker failures to observe safe fallback.

---

## Test, ablation, and load evidence

```powershell
cd waterops
.\.venv\Scripts\python.exe -m pip install pytest httpx
.\.venv\Scripts\python.exe -m pytest -v
python tests/score_review.py docs/REPORT_REVIEW.md --port 8000
docker compose --profile loadtest run --rm -e VUS=10 k6
docker compose --profile loadtest run --rm -e VUS=25 k6
```

- **Automated test suite:** **42 passed** (`waterops/tests/test_desk.py`, `tests/test_diagnostics.py`, `tests/test_review_workflow.py`), covering opening rank/scores, Scenarios `A`–`E`, both `B+C` orders, `invalid_ingest.csv` rejections, label-leakage isolation, PII log redaction, non-punitive bilingual templates, concurrent crew locks, work blocks, repeated-sensor telemetry follow-ups, partial first meter rows, analyst merge/separation persistence, causal diagnostics parity, strict LLM schema/citation/review-flag guardrails, OSM map-tile bounds, SQLite read fallback cache, and non-closure work-order updates.
- **Verification harnesses:** Role ablation is generated by `waterops/tests/build_ablation.py` into `waterops/data/role_ablation.json`; Compose restart & k6 benchmarks (including the 25-VU mid-run Scenario C replay) are orchestrated by `waterops/tests/check_compose.py` (default port `18774`), `tests/run_load.py`, `tests/queue.k6.js`, and `tests/mixed.k6.js`.
- **Role ablation ([`ABLATION.md`](waterops/docs/ABLATION.md)):** Withholding individual evidence sources shifts scores, action sets, and ranks actively across all fixtures.
- **Container load & restart verification ([`LOAD_TEST.md`](waterops/docs/LOAD_TEST.md)):** Verified on Linux Docker Compose (`neurahack-waterops:desk-v4.1`, `uvicorn --timeout-keep-alive 30`, SQLite WAL volume) across three 60-second `k6` trials with **0 HTTP errors** and **0 failed content checks**:
  - `10` readers: `2,913` reqs (`48.41 RPS`), `3.92 ms` median, **`6.81 ms` p95**.
  - `25` readers + live Scenario C replay at `20 s`: `7,277` reqs (`120.87 RPS`), `4.11 ms` median, **`7.57 ms` p95**.
  - `49` readers + `1` live report ingest writer: `14,329` reqs (`235.81 RPS`, `12` report writes accepted), `4.24 ms` median, **`8.76 ms` queue p95**.
  - Container restart checks (`waterops/docs/deployment.json`, `waterops/docs/case-restart.json`) verified preserved coordinator ownership, `CREW-N1` reservations, `B+C` work holds, and historical snapshot retrieval across restarts.

---

## Review reports and bilingual handoffs

Open **What changed?** in the acoustic crew comparison to compare the selected snapshot with another saved snapshot (`waterops/app/comparison.py`).

Click **Bilingual handoff** in the drawer or on a saved case (`waterops/app/handoff.py`, `waterops/app/llm.py`, `waterops/app/static/review.js`). The app renders both English and Bangla exclusively from the selected snapshot. Gemini receives only coarse discrete context (`action`, `case_status`, `review_required`, `pressure`, `reports`) and selects two allowlisted layout enums (`style`: `shift` | `brief`; `order`: `readings_first` | `reports_first`) via `responseJsonSchema` (`additionalProperties: false`, `temperature: 0`, `thought` parts stripped, strict Python post-validation). Case IDs, owner, free-text complaints, measurements, crew holds, `Human review required` notices (`review_required`), clickable `[n]` source citations (`Citizen report group`, `Pressure feed status` / `Pressure event`, `Meter observation`, `Work order`), and explicit `Generic safeguard:` notices during role/ranker fallback are rendered deterministically on the backend. Missing credentials, non-finite timeout configs, malformed payloads, or timeouts fall back cleanly to the local template.

| Setting | Behavior |
|---|---|
| `GEMINI_MODE=race` | Start all configured key/model combinations concurrently. First valid enum response wins; remaining tasks cancel. |
| `GEMINI_MODE=single` | Use first configured key and first configured model for one request. |
| `GEMINI_MODE=off` | Always render the local template (no external API calls). |
| `GEMINI_MODELS` | Comma-separated model IDs (`gemini-3.1-flash-lite`, `gemini-3.5-flash`, `gemini-3.5-flash-lite`). |
| `GEMINI_API_KEYS` | Comma-separated keys, optionally prefixed by account label (`GEMINI_API_KEY` also accepted). Never hardcode keys; rotate keys after demo testing. |
| `GEMINI_TIMEOUT_SECONDS` | Overall response deadline, default `10` seconds (`1–30`). |

On Windows, native Python can also read Windows Credential Manager via `python -m keyring set NeuraHack-WaterOps gemini-keys`. Docker uses its process environment (`waterops/compose.yaml`). Set `NEURAHACK_PORT` to override port `8000`.

---

## UI screenshots and element-by-element walkthrough

All interface views below were captured directly from the running CPU Docker build (`neurahack-waterops:desk-v4.1`, `waterops/app/templates/index.html`, `desk.css`, `desk.js`, `review.js`):

### 1. Shift queue command cockpit, interactive Dhaka map & crew schedule

![Shift priorities command cockpit with Action queue, Dhaka map HUD, Evidence inspector and Shift Crew Schedule Gantt](waterops/docs/screenshots/01-shift-queue.png)

- **Left icon rail & top command bar:** Slim 2-view navigation (**`Shift Priorities`** and **`Lab & Cases`** plus 1-click modal/refresh triggers for `Crew Roster`, `Snapshot Diff`, and `Refresh`). Top bar displays breadcrumbs, compact single-line **`Role health`** LED indicators (`Temporal`, `Pressure`, `Reports`, `Impact`, `Ranker` glowing green when healthy and red on outage/fallback), global queue search, live UTC clock, **`Crew capacity`** & **`All 8 DMAs`** popup buttons, and **`Desk online`** / **`Degraded operation`** status pill.
- **Scenario replays strip & 3-column bento cockpit:** Compact `Scenario Replays` ribbon (`A`–`E`, `B+C`, `E:closure`, `Reset demo`) above a locked-height 3-column command workspace:
  - **Left — `Action queue`:** Quick filter tabs (`All`, `Acoustic`, `Callback`, `Review`), dropdown filters, **`Priority Order`** / **`Fallback Order`** badge, and striped hatch priority cards (`#1 · DMA-GUL-014` `85.29`, `#2 · DMA-MDP-007` `61.05`, etc.) plus footer buttons for **`All eight DMA records`** and **`Crew capacity`**.
  - **Center — Interactive Dhaka DMA map:** Inverted neutral dark slate **OpenStreetMap Dhaka** layer (`/api/map-tiles/...` with offline tactical grid fallback), zoom/reset controls, critical sites (`+`), GeoJSON polygons, glowing selected DMA halo, and a frosted bottom-left telemetry HUD (`Balance Gap`, `Night Flow`, `Pressure`, `SLA / Sites`).
  - **Right — Unified DMA Inspector (`DMA Overview` & `Evidence & Dispatch` tabs):** Merged full-height panel anchored by the DMA header (`DMA-GUL-014 · Mohammadpur Beribadh`, Pressure badge, 1-click **`Handoff`**) and a two-tab top switcher: **`DMA Overview`** (`Night flow & gap trend` canvas vs **`DMA hydraulic wireframe`** schematic, `2×2` key telemetry grid, factor chips, quality overlays, and next action card) and **`Evidence & Dispatch`** (**`Signals`**, **`Diagnostics`**, **`Reports & BN`**, **`Case Action`**).
- **Bottom full-width `Shift Crew Schedule` Gantt:** Displays every rostered crew (`CREW-N1`–`D3`) across the UTC shift window (`02:00 – 02:00+`) with the live red **`NOW`** cursor line matching the Replay clock and a toggle tab for **`Acoustic Comparison`** (`What changed?` + `Roster modal`).

### 2. Evidence & dispatch diagnostics & acoustic crew comparison

![Evidence and dispatch diagnostics tab showing OLS, CUSUM, IsolationForest, weighted meters and side-by-side Acoustic Crew Comparison](waterops/docs/screenshots/02-evidence-drawer.png)

- Selecting **`Evidence & Dispatch`** → **`Diagnostics`** presents the full baseline summary (`OLS` calendar-day slopes, `Upper CUSUM` `9.740 σ`, prior-fit `IsolationForest` `Outlier` `score -0.2486`, weighted `<meter>` bars, and expandable `Measurement history and provenance`), while **`Acoustic Comparison`** compares Rank 1 (`Mohammadpur Beribadh`, `85.29`, `CREW-N1`) vs Rank 2 (`Mirpur-10 Block A`, `61.05`, `CREW-N1`) side by side.

### 3. Combined `B+C` degraded queue & `ONNX v4` report clustering

![Scenario B+C degraded queue with amber stale/offline DMA markers and Evidence and Dispatch Reports & BN tab](waterops/docs/screenshots/03-scenario-bc-onnx-review.png)

- **Queue under stacked `B+C`:** Active scenario buttons highlight in cyan, **`Degraded operation`** activates in amber, Mohammadpur (`DMA-GUL-014`) and Mirpur (`DMA-MDP-007`) switch to **`Low · Review`** (`Pressure stale` / `Pressure offline`, orange map pins) and spawn **`Verify telemetry`**, while Dhanmondi (`DMA-DHN-003`) surfaces **`Service callback`** (`45.06`) on **`Pressure Live`**.
- **`Evidence & Dispatch` → `Reports & BN`:** Displays the full Bangla instruction (`বাংলায় সংক্ষিপ্ত নির্দেশনা`), **`ONNX v4`** cluster summary (`10 raw · 4 explicit · 4 service groups`), **`Report groups`**, **`Original reports`**, and candidate repost pairs requiring analyst confirmation (**`Confirm repost`** / **`Keep separate`**).

### 4. Guardrailed bilingual handoff modal (`#review-dialog`)

![Bilingual shift handoff dialog with blurred backdrop, English/Bangla panels, Human Review Required pill and evidence citations](waterops/docs/screenshots/04-bilingual-handoff-modal.png)

- Renders frozen-snapshot **`Shift handoff`** (English) and **`পালা হস্তান্তর`** (Bangla) side by side over a blurred backdrop (`backdrop-filter: blur(10px)`) with the **`Human Review Required`** pill, synchronized hold wording, clickable **`[1]`–`[6]`** evidence anchors expanding **`Evidence at handoff`** accordions, and footer provenance.

### 5. Scenario `C` stale pressure map pins & quality overlay timestamps

![Scenario C integrated Dhaka DMA map showing amber stale/offline pins and Stale Estimated overlay timestamp](waterops/docs/screenshots/05-dma-map.png)

- Directly inside **`Shift priorities`**, Scenario `C` turns `Mohammadpur Beribadh` (`DMA-GUL-014`) and `Mirpur-10 Block A` (`DMA-MDP-007`) amber on the interactive Dhaka Mercator canvas (`+`/`−`/`Reset`/`OSM Dark`), while **`DMA Overview`** displays the separate **`Stale · Estimated`** `quality_overlay` effective timestamp (`2025-12-01 18:00 UTC`).

### 6. Merged Cases, Audit & Role Ablation Studio

![Merged Cases, Audit Timeline, Scenario Resilience and inline Role Ablation studio view](waterops/docs/screenshots/06-cases-audit.png)

- **`Human-owned cases` & `Audit timeline`:** Preserves coordinator ownership (`Owner Shift coordinator · recipient CREW-N1`), surfaces Scenario C dispatch blocks, transitions cases with optimistic concurrency (`Assign` / `Acknowledge` / `Escalate` / `Close`), filters events (`All events`, `Case and analyst`, `Replays and system`), exports audit JSON, and opens immutable recorded snapshots.
- **`Scenario replays & component resilience` + inline `Role Ablation`:** Combines interactive scenario simulation cards (`A`–`E`), component failure toggles (`Disable report role`, `Disable ONNX`, `Disable ranker`, `Restore components`), **`Latest decision changes`**, and an inline **`Role Ablation`** table showing how withholding each role or switching to SLA fallback alters queue ordering.

### 7. CSV Schema Rejections & `ONNX` Benchmark Tab

![Merged Operations Lab showing six schema-rejected rows from invalid_ingest.csv alongside Cases and Scenario Resilience](waterops/docs/screenshots/07-replay-lab.png)

- **`Validation, role ablation & CSV schema lab` (`CSV Ingest & Schema` & `ONNX Benchmark` tabs):** Executes **`Run invalid ingest`** cleanly into a structured table listing all 6 schema-rejected lines (`below_minimum`, `invalid_timestamp`, `unknown_dma`, `invalid_enum`, `invalid_number`, `missing_field`), accepts operator CSV uploads, and provides the inline **`ONNX Benchmark`** evaluation table comparing `ONNX v4` vs `TF-IDF` on cross-script complaints.

### 8. Blurred-backdrop DMA directory & crew roster modals

![All eight DMA records blurred popup modal](waterops/docs/screenshots/08-all-dmas-modal.png)

![Crew capacity & shift roster blurred popup modal](waterops/docs/screenshots/09-crew-capacity-modal.png)

- Clicking **`All 8 DMAs`** / **`All eight DMA records`** or **`Crew capacity`** opens centered `#review-dialog` popups over a blurred backdrop without collapsing/shrinking the Action Queue; selecting any DMA card focuses its Evidence inspector cleanly and closes the dialog, and clicking outside on the blurred backdrop dismisses either popup.

---

## Validation, limits, and decision boundaries

The eight starter CSVs have 55 records and the backcast adds 224 labeled daily observations (`origin="generated"`). Generated data relies on the earliest supplied observation as a scale assumption and cannot establish calibrated field loss volumes or verified valve topology. The reported water-balance gap is `inflow_kl - metered_consumption_kl`. Every dispatch, merge/separation, and case closure remains an explicit human decision; punitive enforcement, billing edits, and autonomous valve control remain out of scope. See [load evidence](waterops/docs/LOAD_TEST.md), [operator walkthrough](waterops/docs/VALIDATION.md), [failure modes](waterops/docs/FALSE_POSITIVES.md), and [blind review results](waterops/docs/BLIND_REVIEW_RESULTS.md).

## Repository contents

- [`waterops/`](waterops) — Complete FastAPI operator app, ONNX Runtime INT8 embedder, bundled [`Data_Pack.zip`](waterops/data/Data_Pack.zip), SQLite snapshot/audit store, scenario replays (`A`–`E`), UI, tests (`42 passed`), screenshots, and validation/load-test docs ([`waterops/docs/`](waterops/docs)).
- [`onnx_embed_bundle_v4/`](onnx_embed_bundle_v4) — Exported multilingual INT8 ONNX embedding bundle & tokenizer.
- [`synthetic_data/`](synthetic_data) & [`synth_data.zip`](synth_data.zip) — Multilingual training/evaluation corpus, CoSENT pairs, weather/telemetry generators, and offline LightGBM datasets.
- [`water_loss_banglish_onnx_pipeline-v4.ipynb`](water_loss_banglish_onnx_pipeline-v4.ipynb) — Final ONNX fine-tuning & INT8 quantization notebook.
- [`prompt.txt`](prompt.txt) — Synthetic Dhaka multilingual corpus generation prompt specification.
