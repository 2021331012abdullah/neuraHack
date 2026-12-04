"""Build train/val balanced CoSENTLoss pairs and consolidated JSON artifacts from dhaka_nrw_synth_batch_*.json."""

from __future__ import annotations

import itertools
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent

SEED = 20261204

CONFUSABLE_PAIRS = {
    frozenset({"DMA-MDP-007", "DMA-MDP-019"}),
    frozenset({"DMA-GUL-014", "DMA-DHN-003"}),
    frozenset({"DMA-BRD-005", "DMA-MOT-012"}),
}

LEAK_TYPES = {"pipe_burst", "underground_leak", "valve_joint_leak", "low_pressure", "no_water_outage"}


def load_all_batches() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    batch_files = sorted(ROOT.glob("dhaka_nrw_synth_batch_[0-9][0-9].json"))
    clusters: list[dict[str, Any]] = []
    hard_negs: list[dict[str, Any]] = []
    gazetteer: list[dict[str, Any]] = []
    metas: list[dict[str, Any]] = []

    seen_cluster_ids: set[str] = set()
    seen_report_ids: set[str] = set()
    seen_texts: set[str] = set()

    for path in batch_files:
        data = json.loads(path.read_text(encoding="utf-8"))
        metas.append({"file": path.name, **data.get("dataset_meta", {})})

        for c in data.get("incident_clusters", []):
            cid = c["cluster_id"]
            if cid in seen_cluster_ids:
                cid = f"{path.stem}_{cid}"
                c["cluster_id"] = cid
            seen_cluster_ids.add(cid)

            deduped_msgs = []
            for m in c.get("messages", []):
                rid = m["synthetic_report_id"]
                if rid in seen_report_ids:
                    raise ValueError(f"Duplicate synthetic_report_id across batches: {rid}")
                seen_report_ids.add(rid)
                norm = " ".join(m["text"].lower().split())
                if norm in seen_texts:
                    continue
                seen_texts.add(norm)
                deduped_msgs.append(m)
            c["messages"] = deduped_msgs
            if len(deduped_msgs) >= 2:
                clusters.append(c)

        hard_negs.extend(data.get("explicit_hard_negative_pairs", []))
        gazetteer.extend(data.get("gazetteer_alias_expansions", []))

    return metas, clusters, hard_negs, gazetteer


def split_clusters_stratified(clusters: list[dict[str, Any]], val_ratio: float = 0.20) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rng = random.Random(SEED)
    train: list[dict[str, Any]] = []
    val: list[dict[str, Any]] = []
    target_val = max(1, round(len(clusters) * val_ratio))

    ordered = sorted(clusters, key=lambda c: (c["issue_type"], c["dma_id"], c["cluster_id"]))
    rng.shuffle(ordered)
    by_issue: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for c in ordered:
        by_issue[c["issue_type"]].append(c)

    for _issue, items in sorted(by_issue.items()):
        n_val = max(1, round(len(items) * val_ratio))
        val.extend(items[:n_val])
        train.extend(items[n_val:])

    rng.shuffle(val)
    while len(val) > target_val and len(train) > 0:
        train.append(val.pop())
    while len(val) < target_val and len(train) > 0:
        val.append(train.pop())

    return train, val


