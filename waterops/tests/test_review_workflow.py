import asyncio
from pathlib import Path

from fastapi.testclient import TestClient

from app import llm
from app.main import create_app
from app.evaluation import questions

def test_first_valid_reply_and_cancellation():
    async def exercise():
        launched, cancelled = [], []
        ready = asyncio.Event()
        async def send(_,key,model,context):
            launched.append((key,model))
            if len(launched)==21:
                ready.set()
            await ready.wait()
            if (key,model)==("k0", llm.MODELS[0]):
                return {"style":"brief","order":"readings_first","next":"dispatch"}
            if (key,model)==("k2", llm.MODELS[1]):
                await asyncio.sleep(.02)
                return {"style":"brief","order":"reports_first"}
            try:
                await asyncio.sleep(3)
            except asyncio.CancelledError:
                cancelled.append((key,model))
                raise
        cfg = llm.Settings(tuple("k"+str(i) for i in range(7)), timeout=.5)
        reply = await llm.choose_layout({"action":"callback"},cfg,send)
        assert len(set(launched))==21 and len(cancelled)==19
        assert reply["model"]==llm.MODELS[1]
        async def invalid(*args):
            return {"order":"assign","style":"invalid"}
        single=llm.Settings(("k1","k2"), mode="single",timeout=.05)
        assert (await llm.choose_layout({},single,invalid))["source"]=="template"
        async def slow(*args):
            await asyncio.sleep(5)
        assert (await llm.choose_layout({},single,slow))["attempts"]==1
        assert llm.Settings(("k",), mode="off").targets()==[]
    asyncio.run(exercise())

def test_comparison_handoff_and_saved_snapshot(tmp_path,monkeypatch):
    monkeypatch.setenv("GEMINI_MODE","off")
    db=tmp_path/"desk.sqlite3"
    with TestClient(create_app(db_path=db)) as api:
        opening=api.get("/api/queue").json()
        key="DMA-GUL-014:acoustic"
        assigned=api.post("/api/cases/"+key+"/transitions",json={"action":"assign","actor":"demo-operator","reason":"Check opening evidence","request_id":"review-test","crew_id":"CREW-N1","snapshot_id":opening["snapshot_id"]}).json()
        assert assigned["cases"][key]["owner"]=="demo-operator"
        now=api.post("/api/replays",json={"scenarios":["B","C"]}).json()
        compare=api.get("/api/comparison",params={"before":opening["snapshot_id"],"after":now["snapshot_id"]}).json()
        row=next(c for c in compare["changes"] if c["id"]==key)
        assert row["before"]["eligible_crews"]==["CREW-N1"] and row["after"]["eligible_crews"]==[]
        assert row["after"]["pressure"]=="stale" and row["after"]["last_live"]
        url="/api/handoff/"+key
        handoff=api.post(url,params={"snapshot_id":now["snapshot_id"]}).json()
        assert handoff["owner"]=="demo-operator" and handoff["review_required"]
        assert "স্থগিত" in handoff["next_bn"] and handoff["generation"]["source"]=="template"
        assert all(0<=i<len(handoff["references"]) for line in handoff["lines"] for i in line["refs"])
        assert api.get("/api/queue").json()["snapshot_id"]==now["snapshot_id"]
        assert api.post(url,params={"snapshot_id":"absent"}).status_code==404
        assert api.get("/api/benchmarks/scenario-b").json()["summary"]["onnx"]["direct_found"]==4
    with TestClient(create_app(db_path=db)) as api:
        assert api.get("/api/queue",params={"snapshot_id":assigned["snapshot_id"]}).json()==assigned
        assert api.post(url,params={"snapshot_id":now["snapshot_id"]}).json()==handoff

def test_onnx_proposes_review_and_fallback_preserves_groups(tmp_path):
    with TestClient(create_app(db_path=tmp_path/"test.sqlite3")) as api:
        def reports(s):
            return next(a["reports"] for a in s["areas"] if a["dma_id"]=="DMA-DHN-003")
        result=reports(api.post("/api/replays",json={"scenarios":["B"]}).json())
        assert result["matcher"]=="ONNX v4" and result["explicit_links"]==4
        assert result["possible_duplicates"] and len(result["groups"])==6
        lexical=reports(api.post("/api/outage",json={"component":"matcher"}).json())
        assert lexical["matcher"]=="TF-IDF" and lexical["matcher_fallback"]
        assert lexical["groups"]==result["groups"]

def test_blind_set_scored_only_after_complete_labels(tmp_path):
    with TestClient(create_app(db_path=tmp_path/"test.sqlite3")) as api:
        pairs=api.get("/api/evaluation").json()
        assert len(pairs)==12 and all(set(p)=={"id","dma","left","right"} for p in pairs)
        review={"reviewer":"fixture","labels":{}}
        assert api.post("/api/evaluation",json=review).status_code==422
        for p in questions():
            review["labels"][p["id"]]="uncertain"
        result=api.post("/api/evaluation",json=review).json()
        assert result["results"]["ONNX v4"]["precision"] is None
        assert result["results"]["TF-IDF"]["recall"] is None


