#!/usr/bin/env python3
"""Interface terminale locale pour les recommandations strictes MSRCPSP."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Tuple

import joblib
import numpy as np

from binary_relevance_msrcpsp import (
    InstanceFeatureExtractor,
    compute_temporal_metrics,
    parse_dzn_file,
)
from msrcpsp_final import MSRCPSPParser, MSRCPSPScheduler
from src.validation.instance_feasibility import check_instance_feasibility
from src.validation.schedule_validator import ScheduleValidator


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

DEFAULT_INSTANCE = Path("Instances/MSLIB_Set1_1.msrcp")
MODEL_PATH = Path("outputs/models/strict_520_seed_42/a_binary_relevance_xgboost.joblib")
METADATA_PATH = Path("outputs/reports/strict_520_ml_comparison.json")
DATASET_SIZE = 520
SEED = 42
TOLERANCE_PERCENT = 1.0


class DemoModelMissingError(FileNotFoundError):
    """Raised when the terminal demo model artifact is unavailable."""


def list_instance_files(instances_dir: Path = Path("Instances")) -> List[Path]:
    if not instances_dir.exists():
        return []
    return sorted(instances_dir.glob("*.msrcp"))


def parse_instance(instance_path: Path) -> Any:
    return MSRCPSPParser.parse_file(str(instance_path))


def run_static_feasibility(instance: Any) -> Dict[str, Any]:
    return check_instance_feasibility(instance)


def load_model_artifact(model_path: Path = MODEL_PATH) -> Dict[str, Any]:
    if not model_path.exists():
        raise DemoModelMissingError(
            "Artefact modele introuvable: "
            f"{model_path}. Restaurez le modele strict local avant la prediction."
        )
    return joblib.load(model_path)


def load_model_metadata(metadata_path: Path = METADATA_PATH) -> Dict[str, Any]:
    if not metadata_path.exists():
        return {}
    with metadata_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def extract_feature_vector(
    instance_path: Path, feature_names: Sequence[str] | None = None
) -> np.ndarray:
    """Extract the same 52 raw features used by strict model A."""

    instance_data = compute_temporal_metrics(parse_dzn_file(str(instance_path)))
    features = InstanceFeatureExtractor().extract_all_features(instance_data)
    ordered_names = list(feature_names) if feature_names else list(features.keys())
    missing = [name for name in ordered_names if name not in features]
    if missing:
        raise ValueError(f"Caracteristiques manquantes: {missing}")
    return np.asarray([[float(features[name]) for name in ordered_names]], dtype=float)


def project_properties(instance: Any, feature_count: int | None = None) -> List[Tuple[str, Any]]:
    rows = [
        ("Activites", getattr(instance, "num_activities", "?")),
        ("Ressources", getattr(instance, "num_resources", "?")),
        ("Competences", getattr(instance, "num_skills", "?")),
    ]
    if feature_count is not None:
        rows.append(("Caracteristiques ML", feature_count))
    return rows


def _positive_class_probability(model: Any, X: np.ndarray) -> np.ndarray:
    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(X)
        if probabilities.ndim == 2 and probabilities.shape[1] >= 2:
            return probabilities[:, 1]
        if probabilities.ndim == 1:
            return probabilities
    if hasattr(model, "predict"):
        return np.asarray(model.predict(X), dtype=float)
    raise TypeError(f"Modele sans predict_proba ni predict: {model!r}")


def predict_rule_scores(model_artifact: Dict[str, Any], feature_vector: np.ndarray) -> Dict[str, float]:
    X = feature_vector
    selected_indices = model_artifact.get("selected_indices")
    if selected_indices is not None and len(selected_indices) != X.shape[1]:
        X = X[:, selected_indices]

    scaler = model_artifact.get("scaler")
    if scaler is not None:
        X = scaler.transform(X)

    pca = model_artifact.get("pca")
    if pca is not None:
        X = pca.transform(X)

    models = model_artifact.get("models")
    algorithms = model_artifact.get("algorithms", ALGORITHMS)
    if not models or len(models) != len(algorithms):
        raise ValueError("Artefact Binary Relevance invalide.")

    return {
        algorithm: float(_positive_class_probability(model, X)[0])
        for algorithm, model in zip(algorithms, models)
    }


def ranked_scores(scores: Dict[str, float]) -> List[Tuple[str, float]]:
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)


def top_rules(scores: Dict[str, float], k: int) -> List[str]:
    return [rule for rule, _ in ranked_scores(scores)[:k]]


def run_recommended_rules(
    instance: Any, recommended_rules: Iterable[str], scores: Dict[str, float]
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for rule in recommended_rules:
        scheduling = MSRCPSPScheduler(instance).schedule_with_priority(rule, strict=True)
        if scheduling.success:
            validation = ScheduleValidator.validate(
                instance, scheduling.schedule, scheduling.makespan
            )
            is_valid = bool(validation["is_valid"])
            makespan = float(scheduling.makespan) if is_valid else None
            errors = validation.get("errors", [])
            status = "OK" if is_valid else "Validation stricte echouee"
        else:
            is_valid = False
            makespan = None
            errors = [scheduling.failure_code or "SCHEDULER_FAILURE"]
            status = errors[0]

        rows.append(
            {
                "rule": rule,
                "predicted_score": scores.get(rule),
                "valid": is_valid,
                "makespan": makespan,
                "status": status,
                "errors": errors,
            }
        )
    return rows


def best_result(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any] | None:
    valid_rows = [
        row for row in rows if row.get("valid") and row.get("makespan") is not None
    ]
    if not valid_rows:
        return None
    return min(valid_rows, key=lambda row: row["makespan"])


def top_k_summary(rows: Sequence[Dict[str, Any]], total_rules: int = len(ALGORITHMS)) -> Dict[str, Any]:
    best = best_result(rows)
    return {
        "tested": len(rows),
        "avoided": max(total_rules - len(rows), 0),
        "best_rule": best["rule"] if best else None,
        "best_makespan": best["makespan"] if best else None,
    }


def print_separator(width: int = 72) -> None:
    print("=" * width)


def print_table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> None:
    text_rows = [[_format_cell(cell) for cell in row] for row in rows]
    widths = [len(header) for header in headers]
    for row in text_rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))

    def line(values: Sequence[str]) -> str:
        return " | ".join(value.ljust(widths[index]) for index, value in enumerate(values))

    print(line(headers))
    print("-+-".join("-" * width for width in widths))
    for row in text_rows:
        print(line(row))


def _format_cell(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.6f}"
    if value is None:
        return "-"
    return str(value)


class TerminalState:
    def __init__(self) -> None:
        self.instance_path: Path | None = None
        self.instance: Any | None = None
        self.feasibility: Dict[str, Any] | None = None
        self.model_artifact: Dict[str, Any] | None = None
        self.feature_vector: np.ndarray | None = None
        self.scores: Dict[str, float] | None = None

    @property
    def is_feasible(self) -> bool:
        return bool(self.feasibility and self.feasibility.get("is_feasible"))


def display_menu() -> None:
    print()
    print("========================================")
    print(" MSRCPSP - Recommandation de regles")
    print("========================================")
    print("1. Choisir une instance .msrcp")
    print("2. Verifier la faisabilite stricte")
    print("3. Afficher les caracteristiques du projet")
    print("4. Predire les regles recommandees")
    print("5. Executer Top-1")
    print("6. Executer Top-3")
    print("7. Executer Top-5")
    print("8. Afficher les informations du modele")
    print("0. Quitter")


def choose_instance_interactive(state: TerminalState) -> None:
    files = list_instance_files()
    print_separator()
    print(f"Instance par defaut: {DEFAULT_INSTANCE}")
    print("Entrez un numero, un chemin direct, ou appuyez sur Entree pour le defaut.")
    if files:
        for index, path in enumerate(files, start=1):
            print(f"{index:4d}. {path}")
    else:
        print("Aucun fichier .msrcp trouve dans Instances/.")

    raw = input("Choix: ").strip()
    if not raw:
        candidate = DEFAULT_INSTANCE
    elif raw.isdigit() and 1 <= int(raw) <= len(files):
        candidate = files[int(raw) - 1]
    else:
        candidate = Path(raw.strip('"'))

    load_instance(state, candidate)
    print(f"Instance chargee: {state.instance_path}")


def load_instance(state: TerminalState, instance_path: Path) -> None:
    if not instance_path.exists():
        raise FileNotFoundError(f"Fichier introuvable: {instance_path}")
    if instance_path.suffix.lower() != ".msrcp":
        raise ValueError("Le fichier choisi doit avoir l'extension .msrcp.")

    state.instance_path = instance_path
    state.instance = parse_instance(instance_path)
    state.feasibility = None
    state.feature_vector = None
    state.scores = None


def verify_feasibility_interactive(state: TerminalState) -> None:
    instance = require_instance(state)
    state.feasibility = run_static_feasibility(instance)
    print_separator()
    print(f"Mode strict: active | Statut: {state.feasibility.get('status')}")
    print(f"Taches verifiees: {state.feasibility.get('checked_task_count', '?')}")
    if state.feasibility.get("is_feasible"):
        print("Resultat: instance faisable en verification statique stricte.")
        return

    print("Resultat: instance non faisable.")
    print_infeasible_reasons(state.feasibility)


def print_infeasible_reasons(feasibility: Dict[str, Any]) -> None:
    rows = []
    for report in feasibility.get("task_reports", []):
        if report.get("is_feasible"):
            continue
        rows.append(
            [
                report.get("task_id", "?"),
                report.get("status", "?"),
                report.get("reason", "Raison non fournie"),
            ]
        )
    if rows:
        print_table(["Tache", "Statut", "Raison"], rows)
    else:
        print("Aucune raison detaillee disponible.")


def display_features_interactive(state: TerminalState) -> None:
    instance = require_instance(state)
    artifact = ensure_model_artifact(state)
    feature_names = artifact.get("feature_names")
    state.feature_vector = extract_feature_vector(require_instance_path(state), feature_names)
    print_separator()
    print("Caracteristiques du projet")
    print_table(["Propriete", "Valeur"], project_properties(instance, state.feature_vector.shape[1]))


def predict_interactive(state: TerminalState) -> None:
    ensure_feasible_for_scheduling(state)
    artifact = ensure_model_artifact(state)
    if state.feature_vector is None:
        state.feature_vector = extract_feature_vector(require_instance_path(state), artifact.get("feature_names"))
    state.scores = predict_rule_scores(artifact, state.feature_vector)
    print_separator()
    print("Scores ML - 11 regles ordonnees")
    print_score_table(state.scores)
    print()
    print(f"Top-1: {', '.join(top_rules(state.scores, 1))}")
    print(f"Top-3: {', '.join(top_rules(state.scores, 3))}")
    print(f"Top-5: {', '.join(top_rules(state.scores, 5))}")


def run_top_k_interactive(state: TerminalState, k: int) -> None:
    ensure_feasible_for_scheduling(state)
    if state.scores is None:
        predict_interactive(state)
    assert state.scores is not None
    rules = top_rules(state.scores, k)
    rows = run_recommended_rules(require_instance(state), rules, state.scores)
    print_separator()
    print(f"Resultats stricts Top-{k}")
    print_schedule_table(rows)
    summary = top_k_summary(rows)
    print()
    print(f"Top-{k} teste: {summary['tested']} regles au lieu de {len(ALGORITHMS)}")
    print(f"Regles evitees: {summary['avoided']}")
    if summary["best_makespan"] is not None:
        print(
            "Meilleur makespan recommande: "
            f"{summary['best_makespan']} avec {summary['best_rule']}"
        )
    else:
        print("Aucun planning valide obtenu pour ces recommandations.")


def print_score_table(scores: Dict[str, float]) -> None:
    rows = [
        [rank, rule, score]
        for rank, (rule, score) in enumerate(ranked_scores(scores), start=1)
    ]
    print_table(["Rang", "Regle", "Score ML"], rows)


def print_schedule_table(rows: Sequence[Dict[str, Any]]) -> None:
    best = best_result(rows)
    best_rule = best["rule"] if best else None
    table_rows = []
    for row in rows:
        rule = row["rule"]
        if rule == best_rule:
            rule = f"* {rule}"
        table_rows.append(
            [
                rule,
                row.get("predicted_score"),
                "Oui" if row.get("valid") else "Non",
                row.get("makespan"),
                row.get("status"),
            ]
        )
    print_table(["Rule", "ML score", "Valid schedule", "Makespan", "Status"], table_rows)


def display_model_info() -> None:
    metadata = load_model_metadata()
    selected_model = metadata.get("selected_model", "A")
    config = metadata.get("configs", {}).get(selected_model, {})
    print_separator()
    print("Informations du modele")
    print(f"Artefact: {MODEL_PATH}")
    print(f"Modele selectionne: {selected_model}")
    print("Pipeline: 52 caracteristiques brutes -> Binary Relevance XGBoost")
    print(f"Mode strict: active")
    print(f"Seed d'entrainement: {SEED}")
    print(f"Dataset modele: {DATASET_SIZE} instances strictes valides")
    print(f"Tolerance: {TOLERANCE_PERCENT:g}%")
    if config:
        print(f"Macro F1: {config.get('macro_f1', 0):.4f}")
        print(f"Micro F1: {config.get('micro_f1', 0):.4f}")
    print(
        "Avertissement: la distinction semantique entre MSLF et MNSLK "
        "reste non resolue; ne pas la traiter comme scientifiquement etablie."
    )


def ensure_model_artifact(state: TerminalState) -> Dict[str, Any]:
    if state.model_artifact is None:
        state.model_artifact = load_model_artifact()
    return state.model_artifact


def require_instance(state: TerminalState) -> Any:
    if state.instance is None:
        raise RuntimeError("Choisissez d'abord une instance .msrcp.")
    return state.instance


def require_instance_path(state: TerminalState) -> Path:
    if state.instance_path is None:
        raise RuntimeError("Choisissez d'abord une instance .msrcp.")
    return state.instance_path


def ensure_feasible_for_scheduling(state: TerminalState) -> None:
    require_instance(state)
    if state.feasibility is None:
        state.feasibility = run_static_feasibility(state.instance)
    if not state.feasibility.get("is_feasible"):
        print_infeasible_reasons(state.feasibility)
        raise RuntimeError("Ordonnancement bloque: l'instance est infaisable en mode strict.")


def main() -> None:
    state = TerminalState()
    actions = {
        "1": choose_instance_interactive,
        "2": verify_feasibility_interactive,
        "3": display_features_interactive,
        "4": predict_interactive,
        "5": lambda current: run_top_k_interactive(current, 1),
        "6": lambda current: run_top_k_interactive(current, 3),
        "7": lambda current: run_top_k_interactive(current, 5),
    }

    try:
        while True:
            display_menu()
            choice = input("Votre choix: ").strip()
            if choice == "0":
                print("Au revoir.")
                return
            if choice == "8":
                display_model_info()
                continue
            action = actions.get(choice)
            if action is None:
                print("Choix invalide. Entrez un numero du menu.")
                continue
            try:
                action(state)
            except (DemoModelMissingError, FileNotFoundError, ValueError, RuntimeError) as exc:
                print(f"Erreur: {exc}")
    except KeyboardInterrupt:
        print("\nInterruption clavier. Fermeture propre.")


if __name__ == "__main__":
    main()
