
import json
from pathlib import Path

import pandas as pd
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold

from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


# Load training features and original training molecules
features = pd.read_csv("data/dili_train_features.csv")
molecules = pd.read_csv("data/dili_train.csv")

if len(features) != len(molecules):
    raise ValueError("Feature rows and molecule rows do not match.")

if not features["label"].equals(molecules["label"]):
    raise ValueError("Labels or row order do not match.")

X = features.drop(columns=["label"])
y = features["label"].astype(int)


# Generate one scaffold group per molecule
groups = []

for index, smiles in enumerate(molecules["SMILES"]):
    mol = Chem.MolFromSmiles(smiles)

    if mol is None:
        raise ValueError(f"Invalid SMILES at training row {index}")

    scaffold = MurckoScaffold.GetScaffoldForMol(mol)

    if scaffold is None or scaffold.GetNumAtoms() == 0:
        # Keep acyclic molecules as individual groups
        group = f"ACYCLIC_{index}"
    else:
        group = Chem.MolToSmiles(scaffold, canonical=True)

    groups.append(group)

groups = pd.Series(groups)

print("Training molecules:", len(X))
print("Unique scaffold groups:", groups.nunique())
print("Feature count:", X.shape[1])


# Define models
models = {
    "Random Forest": RandomForestClassifier(
        n_estimators=400,
        max_features="sqrt",
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    ),
    "Extra Trees": ExtraTreesClassifier(
        n_estimators=400,
        max_features="sqrt",
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    ),
    "Logistic Regression": make_pipeline(
        StandardScaler(),
        LogisticRegression(
            class_weight="balanced",
            max_iter=2000,
            random_state=42,
        ),
    ),
}


# Scaffold-aware cross-validation
cv = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42,
)

scoring = {
    "roc_auc": "roc_auc",
    "average_precision": "average_precision",
    "balanced_accuracy": "balanced_accuracy",
}

results = {}

for name, model in models.items():
    scores = cross_validate(
        model,
        X,
        y,
        groups=groups,
        cv=cv,
        scoring=scoring,
        n_jobs=1,
        error_score="raise",
    )

    results[name] = {}

    print(f"\n{name}")

    for metric in scoring:
        values = scores[f"test_{metric}"]
        mean_score = float(values.mean())
        std_score = float(values.std())

        results[name][metric] = {
            "mean": mean_score,
            "std": std_score,
        }

        print(
            f"{metric}: "
            f"{mean_score:.4f} +/- {std_score:.4f}"
        )


# Save CV results separately; do not evaluate the test set here
Path("reports").mkdir(exist_ok=True)

with open("reports/dili_scaffold_cv_comparison.json", "w") as f:
    json.dump(results, f, indent=2)

print("\nSaved: reports/dili_scaffold_cv_comparison.json")
print("Scaffold-aware training-only comparison completed.")
