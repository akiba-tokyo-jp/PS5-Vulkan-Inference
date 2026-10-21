#!/usr/bin/env python3
"""Offline experiment-plan and supplied-result checks; never runs a benchmark."""

import argparse
import json
import math
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "docs/experiments/catalog.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def catalog():
    data = read_json(CATALOG)
    items = data["experiments"]
    require(len({x["id"] for x in items}) == len(items), "duplicate experiment ID")
    require(len({x["branch"] for x in items}) == len(items), "duplicate branch")
    for item in items:
        require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", item["id"]), "unsafe ID")
        require(item["branch"] == "experiment/ai-" + item["id"], "unexpected branch name")
    return data


def find_experiment(data, name):
    for item in data["experiments"]:
        if item["id"] == name:
            return item
    raise ValueError("unknown experiment ID: " + name)


def check_record(record, experiment):
    require(record.get("schema") == 1, "unsupported result schema")
    require(record.get("experiment_id") == experiment["id"], "experiment ID mismatch")
    require(re.fullmatch(r"[0-9a-f]{40}", record.get("base_commit", "")), "missing pinned base commit")
    status = record.get("status")
    require(status in ("not_run", "measured"), "status must be not_run or measured")
    for arm in ("control", "candidate"):
        require(isinstance(record.get(arm), dict), "missing " + arm)
        times = record[arm].get("seconds")
        require(isinstance(times, list), "missing seconds list")
        if status == "not_run":
            require(not times, "not_run must not contain timing samples")
    if status == "not_run":
        require(all(record.get("checks", {}).get(k) is None for k in CHECKS), "not_run checks must remain null")
        return {"status": "not_run", "performance_verified": False}

    require(experiment["kind"] != "research_only", "research-only branch has no validated performance protocol")
    required = {"hardware_profile", "firmware", "workload", "model_sha256", "input_sha256",
                "cache_state", "precision", "memory_budget_bytes", "settings"}
    for arm in ("control", "candidate"):
        value = record[arm]
        require(re.fullmatch(r"[0-9a-f]{64}", value.get("artifact_sha256") or ""), "missing artifact SHA256")
        conditions = value.get("conditions")
        require(isinstance(conditions, dict) and required <= conditions.keys(), "incomplete conditions")
        require(all(conditions[k] is not None for k in required), "null condition")
        for key in ("model_sha256", "input_sha256"):
            require(re.fullmatch(r"[0-9a-f]{64}", conditions[key] or ""), "missing " + key)
        for key in ("hardware_profile", "firmware", "workload", "cache_state", "precision"):
            require(isinstance(conditions[key], str) and conditions[key].strip(), "empty " + key)
        require(type(conditions["memory_budget_bytes"]) is int and conditions["memory_budget_bytes"] > 0,
                "invalid memory budget")
        require(isinstance(conditions["settings"], dict) and conditions["settings"], "empty workload settings")
        values = value["seconds"]
        require(len(values) >= 5, "at least five samples per arm and cache stratum are required")
        require(all(type(x) in (int, float) and math.isfinite(x) and x > 0 for x in values), "invalid timing")
    control = record["control"]["conditions"]
    candidate = record["candidate"]["conditions"]
    allowed = set(experiment.get("allowed_condition_differences", []))
    require(allowed <= control.keys() and allowed <= candidate.keys(), "missing declared intervention condition")
    for key in set(control) | set(candidate):
        require(key in control and key in candidate, "condition key mismatch: " + key)
        require(key in allowed or control[key] == candidate[key], "condition mismatch: " + key)
    require(all(type(record.get("checks", {}).get(k)) is bool for k in CHECKS), "unconfirmed checks")
    require(record.get("evidence_sha256") and all(re.fullmatch(r"[0-9a-f]{64}", x)
            for x in record["evidence_sha256"]), "missing evidence hashes")
    before = statistics.median(record["control"]["seconds"])
    after = statistics.median(record["candidate"]["seconds"])
    require(math.isfinite(before) and math.isfinite(after), "median overflow")
    return {
        "status": "measured_record_checked",
        "control_median_seconds": before,
        "candidate_median_seconds": after,
        "reduction_percent": 100 * (before - after) / before,
        "declared_checks_pass": all(record["checks"][k] for k in CHECKS),
        "conditions_allowed_to_change": sorted(allowed),
        "adoption": "manual_review_required",
        "notice": "Only checks supplied records; does not prove console execution or quality.",
    }


CHECKS = ("numerics", "quality", "memory", "stability", "no_new_faults")


def check_plan(data, experiment):
    folder = ROOT / "docs/experiments" / experiment["id"]
    require(folder.is_dir(), "plan is on branch " + experiment["branch"] + "; switch branches first")
    plan = read_json(folder / "plan.json")
    require(plan["experiment_id"] == experiment["id"] and plan["branch"] == experiment["branch"], "plan ID mismatch")
    require(plan["base_ref"] == data["base_ref"], "base ref mismatch")
    require(plan["ci_allowed"] is False, "CI is prohibited")
    if plan.get("phase") == "authorized_driver_development":
        require(plan.get("authorization") == "AGENTS.md#authorized-driver-development", "missing owner authorization record")
        require(plan["console_allowed"] is True, "authorized console phase mismatch")
        require(plan["implementation_status"] in ("implemented_minimal_vulkan_probe", "implemented_driver_candidate"), "unexpected implementation claim")
        require(plan["console_validation"] in ("not_run", "passed_minimal_probe_only", "failed_minimal_probe"), "unexpected console claim")
        require(plan.get("evidence_document") and (ROOT / plan["evidence_document"]).is_file(), "missing scoped evidence document")
    else:
        require(plan["implementation_status"] == "not_implemented_by_this_task", "unexpected implementation claim")
        require(plan["console_validation"] == "not_run", "unexpected console claim")
        require(plan["console_allowed"] is False, "restriction changed")
    require((folder / "verification.md").is_file(), "missing verification protocol")
    template = read_json(folder / "result.template.json")
    require(template["base_commit"] == plan["base_commit"], "template base mismatch")
    check_record(template, experiment)
    return {"experiment": experiment["id"], "plan": "valid", "benchmark": plan["console_validation"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    check = sub.add_parser("check")
    check.add_argument("experiment_id", nargs="?")
    compare = sub.add_parser("compare")
    compare.add_argument("record", type=Path)
    args = parser.parse_args()
    data = catalog()
    if args.command == "list":
        for item in data["experiments"]:
            print(item["id"] + "\t" + item["branch"] + "\t" + item["title"])
        return
    if args.command == "check":
        result = {"catalog": "valid", "experiments": len(data["experiments"]), "console_access": False}
        if args.experiment_id:
            result = check_plan(data, find_experiment(data, args.experiment_id))
    else:
        record = read_json(args.record)
        experiment = find_experiment(data, record.get("experiment_id"))
        folder = ROOT / "docs/experiments" / experiment["id"]
        plan = read_json(folder / "plan.json")
        require(plan["base_commit"] == record.get("base_commit"), "record base differs from branch plan")
        result = check_record(record, experiment)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as error:
        print("error: " + str(error), file=sys.stderr)
        sys.exit(1)