def build_pairs_for_split(
    split_clusters: list[dict[str, Any]],
    explicit_hns: list[dict[str, Any]],
    split_name: str,
    target_total: int | None,
    rng: random.Random,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    positives: list[dict[str, Any]] = []
    hard_negatives: list[dict[str, Any]] = []
    easy_negatives: list[dict[str, Any]] = []

    for c in split_clusters:
        msgs = c["messages"]
        for m1, m2 in itertools.combinations(msgs, 2):
            positives.append(
                {
                    "sentence1": m1["text"],
                    "sentence2": m2["text"],
                    "score": 1.0,
                    "pair_type": "positive",
                    "split": split_name,
                    "cluster_a": c["cluster_id"],
                    "cluster_b": c["cluster_id"],
                    "dma_a": c["dma_id"],
                    "dma_b": c["dma_id"],
                    "issue_a": c["issue_type"],
                    "issue_b": c["issue_type"],
                }
            )

    for c1, c2 in itertools.combinations(split_clusters, 2):
        same_dma = c1["dma_id"] == c2["dma_id"]
        same_issue = c1["issue_type"] == c2["issue_type"]
        confusable_dma = frozenset({c1["dma_id"], c2["dma_id"]}) in CONFUSABLE_PAIRS

        if same_dma and not same_issue:
            leak_vs_non = (c1["issue_type"] in LEAK_TYPES) != (c2["issue_type"] in LEAK_TYPES)
            score = 0.12 if leak_vs_non else 0.22
            cat = "hard_same_dma_diff_cause"
            bucket = hard_negatives
            sample_k = 3
        elif confusable_dma and same_issue:
            score = 0.15
            cat = "hard_confusable_dma_same_issue"
            bucket = hard_negatives
            sample_k = 3
        elif (not same_dma) and same_issue:
            score = 0.20
            cat = "hard_same_symptom_diff_dma"
            bucket = hard_negatives
            sample_k = 2
        elif confusable_dma and not same_issue:
            score = 0.08
            cat = "hard_confusable_dma_diff_issue"
            bucket = hard_negatives
            sample_k = 1
        else:
            score = 0.0
            cat = "easy_diff_dma_diff_issue"
            bucket = easy_negatives
            sample_k = 1

        msgs1 = rng.sample(c1["messages"], min(sample_k, len(c1["messages"])))
        msgs2 = rng.sample(c2["messages"], min(sample_k, len(c2["messages"])))
        for m1, m2 in zip(msgs1, msgs2):
            bucket.append(
                {
                    "sentence1": m1["text"],
                    "sentence2": m2["text"],
                    "score": score,
                    "pair_type": cat,
                    "split": split_name,
                    "cluster_a": c1["cluster_id"],
                    "cluster_b": c2["cluster_id"],
                    "dma_a": c1["dma_id"],
                    "dma_b": c2["dma_id"],
                    "issue_a": c1["issue_type"],
                    "issue_b": c2["issue_type"],
                }
            )

    for hn in explicit_hns:
        hard_negatives.append(
            {
                "sentence1": hn["text_a"],
                "sentence2": hn["text_b"],
                "score": float(hn.get("target_similarity", 0.15)),
                "pair_type": f"explicit_{hn.get('category', 'hard_negative')}",
                "split": split_name,
                "cluster_a": hn.get("pair_id", "HN"),
                "cluster_b": hn.get("pair_id", "HN"),
                "dma_a": hn.get("dma_a"),
                "dma_b": hn.get("dma_b"),
                "issue_a": hn.get("category"),
                "issue_b": hn.get("category"),
            }
        )

    rng.shuffle(positives)
    rng.shuffle(hard_negatives)
    rng.shuffle(easy_negatives)

    if target_total is None or target_total == -1:
        n_pos = len(positives)
        n_hard = min(len(hard_negatives), round(n_pos * (0.45 / 0.35)))
        n_easy = min(len(easy_negatives), round(n_pos * (0.20 / 0.35)))
    else:
        n_pos = min(len(positives), round(target_total * 0.35))
        n_hard = min(len(hard_negatives), round(target_total * 0.45))
        n_easy = min(len(easy_negatives), target_total - n_pos - n_hard)

    selected = positives[:n_pos] + hard_negatives[:n_hard] + easy_negatives[:n_easy]
    rng.shuffle(selected)

    stats = {
        "pool_positives": len(positives),
        "pool_hard_negatives": len(hard_negatives),
        "pool_easy_negatives": len(easy_negatives),
        "selected_positives": n_pos,
        "selected_hard_negatives": n_hard,
        "selected_easy_negatives": n_easy,
        "selected_total": len(selected),
    }
    return selected, stats


def main() -> None:
    metas, clusters, hard_negs, gazetteer = load_all_batches()
    if not clusters:
        raise SystemExit("No dhaka_nrw_synth_batch_*.json files found in synthetic_data/")

    rng = random.Random(SEED)
    train_clusters, val_clusters = split_clusters_stratified(clusters, val_ratio=0.20)

    train_texts = {" ".join(m["text"].lower().split()) for c in train_clusters for m in c["messages"]}
    val_texts = {" ".join(m["text"].lower().split()) for c in val_clusters for m in c["messages"]}
    overlap = train_texts.intersection(val_texts)
    if overlap:
        raise ValueError(f"Found {len(overlap)} overlapping texts between train and val clusters!")

    rng.shuffle(hard_negs)
    hn_split_idx = round(len(hard_negs) * 0.80)
    train_hns = [
        h for h in hard_negs[:hn_split_idx]
        if " ".join(h["text_a"].lower().split()) not in val_texts
        and " ".join(h["text_b"].lower().split()) not in val_texts
    ]
    val_hns = [
        h for h in hard_negs[hn_split_idx:]
        if " ".join(h["text_a"].lower().split()) not in train_texts
        and " ".join(h["text_b"].lower().split()) not in train_texts
    ]

    train_target = min(7000, max(1500, round((len(train_clusters) * 28) * (1.0 / 0.35))))
    train_pairs, train_stats = build_pairs_for_split(train_clusters, train_hns, "train", train_target, rng)
    train_pairs_max, train_max_stats = build_pairs_for_split(train_clusters, train_hns, "train", -1, random.Random(SEED + 1))
    val_pairs, val_stats = build_pairs_for_split(val_clusters, val_hns, "val", None, rng)

    corpus_rows: list[dict[str, Any]] = []
    for split_name, clist in [("train", train_clusters), ("val", val_clusters)]:
        for c in clist:
            for m in c["messages"]:
                corpus_rows.append(
                    {
                        "synthetic_report_id": m["synthetic_report_id"],
                        "cluster_id": c["cluster_id"],
                        "split": split_name,
                        "dma_id": c["dma_id"],
                        "issue_type": c["issue_type"],
                        "scenario_alignment": c.get("scenario_alignment", "general"),
                        "primary_landmark": c.get("primary_landmark", ""),
                        "near_critical_site": c.get("near_critical_site", False),
                        "critical_site_type": c.get("critical_site_type", "none"),
                        "timestamp_utc": m["timestamp_utc"],
                        "channel": m["channel"],
                        "text": m["text"],
                        "true_lang": m["true_lang"],
                        "noisy_lang_tag": m["noisy_lang_tag"],
                        "dma_id_hint": m.get("dma_id_hint"),
                        "has_coordinates": m.get("has_coordinates", False),
                        "is_location_ambiguous": m.get("is_location_ambiguous", False),
                        "is_viral_repost": m.get("is_viral_repost", False),
                        "explicit_duplicate_of": m.get("explicit_duplicate_of"),
                    }
                )

    (ROOT / "synthetic_citizen_reports_corpus.json").write_text(
        json.dumps(corpus_rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (ROOT / "synthetic_cosent_train_pairs.json").write_text(
        json.dumps(train_pairs, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (ROOT / "synthetic_cosent_train_pairs_max.json").write_text(
        json.dumps(train_pairs_max, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (ROOT / "synthetic_cosent_val_pairs.json").write_text(
        json.dumps(val_pairs, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    merged_gaz: dict[tuple[str, str], set[str]] = defaultdict(set)
    for g in gazetteer:
        key = (g["dma_id"], g["canonical_landmark"])
        for a in g.get("aliases", []):
            if a and a.strip():
                merged_gaz[key].add(a.strip())

    gaz_out = [
        {"dma_id": dma, "canonical_landmark": lm, "aliases": sorted(aliases)}
        for (dma, lm), aliases in sorted(merged_gaz.items())
    ]
    (ROOT / "synthetic_gazetteer_expansions.json").write_text(
        json.dumps(gaz_out, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    summary = {
        "batches_loaded": len(metas),
        "total_clusters": len(clusters),
        "train_clusters": len(train_clusters),
        "val_clusters": len(val_clusters),
        "total_unique_messages": sum(len(c["messages"]) for c in clusters),
        "train_val_text_overlap": len(overlap),
        "issue_type_counts": dict(Counter(c["issue_type"] for c in clusters)),
        "dma_counts": dict(Counter(c["dma_id"] for c in clusters)),
        "train_pair_stats": train_stats,
        "train_max_pair_stats": train_max_stats,
        "val_pair_stats": val_stats,
        "gazetteer_entries": len(gaz_out),
    }
    (ROOT / "synthetic_citizen_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
