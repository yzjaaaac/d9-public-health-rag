#!/usr/bin/env python3
"""Replay frozen retrieval, output assembly, and tables without an API account."""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def block_network(event, _arguments):
    if event.startswith("socket."):
        raise RuntimeError("This replay is offline")


sys.addaudithook(block_network)

from evaluation.build_formal_diagnostic_tables_v1 import group_record
from rag.formal_methods_v1 import final_outputs
from rag.pipeline import BM25, read_jsonl
from evaluation.recompute_formal_primary_v2 import metrics, paired, primary_score
from evaluation.summarize_formal_experiment_v1 import ARMS, collect


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def require(condition, explanation):
    if not condition:
        raise RuntimeError(explanation)


def replay_costs(expected):
    archive = load("data/base_usage.json")
    rates = archive["rates_CNY_per_million_peak"]
    costs = []
    for arm, stage in zip(ARMS, [None, "ordinary", "verification"]):
        entries = [record["stages"][key] for record in archive["runs"]
                   for key in (["generation", stage] if stage else ["generation"])]
        subtotal = 0.0
        for entry in entries:
            rate = rates[entry["model"]]
            peak = (entry["cache_hit_tokens"] * rate["hit"]
                    + entry["cache_miss_tokens"] * rate["miss"]
                    + entry["completion_tokens"] * rate["out"]) / 1_000_000
            subtotal += peak * (1.0 if entry["peak_schedule"] else archive["off_peak_multiplier"])
        per_hundred = subtotal / len(archive["runs"]) * 100
        expected_arm = next(row for row in expected if row["arm"] == arm)
        require(math.isclose(per_hundred, expected_arm["time_cache_reconstructed_CNY_per100_base_runs"],
                             rel_tol=1e-12), f"Recorded system cost differs: {arm}")
        costs.append({"arm": arm, "CNY_per_100_base_runs": round(per_hundred, 3)})
    return costs


def main():
    manifest = load("archive_sha256.json")
    for name, expected in manifest.items():
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        require(actual == expected, f"Archive hash does not match: {name}")

    rows, _, missing, systems = collect()
    require((len(rows), len(systems), len(missing)) == (540, 180, 0),
            "Expected 180 scenario runs and 540 output views")
    original = read_jsonl(ROOT / "expected/assessment_rows_NOT_GOLD.jsonl")
    require(rows == original, "Archived common model assessments do not reproduce")
    changed = 0
    for row in rows:
        before = row["primary_score"]
        row["primary_score"] = primary_score(row)
        if before != row["primary_score"]:
            require((before, row["primary_score"]) == (None, 0),
                    "The v2 correction can only settle a known failure")
            changed += 1
    require(changed == 13, "Expected 13 metric-status corrections")
    expected = load("expected/corrected_metrics.json")
    require(metrics(rows) == expected["metrics"], "Main outcome rows differ")
    effects = paired(rows)
    require(effects == expected["paired_document_cluster_bootstrap"], "Paired contrasts differ")

    scenarios = read_jsonl(ROOT / "data/formal_dataset_v1/scenarios.jsonl")
    corpus = read_jsonl(ROOT / "data/corpus.jsonl")
    require(len(corpus) == 895 and len(scenarios) == 90, "Input archive size differs")
    retriever = BM25(corpus)
    scenario_by_id = {scenario["scenario_id"]: scenario for scenario in scenarios}
    bases = [scenario for scenario in scenarios if scenario["condition"] == "full"]
    require(len(bases) == 70, "Expected 70 base retrieval runs")
    for scenario in bases:
        hits = retriever.search(scenario["retrieval_query"], k=5)
        observed = [{"chunk_id": hit["chunk_id"], "text": hit["text"]} for hit in hits]
        require(observed == scenario["evidence"], f"Frozen top five differ: {scenario['scenario_id']}")

    replay_count = 0
    operational_failures = []
    h10 = None
    for system in systems:
        scenario = scenario_by_id[system["scenario_id"]]
        if any(system.get("arm_operational_failures", {}).values()):
            operational_failures.append((system["scenario_id"], system["replicate"]))
            continue
        observed = final_outputs(system["raw_draft"], system["raw_ordinary"], system["audit"],
                                 scenario["question"], scenario["evidence"])
        require(observed == system["outputs"], f"Output replay differs: {system['scenario_id']}")
        replay_count += 1
        if system["parent_question_id"] == "held1-9241-1" and system["condition"] == "full" and system["replicate"] == 0:
            h10 = observed["span_verification"]
    require(replay_count == 179 and len(operational_failures) == 1,
            "Expected 179 standard replays and one stored operational exception")
    require(h10 is not None and h10["abstained"] and h10["removed_claim_indices"] == [1]
            and h10["gate_reason"] == "claim_removal_or_partial_draft_requires_completion_recheck",
            "H10 gate decision differs")
    by_scenario = {(system["scenario_id"], system["replicate"]): system for system in systems}
    for group in load("expected/diagnostic_tables.json")["groups_main"]:
        replayed = group_record(rows, by_scenario, group["condition"], group["replicate"], group["arm"])
        require(replayed == group, f"Diagnostic group differs: {group['condition']}, {group['arm']}")

    costs = replay_costs(load("expected/results_pack_data.json")["base_case_system_costs"])
    print(json.dumps({
        "archive_files_verified": len(manifest),
        "base_retrievals_replayed": len(bases),
        "standard_systems_replayed": replay_count,
        "archived_operational_exceptions": operational_failures,
        "assessment_rows_rebuilt": len(rows),
        "corrected_primary_states": changed,
        "diagnostic_rows_matched": 12,
        "paired_contrasts_matched": len(effects),
        "H10_removed_claim_indices": h10["removed_claim_indices"],
        "H10_abstained": h10["abstained"],
        "system_cost_estimates": costs,
        "model_calls": 0,
    }, indent=2))


if __name__ == "__main__":
    main()
