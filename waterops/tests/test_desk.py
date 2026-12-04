from concurrent.futures import ThreadPoolExecutor
import csv
from io import StringIO
import logging
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from app.main import PACK_PATH, create_app
from app.data import Pack
from app.intelligence import temporal


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(db_path=tmp_path / "desk.sqlite3")) as api:
        yield api


def area(snapshot, name):
    return next(a for a in snapshot["areas"] if a["dma_id"] == name)


def entry(snapshot, key):
    return next(e for e in snapshot["entries"] if e["id"] == key)


def replay(client, *codes, closure_only=False):
    response = client.post("/api/replays", json={"scenarios": codes, "closure_only": closure_only})
    assert response.status_code == 200
    return response.json()


def test_opening_data_and_rank(client):
    snapshot = client.get("/api/queue").json()
    assert client.get("/").status_code == 200
    assert client.get("/ready").json()["ready"]
    assert sum(snapshot["baseline_counts"].values()) == 55
    assert snapshot["generated_count"] == 224
    assert snapshot["available_acoustic_crews"] == ["CREW-N1"]
    gul, mdp = [entry(snapshot, dma + ":acoustic") for dma in ("DMA-GUL-014", "DMA-MDP-007")]
    assert gul["score"] == pytest.approx(85.2889344)
    assert mdp["score"] == pytest.approx(61.0480094)
    detail = client.get("/api/decisions/" + gul["id"], params={"snapshot_id": snapshot["snapshot_id"]})
    assert detail.json()["evidence"]["temporal"]["gap"] == 72
    assert "ground_truth_tag" not in str(snapshot)
    assert b"neurahack_fusion_seconds" in client.get("/metrics").content


def test_billing(client):
    snapshot = replay(client, "A")
    jtr = area(snapshot, "DMA-JTR-002")
    assert jtr["temporal"]["gap"] == -150
    assert jtr["temporal"]["latest"]["night_flow_kl_h"] == 14.1
    assert jtr["work_orders"][0]["status"] == "open"
    assert entry(snapshot, "DMA-JTR-002:billing")["action"] == "billing"


def test_flood(client):
    snapshot = replay(client, "B")
    dhn = area(snapshot, "DMA-DHN-003")
    assert (dhn["reports"]["raw"], dhn["reports"]["explicit_links"], len(dhn["reports"]["groups"])) == (10, 4, 6)
    assert dhn["reports"]["channels"] == {"social": 8, "app": 1, "call_center": 1}
    assert sum(r["location_method"] == "gazetteer" for r in dhn["reports"]["items"]) == 3
    assert dhn["temporal"]["gap"] == 9.5 and dhn["temporal"]["flat"]
    assert dhn["pressure"]["status"] == "unknown"
    assert dhn["physical_confidence"] == "low"
    assert entry(snapshot, "DMA-DHN-003:callback")["factors"]["evidence"] == 75
    assert replay(client, "B") == snapshot


def test_stale_and_combined(client):
    first = replay(client, "B", "C")
    for dma, state, gap, last_live in [
        ("DMA-GUL-014", "stale", 72, "14:32"),
        ("DMA-MDP-007", "offline", 160, "10:05"),
    ]:
        values = area(first, dma)
        assert values["pressure"]["status"] == state
        assert last_live in values["pressure"]["sensors"][0]["last_live_at"]
        assert values["temporal"]["latest"]["ts"] == "2025-12-01T00:00:00Z"
        assert values["temporal"]["latest"]["quality_effective_at"] == "2025-12-01T18:00:00Z"
        assert values["temporal"]["gap"] == gap
        assert entry(first, dma + ":acoustic")["confidence"] == "low"
        assert not entry(first, dma + ":acoustic")["eligible_crews"]
    assert area(first, "DMA-DHN-003")["pressure"]["status"] == "live"
    client.post("/api/reset")
    replay(client, "C")
    reverse = replay(client, "B")
    assert first["entries"] == reverse["entries"]
    assert first["areas"] == reverse["areas"]


def test_combined_stress(client):
    snapshot = replay(client, "D")
    mdp = area(snapshot, "DMA-MDP-007")
    assert mdp["temporal"]["gap"] == 167
    assert mdp["temporal"]["demand"] and mdp["temporal"]["persistent"]
    assert {"acoustic", "demand"} <= {e["action"] for e in snapshot["entries"] if e["dma_id"] == mdp["dma_id"]}
    assert not snapshot["available_acoustic_crews"]