def test_labels_cannot_change_live_decisions(tmp_path):
    import csv
    import io
    from zipfile import ZipFile
    from app.main import PACK_PATH
    edited = tmp_path / "relabeled.zip"
    with ZipFile(PACK_PATH) as source, ZipFile(edited, "w") as dest:
        for name in source.namelist():
            data = source.read(name)
            if name.startswith("Data_Pack/") and name.endswith(".csv"):
                reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
                fields = list(reader.fieldnames)
                if "ground_truth_tag" not in fields:
                    fields.append("ground_truth_tag")
                buffer = io.StringIO()
                writer = csv.DictWriter(buffer, fields)
                writer.writeheader()
                for i, row in enumerate(reader):
                    row["ground_truth_tag"] = f"hidden-test-label-{i%3}"
                    writer.writerow(row)
                data = buffer.getvalue().encode()
            dest.writestr(name, data)
    with TestClient(create_app(db_path=tmp_path/"a.db")) as a, TestClient(create_app(edited,tmp_path/"b.db")) as b:
        for codes in ([], ["B","C"], ["A"], ["D"], ["E"]):
            results = [c.post("/api/replays",json={"scenarios":codes}).json() if codes else c.get("/api/queue").json() for c in (a,b)]
            assert results[0]["entries"] == results[1]["entries"]
            assert results[0]["areas"] == results[1]["areas"]

def test_live_csv_privacy_and_windows_headers(tmp_path,caplog):
    import logging
    with TestClient(create_app(db_path=tmp_path/"desk.db")) as client, caplog.at_level(logging.INFO):
        contents = "\ufeff report_id , ts , channel , text , language ,dma_id_hint\r\nCLEAN-1,2025-12-01T17:48:00Z,app,Test 01700000000 private@example.invalid,en,DMA-GUL-014\r\n"
        response = client.post("/api/ingest",json={"source":"citizen_reports","contents":contents})
        assert response.json()["audit"][-1]["accepted"] == 1
        assert "private@example.invalid" not in caplog.text and "01700000000" not in caplog.text

def test_templates_remain_nonpunitive_all_replays(tmp_path,monkeypatch):
    import re
    monkeypatch.setenv("GEMINI_MODE","off")
    banned = re.compile(r"\b(theft|fraud|illegal|disconnect)\b|চুরি|অবৈধ|প্রতারণা",re.I)
    with TestClient(create_app(db_path=tmp_path/"desk.db")) as api:
        for codes in (["A"],["B"],["C"],["D"],["E"],["B","C"]):
            api.post("/api/reset")
            snapshot = api.post("/api/replays",json={"scenarios":codes}).json()
            for row in snapshot["entries"]:
                h = api.post("/api/handoff/"+row["id"],params={"snapshot_id":snapshot["snapshot_id"]}).json()
                texts = [row["reason"],h["next_en"],h["next_bn"],*(line[k] for line in h["lines"] for k in ("en","bn"))]
                assert not any(banned.search(t) for t in texts)


def test_generate_http_validation_env_and_timeout_isolation(monkeypatch):
    import json
    import pytest

    monkeypatch.setenv("GEMINI_API_KEYS", "personal test-key-1")
    monkeypatch.setenv("GEMINI_MODELS", " , ")
    with pytest.raises(ValueError):
        llm.Settings.load()
    monkeypatch.setenv("GEMINI_MODELS", llm.MODELS[0])
    monkeypatch.setenv("GEMINI_TIMEOUT_SECONDS", "nan")
    with pytest.raises(ValueError):
        llm.Settings.load()
    monkeypatch.delenv("GEMINI_TIMEOUT_SECONDS", raising=False)
    loaded = llm.Settings.load()
    assert loaded.keys == ("test-key-1",) and loaded.models == (llm.MODELS[0],)

    class FakeResponse:
        def __init__(self, payload):
            self._payload = payload
        def raise_for_status(self):
            return None
        def json(self):
            return self._payload

    class FakeClient:
        def __init__(self, payload):
            self._payload = payload
            self.calls = []
        async def post(self, url, headers=None, json=None):
            self.calls.append((url, headers, json))
            return FakeResponse(self._payload)

    async def exercise():
        valid_payload = {"candidates": [{"finishReason": "STOP", "content": {"parts": [
            {"thought": True, "text": "ignoring"},
            {"text": json.dumps({"style": "brief", "order": "reports_first"})},
        ]}}]}
        client = FakeClient(valid_payload)
        parsed = await llm.generate(client, "secret-key", llm.MODELS[0], {"action": "callback"})
        assert parsed == {"style": "brief", "order": "reports_first"}
        url, headers, body = client.calls[0]
        assert "secret-key" not in url and headers == {"x-goog-api-key": "secret-key"}
        schema = body["generationConfig"]["responseJsonSchema"]
        assert schema["additionalProperties"] is False

        for bad_payload in (
            {"candidates": [{"finishReason": "SAFETY", "content": {"parts": []}}]},
            {"candidates": [{"finishReason": "STOP", "content": {"parts": [None]}}]},
            ["unexpected-list"],
        ):
            async def bad_sender(_, k, m, ctx):
                return await llm.generate(FakeClient(bad_payload), k, m, ctx)
            reply = await llm.choose_layout({}, llm.Settings(("k1",), mode="single", timeout=.5), bad_sender)
            assert reply["source"] == "template"

        async def mixed_timeout_sender(_, k, m, ctx):
            if (k, m) == ("k0", llm.MODELS[0]):
                raise TimeoutError("per-attempt timeout")
            await asyncio.sleep(.01)
            return {"style": "shift", "order": "reports_first"}

        race_cfg = llm.Settings(("k0", "k1"), models=(llm.MODELS[0],), mode="race", timeout=.5)
        raced = await llm.choose_layout({}, race_cfg, mixed_timeout_sender)
        assert raced["source"] == "gemini" and raced["layout"]["order"] == "reports_first"

    asyncio.run(exercise())


