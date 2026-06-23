#!/usr/bin/env python3
"""Run anti-leakage XGBoost experiments on the strict 520-instance dataset."""

import json
import math
import os
import pickle
import statistics
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    hamming_loss,
    jaccard_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from binary_relevance_msrcpsp import (
    InstanceFeatureExtractor,
    compute_temporal_metrics,
    parse_dzn_file,
)


ALGORITHMS = [
    "EST",
    "LFT",
    "MSLF",
    "MNSLK",
    "SPT",
    "LPT",
    "FCFS",
    "LST",
    "GRPW",
    "GRPW*",
    "MIS",
]
SEED = 42
TOLERANCE = 0.01
TEST_SIZE = 156
DATASET_DIR = Path("outputs/datasets/strict_520_seed_42")
DETAILS_DIR = DATASET_DIR / "makespan_details"
INSTANCES_DIR = Path("Instances")
MODEL_DIR = Path("outputs/models/strict_520_seed_42")
METRIC_DIR = Path("outputs/metrics/strict_520_seed_42")
FIGURE_DIR = Path("outputs/figures/strict_520_seed_42")
REPORT_DIR = Path("outputs/reports")


class ConstantBinaryClassifier:
    """Fallback for a label that has only one class in the training split."""

    def __init__(self, value: int):
        self.value = int(value)

    def predict(self, X):
        return np.full(X.shape[0], self.value, dtype=int)

    def predict_proba(self, X):
        proba = np.zeros((X.shape[0], 2), dtype=float)
        proba[:, self.value] = 1.0
        return proba


def ensure_dirs() -> None:
    for directory in [MODEL_DIR, METRIC_DIR, FIGURE_DIR, REPORT_DIR]:
        directory.mkdir(parents=True, exist_ok=True)


def load_strict_dataset() -> Tuple[np.ndarray, np.ndarray, List[str], List[str], Dict[str, Dict[str, float]], List[Dict[str, Any]]]:
    extractor = InstanceFeatureExtractor()
    X_rows: List[List[float]] = []
    y_rows: List[List[int]] = []
    names: List[str] = []
    feature_names: List[str] = []
    makespans_by_instance: Dict[str, Dict[str, float]] = {}
    label_rows: List[Dict[str, Any]] = []

    for path in sorted(DETAILS_DIR.glob("*_makespans.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("status") != "VALID_INSTANCE":
            continue
        name = data["instance"]
        makespans = {
            rule: float(data["results"][rule]["makespan"]) for rule in ALGORITHMS
        }
        best = min(makespans.values())
        labels = [1 if makespans[rule] <= best * (1.0 + TOLERANCE) else 0 for rule in ALGORITHMS]

        instance_path = INSTANCES_DIR / f"{name}.msrcp"
        instance_data = compute_temporal_metrics(parse_dzn_file(str(instance_path)))
        features = extractor.extract_all_features(instance_data)
        if not feature_names:
            feature_names = list(features.keys())

        X_rows.append([float(features[feature]) for feature in feature_names])
        y_rows.append(labels)
        names.append(name)
        makespans_by_instance[name] = makespans
        label_rows.append(
            {
                "instance": name,
                "best_makespan": best,
                "labels": [rule for rule, flag in zip(ALGORITHMS, labels) if flag],
            }
        )

    X = np.asarray(X_rows, dtype=float)
    y = np.asarray(y_rows, dtype=int)
    if X.shape != (520, 52):
        raise RuntimeError(f"Expected dataset shape (520, 52), got {X.shape}.")
    if y.shape != (520, len(ALGORITHMS)):
        raise RuntimeError(f"Expected label shape (520, {len(ALGORITHMS)}), got {y.shape}.")
    return X, y, names, feature_names, makespans_by_instance, label_rows


def make_xgb(label_index: int, y_train: np.ndarray) -> Any:
    positives = int(y_train[:, label_index].sum())
    negatives = int(y_train.shape[0] - positives)
    if positives == 0 or negatives == 0:
        return ConstantBinaryClassifier(1 if positives else 0)
    return XGBClassifier(
        n_estimators=180,
        max_depth=4,
        learning_rate=0.06,
        subsample=0.85,
        colsample_bytree=0.85,
        reg_alpha=0.0,
        reg_lambda=1.0,
        objective="binary:logistic",
        eval_metric="logloss",
        tree_method="hist",
        random_state=SEED + label_index,
        n_jobs=1,
        scale_pos_weight=max(negatives / positives, 1.0),
    )


def fit_binary_relevance(X_train: np.ndarray, y_train: np.ndarray) -> List[Any]:
    models = []
    for label_index in range(y_train.shape[1]):
        model = make_xgb(label_index, y_train)
        model.fit(X_train, y_train[:, label_index])
        models.append(model)
    return models


def predict_proba(models: List[Any], X: np.ndarray) -> np.ndarray:
    columns = []
    for model in models:
        proba = model.predict_proba(X)
        columns.append(proba[:, 1])
    return np.vstack(columns).T


def predict_with_thresholds(probabilities: np.ndarray, thresholds: np.ndarray) -> np.ndarray:
    predictions = (probabilities >= thresholds.reshape(1, -1)).astype(int)
    empty_rows = np.where(predictions.sum(axis=1) == 0)[0]
    for row_index in empty_rows:
        predictions[row_index, int(np.argmax(probabilities[row_index]))] = 1
    return predictions


def per_rule_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, Dict[str, float]]:
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, average=None, zero_division=0
    )
    return {
        rule: {
            "support": int(support[index]),
            "precision": float(precision[index]),
            "recall": float(recall[index]),
            "f1": float(f1[index]),
            "predicted_positive": int(y_pred[:, index].sum()),
        }
        for index, rule in enumerate(ALGORITHMS)
    }