def test_faults_and_invalid_rows(client):
    initial = client.get("/api/queue").json()
    invalid = client.post("/api/invalid-ingest").json()
    assert [r["code"] for r in invalid["rejects"]] == [
        "below_minimum", "invalid_timestamp", "unknown_dma", "invalid_enum", "invalid_number", "missing_field"]
    assert invalid["entries"] == initial["entries"]
    assert client.post("/api/outage", json={"component": "citizen"}).json()["outage"] == "citizen"
    fallback = client.post("/api/outage", json={"component": "ranker"}).json()
    assert all(row["fallback"] and row["review_required"] for row in fallback["entries"])
    assert client.post("/api/outage", json={"component": None}).json()["entries"] == initial["entries"]


def test_case_race_and_closure(client):
    def assign(dma):
        return client.post(f"/api/cases/{dma}:acoustic/transitions", json={
            "action": "assign", "actor": "Coordinator", "reason": "Verify suspected loss",
            "request_id": dma, "crew_id": "CREW-N1",
        })
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(assign, ("DMA-GUL-014", "DMA-MDP-007")))
    assert sorted(r.status_code for r in results) == [200, 409]
    client.post("/api/reset")
    assigned = assign("DMA-GUL-014").json()
    key = "DMA-GUL-014:acoustic"
    assert assigned["cases"][key]["owner"] == "Coordinator"
    assert assigned["audit"][-1]["evidence"]["balance_gap"] == 72
    assert assign("DMA-GUL-014").json() == assigned
    for action in ("acknowledge", "act"):
        result = client.post(f"/api/cases/{key}/transitions", json={
            "action": action, "actor": "Coordinator", "reason": "Field verification", "request_id": action,
        })
        assert result.status_code == 200
    closure = replay(client, "E", closure_only=True)
    assert closure["cases"][key]["status"] == "closed"
    assert closure["cases"][key]["owner"] == "Coordinator"
    assert area(closure, "DMA-GUL-014")["temporal"]["gap"] == 72
    final = replay(client, "E")
    assert area(final, "DMA-GUL-014")["temporal"]["gap"] == 38
    assert area(final, "DMA-GUL-014")["work_orders"][0]["assignee_role"] == "crew_lead_night"
    assert entry(final, "DMA-GUL-014:recovery")
    assert len([event for event in final["audit"] if event["kind"] == "work_order_update"]) == 1
    assert replay(client, "E") == final


def test_restart(tmp_path):
    database = tmp_path / "restart.sqlite3"
    with TestClient(create_app(db_path=database)) as first:
        before = replay(first, "B")
    with TestClient(create_app(db_path=database)) as second:
        assert second.get("/api/queue").json() == before


def test_partial_holdout(client):
    pack = Pack(PACK_PATH)
    snapshot = client.get("/api/queue").json()
    partials = csv.DictReader(StringIO(pack.files["samples/holdout_injection.csv"]))
    observed = {}
    for record in partials:
        dma = record["dma_id"]
        current = area(snapshot, dma)["temporal"]
        partial = {"dma_id": dma, "ts": record["ts"], "origin": "holdout",
                   "night_flow_kl_h": float(record["night_flow_kl_h"]),
                   "metered_consumption_kl": current["latest"]["metered_consumption_kl"],
                   "data_quality_flags": ["estimated"]}
        result = temporal(current["series"] + [partial])
        assert result["gap"] is None
        observed[dma] = result["high_flow"]
    assert observed == {"DMA-BRD-005": True, "DMA-UTT-011": False}


def test_csv_upload_is_validated_and_replay_safe(client, caplog):
    report_csv = (
        "report_id,ts,channel,text,language,lat,lon\n"
        "CUSTOM-1,2025-12-01T17:44:00Z,app,Low pressure 01700001111,en,23.7568,90.3685\n"
        "CUSTOM-2,2025-12-01T17:46:00Z,app,Low pressure near Mirpur,en,,\n"
        "CUSTOM-3,bad,app,No water,en,,\n"
    )
    request = {"source": "citizen_reports", "contents": report_csv}
    with caplog.at_level(logging.INFO, logger="neurahack"):
        uploaded = client.post("/api/ingest", json=request).json()
    recent = area(uploaded, "DMA-GUL-014")["reports"]["items"]
    assert any(row["report_id"] == "CUSTOM-1" and row["location_method"] == "supplied boundary" for row in recent)
    assert any(row["report_id"] == "CUSTOM-2" for row in uploaded["unresolved_reports"])
    assert uploaded["audit"][-1]["accepted"] == 2
    assert uploaded["rejects"] == [{"row": 4, "code": "invalid_timestamp", "field": "ts"}]
    assert "row_rejected" in caplog.text and "01700001111" not in caplog.text
    second = client.post("/api/ingest", json=request).json()
    assert second["audit"][-1]["duplicate"] == 2
    conflict = client.post("/api/ingest", json={
        **request, "contents": report_csv.replace("Low pressure 01700001111", "No water")
    }).json()
    assert conflict["rejects"][0]["code"] == "record_conflict"
    assert client.post("/api/ingest", json={"source": "dma_metrics", "contents": "ts,ts\n"}).status_code == 422


