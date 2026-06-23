#!/usr/bin/env python3
"""Generate scientifically valid MSRCPSP makespan labels."""

import argparse
import json
import os
import random
import statistics
import time
from typing import Any, Dict, Optional, Tuple

from msrcpsp_final import MSRCPSPParser, MSRCPSPScheduler
from src.validation.instance_feasibility import (
    STATUS_INVALID_INPUT,
    check_instance_feasibility,
)
from src.validation.schedule_validator import ScheduleValidator


ALGORITHMS = [
    "EST", "LFT", "MSLF", "MNSLK", "SPT", "LPT",
    "FCFS", "LST", "GRPW", "GRPW*", "MIS",
]
QUALITY_STATUSES = [
    "INFEASIBLE_INSTANCE_STATIC",
    "INVALID_INPUT_FORMAT",
    "SCHEDULER_FAILURE",
    "INVALID_SCHEDULE_VALIDATION",
    "MISSING_PRIORITY_RULE_RESULT",
    "VALID_INSTANCE",
]


def _write_quality_report(
    report: Dict[str, Any], report_dir: str, report_basename: str
) -> None:
    os.makedirs(report_dir, exist_ok=True)
    json_path = os.path.join(report_dir, f"{report_basename}.json")
    md_path = os.path.join(report_dir, f"{report_basename}.md")
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=True)

    with open(md_path, "w", encoding="utf-8") as handle:
        handle.write("# Dataset Quality Report\n\n")
        handle.write(f"- Total found: {report['total_instances_found']}\n")
        handle.write(f"- Processed: {report['total_instances_processed']}\n")
        handle.write(f"- Valid: {report['valid_instances']}\n")
        handle.write(f"- Excluded: {report['excluded_instances']}\n\n")
        handle.write(f"- Seed: {report['execution']['seed']}\n")
        handle.write(f"- Command: `{report['execution']['command']}`\n\n")
        handle.write(f"- Runtime seconds: {report['execution']['runtime_seconds']}\n\n")
        handle.write("## Selected Instance IDs\n\n")
        for instance_id in report["selected_instance_ids"]:
            handle.write(f"- {instance_id}\n")
        handle.write("\n")
        handle.write("## Status Counts\n\n")
        for status in QUALITY_STATUSES:
            handle.write(f"- {status}: {report['status_counts'][status]}\n")
        handle.write("\n## Rule Failures\n\n")
        for rule in ALGORITHMS:
            counts = report["rule_failures"][rule]
            handle.write(
                f"- {rule}: valid={report['valid_schedules_by_rule'][rule]}, "
                f"scheduler={counts['SCHEDULER_FAILURE']}, "
                f"validation={counts['INVALID_SCHEDULE_VALIDATION']}\n"
            )
        handle.write("\n## Makespan Summary By Rule\n\n")
        for rule in ALGORITHMS:
            summary = report["makespan_summary_by_rule"][rule]
            handle.write(
                f"- {rule}: count={summary['count']}, min={summary['min']}, "
                f"max={summary['max']}, mean={summary['mean']}, "
                f"median={summary['median']}\n"
            )
        handle.write("\n## Exclusion Examples\n\n")
        if not report["exclusion_examples"]:
            handle.write("- None.\n")
        for outcome in report["exclusion_examples"]:
            handle.write(
                f"- {outcome['instance']}: {outcome['status']}"
                f"{(' - ' + outcome['reason']) if outcome.get('reason') else ''}\n"
            )
            for task in outcome.get("infeasible_tasks", []):
                handle.write(
                    f"  - task {task['task_id']}: {task['reason']}; "
                    f"eligible={task['eligible_resources_per_slot']}\n"
                )
        handle.write("\n## Validated Schedule Examples\n\n")
        valid_examples = report["examples"]["feasible_strict_schedules"]
        if not valid_examples:
            handle.write("- None.\n")
        for example in valid_examples:
            handle.write(
                f"- Instance: {example['instance']}\n"
                f"- Rule: {example['rule']}\n"
                f"- Makespan: {example['makespan']}\n"
                f"- Scheduled tasks: {len(example['schedule'])}\n"
                f"- Schedule: `{example['schedule']}`\n"
            )


