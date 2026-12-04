"""Validator and merger for Stream 1 citizen report synthetic batches."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

AUTH_DMAS = {
    "DMA-GUL-014",
    "DMA-DHN-003",
    "DMA-MDP-007",
    "DMA-UTT-011",
    "DMA-JTR-002",
    "DMA-BRD-005",
    "DMA-MOT-012",
    "DMA-MDP-019",
}

ISSUE_TYPES = {
    "pipe_burst",
    "underground_leak",
    "valve_joint_leak",
    "low_pressure",
    "no_water_outage",
    "heat_demand_drop",
    "water_quality",
    "billing_dispute",
    "scheduled_maintenance",
    "viral_rumor_unverified",
}

CHANNELS = {"hotline", "sms", "facebook", "whatsapp", "web_portal", "call_center"}
TRUE_LANGS = {"bn", "en", "banglish", "mixed"}
NOISY_LANGS = {"bn", "en"}
CRITICAL_SITE_TYPES = {"clinic", "school", "hospital", "none"}

PII_PATTERNS = [
    re.compile(r"\b01[3-9]\d{2}[- ]?\d{6}\b"),
    re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    re.compile(r"\b\d{10,17}\b"),
]

FORBIDDEN_TERMS = [
    "theft",
    "steal",
    "stealing",
    "stolen",
    "churi",
    "oboidho",
    "illegal",
    "tamper",
    "tampering",
    "fraud",
    "cut their line",
    "চুরি",
    "অবৈধ",
    "ground_truth_tag",
]

WRONG_DEFAULT_DMAS = {"DMA-GUL-008", "DMA-MIR-011", "DMA-MIR-015", "DMA-UTT-009", "DMA-UTT-013", "DMA-MOT-005", "DMA-BAD-012", "DMA-BAN-004", "DMA-OLD-002"}


def _parse_utc(ts: str) -> datetime:
    if not isinstance(ts, str) or not ts.endswith("Z"):
        raise ValueError(f"Timestamp must end with Z: {ts!r}")
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _check_text_guardrails(text: str, location: str, errors: list[str]) -> None:
    if not isinstance(text, str) or not text.strip():
        errors.append(f"{location}: empty text")
        return
    for pat in PII_PATTERNS:
        if pat.search(text):
            errors.append(f"{location}: PII pattern matched in {text!r}")
    lower = text.lower()
    for term in FORBIDDEN_TERMS:
        if term in lower:
            errors.append(f"{location}: forbidden term {term!r} in {text!r}")


def validate_batch(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    raw_dump = json.dumps(data, ensure_ascii=False)
    if "ground_truth_tag" in raw_dump:
        errors.append("Forbidden key/string 'ground_truth_tag' found in payload")

    meta = data.get("dataset_meta")
    if not isinstance(meta, dict):
        errors.append("Missing or invalid dataset_meta")

    clusters = data.get("incident_clusters")
    if not isinstance(clusters, list) or len(clusters) != 30:
        errors.append(f"Expected 30 incident_clusters, got {len(clusters) if isinstance(clusters, list) else type(clusters)}")
        return errors

    seen_cluster_ids: set[str] = set()
    seen_report_ids: set[str] = set()
    seen_texts: set[str] = set()
    total_messages = 0

    for c_idx, cluster in enumerate(clusters):
        cid = cluster.get("cluster_id")
        if not cid or cid in seen_cluster_ids:
            errors.append(f"Cluster {c_idx}: missing or duplicate cluster_id {cid!r}")
        else:
            seen_cluster_ids.add(cid)

        dma_id = cluster.get("dma_id")
        if dma_id not in AUTH_DMAS:
            errors.append(f"Cluster {cid}: invalid dma_id {dma_id!r}")

        issue_type = cluster.get("issue_type")
        if issue_type not in ISSUE_TYPES:
            errors.append(f"Cluster {cid}: invalid issue_type {issue_type!r}")

        cs_type = cluster.get("critical_site_type")
        if cs_type not in CRITICAL_SITE_TYPES:
            errors.append(f"Cluster {cid}: invalid critical_site_type {cs_type!r}")

        try:
            win_start = _parse_utc(cluster.get("event_window_start_utc", ""))
        except Exception as exc:
            errors.append(f"Cluster {cid}: {exc}")
            win_start = None

        msgs = cluster.get("messages")
        if not isinstance(msgs, list) or len(msgs) != 8:
            errors.append(f"Cluster {cid}: expected 8 messages, got {len(msgs) if isinstance(msgs, list) else type(msgs)}")
            continue

        total_messages += len(msgs)
        cluster_rpt_ids = {m.get("synthetic_report_id") for m in msgs if m.get("synthetic_report_id")}
        hint_count = 0
        ambig_count = 0
        dup_count = 0

        for m_idx, msg in enumerate(msgs):
            rid = msg.get("synthetic_report_id")
            loc = f"{cid}[{m_idx}]({rid})"
            if not rid or rid in seen_report_ids:
                errors.append(f"{loc}: missing or duplicate synthetic_report_id")
            else:
                seen_report_ids.add(rid)

            try:
                ts = _parse_utc(msg.get("timestamp_utc", ""))
                if win_start is not None:
                    delta_s = (ts - win_start).total_seconds()
                    if delta_s < -300 or delta_s > 6 * 3600:
                        errors.append(f"{loc}: timestamp {msg.get('timestamp_utc')} outside burst window from {cluster.get('event_window_start_utc')}")
            except Exception as exc:
                errors.append(f"{loc}: {exc}")

            if msg.get("channel") not in CHANNELS:
                errors.append(f"{loc}: invalid channel {msg.get('channel')!r}")
            if msg.get("true_lang") not in TRUE_LANGS:
                errors.append(f"{loc}: invalid true_lang {msg.get('true_lang')!r}")
            if msg.get("noisy_lang_tag") not in NOISY_LANGS:
                errors.append(f"{loc}: invalid noisy_lang_tag {msg.get('noisy_lang_tag')!r}")

            hint = msg.get("dma_id_hint")
            if hint is not None:
                if hint not in AUTH_DMAS:
                    errors.append(f"{loc}: invalid dma_id_hint {hint!r}")
                hint_count += 1

            if msg.get("is_location_ambiguous") is True:
                ambig_count += 1

            dup_of = msg.get("explicit_duplicate_of")
            if dup_of is not None:
                dup_count += 1
                if dup_of == rid or dup_of not in cluster_rpt_ids:
                    errors.append(f"{loc}: explicit_duplicate_of {dup_of!r} must reference another message in the same cluster")

            text = msg.get("text", "")
            _check_text_guardrails(text, loc, errors)
            norm = " ".join(text.lower().split())
            if norm in seen_texts:
                errors.append(f"{loc}: exact duplicate text across dataset: {text!r}")
            else:
                seen_texts.add(norm)

        if hint_count < 2 or hint_count > 4:
            errors.append(f"Cluster {cid}: expected ~3 dma_id_hint present, got {hint_count}")
        if ambig_count < 1:
            errors.append(f"Cluster {cid}: expected >=1 is_location_ambiguous=true, got {ambig_count}")
        if dup_count > 3:
            errors.append(f"Cluster {cid}: too many explicit_duplicate_of ({dup_count})")

    if total_messages != 240:
        errors.append(f"Expected 240 total messages, got {total_messages}")

    hns = data.get("explicit_hard_negative_pairs")
    if not isinstance(hns, list) or len(hns) != 24:
        errors.append(f"Expected 24 explicit_hard_negative_pairs, got {len(hns) if isinstance(hns, list) else type(hns)}")
    else:
        for idx, pair in enumerate(hns):
            pid = pair.get("pair_id", f"HN#{idx}")
            if pair.get("dma_a") not in AUTH_DMAS or pair.get("dma_b") not in AUTH_DMAS:
                errors.append(f"{pid}: invalid dma_a/dma_b ({pair.get('dma_a')}, {pair.get('dma_b')})")
            _check_text_guardrails(pair.get("text_a", ""), f"{pid}.text_a", errors)
            _check_text_guardrails(pair.get("text_b", ""), f"{pid}.text_b", errors)

    gaz = data.get("gazetteer_alias_expansions")
    if not isinstance(gaz, list) or len(gaz) != 20:
        errors.append(f"Expected 20 gazetteer_alias_expansions, got {len(gaz) if isinstance(gaz, list) else type(gaz)}")
    else:
        for idx, entry in enumerate(gaz):
            if entry.get("dma_id") not in AUTH_DMAS:
                errors.append(f"gazetteer[{idx}]: invalid dma_id {entry.get('dma_id')!r}")
            aliases = entry.get("aliases")
            if not isinstance(aliases, list) or len(aliases) < 2:
                errors.append(f"gazetteer[{idx}]: expected >=2 aliases")

    return errors


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python validate_citizen_batch.py <batch.json> [part2.json ...]")
        return 2

    paths = [Path(p) for p in sys.argv[1:]]
    if len(paths) == 1:
        data = json.loads(paths[0].read_text(encoding="utf-8"))
    else:
        # Merge part files into first path if output flag not separate, wait: require explicit --merge <out> <p1> <p2>
        if sys.argv[1] == "--merge":
            out_path = Path(sys.argv[2])
            parts = [json.loads(Path(p).read_text(encoding="utf-8")) for p in sys.argv[3:]]
            merged: dict[str, Any] = {
                "dataset_meta": parts[0].get("dataset_meta", {}),
                "incident_clusters": [],
                "explicit_hard_negative_pairs": [],
                "gazetteer_alias_expansions": [],
            }
            for part in parts:
                if part.get("dataset_meta"):
                    merged["dataset_meta"] = part["dataset_meta"]
                merged["incident_clusters"].extend(part.get("incident_clusters", []))
                merged["explicit_hard_negative_pairs"].extend(part.get("explicit_hard_negative_pairs", []))
                merged["gazetteer_alias_expansions"].extend(part.get("gazetteer_alias_expansions", []))
            out_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
            data = merged
        else:
            print("Pass a single file or --merge <out.json> <part1.json> <part2.json>")
            return 2

    errors = validate_batch(data)
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} errors):")
        for e in errors[:40]:
            print(f" - {e}")
        return 1

    print(
        f"VALIDATION PASSED: batch={data['dataset_meta'].get('batch_id')} "
        f"clusters={len(data['incident_clusters'])} "
        f"messages={sum(len(c['messages']) for c in data['incident_clusters'])} "
        f"hard_neg={len(data['explicit_hard_negative_pairs'])} "
        f"gazetteer={len(data['gazetteer_alias_expansions'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