def test_late_reading_and_snapshot_history(client):
    opening = client.get("/api/queue").json()
    c = replay(client, "C")
    late = client.post("/api/ingest", json={"source": "dma_metrics", "contents": (
        "dma_id,ts,metered_consumption_kl,night_flow_kl_h,inflow_kl,data_quality_flags\n"
        "DMA-GUL-014,2025-12-01T16:30:00Z,706,21.5,779,ok\n"
    )}).json()
    reading = area(late, "DMA-GUL-014")["temporal"]["latest"]
    assert reading["ts"] == "2025-12-01T16:30:00Z"
    assert reading["quality_effective_at"] == "2025-12-01T18:00:00Z"
    assert area(c, "DMA-GUL-014")["temporal"]["latest"]["ts"] == "2025-12-01T00:00:00Z"
    client.post("/api/reset")
    assert client.get("/api/queue", params={"snapshot_id": opening["snapshot_id"]}).json() == opening
    assert client.get("/api/queue", params={"snapshot_id": "missing"}).status_code == 404
    assert len(client.get("/api/snapshots").json()) == 4
    export = client.get("/api/audit", params={"snapshot_id": late["snapshot_id"], "download": True})
    assert "attachment" in export.headers["content-disposition"]
    assert export.json()["audit"][-1]["kind"] == "csv_ingest"


def test_actual_report_role_error_uses_fallback(client, monkeypatch):
    def fail(*args):
        raise RuntimeError("model failure")
    monkeypatch.setattr("app.intelligence.citizen", fail)
    degraded = replay(client, "B")
    assert degraded["unavailable_roles"] == ["citizen"]
    assert entry(degraded, "DMA-GUL-014:acoustic")["review_required"]
    assert all(row["action"] != "callback" for row in degraded["entries"])


def test_analyst_can_confirm_a_repost(client):
    dma = "DMA-DHN-003"
    source = (
        "report_id,ts,channel,text,language,landmark\n"
        "COPY-1,2025-12-01T17:40:00Z,social,Dhanmondi 27 low pressure near the main road,en,Dhanmondi 27\n"
        "COPY-2,2025-12-01T17:41:00Z,social,Dhanmondi 27 low pressure near the main road,en,Dhanmondi 27\n"
    )
    observed = client.post("/api/ingest", json={"source": "citizen_reports", "contents": source}).json()
    assert area(observed, dma)["reports"]["possible_duplicates"][0]["reports"] == ["COPY-1", "COPY-2"]
    request = {"reports": ["COPY-1", "COPY-2"], "decision": "merge", "actor": "NRW analyst",
               "snapshot_id": observed["snapshot_id"]}
    path = f"/api/reports/{dma}/reviews"
    reviewed = client.post(path, json=request).json()
    reports = area(reviewed, dma)["reports"]
    assert reports["raw"] == 2 and reports["explicit_links"] == 0
    assert list(reports["groups"].values()) == [["COPY-1", "COPY-2"]]
    assert reports["reviewed_links"] == [["COPY-1", "COPY-2"]]
    assert reviewed["audit"][-1]["kind"] == "report_review"
    assert client.post(path, json=request).json() == reviewed


def test_stale_csv_blocks_acoustic_assignment(client):
    data = client.post("/api/ingest", json={"source": "dma_metrics", "contents": (
        "dma_id,ts,metered_consumption_kl,night_flow_kl_h,inflow_kl,data_quality_flags\n"
        "DMA-GUL-014,2025-12-01T18:01:00Z,706,23.5,800,stale|estimated\n"
    )}).json()
    acoustic = entry(data, "DMA-GUL-014:acoustic")
    assert acoustic["confidence"] == "low"
    assert acoustic["eligible_crews"] == []
    assert entry(data, "DMA-GUL-014:telemetry")["review_required"]
    failure = client.post(f'/api/cases/{acoustic["id"]}/transitions', json={
        "action": "assign", "actor": "Coordinator", "reason": "Check night flow",
        "crew_id": "CREW-N1", "request_id": "unverified-assignment"})
    assert failure.status_code == 409
    assert not client.get("/api/queue").json()["cases"]


