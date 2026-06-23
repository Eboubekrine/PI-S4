"""Validation of strict makespan result files before ML ingestion."""

import math
from typing import Any, Dict, Iterable, Tuple


def validate_training_result(
    data: Dict[str, Any], algorithms: Iterable[str]
) -> Tuple[bool, str]:
    """Accept only complete results produced by strict validated generation."""

    if data.get("status") != "VALID_INSTANCE":
        return False, "Result status is not VALID_INSTANCE."
    results = data.get("results")
    if not isinstance(results, dict):
        return False, "Result payload has no results mapping."

    for algorithm in algorithms:
        result = results.get(algorithm)
        if not isinstance(result, dict):
            return False, f"Missing priority-rule result: {algorithm}."
        if result.get("success") is not True:
            return False, f"Priority rule {algorithm} is not successful."
        makespan = result.get("makespan")
        if (
            not isinstance(makespan, (int, float))
            or isinstance(makespan, bool)
            or not math.isfinite(makespan)
            or makespan < 0
        ):
            return False, f"Priority rule {algorithm} has an invalid makespan."
    return True, "VALID_INSTANCE"
