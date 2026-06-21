# experiment_comparison.py
"""
Experimentation script for MS‑RCPSP feature selection impact.
Runs two configurations:
1. No feature selection.
2. Feature selection (RandomForest + Mutual Information).
Outputs a comparative table with macro‑averaged metrics (accuracy, precision, recall, f1) and saves results to CSV.
"""

import os
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import precision_score, recall_score, f1_score, accuracy_score

from binary_relevance_msrcpsp import MSRCPSPDatasetBuilder, BinaryRelevanceClassifier


def _ensure_min_positive(X_train, X_test, y_train, y_test):
    """Guarantee at least one positive example per label in the training set.
    If a label has zero positives in y_train, locate a positive example in y_test,
    swap the corresponding rows between train and test.
    """
    for i in range(y_train.shape[1]):
        if np.sum(y_train[:, i]) == 0:
            # find index in test with positive label
            pos_idx = np.where(y_test[:, i] == 1)[0]
            if pos_idx.size > 0:
                idx = pos_idx[0]
                # swap rows
                X_train = np.vstack([X_train, X_test[idx:idx+1]])
                X_test = np.delete(X_test, idx, axis=0)
                y_train = np.vstack([y_train, y_test[idx:idx+1]])
                y_test = np.delete(y_test, idx, axis=0)
    return X_train, X_test, y_train, y_test

def macro_metrics(rule_metrics):
    """Compute macro‑averaged precision, recall, f1 and accuracy from per‑rule metrics dict."""
    precisions, recalls, f1s, accuracies = [], [], [], []
    for metrics in rule_metrics.values():
        precisions.append(metrics.get('precision', 0.0))
        recalls.append(metrics.get('recall', 0.0))
        f1s.append(metrics.get('f1_score', 0.0))
        accuracies.append(metrics.get('accuracy', 0.0))
    return {
        'precision': float(np.mean(precisions)),
        'recall': float(np.mean(recalls)),
        'f1_score': float(np.mean(f1s)),
        'accuracy': float(np.mean(accuracies)),
    }


def run_experiment(use_fs: bool, use_pca: bool = False, n_features: int = 25):
    # Build dataset
    builder = MSRCPSPDatasetBuilder()
    X, y, _, feature_names, _ = builder.build_dataset()
    labels = builder.algorithms
    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    # Ensure each label appears in training set
    X_train, X_test, y_train, y_test = _ensure_min_positive(X_train, X_test, y_train, y_test)
    # Configure classifier
    n_features_to_select = n_features if use_fs else None
    classifier = BinaryRelevanceClassifier(
        n_features_to_select=n_features_to_select,
        use_pca=use_pca,
        n_pca_components=10,
    )
    # Fit and evaluate
    classifier.fit(X_train, y_train, labels, feature_names)
    results = classifier.evaluate(X_test, y_test)
    macro = macro_metrics(results['rule_metrics'])
    summary = {
        'accuracy': macro['accuracy'],
        'precision': macro['precision'],
        'recall': macro['recall'],
        'f1_score': macro['f1_score'],
    }
    return summary


def main():
    configs = [
        ('Sans Feature Selection', False, False),
        ('Avec Feature Selection', True, False),
        ('Avec PCA', True, True),
    ]
    rows = []
    for name, use_fs, use_pca in configs:
        print(f"\n=== Exécution configuration : {name} ===")
        summary = run_experiment(use_fs=use_fs, use_pca=use_pca)
        summary['Méthode'] = name
        rows.append(summary)
    df = pd.DataFrame(rows)
    # Order and rename columns for console display
    df = df[['Méthode', 'accuracy', 'precision', 'recall', 'f1_score']]
    df.columns = ['Méthode', 'Accuracy', 'Precision', 'Recall', 'F1-score']
    print("\nRésultats comparatifs :")
    print(df.to_string(index=False))
    out_dir = os.path.join('resultats', 'experiments')
    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.join(out_dir, 'comparison_results_fs.csv')
    df.to_csv(csv_path, index=False)
    print(f"\nRésultats enregistrés dans {csv_path}")

if __name__ == '__main__':
    main()
