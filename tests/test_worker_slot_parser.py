"""
tests/test_worker_slot_parser.py
=================================
Unit tests for the canonical worker-slot parser (src.worker_slot_parser).

Tests the exact examples specified in the user requirements, plus edge cases.
"""

import sys
import os
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.worker_slot_parser import expand_required_worker_slots, WorkerSlotParseError, RequiredWorkerSlot


class MockActivity:
    """Minimal mock for the Activity dataclass."""
    def __init__(self, act_id, skill_requirements, skill_level_requirements, duration=1):
        self.id = act_id
        self.skill_requirements = skill_requirements
        self.skill_level_requirements = skill_level_requirements
        self.duration = duration


class TestExpandRequiredWorkerSlots(unittest.TestCase):

    # ── Canonical examples from the specification ──────────────────────────

    def test_example_1_three_workers_skill_1(self):
        """skill_req=[0,3,0,0], level_req=[1,1,2] → 3 slots for skill 1."""
        a = MockActivity(1, [0, 3, 0, 0], [1, 1, 2])
        slots = expand_required_worker_slots(a)
        self.assertEqual(len(slots), 3)
        self.assertEqual(slots[0].skill_index, 1)
        self.assertEqual(slots[0].required_level, 1)
        self.assertEqual(slots[1].skill_index, 1)
        self.assertEqual(slots[1].required_level, 1)
        self.assertEqual(slots[2].skill_index, 1)
        self.assertEqual(slots[2].required_level, 2)
        for i, s in enumerate(slots):
            self.assertEqual(s.slot_index, i)

    def test_example_2_two_workers_skill_3(self):
        """skill_req=[0,0,0,2], level_req=[3,4] → 2 slots for skill 3."""
        a = MockActivity(2, [0, 0, 0, 2], [3, 4])
        slots = expand_required_worker_slots(a)
        self.assertEqual(len(slots), 2)
        self.assertEqual(slots[0].skill_index, 3)
        self.assertEqual(slots[0].required_level, 3)
        self.assertEqual(slots[1].skill_index, 3)
        self.assertEqual(slots[1].required_level, 4)

    def test_example_3_four_workers_skill_2(self):
        """skill_req=[0,0,4,0], level_req=[1,1,2,4] → 4 slots for skill 2."""
        a = MockActivity(3, [0, 0, 4, 0], [1, 1, 2, 4])
        slots = expand_required_worker_slots(a)
        self.assertEqual(len(slots), 4)
        for s in slots:
            self.assertEqual(s.skill_index, 2)
        self.assertEqual([s.required_level for s in slots], [1, 1, 2, 4])

    # ── Edge cases ──────────────────────────────────────────────────────────

    def test_dummy_activity_no_workers(self):
        """Dummy activity with no skill requirements → empty slot list."""
        a = MockActivity(0, [0, 0, 0, 0], [], duration=0)
        slots = expand_required_worker_slots(a)
        self.assertEqual(slots, [])

    def test_single_worker_single_skill(self):
        """skill_req=[1,0,0,0], level_req=[5] → 1 slot for skill 0 level 5."""
        a = MockActivity(4, [1, 0, 0, 0], [5])
        slots = expand_required_worker_slots(a)
        self.assertEqual(len(slots), 1)
        self.assertEqual(slots[0].skill_index, 0)
        self.assertEqual(slots[0].required_level, 5)

    def test_multi_skill_multi_worker(self):
        """skill_req=[2,1,0,0], level_req=[3,4,2] → 3 slots: 2 for skill 0 then 1 for skill 1."""
        a = MockActivity(5, [2, 1, 0, 0], [3, 4, 2])
        slots = expand_required_worker_slots(a)
        self.assertEqual(len(slots), 3)
        self.assertEqual(slots[0].skill_index, 0)
        self.assertEqual(slots[0].required_level, 3)
        self.assertEqual(slots[1].skill_index, 0)
        self.assertEqual(slots[1].required_level, 4)
        self.assertEqual(slots[2].skill_index, 1)
        self.assertEqual(slots[2].slot_index, 0)
        self.assertEqual(slots[2].required_level, 2)

    def test_cumulative_offset_example(self):
        a = MockActivity(9, [2, 0, 3], [1, 2, 3, 1, 2])
        slots = expand_required_worker_slots(a)
        self.assertEqual(
            [(s.skill_index, s.slot_index, s.required_level) for s in slots],
            [(0, 0, 1), (0, 1, 2), (2, 0, 3), (2, 1, 1), (2, 2, 2)],
        )

    def test_no_level_requirements_is_invalid_for_non_dummy(self):
        a = MockActivity(6, [2, 0, 0, 0], [])
        with self.assertRaises(WorkerSlotParseError):
            expand_required_worker_slots(a)

    def test_invariant_violation_raises_error(self):
        """Mismatched lengths raise WorkerSlotParseError."""
        a = MockActivity(7, [0, 3, 0, 0], [1, 2])  # needs 3 workers, only 2 levels
        with self.assertRaises(WorkerSlotParseError):
            expand_required_worker_slots(a)

    def test_slot_indices_are_sequential(self):
        """flat_index is global while slot_index restarts for each skill."""
        a = MockActivity(8, [1, 2, 0, 1], [3, 4, 1, 5])
        slots = expand_required_worker_slots(a)
        self.assertEqual(len(slots), 4)
        for i, s in enumerate(slots):
            self.assertEqual(s.flat_index, i)
        self.assertEqual([s.slot_index for s in slots], [0, 0, 1, 0])


if __name__ == '__main__':
    unittest.main()
