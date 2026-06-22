"""
tests/test_schedule_validator.py
=================================
Tests for ScheduleValidator using the corrected worker-slot format.

skill_level_requirements must be worker-slot indexed:
  len(level_req) == sum(skill_requirements)

All fixtures use the canonical format.
"""

import unittest
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.validation.schedule_validator import ScheduleValidator


class MockActivity:
    def __init__(self, act_id, duration, predecessors, skill_reqs, level_reqs):
        self.id = act_id
        self.duration = duration
        self.predecessors = predecessors
        self.skill_requirements = skill_reqs
        # level_reqs must be WORKER-SLOT indexed: len == sum(skill_reqs)
        self.skill_level_requirements = level_reqs


class MockResource:
    def __init__(self, res_id, skills, levels):
        self.id = res_id
        self.skills = skills
        self.skill_levels = levels


class MockInstance:
    def __init__(self, activities, resources):
        self.num_activities = len(activities)
        self.num_resources = len(resources)
        self.num_skills = 2
        self.activities = activities
        self.resources = resources


class TestScheduleValidator(unittest.TestCase):
    def setUp(self):
        # Activity 0: dummy (dur=0, no skills)
        # skill_req=[0,0] → sum=0 → level_req=[]
        self.a0 = MockActivity(0, 0, [], [0, 0], [])

        # Activity 1: dur=2, needs 1 worker with skill 0 at level 2
        # skill_req=[1,0] → sum=1 → level_req=[2]  (ONE slot, level 2)
        self.a1 = MockActivity(1, 2, [0], [1, 0], [2])

        # Activity 2: dur=3, needs 1 worker with skill 1 at level 1
        # skill_req=[0,1] → sum=1 → level_req=[1]
        self.a2 = MockActivity(2, 3, [1], [0, 1], [1])

        # r0: has skill 0 at level 2, no skill 1
        self.r0 = MockResource(0, [1, 0], [2, 0])
        # r1: no skill 0, skill 1 at level 1
        self.r1 = MockResource(1, [0, 1], [0, 1])

        self.instance = MockInstance([self.a0, self.a1, self.a2], [self.r0, self.r1])

    def test_valid_schedule(self):
        schedule = [
            (0, 0, 0, []),
            (1, 0, 2, [0]),   # r0 covers act1: skill 0 level 2 >= 2 ✓
            (2, 2, 5, [1])    # r1 covers act2: skill 1 level 1 >= 1 ✓
        ]
        result = ScheduleValidator.validate(self.instance, schedule, 5)
        self.assertTrue(result["is_valid"], msg=str(result["errors"]))
        self.assertEqual(result["computed_makespan"], 5)

    def test_missing_activity(self):
        schedule = [
            (0, 0, 0, []),
            (1, 0, 2, [0])
            # activity 2 is missing
        ]
        result = ScheduleValidator.validate(self.instance, schedule, 2)
        self.assertFalse(result["is_valid"])
        # New validator formats missing as sorted list
        self.assertIn("Missing activities in schedule: [2]", result["errors"])

    def test_precedence_violation(self):
        schedule = [
            (0, 0, 0, []),
            (1, 0, 2, [0]),
            (2, 1, 4, [1])  # starts at 1, before act1 finishes at 2
        ]
        result = ScheduleValidator.validate(self.instance, schedule, 4)
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["precedence_violations"], 1)

    def test_resource_overlap(self):
        # Act2 also uses r0 which overlaps with act1 [0,2)
        schedule = [
            (0, 0, 0, []),
            (1, 0, 2, [0]),
            (2, 1, 4, [0])   # r0 overlaps [0,2) and [1,4)
        ]
        result = ScheduleValidator.validate(self.instance, schedule, 4)
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["resource_conflicts"], 1)

    def test_skill_violation(self):
        # r1 assigned to act1 which needs skill 0; r1 has no skill 0
        schedule = [
            (0, 0, 0, []),
            (1, 0, 2, [1]),   # r1 doesn't have skill 0 → skill violation
            (2, 2, 5, [0])    # r0 doesn't have skill 1 → skill violation
        ]
        result = ScheduleValidator.validate(self.instance, schedule, 5)
        self.assertFalse(result["is_valid"])
        self.assertGreaterEqual(result["skill_violations"], 1)

    def test_level_violation(self):
        # r2: has skill 0 but at level 1 (activity needs level 2)
        r2 = MockResource(2, [1, 0], [1, 0])
        instance = MockInstance([self.a0, self.a1, self.a2], [self.r0, self.r1, r2])
        schedule = [
            (0, 0, 0, []),
            (1, 0, 2, [2]),   # r2 has skill 0 but level 1 < required 2 → level violation
            (2, 2, 5, [1])
        ]
        result = ScheduleValidator.validate(instance, schedule, 5)
        self.assertFalse(result["is_valid"])
        self.assertGreaterEqual(result["level_violations"], 1)


if __name__ == '__main__':
    unittest.main()
