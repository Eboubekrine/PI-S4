"""Canonical worker-slot expansion and matching for MSRCPSP constraints."""

from dataclasses import asdict, dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence


@dataclass(frozen=True)
class RequiredWorkerSlot:
    """One worker slot in canonical skill order."""

    skill_index: int
    slot_index: int
    required_level: int
    flat_index: int

    def to_dict(self) -> Dict[str, int]:
        return asdict(self)


class WorkerSlotParseError(ValueError):
    """Structured invalid-input error for inconsistent worker-slot arrays."""

    code = "INVALID_SKILL_LEVEL_REQUIREMENT_LENGTH"

    def __init__(self, activity_id: Any, expected_length: int, actual_length: int):
        self.activity_id = activity_id
        self.expected_length = expected_length
        self.actual_length = actual_length
        super().__init__(
            f"Task {activity_id}: expected {expected_length} skill-level entries "
            f"(sum of skill requirements), found {actual_length}."
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "task_id": self.activity_id,
            "expected_length": self.expected_length,
            "actual_length": self.actual_length,
            "message": str(self),
        }


@dataclass(frozen=True)
class SlotAssignmentResult:
    """Result of exact distinct-resource matching for a slot collection."""

    success: bool
    assignments: List[int]
    eligible_resources_per_slot: Dict[int, List[int]]

    def __iter__(self):
        """Preserve the historical ``success, resources = result`` API."""
        yield self.success
        yield self.assignments


def expand_required_worker_slots(activity: Any) -> List[RequiredWorkerSlot]:
    """Expand flattened levels with cumulative skill-count offsets."""

    counts = list(activity.skill_requirements)
    levels = list(activity.skill_level_requirements)
    expected_length = sum(counts)
    if len(levels) != expected_length:
        raise WorkerSlotParseError(activity.id, expected_length, len(levels))

    slots: List[RequiredWorkerSlot] = []
    offset = 0
    for skill_index, count in enumerate(counts):
        if count < 0:
            raise ValueError(
                f"Task {activity.id}: skill {skill_index} has negative worker count {count}."
            )
        for slot_index in range(count):
            flat_index = offset + slot_index
            slots.append(
                RequiredWorkerSlot(
                    skill_index=skill_index,
                    slot_index=slot_index,
                    required_level=levels[flat_index],
                    flat_index=flat_index,
                )
            )
        offset += count
    return slots


def resource_is_eligible(resource: Any, slot: RequiredWorkerSlot) -> bool:
    """Return whether a resource satisfies one slot's skill and level."""

    skill = slot.skill_index
    has_skill = skill < len(resource.skills) and resource.skills[skill] > 0
    level = resource.skill_levels[skill] if skill < len(resource.skill_levels) else 0
    return has_skill and level >= slot.required_level


def find_distinct_resource_assignment(
    slots: Sequence[RequiredWorkerSlot],
    resources: Iterable[Any],
    allowed_resource_ids: Optional[Iterable[int]] = None,
) -> SlotAssignmentResult:
    """Find a deterministic full bipartite matching, returned in slot order."""

    allowed = set(allowed_resource_ids) if allowed_resource_ids is not None else None
    ordered_resources = sorted(
        (resource for resource in resources if allowed is None or resource.id in allowed),
        key=lambda resource: resource.id,
    )
    eligible: Dict[int, List[int]] = {
        slot.flat_index: [
            resource.id
            for resource in ordered_resources
            if resource_is_eligible(resource, slot)
        ]
        for slot in slots
    }

    matched_resource_to_slot: Dict[int, int] = {}
    matched_slot_to_resource: Dict[int, int] = {}

    def augment(flat_index: int, visited_resources: set) -> bool:
        for resource_id in eligible[flat_index]:
            if resource_id in visited_resources:
                continue
            visited_resources.add(resource_id)
            previous_slot = matched_resource_to_slot.get(resource_id)
            if previous_slot is None or augment(previous_slot, visited_resources):
                matched_resource_to_slot[resource_id] = flat_index
                matched_slot_to_resource[flat_index] = resource_id
                return True
        return False

    # Constrained slots first reduces backtracking while preserving determinism.
    matching_order = sorted(
        slots,
        key=lambda slot: (
            len(eligible[slot.flat_index]),
            -slot.required_level,
            slot.skill_index,
            slot.slot_index,
        ),
    )
    success = all(augment(slot.flat_index, set()) for slot in matching_order)
    assignments = (
        [matched_slot_to_resource[slot.flat_index] for slot in slots]
        if success
        else []
    )
    return SlotAssignmentResult(success, assignments, eligible)


def validate_worker_slot_invariant(activity: Any) -> Dict[str, Any]:
    """Return a structured invariant report without raising."""

    expected = sum(activity.skill_requirements)
    actual = len(activity.skill_level_requirements)
    if expected != actual:
        return WorkerSlotParseError(activity.id, expected, actual).to_dict() | {
            "is_valid": False
        }
    return {
        "is_valid": True,
        "code": "VALID_WORKER_SLOT_MAPPING",
        "task_id": activity.id,
        "expected_length": expected,
        "actual_length": actual,
    }