def evaluate_predictions(y_true: np.ndarray, y_pred: np.ndarray, probabilities: np.ndarray, runtime: float) -> Dict[str, Any]:
    macro_precision, macro_recall, macro_f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="macro", zero_division=0
    )
    return {
        "macro_precision": float(macro_precision),
        "macro_recall": float(macro_recall),
        "macro_f1": float(macro_f1),
        "micro_f1": float(f1_score(y_true, y_pred, average="micro", zero_division=0)),
        "hamming_loss": float(hamming_loss(y_true, y_pred)),
        "exact_match_ratio": float(accuracy_score(y_true, y_pred)),
        "true_subset_accuracy": float(accuracy_score(y_true, y_pred)),
        "jaccard_score": float(jaccard_score(y_true, y_pred, average="samples", zero_division=0)),
        "at_least_one_label_hit_rate": float(np.mean((y_true & y_pred).sum(axis=1) > 0)),
        "per_rule": per_rule_metrics(y_true, y_pred),
        "predicted_positive_count": {
            rule: int(y_pred[:, index].sum()) for index, rule in enumerate(ALGORITHMS)
        },
        "thresholds": {rule: 0.5 for rule in ALGORITHMS},
        "runtime_seconds": runtime,
        "probability_summary": {
            rule: {
                "min": float(np.min(probabilities[:, index])),
                "max": float(np.max(probabilities[:, index])),
                "mean": float(np.mean(probabilities[:, index])),
            }
            for index, rule in enumerate(ALGORITHMS)
        },
    }


def select_features(X_train: np.ndarray, y_train: np.ndarray, feature_names: List[str], top_k: int = 25) -> Tuple[np.ndarray, List[str], List[Dict[str, float]]]:
    selector = RandomForestClassifier(
        n_estimators=300,
        random_state=SEED,
        n_jobs=-1,
        class_weight="balanced_subsample",
    )
    selector.fit(X_train, y_train)
    importances = np.asarray(selector.feature_importances_, dtype=float)
    selected = np.argsort(importances)[::-1][:top_k]
    ranking = [
        {"feature": feature_names[index], "importance": float(importances[index])}
        for index in selected
    ]
    return selected, [feature_names[index] for index in selected], ranking


