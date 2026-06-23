"""Static per-activity feasibility checks for strict MSRCPSP scheduling."""

from typing import Any, Dict, List

from src.worker_slot_parser import (
    WorkerSlotParseError,
    expand_required_worker_slots,
    find_distinct_resource_assignment,
)

STATUS_VALID = "VALID_INSTANCE"
STATUS_INFEASIBLE = "INFEASIBLE_INSTANCE_STATIC"
STATUS_INVALID_INPUT = "INVALID_INPUT_FORMAT"


def _reason_for_failed_matching(slots, resources, eligible) -> str:
    for slot in slots:
        if eligible[slot.flat_index]:
            continue
        resources_with_skill = [
            resource
            for resource in resources
            if slot.skill_index < len(resource.skills)
            and resource.skills[slot.skill_index] > 0
        ]
        if not resources_with_skill:
            return "REQUIRED_SKILL_UNAVAILABLE"
        return "REQUIRED_LEVEL_UNAVAILABLE"
    return "INSUFFICIENT_DISTINCT_QUALIFIED_RESOURCES"


def check_activity_feasibility(activity: Any, resources: List[Any]) -> Dict[str, Any]:
    """Check whether one activity can be staffed in isolation."""

    try:
        slots = expand_required_worker_slots(activity)
    except WorkerSlotParseError as error:
        return {
            "task_id": activity.id,
            "is_feasible": False,
            "status": STATUS_INVALID_INPUT,
            "reason": error.code,
            "error": error.to_dict(),
            "required_slots": [],
            "eligible_resources_per_slot": {},
        }

    matching = find_distinct_resource_assignment(slots, resources)
    report = {
        "task_id": activity.id,
        "is_feasible": matching.success,
        "status": STATUS_VALID if matching.success else STATUS_INFEASIBLE,
        "reason": None,
        "required_slots": [slot.to_dict() for slot in slots],
        "eligible_resources_per_slot": matching.eligible_resources_per_slot,
    }
    if not matching.success:
        report["reason"] = _reason_for_failed_matching(
            slots, resources, matching.eligible_resources_per_slot
        )
    return report


def check_instance_feasibility(instance: Any) -> Dict[str, Any]:
    """Return exact task-level reasons for static infeasibility or invalid input."""

    task_reports = [
        check_activity_feasibility(activity, instance.resources)
        for activity in instance.activities
    ]
    failures = [report for report in task_reports if not report["is_feasible"]]
    invalid = [report for report in failures if report["status"] == STATUS_INVALID_INPUT]
    status = (
        STATUS_INVALID_INPUT
        if invalid
        else STATUS_INFEASIBLE
        if failures
        else STATUS_VALID
    )
    return {
        "is_feasible": not failures,
        "status": status,
        "infeasible_tasks": failures,
        "checked_task_count": len(task_reports),
        "task_reports": task_reports,
    }
