# NeuraHack Water Operations

A CPU-only, local decision-support platform for the organizer’s synthetic city water utility (WASA-style Non-Revenue Water and leak prioritization). Open the shift queue to compare the top acoustic investigations side by side, inspect multi-role supporting and conflicting evidence, deduplicate multilingual Bangla/Banglish/English reports with analyst confirmation, enforce telemetry and crew-shift safety holds, and replay all challenge scenarios (`A`–`E` and `B+C`) against immutable, auditable snapshots.

> **Live Demo (Render):** [https://neurahack.onrender.com/](https://neurahack.onrender.com/) ([`/ready`](https://neurahack.onrender.com/ready) · [`/health`](https://neurahack.onrender.com/health) · [`/metrics`](https://neurahack.onrender.com/metrics) · [`/docs`](https://neurahack.onrender.com/docs)) — runs on Render's `512 MiB` Free tier with automatic `TF-IDF` candidate retrieval (allow ~30–50 s cold-start spin-up if idle).

> **Clone note (Git LFS):** The quantized INT8 multilingual ONNX model (`model_int8.onnx`, `113.01 MiB`) is stored with **Git LFS**. Run `git lfs install` and `git lfs pull` before running the app or tests from a fresh clone.

---

## UI screenshots and element-by-element walkthrough

All interface views below were captured directly from the running CPU Docker build (`neurahack-waterops:desk-v4.1`, `waterops/app/templates/index.html`, `desk.css`, `desk.js`, `review.js`):

### 1. Shift queue command cockpit, interactive Dhaka map & crew schedule

![Shift priorities command cockpit with Action queue, Dhaka map HUD, Evidence inspector and Shift Crew Schedule Gantt](waterops/docs/screenshots/01-shift-queue.png)

- **Left icon rail & top command bar:** Slim 2-view navigation (**`Shift Priorities`** and **`Lab & Cases`** plus 1-click modal/refresh triggers for `Crew Roster`, `Snapshot Diff`, and `Refresh`). Top bar displays breadcrumbs, compact single-line **`Role health`** LED indicators (`Temporal`, `Pressure`, `Reports`, `Impact`, `Ranker` glowing green when healthy and red on outage/fallback), global queue search, live UTC clock, **`Crew capacity`** & **`All 8 DMAs`** popup buttons, and **`Desk online`** / **`Degraded operation`** status pill.
- **Scenario replays strip & 3-column bento cockpit:** Compact `Scenario Replays` ribbon (`A`–`E`, `B+C`, `E:closure`, `Reset demo`) above a locked-height 3-column command workspace:
  - **Left — `Action queue`:** Quick filter tabs (`All`, `Acoustic`, `Callback`, `Review`), dropdown filters, **`Priority Order`** / **`Fallback Order`** badge, striped hatch priority cards (`#1 · DMA-GUL-014` `85.29`, `#2 · DMA-MDP-007` `61.05`, etc.), and the **`All eight DMA records`** popup trigger.
  - **Center — Interactive Dhaka DMA map:** Inverted neutral dark slate **OpenStreetMap Dhaka** layer (`/api/map-tiles/...` with offline tactical grid fallback), zoom/reset controls, critical sites (`+`), GeoJSON polygons, glowing selected DMA halo, and a frosted bottom-left telemetry HUD (`Balance Gap`, `Night Flow`, `Pressure`, `SLA / Sites`).
  - **Right — Unified DMA Inspector (`DMA Overview` & `Evidence & Dispatch` tabs):** Merged full-height panel anchored by the DMA header (`DMA-GUL-014 · Mohammadpur Beribadh`, Pressure badge, 1-click **`Assign crew`** & **`Handoff`** popups) and a two-tab top switcher: **`DMA Overview`** (`Night flow & gap trend` canvas vs **`DMA hydraulic wireframe`** schematic, `2×2` key telemetry grid, factor chips, quality overlays, and next action card) and **`Evidence & Dispatch`** (**`Signals`**, **`Diagnostics`**, **`Reports & BN`**, **`Case Action`**).
- **Bottom full-width `Shift Crew Schedule` Gantt:** Displays every rostered crew (`CREW-N1`–`D3`) across the UTC shift window (`02:00 – 02:00+`) with the live red **`NOW`** cursor line matching the Replay clock and a toggle tab for **`Acoustic Comparison`**.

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

## Required deliverables & judge evidence map

Every core deliverable and rubric requirement is directly linked below:

| Deliverable / Rubric | What it demonstrates | Direct links & commands |
|---|---|---|
| **1. End-to-end code, Compose & Dockerfile** | Full CPU FastAPI + SQLite WAL + INT8 ONNX Runtime application | [`waterops/`](waterops) · [`compose.yaml`](waterops/compose.yaml) · [`Dockerfile`](waterops/Dockerfile) · [`requirements.txt`](waterops/requirements.txt) · [`app/`](waterops/app) |
| **2. Setup & one-command deploy** | Single `docker compose up --build` serving on port `8000` (or `NEURAHACK_PORT`) | [Run & deploy instructions](#run-cli--live-demo-walkthrough) |
| **3. Architecture diagram** | 3-layer compute/LLM separation & 5-stage fusion/safety pipeline | [`docs/ARCHITECTURE.md`](waterops/docs/ARCHITECTURE.md) · [`VALIDATION.md`](waterops/docs/VALIDATION.md#architecture-and-provenance) |
| **4. Intelligence roles (4 roles) & validation** | Temporal/NRW, Pressure/Freshness, Multilingual Reports, Service Impact/Crews + Policy `1.0.2` | [`intelligence.py`](waterops/app/intelligence.py) · [`diagnostics.py`](waterops/app/diagnostics.py) · [`VALIDATION.md`](waterops/docs/VALIDATION.md) · [`ABLATION.md`](waterops/docs/ABLATION.md) · [`BLIND_REVIEW_RESULTS.md`](waterops/docs/BLIND_REVIEW_RESULTS.md) |
| **5. Operator UI (via Compose)** | Dark command console (`Shift Priorities` & `Lab & Cases`) at `http://127.0.0.1:8000` | [`index.html`](waterops/app/templates/index.html) · [`desk.js`](waterops/app/static/desk.js) · [`review.js`](waterops/app/static/review.js) · [UI tour](#ui-screenshots-and-element-by-element-walkthrough) |
| **6. Data Note & Responsible-Design Note** | Full disclosure of synthetic data, pretrained `ONNX v4`, prior-fit `IsolationForest`, discarded `LightGBM`, and layout-only Gemini API boundaries | [Data Note & Responsible-Design Note](#data-note--responsible-design-note) · [`FALSE_POSITIVES.md`](waterops/docs/FALSE_POSITIVES.md) · [`REPORT_REVIEW.md`](waterops/docs/REPORT_REVIEW.md) |
| **7. Observability evidence** | `/health`, `/ready`, Prometheus `/metrics`, redacted audit JSON, restart checks & screenshots | [`main.py`](waterops/app/main.py) · [`service.py`](waterops/app/service.py) · [`deployment.json`](waterops/docs/deployment.json) · [`case-restart.json`](waterops/docs/case-restart.json) · [Screenshots `01`–`09`](waterops/docs/screenshots/01-shift-queue.png) |
| **8. Resilience demonstration** | Stale/offline crew dispatch holds (`C`), CSV schema rejections (`invalid_ingest`), role/ranker outages (`Reports`/`Ranker` red LEDs), ONNX `TF-IDF` fallback & restart recovery | [Resilience walkthrough](#five-minute-live-demo-steps) · [`matcher.py`](waterops/app/matcher.py) · [`data.py`](waterops/app/data.py) |
| **9. Load-test method & results** | `k6` 10 / 25 / 50-VU trials (`0` errors, `235.81 RPS`, `8.76 ms` queue p95) & Compose restart verification | [`docs/LOAD_TEST.md`](waterops/docs/LOAD_TEST.md) · [`k6-10-vu.json`](waterops/docs/k6-10-vu.json) · [`k6-25-vu.json`](waterops/docs/k6-25-vu.json) · [`k6-50-mixed.json`](waterops/docs/k6-50-mixed.json) · [`queue.k6.js`](waterops/tests/queue.k6.js) · [`mixed.k6.js`](waterops/tests/mixed.k6.js) |
| **10. Automated verification suite** | 42 passing tests covering ranking, replays, leakage isolation, holds, PII redaction & tile bounds | [`test_desk.py`](waterops/tests/test_desk.py) · [`test_diagnostics.py`](waterops/tests/test_diagnostics.py) · [`test_review_workflow.py`](waterops/tests/test_review_workflow.py) |

### 90-second judge path

| Rubric | Judge action | Direct evidence |
|---|---|---|
| **Intelligence and fusion · 25** | Open **Shift priorities**, compare GUL vs. MDP factors, then check **Lab & Cases → Role Ablation** | [Intelligence & fusion](waterops/app/intelligence.py) · [Role ablation](waterops/docs/ABLATION.md) · [Blind review results](waterops/docs/BLIND_REVIEW_RESULTS.md) |
| **Operator app and case workflow · 20** | Assign `CREW-N1` in **Shift priorities**, inspect **Evidence & Dispatch**, and track **Lab & Cases** (`/api/audit`) | [Case workflow](waterops/app/service.py) · [UI & drawer](waterops/app/static/desk.js) · [Operator walkthrough](waterops/docs/VALIDATION.md) |
| **Data ingest and scenarios · 15** | Trigger **Run invalid ingest**, check `origin` provenance in `Diagnostics`, and run **Replay B+C → Diff** | [Schema & backcast](waterops/app/data.py) · [Snapshot comparison](waterops/app/comparison.py) · [Scenario evidence](waterops/docs/VALIDATION.md) |
| **Resilience and safe behavior · 15** | Replay **C** to see stale/offline crew holds, review report matches, and toggle **Disable ranker / ONNX / report role** | [Fallback matcher](waterops/app/matcher.py) · [Bilingual handoff](waterops/app/handoff.py) · [Resilience guide](waterops/docs/FALSE_POSITIVES.md) |
| **Deployment, observability and load test · 15** | Start with Compose from `waterops/`, inspect `/health`, `/ready`, and `/metrics`, and review the 10/25/50-VU k6 trials | [Compose & service](waterops/compose.yaml) · [API & health](waterops/app/main.py) · [Load & restart report](waterops/docs/LOAD_TEST.md) |
| **Documentation and problem understanding · 10** | Review [`docs/ARCHITECTURE.md`](waterops/docs/ARCHITECTURE.md), the 28-day backcast scale assumption, Data Note, and false-positive boundaries | [Architecture](waterops/docs/ARCHITECTURE.md) · [False positives](waterops/docs/FALSE_POSITIVES.md) · [Blind worksheet](waterops/docs/REPORT_REVIEW.md) |

---

## Compute, LLM guardrail, and composable fusion strategy

### Three-layer compute & LLM separation

Keeping model training offline and keeping optional LLM calls off the hot queue path prevents deployment fragility, load-test timeouts, and unverified numbers. The platform splits responsibilities strictly across three layers:

```mermaid
flowchart LR
  L1["1. Offline Model Training\nTrains the Bangla/English text matcher offline\nand saves a compact CPU model for shipping"] --> L2["2. 100% CPU Runtime Desk\nRuns locally on standard CPU with SQLite storage,\nlocal AI matching, trend checks, and safety rules\n(Zero cloud API keys required)"]
  L2 --> L3["3. Optional Bilingual Layout Assistant\nRuns only on shift handoff requests\nSees 5 high-level status flags to pick card layout\n(Never sees raw complaints, names, or numbers)"]
  L3 -- "Uses built-in local template if off or invalid" --> L2
```

- **Offline Training & Export ([`water_loss_banglish_onnx_pipeline-v4.ipynb`](water_loss_banglish_onnx_pipeline-v4.ipynb)):** Fine-tunes `kazalbrur/bangla-embed-e5-small-banglish` with `CoSENTLoss` (portable offline training), validates zero train/Scenario-B leakage, quantizes to CPU `model_int8.onnx` (`qint8`), and separately benchmarks LightGBM offline (evaluated and discarded from production). Docker runtime runs strictly on standard CPU.
- **100% CPU Runtime (`waterops/`):** One `docker compose up --build` inside `waterops/` starts FastAPI, SQLite WAL (`SNAPSHOT_FORMAT = 8`), CPU ONNX Runtime INT8 (with zero-dependency character 3–5-gram `TF-IDF` fallback), causal statistical diagnostics (`OLS` / `CUSUM` / prior-fit `IsolationForest`), deterministic Policy `1.0.2`, Prometheus `/metrics`, and `k6` verification. Zero API keys are needed to boot or operate.
- **Architectural Bilingual Guardrail (`waterops/app/handoff.py`, `waterops/app/llm.py`):** External Gemini calls only run on demand (`POST /api/handoff/{key}?snapshot_id=...`) with a `10` second default deadline (`GEMINI_TIMEOUT_SECONDS`, `1–30 s`). Instead of letting an LLM generate free prose and filtering numbers afterward, **Gemini never sees citizen complaint text, actor names, or numeric readings** — it sees only 5 coarse metadata tags (`action`, `case_status`, `review_required`, `pressure`, integer `reports`) and selects two allowlisted layout enums (`style`: `shift` | `brief`; `order`: `readings_first` | `reports_first`) validated via `additionalProperties: false` and Python set equality. Every English/Bangla number, `Human review required` notice, dispatch hold, clickable `[n]` evidence reference, and non-punitive sentence is rendered locally from the frozen snapshot, falling back cleanly to the local template whenever `GEMINI_MODE=off`, credentials are missing, or a timeout/mismatch occurs.

### Composable Role Fusion (`Policy 1.0.2`) & Why `B+C` Stacks Safely

Instead of brittle scenario switches (`if B / elif C`), independent evidence predicates evaluate per DMA and compose orthogonally:

```mermaid
flowchart TD
  R["Independent Role Checks for Each City Zone"] --> SA["Scenario A · Billing Check\nDetects billing flags or negative balance gaps\nRoutes to Meter & Billing Audit instead of sending a leak crew"]
  R --> SD["Scenario D · Heat Demand vs. Ongoing Leak\nSeparates normal daytime demand growth (inflow and billing rising together)\nfrom genuine multi-day night-flow leaks confirmed by trend shifts"]
  R --> SB["Scenario B · Burst Complaint Filter\nGroups repeated citizen complaints cleanly\nSchedules callback verification when meter flow remains normal"]
  R --> SC["Scenario C · Stale Sensor Safety\nFlags stale or offline sensors per zone without altering original timestamps\nWithholds pressure boosts and creates a Sensor Check action first"]
  SA & SD & SB & SC --> POL["Combined Priority Score & Crew Safety Gate\nBalances evidence strength, nearby schools/clinics, deadlines, and backlog age\nAutomatically holds crew dispatch whenever data is unverified or degraded"]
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
  subgraph S1["1. Data Ingestion, Validation & History Setup"]
    direction TB
    IN_SRC["Input Sources\nLoads baseline city data across 8 zones and any operator-uploaded CSV updates"]
    IN_VAL["Safety & Schema Checks\nChecks dates, numbers, locations, and zone IDs cleanly\nStrips hidden evaluation labels and logs invalid lines without crashing"]
    IN_HIST["28-Day Clean Baseline Backcast\nFills in steady prior daily history so every zone has a fair comparison window"]
    IN_SRC --> IN_VAL --> IN_HIST
  end

  subgraph S2["2. Safe Snapshot Storage & Time Cutoff"]
    direction TB
    ST_WAL["Atomic Decision Snapshots\nSaves every action safely in SQLite, hides future events past the active shift clock,\nand keeps sensor staleness timestamps separate from meter reading times"]
  end

  IN_HIST --> ST_WAL

  subgraph S3["3. Four Independent Analysis Roles"]
    direction TB
    subgraph R1["Role 1: Water Flow & Loss Trends"]
      direction TB
      R1_MED["Baseline Comparison\nCompares latest night flow and water-balance gap against each zone's clean history"]
      R1_SIG["Pattern Recognition\nFlags multi-day leaks, normal demand growth, billing spikes, or post-repair recovery"]
      R1_DIA["Supporting Trend Evidence\nCalculates trend slopes, shift alerts, and outlier scores for operator review (ignored during outages)"]
      R1_MED --> R1_SIG --> R1_DIA
    end

    subgraph R2["Role 2: Pressure Sensor Health"]
      direction TB
      R2_SEN["Feed Freshness Check\nClassifies each zone's pressure sensors as live, stale, offline, or unknown"]
      R2_COR["Verification Boost Gate\nOnly boosts leak confidence when an active drop comes from a healthy live sensor"]
      R2_SEN --> R2_COR
    end

    subgraph R3["Role 3: Citizen Complaints & Bilingual Matcher"]
      direction TB
      R3_LOC["Location Cleanup & Mapping\nCleans Bangla and English reports from the past 6 hours and maps them to city zones;\nflags unclear addresses for manual review"]
      R3_CLS["Topic Filtering & Analyst Overrides\nSeparates water-supply complaints from drainage issues and honors past operator merge decisions"]
      R3_MAT["Local AI Duplicate Grouping\nRuns locally on CPU to group likely reposts and cross-language duplicates;\nproposes pairs for human approval without auto-merging"]
      R3_LOC --> R3_CLS --> R3_MAT
    end

    subgraph R4["Role 4: Community Impact & Shift Crews"]
      direction TB
      R4_IMP["Impact & Urgency Scoring\nWeights proximity to hospitals, clinics, and schools alongside deadline urgency and open age"]
      R4_CRW["Live Crew Roster Match\nFinds qualified field crews currently on shift with open job capacity"]
      R4_IMP --> R4_CRW
    end
  end

  ST_WAL --> R1_MED
  ST_WAL --> R2_SEN
  ST_WAL --> R3_LOC
  ST_WAL --> R4_IMP

  subgraph S4["4. Action Prioritization & Safety Holds"]
    direction TB
    CAN_GEN["Build Candidate Actions\nCreates recommended next steps per zone (Acoustic survey, Check sensor, Customer callback, Billing audit)"]
    CAN_REO["Re-open & Outage Protection\nKeeps closed cases closed unless newer evidence arrives, and flags any failed role for human review"]
    DEC_OUT{"Is the Main Priority Ranker Online?"}
    SC_MAIN["Weighted Priority Ranking\nRanks actions using evidence strength, community impact, deadline urgency, and case age"]
    SC_FALL["Emergency Deadline Fallback\nSwitches smoothly to deadline-first sorting and marks items for human verification"]
    HOLD_CHK{"Are Sensors Degraded or Verification Pending?"}
    HOLD_YES["Hold Crew Dispatch\nLocks crew assignment until sensor data or complaints are verified first"]
    HOLD_NO["Ready for Crew Selection\nLists available on-shift crews for coordinator assignment"]

    CAN_GEN --> CAN_REO --> DEC_OUT
    DEC_OUT -- "Yes" --> SC_MAIN --> HOLD_CHK
    DEC_OUT -- "No (Outage)" --> SC_FALL --> HOLD_CHK
    HOLD_CHK -- "Yes" --> HOLD_YES
    HOLD_CHK -- "No" --> HOLD_NO
  end

  R1_DIA --> CAN_GEN
  R2_COR --> CAN_GEN
  R3_MAT --> CAN_GEN
  R4_CRW --> CAN_GEN

  subgraph S5["5. Human Decisions, Audit Log & Bilingual Shift Handoff"]
    direction TB
    UI_OUT["Operator Command Desk\nDisplays ranked actions, interactive Dhaka map, trends, crew timeline, and inline ablation lab"]
    WF_TR["Human-Owned Case Workflow\nCoordinators manually assign crews, acknowledge alerts, verify stalls, escalate, or close cases with full audit trail"]
    HO_START["Operator Requests Bilingual Handoff Summary"]
    HO_MODE{"Optional Cloud Layout Mode Enabled?"}
    HO_GEM["Layout Preset Selection Only\nReceives 5 coarse status flags (no readings or private text) and returns a safe layout preset"]
    HO_TPL["Built-In Local Template\nGenerates layout offline whenever cloud mode is off, unconfigured, or timed out"]
    HO_FIN["Grounded English & Bangla Handoff Card\nFills all numbers, crew holds, review badges, and clickable source links directly from local records"]

    UI_OUT --> WF_TR
    UI_OUT --> HO_START
    WF_TR --> HO_START
    HO_START --> HO_MODE
    HO_MODE -- "Yes" --> HO_GEM --> HO_FIN
    HO_MODE -- "No / Fallback" --> HO_TPL --> HO_FIN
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

Use Python 3.11 or 3.12 (`waterops/app/templates/index.html`, `waterops/app/static/desk.css`, `waterops/app/static/desk.js`, `waterops/app/static/review.js`). Native state is in `waterops/state/desk.sqlite3`. Set `NEURAHACK_PACK` and `NEURAHACK_DB` to override paths. In Compose, run `docker compose up --build` (defined in `waterops/Dockerfile` and `waterops/compose.yaml`), which binds `${PORT:-8000}` and serves on **`http://127.0.0.1:8000`** by default (set `NEURAHACK_PORT` — for example `NEURAHACK_PORT=8774` — if port `8000` is already in use). The app runs on CPU and needs no API key. [Operator desk](http://127.0.0.1:8000) · [Readiness](http://127.0.0.1:8000/ready) · [API documentation](http://127.0.0.1:8000/docs)

**Deploy to Render ([`render.yaml`](render.yaml) / root [`Dockerfile`](Dockerfile)) — Live at [https://neurahack.onrender.com/](https://neurahack.onrender.com/):** Connect this repository as a Render Blueprint (`render.yaml`) or directly as a Docker Web Service (`Dockerfile Path: ./Dockerfile` at repo root, dynamic `$PORT`, `/ready` health check). When Render's runtime `RENDER=true` flag is present and `NEURAHACK_MATCHER` is unset, the app automatically selects `TF-IDF` (`~115 MiB` RAM) so `512 MiB` Free/Starter instances do not hit Render's memory limit; set `NEURAHACK_MATCHER=onnx` explicitly on `>= 2 GiB` plans with Git LFS. Alternatively deploy as a Python Web Service (`Root Directory: waterops`, `Build: pip install -r requirements.txt`, `Start: uvicorn app.main:app --host 0.0.0.0 --port $PORT`).

### CLI & Operator Tools

- **Shift priorities** combines the searchable/filterable **Action queue**, live **OpenStreetMap Dhaka** Mercator map (`EPSG:3857` via `/api/map-tiles/{z}/{x}/{y}.png` with automatic offline tactical grid fallback, pan/wheel zoom, polygons, 8 centroids, and critical sites), merged two-tab **DMA Inspector** (**`DMA Overview`** trends/schematic + **`Evidence & Dispatch`** signals/diagnostics/`Reports & BN`/`Case Action`), bottom **`Shift Crew Schedule`** Gantt with red `NOW` line & **`Acoustic Comparison`** toggle, and blurred **`All 8 DMAs`** / **`Crew capacity`** popups.
- **Role health bar** displays live green/red LED indicators across all five analytical roles in the top bar.
- **Scenario replay strip** runs `A`–`E` and `B+C` directly from the header strip.
- **Lab & Cases (`Cases & lab`)** integrates human case transitions, filterable audit timeline & snapshot archive, interactive scenario cards & component failure toggles, snapshot comparison diffs, CSV validation ingest (`invalid_ingest` table), inline **`Role Ablation`**, and inline **`ONNX Benchmark`**.
- **CLI (`waterops/app/cli.py`):** `python -m app.cli status`, `python -m app.cli replay B C`, `python -m app.cli replay E --closure-only`, `python -m app.cli ingest citizen_reports reports.csv`.

### Five-Minute Live Demo Steps

1. Open GUL and MDP from **Shift priorities** or toggle **`Acoustic Comparison`** (`85.29` vs. `61.05`, gap `72` vs. `160 kL/day`, eligible crew `CREW-N1`), and inspect `All 8 DMAs` or `Crew capacity` popups.
2. Trigger **B** or **C** (`B+C` in one click or in either order) and switch the right inspector between **`DMA Overview`** and **`Evidence & Dispatch`** (`Reports & BN`, `Diagnostics`).
3. On a clean opening shift, choose **CREW-N1** under **`Evidence & Dispatch` → `Case Action`** before recording an assignment. After C, acoustic actions require verification (`work_block`).
4. Replay **E:closure**, then **E** to advance from recorded repair (`20:15 UTC`) to midnight recovery (`00:00 UTC`). Click **Reset demo** to restore opening state.
5. Open **Lab & Cases** (`Cases & lab`), run **Run invalid ingest** to inspect the six schema rejections, switch to **`Role Ablation`** & **`ONNX Benchmark`**, and test resilience: **`Disable report role`** & **`Disable ranker`** turn the corresponding **`Role health`** LEDs red (`Reports` / `Ranker`), while **`Disable ONNX`** switches matching to offline `TF-IDF · fallback` and raises `Degraded operation` + `Low · Review` until **`Restore components`** is clicked.

Observability endpoints served when running: [`http://127.0.0.1:8000/health`](http://127.0.0.1:8000/health), [`http://127.0.0.1:8000/ready`](http://127.0.0.1:8000/ready), and [`http://127.0.0.1:8000/metrics`](http://127.0.0.1:8000/metrics), backed by persisted restart verification JSON ([`deployment.json`](waterops/docs/deployment.json), [`case-restart.json`](waterops/docs/case-restart.json)) and `k6` artifacts ([`LOAD_TEST.md`](waterops/docs/LOAD_TEST.md), [`k6-10-vu.json`](waterops/docs/k6-10-vu.json), [`k6-25-vu.json`](waterops/docs/k6-25-vu.json), [`k6-50-mixed.json`](waterops/docs/k6-50-mixed.json)).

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

- **Automated test suite:** **43 passed** (`waterops/tests/test_desk.py`, `tests/test_diagnostics.py`, `tests/test_review_workflow.py`), covering opening rank/scores, Scenarios `A`–`E`, both `B+C` orders, `invalid_ingest.csv` rejections, label-leakage isolation, PII log redaction, non-punitive bilingual templates, concurrent crew locks, work blocks, repeated-sensor telemetry follow-ups, partial first meter rows, analyst merge/separation persistence, causal diagnostics parity, strict LLM schema/citation/review-flag guardrails, OSM map-tile bounds, SQLite read fallback cache, Render `TF-IDF` default/override behavior, and non-closure work-order updates.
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

## Data Note & Responsible-Design Note

- **Synthetic Data Disclosure:** All runtime operations consume the organizer’s synthetic city dataset ([`Data_Pack.zip`](waterops/data/Data_Pack.zip), 55 baseline rows across 8 DMAs) extended by the deterministic 28-day baseline generator (`origin="generated"`, `generator_version="backcast-1"`, 224 synthetic rows derived solely from earliest clean readings). Offline model training and stress tests used the synthetic three-stream corpus in [`synthetic_data/`](synthetic_data) / [`synth_data.zip`](synth_data.zip), explicitly screened for zero PII (no phone numbers, emails, or account IDs) and zero train/Scenario-B text leakage.
- **Pretrained & Local Models Disclosure:** Cross-script Bangla/Banglish/English duplicate suggestion runs offline on CPU using quantized `model_int8.onnx` (`ONNX v4`, fine-tuned from pretrained [`kazalbrur/bangla-embed-e5-small-banglish`](water_loss_banglish_onnx_pipeline-v4.ipynb)), with a non-neural character 3–5-gram `TF-IDF` fallback. Evidence-only anomaly checks use prior-fit scikit-learn `IsolationForest` alongside OLS and Upper CUSUM without altering priority scores. An offline `LightGBM` ranking prototype failed Scenario A/C safety checks and was discarded from production.
- **LLM API Boundaries & Human Responsibility:** No external LLM API runs in queue ranking, report deduplication, or baseline diagnostics (`GEMINI_MODE=off` requires zero keys or network calls). When `GEMINI_MODE` (`race`/`single`) is enabled for optional **`Bilingual handoff`**, Gemini receives only 5 discrete metadata tags (`action`, `case_status`, `review_required`, `pressure`, `reports`) and returns two schema-enforced layout enums (`style`, `order`) — never seeing raw complaint text, names, or telemetry numbers. Every numerical readout, `[n]` evidence link, dispatch safety block, crew booking, repost merge, and case closure remains deterministic and strictly human-owned; automated valve shutoffs, billing edits, and punitive enforcement remain out of scope.
- **Scale Limits & Decision Boundaries:** Generated baselines rely on earliest supplied readings as a scale assumption and cannot establish calibrated field loss volumes or verified valve topology. The water-balance gap is defined as `inflow_kl - metered_consumption_kl`. See [`docs/ARCHITECTURE.md`](waterops/docs/ARCHITECTURE.md), [`docs/LOAD_TEST.md`](waterops/docs/LOAD_TEST.md), [`docs/VALIDATION.md`](waterops/docs/VALIDATION.md), [`docs/FALSE_POSITIVES.md`](waterops/docs/FALSE_POSITIVES.md), and [`docs/BLIND_REVIEW_RESULTS.md`](waterops/docs/BLIND_REVIEW_RESULTS.md).

## Repository contents

- [`waterops/`](waterops) — Complete FastAPI operator app, ONNX Runtime INT8 embedder, bundled [`Data_Pack.zip`](waterops/data/Data_Pack.zip), SQLite snapshot/audit store, scenario replays (`A`–`E`), UI, tests (`43 passed`), screenshots, and validation/load-test docs ([`waterops/docs/`](waterops/docs)).
- [`render.yaml`](render.yaml) & root [`Dockerfile`](Dockerfile) — Render Web Service Blueprint and repo-root Docker entry (`$PORT` binding, `/ready` health check; [`waterops/Dockerfile`](waterops/Dockerfile) remains intact for Compose inside `waterops/`).
- [`onnx_embed_bundle_v4/`](onnx_embed_bundle_v4) — Exported multilingual INT8 ONNX embedding bundle & tokenizer.
- [`synthetic_data/`](synthetic_data) & [`synth_data.zip`](synth_data.zip) — Multilingual training/evaluation corpus, CoSENT pairs, weather/telemetry generators, and offline LightGBM datasets.
- [`water_loss_banglish_onnx_pipeline-v4.ipynb`](water_loss_banglish_onnx_pipeline-v4.ipynb) — Final ONNX fine-tuning & INT8 quantization notebook.
- [`prompt.txt`](prompt.txt) — Synthetic Dhaka multilingual corpus generation prompt specification.
