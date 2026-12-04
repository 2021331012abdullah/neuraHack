"""Tests for ported causal temporal diagnostics (OLS, CUSUM, bounded IsolationForest)."""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app import diagnostics
from app.data import Pack
from app.intelligence import build_queue, temporal
from app.main import PACK_PATH, create_app
from app.service import Desk


def _row(day_offset, cons, nf, inflow=None, flags=("ok",), origin="generated"):
    day = date(2025, 11, 1) + timedelta(days=day_offset)
    record = {
        "dma_id": "DMA-TEST-001",
        "ts": f"{day}T00:00:00Z",
        "metered_consumption_kl": cons,
        "night_flow_kl_h": nf,
        "data_quality_flags": list(flags),
        "origin": origin,
    }
    if inflow is not None:
        record["inflow_kl"] = inflow
    return record


def test_ols_uses_actual_elapsed_calendar_days():
    # Day 2 is excluded (billing_batch), leaving a calendar gap between days 1 and 4.
    # True slopes: +0.5 kL/h per elapsed day, +4.0 kL/day per elapsed day.
    rows = [
        _row(0, 400.0, 10.0, 410.0),
        _row(1, 400.0, 10.5, 414.0),
        _row(2, 650.0, 11.0, 418.0, flags=("billing_batch",)),
        _row(4, 400.0, 12.0, 426.0),
        _row(5, 400.0, 12.5, 430.0),
        _row(6, 400.0, 13.0, 434.0, origin="supplied"),
    ]
    diag = temporal(rows)["diagnostics"]
    assert diag["baseline_days"] == 4
    assert diag["ols_slope_nf_per_day"] == pytest.approx(0.5, abs=1e-4)
    assert diag["ols_slope_gap_per_day"] == pytest.approx(4.0, abs=1e-4)
    assert diag["status"] == "insufficient_history"
    assert diag["cusum_nf_sigma"] is None and diag["isolation_forest_score"] is None


def test_diagnostics_handle_short_history_missing_gap_degraded_and_unavailable(monkeypatch):
    # 2 days -> too short even for OLS
    short2 = [_row(i, 400.0, 10.0 + 0.1 * i, 410.0) for i in range(3)]
    d2 = temporal(short2)["diagnostics"]
    assert d2["baseline_days"] == 2
    assert d2["ols_slope_nf_per_day"] is None and d2["cusum_nf_sigma"] is None

    # Missing gap values with >= 7 prior days -> 2-feature IsolationForest, OLS gap None
    no_gap = [_row(i, 400.0 + i, 10.0 + 0.05 * (i % 3), None) for i in range(10)]
    d_nogap = temporal(no_gap)["diagnostics"]
    assert d_nogap["status"] == "ok"
    assert d_nogap["ols_slope_nf_per_day"] is not None
    assert d_nogap["ols_slope_gap_per_day"] is None
    assert d_nogap["isolation_forest_features"] == ["night_flow_kl_h", "metered_consumption_kl"]
    assert d_nogap["isolation_forest_score"] is not None

    # Degraded current reading -> score withheld and effective flags exposed
    degraded_rows = [_row(i, 400.0, 10.0, 410.0) for i in range(10)]
    degraded_rows[-1]["quality_overlay"] = ["stale", "estimated"]
    d_deg = temporal(degraded_rows)["diagnostics"]
    assert d_deg["status"] == "degraded"
    assert d_deg["effective_flags"] == ["stale", "estimated"]
    assert d_deg["isolation_forest_score"] is None
    assert d_deg["isolation_forest_outlier"] is None

    # Diagnostics failure never breaks temporal()
    def boom(_):
        raise RuntimeError("boom")

    monkeypatch.setattr(diagnostics, "_fit_isolation_forest", boom)
    d_err = temporal([_row(i, 400.0, 10.0, 410.0) for i in range(10)])["diagnostics"]
    assert d_err["status"] == "unavailable"


def test_forest_cache_is_bounded():
    assert diagnostics._fit_isolation_forest.cache_info().maxsize == 64
    for i in range(75):
        rows = tuple((10.0 + j * 0.01 + i * 0.001, 20.0 + j * 0.1, 400.0 + j) for j in range(8))
        diagnostics._fit_isolation_forest(rows)
    assert diagnostics._fit_isolation_forest.cache_info().currsize <= 64


