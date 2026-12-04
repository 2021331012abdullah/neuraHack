"""Transactional replay and human-owned case state."""
from contextlib import contextmanager
from copy import deepcopy
from datetime import UTC, datetime
import json
import logging
import sqlite3
from uuid import uuid4

from prometheus_client import Counter, Histogram

from .data import OPENING, history, stamp
from .intelligence import POLICY, build_queue, eligible_crews


LOGGER = logging.getLogger("neurahack")
EVENTS = Counter("neurahack_events", "Recorded replay and case events", ["kind"])
FUSION_SECONDS = Histogram("neurahack_fusion_seconds", "Time to calculate a versioned queue")
INGEST_ROWS = Counter("neurahack_ingest_rows", "Rows processed by an import", ["source", "outcome"])
FALLBACKS = Counter("neurahack_fallbacks", "Decision snapshots with a degraded component", ["component"])
SNAPSHOT_FORMAT = 8
CSV_SOURCES = {
    "dma_metrics": ("metrics", ("dma_id", "ts"), "ts"),
    "citizen_reports": ("reports", ("report_id",), "ts"),
    "pressure_events": ("pressure", ("event_id",), "ts_start"),
}
WORK_ORDER_ACTIONS = {"suspected_leak": "acoustic", "meter_audit": "billing"}


def log(event, **fields):
    LOGGER.info(json.dumps({"event": event, **fields}, ensure_ascii=False))


class Conflict(ValueError):
    pass


def upsert(rows, incoming, keys):
    key = tuple(incoming[k] for k in keys)
    prior = next((row for row in rows if tuple(row[k] for k in keys) == key), None)
    if prior is None:
        rows.append(incoming)
    elif any(prior.get(field) != value for field, value in incoming.items() if field != "origin"):
        raise Conflict(f"Conflicting record at {key!r}")


def start_work_block(case, entry, crews, reservations, as_of):
    if case["action"] == "acoustic" and (entry is None or entry["review_required"]):
        return "Reverify the current evidence before starting this acoustic survey."
    crew_id = case.get("crew_id")
    if crew_id:
        in_shift = any(c["crew_id"] == crew_id and c["shift_start"] <= as_of < c["shift_end"] for c in crews)
        reserved = any(r["case_id"] == case["id"] and r["crew_id"] == crew_id and r["ended_at"] is None
                       for r in reservations)
        if not in_shift or not reserved:
            return "The crew reservation is unavailable. Escalate and reassign the case."
    return None


