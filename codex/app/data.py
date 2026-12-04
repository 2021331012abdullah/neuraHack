"""Read the organizer's pack without extracting or altering it."""
import csv
from datetime import UTC, date, datetime, timedelta
from functools import cached_property
import hashlib
import io
import json
import math
from pathlib import Path
import random
from zipfile import ZipFile

from jsonschema import Draft202012Validator, FormatChecker


OPENING = "2025-12-01T18:00:00Z"
ENTITIES = (
    "dma_master", "dma_metrics", "citizen_reports", "work_orders", "pressure_events",
    "critical_sites", "crews", "landmark_gazetteer",
)
SCENARIOS = {
    "A": "scenario_a_billing_spike",
    "B": "scenario_b_report_flood",
    "C": "scenario_c_stale_pressure",
    "D": "scenario_d_combined_stress",
    "E": "scenario_e_case_closure",
}


def time(value):
    return datetime.fromisoformat(value).astimezone(UTC)


def stamp(value):
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def gap(row):
    inflow = row.get("inflow_kl")
    return round(inflow - row["metered_consumption_kl"], 4) if inflow is not None else None


class Pack:
    def __init__(self, path: Path):
        with ZipFile(path) as archive:
            self.files = {
                name.removeprefix("Data_Pack/"): archive.read(name).decode("utf-8-sig")
                for name in archive.namelist()
                if name.startswith("Data_Pack/") and not name.endswith("/")
            }
        self.validators = {}
        for path, contents in self.files.items():
            if path.startswith("schemas/"):
                entity = Path(path).name.removesuffix(".schema.json")
                schema = json.loads(contents)
                Draft202012Validator.check_schema(schema)
                self.validators[entity] = Draft202012Validator(schema, format_checker=FormatChecker())
        self.master = set()
        self.master = {r["dma_id"] for r in self.csv("samples/dma_master.csv", "dma_master")}

    def validate(self, record, entity):
        error = next(self.validators[entity].iter_errors(record), None)
        if error:
            field = ".".join(map(str, error.path)) or next(
                (key for key in self.validators[entity].schema["required"] if key not in record),
                entity,
            )
            code = {"format": "invalid_timestamp", "minimum": "below_minimum",
                    "required": "missing_field", "enum": "invalid_enum"}.get(error.validator, "invalid_field")
            raise ValueError((code, field))

    def check_dma(self, value, field):
        if value and self.master and value not in self.master:
            raise ValueError(("unknown_dma", field))

    def typed(self, source, entity):
        if None in source or any(value is None for value in source.values()):
            raise ValueError(("invalid_row_width", entity))
        record = {}
        schema = self.validators[entity].schema
        for key, spec in schema["properties"].items():
            if key == "ground_truth_tag":
                continue
            kind = spec.get("type", "")
            raw = source.get(key, "")
            value = raw.strip()
            if not value or ("null" in kind and value.lower() == "null"):
                if "null" in kind and key in source:
                    record[key] = None
                continue
            try:
                if "integer" in kind:
                    value = int(value)
                elif "number" in kind:
                    value = float(value)
                    if not math.isfinite(value):
                        raise ValueError
            except ValueError:
                raise ValueError(("invalid_number", key)) from None
            if kind == "array":
                value = value.split("|")
            if entity == "citizen_reports" and key == "text":
                value = raw
            record[key] = value
        self.validate(record, entity)
        for key, spec in schema["properties"].items():
            if spec.get("format") == "date-time" and record.get(key):
                record[key] = stamp(time(record[key]))
        for key in ("dma_id", "parent_dma_id", "dma_id_hint"):
            self.check_dma(record.get(key), key)
        if entity == "pressure_events" and record.get("ts_end") and record["ts_end"] < record["ts_start"]:
            raise ValueError(("invalid_interval", "ts_end"))
        if entity == "citizen_reports":
            if record.get("duplicate_of") == record["report_id"]:
                raise ValueError(("self_reference", "duplicate_of"))
            for field, bound in (("lat", 90), ("lon", 180)):
                if record.get(field) is not None and abs(record[field]) > bound:
                    raise ValueError(("invalid_coordinate", field))
        return record

    def csv(self, path, entity, rejects=None):
        return self.csv_text(self.files[path], entity, path, rejects)

    def csv_text(self, contents, entity, source, rejects=None, numbered=False):
        records = []
        reader = csv.DictReader(io.StringIO(contents.lstrip("\ufeff")), strict=True)
        headers = [name.strip() for name in (reader.fieldnames or [])]
        reader.fieldnames = headers
        if not headers or not all(headers) or len(headers) != len(set(headers)):
            raise ValueError("CSV must have unique column headers.")
        for row in reader:
            try:
                record = self.typed(row, entity)
                records.append((reader.line_num, record) if numbered else record)
            except ValueError as error:
                code, field = error.args[0]
                if rejects is None:
                    raise ValueError(f"{source} row {reader.line_num}: {code} ({field})") from None
                rejects.append({"row": reader.line_num, "code": code, "field": field})
        return records

    @cached_property
    def baseline(self):
        return {entity: self.csv(f"samples/{entity}.csv", entity) for entity in ENTITIES}

    @cached_property
    def boundaries(self):
        return json.loads(self.files["samples/dma_boundaries.geojson"])

    def scenario(self, code):
        directory = f"scenarios/{SCENARIOS[code]}"
        data = {}
        for path in self.files:
            if not path.startswith(directory + "/"):
                continue
            name = Path(path).stem
            if path.endswith(".csv"):
                entity = "citizen_reports" if name.startswith("citizen") else "dma_metrics"
                data[entity] = self.csv(path, entity)
            else:
                obj = json.loads(self.files[path])
                self.validate(obj, name)
                if name == "pressure_feed_status":
                    for row in obj["sensors"] + obj["dma_metric_overlay"]:
                        self.check_dma(row["dma_id"], "dma_id")
                data[name] = obj
        return data


def history(observations):
    rows = []
    anchor_by_dma = {}
    for row in sorted(observations, key=lambda row: row["ts"]):
        anchor_by_dma.setdefault(row["dma_id"], row)
    for dma, anchor in sorted(anchor_by_dma.items()):
        last_day = date.fromisoformat(anchor["ts"][:10])
        seed = int.from_bytes(hashlib.sha256(f"20261204{dma}".encode()).digest()[:8], "big")
        rng = random.Random(seed)
        samples = []
        anchor_gap = gap(anchor)
        for _ in range(14):
            demand, balance, night = [rng.uniform(0, limit) for limit in (.02, .05, .02)]
            for sign in (1, -1):
                consumption = round(anchor["metered_consumption_kl"] * (1 + sign * demand), 2)
                inflow = round(consumption + anchor_gap * (1 + sign * balance), 2) if anchor_gap is not None else None
                flow = round(anchor["night_flow_kl_h"] * (1 + sign * night), 2)
                samples.append((consumption, inflow, flow))
        rng.shuffle(samples)
        for offset, (consumption, inflow, flow) in enumerate(samples, -28):
            if flow < 0 or (inflow is not None and flow >= inflow / 24):
                raise ValueError(f"Invalid generated flow for {dma}")
            day = last_day + timedelta(days=offset)
            record = {"dma_id": dma, "ts": f"{day}T00:00:00Z",
                      "metered_consumption_kl": consumption,
                      "night_flow_kl_h": flow, "data_quality_flags": ["ok"],
                      "origin": "generated", "generator_version": "backcast-1"}
            if inflow is not None:
                record["inflow_kl"] = inflow
            rows.append(record)
    return rows