def train_configuration(
    name: str,
    X_train: np.ndarray,
    X_test: np.ndarray,
    y_train: np.ndarray,
    y_test: np.ndarray,
    feature_names: List[str],
    use_selection: bool,
    use_pca: bool,
) -> Dict[str, Any]:
    started = time.perf_counter()
    selected_indices = np.arange(X_train.shape[1])
    selected_names = list(feature_names)
    selected_ranking: List[Dict[str, float]] = []
    scaler = None
    pca = None

    train_matrix = X_train
    test_matrix = X_test

    if use_selection:
        selected_indices, selected_names, selected_ranking = select_features(
            train_matrix, y_train, feature_names, top_k=25
        )
        train_matrix = train_matrix[:, selected_indices]
        test_matrix = test_matrix[:, selected_indices]

    if use_pca:
        scaler = StandardScaler()
        train_matrix = scaler.fit_transform(train_matrix)
        test_matrix = scaler.transform(test_matrix)
        pca = PCA(n_components=10, random_state=SEED)
        train_matrix = pca.fit_transform(train_matrix)
        test_matrix = pca.transform(test_matrix)

    models = fit_binary_relevance(train_matrix, y_train)
    probabilities = predict_proba(models, test_matrix)
    predictions = predict_with_thresholds(probabilities, np.full(y_train.shape[1], 0.5))
    runtime = time.perf_counter() - started
    metrics = evaluate_predictions(y_test, predictions, probabilities, runtime)

    artifact = {
        "name": name,
        "models": models,
        "selected_indices": selected_indices,
        "selected_feature_names": selected_names,
        "scaler": scaler,
        "pca": pca,
        "feature_names": feature_names,
        "algorithms": ALGORITHMS,
    }
    model_path = MODEL_DIR / f"{name.lower()}_binary_relevance_xgboost.joblib"
    joblib.dump(artifact, model_path)

    metrics.update(
        {
            "model_path": str(model_path),
            "n_input_features": int(X_train.shape[1]),
            "n_model_features": int(train_matrix.shape[1]),
            "selected_feature_names": selected_names,
            "selected_feature_ranking": selected_ranking,
            "pca_explained_variance_ratio": (
                [float(value) for value in pca.explained_variance_ratio_]
                if pca is not None
                else []
            ),
            "pca_total_explained_variance": (
                float(np.sum(pca.explained_variance_ratio_)) if pca is not None else None
            ),
        }
    )
    with (METRIC_DIR / f"{name.lower()}_metrics.json").open("w", encoding="utf-8") as handle:
        json.dump(metrics, handle, indent=2, sort_keys=True)
    return metrics