@pytest.mark.parametrize("status", ["stale", "offline"])
def test_pressure_csv_blocks_acknowledged_survey_until_new_live_report(client, status):
    dma = "DMA-GUL-014"
    key = dma + ":acoustic"
    sensor_id = "SNS-GUL-14A"

    def step(action, request_id=None, **fields):
        return client.post(f"/api/cases/{key}/transitions", json={
            "action": action, "actor": "Coordinator", "reason": "Verify night flow",
            "request_id": request_id or action, **fields})

    def upload(event_id, clock, feed):
        response = client.post("/api/ingest", json={"source": "pressure_events", "contents": (
            "event_id,dma_id,ts_start,severity,pressure_kpa,sensor_id,feed_status\n"
            f"{event_id},{dma},2025-12-01T{clock}:00Z,low,142,{sensor_id},{feed}\n"
        )})
        assert response.status_code == 200
        return response.json()

    assert step("assign", crew_id="CREW-N1").status_code == 200
    assert step("acknowledge").status_code == 200
    degraded = upload("PE-CSV-DOWN", "18:02", status)
    pressure = area(degraded, dma)["pressure"]
    assert degraded["ingest_status"] == "degraded"
    assert pressure["status"] == status and not pressure["corroborates"]
    assert pressure["sensors"][0]["last_live_at"] == "2025-12-01T14:00:00Z"
    assert pressure["sensors"][0]["observed_at"] == "2025-12-01T18:02:00Z"
    assert area(degraded, "DMA-MDP-007")["pressure"]["status"] == "unknown"
    blocked = entry(degraded, key)
    assert blocked["confidence"] == "low" and not blocked["eligible_crews"]
    assert any(ref["kind"] == "Pressure feed status" and ref["fields"]["event_id"] == "PE-CSV-DOWN"
               for ref in blocked["evidence_refs"])
    assert "Reverify" in degraded["cases"][key]["work_block"]
    assert step("act").status_code == 409
    assert client.get("/api/queue").json()["snapshot_id"] == degraded["snapshot_id"]

    late = upload("PE-CSV-OLDER", "18:01", "live")
    assert area(late, dma)["pressure"]["status"] == status
    assert entry(late, key)["review_required"]
    assert step("act", request_id="after-late-report").status_code == 409
    tied = upload("PE-CSV-SAME-TIME", "18:02", "live")
    assert area(tied, dma)["pressure"]["status"] == status

    recovered = upload("PE-CSV-LIVE", "18:03", "live")
    assert area(recovered, dma)["pressure"]["status"] == "live"
    assert not area(recovered, dma)["pressure"]["corroborates"]
    assert recovered["ingest_status"] == "ok"
    assert recovered["cases"][key]["work_block"] is None
    assert step("act", request_id="after-recovery").status_code == 200


def test_pressure_csv_and_scenario_c_use_observation_time(client):
    dma = "DMA-GUL-014"
    source = (
        "event_id,dma_id,ts_start,severity,pressure_kpa,sensor_id,feed_status\n"
        "PE-CSV-EARLY,DMA-GUL-014,2025-12-01T17:59:00Z,medium,142,SNS-GUL-14A,live\n"
        "PE-CSV-LATE,DMA-GUL-014,2025-12-01T18:01:00Z,medium,142,SNS-GUL-14A,live\n"
    )
    client.post("/api/ingest", json={"source": "pressure_events", "contents": source})
    after = replay(client, "C")
    gul = area(after, dma)
    assert gul["pressure"]["status"] == "live"
    assert gul["temporal"]["latest"]["quality_overlay"] == ["stale", "estimated"]
    assert entry(after, dma + ":acoustic")["review_required"]
    assert area(after, "DMA-MDP-007")["pressure"]["status"] == "offline"

    client.post("/api/reset")
    replay(client, "C")
    reverse = client.post("/api/ingest", json={"source": "pressure_events", "contents": source}).json()
    assert after["areas"] == reverse["areas"]
    assert after["entries"] == reverse["entries"]


