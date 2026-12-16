
from pathlib import Path
import json
import time

import joblib
import numpy as np
import pandas as pd

from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from xgboost import XGBClassifier


ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "ames_feature_matrix.csv"
MOLECULE_FILE = ROOT / "data" / "ames_genotoxicity_final.csv"
REPORT_DIR = ROOT / "reports"
MODEL_DIR = ROOT / "models"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# 1. Load features and molecular structures
# --------------------------------------------------
features = pd.read_csv(DATA_FILE)
molecules = pd.read_csv(MOLECULE_FILE)

if len(features) != len(molecules):
    raise ValueError("Feature and molecule row counts do not match.")

if not features["Activity"].equals(molecules["Activity"]):
    raise ValueError("Activity labels or row order do not match.")

X = features.drop(columns=["Activity"])
y = features["Activity"].astype(int)

# --------------------------------------------------
# 2. Create Bemis-Murcko scaffold groups
# --------------------------------------------------
scaffolds = []

for smiles in molecules["canonical_smiles"]:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES found: {smiles}")

    scaffold = MurckoScaffold.MurckoScaffoldSmiles(
        mol=mol,
        includeChirality=False,
    )

    # Acyclic molecules can have an empty scaffold.
    # Group them by their canonical structure instead.
    if not scaffold:
        scaffold = "ACYCLIC_" + Chem.MolToSmiles(mol)

    scaffolds.append(scaffold)

groups = np.asarray(scaffolds)

print("Total molecules:", len(X))
print("Unique scaffold groups:", len(np.unique(groups)))
print("Class counts:")
print(y.value_counts().sort_index())

# --------------------------------------------------
# 3. Create scaffold-separated train/test split
# --------------------------------------------------
splitter = GroupShuffleSplit(
    n_splits=1,
    test_size=0.20,
    random_state=42,
)

train_idx, test_idx = next(
    splitter.split(X, y, groups=groups)
)

X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

train_groups = set(groups[train_idx])
test_groups = set(groups[test_idx])

assert train_groups.isdisjoint(test_groups), (
    "Scaffold leakage detected!"
)

print("\nTraining molecules:", len(train_idx))
print("Test molecules:", len(test_idx))
print("Training positive rate:", round(y_train.mean(), 4))
print("Test positive rate:", round(y_test.mean(), 4))
print("Shared scaffolds:", len(train_groups & test_groups))

# --------------------------------------------------
# 4. Define four classical ML models
# --------------------------------------------------
models = {
    "Random Forest": RandomForestClassifier(
        n_estimators=300,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    ),

    "XGBoost": XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="logloss",
        random_state=42,
        n_jobs=-1,
        tree_method="hist",
    ),

    "SVM (RBF)": make_pipeline(
        StandardScaler(),
        SVC(
            kernel="rbf",
            C=1.0,
            gamma="scale",
            probability=True,
            class_weight="balanced",
            random_state=42,
        ),
    ),

    "Logistic Regression": make_pipeline(
        StandardScaler(),
        LogisticRegression(
            max_iter=2000,
            class_weight="balanced",
            random_state=42,
        ),
    ),
}

# --------------------------------------------------
# 5. Train and evaluate
# --------------------------------------------------
results = []
trained_models = {}

for name, model in models.items():
    print(f"\nTraining {name}...")
    start = time.time()

    model.fit(X_train, y_train)

    elapsed = time.time() - start
    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)[:, 1]

    row = {
        "Model": name,
        "Accuracy": accuracy_score(y_test, predictions),
        "Balanced_Accuracy": balanced_accuracy_score(
            y_test, predictions
        ),
        "Precision": precision_score(
            y_test, predictions, zero_division=0
        ),
        "Recall": recall_score(
            y_test, predictions, zero_division=0
        ),
        "F1": f1_score(
            y_test, predictions, zero_division=0
        ),
        "ROC_AUC": roc_auc_score(y_test, probabilities),
        "PR_AUC": average_precision_score(
            y_test, probabilities
        ),
        "Training_Seconds": round(elapsed, 2),
    }

    results.append(row)
    trained_models[name] = model

    print(pd.Series(row).to_string())

# --------------------------------------------------
# 6. Save results and trained models
# --------------------------------------------------
results_df = pd.DataFrame(results).sort_values(
    "PR_AUC", ascending=False
)

results_path = REPORT_DIR / "ames_model_comparison.csv"
results_df.to_csv(results_path, index=False)

for name, model in trained_models.items():
    filename = name.lower().replace(" ", "_").replace("(", "").replace(")", "")
    joblib.dump(model, MODEL_DIR / f"ames_{filename}.joblib")

split_info = {
    "split_type": "Bemis-Murcko scaffold group split",
    "random_state": 42,
    "requested_test_fraction": 0.20,
    "train_size": int(len(train_idx)),
    "test_size": int(len(test_idx)),
    "unique_scaffolds": int(len(np.unique(groups))),
    "shared_scaffolds": int(len(train_groups & test_groups)),
    "train_positive_rate": float(y_train.mean()),
    "test_positive_rate": float(y_test.mean()),
}

with open(
    REPORT_DIR / "ames_scaffold_split_info.json",
    "w",
    encoding="utf-8",
) as f:
    json.dump(split_info, f, indent=2)

print("\nMODEL COMPARISON")
print(results_df.to_string(index=False))
print("\nResults saved to:", results_path)
print("Scaffold split details saved to reports/")
print("Models saved in:", MODEL_DIR)
