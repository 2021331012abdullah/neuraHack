"""Generate Stream 2 (Extended DMA Telemetry, 90d backcast) and Stream 3 (Role 4 LightGBM, 5000 episodes) as JSON."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_PACK_SAMPLES = ROOT / "_extract_datapack" / "Data_Pack" / "samples"
SYNTH_DIR = Path(__file__).resolve().parent

SEED = 20261204
BACKCAST_DAYS = 90
RANKING_ROWS = 5000

COMMERCIAL_DMAS = {"DMA-MOT-012", "DMA-BRD-005"}


def _parse_utc(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(timezone.utc)


def _fmt_utc(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _dma_rng(dma_id: str, salt: str = "") -> random.Random:
    digest = hashlib.sha256(f"{SEED}:{dma_id}:{salt}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def generate_dhaka_weather(start_date: datetime, total_days: int) -> dict[str, dict[str, Any]]:
    """Generate deterministic cached Dhaka weather covering monsoon-to-winter transition weeks."""
    rng = random.Random(SEED + 77)
    weather: dict[str, dict[str, Any]] = {}
    for i in range(total_days):
        day = start_date + timedelta(days=i)
        day_key = day.strftime("%Y-%m-%d")
        seasonal = 33.4 - 4.8 * (i / max(1, total_days - 1))
        heat_wave = 2.6 * math.sin(2.0 * math.pi * i / 13.0) + 1.1 * math.cos(2.0 * math.pi * i / 7.0)
        tmax = round(max(24.5, min(36.8, seasonal + heat_wave + rng.gauss(0.0, 0.55))), 1)
        humidity = int(round(max(48, min(90, 74 - (tmax - 29.0) * 2.1 + rng.gauss(0.0, 4.0)))))
        rain_mm = round(rng.uniform(2.0, 14.0), 1) if (i % 19 == 4) else 0.0
        weather[day_key] = {
            "date_utc": day_key,
            "dhaka_tmax_c": tmax,
            "dhaka_humidity_pct": humidity,
            "rainfall_mm": rain_mm,
            "is_friday": 1 if day.weekday() == 4 else 0,
        }
    return weather


def generate_stream_2_telemetry() -> dict[str, Any]:
    starter_rows = _load_csv(DATA_PACK_SAMPLES / "dma_metrics.csv")

    earliest_by_dma: dict[str, dict[str, str]] = {}
    all_dates: list[datetime] = []
    for row in starter_rows:
        dt = _parse_utc(row["ts"])
        all_dates.append(dt)
        dma_id = row["dma_id"]
        if dma_id not in earliest_by_dma or dt < _parse_utc(earliest_by_dma[dma_id]["ts"]):
            earliest_by_dma[dma_id] = row

    min_dt = min(all_dates) - timedelta(days=BACKCAST_DAYS)
    max_dt = max(all_dates)
    total_weather_days = (max_dt - min_dt).days + 2
    weather = generate_dhaka_weather(min_dt, total_weather_days)

    weather_path = SYNTH_DIR / "synthetic_dhaka_weather_90d.json"
    weather_rows = [weather[k] for k in sorted(weather)]
    weather_path.write_text(json.dumps(weather_rows, ensure_ascii=False, indent=2), encoding="utf-8")

    combined_rows: list[dict[str, Any]] = []

    for dma_id in sorted(earliest_by_dma):
        anchor = earliest_by_dma[dma_id]
        anchor_dt = _parse_utc(anchor["ts"])
        c0 = float(anchor["metered_consumption_kl"])
        nf0 = float(anchor["night_flow_kl_h"])
        inf0 = float(anchor["inflow_kl"])
        gap0 = max(1.0, inf0 - c0)
        rng = _dma_rng(dma_id, "telemetry_90d")
        is_comm = dma_id in COMMERCIAL_DMAS

        anchor_w = weather[anchor_dt.strftime("%Y-%m-%d")]
        anchor_tmax = float(anchor_w["dhaka_tmax_c"])

        for offset in range(BACKCAST_DAYS, 0, -1):
            dt = anchor_dt - timedelta(days=offset)
            day_key = dt.strftime("%Y-%m-%d")
            w = weather[day_key]
            tmax = float(w["dhaka_tmax_c"])
            is_fri = bool(w["is_friday"])

            temp_delta = tmax - anchor_tmax
            temp_mult = 1.0 + 0.0075 * temp_delta
            if is_fri:
                fri_mult = rng.uniform(0.84, 0.90) if is_comm else rng.uniform(1.02, 1.055)
            else:
                fri_mult = 1.0

            noise_c = rng.gauss(0.0, 0.011)
            noise_g = rng.gauss(0.0, 0.032)
            noise_nf = rng.gauss(0.0, 0.016)

            consumption = round(max(10.0, c0 * temp_mult * fri_mult * (1.0 + noise_c)), 2)
            gap = round(max(1.0, gap0 * (1.0 + noise_g)), 2)
            inflow = round(consumption + gap, 2)

            nf_fri_adj = 0.96 if (is_comm and is_fri) else 1.0
            night_flow = round(max(1.0, nf0 * nf_fri_adj * (1.0 + noise_nf)), 2)
            max_nf = round((inflow / 24.0) - 0.05, 2)
            if night_flow >= inflow / 24.0:
                night_flow = max(0.5, max_nf)

            combined_rows.append(
                {
                    "dma_id": dma_id,
                    "ts": _fmt_utc(dt),
                    "metered_consumption_kl": consumption,
                    "night_flow_kl_h": night_flow,
                    "inflow_kl": inflow,
                    "data_quality_flags": ["ok"],
                    "ground_truth_tag": None,
                    "record_origin": "synthetic_backcast_v1",
                    "dhaka_tmax_c": tmax,
                    "dhaka_humidity_pct": w["dhaka_humidity_pct"],
                    "is_friday": w["is_friday"],
                }
            )

    for row in starter_rows:
        dt = _parse_utc(row["ts"])
        w = weather.get(dt.strftime("%Y-%m-%d"), {"dhaka_tmax_c": 28.5, "dhaka_humidity_pct": 65, "is_friday": 0})
        flags = [tok for tok in (row["data_quality_flags"] or "ok").split("|") if tok]
        tag = row.get("ground_truth_tag") or None
        combined_rows.append(
            {
                "dma_id": row["dma_id"],
                "ts": row["ts"],
                "metered_consumption_kl": float(row["metered_consumption_kl"]),
                "night_flow_kl_h": float(row["night_flow_kl_h"]),
                "inflow_kl": float(row["inflow_kl"]),
                "data_quality_flags": flags,
                "ground_truth_tag": tag,
                "record_origin": "starter_original",
                "dhaka_tmax_c": w["dhaka_tmax_c"],
                "dhaka_humidity_pct": w["dhaka_humidity_pct"],
                "is_friday": w["is_friday"],
            }
        )

    combined_rows.sort(key=lambda r: (r["dma_id"], r["ts"]))

    ext_path = SYNTH_DIR / "synthetic_dma_metrics_90d.json"
    ext_path.write_text(json.dumps(combined_rows, ensure_ascii=False, indent=2), encoding="utf-8")

    schema_fields = (
        "dma_id",
        "ts",
        "metered_consumption_kl",
        "night_flow_kl_h",
        "inflow_kl",
        "data_quality_flags",
        "ground_truth_tag",
    )
    clean_rows = [{k: r[k] for k in schema_fields} for r in combined_rows]
    clean_path = SYNTH_DIR / "synthetic_dma_metrics_schema_clean.json"
    clean_path.write_text(json.dumps(clean_rows, ensure_ascii=False, indent=2), encoding="utf-8")

    backcast_count = sum(1 for r in combined_rows if r["record_origin"] == "synthetic_backcast_v1")
    starter_count = sum(1 for r in combined_rows if r["record_origin"] == "starter_original")
    return {
        "dmas": len(earliest_by_dma),
        "days_backcast_per_dma": BACKCAST_DAYS,
        "backcast_rows": backcast_count,
        "starter_rows": starter_count,
        "total_rows": len(combined_rows),
        "files": [str(ext_path), str(clean_path), str(weather_path)],
    }


def generate_stream_3_ranking() -> dict[str, Any]:
    dmas = _load_csv(DATA_PACK_SAMPLES / "dma_master.csv")
    crit_rows = _load_csv(DATA_PACK_SAMPLES / "critical_sites.csv")

    crit_by_dma: dict[str, list[dict[str, str]]] = {}
    for c in crit_rows:
        crit_by_dma.setdefault(c["dma_id"], []).append(c)

    rng = random.Random(SEED + 2026)

    # Exact target proportions over 5,000 rows:
    # 40% normal (2,000), 25% physical leaks (1,250), 15% billing artifacts (750),
    # 10% report floods with flat telemetry (500), 10% stale/offline sensors (500)
    regime_plan = (
        ["normal_ops"] * 1400
        + ["normal_hot_weather"] * 600
        + ["physical_leak_gradual"] * 550
        + ["physical_leak_burst"] * 450
        + ["physical_leak_heat_combined"] * 250
        + ["billing_artifact"] * 750
        + ["report_flood_flat_telemetry"] * 500
        + ["sensor_stale_offline"] * 500
    )
    assert len(regime_plan) == RANKING_ROWS
    rng.shuffle(regime_plan)
    val_cutoff = int(RANKING_ROWS * 0.80)

    episodes: list[dict[str, Any]] = []
    for idx, regime in enumerate(regime_plan):
        dma = dmas[idx % len(dmas)]
        dma_id = dma["dma_id"]
        pop = int(dma["population_est"])
        pipe_km = float(dma["pipe_km_est"])
        sites = crit_by_dma.get(dma_id, [])
        has_hospital = int(any(s["site_type"] == "hospital" for s in sites))
        has_clinic_or_school = int(any(s["site_type"] in ("clinic", "school") for s in sites))
        crit_count = len(sites)

        base_c = round(pop * rng.uniform(0.011, 0.017), 2)
        base_gap = round(base_c * rng.uniform(0.025, 0.048), 2)
        base_nf = round((base_c / 24.0) * rng.uniform(0.55, 0.72), 2)
        day_of_week = rng.randint(0, 6)
        is_friday = int(day_of_week == 4)
        tmax = round(rng.uniform(25.5, 33.5), 1)
        if "hot" in regime or "heat" in regime:
            tmax = round(rng.uniform(34.5, 39.2), 1)

        stale_flag = 0
        billing_flag = 0
        press_live = 1
        press_age_h = round(rng.uniform(0.02, 0.35), 2)
        press_kpa = round(rng.uniform(152.0, 178.0), 1)
        press_drop = round(rng.uniform(0.0, 4.0), 1)
        press_sev = 0
        rpt_cnt = rng.randint(0, 2)
        dedup_cnt = min(rpt_cnt, rng.randint(0, 1))
        phys_share = round(rng.uniform(0.0, 0.4), 2)
        bill_share = round(rng.uniform(0.0, 0.3), 2)
        loc_res_share = round(rng.uniform(0.5, 1.0), 2)
        cluster_urg = round(rng.uniform(0.05, 0.25), 2)
        open_wo = rng.randint(0, 1)
        sla_rem = round(rng.uniform(48.0, 120.0), 1) if open_wo else 144.0
        case_age = round(rng.uniform(0.2, 3.0), 2) if open_wo else 0.0
        elig_acoustic = rng.randint(1, 3)
        elig_audit = rng.randint(1, 2)

        if regime == "normal_ops":
            c = round(base_c * rng.uniform(0.96, 1.04), 2)
            gap = round(base_gap * rng.uniform(0.85, 1.15), 2)
            inf = round(c + gap, 2)
            nf = round(base_nf * rng.uniform(0.95, 1.05), 2)
            nf_z = round(rng.gauss(0.0, 0.65), 2)
            gap_z = round(rng.gauss(0.0, 0.65), 2)
            cusum = round(rng.uniform(0.0, 1.2), 2)
            iso_score = round(rng.uniform(0.02, 0.22), 3)
            temp_resid = round(rng.gauss(0.0, 0.8), 2)
            action = "no_dispatch_normal"
            grade = 0
            score = 4.0 + max(0.0, nf_z) * 2.5 + crit_count * 1.5 + rpt_cnt * 1.2

        elif regime == "normal_hot_weather":
            heat_boost = 1.0 + (tmax - 30.0) * 0.016
            c = round(base_c * heat_boost * rng.uniform(0.98, 1.03), 2)
            gap = round(base_gap * rng.uniform(0.90, 1.12), 2)
            inf = round(c + gap, 2)
            nf = round(base_nf * rng.uniform(0.96, 1.04), 2)
            nf_z = round(rng.gauss(0.1, 0.55), 2)
            gap_z = round(rng.gauss(0.1, 0.55), 2)
            cusum = round(rng.uniform(0.1, 1.5), 2)
            iso_score = round(rng.uniform(0.08, 0.30), 3)
            temp_resid = round(rng.gauss(0.2, 0.7), 2)
            rpt_cnt = rng.randint(1, 4)
            dedup_cnt = rng.randint(1, 2)
            cluster_urg = round(rng.uniform(0.18, 0.35), 2)
            action = "monitor_demand"
            grade = 1
            score = 14.0 + (tmax - 33.0) * 1.4 + dedup_cnt * 2.2 + crit_count * 1.5

        elif regime == "physical_leak_gradual":
            nf = round(base_nf * rng.uniform(1.18, 1.48), 2)
            gap = round(base_gap * rng.uniform(1.65, 2.85), 2)
            c = round(base_c * rng.uniform(0.98, 1.03), 2)
            inf = round(c + gap, 2)
            nf_z = round(rng.uniform(2.1, 4.4), 2)
            gap_z = round(rng.uniform(2.0, 4.5), 2)
            cusum = round(rng.uniform(2.4, 6.2), 2)
            iso_score = round(rng.uniform(0.58, 0.84), 3)
            temp_resid = round(rng.uniform(1.2, 3.2), 2)
            press_kpa = round(rng.uniform(132.0, 148.0), 1)
            press_drop = round(rng.uniform(10.0, 24.0), 1)
            press_sev = rng.choice([1, 2])
            rpt_cnt = rng.randint(1, 5)
            dedup_cnt = rng.randint(1, 3)
            phys_share = round(rng.uniform(0.60, 0.95), 2)
            cluster_urg = round(rng.uniform(0.45, 0.75), 2)
            open_wo = rng.choice([0, 1])
            sla_rem = round(rng.uniform(12.0, 60.0), 1) if open_wo else 72.0
            case_age = round(rng.uniform(1.0, 8.0), 2) if open_wo else 0.0
            action = "acoustic_survey"
            grade = 3
            score = (
                62.0
                + nf_z * 2.8
                + cusum * 1.4
                + press_sev * 3.0
                + has_hospital * 6.0
                + has_clinic_or_school * 3.0
                + max(0.0, (48.0 - sla_rem) / 10.0)
            )

        elif regime == "physical_leak_burst":
            nf = round(base_nf * rng.uniform(1.45, 2.05), 2)
            gap = round(base_gap * rng.uniform(2.8, 5.2), 2)
            c = round(base_c * rng.uniform(0.97, 1.04), 2)
            inf = round(c + gap, 2)
            nf_z = round(rng.uniform(4.2, 8.5), 2)
            gap_z = round(rng.uniform(4.0, 8.2), 2)
            cusum = round(rng.uniform(5.2, 11.5), 2)
            iso_score = round(rng.uniform(0.78, 0.98), 3)
            temp_resid = round(rng.uniform(2.5, 5.5), 2)
            press_kpa = round(rng.uniform(105.0, 134.0), 1)
            press_drop = round(rng.uniform(22.0, 48.0), 1)
            press_sev = rng.choice([2, 3])
            rpt_cnt = rng.randint(4, 14)
            dedup_cnt = rng.randint(2, 6)
            phys_share = round(rng.uniform(0.75, 1.0), 2)
            cluster_urg = round(rng.uniform(0.72, 0.98), 2)
            open_wo = 1
            sla_rem = round(rng.uniform(2.0, 36.0), 1)
            case_age = round(rng.uniform(0.5, 10.0), 2)
            action = "acoustic_survey"
            grade = 4
            score = (
                76.0
                + min(8.0, nf_z) * 1.5
                + press_sev * 2.8
                + has_hospital * 5.0
                + has_clinic_or_school * 2.5
                + max(0.0, (36.0 - sla_rem) / 8.0)
            )

        elif regime == "physical_leak_heat_combined":
            heat_boost = 1.0 + (tmax - 30.0) * 0.015
            c = round(base_c * heat_boost, 2)
            nf = round(base_nf * rng.uniform(1.32, 1.75), 2)
            gap = round(base_gap * rng.uniform(2.2, 4.0), 2)
            inf = round(c + gap, 2)
            nf_z = round(rng.uniform(3.2, 6.5), 2)
            gap_z = round(rng.uniform(3.0, 6.2), 2)
            cusum = round(rng.uniform(3.8, 8.5), 2)
            iso_score = round(rng.uniform(0.70, 0.93), 3)
            temp_resid = round(rng.uniform(2.0, 4.4), 2)
            press_kpa = round(rng.uniform(118.0, 140.0), 1)
            press_drop = round(rng.uniform(16.0, 34.0), 1)
            press_sev = rng.choice([2, 3])
            rpt_cnt = rng.randint(3, 10)
            dedup_cnt = rng.randint(2, 5)
            phys_share = round(rng.uniform(0.62, 0.92), 2)
            cluster_urg = round(rng.uniform(0.60, 0.90), 2)
            open_wo = 1
            sla_rem = round(rng.uniform(6.0, 48.0), 1)
            case_age = round(rng.uniform(1.0, 7.0), 2)
            action = "acoustic_survey"
            grade = 4
            score = (
                72.0
                + min(7.0, nf_z) * 1.8
                + press_sev * 2.6
                + has_hospital * 5.0
                + has_clinic_or_school * 2.5
            )

        elif regime == "billing_artifact":
            billing_flag = 1
            c = round(base_c * rng.uniform(1.28, 1.58), 2)
            inf = round(base_c + base_gap * rng.uniform(0.90, 1.12), 2)
            gap = round(inf - c, 2)
            nf = round(base_nf * rng.uniform(0.96, 1.04), 2)
            nf_z = round(rng.gauss(0.0, 0.45), 2)
            gap_z = round(rng.uniform(-4.5, -2.1), 2)
            cusum = round(rng.uniform(0.0, 0.9), 2)
            iso_score = round(rng.uniform(0.42, 0.72), 3)
            temp_resid = round(rng.uniform(2.5, 5.0), 2)
            rpt_cnt = rng.randint(0, 4)
            dedup_cnt = min(rpt_cnt, rng.randint(0, 2))
            phys_share = round(rng.uniform(0.0, 0.15), 2)
            bill_share = round(rng.uniform(0.65, 1.0), 2)
            cluster_urg = round(rng.uniform(0.15, 0.40), 2)
            action = "billing_or_meter_audit"
            grade = 1
            score = 16.0 + bill_share * 6.0 + crit_count * 1.2 + (2.0 if open_wo else 0.0)

        elif regime == "report_flood_flat_telemetry":
            c = round(base_c * rng.uniform(0.98, 1.03), 2)
            gap = round(base_gap * rng.uniform(0.90, 1.12), 2)
            inf = round(c + gap, 2)
            nf = round(base_nf * rng.uniform(0.96, 1.05), 2)
            nf_z = round(rng.gauss(0.1, 0.5), 2)
            gap_z = round(rng.gauss(0.05, 0.5), 2)
            cusum = round(rng.uniform(0.2, 1.6), 2)
            iso_score = round(rng.uniform(0.10, 0.34), 3)
            temp_resid = round(rng.gauss(0.0, 0.8), 2)
            rpt_cnt = rng.randint(8, 22)
            dedup_cnt = rng.randint(4, 10)
            phys_share = round(rng.uniform(0.35, 0.70), 2)
            loc_res_share = round(rng.uniform(0.35, 0.85), 2)
            cluster_urg = round(rng.uniform(0.55, 0.85), 2)
            action = "service_callback"
            grade = 2
            score = 38.0 + min(10, dedup_cnt) * 1.4 + has_hospital * 4.5 + has_clinic_or_school * 2.5

        else:
            stale_flag = 1
            press_live = 0
            press_age_h = round(rng.uniform(6.0, 36.0), 1)
            c = round(base_c * rng.uniform(0.94, 1.08), 2)
            gap = round(base_gap * rng.uniform(0.85, 1.45), 2)
            inf = round(c + gap, 2)
            nf = round(base_nf * rng.uniform(0.95, 1.22), 2)
            nf_z = round(rng.uniform(-0.5, 2.2), 2)
            gap_z = round(rng.uniform(-0.5, 2.0), 2)
            cusum = round(rng.uniform(0.5, 3.0), 2)
            iso_score = round(rng.uniform(0.30, 0.62), 3)
            temp_resid = round(rng.gauss(0.0, 1.2), 2)
            press_kpa = round(rng.uniform(130.0, 165.0), 1)
            press_drop = round(rng.uniform(2.0, 16.0), 1)
            press_sev = rng.choice([0, 1, 2])
            rpt_cnt = rng.randint(1, 6)
            dedup_cnt = rng.randint(1, 3)
            cluster_urg = round(rng.uniform(0.30, 0.65), 2)
            action = "verify_telemetry"
            grade = 2
            score = 34.0 + min(24.0, press_age_h) * 0.35 + dedup_cnt * 2.0 + has_hospital * 4.0

        if inf > 0 and nf >= inf / 24.0:
            nf = round(max(1.0, (inf / 24.0) - 0.1), 2)

        score = round(max(1.0, min(99.5, score + rng.gauss(0.0, 1.2))), 2)
        split = "train" if idx < val_cutoff else "val"

        episodes.append(
            {
                "episode_id": f"EP-{idx + 1:04d}",
                "split": split,
                "dma_id": dma_id,
                "regime": regime,
                "day_of_week": day_of_week,
                "is_friday": is_friday,
                "dhaka_tmax_c": tmax,
                "metered_consumption_kl": c,
                "inflow_kl": inf,
                "apparent_loss_kl": gap,
                "apparent_loss_pct": round((gap / inf) * 100.0, 2) if inf > 0 else 0.0,
                "night_flow_kl_h": nf,
                "night_flow_zscore": nf_z,
                "apparent_loss_zscore": gap_z,
                "cusum_pos_score": cusum,
                "isolation_forest_score": iso_score,
                "consumption_temp_residual": temp_resid,
                "eligible_baseline_days": rng.randint(28, 45),
                "data_quality_stale_or_est": stale_flag,
                "is_billing_batch_flag": billing_flag,
                "pressure_kpa": press_kpa,
                "pressure_drop_kpa": press_drop,
                "pressure_event_severity_num": press_sev,
                "pressure_feed_live": press_live,
                "pressure_feed_age_hours": press_age_h,
                "report_count_6h": rpt_cnt,
                "dedup_cluster_count_6h": dedup_cnt,
                "physical_leak_report_share": phys_share,
                "billing_report_share": bill_share,
                "location_resolved_share": loc_res_share,
                "max_cluster_urgency": cluster_urg,
                "population_est": pop,
                "pipe_km_est": pipe_km,
                "critical_site_count": crit_count,
                "has_hospital": has_hospital,
                "has_clinic_or_school": has_clinic_or_school,
                "open_work_order_count": open_wo,
                "min_sla_hours_remaining": sla_rem,
                "case_age_days": case_age,
                "eligible_acoustic_crews": elig_acoustic,
                "eligible_audit_crews": elig_audit,
                "recommended_action": action,
                "relevance_grade": grade,
                "priority_score": score,
            }
        )

    all_path = SYNTH_DIR / "synthetic_lightgbm_ranking_all.json"
    train_path = SYNTH_DIR / "synthetic_lightgbm_ranking_train.json"
    val_path = SYNTH_DIR / "synthetic_lightgbm_ranking_val.json"

    train_eps = [e for e in episodes if e["split"] == "train"]
    val_eps = [e for e in episodes if e["split"] == "val"]

    all_path.write_text(json.dumps(episodes, ensure_ascii=False, indent=2), encoding="utf-8")
    train_path.write_text(json.dumps(train_eps, ensure_ascii=False, indent=2), encoding="utf-8")
    val_path.write_text(json.dumps(val_eps, ensure_ascii=False, indent=2), encoding="utf-8")

    regime_counts: dict[str, int] = {}
    for e in episodes:
        regime_counts[e["regime"]] = regime_counts.get(e["regime"], 0) + 1

    return {
        "total_rows": len(episodes),
        "train_rows": len(train_eps),
        "val_rows": len(val_eps),
        "regime_counts": regime_counts,
        "files": [str(all_path), str(train_path), str(val_path)],
    }


def main() -> None:
    t_res = generate_stream_2_telemetry()
    r_res = generate_stream_3_ranking()
    print(json.dumps({"stream_2_telemetry": t_res, "stream_3_ranking": r_res}, indent=2))


if __name__ == "__main__":
    main()