def practical_value(
    config_name: str,
    probabilities: np.ndarray,
    test_names: List[str],
    y_test: np.ndarray,
    makespans_by_instance: Dict[str, Dict[str, float]],
) -> Dict[str, Any]:
    results: Dict[str, Any] = {}
    for k in [1, 3, 5]:
        rows = []
        hits = 0
        zero_regret = 0
        regrets = []
        for row_index, instance in enumerate(test_names):
            top_indices = np.argsort(probabilities[row_index])[::-1][:k]
            recommended_rules = [ALGORITHMS[index] for index in top_indices]
            true_label_rules = [
                ALGORITHMS[index] for index, value in enumerate(y_test[row_index]) if value == 1
            ]
            makespans = makespans_by_instance[instance]
            best_makespan = min(makespans.values())
            recommended_best = min(makespans[rule] for rule in recommended_rules)
            regret = (recommended_best - best_makespan) / best_makespan
            hit = any(rule in true_label_rules for rule in recommended_rules)
            is_zero_regret = math.isclose(regret, 0.0, abs_tol=1e-12)
            hits += int(hit)
            zero_regret += int(is_zero_regret)
            regrets.append(regret)
            rows.append(
                {
                    "instance": instance,
                    "recommended_rules": recommended_rules,
                    "true_label_rules": true_label_rules,
                    "best_makespan": best_makespan,
                    "recommended_best_makespan": recommended_best,
                    "relative_regret": regret,
                    "hit": hit,
                    "zero_regret": is_zero_regret,
                }
            )
        sorted_rows = sorted(rows, key=lambda row: row["relative_regret"])
        results[f"top_{k}"] = {
            "hit_at_k": hits / len(rows),
            "mean_relative_regret": float(statistics.fmean(regrets)),
            "median_relative_regret": float(statistics.median(regrets)),
            "max_relative_regret": float(max(regrets)),
            "zero_regret_rate": zero_regret / len(rows),
            "rule_evaluations_avoided_percent": 100.0 * (len(ALGORITHMS) - k) / len(ALGORITHMS),
            "best_examples": sorted_rows[:3],
            "median_examples": sorted_rows[max(0, len(sorted_rows) // 2 - 1): len(sorted_rows) // 2 + 2],
            "worst_examples": sorted_rows[-3:],
        }
    results["model_used"] = config_name
    return results


def write_reports(comparison: Dict[str, Any], practical: Dict[str, Any]) -> None:
    (REPORT_DIR / "strict_520_ml_comparison.json").write_text(
        json.dumps(comparison, indent=2, sort_keys=True), encoding="utf-8"
    )
    (REPORT_DIR / "strict_520_practical_value.json").write_text(
        json.dumps(practical, indent=2, sort_keys=True), encoding="utf-8"
    )

    with (REPORT_DIR / "strict_520_ml_comparison.md").open("w", encoding="utf-8") as handle:
        handle.write("# Strict 520 ML Comparison\n\n")
        meta = comparison["metadata"]
        handle.write(f"- Dataset: `{meta['dataset_dir']}`\n")
        handle.write(f"- Train/Test: {meta['train_size']} / {meta['test_size']}\n")
        handle.write(f"- Seed: {meta['seed']}\n")
        handle.write(f"- Tolerance: {meta['tolerance_percent']}%\n")
        handle.write(f"- XGBoost: {meta['xgboost_version']}\n\n")
        handle.write("| Config | Macro P | Macro R | Macro F1 | Micro F1 | Hamming | Exact Match | Jaccard | Hit Rate |\n")
        handle.write("|---|---:|---:|---:|---:|---:|---:|---:|---:|\n")
        for name in ["A", "B", "C"]:
            row = comparison["configs"][name]
            handle.write(
                f"| {name} | {row['macro_precision']:.4f} | {row['macro_recall']:.4f} | "
                f"{row['macro_f1']:.4f} | {row['micro_f1']:.4f} | {row['hamming_loss']:.4f} | "
                f"{row['exact_match_ratio']:.4f} | {row['jaccard_score']:.4f} | "
                f"{row['at_least_one_label_hit_rate']:.4f} |\n"
            )
        handle.write("\n")
        handle.write(f"Selected model: `{comparison['selected_model']}` because it had the highest macro F1.\n\n")
        handle.write("MSLF and MNSLK remain documented as ambiguous priority rules; no scientific distinction is claimed here.\n")

    with (REPORT_DIR / "strict_520_practical_value.md").open("w", encoding="utf-8") as handle:
        handle.write("# Strict 520 Practical Value\n\n")
        handle.write(f"- Model used: `{practical['model_used']}`\n\n")
        handle.write("| K | Hit@K | Mean Regret | Median Regret | Max Regret | Zero-Regret | Evaluations Avoided |\n")
        handle.write("|---:|---:|---:|---:|---:|---:|---:|\n")
        for key in ["top_1", "top_3", "top_5"]:
            row = practical[key]
            k = key.split("_")[1]
            handle.write(
                f"| {k} | {row['hit_at_k']:.4f} | {row['mean_relative_regret']:.4f} | "
                f"{row['median_relative_regret']:.4f} | {row['max_relative_regret']:.4f} | "
                f"{row['zero_regret_rate']:.4f} | {row['rule_evaluations_avoided_percent']:.2f}% |\n"
            )


def write_figure(comparison: Dict[str, Any]) -> None:
    names = ["A", "B", "C"]
    macro_f1 = [comparison["configs"][name]["macro_f1"] for name in names]
    micro_f1 = [comparison["configs"][name]["micro_f1"] for name in names]
    x = np.arange(len(names))
    width = 0.35
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(x - width / 2, macro_f1, width, label="Macro F1")
    ax.bar(x + width / 2, micro_f1, width, label="Micro F1")
    ax.set_xticks(x)
    ax.set_xticklabels(names)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Score")
    ax.set_title("Strict 520 XGBoost ML Comparison")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "strict_520_ml_comparison.png", dpi=160)
    plt.close(fig)


def main() -> None:
    ensure_dirs()
    import xgboost as xgb

    X, y, names, feature_names, makespans_by_instance, label_rows = load_strict_dataset()
    indices = np.arange(X.shape[0])
    train_indices, test_indices = train_test_split(
        indices, test_size=TEST_SIZE, random_state=SEED, shuffle=True
    )
    X_train, X_test = X[train_indices], X[test_indices]
    y_train, y_test = y[train_indices], y[test_indices]
    names_train = [names[index] for index in train_indices]
    names_test = [names[index] for index in test_indices]

    configs = {
        "A": train_configuration("A", X_train, X_test, y_train, y_test, feature_names, False, False),
        "B": train_configuration("B", X_train, X_test, y_train, y_test, feature_names, True, False),
        "C": train_configuration("C", X_train, X_test, y_train, y_test, feature_names, True, True),
    }
    selected_model = max(configs, key=lambda key: configs[key]["macro_f1"])

    model_artifact = joblib.load(configs[selected_model]["model_path"])
    selected_X_test = X_test
    if len(model_artifact["selected_indices"]) != X_test.shape[1]:
        selected_X_test = selected_X_test[:, model_artifact["selected_indices"]]
    if model_artifact["scaler"] is not None:
        selected_X_test = model_artifact["scaler"].transform(selected_X_test)
    if model_artifact["pca"] is not None:
        selected_X_test = model_artifact["pca"].transform(selected_X_test)
    selected_probabilities = predict_proba(model_artifact["models"], selected_X_test)
    practical = practical_value(
        selected_model, selected_probabilities, names_test, y_test, makespans_by_instance
    )

    label_distribution = {
        rule: int(y[:, index].sum()) for index, rule in enumerate(ALGORITHMS)
    }
    train_label_distribution = {
        rule: int(y_train[:, index].sum()) for index, rule in enumerate(ALGORITHMS)
    }
    test_label_distribution = {
        rule: int(y_test[:, index].sum()) for index, rule in enumerate(ALGORITHMS)
    }
    comparison = {
        "metadata": {
            "dataset_dir": str(DATASET_DIR),
            "details_dir": str(DETAILS_DIR),
            "seed": SEED,
            "tolerance_percent": TOLERANCE * 100.0,
            "n_instances": int(X.shape[0]),
            "n_features": int(X.shape[1]),
            "train_size": int(X_train.shape[0]),
            "test_size": int(X_test.shape[0]),
            "feature_names": feature_names,
            "xgboost_version": xgb.__version__,
            "split_train_instances": names_train,
            "split_test_instances": names_test,
            "label_distribution": label_distribution,
            "train_label_distribution": train_label_distribution,
            "test_label_distribution": test_label_distribution,
            "anti_leakage_order": [
                "split data",
                "fit feature selection on training only",
                "transform train/test",
                "fit scaling on training only when PCA is used",
                "fit PCA on training only",
                "train binary relevance XGBoost",
                "evaluate untouched test set",
            ],
        },
        "configs": configs,
        "selected_model": selected_model,
        "label_examples": label_rows[:5],
    }
    write_reports(comparison, practical)
    write_figure(comparison)
    with (METRIC_DIR / "strict_520_split_metadata.json").open("w", encoding="utf-8") as handle:
        json.dump(comparison["metadata"], handle, indent=2, sort_keys=True)
    with (METRIC_DIR / "strict_520_practical_value.json").open("w", encoding="utf-8") as handle:
        json.dump(practical, handle, indent=2, sort_keys=True)

    print(json.dumps({
        "train_size": int(X_train.shape[0]),
        "test_size": int(X_test.shape[0]),
        "selected_model": selected_model,
        "macro_f1": {name: configs[name]["macro_f1"] for name in ["A", "B", "C"]},
        "practical_top_1": practical["top_1"],
        "pca_total_explained_variance": configs["C"]["pca_total_explained_variance"],
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
