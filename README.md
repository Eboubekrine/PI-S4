# 🚀 MS-RCPSP avec Intelligence Artificielle

## 📋 Vue d'ensemble

**MS-RCPSP (Multi-Skill Resource-Constrained Project Scheduling Problem)** est un système intelligent de planification de projets qui utilise l'intelligence artificielle pour recommander les meilleurs algorithmes d'ordonnancement.

### 🎯 Objectif du projet
Résoudre automatiquement des problèmes d'ordonnancement de projets en utilisant :
- **7 algorithmes d'ordonnancement** différents
- **Intelligence artificielle (ML)** pour recommander les meilleurs algorithmes
- **Visualisations graphiques** pour analyser les performances
- **Interface utilisateur simple** pour une utilisation facile

## Commandes Principales

### 1. Génération de dataset reproductible
Générer les données makespan sous mode strict (sans relaxation, obligatoire pour l'intégrité scientifique) :
```bash
python makespan_calculator.py --strict
```
*(Remarque : Un rapport de qualité sera généré sous `outputs/reports/dataset_quality_report.md`)*

### 2. Entraînement du modèle ML et Génération des résultats
Exécuter le pipeline complet (Génération de dataset, Extraction de features, Sélection de variables, PCA, Classification Binary Relevance et Évaluation Practical Value) :
```bash
python binary_relevance_msrcpsp.py
```
*(Sélectionnez l'option 1 dans le menu pour l'entraînement)*

## ⚡ Démarrage rapide

### 🚀 Lancement automatique complet
```bash
python3 run_project.py
```
Ce script lance automatiquement :
- ✅ Génération des données d'entraînement
- ✅ Entraînement du modèle IA
- ✅ Tests sur plusieurs projets
- ✅ Création des graphiques d'analyse
- ✅ Rapport final complet

**Durée : ~50 secondes pour un système complet**

### 🎮 Utilisation interactive

#### Pour l'assistant IA simple :
```bash
python3 assistant_ml.py
```

#### Pour une démonstration complète :
```bash
python3 demo_ml_integration.py
```

#### Pour l'analyse détaillée avec graphiques :
```bash
python3 detail_resultat_ml.py
```
**En une seule commande :** génère les données, entraîne l'IA, et démontre la résolution optimisée !

### Interface guidée
```bash
python3 assistant_ml.py
```

### Tests rapides
```bash
python3 test_automatique.py --quick
```

## 🧠 Système Machine Learning

- **43 caractéristiques** extraites automatiquement
- **Modèle Binary Relevance** avec Random Forest  
- **Prédiction intelligente** de 3-7 algorithmes optimaux
- **Amélioration du makespan** de 10-30%

## 📁 Structure du projet
```
├── project.sh                    # 🚀 Script automatisé complet
├── assistant_ml.py               # 🎓 Interface guidée
├── binary_relevance_msrcpsp.py   # 🧠 Système ML principal
├── test_automatique.py           # 🧪 Tests automatisés
├── Instances/                    # 📁 6600+ instances
├── resultats/                    # 📂 Résultats et modèles ML
└── docs/                         # 📚 Documentation complète
    ├── README_DOCS.md            #     Index de la documentation
    ├── GUIDE_ML.md               #     Guide ML pour débutants
    ├── README_ML.md              #     Documentation technique ML
    ├── COMMENT_TESTER.md         #     Guide de test
    └── (10+ autres guides)       #     Documentation détaillée
```

## 📚 Documentation

### Guide d'accès rapide
- **`docs/README_DOCS.md`** - 📋 Index de toute la documentation
- **`docs/GUIDE_ML.md`** - 🎓 Guide Machine Learning pour débutants
- **`docs/COMMENT_TESTER.md`** - 🧪 Guide pour tester le projet

### Documentation technique
- **`docs/README_ML.md`** - Documentation technique ML complète
- **`docs/README_PROJECT_SH.md`** - Guide du script automatisé
- **`docs/DOCUMENTATION_PROJECT_SH.md`** - Documentation technique du script

### Navigation
```bash
# Explorer la documentation
cd docs/
cat README_DOCS.md

# Retourner au projet
cd ..
```

## 🎯 Commandes principales

| Objectif | Commande |
|----------|----------|
| **Automatisation complète** | `./project.sh` |
| **Interface simple** | `python3 assistant_ml.py` |
| **Tests complets** | `python3 test_automatique.py` |
| **Système ML avancé** | `python3 binary_relevance_msrcpsp.py` |

## 🏆 Résultats

Transforme un solveur classique en système intelligent qui :
- ✅ Sélectionne automatiquement les meilleurs algorithmes
- ✅ Améliore le makespan de manière mesurable  
- ✅ Fonctionne sur 6600+ instances
- ✅ S'automatise en une commande
- ✅ Documentation complète dans `docs/`

**🎉 Votre système MS-RCPSP avec IA est prêt !**

**📚 Pour la documentation complète : `cd docs/` puis `cat README_DOCS.md`**

---
**Projet universitaire 2025 - Zeini-23025**

## Strict scientific dataset generation

Strict generation interprets skill-level rows as flattened worker-slot
requirements, checks exact per-task staffing feasibility before scheduling,
and validates every complete schedule before writing a label. Quality reports
separate invalid input, static infeasibility, scheduler failure, validation
failure, missing priority-rule results, and valid instances. Relaxed scheduling
is diagnostic-only and cannot generate training data.

For a deterministic verification sample without overwriting main results:

```bash
python makespan_calculator.py --strict --limit 20 \
  --results-dir outputs/verification/sample20_results \
  --report-dir outputs/verification/sample20_reports
```

See `docs/SKILL_LEVEL_SLOT_MAPPING_FIX.md` for the exact cumulative-offset
mapping and its evidence limits.