def test_missing_meter_history_keeps_desk_usable(tmp_path):
    dma = "DMA-GUL-014"
    archive_path = tmp_path / "missing-meter.zip"
    with ZipFile(PACK_PATH) as source, ZipFile(archive_path, "w") as copy:
        for member in source.namelist():
            payload = source.read(member)
            if member == "Data_Pack/samples/dma_metrics.csv":
                payload = b"".join(line for line in payload.splitlines(keepends=True)
                                   if not line.startswith(dma.encode() + b","))
            copy.writestr(member, payload)

    with TestClient(create_app(pack_path=archive_path, db_path=tmp_path / "desk.sqlite3")) as client:
        opening = client.get("/api/queue").json()
        assert client.get("/ready").json()["ready"]
        assert opening["ingest_status"] == "degraded"
        assert len(opening["areas"]) == 8 and opening["generated_count"] == 196
        meter = area(opening, dma)["temporal"]
        assert meter["latest"] is None and meter["gap"] is None and meter["series"] == []
        assert area(opening, dma)["physical_confidence"] == "low"
        assert entry(opening, "DMA-MDP-007:acoustic")["eligible_crews"] == ["CREW-N1"]
        verification = entry(opening, dma + ":telemetry")
        assert verification["confidence"] == "low" and verification["review_required"]
        assert not any(ref["kind"] == "Meter observation" for ref in verification["evidence_refs"])
        assert not any(row["id"] == dma + ":acoustic" for row in opening["entries"])

        path = f"/api/cases/{verification['id']}/transitions"
        response = client.post(path, json={
            "action": "assign", "actor": "Coordinator", "reason": "Find a meter reading", "request_id": "verify"})
        assert response.status_code == 200
        evidence = response.json()["audit"][-1]["evidence"]
        assert evidence["metric_observed_at"] is None and evidence["night_flow"] is None

        updated = replay(client, "E", closure_only=True)
        assert area(updated, dma)["temporal"]["latest"] is None
        recovery = replay(client, "E")
        assert area(recovery, dma)["temporal"]["latest"]["night_flow_kl_h"] == 18.9
        assert area(recovery, dma)["temporal"]["flow_baseline"] is None


@pytest.mark.parametrize("scenario", ["C", "D"])
def test_recheck_assigned_case_before_starting_work(client, scenario):
    key = "DMA-GUL-014:acoustic"
    def step(action, **fields):
        return client.post(f"/api/cases/{key}/transitions", json={
            "action": action, "actor": "Coordinator", "reason": "Verify night flow",
            "request_id": action, **fields})
    assert step("assign", crew_id="CREW-N1").status_code == 200
    assert step("acknowledge").status_code == 200
    old = replay(client, scenario)
    expected_reason = "Reverify" if scenario == "C" else "reservation is unavailable"
    assert expected_reason in old["cases"][key]["work_block"]
    assert step("act").status_code == 409
    assert client.get("/api/queue").json()["snapshot_id"] == old["snapshot_id"]
    assert step("escalate").status_code == 200


def test_keep_separate_survives_transitive_report_merges(client):
    dma = "DMA-DHN-003"
    source = "report_id,ts,channel,text,language,landmark\n" + "".join(
        f"PAIR-{i},2025-12-01T17:4{i}:00Z,social,Dhanmondi 27 low pressure at the pump,en,Dhanmondi 27\n"
        for i in range(1, 4)
    )
    data = client.post("/api/ingest", json={"source": "citizen_reports", "contents": source}).json()
    def review(snapshot, first, second, decision):
        return client.post(f"/api/reports/{dma}/reviews", json={
            "reports": [first, second], "decision": decision, "actor": "NRW analyst",
            "snapshot_id": snapshot["snapshot_id"]})
    separate = review(data, "PAIR-1", "PAIR-3", "separate").json()
    merged = review(separate, "PAIR-1", "PAIR-2", "merge").json()
    assert review(merged, "PAIR-2", "PAIR-3", "merge").status_code == 409
    assert list(area(merged, dma)["reports"]["groups"].values()) == [["PAIR-1", "PAIR-2"], ["PAIR-3"]]


def test_new_reports_can_open_a_followup_to_a_closed_callback(client):
    key = "DMA-DHN-003:callback"
    replay(client, "B")
    for action in ("assign", "acknowledge", "act", "close"):
        response = client.post(f"/api/cases/{key}/transitions", json={
            "action": action, "actor": "Coordinator", "reason": "Verify water service",
            "request_id": action})
        assert response.status_code == 200
    new = client.post("/api/ingest", json={"source": "citizen_reports", "contents": (
        "report_id,ts,channel,text,language,landmark\n"
        "NEW-CALL,2025-12-01T18:25:00Z,call_center,Still low pressure,en,Dhanmondi 27\n"
    )}).json()
    assert new["cases"][key]["status"] == "closed"
    assert entry(new, key + ":2025-12-01T18:25:00Z")["case"] is None


def test_finishing_telemetry_verification_keeps_linked_leak_order_open(client):
    replay(client, "C")
    dma = "DMA-GUL-014"
    key = dma + ":telemetry"
    for action in ("assign", "acknowledge", "act", "close"):
        response = client.post(f"/api/cases/{key}/transitions", json={
            "action": action, "actor": "Coordinator", "reason": "Verify the sensor feed",
            "request_id": action})
        assert response.status_code == 200
    data = response.json()
    assert data["cases"][key]["status"] == "closed"
    assert next(order for order in area(data, dma)["work_orders"] if order["wo_id"] == "WO-8831")["status"] == "open"


