import unittest
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.validation.schedule_validator import ScheduleValidator

# Mock classes for testing
class MockActivity:
    def __init__(self, act_id, duration, predecessors, skill_reqs, level_reqs):
        self.id = act_id
        self.duration = duration
        self.predecessors = predecessors
        self.skill_requirements = skill_reqs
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
        self.a0 = MockActivity(0, 0, [], [0, 0], [0, 0])
        self.a1 = MockActivity(1, 2, [0], [1, 0], [2, 0])
        self.a2 = MockActivity(2, 3, [1], [0, 1], [0, 1])
        
        self.r0 = MockResource(0, [1, 0], [2, 0])
        self.r1 = MockResource(1, [0, 1], [0, 1])
        
        self.instance = MockInstance([self.a0, self.a1, self.a2], [self.r0, self.r1])

    def test_valid_schedule(self):
        schedule = [
            (0, 0, 0, []),
            (1, 0, 2, [0]),
            (2, 2, 5, [1])
        ]
        result = ScheduleValidator.validate(self.instance, schedule, 5)
        self.assertTrue(result["is_valid"])
        self.assertEqual(result["computed_makespan"], 5)

    def test_missing_activity(self):
        schedule = [
            (0, 0, 0, []),
            (1, 0, 2, [0])
        ]
        result = ScheduleValidator.validate(self.instance, schedule, 2)
        self.assertFalse(result["is_valid"])
        self.assertIn("Missing activities in schedule: {2}", result["errors"])

    def test_precedence_violation(self):
        schedule = [
            (0, 0, 0, []),
            (1, 0, 2, [0]),
            (2, 1, 4, [1]) # Starts before 1 finishes
        ]
        result = ScheduleValidator.validate(self.instance, schedule, 4)
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["precedence_violations"], 1)

    def test_resource_overlap(self):
        schedule = [
            (0, 0, 0, []),
            (1, 0, 2, [0]),
            (2, 1, 4, [0]) # Same resource overlapping
        ]
        result = ScheduleValidator.validate(self.instance, schedule, 4)
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["resource_conflicts"], 1)

    def test_skill_violation(self):
        schedule = [
            (0, 0, 0, []),
            (1, 0, 2, [1]), # r1 doesn't have skill 0
            (2, 2, 5, [0])
        ]
        result = ScheduleValidator.validate(self.instance, schedule, 5)
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["skill_violations"], 2)

    def test_level_violation(self):
        # Create a resource with skill but insufficient level
        r2 = MockResource(2, [1, 0], [1, 0]) # level 1 instead of 2
        instance = MockInstance([self.a0, self.a1, self.a2], [self.r0, self.r1, r2])
        schedule = [
            (0, 0, 0, []),
            (1, 0, 2, [2]), # r2 assigned
            (2, 2, 5, [1])
        ]
        result = ScheduleValidator.validate(instance, schedule, 5)
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["level_violations"], 1)

if __name__ == '__main__':
    unittest.main()
