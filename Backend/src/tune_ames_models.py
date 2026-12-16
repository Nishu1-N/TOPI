
from pathlib import Path
import json
import time

import numpy as np
import pandas as pd

from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold

from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import average_precision_score
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
FEATURE_FILE = ROOT / "data" / "ames_feature_matrix.csv"
MOLECULE_FILE = ROOT / "data" / "ames_genotoxicity_final.csv"
REPORT_DIR = ROOT / "reports"
MODEL_DIR = ROOT / "models"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

features = pd.read_csv(FEATURE_FILE)
molecules = pd.read_csv(MOLECULE_FILE)

if len(features) != len(molecules):
    raise ValueError("Feature and molecule row counts differ.")

if not features["Activity"].equals(molecules["Activity"]):
    raise ValueError("Activity labels or row order differ.")

X = features.drop(columns=["Activity"])
y = features["Activity"].astype(int)

# Build Bemis-Murcko scaffold groups
groups = []

for smiles in molecules["canonical_smiles"]:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles}")

    scaffold = MurckoScaffold.MurckoScaffoldSmiles(
        mol=mol,
        includeChirality=False,
    )

    # Keep acyclic molecules grouped by their exact structure
    if not scaffold:
        scaffold = "ACYCLIC_" + Chem.MolToSmiles(mol)

    groups.append(scaffold)

groups = np.asarray(groups)

cv = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42,
)

# Small, predefined search to keep runtime manageable
candidates = [
    {
        "model": "Random Forest",
        "params": {
            "n_estimators": 300,
            "max_depth": None,
            "min_samples_leaf": 2,
            "max_features": "sqrt",
        },
    },
    {
        "model": "Random Forest",
        "params": {
            "n_estimators": 300,
            "max_depth": 30,
            "min_samples_leaf": 2,
            "max_features": "sqrt",
        },
    },
    {
        "model": "Random Forest",
        "params": {
            "n_estimators": 500,
            "max_depth": None,
            "min_samples_leaf": 1,
            "max_features": "sqrt",
        },
    },
    {
        "model": "XGBoost",
        "params": {
            "n_estimators": 300,
            "max_depth": 4,
            "learning_rate": 0.05,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
        },
    },
    {
        "model": "XGBoost",
        "params": {
            "n_estimators": 300,
            "max_depth": 6,
            "learning_rate": 0.05,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
        },
    },
    {
        "model": "XGBoost",
        "params": {
            "n_estimators": 500,
            "max_depth": 4,
            "learning_rate": 0.03,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
        },
    },
]

def build_model(candidate):
    params = candidate["params"]

    if candidate["model"] == "Random Forest":
        return RandomForestClassifier(
            **params,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        )

    return XGBClassifier(
        **params,
        eval_metric="logloss",
        random_state=42,
        n_jobs=-1,
        tree_method="hist",
    )

all_results = []

for candidate_number, candidate in enumerate(candidates, start=1):
    name = candidate["model"]
    params = candidate["params"]

    print(f"\nCandidate {candidate_number}/{len(candidates)}")
    print(name, params)

    fold_scores = []
    start_time = time.time()

    for fold, (train_idx, val_idx) in enumerate(
        cv.split(X, y, groups), start=1
    ):
        if set(groups[train_idx]) & set(groups[val_idx]):
            raise ValueError(f"Scaffold leakage in fold {fold}")

        model = build_model(candidate)
        model.fit(X.iloc[train_idx], y.iloc[train_idx])

        probabilities = model.predict_proba(
            X.iloc[val_idx]
        )[:, 1]

        score = average_precision_score(
            y.iloc[val_idx],
            probabilities,
        )
        fold_scores.append(float(score))

        print(f"  Fold {fold}: PR-AUC={score:.4f}")

    result = {
        "candidate": candidate_number,
        "model": name,
        "params": params,
        "mean_pr_auc": float(np.mean(fold_scores)),
        "std_pr_auc": float(np.std(fold_scores, ddof=1)),
        "fold_pr_auc": fold_scores,
        "elapsed_seconds": round(time.time() - start_time, 2),
    }

    all_results.append(result)

    print(
        f"  Mean PR-AUC={result['mean_pr_auc']:.4f} "
        f"+/- {result['std_pr_auc']:.4f}"
    )

# Rank all candidates by mean PR-AUC
all_results.sort(
    key=lambda result: result["mean_pr_auc"],
    reverse=True,
)

json_path = REPORT_DIR / "ames_tuning_results.json"
csv_path = REPORT_DIR / "ames_tuning_summary.csv"

with open(json_path, "w", encoding="utf-8") as file:
    json.dump(all_results, file, indent=2)

summary_rows = []

for result in all_results:
    summary_rows.append({
        "Candidate": result["candidate"],
        "Model": result["model"],
        "Mean_PR_AUC": result["mean_pr_auc"],
        "Std_PR_AUC": result["std_pr_auc"],
        "Parameters": json.dumps(result["params"]),
        "Training_Seconds": result["elapsed_seconds"],
    })

summary_df = pd.DataFrame(summary_rows)
summary_df.to_csv(csv_path, index=False)

print("\nRANKED TUNING RESULTS")
print(summary_df.to_string(index=False))
print("\nSaved:", json_path)
print("Saved:", csv_path)
print(
    "\nBest candidate by mean PR-AUC:",
    all_results[0]["model"],
    all_results[0]["params"],
)
