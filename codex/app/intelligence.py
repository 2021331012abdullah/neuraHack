"""Four evidence roles and the versioned action policy."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from heapq import nsmallest
import logging
from statistics import median
import re
import unicodedata

from .matcher import score_window

from .data import OPENING, gap, time
from .diagnostics import compute_diagnostics, empty_diagnostics


POLICY = "1.0.2"
DEGRADED_METRIC_FLAGS = {"stale", "estimated", "interpolated"}
PRESSURE_SEVERITY = {"live": 0, "stale": 1, "offline": 2}
MAX_REPORT_CANDIDATES = 80
ACTIONS = {
    "acoustic": ("Acoustic survey", "Verify the suspected loss with an acoustic survey.", "acoustic_survey"),
    "verify": ("Verify field reading", "Check the meter or request a field reading.", "pressure_survey"),
    "billing": ("Meter and billing review", "Reconcile the billing batch with the incoming meter readings.", "meter_audit"),
    "callback": ("Service callback", "Contact residents to verify the location, timing and symptoms.", None),
    "telemetry": ("Verify telemetry", "Confirm feed health and obtain a current field reading.", None),
    "demand": ("Monitor demand", "Check whether the demand increase persists.", None),
    "recovery": ("Monitor recovery", "Review the next daily observation before relying on the recovery trend.", None),
    "review": ("Review open work", "Inspect the open case and verify the evidence with its owner.", None),
}
WEIGHTS = {"evidence": .40, "impact": .25, "sla": .20, "age": .15}
LOGGER = logging.getLogger("neurahack")


def degraded_meter(row):
    if not row:
        return False
    return bool(DEGRADED_METRIC_FLAGS.intersection(row.get("data_quality_flags", ())) or
                DEGRADED_METRIC_FLAGS.intersection(row.get("quality_overlay", ())))


def temporal(rows):
    rows = sorted(rows, key=lambda row: row["ts"])
    daily, eligible, outcomes = {}, [], {}
    for row in rows:
        if row["ts"][11:] != "00:00:00Z":
            continue
        day = date.fromisoformat(row["ts"][:10])
        window = [prior for prior in eligible if date.fromisoformat(prior["ts"][:10]) >= day - timedelta(days=28)
                  and (not prior.get("quality_effective_at") or prior["quality_effective_at"] > row["ts"])]
        result = compare(row, window)
        outcomes[day] = result
        daily[day] = row
        if row["data_quality_flags"] == ["ok"] and not (result["high_flow"] or result["high_gap"]):
            eligible.append(row)
    if not rows:
        return dict(compare(None, []), series=[], previous=None, supplied_rows=0,
                    persistent=False, demand=False, billing=False, discrepancy=False,
                    diagnostics=empty_diagnostics())
    current = rows[-1]
    day = date.fromisoformat(current["ts"][:10])
    prior = [r for r in eligible if day - timedelta(days=28) <= date.fromisoformat(r["ts"][:10]) < day
             and (not r.get("quality_effective_at") or r["quality_effective_at"] > current["ts"])]
    result = compare(current, prior)
    previous_day = day - timedelta(days=1)
    previous = daily.get(previous_day)
    previous_result = outcomes.get(previous_day, {})
    result["persistent"] = any(result[key] and previous_result.get(key) for key in ("high_flow", "high_gap"))
    result["demand"] = demand_growth(current, previous) if previous else False
    result["billing"] = "billing_batch" in current["data_quality_flags"]
    result["discrepancy"] = result["gap"] is not None and result["gap"] < 0
    supplied = [r for r in rows if r["origin"] != "generated"]
    result["series"] = [dict(row, balance_gap=gap(row)) for row in rows]
    result["previous"] = previous
    result["supplied_rows"] = len(supplied)
    result["diagnostics"] = compute_diagnostics(current, prior, daily, result["flow_baseline"])
    return result


def compare(row, history):
    def stat(values, fraction, floor):
        values = [v for v in values if v is not None]
        if len(values) < 7:
            return None, None
        mid = median(values)
        return round(mid, 4), round(max(abs(mid) * fraction, floor, 3 * median(abs(v-mid) for v in values)), 4)
    flow_base, flow_cut = stat([r["night_flow_kl_h"] for r in history], .10, 1)
    gap_base, gap_cut = stat([gap(r) for r in history], .25, 10)
    balance = gap(row) if row else None
    delta_flow = round(row["night_flow_kl_h"] - flow_base, 4) if row and flow_base is not None else None
    delta_gap = round(balance - gap_base, 4) if balance is not None and gap_base is not None else None
    return {
        "latest": row, "gap": balance, "flow_baseline": flow_base, "gap_baseline": gap_base,
        "flow_threshold": flow_cut, "gap_threshold": gap_cut,
        "delta_flow": delta_flow, "delta_gap": delta_gap,
        "high_flow": delta_flow is not None and delta_flow >= flow_cut,
        "high_gap": delta_gap is not None and delta_gap >= gap_cut,
        "flat": delta_flow is not None and delta_gap is not None
                and abs(delta_flow) < flow_cut and abs(delta_gap) < gap_cut
                and row["data_quality_flags"] == ["ok"],
        "baseline_supplied": sum(r["origin"] != "generated" for r in history),
        "baseline_generated": sum(r["origin"] == "generated" for r in history),
    }


def demand_growth(current, previous):
    if (gap(current) is None or gap(previous) is None or previous["data_quality_flags"] != ["ok"]
            or degraded_meter(current) or degraded_meter(previous)):
        return False
    def rate(key):
        old = previous[key]
        return (current[key] - old) / old if old else 0
    return (rate("inflow_kl") >= .05 and rate("metered_consumption_kl") >= .05
            and abs(rate("night_flow_kl_h")) < .05
            and abs(gap(current) - gap(previous)) <= max(5, .15 * abs(gap(previous))))


def hydraulic(events, replayed_sensors, replayed_at, starter_event_ids, as_of):
    events = [e for e in events if e["ts_start"] <= as_of]
    reports = defaultdict(list)
    last_live = {}
    for sensor in replayed_sensors:
        key = sensor["sensor_id"]
        reports[key].append((replayed_at, sensor["feed_status"], None))
        last_live[key] = sensor["last_live_at"]
    for event in events:
        if status := event.get("feed_status"):
            key, observed = event.get("sensor_id"), event["ts_start"]
            reports[key].append((observed, status, event["event_id"]))
            if status == "live":
                last_live[key] = max(observed, last_live.get(key, ""))

    sensors, states, last_degraded = [], {}, {}
    for key, observations in reports.items():
        observed, status, event_id = max(observations, key=lambda row: (
            row[0], PRESSURE_SEVERITY[row[1]], row[2] is None, row[2] or ""))
        last_degraded[key] = max((at for at, feed, _ in observations if feed != "live"), default="")
        # A historical starter event can support an investigation without declaring a live feed.
        if status == "live" and event_id in starter_event_ids and not last_degraded[key]:
            continue
        states[key] = status
        live_at = last_live.get(key)
        age_minutes = int((time(as_of) - time(live_at)).total_seconds() / 60) if live_at else None
        sensors.append({"sensor_id": key, "feed_status": status, "last_live_at": live_at,
                        "age_minutes": age_minutes, "observed_at": observed, "event_id": event_id})
    sensors.sort(key=lambda s: (s["last_live_at"] or "", s["sensor_id"] or ""), reverse=True)
    newest = max(events, key=lambda e: (e["ts_start"], e["event_id"]), default=None)
    if newest:
        newest = dict(newest, active=not newest.get("ts_end") or newest["ts_end"] > as_of)
    corroborating = max((e for e in events if e["severity"] in {"medium", "high"}
                         and e.get("feed_status") == "live"
                         and states.get(e.get("sensor_id"), "live") == "live"
                         and e["ts_start"] > last_degraded.get(e.get("sensor_id"), "")
                         and (not e.get("ts_end") or e["ts_end"] > as_of)
                         and time(as_of) - time(e["ts_start"]) <= timedelta(hours=6)),
                        key=lambda e: (e["ts_start"], e["event_id"]), default=None)
    state = max(states.values(), key=PRESSURE_SEVERITY.get, default="unknown")
    return {"status": state, "sensors": sensors, "event": newest,
            "corroborates": corroborating is not None, "corroborating_event": corroborating}


def normalize(value):
    value = unicodedata.normalize("NFC", value).casefold().translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
    return " ".join("".join(" " if unicodedata.category(c)[0] in "PS" else c for c in value).split())


def polygon_contains(x, y, ring):
    inside = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            inside = not inside
    return inside


def polygon_matches(row, boundaries):
    x, y = row.get("lon"), row.get("lat")
    if x is None or y is None:
        return set()
    matches = set()
    for feature in boundaries["features"]:
        shape = feature["geometry"]
        polygons = shape["coordinates"] if shape["type"] == "MultiPolygon" else [shape["coordinates"]]
        if any(polygon_contains(x, y, rings[0]) and
               all(not polygon_contains(x, y, hole) for hole in rings[1:]) for rings in polygons):
            matches.add(feature["properties"]["dma_id"])
    return matches


def citizen(reports, gazetteer, as_of, boundaries=None, reviews=(), force_lexical=False):
    aliases = defaultdict(set)
    for place in gazetteer:
        for alias in [place["landmark"], *place["aliases"].split("|")]:
            aliases[normalize(alias)].add(place["dma_id"])
    recent = [dict(r) for r in reports if time(as_of) - timedelta(hours=6) <= time(r["ts"]) <= time(as_of)]
    by_dma = defaultdict(list)
    unresolved = []
    for row in recent:
        text = normalize(row["text"])
        landmark = normalize(row.get("landmark") or "")
        matches = [(len(alias), ids) for alias, ids in aliases.items()
                   if alias == landmark or f" {alias} " in f" {text} "]
        longest = max((length for length, _ in matches), default=0)
        candidates = set().union(*(ids for length, ids in matches if length == longest))
        hint = row.get("dma_id_hint")
        spatial = polygon_matches(row, boundaries) if boundaries else set()
        location = ({hint} if hint else set()) | candidates | spatial
        if len(location) > 1:
            unresolved.append(dict(row, review_reason="Conflicting location evidence"))
            continue
        dma = next(iter(location), None)
        if not dma:
            unresolved.append(dict(row, review_reason="Location needs verification"))
            continue
        issue = "unclear"
        if "জলাবদ্ধতা" in text or "waterlogging" in text:
            issue = "drainage ambiguity"
        elif any(token in text for token in ("চাপ", "পানি নেই", "পানি আসে না", "pressure", "no water", "line dry", "pani kom", "trickle")):
            issue = "water service"
        method = "DMA hint" if hint else "gazetteer" if candidates else "supplied boundary"
        by_dma[dma].append(dict(row, location_method=method, issue=issue))
    resolved = {dma: group_reports(rows, [r for r in reviews if r["dma_id"] == dma], force_lexical)
                for dma, rows in by_dma.items()}
    return resolved, unresolved


def group_reports(rows, reviews=(), force_lexical=False):
    rows = sorted(rows, key=lambda row: (row["ts"], row["report_id"]))
    index = {r["report_id"]: r for r in rows}
    groups = defaultdict(list)
    for row in rows:
        key = row["report_id"]
        seen = []
        while index[key].get("duplicate_of") in index and key not in seen:
            seen.append(key)
            key = index[key]["duplicate_of"]
        if key in seen:
            key = min(seen[seen.index(key):])
        groups[key].append(row["report_id"])
    normalized = [normalize(r["text"]) or "?" for r in rows]
    explicit_links = len(rows) - len(groups)
    accepted_links = []
    judgments = {tuple(sorted(review["reports"])): review["decision"] for review in reviews}
    separate = {pair for pair, decision in judgments.items() if decision == "separate"}
    roots = {key: root for root, items in groups.items() for key in items}

    def blocked(first, second):
        return any({roots.get(a), roots.get(b)} == {first, second} for a, b in separate)

    for pair, decision in judgments.items():
        if decision != "merge" or not all(key in index for key in pair):
            continue
        first, second = (roots[key] for key in pair)
        if first != second and not blocked(first, second):
            merged = groups.pop(second)
            groups[first].extend(merged)
            roots.update(dict.fromkeys(merged, first))
            accepted_links.append(list(pair))
    scores_for, threshold, method, fallback = score_window(rows, normalized, force_lexical)
    def candidate_matches():
        start = 0
        times = [time(row["ts"]) for row in rows]
        window = timedelta(minutes=45)
        for end, row in enumerate(rows):
            while times[end] - times[start] > window:
                start += 1
            if start == end:
                continue
            for offset, score in scores_for(start, end):
                pair = tuple(sorted((row["report_id"], rows[start + offset]["report_id"])))
                first, second = (roots[key] for key in pair)
                if score >= threshold and pair not in judgments and first != second and not blocked(first, second):
                    yield float(score), pair

    matches = nsmallest(MAX_REPORT_CANDIDATES, candidate_matches(), key=lambda match: (-match[0], match[1]))
    candidates = [{"reports": list(pair), "similarity": round(score, 4), "matcher": method} for score, pair in matches]
    return {"raw": len(rows), "groups": dict(groups), "channels": dict(Counter(r["channel"] for r in rows)),
            "explicit_links": explicit_links, "reviewed_links": accepted_links,
            "service_groups": sum(any(index[k]["issue"] == "water service" for k in g) for g in groups.values()),
            "matcher": method, "matcher_fallback": fallback, "threshold": threshold,
            "possible_duplicates": candidates, "items": rows}


NO_REPORTS = {"raw": 0, "groups": {}, "channels": {}, "explicit_links": 0, "reviewed_links": [],
              "service_groups": 0, "possible_duplicates": [], "items": []}


def crew_capacity(crews, reservations, as_of):
    roster = []
    for crew in crews:
        jobs = [r for r in reservations if r["crew_id"] == crew["crew_id"]]
        used = sum(crew["shift_start"] <= r["started_at"] < crew["shift_end"] for r in jobs)
        capacity = crew.get("max_jobs_per_shift", 1)
        active = next((r["case_id"] for r in jobs if r["ended_at"] is None), None)
        if not crew["shift_start"] <= as_of < crew["shift_end"] or crew["status"] == "off_shift":
            status = "off_shift"
        elif crew["status"] != "available":
            status = "roster_busy"
        elif active is not None:
            status = "assigned"
        elif used >= capacity:
            status = "capacity_reached"
        else:
            status = "available"
        roster.append({**crew, "availability": status, "active_case_id": active,
                       "jobs_used": used, "capacity": capacity, "remaining": max(0, capacity - used)})
    return roster


def crews_for_skill(roster, skill):
    return [c["crew_id"] for c in roster if c["crew_type"] == skill and c["availability"] == "available"]


def eligible_crews(crews, cases, as_of, skill):
    return crews_for_skill(crew_capacity(crews, cases, as_of), skill)


def decision_references(area, action, order, sla, as_of):
    references = []

    def add(kind, record_id, usage, record, fields, at=None):
        references.append({"kind": kind, "id": record_id, "usage": usage, "at": at,
                           "fields": {name: record[name] for name in fields if name in record}})

    dma = area["dma_id"]
    temporal, pressure, reports = area["temporal"], area["pressure"], area["reports"]
    reading = temporal["latest"]
    metric_fields = ("metered_consumption_kl", "inflow_kl", "night_flow_kl_h", "data_quality_flags", "origin")
    if reading:
        add("Meter observation", f'{dma}/{reading["ts"]}', "Latest reading for this area",
            {**reading, "water_balance_gap_kl": temporal["gap"]}, (*metric_fields, "water_balance_gap_kl"), reading["ts"])
        if reading.get("quality_overlay"):
            effective = reading["quality_effective_at"]
            add("Metric quality update", f"{dma}/{effective}", "Flags applied to the retained meter observation",
                {"effective_flags": reading["quality_overlay"], "observed_at": reading["ts"]},
                ("effective_flags", "observed_at"), effective)
    if action == "demand" and (prior := temporal["previous"]):
        add("Meter observation", f'{dma}/{prior["ts"]}', "Previous observation used for the demand comparison",
            prior, metric_fields, prior["ts"])
    if event := pressure["corroborating_event"] or pressure["event"]:
        corroborated = pressure["corroborates"] and pressure["status"] not in {"stale", "offline"} and not degraded_meter(reading)
        add("Pressure event", event["event_id"],
            "Recent corroborating event" if corroborated else "Recorded pressure event for context",
            event, ("sensor_id", "severity", "pressure_kpa", "ts_start", "ts_end", "feed_status"), event["ts_start"])
    for sensor in pressure["sensors"]:
        add("Pressure feed status", sensor["sensor_id"] or sensor["event_id"], "Latest status for this sensor",
            sensor, ("sensor_id", "feed_status", "last_live_at", "age_minutes", "event_id"), sensor["observed_at"])
    if action in {"callback", "acoustic"}:
        items = {item["report_id"]: item for item in reports["items"]}
        for group_id, ids in reports["groups"].items():
            service = [items[key] for key in ids if items[key]["issue"] == "water service"]
            if service:
                add("Citizen report group", group_id, "Resolved water-service reports",
                    {"report_ids": ids, "channels": sorted({items[key]["channel"] for key in ids}),
                     "location_methods": sorted({items[key]["location_method"] for key in ids})},
                    ("report_ids", "channels", "location_methods"), max(item["ts"] for item in service))
    if order:
        add("Work order", order["wo_id"], "Queue SLA and work-order age",
            {**order, "remaining_sla_at_replay_hours": sla},
            ("type", "status", "assignee_role", "opened_at", "sla_hours_remaining", "remaining_sla_at_replay_hours"), as_of)
    elif action == "recovery" and reading:
        resolved = [o for o in area["work_orders"] if o["status"] == "closed" and o.get("resolution_code") == "leak_repaired"
                    and o.get("closed_at") and o["closed_at"] < reading["ts"]]
        if resolved:
            repair = max(resolved, key=lambda o: o["closed_at"])
            add("Work order", repair["wo_id"], "Recorded repair preceding the recovery observation",
                repair, ("status", "resolution_code", "closed_at"), repair["closed_at"])
    for site in area["sites"]:
        add("Critical site", site["site_id"], "Potential service impact",
            site, ("name", "site_type", "dma_id"))
    return references


def operational(master, sites, orders, as_of, action, max_population):
    compat = {"acoustic": {"suspected_leak", "pressure_survey"},
              "verify": {"suspected_leak", "pressure_survey"}, "billing": {"meter_audit"},
              "telemetry": {"suspected_leak", "pressure_survey"}, "review": set(o["type"] for o in orders)}
    elapsed = (time(as_of) - time(OPENING)).total_seconds() / 3600
    active = [o for o in orders if o["status"] != "closed" and o["opened_at"] <= as_of
              and o["type"] in compat.get(action, ())]
    def deadline(o):
        return o.get("sla_hours_remaining", float("inf")) - elapsed
    linked = min(active, key=lambda o: (deadline(o), o["opened_at"], o["wo_id"]), default=None)
    sla = deadline(linked) if linked and "sla_hours_remaining" in linked else None
    urgency = next((points for maximum, points in [(0, 100), (24, 80), (48, 60), (72, 40), (float("inf"), 20)]
                    if sla is not None and sla <= maximum), 0)
    age = (time(as_of) - time(linked["opened_at"])).total_seconds() / 86400 if linked else 0
    site_weights = {"hospital": 60, "clinic": 45, "school": 30, "other": 10}
    impact = max((site_weights[s["site_type"]] for s in sites), default=0)
    impact += 10 * max(0, len(sites) - 1) + 30 * master.get("population_est", 0) / max_population
    return {"impact": min(100, impact), "sla": urgency, "age": min(100, age * 100 / 14)}, linked, sla


def candidates(t, h, r, orders, outage):
    found = {}
    def add(action, score, reason, confidence="medium", review=False):
        found[action] = (score, reason, confidence, review)
    stale = h["status"] in {"stale", "offline"} or degraded_meter(t["latest"])
    if t["billing"]:
        add("billing", 85, "A billing batch skews the water-balance gap. Inspect billed consumption.")
    elif t["discrepancy"]:
        add("billing", 50, "The balance is negative. Reconcile inflow and consumption.", "low", True)
    if t["high_flow"] and t["high_gap"] and (not t["billing"] or t["persistent"]):
        points = 70 + 10 * sum((t["persistent"], h["corroborates"] and not stale, r["service_groups"] > 0))
        add("acoustic", points, "Minimum night flow and the water-balance gap are above this DMA’s baseline.",
            "low" if stale else "medium", stale)
    elif not t["billing"] and (t["high_flow"] or t["high_gap"]):
        add("verify", 50, "One physical signal is elevated. Check the other observation.", "low", True)
    if r["service_groups"]:
        flood = r["service_groups"] >= 3 and t["flat"] and not stale
        add("callback", 75 if flood else 45,
            "Complaints increased while the meter readings stayed flat. Verify with residents first." if flood else
            "Recent water-service complaints merit a callback.",
            "medium", stale or flood)
    if t["latest"] is None:
        add("telemetry", 80, "No meter readings are available. Obtain a current field reading.", "low", True)
    elif stale:
        add("telemetry", 80, "Use last-known readings and confirm the degraded feed.", "low", True)
    if t["demand"] and not t["billing"] and not stale:
        add("demand", 45, "Inflow and consumption rose together while the daily change in night flow and gap stayed small.")
    if t["flat"] and not degraded_meter(t["latest"]):
        repaired = any(o["status"] == "closed" and o.get("resolution_code") == "leak_repaired"
                       and o.get("closed_at") and o["closed_at"] < t["latest"]["ts"] for o in orders)
        if repaired:
            add("recovery", 40, "A new observation near baseline follows the recorded repair. Continue monitoring.",
                "low" if stale else "medium", stale)
    if not found and any(o["status"] != "closed" for o in orders):
        add("review", 25, "An open work order is awaiting further evidence.", "low", True)
    if outage:
        found = {key: (p, reason, "low", True) for key, (p, reason, _, _) in found.items()}
    return found


def build_queue(state, baseline, boundaries=None):
    as_of = state["as_of"]
    roster = crew_capacity(baseline["crews"], state["reservations"], as_of)
    outage = state["outage"]
    unavailable = {outage} if outage else set()
    groups, unresolved = {}, []
    if "citizen" not in unavailable:
        try:
            groups, unresolved = citizen(state["reports"], baseline["landmark_gazetteer"], as_of, boundaries,
                                          state.get("report_reviews", {}).values(), outage == "matcher")
        except Exception as error:
            unavailable.add("citizen")
            LOGGER.warning('{"event":"role_failed","role":"citizen","error_type":"%s"}', type(error).__name__)
    entries, areas = [], []
    starter_pressure = baseline["pressure_events"]
    starter_event_ids = {event["event_id"] for event in starter_pressure}
    replayed_at = max([s["last_live_at"] for s in state["sensors"]] +
                      [event["ts"] for event in state["quality_events"]], default=OPENING)
    max_pop = max((r.get("population_est", 0) for r in baseline["dma_master"]), default=0) or 1
    for master in baseline["dma_master"]:
        dma = master["dma_id"]
        observations = [{k: v for k, v in r.items() if k not in {"quality_overlay", "quality_effective_at"}}
                        for r in state["metrics"] if r["dma_id"] == dma and r["ts"] <= as_of]
        for event in sorted(state["quality_events"], key=lambda item: item["ts"]):
            if event["dma_id"] == dma and event["ts"] <= as_of:
                target = max((r for r in observations if r["ts"] <= event["ts"]), key=lambda r: r["ts"], default=None)
                if target:
                    target.update(quality_overlay=event["data_quality_flags"], quality_effective_at=event["ts"])
        t = temporal(observations)
        h = hydraulic([e for e in state.get("pressure", starter_pressure) if e["dma_id"] == dma],
                      [s for s in state["sensors"] if s["dma_id"] == dma], replayed_at, starter_event_ids, as_of)
        r = groups.get(dma, NO_REPORTS)
        orders = [o for o in state["orders"] if o["dma_id"] == dma and o["opened_at"] <= as_of]
        sites = [s for s in baseline["critical_sites"] if s["dma_id"] == dma]
        area = dict(master, temporal=t, pressure=h, reports=r, work_orders=orders, sites=sites,
                    physical_confidence="low" if t["latest"] is None or h["status"] in {"stale", "offline"} or
                    degraded_meter(t["latest"]) or r["service_groups"] >= 3 and t["flat"] else "medium" if
                    t["high_flow"] and t["high_gap"] else "unconfirmed")
        areas.append(area)
        for action, (points, reason, confidence, review) in candidates(t, h, r, orders, unavailable).items():
            title, step, skill = ACTIONS[action]
            factors, order, sla = operational(master, sites, orders, as_of, action, max_pop)
            factors["evidence"] = points
            contributions = {key: value * WEIGHTS[key] for key, value in factors.items()}
            base_id = f"{dma}:{action}"
            matches = [case for case in state["cases"].values()
                       if case["dma_id"] == dma and case["action"] == action]
            case = next((case for case in matches if case["status"] != "closed"), None)
            case_id = case["id"] if case else base_id
            if matches and not case:
                closed_at = max(row["updated_at"] for row in matches)
                if action == "callback":
                    trigger = max((row["ts"] for row in r["items"] if row["issue"] == "water service"), default="")
                elif action == "telemetry":
                    triggers = [s["observed_at"] for s in h["sensors"]
                                if s["feed_status"] in {"stale", "offline"} and s.get("observed_at")]
                    if t["latest"]:
                        if DEGRADED_METRIC_FLAGS.intersection(t["latest"].get("data_quality_flags", ())):
                            triggers.append(t["latest"]["ts"])
                        if (DEGRADED_METRIC_FLAGS.intersection(t["latest"].get("quality_overlay", ()))
                                and t["latest"].get("quality_effective_at")):
                            triggers.append(t["latest"]["quality_effective_at"])
                    trigger = max(triggers, default="")
                else:
                    trigger = t["latest"]["ts"] if t["latest"] else ""
                if trigger <= closed_at:
                    continue
                case_id = f"{base_id}:{trigger}"
            crews = crews_for_skill(roster, skill)
            if review and action == "acoustic":
                crews = []
                step = "Verify the telemetry or obtain a current field reading before assigning a survey."
            entries.append({"id": case_id, "dma_id": dma, "name": master["name"], "action": action,
                            "title": title, "next_step": step, "reason": reason, "confidence": confidence,
                            "review_required": review, "crew_skill": skill, "eligible_crews": crews,
                            "wo_id": order["wo_id"] if order else None, "sla_hours": sla,
                            "case": case, "score": sum(contributions.values()), "factors": factors,
                            "contributions": contributions, "fallback": "ranker" in unavailable,
                            "evidence_refs": decision_references(area, action, order, sla, as_of)})
    if outage == "ranker":
        entries.sort(key=lambda e: (e["sla_hours"] if e["sla_hours"] is not None else float("inf"),
                                    -e["factors"]["age"], e["id"]))
    else:
        entries.sort(key=lambda e: (-e["score"], -e["factors"]["evidence"],
                                    e["sla_hours"] if e["sla_hours"] is not None else float("inf"), e["id"]))
    for i, row in enumerate(entries, 1):
        row["rank"] = i
    return {"entries": entries, "areas": areas, "unresolved_reports": unresolved,
            "unavailable_roles": sorted(unavailable),
            "role_health": {role: role not in unavailable
                            for role in ("temporal", "pressure", "citizen", "impact", "ranker")},
            "crew_capacity": roster,
            "available_acoustic_crews": crews_for_skill(roster, "acoustic_survey")}
