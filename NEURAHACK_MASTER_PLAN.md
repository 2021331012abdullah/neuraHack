# NeuraHack 2026 · Water loss and leak prioritization

**Seven-hour engineering and demonstration plan**

At 18:00 UTC on December 1, one acoustic crew is free. Mirpur-10 has a water-balance gap of 160 kL/day. Mohammadpur Beribadh has a smaller gap of 72 kL/day, an older work order, a clinic, a school, and recent pressure complaints. A coordinator needs to choose where the crew goes, explain why the other case can wait, and reconsider when the evidence changes. Build the application around that decision.

The engineering target is a working CPU deployment that accepts the organizer’s files, calculates recommendations, records human decisions, reproduces the five scenarios, and serves the queue during a failure. **By hour four, a teammate must be able to replay B, C, and B+C from a fresh baseline.** Everything in this file describes intended behavior. Numerical thresholds, policy weights, time budgets, and load targets are team design choices. Counts, dates, units and scenario readings below come from the supplied pack.

## Contents

1. [Scoring and scope](#1-scoring-and-scope)
2. [Data inventory and opening shift](#2-data-inventory-and-opening-shift)
3. [Stack and architecture](#3-stack-and-architecture)
4. [Ingest, time and baseline history](#4-ingest-time-and-baseline-history)
5. [Four intelligence roles](#5-four-intelligence-roles)
6. [Fusion, ranking and crew assignment](#6-fusion-ranking-and-crew-assignment)
7. [Operator experience and case history](#7-operator-experience-and-case-history)
8. [Scenario acceptance tests](#8-scenario-acceptance-tests)
9. [Validation, resilience and load](#9-validation-resilience-and-load)
10. [Seven-hour execution schedule](#10-seven-hour-execution-schedule)
11. [Cut order and optional models](#11-cut-order-and-optional-models)
12. [Submission and live demonstration](#12-submission-and-live-demonstration)

## 1. Scoring and scope

| Rubric dimension | Points | Evidence to put in front of the judge |
|---|---:|---|
| Intelligence and fusion | 25 | Four identifiable roles affect the queue. Open a decision to show the supporting and conflicting evidence, confidence, and action. |
| Operator app and case workflow | 20 | Compare two candidate investigations, assign a named crew, acknowledge the assignment, and inspect the status history. |
| Ingest and scenarios | 15 | Typed loading, six explained rejections, labeled synthetic history, and deterministic B/C replays. |
| Resilience and safe behavior | 15 | Affected DMAs lose confidence independently. A disabled decision component activates a visible fallback. An operator owns each operational decision. |
| Deployment, observability and load | 15 | Clean launch, readiness check, structured logs and a measured test of the queue API. |
| Documentation and problem understanding | 10 | Architecture diagram, data assumptions, known false positives, reproducible commands, and responsible-design boundaries. |

The brief requires an operator UI, backend, at least three rank-affecting intelligence roles, a dedicated fusion policy, at least two evidenced risk patterns, human case ownership, documented history extension, deployment, observability, resilience and load-test evidence. Section 12 names eight baseline CSVs to load despite the broader minimum of two source types. Map context and a Bengali alert are recommended. The organizers supply no simulator. Their example rank, loss band, report count and 45-minute delay are illustrative. See §§6–16 of the [organizer’s problem statement](NeuraHack_2026___AI_Hackathon_Problem_Statement.pdf).

## 2. Data inventory and opening shift

All asset identifiers, coordinates, shapes and readings are synthetic. A zone code is a database identifier. Use the master and gazetteer to interpret it. The archive contains **29 substantive files**: one README, ten schemas, eleven sample files and seven scenario payloads across A–E. There are **78 CSV data rows** across the archive. [Organizer’s data pack](Data_Pack.zip)

| Baseline file | Count | Operational use |
|---|---:|---|
| `dma_master.csv` | 8 | Area name, centroid, population estimate, pipe length, zone and master key. |
| `dma_metrics.csv` | 17 | Daily metered consumption, measured inflow, minimum night flow and quality. Three DMAs have four days each. Five have one day each. |
| `citizen_reports.csv` | 5 | Reports in Bangla, English and Banglish with uneven location and duplicate information. |
| `work_orders.csv` | 4 | Open work, type, SLA snapshot, opening time and assignee role. |
| `pressure_events.csv` | 3 | Timestamped events, severity, observed kPa and sensor. The pack supplies event records and a later feed-status overlay. |
| `critical_sites.csv` | 5 | Two clinics, two schools and one hospital. Use the supplied DMA membership for potential exposure. |
| `crews.csv` | 5 | Skill, status, UTC shift window, role and maximum jobs per shift. |
| `landmark_gazetteer.csv` | 8 | Location-specific Bangla, English and Banglish aliases. |
| **Baseline CSV total** | **55** | Verify per-file counts, distinct keys and valid DMA references on first boot. |

The remaining sample files are a two-polygon GeoJSON, six intentionally invalid metric rows and two partial holdout rows. Load the latter two CSVs in isolated tests. The ten schemas cover the eight baseline entity types and the two special JSON updates in C and E.

### Values that should survive every implementation choice

| DMA | Reading or event | What the evidence permits |
|---|---|---|
| `DMA-GUL-014` · Mohammadpur Beribadh | Daily gap **35 → 42 → 55 → 72** kL/day. Night flow **18.2 → 19.1 → 19.8 → 21.5** kL/h. `PE-4401` opened at 14:00 UTC on Dec 1, with medium severity and no end time. | Compare the growing gap against the DMA’s baseline. Inspect the clinic, school, reports and `WO-8831`, with 36 hours remaining at the opening snapshot. |
| `DMA-MDP-007` · Mirpur-10 Block A | Daily gap **10 → 10 → 155.5 → 160**. Night flow **15.0 → 15.2 → 22.8 → 23.4**. Its high-severity pressure event ended Nov 30 at 22:00 UTC. | The demand-like change precedes a marked loss signal. `WO-9012` is an assigned pressure survey, with 72 hours remaining. The historical pressure event stays visible with its end time. |
| `DMA-DHN-003` · Dhanmondi Rd 27 West | Gaps **9.8 → 10.2 → −129.3 → 9.5**. Billing batch on Nov 30. | Explain the negative gap using the consumption spike and stable inflow/night flow. Retain the existing meter-audit order. |
| `DMA-JTR-002` · Jatrabari Kadamtali | Opening gap **15**, night flow **14.1**, a hospital and open suspected-leak order `WO-9155`. | The next day’s billing artifact raises a separate audit question. Closing the pending investigation requires a human decision. |
| UTT-011, BRD-005, MOT-012, MDP-019 | Opening gaps **7, 22, 12 and 10** kL/day respectively. One supplied day each. | Display the single observation and the generated share of the baseline. Confidence in a historical trend is limited. |

Throughout the UI, label `inflow_kl − metered_consumption_kl` **water-balance gap** and identify the README’s term *apparent loss* in the tooltip. IWA/AWWA use “apparent losses” for a narrower water-audit category. GUL’s gap increased **37 kL/day** between the first and fourth supplied days. Night flow increased **3.3 kL/h** over the same dates. Show these as two separate measurements. A quantitative daily physical-leakage estimate would require legitimate night consumption and a suitable pressure profile. The pack supplies neither. [AWWA water-loss terminology](https://www.awwa.org/resource/water-loss-control/) · [IWA DMA guidance on minimum night flow](https://www.leakssuitelibrary.com/wp-content/uploads/2026/01/IWA-DMA-Guidance-Notes-2024.pdf#page=50)

## 3. Stack and architecture

| Layer | Team choice |
|---|---|
| Runtime and API | Python 3.12, FastAPI, Uvicorn, one CPU application process. |
| Parsing and validation | Python `zipfile`, `csv`, `json`; `jsonschema[format]` with Draft 2020-12 format checking; Pydantic for application requests. |
| Persistence | Python `sqlite3`, foreign keys enabled per connection, WAL on a local persistent volume, short write transactions. |
| Intelligence | NumPy, scikit-learn character TF-IDF and cosine similarity, ordinary Python functions for features, fusion and policy. |
| UI | Jinja2, vanilla JavaScript and CSS, locally bundled Chart.js. Optional Leaflet with local assets. Queue, evidence drawer and case view work without internet. |
| Deployment | Docker Compose. Bundle code, frontend assets and the fixed policy. Mount or package the original ZIP using one documented convention. Record tested dependency and image versions. |
| Evidence | pytest, FastAPI TestClient, structured JSON logs, Prometheus client metrics, and k6 in a Compose load-test profile. |

```mermaid
flowchart LR
    P["Baseline, generated history and scenario files"] --> I["Normalize and validate"]
    I --> DB[("SQLite observations, cases and audit")]
    I --> Q["Rejected rows and reason codes"]
    DB --> T["Temporal role"]
    DB --> H["Pressure role"]
    DB --> R["Citizen report role"]
    DB --> O["Impact and crew role"]
    T --> F["Fuse findings and rank candidate actions"]
    H --> F
    R --> F
    O --> F
    F --> S["Versioned decision snapshot"]
    S --> U["Operator queue and evidence drawer"]
    U --> C["Human case transition"]
    C --> DB
    I --> M["Health, metrics and logs"]
    F --> M
    C --> M
```

**Snapshot contract.** A queue entry identifies the DMA, candidate action, linked case/work order if present, rank, score, factor contributions, finding-specific confidence, review flag, alternatives, crew eligibility, evidence references, source timestamps, baseline composition, replay time and policy version. Each evidence reference names a record or a metric key and field. Read both list and detail from the same snapshot ID. Publish updated snapshots atomically after ingest or a case transition. Readers should see one consistent version throughout a response.

**Proposed public interface.** `GET /api/queue` returns an ordered snapshot. `GET /api/decisions/{id}` opens its evidence. `POST /api/replays` and the CLI call one importer. `POST /api/cases/{id}/transitions` accepts a human action, actor, case version and request ID. `/health` checks process liveness, `/ready` checks serving capability, and `/metrics` reports ingest and decision health. Restrict demo reset and failure controls to the local demo environment.

## 4. Ingest, time and baseline history

### Input handling

1. Iterate substantive members under `Data_Pack/`. Ignore macOS resource forks. Read UTF-8, map headers by name, parse finite numeric fields, and validate required values and enums. Convert allowed empty strings and literal `null` to null. Keep unknown quality explicit. A missing required quality field fails validation.
2. Convert metric quality strings such as `stale|estimated` to arrays. Split gazetteer aliases into a lookup index while retaining the original CSV value. Validate a DMA against the master even when its ID pattern matches. Preserve original sample values in the raw layer.
3. Read `ground_truth_tag` and `notes_for_team_validation` only in the evaluation path. Omitted tags mean unlabeled. The live feature interface only accepts allowlisted fields. Filenames and scenario IDs can appear in audit provenance and never enter the scoring functions.
4. Use stable keys. Examples include `(dma_id, ts)` for observations, `report_id`, `event_id`, `wo_id` and `crew_id`. A byte-identical retry has no new effect. A different payload at the same key needs explicit version or correction handling. Keep the original available for audit.
5. Stage each scenario bundle, validate its related records and commit its data, audit entries and snapshot consistently. On a bundle error, report it and retain the last committed state. For the dedicated row-validation import, reject individual invalid rows with their reason while accepting valid rows. Keep this behavior explicit in the UI.

### Event time and replay

- Start at **2025-12-01 18:00 UTC**, which is **2025-12-02 00:00 in Dhaka**. Store event times in UTC. Use the replay clock for report windows, event age, open-work duration and crew shifts.
- Track `observed_at`, `quality_effective_at`, sensor `last_live_at` and application `ingested_at` separately. C updates flags and feed status. The 18:00 overlay time never turns GUL’s midnight observation into an 18:00 meter reading.
- A midnight metric describes the day starting then. B’s intraday metric is a legitimate point-in-time check. Use midnight observations for the daily baseline and count each UTC date once for persistence. A repeated same-day night-flow value adds no additional night.
- Reveal evidence in event-time order. E has an order closure at 20:15 and a new metric at the following midnight. A staged run should expose both moments separately. D has two successive daily observations. A later replay must never leak a future reading into an earlier snapshot.
- Treat `sla_hours_remaining` as a snapshot at the opening replay clock. Derive remaining hours from that anchor on each query. Document the assumption because the source has no separate SLA reference time. Beyond the supplied crew windows, display “roster unavailable” until another roster is supplied.
- Repeated B or E is idempotent. Equal-time updates from B and C compose from independent facts. Compare final substantive outputs for B→C and C→B, allowing ingestion order and audit IDs to differ. Demo reset starts a fresh rehearsal run with isolated case history.

### Reproducible synthetic history

Generate **28 days immediately before each DMA’s earliest supplied day**, giving **224 generated observations**. Together with the 17 starter observations this yields 241 metric rows before replay. Keep a generator version and fixed seed, for example `20261204`, with a stable per-DMA hash. Use the earliest supplied observation as the explicit *scale assumption* for that DMA. Backcasting from one observation provides a demonstration baseline; it does not independently validate the first day or reconstruct historical conditions.

A simple reproducible generator starts from anchor consumption, positive gap and minimum night flow. For each DMA, make 14 paired positive/negative fractional perturbations of up to 2% in consumption, 5% in gap and 2% in night flow, then shuffle paired daily records using that DMA’s seed. Calculate inflow as consumption plus gap. Round consistently and check nonnegative values and `night_flow_kl_h < inflow_kl / 24` for these generated records. Store `origin=generated`, seed, window and generator version outside `data_quality_flags`. Keep optional stress injections in a separate validation dataset.

Use only eligible prior dates to compute a baseline as of a decision. Exclude billing batches and stale, interpolated or estimated observations from normal calibration. Exclude previously identified abnormal days from subsequent baseline updates, recording the reason; classify each day against earlier dates before deciding its eligibility. A quality flag of `ok` means the reading can be used as evidence. MDP’s two elevated days carry `ok` and would bias a normal baseline if averaged into the backcast. Show actual eligible counts. With fewer than seven eligible prior days, mark the temporal comparison insufficient and route to review.

## 5. Four intelligence roles

### Temporal evidence

For each DMA, consider the 28 calendar days immediately before the observation’s UTC date. Compute the median and median absolute deviation (MAD) of eligible points. Keep separate baselines for night flow and the balance gap. The following starting rules belong in one versioned configuration.

| Finding | Initial rule |
|---|---|
| Elevated night flow | Current flow minus baseline median is at least `max(0.10 × median, 1.0 kL/h, 3 × MAD)`. |
| Widened gap | Current gap minus baseline median is at least `max(0.25 × abs(median), 10 kL/day, 3 × MAD)`. Optional missing inflow makes this feature unknown. |
| Persistence | The same indicator is elevated on the current and immediately preceding calendar day, using separate daily observations and each day’s own prior baseline. |
| Flat meter evidence for report verification | Night flow and gap are available, usable and within their respective deviation thresholds in either direction. Stable evidence can lower confidence in a physical interpretation while supporting a callback. |
| Demand growth | Against the preceding observed calendar day, inflow and consumption each rise ≥5%, absolute gap change ≤ `max(5 kL/day, 15% of abs(previous gap))`, and absolute night-flow change <5%. Require valid positive denominators. |
| Billing signature | A billing flag, a consumption spike and flat night flow/inflow support a billing audit. A negative gap alone creates a balance discrepancy for review. If an independent physical indicator also rises, preserve both findings and flag conflict. |

Respect daily units in every explanation. In D, the comparison with the preceding day detects a demand-like increase while the comparison with normal history still detects elevated loss. Weather can be cited as a possible cause. The pack contains no measured temperature or intraday demand trace.

### Pressure and freshness

Use source event severity, event time interval, observed kPa and sensor identity. An event with an end time before `as_of` is historical. For initial scoring, an open medium/high event reported live within the prior six hours can provide one recent corroboration bonus. Label it with its observation time. A later stale/offline status overrides that bonus. Count a heartbeat as evidence of feed availability only. Three pressure events do not provide a continuous pressure baseline.

C also changes meter quality for GUL and MDP. Retain the last known numeric values, mark the affected finding provisional, and generate a telemetry-verification action. A citywide “ingest degraded” banner may coexist with DHN’s live sensor. The five DMAs without a supplied pressure event should display unknown pressure coverage.

### Citizen reports

Work within the most recent six hours at the replay clock. Preserve original text and language labels. Normalize matching keys with Unicode NFC, Bengali digits, case, punctuation, hyphens and whitespace; use the same function for aliases and incoming text. Preserve meaningful Bengali characters. The supplied gazetteer already lists both বেড়িবাঁধ and বেড়িবাধ. Use known aliases for spelling variation.

Resolve a valid hint and compare it with specific landmark evidence. An exact location or an unambiguous match against the two supplied polygons can support attribution. Conflicting strong hints, unmatched landmarks and bare “Mirpur” go to location review. Use categories such as low pressure, no supply, drainage ambiguity and unclear. A report assigned to the correct DMA may still have uncertain intent.

Apply explicit `duplicate_of` edges first. Then propose same-DMA, near-time matches using character 3–5-gram TF-IDF cosine similarity. A starting candidate threshold of 0.70 is a tuning choice. Auto-group only when there is additional repost evidence, such as an explicit repost marker and matching content. Show other pairs for analyst confirmation. Keep group membership, raw count, method and reason. A report in a second channel can be an independent witness. In B, four explicit children point to one original, leaving six groups before inferred merges. An example with fourteen posts from a research report has no standing as a fixture result.

### Service impact and crew constraints

Use DMA-level potential exposure, open work, SLA and age. The source provides population estimates and listed site membership. Report that a clinic is in a DMA; estimating how many people lost service would require additional observations. The roster has crew skills, shift times and capacities. It has no depot coordinates, travel-time matrix or job durations. The operator can select a next assignment using the supplied constraints.

## 6. Fusion, ranking and crew assignment

Fuse by DMA and decision time, then rank **actions**. A report flood can raise a callback while an acoustic crew remains available for a different case. A stale sensor can raise the urgency of field verification while lowering confidence in the diagnosis. Keep the finding, its confidence, the proposed action, its priority, and actual crew assignment as separate fields.

### Action evidence and confidence

| Candidate | Starting evidence points | Eligibility and interpretation |
|---|---:|---|
| Acoustic survey | 70 | Both elevated night flow and widened gap. Add 10 each for persistence, recent pressure corroboration, and at least one geographically resolved service-report group. Cap at 100. |
| Verify a meter or field reading | 50 | One physical indicator is elevated; the other is missing or does not corroborate. Record whichever feature is unavailable. |
| Billing or meter audit | 85 | Billing signature. An unexplained balance discrepancy gets a verification action at 50. Preserve an existing open investigation. |
| Service callback | 75 | At least three resolved service-report groups within six hours and flat usable meter evidence. For other credible service complaints use 45. Assign unclear reports to analyst review. |
| Verify telemetry | 80 | An explicit stale/offline feed materially affects an active investigation. Retain the last-known physical candidate as provisional, remove any superseded pressure bonus and recompute its action score. |
| Monitor demand | 45 | The demand-growth rule fires. If the level-based physical indicators also fire, publish both explanations. |
| Recovery monitoring | 40 | A documented closure is followed by a reading near the historical baseline. Mark the first recovery reading provisional. |

Use the highest applicable evidence value once per DMA/action; retain all supporting records. Place unclassified or insufficient-evidence items in a human review list. Existing open cases remain visible even if new evidence creates no candidate. A new billing signature may redirect the newest alert to audit while an older work order continues under its existing owner.

**Confidence policy, evaluated in order for each finding:**

1. A material stale/offline input, missing necessary input, unresolved source conflict, or failed contributing role forces low confidence or `review_required`. Label stale evidence with its last observation and last-live times. A callback justified by real reports can remain actionable even when the explanation of physical loss is uncertain.
2. High physical confidence requires agreement across at least two evidence families, fresh necessary inputs, and at least three prior clean supplied observation days. Count night flow and gap together as one metering family. Cap at medium when over half the eligible baseline is generated. This cap intentionally limits the certainty the starter pack can support.
3. Use medium for a coherent signal with limited independent coverage. Expose the reason. Report volume, a sensitive site and a live heartbeat cannot each independently corroborate a physical leak.
4. All assignments need explicit human approval. For low-confidence cases offer verification, callback or escalation. Keep the last reliable snapshot visible if a role fails, with its age and source. A component outage or data gap must never manufacture new evidence.

### Ranking formula

```text
priority = 0.40 × action_evidence
         + 0.25 × potential_service_impact
         + 0.20 × SLA_urgency
         + 0.15 × case_age
```

Each component is between 0 and 100. Display the four weighted contributions. Round the score only for display. These configurable points express operating preferences and have no probability interpretation.

| Component | Calculation |
|---|---|
| Potential service impact | Highest listed site value: hospital 60, clinic 45, school 30, other 10, none 0. Add 10 per additional listed site. Add `30 × population_est / maximum_master_population`. Cap at 100. If population is missing, record the missing factor and use only known site points. |
| SLA urgency | 100 at overdue or zero, 80 for (0,24] hours, 60 for (24,48], 40 for (48,72], 20 above 72, zero for no linked active SLA. |
| Case age | `min(100, 100 × max(open_days, 0) / 14)`, including fractional days from UTC timestamps. Zero for a new action without linked open work. |
| Linkage | For a physical investigation consider active suspected-leak and pressure-survey orders in the same DMA. For billing use meter-audit work. Link a callback to existing work only when an operator or documented rule establishes the relation. For multiple compatible orders use the earliest deadline, then earliest opening, then stable order ID. A link gives context and leaves the imported type and owner intact. |
| Sort order | Sort by descending priority, descending action evidence, earliest known active deadline, then DMA and action ID. Show a best eligible **next acoustic assignment** alongside the all-actions queue. |

**Worked comparison at 18:00 UTC, before B or C.** Assume the seeded baseline produces the listed physical findings. GUL earns all three acoustic bonuses: persistence, an open medium event observed four hours earlier, and recent resolved reports. MDP earns persistence; its high-severity event ended the previous day and its complaint falls outside six hours. The population denominator is 61,000 from the master. Both candidates can be compared against the same free crew.

| Acoustic candidate | Evidence × 0.40 | Impact × 0.25 | SLA × 0.20 | Age × 0.15 | Total |
|---|---:|---:|---:|---:|---:|
| GUL, with `WO-8831` | 100 → 40.00 | 75.66 → 18.91 | 60 → 12.00 | 95.83 → 14.38 | **85.29** |
| MDP, with `WO-9012` as related work | 80 → 32.00 | 57.05 → 14.26 | 40 → 8.00 | 45.24 → 6.79 | **61.05** |

The operator can explain why GUL leads this example even though MDP’s gap is larger. The formula rewards corroboration, sensitive sites, shorter SLA and longer open work. It does not distinguish two very large gaps once both cross the physical threshold. Show their actual magnitudes alongside the score so the coordinator can see that trade-off. Vary one factor at a time in the policy test. Verify the arithmetic on supplied component inputs independently of the detector. An organizer scenario test should assert the right action and evidence rather than one fixed global rank.

**Crew reservation.** `CREW-N1` is an available acoustic crew from Dec 1 16:00 to Dec 2 02:00 UTC, with two jobs allowed over the shift. `CREW-N2` is a busy repair crew and shares the role `crew_lead_night`. Require an actual crew ID, matching skill, an active shift, available status, remaining shift capacity and no simultaneous active assignment. In one transaction check eligibility again, create the reservation and commit the case transition. An overlapping attempt receives a conflict response; an identical retry returns the existing assignment. Releasing the crew allows the second sequential job. Count completed jobs toward the shift maximum. A day crew can be shown as a future option when its schedule supports it.

## 7. Operator experience and case history

1. **Shift queue.** Show replay time, system and per-DMA feed state, number of eligible acoustic crews, recommended action, confidence/review reason, score change, top ranking factors, SLA and owner. Keep high-impact pending work visible even with zero crew availability.
2. **Evidence drawer.** Provide a dated chart in original units, an indicator of supplied versus generated history, pressure status with event and last-live times, raw reports and groups, location matches, work order and listed sites. Show evidence for and against the hypothesis. Compare the next acoustic candidate side by side. A one-sentence explanation such as “callback priority rose after the report burst while night flow stayed at 12.4 kL/h” is sufficient if each claim links to its evidence.
3. **Case view.** Support assign, acknowledge, act, escalate and close. Track operator identity (synthetic), recipient, current owner, assigned crew, next step, status, reason, timestamps and the decision snapshot behind each transition. Present incident updates and human actions on one timeline. Record result codes for verification, confirmed repair or false positive.
4. **Geography and language.** If implemented, show the two supplied polygons and six centroid markers. Display English and Bengali from parameterized templates. Example B text: “ধানমন্ডি ২৭ থেকে ১৮ মিনিটে ১০টি অভিযোগ এসেছে। এর মধ্যে ৪টি একই মূল অভিযোগের সঙ্গে যুক্ত। রাতের প্রবাহ ১২.৪ কিলোলিটার/ঘণ্টায় স্থির আছে। পরবর্তী পদক্ষেপ: অভিযোগকারীদের সঙ্গে যোগাযোগ করে পরিস্থিতি যাচাই করুন।” Render only when those values and relationships are present in the snapshot.

Keep **imported work-order status** separate from the richer case state. Map assignment to `assigned`, acknowledgment to a case audit event, action to `in_progress`, escalation to `escalated` and resolution to `closed`. Append actor, from/to state, reason and snapshot ID. Preserve existing assignee roles when an update omits them. Release a reservation on closure only if it is linked to the closed case. A later observation can create a new verification item and refer back to the closed case.

The app recommends inspection or review. Billing changes, valve control, service shutoff and punitive findings are outside the prototype. If `illegal_connection_review` appears, label it a review category. Human approval and case ownership must be visible in both the API behavior and the demonstration.

## 8. Scenario acceptance tests

Run each bundle from the same seeded opening snapshot unless testing composition. Capture the initial and final snapshot IDs, evidence diff and relevant UI state. These are expected assertions for future implementation.

### A — Jatrabari billing spike

- Load `scenario_a_billing_spike/dma_metrics_overlay.csv`. At Dec 2 00:00 UTC, consumption is **612**, inflow **462**, gap **−150 kL/day**, night flow **14.1 kL/h**. Opening values were 445, 460, +15 and 14.1.
- Expect a billing/meter review, downgraded confidence in a physical-loss interpretation, and unchanged night flow. Keep the hospital visible and retain `WO-9155` as open. The billing row stays inspectable and excluded from normal-baseline calibration.

### B — Dhanmondi report flood

- Load the report burst and meter overlay together. There are **10 posts over 18 minutes**, **8 social**, **1 app**, **1 call-center**, **4 explicit duplicate edges**, **3 missing DMA hints**, and **7 missing coordinates**. `RPT-B-0003` is an English duplicate of the Bengali original. Explicit links produce **6 groups** before further inference.
- The three missing hints have a specific Dhanmondi 27 landmark. `RPT-B-0006` mentions drainage and absence of water ambiguously. Keep its wording and review flag. Bare “Mirpur” is a separate abstention test.
- Opening DHN gap was 9.5 kL/day. At 18:00 UTC the new values are inflow **391.5**, consumption **382**, gap **9.5**, night flow **12.4**. Expect verification-first routing, a higher callback priority and low confidence in a physical diagnosis. Night-flow day count stays unchanged. B provides a new meter check; the 18:00 live pressure update comes from C.

### C — Per-sensor degradation

| DMA | Supplied status and last live at 18:00 UTC | Expected state |
|---|---|---|
| GUL | stale, 14:32, age **3h28m** | Apply `stale` and `estimated`. Retain midnight inflow **778**, consumption **706**, night flow **21.5** and their timestamps. Suspend the pressure bonus and show manual verification. |
| MDP-007 | offline, 10:05, age **7h55m** | Apply `stale`. Retain midnight inflow **715**, consumption **555**, night flow **23.4** and their timestamps. Show offline status, low confidence and a telemetry check. |
| DHN | live, 18:00, age **0** | Keep the supplied live pressure-feed state. C supplies no new DHN meter value. The global degraded banner leaves DHN’s local status intact. |

The key test is whether a quality-only update can lower confidence while keeping the underlying observation intact. New reports, changing SLAs and other actions remain able to change queue order while the readings stay frozen at their original times.

### D — Mirpur demand growth and persistent loss

- Replay Dec 2 then Dec 3. Inflow **725 → 765**, consumption **562 → 598**, gap **163 → 167 kL/day**, minimum night flow **24.1 → 24.3 kL/h**. Consumption rises **6.41%**, inflow **5.52%**, and night flow **0.83%**. The gap increases just **4 kL/day** across these two days while remaining far above the opening normal reference of 10.
- Expect simultaneous demand-growth and suspected persistent-loss findings, with separate evidence for each. Heat is the fixture’s suggested explanation. Phrase causal claims in line with the available measurements. By the Dec 3 observation the supplied crew shifts have ended.

### E — Ownership, repair and recovery

- Start with `WO-8831`. Replay `work_order_update.json` as a partial update. At **2025-12-01 20:15 UTC** the order closes, with resolution `leak_repaired` and the supplied repair notes. Retain `crew_lead_night` and any separately recorded case ownership. Record the transition once.
- At **2025-12-02 00:00 UTC**, new inflow **745** and consumption **707** produce **38 kL/day**; night flow is **18.9 kL/h**. Previous readings were 72 and 21.5 respectively. Refresh rank and show recovery monitoring. At 20:16, the later measurement must still be absent.
- Expect the closed job to leave active assignment. Keep past evidence and both timestamps visible. A second identical E import produces one closure and one normalization observation.

### B+C — Official tie-break

Run `reset → B → C`, `reset → C → B`, and, if the CLI accepts bundles, `reset → B+C`. At the common replay time compare decisions, evidence references, report groups, meter readings, feed states and substantive case state. DHN has the report burst, flat meters and a live pressure feed. GUL is stale. MDP is offline. An additional synthetic test can place both a report flood and a stale feed in the same DMA; label that test separately from the organizer’s files.

## 9. Validation, resilience and load

| Check | Procedure and passing observation |
|---|---|
| All six rejects | In fixture order expect negative consumption, invalid timestamp, unknown master ID, unknown quality flag, nonnumeric consumption and empty DMA ID. Zero accepted, six rejected, no metric-state change. `DMA-XXX-999` demonstrates why pattern checking alone is insufficient. |
| No information leakage | Remove or shuffle every evaluation tag and validation note in a copy of the inputs. Expect identical live features and decisions. Assert no future-dated event, closed order or scenario filename is a scoring input. |
| Partial holdout | Freeze policy first. On Dec 2 supply the prior day’s metered value as an explicitly estimated field for each holdout row; leave optional inflow unknown. Evaluate the provided night flow independently. BRD **8.5 → 14.2** should trigger verification. UTT **11.2 → 11.1** should stay quiet. Publish this as two behavior checks. |
| Role contribution | Toggle a physical indicator, pressure corroboration, report evidence and service/SLA impact in separate controlled tests. Record before/after action, contribution and confidence. A role can change evidence points even when the first and second ranks stay in the same order. |
| Report quality | Hide explicit duplicate edges during matcher evaluation. Include cross-script reposts, genuinely independent witnesses, ambiguous symptoms and ambiguous locations. Record missed links and false merges separately. Mark unannotated pairs unknown. |
| Consistency | Repeat bundles, reverse equal-time B/C order, restart without reseeding duplicates, test a flags-only update and an out-of-order replay. Compare a queue row with its detail snapshot. Competing crew assignments produce one reservation and an auditable conflict. |
| Negative controls | High site impact alone cannot create physical evidence. A single stale reading cannot establish recovery. Missing inflow must not produce a zero gap. A missing quality field must not silently become `ok`. |
| Clean deployment | Start a fresh Compose project with its own volume. Confirm readiness, counts, first queue, B/C and restart persistence. Record OS, CPU/RAM and command. Keep any optional model or LLM disabled for this test. |

**Fallback demonstration.** Disable the report role with a local demo flag: existing raw reports remain stored, current NLP evidence is marked unavailable, surviving physical and operational roles keep working, and affected decisions require human review. Separately exercise a ranker failure. The fallback orders open verification work by imminent SLA, then case age and stable ID, labels itself `fallback`, and shows the previous evidence with its timestamp. If no valid decision snapshot exists, expose unavailable status and direct the user to manual cases. Never relabel a cached decision as fresh.

**Operational signals.** Log request ID, run ID, snapshot ID, role availability, triggered findings, policy version, action/score changes, case transitions and rejection reason. Count accepted/rejected rows, replays, role failures and fallbacks. Measure queue latency and fusion duration. Track source freshness per DMA where known. Log identifiers and structured reason codes; keep free-text citizen reports, headers containing credentials and contact details out of operational logs. A demo privacy check should submit a fabricated phone number in free text and verify that it never appears in logs.

**Load test.** Target the real database-backed `GET /api/queue`. Warm up, then run **10 and 25 virtual users for 60 seconds each**. Replay C during the second run. Record hardware, data size, request count, RPS, p50, p95, error rate and failed content checks. For each response verify HTTP success, a nonempty well-formed queue, a policy version, snapshot ID and coherent timestamps. Validate C’s per-DMA states only for post-C snapshots. Configure a threshold on the k6 checks metric so invalid bodies fail the run. A proposed team target is p95 below 250 ms with fewer than 1% HTTP errors and 100% content checks passing; publish the measured results even if a target is missed. [k6 checks](https://grafana.com/docs/k6/latest/using-k6/checks/) · [k6 thresholds](https://grafana.com/docs/k6/latest/using-k6/thresholds/)

## 10. Seven-hour execution schedule

For four people, assign data/replay, intelligence/fusion, UI/cases, and deployment/test evidence to four named owners at kickoff. For three, combine data and deployment, and move scenario assertions to the intelligence owner. For a solo build, use the same checkpoints, server-rendered screens and the cut order below. Give the person demonstrating the product a clean-launch rehearsal.

| Elapsed | Build work | Exit criterion |
|---|---|---|
| **00:00–00:30** | Agree on the snapshot, action and transition contracts. Set the replay clock. Launch Compose and health checks. Put a queue shell in front of the team. | One command opens the app. Everyone can develop against the same example decision. |
| **00:30–01:30** | Implement master-first typed ingest, rejection reasons, generator and isolated reset. UI owner builds the drawer; test owner starts fixture assertions. | **55 supplied baseline CSV records, 224 generated rows and six test rejects**. A new run reproduces counts. |
| **01:30–02:30** | Implement temporal, pressure, citizen and operational roles. Wire first fusion snapshot and score breakdown. | GUL and MDP can be compared using actual evidence. One case drill-down shows factor contributions and source timestamps. |
| **02:30–04:00** | Finish B, C, both replay orders, report-group inspection and per-DMA confidence. Display the change in action and reason. | A teammate can choose either replay without warning. All B/C assertions pass and combined final states agree. |
| **04:00–05:00** | Complete A, D, E, case transitions and atomic crew reservation. Integrate assignment and E closure into the UI. | A human owns, acts on and closes or escalates a case. The E timeline distinguishes recorded repair from subsequent recovery. |
| **05:00–06:00** | Exercise role and ranker fallbacks, holdout controls, restart and load. Save the numbers and begin clean deployment on a separate volume or machine. | Real load evidence, role-ablation results, a failure/recovery trace and a tested setup sequence exist. |
| **06:00–07:00** | Freeze features. Complete architecture, data and responsible-design notes. Rehearse a five-minute demo twice, once with B and once with C. Leave time to fix a failed rehearsal. | All ten submission items are locatable. Someone other than their author can reset the app, run a replay and explain the crew decision. |

## 11. Cut order and optional models

| Cut first | Keep working |
|---|---|
| 1. LLM API, GPU training, custom encoders and synthetic translation pipelines | English and Bangla evidence-bound templates, TF-IDF, alias matching and report grouping. |
| 2. Real weather, expanded polygons, remote tiles, route optimization, invented crew schedules | Two real pack polygons if time allows, centroids, actual shift and capacity checks. The queue works without a map. |
| 3. Grafana dashboards, CI polish, a file watcher, a second replay interface | One documented replay path, structured logs, health/metrics, clean Compose launch and saved k6 results. |
| 4. Isolation Forest, boosted ranker, pressure regression, SHAP and rank-sensitivity animations | Four named CPU roles, interpretable contributions, confidence and conflict routing. |
| 5. Separate persona dashboards, elaborate chart styling and audit export polish | Queue, evidence drawer, owner/next-step/status, durable audit history and before/after replay comparison. |

**Decisions under time pressure.** If the queue is still mocked at 02:30, stop work on maps and models and connect one real case end to end. If B/C are unstable at 04:00, direct the data and intelligence owners to replay correctness while the UI owner finishes basic cases. If time is short at 05:30, use one meaningful queue endpoint for load, one live role failure, and concise Markdown evidence. Protect a fresh launch and at least one timed rehearsal. The brief permits plain logs as observability evidence.

**Optional encoder.** First label a small set of Bangla, English and Banglish report pairs, including separate witnesses to the same incident. Benchmark the lexical matcher and `kazalbrur/bangla-embed-e5-small-banglish` on cross-script recall, false merges, CPU time and cold startup. Pin and test the exact artifact. The published DeepFile INT8 package uses the base multilingual E5 model. An export of the Banglish fine-tune needs its own validation. GPU/Colab work is optional offline experimentation. No ranker training objective or dispatch outcomes are supplied by the two-row holdout. [Banglish encoder model card](https://huggingface.co/kazalbrur/bangla-embed-e5-small-banglish) · [Base model ONNX package](https://huggingface.co/deepfile/multilingual-e5-small-onnx-qint8)

**Optional LLM wording.** Run on explicit request outside the queue transaction. Pass a small allowlist of evidence fields, normalize Bengali digits and validate the DMA, field, unit, timestamp, direction of change and ownership against the snapshot. “Night flow rose to 12.4” fails when it remained flat at 12.4. On timeout or failed checks return the template immediately. Cache by snapshot and language. Store keys in the environment. A remote provider must never be a dependency for the clean CPU launch.

## 12. Submission and live demonstration

These are **proposed interfaces for the implementation team**. Commands assume a future app service called `app`, a module called `app.cli` and a k6 service in the `loadtest` profile. This planning file is standalone.

```sh
docker compose up --build -d
docker compose exec app python -m app.cli status
docker compose exec app python -m app.cli reset
docker compose exec app python -m app.cli replay B C
docker compose exec app python -m app.cli reset
docker compose exec app python -m app.cli replay C B
docker compose --profile loadtest run --rm k6
```

### Five-minute judge script

| Time | Operator action | Evidence to point at |
|---|---|---|
| 0:00–0:55 | Open the 18:00 shift. Compare GUL and MDP for the free acoustic crew. | Actual gap and night flow, listed clinic/school, SLA, score breakdown, current sensor evidence and runner-up. |
| 0:55–2:00 | Ask the judge to choose B or C and run it from the opening snapshot. | For B open the report groups and flat meters. For C open the two degraded DMAs and live DHN control. Show the before/after decision. |
| 2:00–2:45 | For a tie-break, apply the remaining replay without resetting. Otherwise open the evidence drawer and record a human assignment or verification step. | The right DMA keeps each condition. Name the recipient, owner, next step and status. |
| 2:45–3:45 | Acknowledge a case, then replay E on an appropriate run and step through 20:15 and midnight. | `WO-8831` retains its owner and repair record. The next day’s reading supports the recovery watch. |
| 3:45–5:00 | Toggle one role off and back on. Open the saved load report and setup evidence. | Visible fallback, human-review flag, restored component status, measured queue latency/errors and a reproducible launch. |

### Submission checklist

- [ ] **Working end-to-end application.** A seeded opening shift and at least one complete detection-to-action flow.
- [ ] **Setup and deployment instructions.** Prerequisites, clean launch, load/reset, health and replay commands tested on a fresh setup.
- [ ] **Architecture diagram.** Map the final implementation to ingest, four roles, fusion, app and monitoring.
- [ ] **Role and validation evidence.** Before/after contributions, scenario assertions, false positives and limits of the control tests.
- [ ] **Operator UI.** Ranked queue, explanations, visible factors, alternatives and human-owned case history.
- [ ] **Data and responsible-design notes.** Provenance, generated history assumptions, holdout treatment, uncertainty and human review boundaries.
- [ ] **Observability evidence.** Structured ingest, fusion and case events plus health and metrics.
- [ ] **Resilience demonstration.** One reproducible fault, expected visible change and recovery.
- [ ] **Load-test method and results.** Exact command, concurrency, duration, hardware, measured latencies, errors and content checks.
- [ ] **Live demonstration ready.** Independent B and C rehearsals, B+C tie-break, reliable reset and an operator who can explain why the next crew goes where it does.

The brief and the local data pack are authoritative for scoring and scenario behavior. The [Gemini blueprint](https://gemini.google.com/share/e84f22c8344e812db7816ddff505dd9c) supplies useful ideas for replay diffs and fallback displays. Its reported simulation scores were produced on a separate synthetic setup. For the submission, replace illustrative scores, performance targets and planned checks with outputs from the team’s running application.