def test_diagnostics_distinguish_shift_stable_billing_and_stay_causal(tmp_path):
    pack = Pack(PACK_PATH)
    desk = Desk(pack, tmp_path / "diag.sqlite3")
    opening = desk.read()

    def area_diag(snap, dma):
        return next(a["temporal"]["diagnostics"] for a in snap["areas"] if a["dma_id"] == dma)

    gul = area_diag(opening, "DMA-GUL-014")
    mdp = area_diag(opening, "DMA-MDP-007")
    dhn = area_diag(opening, "DMA-DHN-003")
    assert gul["cusum_nf_sigma"] > 5.0 and gul["isolation_forest_outlier"] is True
    assert mdp["cusum_nf_sigma"] > 10.0 and mdp["isolation_forest_outlier"] is True
    # CUSUM clearly separates stable Dhanmondi (0.0 sigma) from sustained shifts;
    # IsolationForest gives a much lower score to shifts than to stable DMAs, though contamination="auto" flags boundary points.
    assert dhn["cusum_nf_sigma"] == 0.0
    assert gul["isolation_forest_score"] < dhn["isolation_forest_score"] - 0.15
    assert mdp["isolation_forest_score"] < dhn["isolation_forest_score"] - 0.15

    # Future rows added after OPENING must leave OPENING diagnostics identical
    with desk.connection() as db:
        import json
        state = json.loads(db.execute("SELECT state FROM desk WHERE id=1").fetchone()[0])
    state_future = dict(state, metrics=list(state["metrics"]) + [
        {"dma_id": "DMA-GUL-014", "ts": "2025-12-05T00:00:00Z", "metered_consumption_kl": 999.0,
         "night_flow_kl_h": 45.0, "inflow_kl": 1200.0, "data_quality_flags": ["ok"], "origin": "uploaded"}
    ])
    causal = build_queue(state_future, pack.baseline, pack.boundaries)
    assert area_diag(causal, "DMA-GUL-014") == gul

    # Scenario A billing artifact: night-flow CUSUM stays flat (0.0) while forest flags consumption/gap anomaly
    after_a = desk.replay(["A"])
    jtr = area_diag(after_a, "DMA-JTR-002")
    assert jtr["cusum_nf_sigma"] == 0.0
    assert jtr["isolation_forest_outlier"] is True

    # Scenario C degraded overlay withholds forest anomaly score on affected DMAs
    after_c = Desk(pack, tmp_path / "diag_c.sqlite3").replay(["C"])
    assert area_diag(after_c, "DMA-GUL-014")["status"] == "degraded"
    assert area_diag(after_c, "DMA-GUL-014")["isolation_forest_score"] is None
    assert area_diag(after_c, "DMA-DHN-003")["status"] == "ok"


def test_old_snapshot_without_diagnostics_renders_and_serves_safely(tmp_path):
    import json
    db_path = tmp_path / "legacy.sqlite3"
    with TestClient(create_app(db_path=db_path)) as api:
        snap = api.get("/api/queue").json()
    # Simulate a pre-diagnostics snapshot stored in the snapshots history table
    legacy_snap = dict(snap, snapshot_id="legacy-v7-0", format=7)
    legacy_snap["areas"] = [dict(a, temporal={k: v for k, v in a["temporal"].items() if k != "diagnostics"})
                            for a in snap["areas"]]
    import sqlite3
    with sqlite3.connect(db_path) as con:
        con.execute("INSERT INTO snapshots VALUES (?, ?, ?)",
                    ("legacy-v7-0", snap["published_at"], json.dumps(legacy_snap)))
        con.commit()
    with TestClient(create_app(db_path=db_path)) as api:
        old = api.get("/api/queue", params={"snapshot_id": "legacy-v7-0"})
        assert old.status_code == 200
        assert "diagnostics" not in old.json()["areas"][0]["temporal"]
        dec = api.get("/api/decisions/DMA-GUL-014:acoustic", params={"snapshot_id": "legacy-v7-0"})
        assert dec.status_code == 200
