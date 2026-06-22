# Git Hygiene Review

Reviewed on branch `fix/msrcpsp-skill-level-feasibility` before the 100-instance
verification run. Categories are exactly those requested in the review brief.

| Path | Category | Commit? | Reason |
|---|---|---:|---|
| `.gitignore` | A | Yes | Necessary configuration preventing Python caches and disposable verification output from entering commits. |
| `binary_relevance_msrcpsp.py` | A | Yes | Rejects legacy, incomplete, failed, or otherwise invalid makespan files before ML ingestion. |
| `makespan_calculator.py` | A | Yes | Strict feasibility, validation, deterministic reporting, and label-exclusion pipeline. |
| `msrcpsp_final.py` | A | Yes | Strict slot-aware exact resource assignment and structured scheduling results. |
| `src/worker_slot_parser.py` | A | Yes | Shared cumulative-offset slot expansion and deterministic matching helper. |
| `src/validation/dataset_results.py` | A | Yes | Shared strict result-file gate used by ML ingestion. |
| `src/validation/feasibility_checker.py` | A | Yes | Compatibility imports for the canonical feasibility module. |
| `src/validation/instance_feasibility.py` | A | Yes | Static per-activity exact staffing feasibility. |
| `src/validation/schedule_validator.py` | A | Yes | Strict validation using the shared slot expansion. |
| `tests/test_dataset_results.py` | B | Yes | Verifies that invalid or incomplete result files cannot enter training. |
| `tests/test_schedule_validator.py` | B | Yes | Corrected strict validator fixtures and assertions. |
| `tests/test_strict_feasibility_and_scheduling.py` | B | Yes | Feasibility, matching, scheduler, exclusion, and end-to-end tests. |
| `tests/test_worker_slot_parser.py` | B | Yes | Cumulative-offset mapping and invalid-length tests. |
| `README.md` | C | Yes | Documents strict scientific generation and isolated sampling. |
| `docs/ASSUMPTIONS_AND_LIMITATIONS.md` | C | Yes | Documents interpretation evidence and feasibility limits. |
| `docs/SCIENTIFIC_AUDIT.md` | C | Yes | Records the corrected slot interpretation and scientific guarantees. |
| `docs/SKILL_LEVEL_SLOT_MAPPING_FIX.md` | C | Yes | Required implementation note and uncertainty record. |
| `docs/GIT_HYGIENE_REVIEW.md` | C | Yes | This required file-by-file hygiene review. |
| `outputs/reports/strict_generation_sample_100.json` | D | Yes | Requested deterministic verification evidence; generated after this inventory. |
| `outputs/reports/strict_generation_sample_100.md` | D | Yes | Human-readable requested verification evidence; generated after this inventory. |
| `outputs/reports/diag_script.py` | E | No | Pre-existing generated diagnostic utility; retained untouched and ignored. |
| `outputs/reports/strict_generation_diagnostic.json` | E | No | Pre-existing diagnostic output; retained untouched and ignored. |
| `outputs/reports/strict_generation_diagnostic.md` | E | No | Pre-existing diagnostic output; retained untouched and ignored. |
| `outputs/verification/sample20_reports/dataset_quality_report.json` | E | No | Disposable earlier sample output, superseded by the requested 100-instance report. |
| `outputs/verification/sample20_reports/dataset_quality_report.md` | E | No | Disposable earlier sample output, superseded by the requested 100-instance report. |
| `outputs/verification/sample20_results/makespan_summary.json` | E | No | Disposable isolated sample summary. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_10_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_100_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1000_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1001_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1002_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1003_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1004_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1005_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1006_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1007_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1008_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1009_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_101_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1010_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1011_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1012_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1013_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1014_makespans.json` | E | No | Disposable isolated sample label. |
| `outputs/verification/sample20_results/makespan_details/MSLIB_Set1_1015_makespans.json` | E | No | Disposable isolated sample label. |
| `__pycache__/msrcpsp_final.cpython-313.pyc` | G | No | Tracked bytecode modified before this review; never stage. |
| `__pycache__/binary_relevance_msrcpsp.cpython-313.pyc` | G | No | Tracked bytecode modified by the required `compileall` verification; never stage. |
| `src/validation/__pycache__/schedule_validator.cpython-313.pyc` | G | No | Tracked bytecode modified before this review; never stage. |
| `tests/__pycache__/test_schedule_validator.cpython-313.pyc` | G | No | Tracked bytecode modified before this review; never stage. |
| `__pycache__/makespan_calculator.cpython-313.pyc` | G | No | Generated bytecode; ignored. |
| `src/__pycache__/worker_slot_parser.cpython-313.pyc` | G | No | Generated bytecode; ignored. |
| `src/validation/__pycache__/instance_feasibility.cpython-313.pyc` | G | No | Generated bytecode; ignored. |
| `tests/__pycache__/test_strict_feasibility_and_scheduling.cpython-313.pyc` | G | No | Generated bytecode; ignored. |
| `tests/__pycache__/test_worker_slot_parser.cpython-313.pyc` | G | No | Generated bytecode; ignored. |

No category F files were found. All pre-existing diagnostic artifacts are
generated files covered by category E and are intentionally left untouched.

## Consistency Findings

- Scheduler, validator, and static feasibility all import
  `expand_required_worker_slots` from `src/worker_slot_parser.py`.
- Scheduler and feasibility also share `find_distinct_resource_assignment`.
- Makespan generation calls the canonical static feasibility checker before any
  scheduler rule and writes labels only for `VALID_INSTANCE` outcomes.
- ML ingestion independently rejects files without `VALID_INSTANCE`, all 11
  successful rules, and finite non-negative makespans.
- The old invalid indexing pattern has zero executable occurrences. Six string
  literals in the ignored pre-existing diagnostic script quote the former bug;
  they are historical report content, not code paths.
- Strict generation is mandatory. Passing `strict=False` to the generator raises
  an error; the compatibility relaxation method delegates to strict matching.
