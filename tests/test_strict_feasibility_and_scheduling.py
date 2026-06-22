import os
import json
import tempfile
import unittest

from makespan_calculator import calculate_makespans_for_instances
from msrcpsp_final import (
    Activity,
    MSRCPSPParser,
    MSRCPSPScheduler,
    ProjectInstance,
    Resource,
)
from src.validation.instance_feasibility import (
    check_activity_feasibility,
    check_instance_feasibility,
)
from src.validation.schedule_validator import ScheduleValidator


def feasible_instance():
    activities = [
        Activity(0, 0, [1], [], [0, 0], []),
        Activity(1, 2, [2], [0], [1, 1], [1, 2]),
        Activity(2, 0, [], [1], [0, 0], []),
    ]
    resources = [
        Resource(0, [1, 1], [1, 2]),
        Resource(1, [1, 0], [1, 0]),
    ]
    return ProjectInstance(3, 2, 2, 2, 2, 2, activities, resources)


class StrictFeasibilityAndSchedulingTests(unittest.TestCase):
    def test_exact_matching_avoids_greedy_false_rejection(self):
        instance = feasible_instance()
        report = check_instance_feasibility(instance)
        self.assertTrue(report["is_feasible"])
        result = MSRCPSPScheduler(instance).schedule_with_priority("EST")
        self.assertTrue(result.success)
        task = next(entry for entry in result.schedule if entry[0] == 1)
        self.assertEqual(task[3], [1, 0])
        validation = ScheduleValidator.validate(
            instance, result.schedule, result.makespan
        )
        self.assertTrue(validation["is_valid"], validation["errors"])

    def test_three_slots_rejected_when_only_two_resources_qualify(self):
        activity = Activity(5, 1, [], [], [3], [2, 2, 2])
        resources = [
            Resource(0, [1], [2]),
            Resource(1, [1], [3]),
            Resource(2, [1], [1]),
        ]
        report = check_activity_feasibility(activity, resources)
        self.assertFalse(report["is_feasible"])
        self.assertEqual(
            report["reason"], "INSUFFICIENT_DISTINCT_QUALIFIED_RESOURCES"
        )

    def test_scheduler_returns_structured_static_failure(self):
        activity = Activity(0, 1, [], [], [3], [2, 2, 2])
        instance = ProjectInstance(
            1,
            2,
            1,
            2,
            1,
            1,
            [activity],
            [Resource(0, [1], [2]), Resource(1, [1], [2])],
        )
        result = MSRCPSPScheduler(instance).schedule_with_priority("EST")
        self.assertFalse(result.success)
        self.assertEqual(result.failure_code, "TASK_RESOURCE_ASSIGNMENT_INFEASIBLE")
        self.assertEqual(result.task_id, 0)
        self.assertIn("required_slots", result.details)

    def test_validator_rejects_duplicate_resource_in_same_task(self):
        instance = feasible_instance()
        schedule = [(0, 0, 0, []), (1, 0, 2, [0, 0]), (2, 2, 2, [])]
        validation = ScheduleValidator.validate(instance, schedule, 2)
        self.assertFalse(validation["is_valid"])
        self.assertTrue(
            any("reuses resources" in message for message in validation["errors"])
        )

    def test_validator_reports_exact_low_level_slot(self):
        instance = feasible_instance()
        instance.resources[0].skill_levels[1] = 1
        schedule = [(0, 0, 0, []), (1, 0, 2, [1, 0]), (2, 2, 2, [])]
        validation = ScheduleValidator.validate(instance, schedule, 2)
        self.assertFalse(validation["is_valid"])
        self.assertIn(
            "Task 1, skill 1, slot 0 requires level >= 2, but assigned "
            "resource 0 has level 1.",
            validation["errors"],
        )

    def test_parse_schedule_validate_and_generate_label(self):
        contents = """\\* Project Module *\\
3 2 2 2
2
2
0 1 2
2 1 3
0 0
\\* Workforce Module *\\
1 1
1 0
\\* Workforce Module with Skill Levels *\\
1 2
1 0
\\* Skill Requirements Module *\\
0 0
1 1
0 0
\\* Skill Level Requirements Module *\\
-1
1 2
-1
"""
        with tempfile.TemporaryDirectory() as root:
            instances_dir = os.path.join(root, "instances")
            results_dir = os.path.join(root, "results")
            reports_dir = os.path.join(root, "reports")
            os.makedirs(instances_dir)
            path = os.path.join(instances_dir, "small.msrcp")
            with open(path, "w", encoding="ascii") as handle:
                handle.write(contents)

            instance = MSRCPSPParser.parse_file(path)
            self.assertTrue(check_instance_feasibility(instance)["is_feasible"])
            scheduling = MSRCPSPScheduler(instance).schedule_with_priority("EST")
            self.assertTrue(scheduling.success)
            self.assertTrue(
                ScheduleValidator.validate(
                    instance, scheduling.schedule, scheduling.makespan
                )["is_valid"]
            )
            generated, summary = calculate_makespans_for_instances(
                instances_dir, results_dir, 1, True, reports_dir
            )
            self.assertIn("small", generated)
            self.assertEqual(summary["successful_instances"], 1)

    def test_dataset_excludes_static_infeasibility_without_label(self):
        contents = """\\* Project Module *\\
1 2 1 2
1
1
1 0
\\* Workforce Module *\\
1
1
\\* Workforce Module with Skill Levels *\\
2
2
\\* Skill Requirements Module *\\
3
\\* Skill Level Requirements Module *\\
2 2 2
"""
        with tempfile.TemporaryDirectory() as root:
            instances_dir = os.path.join(root, "instances")
            results_dir = os.path.join(root, "results")
            reports_dir = os.path.join(root, "reports")
            os.makedirs(instances_dir)
            with open(
                os.path.join(instances_dir, "infeasible.msrcp"),
                "w",
                encoding="ascii",
            ) as handle:
                handle.write(contents)

            generated, summary = calculate_makespans_for_instances(
                instances_dir, results_dir, 1, True, reports_dir
            )
            self.assertEqual(generated, {})
            self.assertEqual(summary["successful_instances"], 0)
            self.assertFalse(
                os.path.exists(
                    os.path.join(
                        results_dir,
                        "makespan_details",
                        "infeasible_makespans.json",
                    )
                )
            )
            with open(
                os.path.join(reports_dir, "dataset_quality_report.json"),
                encoding="utf-8",
            ) as handle:
                report = json.load(handle)
            self.assertEqual(
                report["status_counts"]["INFEASIBLE_INSTANCE_STATIC"], 1
            )


if __name__ == "__main__":
    unittest.main()
