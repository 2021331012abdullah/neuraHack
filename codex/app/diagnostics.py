"""Causal statistical temporal diagnostics (OLS slope, upper CUSUM, seeded IsolationForest) as evidence."""
from datetime import date
from functools import lru_cache
import logging
from statistics import median

import numpy as np
from sklearn.ensemble import IsolationForest

from .data import gap

LOGGER = logging.getLogger("neurahack")
DEGRADED_FLAGS = {"stale", "estimated", "interpolated"}


def effective_quality_flags(row):
    """Return effective quality tokens after applying any metric quality overlay."""
    if not row:
        return []
    flags = list(row.get("data_quality_flags") or ())
    overlay = list(row.get("quality_overlay") or ())
    if not overlay:
        return flags
    return list(dict.fromkeys([*(f for f in flags if f != "ok"), *overlay]))


def _is_degraded(row):
    return bool(DEGRADED_FLAGS.intersection(effective_quality_flags(row)))


def _mad(values, mid):
    return float(median([abs(v - mid) for v in values])) if values else 0.0


def _ols_slope(points):
    """Fit ordinary least-squares slope against actual elapsed calendar days."""
    if len(points) < 3:
        return None
    xs = np.array([p[0] for p in points], dtype=float)
    ys = np.array([p[1] for p in points], dtype=float)
    dx = xs - xs.mean()
    denom = float(dx @ dx)
    if denom <= 0.0:
        return None
    return round(float((dx @ (ys - ys.mean())) / denom), 4)


@lru_cache(maxsize=64)
def _fit_isolation_forest(train_rows: tuple[tuple[float, ...], ...]) -> IsolationForest:
    """Fit a bounded, deterministic IsolationForest strictly on eligible prior rows."""
    model = IsolationForest(n_estimators=20, random_state=20261204, contamination="auto")
    model.fit(np.array(train_rows, dtype=float))
    return model


def empty_diagnostics(status="no_data", note="No meter observations available up to the replay cutoff."):
    return {
        "status": status,
        "effective_flags": [],
        "baseline_days": 0,
        "baseline_supplied": 0,
        "baseline_generated": 0,
        "gap_baseline_days": 0,
        "cusum_observations": 0,
        "ols_slope_nf_per_day": None,
        "ols_slope_gap_per_day": None,
        "cusum_nf_sigma": None,
        "isolation_forest_score": None,
        "isolation_forest_outlier": None,
        "isolation_forest_features": [],
        "note": note,
    }


def compute_diagnostics(current, prior, daily, flow_base):
    """Compute causal OLS, upper CUSUM, and IsolationForest evidence without altering policy."""
    if current is None:
        return empty_diagnostics()
    try:
        clean_prior = [r for r in prior if not _is_degraded(r)]
        eff_flags = effective_quality_flags(current)
        degraded = _is_degraded(current)
        cur_day = date.fromisoformat(current["ts"][:10])
        supplied_prior = sum(1 for r in clean_prior if r.get("origin") != "generated")
        generated_prior = sum(1 for r in clean_prior if r.get("origin") == "generated")

        nf_points, gap_points = [], []
        if clean_prior:
            origin_day = date.fromisoformat(clean_prior[0]["ts"][:10])
            for r in clean_prior:
                elapsed = (date.fromisoformat(r["ts"][:10]) - origin_day).days
                if r.get("night_flow_kl_h") is not None:
                    nf_points.append((elapsed, float(r["night_flow_kl_h"])))
                if (g := gap(r)) is not None:
                    gap_points.append((elapsed, float(g)))

        slope_nf = _ols_slope(nf_points)
        slope_gap = _ols_slope(gap_points)

        cusum_sigma = None
        cusum_obs = 0
        if len(clean_prior) >= 7 and flow_base is not None:
            prior_nf = [float(r["night_flow_kl_h"]) for r in clean_prior if r.get("night_flow_kl_h") is not None]
            if len(prior_nf) >= 7:
                sigma = max(1.4826 * _mad(prior_nf, float(flow_base)), 0.5)
                slack = 0.5 * sigma
                start_day = date.fromisoformat(clean_prior[0]["ts"][:10])
                by_day = {date.fromisoformat(r["ts"][:10]): r for r in clean_prior}
                for d, row in daily.items():
                    if start_day <= d < cur_day and d not in by_day and not _is_degraded(row):
                        by_day[d] = row
                seq = [by_day[d] for d in sorted(by_day)]
                if not degraded:
                    seq.append(current)
                cusum = 0.0
                for row in seq:
                    if row.get("night_flow_kl_h") is not None:
                        cusum = max(0.0, cusum + (float(row["night_flow_kl_h"]) - float(flow_base)) - slack)
                        cusum_obs += 1
                cusum_sigma = round(cusum / sigma, 3)

        forest_score = None
        forest_outlier = None
        forest_features = []
        cur_gap = gap(current)
        if not degraded and len(clean_prior) >= 7 and current.get("night_flow_kl_h") is not None:
            prior_with_gap = [r for r in clean_prior if gap(r) is not None]
            if cur_gap is not None and len(prior_with_gap) >= 7:
                train_rows = tuple(
                    (float(r["night_flow_kl_h"]), float(gap(r)), float(r["metered_consumption_kl"]))
                    for r in prior_with_gap
                )
                x_cur = np.array([[float(current["night_flow_kl_h"]), float(cur_gap), float(current["metered_consumption_kl"])]], dtype=float)
                forest_features = ["night_flow_kl_h", "water_balance_gap_kl", "metered_consumption_kl"]
            else:
                train_rows = tuple(
                    (float(r["night_flow_kl_h"]), float(r["metered_consumption_kl"]))
                    for r in clean_prior
                )
                x_cur = np.array([[float(current["night_flow_kl_h"]), float(current["metered_consumption_kl"])]], dtype=float)
                forest_features = ["night_flow_kl_h", "metered_consumption_kl"]
            model = _fit_isolation_forest(train_rows)
            forest_score = round(float(model.decision_function(x_cur)[0]), 4)
            forest_outlier = int(model.predict(x_cur)[0]) == -1

        notes = []
        if degraded:
            status = "degraded"
            notes.append("Current reading has degraded quality flags; anomaly score withheld.")
        elif len(clean_prior) < 7:
            status = "insufficient_history"
            notes.append("Fewer than 7 eligible baseline days; CUSUM and IsolationForest require >= 7.")
        else:
            status = "ok"
        if cur_gap is None or len(gap_points) < 3:
            notes.append("Water-balance gap history unavailable or fewer than 3 gap points.")

        return {
            "status": status,
            "effective_flags": eff_flags,
            "baseline_days": len(clean_prior),
            "baseline_supplied": supplied_prior,
            "baseline_generated": generated_prior,
            "gap_baseline_days": len(gap_points),
            "cusum_observations": cusum_obs,
            "ols_slope_nf_per_day": slope_nf,
            "ols_slope_gap_per_day": slope_gap,
            "cusum_nf_sigma": cusum_sigma,
            "isolation_forest_score": forest_score,
            "isolation_forest_outlier": forest_outlier,
            "isolation_forest_features": forest_features,
            "note": " ".join(notes) if notes else "Causal diagnostics fitted on eligible 28-day prior baseline.",
        }
    except Exception as error:
        LOGGER.warning('{"event":"diagnostics_unavailable","error_type":"%s"}', type(error).__name__)
        return empty_diagnostics("unavailable", "Statistical diagnostics unavailable for this observation.")