def calculate_makespans_for_instances(
    instances_dir: str = "./Instances",
    results_dir: str = "./resultats",
    max_instances: Optional[int] = None,
    strict: bool = True,
    report_dir: str = "./outputs/reports",
    seed: int = 42,
    report_basename: str = "dataset_quality_report",
    execution_command: str = "library call",
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Generate labels only for statically feasible, strictly valid instances."""

    started_at = time.perf_counter()
    if not strict:
        raise ValueError(
            "Relaxed scheduling is diagnostic-only and cannot generate ML labels."
        )
    random.seed(seed)
    os.makedirs(results_dir, exist_ok=True)
    details_dir = os.path.join(results_dir, "makespan_details")
    os.makedirs(details_dir, exist_ok=True)

    instance_files = sorted(
        filename
        for filename in os.listdir(instances_dir)
        if filename.endswith(".msrcp")
    )
    total_found = len(instance_files)
    selected_files = (
        instance_files[:max_instances] if max_instances is not None else instance_files
    )
    selected_instance_ids = [
        os.path.splitext(filename)[0] for filename in selected_files
    ]

    report = {
        "total_instances_found": total_found,
        "sample_size": len(selected_files),
        "selected_instance_ids": selected_instance_ids,
        "total_instances_processed": 0,
        "valid_instances": 0,
        "excluded_instances": 0,
        "status_counts": {status: 0 for status in QUALITY_STATUSES},
        "rule_failures": {
            rule: {
                "SCHEDULER_FAILURE": 0,
                "INVALID_SCHEDULE_VALIDATION": 0,
            }
            for rule in ALGORITHMS
        },
        "instance_outcomes": [],
        "valid_schedules_by_rule": {rule: 0 for rule in ALGORITHMS},
        "makespans_by_rule": {rule: [] for rule in ALGORITHMS},
        "makespan_summary_by_rule": {
            rule: {"count": 0, "min": None, "max": None, "mean": None, "median": None}
            for rule in ALGORITHMS
        },
        "execution": {"command": execution_command, "seed": seed},
        "examples": {
            "feasible_strict_schedules": [],
            "rejected_infeasible_task": None,
        },
    }
    all_results: Dict[str, Any] = {}

    for filename in selected_files:
        instance_name = os.path.splitext(filename)[0]
        filepath = os.path.join(instances_dir, filename)
        outcome: Dict[str, Any] = {"instance": instance_name}
        output_path = os.path.join(details_dir, f"{instance_name}_makespans.json")
        report["total_instances_processed"] += 1
        try:
            instance = MSRCPSPParser.parse_file(filepath)
            feasibility = check_instance_feasibility(instance)
            if not feasibility["is_feasible"]:
                status = (
                    "INVALID_INPUT_FORMAT"
                    if feasibility["status"] == STATUS_INVALID_INPUT
                    else "INFEASIBLE_INSTANCE_STATIC"
                )
                outcome.update(
                    status=status,
                    reason="Static per-activity staffing check failed.",
                    infeasible_tasks=feasibility["infeasible_tasks"],
                )
                if (
                    report["examples"]["rejected_infeasible_task"] is None
                    and feasibility["infeasible_tasks"]
                ):
                    report["examples"]["rejected_infeasible_task"] = {
                        "instance": instance_name,
                        **feasibility["infeasible_tasks"][0],
                    }
                if os.path.exists(output_path):
                    os.remove(output_path)
                report["status_counts"][status] += 1
                report["excluded_instances"] += 1
                report["instance_outcomes"].append(outcome)
                continue

            scheduler = MSRCPSPScheduler(instance)
            instance_results = {
                "instance": instance_name,
                "instance_info": {
                    "num_activities": instance.num_activities,
                    "num_resources": instance.num_resources,
                    "num_skills": instance.num_skills,
                },
                "status": "VALID_INSTANCE",
                "results": {},
            }
            scheduler_failures = []
            validation_failures = []

            for rule in ALGORITHMS:
                try:
                    scheduling = scheduler.schedule_with_priority(rule, strict=True)
                except Exception as exception:
                    failure = {
                        "success": False,
                        "makespan": None,
                        "failure_code": "SCHEDULER_EXCEPTION",
                        "task_id": None,
                        "details": {"message": str(exception)},
                    }
                    instance_results["results"][rule] = failure
                    scheduler_failures.append({"rule": rule, **failure})
                    report["rule_failures"][rule]["SCHEDULER_FAILURE"] += 1
                    continue
                if not scheduling.success:
                    failure = scheduling.to_dict()
                    failure.pop("schedule", None)
                    instance_results["results"][rule] = failure
                    scheduler_failures.append({"rule": rule, **failure})
                    report["rule_failures"][rule]["SCHEDULER_FAILURE"] += 1
                    continue

                try:
                    validation = ScheduleValidator.validate(
                        instance, scheduling.schedule, scheduling.makespan
                    )
                except Exception as exception:
                    validation = {
                        "is_valid": False,
                        "errors": [f"Validator exception: {exception}"],
                    }
                if not validation["is_valid"]:
                    instance_results["results"][rule] = {
                        "success": False,
                        "makespan": None,
                        "failure_code": "INVALID_SCHEDULE_VALIDATION",
                        "validation": validation,
                    }
                    validation_failures.append(
                        {"rule": rule, "validation": validation}
                    )
                    report["rule_failures"][rule][
                        "INVALID_SCHEDULE_VALIDATION"
                    ] += 1
                    continue

                instance_results["results"][rule] = {
                    "success": True,
                    "makespan": float(scheduling.makespan),
                }
                report["valid_schedules_by_rule"][rule] += 1
                report["makespans_by_rule"][rule].append(float(scheduling.makespan))
                if len(report["examples"]["feasible_strict_schedules"]) < 5:
                    report["examples"]["feasible_strict_schedules"].append(
                        {
                            "instance": instance_name,
                            "rule": rule,
                            "makespan": scheduling.makespan,
                            "schedule": scheduling.schedule,
                        }
                    )

            missing_rules = sorted(set(ALGORITHMS) - set(instance_results["results"]))
            if scheduler_failures:
                status = "SCHEDULER_FAILURE"
                outcome["scheduler_failures"] = scheduler_failures
            elif validation_failures:
                status = "INVALID_SCHEDULE_VALIDATION"
                outcome["validation_failures"] = validation_failures
            elif missing_rules:
                status = "MISSING_PRIORITY_RULE_RESULT"
                outcome["missing_rules"] = missing_rules
            else:
                status = "VALID_INSTANCE"

            outcome["status"] = status
            report["status_counts"][status] += 1
            if status != "VALID_INSTANCE":
                if os.path.exists(output_path):
                    os.remove(output_path)
                report["excluded_instances"] += 1
                report["instance_outcomes"].append(outcome)
                continue

            all_results[instance_name] = instance_results
            with open(output_path, "w", encoding="utf-8") as handle:
                json.dump(instance_results, handle, indent=2, sort_keys=True)
            report["valid_instances"] += 1
            report["instance_outcomes"].append(outcome)
        except Exception as exception:
            if os.path.exists(output_path):
                os.remove(output_path)
            outcome.update(status="INVALID_INPUT_FORMAT", reason=str(exception))
            report["status_counts"]["INVALID_INPUT_FORMAT"] += 1
            report["excluded_instances"] += 1
            report["instance_outcomes"].append(outcome)

    summary = {
        "total_instances": len(selected_files),
        "successful_instances": report["valid_instances"],
        "success_rate": (
            100.0 * report["valid_instances"] / len(selected_files)
            if selected_files
            else 0.0
        ),
        "algorithms": ALGORITHMS,
        "seed": seed,
    }
    with open(
        os.path.join(results_dir, "makespan_summary.json"), "w", encoding="utf-8"
    ) as handle:
        json.dump(summary, handle, indent=2, sort_keys=True)
    report["exclusion_examples"] = [
        outcome
        for outcome in report["instance_outcomes"]
        if outcome["status"] != "VALID_INSTANCE"
    ][:5]
    for rule, values in report["makespans_by_rule"].items():
        if values:
            report["makespan_summary_by_rule"][rule] = {
                "count": len(values),
                "min": min(values),
                "max": max(values),
                "mean": statistics.fmean(values),
                "median": statistics.median(values),
            }
    report["execution"]["runtime_seconds"] = round(time.perf_counter() - started_at, 6)
    _write_quality_report(report, report_dir, report_basename)
    return all_results, summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--strict", action="store_true", help="Compatibility flag; strict is mandatory."
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--instances-dir", default="./Instances")
    parser.add_argument("--results-dir", default="./resultats")
    parser.add_argument("--report-dir", default="./outputs/reports")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--report-basename", default="dataset_quality_report")
    arguments = parser.parse_args()
    command = (
        f"python makespan_calculator.py --strict --limit {arguments.limit} "
        f"--seed {arguments.seed} --results-dir {arguments.results_dir} "
        f"--report-dir {arguments.report_dir} "
        f"--report-basename {arguments.report_basename}"
    )
    calculate_makespans_for_instances(
        instances_dir=arguments.instances_dir,
        results_dir=arguments.results_dir,
        max_instances=arguments.limit,
        strict=True,
        report_dir=arguments.report_dir,
        seed=arguments.seed,
        report_basename=arguments.report_basename,
        execution_command=command,
    )