def test_handoff_citations_and_review_required_visibility(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_MODE", "off")
    with TestClient(create_app(db_path=tmp_path / "desk.db")) as api:
        opening = api.get("/api/queue").json()
        open_handoff = api.post("/api/handoff/DMA-GUL-014:acoustic", params={"snapshot_id": opening["snapshot_id"]}).json()
        pressure_line = next(line for line in open_handoff["lines"] if line["en"].startswith("Pressure feed "))
        assert pressure_line["refs"], "Expected opening pressure/confidence line to cite snapshot evidence"

        b_snap = api.post("/api/replays", json={"scenarios": ["B"]}).json()
        b_handoff = api.post("/api/handoff/DMA-DHN-003:callback", params={"snapshot_id": b_snap["snapshot_id"]}).json()
        assert b_handoff["review_required"] is True
        assert "Human verification required" in b_handoff["next_en"]
        assert "মানব যাচাই" in b_handoff["next_bn"]
        report_line = next(line for line in b_handoff["lines"] if "reports in six hours" in line["en"])
        assert report_line["refs"]
        assert all(b_handoff["references"][i]["kind"] == "Citizen report group" for i in report_line["refs"])

        c_snap = api.post("/api/replays", json={"scenarios": ["C"]}).json()
        tel_handoff = api.post("/api/handoff/DMA-GUL-014:telemetry", params={"snapshot_id": c_snap["snapshot_id"]}).json()
        tel_reports = next(line for line in tel_handoff["lines"] if "reports in six hours" in line["en"])
        assert tel_reports["refs"], "Non-callback telemetry handoff must still cite resolved report groups when count > 0"

        fallback_snap = api.post("/api/outage", json={"component": "ranker"}).json()
        fb_handoff = api.post("/api/handoff/DMA-GUL-014:telemetry", params={"snapshot_id": fallback_snap["snapshot_id"]}).json()
        assert fb_handoff["review_required"] is True
        assert any("Generic safeguard:" in line["en"] for line in fb_handoff["lines"])


def test_map_tiles_bounds_sqlite_fallback_and_partial_order_update(tmp_path, monkeypatch):
    import sqlite3
    from app.service import Desk
    from app.data import Pack
    from app.main import PACK_PATH

    monkeypatch.setenv("NEURAHACK_OSM_TILES", "off")
    with TestClient(create_app(db_path=tmp_path / "desk.db")) as api:
        assert api.get("/api/map-tiles/12/3076/1769.png").status_code == 204
        assert api.get("/api/map-tiles/5/10/10.png").status_code == 204
        assert api.get("/api/map-tiles/12/0/0.png").status_code == 204

    desk = Desk(Pack(PACK_PATH), tmp_path / "resilience.db")
    snap_before = desk.read()
    assert snap_before["entries"]

    def fail_conn():
        raise sqlite3.OperationalError("simulated read failure")

    desk.connection = fail_conn
    assert desk.read()["snapshot_id"] == snap_before["snapshot_id"]

    # Non-closure work_order_update omitting optional closed_at does not fail
    desk2 = Desk(Pack(PACK_PATH), tmp_path / "wo.db")
    def op(state, _):
        desk2.apply(state, {"work_order_update": {"wo_id": "WO-8831", "status": "in_progress", "assignee_role": "field_lead"}}, closure_only=True)
        return state
    updated = desk2.mutate(op)
    assert any(e.get("to") == "in_progress" for e in updated["audit"])
