# Validation and judge walkthrough

The organizer’s ZIP and brief drive the acceptance checks. This document records what the running prototype exercises and where the tests stop. [Role ablation](ABLATION.md) · [Blind report review](REPORT_REVIEW.md)

## Scenario evidence

| Run | What to inspect |
|---|---|
| Opening shift | One eligible acoustic crew. GUL scores **85.29** and MDP **61.05** under policy 1.0.2. MDP has the larger water-balance gap. GUL has a current pressure event, recent reports, sensitive sites and older work. Expand **Alternative actions** to compare priorities. |
| A | Jatrabari’s consumption increases to **612 kL/day** while inflow is **462 kL/day** and night flow stays **14.1 kL/h**. The queue adds meter review. The hospital and open suspected-leak order remain visible. |
| B | Dhanmondi has ten submissions, four explicit repost links, six groups before analyst review and flat night flow of **12.4 kL/h**. Open the callback and its report details. |
| C | GUL is stale at **3h 28m**, MDP is offline at **7h 55m**, and DHN is live. The original midnight meter observations remain visible with their separate flag-effective times. |
| B+C | Both replay orders produce equal substantive queue and DMA evidence states. The report flood belongs to Dhanmondi. The stale and offline pressure states belong to GUL and MDP. |
| D | Mirpur’s balance gap remains elevated at **163 → 167 kL/day** while consumption and inflow rise together. The UI shows both a persistent physical-loss signal and a demand-monitoring action. |
| E | Step first to the repair at **20:15 UTC**. Then ingest midnight’s recovery reading. The gap falls **72 → 38 kL/day**, the original owner is retained and the closure is recorded once. |
| Input quality | The supplied invalid fixture rejects six rows and emits six reason records. A separate mixed CSV test exercises partial acceptance, repeat imports, conflicting keys, location ambiguity and log redaction. |
| Failure | Disable the report role or ranker in Replay lab, inspect the review actions, then restore the component. A test also raises a real report-role exception and exercises the automatic role fallback. |

The partial holdout supplies unusual night flow in Johnson Road and a near-baseline reading in Uttara. Both tests carry forward metered consumption as estimated and leave optional inflow unknown. The two controls exercise behavior and give no estimate of production accuracy.

### Edge cases verified during implementation review

- An assigned and acknowledged acoustic case must pass a fresh evidence and crew-reservation check when starting work. Apply C after acknowledgment to see the hold. Advancing to D also prevents the previous shift’s crew from starting work.
- A meter CSV marked stale, estimated, or interpolated contributes provisional evidence. These flags produce a verification action and remove acoustic eligibility.
- A telemetry verification case can borrow SLA context from a suspected-leak order. Completing the telemetry case leaves that leak order open.
- Explicit repost links and analyst decisions stay visible. A previously separated pair prevents a later group merge from joining the two via a third report. Similarity suggestions use the same 45-minute window and return up to 80 candidates per DMA.
- A fresh report can raise a follow-up action after a previous callback was closed. The old case and its audit remain available.
- An additional replay check ran all 120 orderings of A–E from fresh demo states. Each ordering produced the same final action IDs, scores, confidence labels, pressure states and water-balance gaps.

## Architecture and provenance

```mermaid
flowchart LR
  S[Organizer ZIP or typed CSV] --> I[Validation and replay]
  I --> T[Temporal evidence]
  I --> H[Pressure and freshness]
  I --> R[Report attribution and grouping]
  I --> O[Impact, work and crew availability]
  T --> F[Action fusion and ranking]
  H --> F
  R --> F
  O --> F
  F --> Q[(SQLite snapshots and audit)]
  Q --> A[Operator desk and historical evidence]
  A --> C[Human case transition]
  C --> Q
  I --> M[Logs and Prometheus metrics]
  F --> M
  C --> M
```

The generator adds 28 daily readings before the earliest supplied observation in each of eight DMAs. It deterministically derives a production seed from the DMA and a fixed run seed. Perturbations are bounded and centered on the earliest supplied reading. Each generated observation carries explicit provenance. Eligible baselines exclude billing artifacts and abnormal days as the replay advances. A quality overlay takes effect separately from the meter timestamp. An out-of-order observation can reattach the overlay when it becomes the latest eligible observation before that effective time. Older decision snapshots preserve what the operator saw at the time.

Crew eligibility enforces skill, a supplied active shift, status and capacity. The SQLite writer serializes crew reservation and case updates. The audit stores rank, confidence, reason, observed values and snapshot identity at the human decision. Every case remains a human decision. The prototype handles synthetic identities and local data. Ranking, report embeddings and map rendering run locally. Gemini can choose the layout of an on-demand bilingual handoff.

The bundled archive matches the organizer’s file byte for byte. Its SHA-256 is `99130d2d3519fb9639084c9ba8d3fd4ea1bdf6a6272268bff91acb3bceb75a9a`. The organizer source and generated observations are needed to reproduce the same demo. [Bundled archive](../data/Data_Pack.zip)

## Five-minute demo

1. Open the shift queue. Compare GUL and MDP. Point out the larger gap at MDP and the reasons GUL ranks first under the current policy.
2. Replay the judge’s choice in the lab. Open Dhanmondi’s report groups for B or the per-DMA pressure evidence for C. Use the second replay if the judge asks for the tie-break.
3. Show the original queue in **Cases & audit → Decision snapshots**. Return to the current shift. In a fresh opening run, select and assign `CREW-N1`, then acknowledge the case.
4. Apply **E:closure**, then **E**. Open the audit to distinguish the repair report at 20:15 from the later measurement.
5. Demonstrate a role failure and restore it. Show the saved k6 results, readiness and the launch command.