def test_crew_capacity_and_role_health_follow_live_state(client):
    def crew(snapshot, key):
        return next(row for row in snapshot["crew_capacity"] if row["crew_id"] == key)

    opening = client.get("/api/queue").json()
    assert all(opening["role_health"].values())
    assert crew(opening, "CREW-N1")["availability"] == "available"
    assert crew(opening, "CREW-N1")["remaining"] == 2
    assert crew(opening, "CREW-N2")["availability"] == "roster_busy"
    assert crew(opening, "CREW-D1")["availability"] == "off_shift"

    key = "DMA-GUL-014:acoustic"
    assigned = client.post(f"/api/cases/{key}/transitions", json={
        "action": "assign", "actor": "Coordinator", "reason": "Acoustic verification",
        "crew_id": "CREW-N1", "request_id": "assign-current",
    }).json()
    booked = crew(assigned, "CREW-N1")
    assert (booked["availability"], booked["jobs_used"], booked["remaining"], booked["active_case_id"]) == (
        "assigned", 1, 1, key)
    assert assigned["available_acoustic_crews"] == []
    degraded = client.post("/api/outage", json={"component": "citizen"}).json()
    assert not degraded["role_health"]["citizen"]
    assert degraded["role_health"]["pressure"]
    assert crew(degraded, "CREW-N1") == booked
    history = client.get("/api/queue", params={"snapshot_id": opening["snapshot_id"]}).json()
    assert history["crew_capacity"] == opening["crew_capacity"]
    assert history["role_health"] == opening["role_health"]


def test_evidence_references_distinguish_observations_and_quality_updates(client):
    initial = client.get("/api/queue").json()
    key = "DMA-GUL-014:acoustic"
    opening_refs = entry(initial, key)["evidence_refs"]
    pressure = next(ref for ref in opening_refs if ref["kind"] == "Pressure event")
    assert pressure["id"] == "PE-4401"
    assert pressure["fields"]["severity"] == "medium"
    assert pressure["usage"] == "Recent corroborating event"
    order = next(ref for ref in opening_refs if ref["kind"] == "Work order")
    assert order["id"] == "WO-8831"
    assert order["fields"]["remaining_sla_at_replay_hours"] == 36

    after = replay(client, "B", "C")
    detail = client.get(f"/api/decisions/{key}", params={"snapshot_id": after["snapshot_id"]}).json()
    refs = detail["decision"]["evidence_refs"]
    reading = next(ref for ref in refs if ref["kind"] == "Meter observation")
    overlay = next(ref for ref in refs if ref["kind"] == "Metric quality update")
    assert reading["at"] == overlay["fields"]["observed_at"] == "2025-12-01T00:00:00Z"
    assert overlay["at"] == "2025-12-01T18:00:00Z"
    groups = [ref for ref in entry(after, "DMA-DHN-003:callback")["evidence_refs"]
              if ref["kind"] == "Citizen report group"]
    assert any(len(ref["fields"]["report_ids"]) > 1 for ref in groups)
    assert client.get(f"/api/decisions/{key}", params={"snapshot_id": initial["snapshot_id"]}).json()[
        "decision"]["evidence_refs"] == opening_refs


