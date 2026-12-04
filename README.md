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

## Repository contents

- [`codex/`](codex/README.md) — Complete FastAPI operator app, ONNX Runtime embedder, SQLite snapshot/audit store, scenario replays (`A`–`E`), UI, tests (`41 passed`), and validation/load-test docs ([`codex/docs/`](codex/docs)).
- [`onnx_embed_bundle_v4/`](onnx_embed_bundle_v4) — Exported multilingual INT8 ONNX embedding bundle & tokenizer.
- [`synthetic_data/`](synthetic_data) & [`synth_data.zip`](synth_data.zip) — Multilingual training/evaluation corpus, CoSENT pairs, weather/telemetry generators, and offline LightGBM experiments.
- [`water_loss_banglish_onnx_pipeline-v4.ipynb`](water_loss_banglish_onnx_pipeline-v4.ipynb) — Final ONNX fine-tuning & INT8 quantization notebook (plus earlier `v3` notebook).
- [`patches/`](patches) — Independently reversible patches (`01_bug_fixes.patch` through `05_guardrail_hardening.patch`, plus standalone offline LightGBM experiment `04_lightgbm_experiment.patch`).
- [`Data_Pack.zip`](Data_Pack.zip) & [`NeuraHack_2026___AI_Hackathon_Problem_Statement.md`](NeuraHack_2026___AI_Hackathon_Problem_Statement.md) — Challenge data pack and specification.
