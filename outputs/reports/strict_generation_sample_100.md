# Dataset Quality Report

- Total found: 6600
- Processed: 100
- Valid: 100
- Excluded: 0

- Seed: 42
- Command: `python makespan_calculator.py --strict --limit 100 --seed 42 --results-dir outputs\verification\strict_generation_sample_100_results --report-dir outputs\reports --report-basename strict_generation_sample_100`

## Status Counts

- INFEASIBLE_INSTANCE_STATIC: 0
- INVALID_INPUT_FORMAT: 0
- SCHEDULER_FAILURE: 0
- INVALID_SCHEDULE_VALIDATION: 0
- MISSING_PRIORITY_RULE_RESULT: 0
- VALID_INSTANCE: 100

## Rule Failures

- EST: valid=100, scheduler=0, validation=0
- LFT: valid=100, scheduler=0, validation=0
- MSLF: valid=100, scheduler=0, validation=0
- MNSLK: valid=100, scheduler=0, validation=0
- SPT: valid=100, scheduler=0, validation=0
- LPT: valid=100, scheduler=0, validation=0
- FCFS: valid=100, scheduler=0, validation=0
- LST: valid=100, scheduler=0, validation=0
- GRPW: valid=100, scheduler=0, validation=0
- GRPW*: valid=100, scheduler=0, validation=0
- MIS: valid=100, scheduler=0, validation=0

## Exclusion Examples

- None.

## Validated Schedule Example

- Instance: MSLIB_Set1_1
- Rule: EST
- Makespan: 137.0
- Scheduled tasks: 32
- Schedule: `[(0, 0.0, 0.0, []), (1, 0.0, 7.0, [1, 0, 2]), (2, 0.0, 1.0, [3]), (10, 7.0, 16.0, [1, 2, 0]), (6, 7.0, 13.0, [3]), (12, 13.0, 16.0, [3]), (3, 16.0, 25.0, [1, 0, 2]), (4, 25.0, 34.0, [0, 1]), (8, 25.0, 30.0, [2, 3]), (25, 30.0, 31.0, [2]), (9, 31.0, 38.0, [2, 3]), (23, 38.0, 40.0, [1, 0]), (13, 38.0, 45.0, [3, 2]), (15, 40.0, 45.0, [1, 0]), (5, 45.0, 49.0, [3, 1, 2, 0]), (29, 49.0, 52.0, [0, 1, 2, 3]), (7, 52.0, 60.0, [1, 2, 0]), (11, 60.0, 64.0, [3, 2, 0, 1]), (24, 64.0, 67.0, [3, 0, 1, 2]), (16, 67.0, 71.0, [0, 1, 3]), (20, 71.0, 78.0, [2, 0, 1]), (17, 78.0, 85.0, [0, 1, 2]), (18, 85.0, 87.0, [3, 2, 0, 1]), (19, 87.0, 95.0, [0]), (26, 87.0, 89.0, [1, 2]), (27, 89.0, 97.0, [1, 3]), (30, 97.0, 107.0, [2, 1, 0]), (14, 107.0, 110.0, [3, 1, 2, 0]), (21, 110.0, 120.0, [2, 0, 1]), (28, 120.0, 128.0, [3, 2, 0, 1]), (22, 128.0, 137.0, [0, 1, 2]), (31, 137.0, 137.0, [])]`