def test_repeated_sensor_telemetry_followup_and_overlay_reopen(client):
    dma = "DMA-GUL-014"
    key = dma + ":telemetry"
    sensor_id = "SNS-GUL-14A"

    def upload_pressure(event_id, clock, feed):
        res = client.post("/api/ingest", json={"source": "pressure_events", "contents": (
            "event_id,dma_id,ts_start,severity,pressure_kpa,sensor_id,feed_status\n"
            f"{event_id},{dma},2025-12-01T{clock}:00Z,low,142,{sensor_id},{feed}\n"
        )})
        assert res.status_code == 200
        return res.json()

    def close_case(case_id, tag):
        for action in ("assign", "acknowledge", "act", "close"):
            res = client.post(f"/api/cases/{case_id}/transitions", json={
                "action": action, "actor": "Coordinator", "reason": "Verify sensor feed",
                "request_id": f"{tag}-{action}",
            })
            assert res.status_code == 200
        return res.json()

    # 1. Close initial telemetry outage, then recover live and advance clock alone
    upload_pressure("PE-OFF-1", "18:01", "offline")
    closed = close_case(key, "first")
    assert closed["cases"][key]["status"] == "closed"
    assert entry(closed, dma + ":acoustic")["eligible_crews"] == []

    live = upload_pressure("PE-LIVE-1", "18:05", "live")
    assert not any(e["id"].startswith(key) for e in live["entries"])
    assert live["cases"][key]["status"] == "closed"

    # Older offline event and clock advance via citizen report must not reopen telemetry
    older = upload_pressure("PE-OLD-1", "18:02", "offline")
    assert not any(e["id"].startswith(key) for e in older["entries"])
    clock_adv = client.post("/api/ingest", json={"source": "citizen_reports", "contents": (
        "report_id,ts,channel,text,language,landmark\n"
        "RPT-CLOCK,2025-12-01T18:06:00Z,app,Low pressure near Beribadh,en,Beribadh\n"
    )}).json()
    assert not any(e["id"].startswith(key) for e in clock_adv["entries"])

    # 2. Meter row unchanged; fresh offline event opens exactly one follow-up while acoustic hold stays active
    meter_before = area(clock_adv, dma)["temporal"]["latest"]
    reopened = upload_pressure("PE-OFF-2", "18:10", "offline")
    assert area(reopened, dma)["temporal"]["latest"] == meter_before
    follow_id = f"{key}:2025-12-01T18:10:00Z"
    telemetry_entries = [e for e in reopened["entries"] if e["dma_id"] == dma and e["action"] == "telemetry"]
    assert [e["id"] for e in telemetry_entries] == [follow_id]
    assert reopened["cases"][key]["status"] == "closed"
    assert reopened["cases"][key]["id"] == key
    assert entry(reopened, dma + ":acoustic")["review_required"]
    assert entry(reopened, dma + ":acoustic")["eligible_crews"] == []
    assert client.post(f"/api/cases/{dma}:acoustic/transitions", json={
        "action": "assign", "actor": "Coordinator", "reason": "Try bypass",
        "crew_id": "CREW-N1", "request_id": "blocked-during-followup",
    }).status_code == 409

    # 3. Replaying/re-ingesting the same observation stays idempotent; closing and advancing clock does not reopen
    dup = upload_pressure("PE-OFF-2", "18:10", "offline")
    assert [e["id"] for e in dup["entries"] if e["dma_id"] == dma and e["action"] == "telemetry"] == [follow_id]
    close_case(follow_id, "second")
    after_close_clock = client.post("/api/ingest", json={"source": "citizen_reports", "contents": (
        "report_id,ts,channel,text,language,landmark\n"
        "RPT-CLOCK-2,2025-12-01T18:12:00Z,app,Still checking Beribadh,en,Beribadh\n"
    )}).json()
    assert not any(e["dma_id"] == dma and e["action"] == "telemetry" for e in after_close_clock["entries"])

    # 4. Newly effective degraded meter overlay reopens closed telemetry with unchanged meter values
    from app.intelligence import build_queue
    base_pack = Pack(PACK_PATH)
    meter_row = dict(next(r for r in reversed(base_pack.baseline["dma_metrics"]) if r["dma_id"] == dma), origin="supplied")
    overlay_state = {
        "as_of": "2025-12-01T18:05:00Z",
        "metrics": [dict(r, origin="supplied") for r in base_pack.baseline["dma_metrics"]],
        "reports": [], "orders": [], "pressure": [], "sensors": [],
        "quality_events": [
            {"dma_id": dma, "ts": "2025-12-01T18:00:00Z", "data_quality_flags": ["stale", "estimated"]},
            {"dma_id": dma, "ts": "2025-12-01T18:15:00Z", "data_quality_flags": ["stale", "estimated"]},
        ],
        "cases": {
            key: {"id": key, "dma_id": dma, "action": "telemetry", "status": "closed",
                  "updated_at": "2025-12-01T18:00:00Z", "owner": "Coordinator", "wo_id": "WO-8831"}
        },
        "reservations": [], "outage": None,
    }
    before_effective = build_queue(overlay_state, base_pack.baseline, base_pack.boundaries)
    assert not any(e["dma_id"] == dma and e["action"] == "telemetry" for e in before_effective["entries"])
    overlay_state["as_of"] = "2025-12-01T18:15:00Z"
    after_effective = build_queue(overlay_state, base_pack.baseline, base_pack.boundaries)
    assert f"{key}:2025-12-01T18:15:00Z" in [e["id"] for e in after_effective["entries"] if e["dma_id"] == dma]
    assert meter_row["ts"] == next(a["temporal"]["latest"]["ts"] for a in after_effective["areas"] if a["dma_id"] == dma)


