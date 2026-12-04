# System Architecture — NeuraHack Water Operations

This document illustrates the runtime architecture, intelligence fusion pipeline, safety gates, and storage/observability design of the `waterops` platform.

## 1. Three-Layer Compute & Privacy Separation

Keeping heavy model training offline and keeping optional LLM formatting isolated from numeric calculations ensures reliable CPU-only container operation, low latency under load, and strict protection against unverified metrics or prompt injection.

```mermaid
flowchart LR
  L1["1. Offline Model Training\nTrains the Bangla/English text matcher offline\nand saves a compact CPU model for shipping"] --> L2["2. 100% CPU Runtime Desk\nRuns locally on standard CPU with SQLite storage,\nlocal AI matching, trend checks, and safety rules\n(Zero cloud API keys required)"]
  L2 --> L3["3. Optional Bilingual Layout Assistant\nRuns only on shift handoff requests\nSees 5 high-level status flags to pick card layout\n(Never sees raw complaints, names, or numbers)"]
  L3 -- "Uses built-in local template if off or invalid" --> L2
```

## 2. End-to-End Decision & Audit Pipeline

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

## 3. Core Runtime Modules

| Layer | File | Responsibility |
|---|---|---|
| **Web API & Observability** | `app/main.py` | FastAPI HTTP routes (`/api/queue`, `/api/replays`, `/api/ingest`, `/api/cases/*/transitions`, `/api/handoff/*`, `/api/map-tiles/*`), `/health`, `/ready`, Prometheus `/metrics`, security & PII log redaction. |
| **Snapshot Store & Workflow** | `app/service.py` | SQLite WAL transactional state machine (`SNAPSHOT_FORMAT = 8`), replay cutoff management, optimistic concurrency, crew reservations, work blocks, and immutable audit trail. |
| **Data Ingest & Backcast** | `app/data.py` | Organizer `Data_Pack.zip` loader, 10 Draft 2020-12 JSON schema validators, `ground_truth_tag` stripping, and deterministic 28-day baseline generation (`backcast-1`). |
| **Multi-Role Intelligence** | `app/intelligence.py`, `app/diagnostics.py` | Four orthogonal evidence roles (Temporal/NRW, Pressure/Freshness, Citizen Reports, Service Impact/Crews), Policy `1.0.2` weighted scoring, SLA emergency fallback, and OLS/CUSUM/IsolationForest causal diagnostics. |
| **Local Cross-Script AI** | `app/embedder.py`, `app/matcher.py` | Quantized CPU `ONNX v4` INT8 Bangla/Banglish/English matcher with character 3–5-gram `TF-IDF` automatic fallback and analyst merge/separation overrides. |
| **Guardrailed Handoff & Diff** | `app/handoff.py`, `app/llm.py`, `app/comparison.py` | Frozen-snapshot English/Bangla handoff renderer, optional strictly schema-constrained Gemini layout preset selector (`style`, `order` only), and field-by-field snapshot comparison. |
| **Operator UI** | `app/templates/index.html`, `app/static/desk.css`, `app/static/desk.js`, `app/static/review.js` | Two-view obsidian command center (**`Shift Priorities`** with live Dhaka OSM map + merged DMA Inspector + crew Gantt, and **`Lab & Cases`** with Audit, Scenario Resilience, CSV Schema Validation, Role Ablation, and ONNX Benchmark). |

For end-to-end validation evidence and scenario walkthroughs, see [VALIDATION.md](VALIDATION.md), [ABLATION.md](ABLATION.md), and [LOAD_TEST.md](LOAD_TEST.md).