class Desk:
    def __init__(self, pack, db_path):
        self.pack = pack
        self.path = db_path
        self._cached_latest = None
        self._cached_history = {}
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS desk (id INTEGER PRIMARY KEY, state TEXT, snapshot TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS snapshots (id TEXT PRIMARY KEY, published_at TEXT NOT NULL, body TEXT NOT NULL)")
            db.execute("BEGIN IMMEDIATE")
            current = db.execute("SELECT state, snapshot FROM desk WHERE id=1").fetchone()
            if current is None:
                state = self.seed()
                db.execute("INSERT INTO desk VALUES (1, '', '')")
                snapshot = self.write(db, state)
                log("baseline_loaded", supplied=sum(map(len, pack.baseline.values())),
                    generated=snapshot["generated_count"])
            else:
                state, snapshot = map(json.loads, current)
                if snapshot.get("format") != SNAPSHOT_FORMAT:
                    db.execute("INSERT OR IGNORE INTO snapshots VALUES (?, ?, ?)",
                               (snapshot["snapshot_id"], stamp(datetime.now(UTC)), current[1]))
                    state["revision"] += 1
                    snapshot = self.write(db, state)
                else:
                    self._remember(snapshot["snapshot_id"], current[1])
            db.commit()

    def _remember(self, snapshot_id, body):
        self._cached_latest = body
        self._cached_history[snapshot_id] = body
        if len(self._cached_history) > 64:
            self._cached_history.pop(next(iter(self._cached_history)))

    @contextmanager
    def connection(self):
        con = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        try:
            yield con
        except BaseException:
            con.rollback()
            raise
        finally:
            con.close()

    def seed(self):
        base = self.pack.baseline
        return {
            "run_id": uuid4().hex[:10], "revision": 0, "as_of": OPENING, "audit": [],
            "metrics": [dict(r, origin="supplied") for r in base["dma_metrics"]] + history(base["dma_metrics"]),
            "reports": deepcopy(base["citizen_reports"]), "orders": deepcopy(base["work_orders"]),
            "pressure": deepcopy(base["pressure_events"]),
            "sensors": [], "quality_events": [], "cases": {}, "reservations": [], "requests": {},
            "report_reviews": {},
            "replays": [], "completed": [], "outage": None, "ingest_status": "ok", "rejects": [],
        }

    def read_body(self, snapshot_id=None):
        try:
            with self.connection() as db:
                if snapshot_id:
                    row = db.execute("SELECT body FROM snapshots WHERE id=?", (snapshot_id,)).fetchone()
                else:
                    row = db.execute("SELECT snapshot FROM desk WHERE id=1").fetchone()
                if row:
                    if snapshot_id:
                        self._cached_history[snapshot_id] = row[0]
                    else:
                        self._cached_latest = row[0]
                    return row[0]
                return None
        except sqlite3.Error as error:
            LOGGER.warning('{"event":"db_read_fallback","error_type":"%s"}', type(error).__name__)
            return self._cached_history.get(snapshot_id) if snapshot_id else self._cached_latest

    def read(self, snapshot_id=None):
        body = self.read_body(snapshot_id)
        return json.loads(body) if body is not None else None

    def revisions(self):
        with self.connection() as db:
            rows = db.execute("SELECT id, published_at FROM snapshots ORDER BY rowid DESC LIMIT 100").fetchall()
        return [{"snapshot_id": key, "published_at": when} for key, when in rows]

    def mutate(self, operation):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            data, snapshot = db.execute("SELECT state,snapshot FROM desk WHERE id=1").fetchone()
            state = json.loads(data)
            updated = operation(state, json.loads(snapshot))
            if updated is None:
                return json.loads(snapshot)
            updated["revision"] += 1
            result = self.write(db, updated, previous=json.loads(snapshot))
            db.commit()
        event = updated["audit"][-1]["kind"] if updated["audit"] else "reset"
        log(event, snapshot_id=result["snapshot_id"], policy_version=POLICY, as_of=result["as_of"])
        if event in {"invalid_ingest", "csv_ingest"}:
            detail = result["audit"][-1]
            source = detail.get("source", "invalid_fixture")
            for outcome in ("accepted", "rejected", "duplicate"):
                INGEST_ROWS.labels(source, outcome).inc(detail.get(outcome, 0))
            for rejection in result["rejects"]:
                log("row_rejected", source=source, **rejection)
        for component in result["unavailable_roles"]:
            FALLBACKS.labels(component).inc()
        EVENTS.labels(event).inc()
        return result

    def write(self, db, state, previous=None):
        with FUSION_SECONDS.time():
            decision = build_queue(state, self.pack.baseline, self.pack.boundaries)
        entries = {entry["id"]: entry for entry in decision["entries"]}
        cases = {}
        for case_id, case in state["cases"].items():
            blocked = (start_work_block(case, entries.get(case_id), self.pack.baseline["crews"],
                                        state["reservations"], state["as_of"])
                       if case["status"] in {"assigned", "acknowledged"} else None)
            cases[case_id] = dict(case, work_block=blocked)
            if case_id in entries:
                entries[case_id]["case"] = cases[case_id]
        ingest_status = state["ingest_status"]
        if ingest_status == "ok" and any(area["pressure"]["status"] in {"stale", "offline"} or
                                         area["temporal"]["latest"] is None for area in decision["areas"]):
            ingest_status = "degraded"
        snapshot = {
            **decision, "snapshot_id": f'{state["run_id"]}-{state["revision"]}',
            "format": SNAPSHOT_FORMAT, "published_at": stamp(datetime.now(UTC)),
            "boundaries": self.pack.boundaries,
            "policy_version": POLICY, "as_of": state["as_of"], "replays": state["replays"],
            "ingest_status": ingest_status, "audit": state["audit"], "rejects": state["rejects"],
            "cases": cases, "outage": state["outage"], "baseline_counts": {
                key: len(value) for key, value in self.pack.baseline.items()
            }, "generated_count": sum(r["origin"] == "generated" for r in state["metrics"]),
        }
        snapshot["changes"] = []
        if previous and previous["snapshot_id"].split("-")[0] == state["run_id"]:
            prior = {e["id"]: e for e in previous["entries"]}
            for r in decision["entries"]:
                old = prior.pop(r["id"], None)
                if old is None or (r["rank"], r["score"], r["confidence"]) != (old["rank"], old["score"], old["confidence"]):
                    snapshot["changes"].append({"id": r["id"], "name": r["name"], "action": r["title"],
                                                "before": old["rank"] if old else None, "after": r["rank"],
                                                "confidence_before": old["confidence"] if old else None,
                                                "confidence_after": r["confidence"], "reason": r["reason"]})
            for old in prior.values():
                snapshot["changes"].append({"id": old["id"], "name": old["name"], "action": old["title"],
                                            "before": old["rank"], "after": None, "confidence_before": old["confidence"],
                                            "confidence_after": None, "reason": "The latest evidence removed this action from the queue."})
        body = json.dumps(snapshot, ensure_ascii=False)
        db.execute("UPDATE desk SET state=?,snapshot=? WHERE id=1",
                   (json.dumps(state, ensure_ascii=False), body))
        db.execute("INSERT INTO snapshots VALUES (?, ?, ?)",
                   (snapshot["snapshot_id"], snapshot["published_at"], body))
        self._remember(snapshot["snapshot_id"], body)
        return snapshot

    def reset(self):
        return self.mutate(lambda *_: self.seed())

    def invalid(self):
        rejects = []
        accepted = self.pack.csv("samples/invalid_ingest.csv", "dma_metrics", rejects)
        def operation(state, _):
            state["rejects"] = rejects
            state["audit"].append({"kind": "invalid_ingest", "at": state["as_of"],
                                   "accepted": len(accepted), "rejected": len(rejects)})
            return state
        return self.mutate(operation)

    def ingest(self, source, contents):
        rejects = []
        records = self.pack.csv_text(contents, source, source, rejects, numbered=True)
        collection, keys, observed_field = CSV_SOURCES[source]

        def operation(state, _):
            accepted = duplicate = 0
            rows = state.setdefault(collection, deepcopy(self.pack.baseline.get(source, [])))
            indexed = {tuple(row.get(key) for key in keys): row for row in rows}
            for line, record in records:
                key = tuple(record[k] for k in keys)
                existing = indexed.get(key)
                if existing is not None:
                    schema = self.pack.validators[source].schema["properties"]
                    canonical = {field: existing[field] for field in schema if field != "ground_truth_tag" and field in existing}
                    if record == canonical:
                        duplicate += 1
                    else:
                        rejects.append({"row": line, "code": "record_conflict", "field": ",".join(keys)})
                    continue
                if collection == "metrics":
                    record["origin"] = "uploaded"
                    record["ingested_at"] = stamp(datetime.now(UTC))
                rows.append(record)
                indexed[key] = record
                state["as_of"] = max(state["as_of"], record[observed_field])
                accepted += 1
            state["rejects"] = sorted(rejects, key=lambda row: row["row"])
            state["audit"].append({"kind": "csv_ingest", "source": source, "at": state["as_of"],
                                   "accepted": accepted, "duplicate": duplicate, "rejected": len(rejects)})
            return state

        return self.mutate(operation)

    def outage(self, component):
        def operation(state, _):
            if state["outage"] == component:
                return None
            state["outage"] = component
            state["audit"].append({"kind": "component_status", "at": state["as_of"],
                                   "component": component or "restored"})
            return state
        return self.mutate(operation)

    def review_reports(self, dma_id, payload):
        def operation(state, snapshot):
            pair = sorted(payload["reports"])
            reviews = state.setdefault("report_reviews", {})
            key = json.dumps([dma_id, *pair])
            if key in reviews:
                if reviews[key]["decision"] == payload["decision"]:
                    return None
                raise Conflict("This report pair already has a recorded decision.")
            if payload["snapshot_id"] != snapshot["snapshot_id"]:
                raise Conflict("The report groups have changed. Refresh before reviewing this pair.")
            area = next((area for area in snapshot["areas"] if area["dma_id"] == dma_id), None)
            if area is None or not any(sorted(item["reports"]) == pair for item in area["reports"]["possible_duplicates"]):
                raise Conflict("This pair is no longer awaiting review.")
            review = {"dma_id": dma_id, "reports": pair, "decision": payload["decision"]}
            reviews[key] = review
            state["audit"].append({"kind": "report_review", "at": state["as_of"], **review,
                                   "actor": payload["actor"], "evidence_snapshot": snapshot["snapshot_id"]})
            return state
        return self.mutate(operation)

    def replay(self, codes, closure_only=False):
        bundles = [(code, self.pack.scenario(code)) for code in dict.fromkeys(codes)]
        def operation(state, _):
            changed = False
            for code, bundle in bundles:
                step = f"{code}:closure" if closure_only else code
                if code in state["completed"] or step in state["completed"]:
                    continue
                self.apply(state, bundle, closure_only)
                state["completed"].append(step)
                if code not in state["replays"]:
                    state["replays"].append(code)
                state["audit"].append({"kind": "replay", "at": state["as_of"], "scenario": step})
                changed = True
            return state if changed else None
        return self.mutate(operation)

    def apply(self, state, bundle, closure_only):
        if order_update := bundle.get("work_order_update"):
            order = next((r for r in state["orders"] if r["wo_id"] == order_update["wo_id"]), None)
            if order is None:
                raise Conflict("The referenced work order is unavailable.")
            if any(order.get(key) != value for key, value in order_update.items()):
                when = order_update.get("closed_at") or state["as_of"]
                previous_status = order["status"]
                order.update(order_update)
                state["as_of"] = max(state["as_of"], when)
                for case_id, case in state["cases"].items():
                    if (case.get("wo_id") == order["wo_id"]
                            and case["action"] == WORK_ORDER_ACTIONS.get(order["type"])
                            and case["status"] != "closed"):
                        case.update(status=order["status"], updated_at=when)
                        self.release(state, case_id, when)
                state["audit"].append({"kind": "work_order_update", "at": when, "wo_id": order["wo_id"],
                                       "from": previous_status, "to": order["status"],
                                       "resolution": order.get("resolution_code"), "notes": order.get("notes"),
                                       "assignee_role": order.get("assignee_role")})
        if closure_only:
            return
        for row in bundle.get("dma_metrics", []):
            state["as_of"] = max(state["as_of"], row["ts"])
            upsert(state["metrics"], dict(row, origin="scenario"), ("dma_id", "ts"))
        for row in bundle.get("citizen_reports", []):
            state["as_of"] = max(state["as_of"], row["ts"])
            upsert(state["reports"], row, ("report_id",))
        if "pressure_feed_status" in bundle:
            status = bundle["pressure_feed_status"]
            state["ingest_status"] = status["global_ingest_status"]
            state["sensors"] = status["sensors"]
            state["quality_events"] = status["dma_metric_overlay"]
            event_times = [event["ts"] for event in state["quality_events"]]
            event_times.extend(sensor["last_live_at"] for sensor in state["sensors"])
            state["as_of"] = max([state["as_of"], *event_times])

    @staticmethod
    def release(state, case_id, when):
        for reservation in state["reservations"]:
            if reservation["case_id"] == case_id and reservation["ended_at"] is None:
                reservation["ended_at"] = max(when, reservation["started_at"])

    def transition(self, case_id, payload):
        def operation(state, snapshot):
            request = payload["request_id"]
            audit_input = {**payload, "case_id": case_id}
            if request in state["requests"]:
                if state["requests"][request] != audit_input:
                    raise Conflict("This request ID is already associated with a different transition.")
                return None
            if payload.get("snapshot_id") and payload["snapshot_id"] != snapshot["snapshot_id"]:
                raise Conflict("The decision changed. Refresh before recording a transition.")
            entry = next((row for row in snapshot["entries"] if row["id"] == case_id), None)
            case = state["cases"].get(case_id)
            if entry is None and case is None:
                raise Conflict("The decision is unavailable.")
            current = case["status"] if case else "open"
            action = payload["action"]
            states = {"assign": ({"open", "escalated"}, "assigned"),
                      "acknowledge": ({"assigned"}, "acknowledged"),
                      "act": ({"acknowledged"}, "in_progress"),
                      "escalate": ({"open", "assigned", "acknowledged", "in_progress"}, "escalated"),
                      "close": ({"acknowledged", "in_progress", "escalated"}, "closed")}
            allowed, target = states[action]
            if current not in allowed:
                raise Conflict(f"A case in {current} cannot take the {action} transition.")
            if case is None:
                case = {"id": case_id, "dma_id": entry["dma_id"], "name": entry["name"], "title": entry["title"],
                        "action": entry["action"], "wo_id": entry["wo_id"],
                        "next_step": entry["next_step"], "owner": payload["actor"], "crew_id": None}
                state["cases"][case_id] = case
            if action == "act":
                blocked = start_work_block(case, entry, self.pack.baseline["crews"],
                                           state["reservations"], state["as_of"])
                if blocked:
                    raise Conflict(blocked)
            if action == "assign":
                crew = payload.get("crew_id")
                if case["action"] == "acoustic" or crew:
                    available = eligible_crews(self.pack.baseline["crews"], state["reservations"], state["as_of"],
                                               entry["crew_skill"] if entry else None)
                    if not entry or crew not in available or crew not in entry["eligible_crews"]:
                        raise Conflict("Select a crew currently eligible for this action.")
                    state["reservations"].append({"case_id": case_id, "crew_id": crew,
                                                  "started_at": state["as_of"], "ended_at": None})
                case.update(owner=payload["actor"], crew_id=crew, recipient=crew or payload["actor"])
            if target in {"escalated", "closed"}:
                self.release(state, case_id, state["as_of"])
            case.update(status=target, updated_at=state["as_of"])
            linked = next((o for o in state["orders"] if o["wo_id"] == case.get("wo_id")), None)
            if (linked and linked["status"] != "closed" and target != "acknowledged"
                    and case["action"] == WORK_ORDER_ACTIONS.get(linked["type"])):
                linked["status"] = target
                if target == "closed":
                    linked["closed_at"] = state["as_of"]
            state["requests"][request] = audit_input
            evidence = None
            if entry:
                area = next(row for row in snapshot["areas"] if row["dma_id"] == case["dma_id"])
                temporal = area["temporal"]
                reading = temporal["latest"] or {}
                evidence = {
                    "score": entry["score"], "rank": entry["rank"], "reason": entry["reason"],
                    "confidence": entry["confidence"], "contributions": entry["contributions"],
                    "pressure_status": area["pressure"]["status"],
                    "metric_observed_at": reading.get("ts"), "balance_gap": temporal["gap"],
                    "night_flow": reading.get("night_flow_kl_h"), "policy_version": POLICY,
                }
            state["audit"].append({"kind": "case_transition", "at": state["as_of"], "case_id": case_id,
                                   "wo_id": case["wo_id"], "actor": payload["actor"], "from": current,
                                   "to": target, "reason": payload["reason"], "owner": case["owner"],
                                   "crew_id": case["crew_id"], "evidence_snapshot": snapshot["snapshot_id"],
                                   "evidence": evidence})
            return state
        return self.mutate(operation)