def test_partial_first_meter_row_keeps_history_and_isolates_later_snapshots(tmp_path):
    from pathlib import Path
    from app.data import gap, history
    from app.intelligence import POLICY, build_queue

    dma = "DMA-GUL-014"
    base_pack = Pack(PACK_PATH)
    expected_full_history = history(base_pack.baseline["dma_metrics"])

    def build_partial_zip(target, drop_later_complete=False):
        with ZipFile(PACK_PATH) as source, ZipFile(target, "w") as copy:
            for member in source.namelist():
                payload = source.read(member)
                if member == "Data_Pack/samples/dma_metrics.csv":
                    rows = list(csv.DictReader(StringIO(payload.decode("utf-8-sig"))))
                    out_buf = StringIO()
                    writer = csv.DictWriter(out_buf, fieldnames=rows[0].keys())
                    writer.writeheader()
                    first_seen = False
                    for row in rows:
                        if row["dma_id"] == dma:
                            if not first_seen:
                                row["inflow_kl"] = ""
                                first_seen = True
                            elif drop_later_complete:
                                continue
                        writer.writerow(row)
                    payload = out_buf.getvalue().encode("utf-8")
                copy.writestr(member, payload)

    partial_with_later = tmp_path / "partial-first.zip"
    partial_only_first = tmp_path / "partial-only-first.zip"
    build_partial_zip(partial_with_later, drop_later_complete=False)
    build_partial_zip(partial_only_first, drop_later_complete=True)

    # Identical history for the complete pack and for the other 7 DMAs
    assert history(Pack(PACK_PATH).baseline["dma_metrics"]) == expected_full_history
    pack_later = Pack(partial_with_later)
    pack_only = Pack(partial_only_first)
    hist_later = history(pack_later.baseline["dma_metrics"])
    hist_only = history(pack_only.baseline["dma_metrics"])
    assert hist_later == hist_only
    assert [r for r in hist_later if r["dma_id"] != dma] == [r for r in expected_full_history if r["dma_id"] != dma]
    gul_hist = [r for r in hist_later if r["dma_id"] == dma]
    assert len(gul_hist) == 28
    assert all("inflow_kl" not in r and gap(r) is None for r in gul_hist)
    assert all(r["metered_consumption_kl"] > 0 and r["night_flow_kl_h"] >= 0 for r in gul_hist)

    # Earlier snapshot at anchor day must not receive inflow or gap from a later complete observation
    early_state = {
        "as_of": "2025-11-28T00:00:00Z", "metrics": [dict(r, origin="supplied") for r in pack_later.baseline["dma_metrics"]] + hist_later,
        "reports": [], "orders": [], "pressure": [], "sensors": [], "quality_events": [],
        "cases": {}, "reservations": [], "outage": None,
    }
    early_snap = build_queue(early_state, pack_later.baseline, pack_later.boundaries)
    early_gul = next(a for a in early_snap["areas"] if a["dma_id"] == dma)["temporal"]
    assert early_gul["latest"]["ts"] == "2025-11-28T00:00:00Z"
    assert "inflow_kl" not in early_gul["latest"] and early_gul["gap"] is None
    assert early_gul["flow_baseline"] is not None and early_gul["gap_baseline"] is None

    # Full app startup succeeds and keeps all 8 DMAs usable
    with TestClient(create_app(pack_path=partial_with_later, db_path=tmp_path / "desk.sqlite3")) as api:
        assert api.get("/ready").json()["ready"] is True
        snap = api.get("/api/queue").json()
        assert len(snap["areas"]) == 8 and snap["generated_count"] == 224
        gul = area(snap, dma)["temporal"]
        assert gul["flow_baseline"] is not None and gul["gap_baseline"] is None
        assert any(r["id"] == dma + ":verify" for r in snap["entries"])
        assert entry(snap, "DMA-MDP-007:acoustic")["eligible_crews"] == ["CREW-N1"]

    # Policy version in VALIDATION.md matches runtime POLICY and opening shift ranks
    val_doc = (Path(__file__).resolve().parents[1] / "docs" / "VALIDATION.md").read_text(encoding="utf-8")
    assert f"policy {POLICY}" in val_doc
    assert POLICY == "1.0.2"


def test_render_env_defaults_matcher_to_tfidf_unless_overridden(monkeypatch):
    from app.matcher import score_window

    rows = [
        {"ts": "2025-12-03T18:00:00Z", "text": "Road 27 Dhanmondi leak"},
        {"ts": "2025-12-03T18:10:00Z", "text": "Dhanmondi Road 27 water leak"},
    ]
    normalized = [r["text"].lower() for r in rows]

    monkeypatch.setenv("RENDER", "true")
    monkeypatch.delenv("NEURAHACK_MATCHER", raising=False)
    _, _, method, fallback = score_window(rows, normalized)
    assert (method, fallback) == ("TF-IDF", False)

    monkeypatch.setenv("NEURAHACK_MATCHER", "onnx")
    _, _, method_override, fallback_override = score_window(rows, normalized)
    assert (method_override, fallback_override) == ("ONNX v4", False)
