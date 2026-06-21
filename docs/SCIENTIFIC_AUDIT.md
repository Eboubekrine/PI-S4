# Scientific Audit Report

## 1. Repository Architecture
- `Instances/`: Contains 6600 MSRCPSP instance files (`.msrcp`).
- `resultats/`: Contains generated `makespan_details` JSON files and ML models.
- `docs/`: Documentation folder.
- Scripts: 
  - `msrcpsp_final.py`: Core solver.
  - `makespan_calculator.py`: Evaluates instances across algorithms to generate makespans.
  - `binary_relevance_msrcpsp.py`: ML pipeline defining feature extraction and training.
  - `run_project.py`: Project launcher.
  - `solution_finale.py`, `assistant_ml.py`, etc.: Demonstration and test scripts.

## 2. Real Execution Flow
The current pipeline generates datasets via `makespan_calculator.py`, stores makespans in JSON files, defines labels dynamically with a configurable tolerance in `binary_relevance_msrcpsp.py`, and extracts 52 features using `InstanceFeatureExtractor`. The ML component then uses a Binary Relevance model wrapped around Random Forest / XGBoost classifiers to train the recommendation engine.

## 3. Scripts Involved in Pipeline
- `makespan_calculator.py`
- `msrcpsp_final.py`
- `binary_relevance_msrcpsp.py`

## 4. Priority Rules
Implemented Rules: `EST`, `LFT`, `MSLF`, `MNSLK`, `SPT`, `LPT`, `FCFS`, `LST`, `GRPW`, `GRPW*`, `MIS` (Total: 11)
**Duplicate issue:** `MSLF` and `MNSLK` share the exact same formula (`slack = latest_start - earliest_start`) without a canonical differentiation.

## 5. Dataset Metrics
- **Instances available:** 6,600
- **Generated results:** 520 (found in `resultats/makespan_details`)
- **Extracted Features:** 52 (Structural: 13, Network: 13, Resource: 18, Temporal: 8)

## 6. ML Model Configuration
- **Model:** Binary Relevance with `XGBClassifier` (with `scale_pos_weight` for imbalance correction). Fallback: `RandomForestClassifier`.
- **Feature Selection:** Selected top 25 features based on RF importance.
- **PCA:** Reduces from 25 selected features to 10 principal components.
- **Data Leakage Risk:** Feature Selection and PCA are currently fit globally before or during the process rather than strictly confined to the training split, creating data leakage.
- **Train/Test Split:** Standard `train_test_split(X, y, test_size=0.2, random_state=42)`.

## 7. Known Issues and Risks
- **Data Leakage:** PCA and scaling must exclusively be fit on training data.
- **Schedule Validation:** Solver employs a progressive relaxation mechanism that allows invalid assignments or ignores levels to find a solution. This invalidates scientific metrics and requires a strict mode.
- **Ambiguous Rules:** `MNSLK` lacks a distinct definition.
- **Metrics Calculation:** Needs standardization on True Subset Accuracy, Hit Rate, and Regret.
