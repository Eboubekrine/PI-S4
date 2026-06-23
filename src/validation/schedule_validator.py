"""Strict, slot-aware validation for MSRCPSP schedules."""

from typing import Any, Dict, List, Tuple

from src.worker_slot_parser import WorkerSlotParseError, expand_required_worker_slots


class ScheduleValidator:
    """Validate completeness, timing, and exact worker-slot assignments."""

    @staticmethod
    def validate(
        instance: Any, schedule: List[Tuple], expected_makespan: float
    ) -> Dict[str, Any]:
        result = {
            "is_valid": True,
            "errors": [],
            "scheduled_tasks": len(schedule),
            "total_tasks": instance.num_activities,
            "precedence_violations": 0,
            "resource_conflicts": 0,
            "skill_violations": 0,
            "level_violations": 0,
            "assignment_violations": 0,
            "computed_makespan": 0,
        }

        def error(message: str) -> None:
            result["is_valid"] = False
            result["errors"].append(message)

        activity_by_id = {activity.id: activity for activity in instance.activities}
        resource_by_id = {resource.id: resource for resource in instance.resources}
        scheduled_ids = [entry[0] for entry in schedule]
        duplicate_tasks = sorted(
            task_id for task_id in set(scheduled_ids) if scheduled_ids.count(task_id) > 1
        )
        if duplicate_tasks:
            error(f"Duplicate activities found in schedule: {duplicate_tasks}")

        unknown_tasks = sorted(set(scheduled_ids) - set(activity_by_id))
        if unknown_tasks:
            error(f"Unknown activities in schedule: {unknown_tasks}")

        missing = sorted(set(activity_by_id) - set(scheduled_ids))
        if missing:
            error(f"Missing activities in schedule: {missing}")

        schedule_by_id = {
            task_id: (start, end, list(resource_ids))
            for task_id, start, end, resource_ids in schedule
            if task_id in activity_by_id
        }
        resource_timeline: Dict[int, List[Tuple[float, float, int]]] = {}

        for task_id, (start, end, resource_ids) in schedule_by_id.items():
            activity = activity_by_id[task_id]
            if start < 0:
                error(f"Task {task_id} starts before time zero: {start}.")
            if end < start:
                error(f"Task {task_id} ends before it starts ({start} -> {end}).")
            if end - start != activity.duration:
                error(
                    f"Task {task_id} duration is {end - start}; expected "
                    f"{activity.duration}."
                )

            for predecessor_id in activity.predecessors:
                if predecessor_id not in schedule_by_id:
                    continue
                predecessor_end = schedule_by_id[predecessor_id][1]
                if start < predecessor_end:
                    result["precedence_violations"] += 1
                    error(
                        f"Task {task_id} starts at {start} before predecessor "
                        f"{predecessor_id} finishes at {predecessor_end}."
                    )

            try:
                slots = expand_required_worker_slots(activity)
            except WorkerSlotParseError as parse_error:
                result["assignment_violations"] += 1
                error(str(parse_error))
                continue

            if len(resource_ids) != len(slots):
                result["assignment_violations"] += 1
                error(
                    f"Task {task_id} requires {len(slots)} worker slots, but "
                    f"{len(resource_ids)} resources were assigned."
                )

            duplicate_resources = sorted(
                resource_id
                for resource_id in set(resource_ids)
                if resource_ids.count(resource_id) > 1
            )
            if duplicate_resources:
                result["assignment_violations"] += 1
                error(
                    f"Task {task_id} reuses resources across worker slots: "
                    f"{duplicate_resources}."
                )

            for slot, resource_id in zip(slots, resource_ids):
                resource = resource_by_id.get(resource_id)
                if resource is None:
                    result["assignment_violations"] += 1
                    error(
                        f"Task {task_id}, skill {slot.skill_index}, slot "
                        f"{slot.slot_index} uses unknown resource {resource_id}."
                    )
                    continue
                if (
                    slot.skill_index >= len(resource.skills)
                    or resource.skills[slot.skill_index] <= 0
                ):
                    result["skill_violations"] += 1
                    error(
                        f"Task {task_id}, skill {slot.skill_index}, slot "
                        f"{slot.slot_index} is assigned resource {resource_id}, "
                        "which does not possess the skill."
                    )
                    continue
                resource_level = (
                    resource.skill_levels[slot.skill_index]
                    if slot.skill_index < len(resource.skill_levels)
                    else 0
                )
                if resource_level < slot.required_level:
                    result["level_violations"] += 1
                    error(
                        f"Task {task_id}, skill {slot.skill_index}, slot "
                        f"{slot.slot_index} requires level >= {slot.required_level}, "
                        f"but assigned resource {resource_id} has level "
                        f"{resource_level}."
                    )

            for resource_id in set(resource_ids):
                if resource_id in resource_by_id:
                    resource_timeline.setdefault(resource_id, []).append(
                        (start, end, task_id)
                    )

        for resource_id, intervals in resource_timeline.items():
            ordered = sorted(intervals)
            for index, (start, end, task_id) in enumerate(ordered):
                for other_start, other_end, other_task_id in ordered[index + 1:]:
                    if other_start >= end:
                        break
                    if start < other_end and other_start < end:
                        result["resource_conflicts"] += 1
                        error(
                            f"Resource {resource_id} overlaps: task {task_id} "
                            f"[{start}, {end}) and task {other_task_id} "
                            f"[{other_start}, {other_end})."
                        )

        computed_makespan = max(
            (end for _, _, end, _ in schedule), default=0
        )
        result["computed_makespan"] = computed_makespan
        if expected_makespan is not None and expected_makespan != float("inf"):
            if computed_makespan != expected_makespan:
                error(
                    f"Makespan mismatch: schedule ends at {computed_makespan}, "
                    f"expected {expected_makespan}."
                )
        return result
