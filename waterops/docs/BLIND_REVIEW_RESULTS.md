# Blind Bangla / Banglish human review results

This evaluation measures the frozen-threshold report matchers on **12 newly authored Bangla, Banglish, and English pairs** (`P01`–`P12`) labeled independently by reviewer `BN-LINGUIST-01` before inspecting any model output. It is separate from the 10-report synthetic Scenario B masked-link benchmark ([Scenario B benchmark](../data/onnx_v4/scenario_b_benchmark.json)).

## Label distribution and scoring protocol

- **Total pairs:** 12 (`4` `repost`, `4` `independent`, `2` `different`, `2` `uncertain`)
- **Judged pairs (used for precision and recall):** 10 (`P01`–`P04`, `P06`–`P08`, `P10`–`P12`)
- **Uncertain pairs (excluded from precision/recall and tracked separately):** 2 (`P05`, `P09`)
- **Frozen thresholds:** `ONNX v4` at **0.713**; `TF-IDF` at **0.70** (unchanged from validation/configuration)
- **Worksheet & raw JSON:** [Completed worksheet](REPORT_REVIEW.md) · [Raw scorer output](blind_review_results.json)

## Per-matcher results

| Matcher | Frozen threshold | Known reposts recovered | Total suggestions | Independent/different flagged | Uncertain flagged (separate) | Precision (judged) | Recall (judged) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **ONNX v4** | `0.713` | 4 / 4 | 10 | 4 | 2 (`P05`, `P09`) | 0.500 (4 / 8) | 1.000 (4 / 4) |
| **TF-IDF** | `0.70` | 0 / 4 | 0 | 0 | 0 | — (0 suggestions) | 0.000 (0 / 4) |

## Interpretation and limitations

- **Cross-script recall vs. review burden:** `ONNX v4` recovered all 4 cross-script Bangla–English reposts (`P01`, `P04`, `P08`, `P10`) where character 3–5-gram `TF-IDF` suggested 0 pairs (`0.0` recall). However, `ONNX v4` also surfaced 4 `independent`/`different` pairs and both `uncertain` pairs (`0.500` judged precision), confirming that semantic similarity should only **propose pairs for analyst review** (`Confirm repost` / `Keep separate`) and never auto-merge reports.
- **Limitations:** Sample size is small (`n = 12` pairs, `4` positive reposts), messages are newly authored synthetic narratives rather than historical utility logs, and labels reflect a single blind linguistic reviewer (`BN-LINGUIST-01`). Thresholds remain frozen (`0.713` / `0.70`) and were not retuned on this set.

Re-run from `waterops/` against a running desk:

```powershell
.\.venv\Scripts\python.exe tests/score_review.py docs/REPORT_REVIEW.md --port 8000
# Or pass --port 8774 if running with NEURAHACK_PORT=8774
```
