from collections import OrderedDict
from contextlib import asynccontextmanager
import csv
import logging
import math
import os
from pathlib import Path
from time import perf_counter
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import httpx
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, ConfigDict, Field

from .comparison import compare
from .evaluation import grade, questions
from .handoff import make_handoff
from .data import Pack
from .service import Conflict, Desk


ROOT = Path(__file__).resolve().parent.parent
PACK_PATH = ROOT / "data" / "Data_Pack.zip"
ROUTE_SECONDS = Histogram("neurahack_queue_seconds", "Queue response preparation time")
HANDOFFS = Counter("neurahack_handoffs", "Snapshot handoffs by renderer and selected model", ["source", "model"])
HANDOFF_SECONDS = Histogram("neurahack_handoff_seconds", "Validated handoff response time")
Scenario = Literal["A", "B", "C", "D", "E"]


class Replay(BaseModel):
    scenarios: list[Scenario] = Field(min_length=1, max_length=5)
    closure_only: bool = False


class Outage(BaseModel):
    component: Literal["ranker", "citizen", "matcher"] | None = None


class ImportCSV(BaseModel):
    source: Literal["dma_metrics", "citizen_reports", "pressure_events"]
    contents: str = Field(min_length=1, max_length=262144)


class ReportReview(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    reports: tuple[str, str]
    decision: Literal["merge", "separate"]
    actor: str = Field(min_length=1, max_length=80)
    snapshot_id: str = Field(min_length=1, max_length=100)


class BlindLabels(BaseModel):
    reviewer: str = Field(min_length=1, max_length=80, pattern=r"\S")
    labels: dict[str, Literal["repost", "independent", "different", "uncertain"]]


class Transition(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    action: Literal["assign", "acknowledge", "act", "escalate", "close"]
    actor: str = Field(min_length=1, max_length=80)
    reason: str = Field(min_length=1, max_length=300)
    request_id: str = Field(min_length=1, max_length=100)
    crew_id: str | None = None
    snapshot_id: str | None = None


def create_app(pack_path=None, db_path=None):
    @asynccontextmanager
    async def lifespan(app):
        logging.getLogger("neurahack").setLevel(logging.INFO)
        if not logging.getLogger("neurahack").handlers:
            logging.getLogger("neurahack").addHandler(logging.StreamHandler())
        path = Path(pack_path or os.getenv("NEURAHACK_PACK", PACK_PATH))
        database = Path(db_path or os.getenv("NEURAHACK_DB", ROOT / "state" / "desk.sqlite3"))
        app.state.desk = Desk(Pack(path), database)
        yield

    app = FastAPI(title="NeuraHack Water Operations", lifespan=lifespan)
    app.mount("/static", StaticFiles(directory=ROOT / "app/static"), name="static")
    templates = Jinja2Templates(directory=ROOT / "app/templates")

    @app.exception_handler(Conflict)
    async def conflict(_request, error):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=409, content={"detail": str(error)})

    @app.get("/", include_in_schema=False)
    def index(request: Request):
        return templates.TemplateResponse(request=request, name="index.html")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    tile_cache: OrderedDict[tuple[int, int, int], bytes] = OrderedDict()

    @app.get("/api/map-tiles/{z}/{x}/{y}.png", include_in_schema=False)
    async def map_tile(z: int, x: int, y: int):
        if os.getenv("NEURAHACK_OSM_TILES", "on").lower() == "off" or not (10 <= z <= 17):
            return Response(status_code=204)
        n = 1 << z
        if not (0 <= x < n and 0 <= y < n):
            return Response(status_code=204)
        lon = (x + 0.5) / n * 360.0 - 180.0
        lat = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * (y + 0.5) / n))))
        if not (23.45 <= lat <= 24.10 and 90.10 <= lon <= 90.70):
            return Response(status_code=204)
        key = (z, x, y)
        if key in tile_cache:
            tile_cache.move_to_end(key)
            return Response(tile_cache[key], media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})
        try:
            async with httpx.AsyncClient(timeout=2.5, follow_redirects=False) as client:
                r = await client.get(
                    f"https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                    headers={"User-Agent": "NeuraHack-WaterOps/1.0 (https://github.com/2021331012abdullah/neuraHack)"},
                )
            if r.status_code == 200 and r.content.startswith(b"\x89PNG"):
                tile_cache[key] = r.content
                if len(tile_cache) > 256:
                    tile_cache.popitem(last=False)
                return Response(r.content, media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})
        except httpx.HTTPError:
            pass
        return Response(status_code=204)

    @app.get("/ready")
    def ready():
        snapshot = app.state.desk.read()
        return {"ready": True, "build": "desk-v4.1", "matchers": sorted({a["reports"]["matcher"] for a in snapshot["areas"] if a["reports"].get("matcher")}), "ingest_status": snapshot["ingest_status"], "outage": snapshot["outage"]}

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.get("/api/queue")
    def queue(snapshot_id: str | None = None):
        start = perf_counter()
        try:
            body = app.state.desk.read_body(snapshot_id)
            if body is None:
                raise HTTPException(404, "Snapshot unavailable")
            return Response(body, media_type="application/json")
        finally:
            ROUTE_SECONDS.observe(perf_counter() - start)

    @app.get("/api/decisions/{key}")
    def decision(key: str, snapshot_id: str | None = None):
        snapshot = app.state.desk.read(snapshot_id)
        if snapshot is None:
            raise HTTPException(404, "Snapshot unavailable")
        action = next((row for row in snapshot["entries"] if row["id"] == key), None)
        if action is None:
            raise HTTPException(404, "Decision unavailable")
        area = next(area for area in snapshot["areas"] if area["dma_id"] == action["dma_id"])
        return {"snapshot_id": snapshot["snapshot_id"], "decision": action, "evidence": area}

    @app.get("/api/comparison")
    def comparison(before: str, after: str):
        snapshots = [app.state.desk.read(key) for key in (before, after)]
        if any(s is None for s in snapshots):
            raise HTTPException(404, "Snapshot unavailable")
        return compare(*snapshots)

    @app.post("/api/handoff/{key}")
    async def handoff(key: str, snapshot_id: str):
        saved = app.state.desk.read(snapshot_id)
        if saved is None:
            raise HTTPException(404, "Snapshot unavailable")
        try:
            with HANDOFF_SECONDS.time():
                result = await make_handoff(saved, key)
            generation = result["generation"]
            HANDOFFS.labels(generation["source"], generation["model"] or "local").inc()
            return result
        except KeyError:
            raise HTTPException(404, "Case unavailable")

    @app.get("/api/benchmarks/scenario-b")
    def masked_benchmark():
        return Response((ROOT / "data/onnx_v4/scenario_b_benchmark.json").read_bytes(), media_type="application/json")

    @app.get("/api/benchmarks/roles")
    def role_ablation():
        return Response((ROOT / "data/role_ablation.json").read_bytes(), media_type="application/json")

    @app.get("/api/evaluation")
    def blind_questions():
        return questions()

    @app.post("/api/evaluation")
    def blind_score(body: BlindLabels):
        try:
            return grade(app.state.desk, body.reviewer.strip(), body.labels)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        except RuntimeError as exc:
            raise HTTPException(503, str(exc)) from None

    @app.post("/api/replays")
    def replay(body: Replay):
        if body.closure_only and body.scenarios != ["E"]:
            raise HTTPException(422, "Closure-only replay applies to scenario E.")
        return app.state.desk.replay(body.scenarios, body.closure_only)

    @app.get("/api/snapshots")
    def snapshots():
        return app.state.desk.revisions()

    @app.get("/api/audit")
    def audit(snapshot_id: str | None = None, download: bool = False):
        snapshot = app.state.desk.read(snapshot_id)
        if snapshot is None:
            raise HTTPException(404, "Snapshot unavailable")
        from fastapi.responses import JSONResponse
        headers = {"Content-Disposition": f'attachment; filename="neurahack-audit-{snapshot["snapshot_id"]}.json"'} if download else None
        return JSONResponse({key: snapshot[key] for key in ("snapshot_id", "as_of", "policy_version", "cases", "audit")},
                            headers=headers)

    @app.post("/api/ingest")
    def ingest(body: ImportCSV):
        try:
            return app.state.desk.ingest(body.source, body.contents)
        except (csv.Error, ValueError):
            raise HTTPException(422, "A CSV file with a unique header and valid CSV syntax is required.") from None

    @app.post("/api/reports/{dma_id}/reviews")
    def review_reports(dma_id: str, body: ReportReview):
        return app.state.desk.review_reports(dma_id, body.model_dump(mode="json"))

    @app.post("/api/reset")
    def reset():
        return app.state.desk.reset()

    @app.post("/api/invalid-ingest")
    def invalid_ingest():
        return app.state.desk.invalid()

    @app.post("/api/outage")
    def outage(body: Outage):
        return app.state.desk.outage(body.component)

    @app.post("/api/cases/{key}/transitions")
    def transition(key: str, body: Transition):
        return app.state.desk.transition(key, body.model_dump())

    return app


app = create_app()
