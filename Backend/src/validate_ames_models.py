
from pathlib import Path
import time

import numpy as np
import pandas as pd

from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    f1_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
FEATURE_FILE = ROOT / "data" / "ames_feature_matrix.csv"
MOLECULE_FILE = ROOT / "data" / "ames_genotoxicity_final.csv"
REPORT_DIR = ROOT / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Load data and verify alignment
features = pd.read_csv(FEATURE_FILE)
molecules = pd.read_csv(MOLECULE_FILE)

if len(features) != len(molecules):
    raise ValueError("Feature and molecule row counts differ.")

if not features["Activity"].equals(molecules["Activity"]):
    raise ValueError("Activity labels or row order differ.")

X = features.drop(columns=["Activity"])
y = features["Activity"].astype(int)

# Build scaffold groups
groups = []

for smiles in molecules["canonical_smiles"]:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles}")

    scaffold = MurckoScaffold.MurckoScaffoldSmiles(
        mol=mol,
        includeChirality=False,
    )

    if not scaffold:
        scaffold = "ACYCLIC_" + Chem.MolToSmiles(mol)

    groups.append(scaffold)

groups = np.asarray(groups)

# Five-fold stratified group cross-validation.
# No scaffold group should occur in both sides of a fold.
cv = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42,
)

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

rows = []

for model_name, model_template in models.items():
    print(f"\nEvaluating {model_name}...")
    start_time = time.time()

    for fold, (train_idx, val_idx) in enumerate(
        cv.split(X, y, groups), start=1
    ):
        train_groups = set(groups[train_idx])
        val_groups = set(groups[val_idx])

        if not train_groups.isdisjoint(val_groups):
            raise ValueError(f"Scaffold leakage in fold {fold}")

        # Fresh model instance for every fold
        import sklearn.base
        model = sklearn.base.clone(model_template)

        X_train = X.iloc[train_idx]
        X_val = X.iloc[val_idx]
        y_train = y.iloc[train_idx]
        y_val = y.iloc[val_idx]

        model.fit(X_train, y_train)
        probabilities = model.predict_proba(X_val)[:, 1]
        predictions = model.predict(X_val)

        rows.append({
            "Model": model_name,
            "Fold": fold,
            "Train_Size": len(train_idx),
            "Validation_Size": len(val_idx),
            "ROC_AUC": roc_auc_score(y_val, probabilities),
            "PR_AUC": average_precision_score(y_val, probabilities),
            "Balanced_Accuracy": balanced_accuracy_score(
                y_val, predictions
            ),
            "F1": f1_score(y_val, predictions, zero_division=0),
        })

        print(
            f"Fold {fold}: "
            f"ROC-AUC={rows[-1]['ROC_AUC']:.4f}, "
            f"PR-AUC={rows[-1]['PR_AUC']:.4f}"
        )

    print(f"Elapsed seconds: {time.time() - start_time:.1f}")

# Save per-fold scores
fold_df = pd.DataFrame(rows)
fold_path = REPORT_DIR / "ames_scaffold_cv_folds.csv"
fold_df.to_csv(fold_path, index=False)

# Summarize mean and standard deviation across folds
metrics = [
    "ROC_AUC",
    "PR_AUC",
    "Balanced_Accuracy",
    "F1",
]

summary = (
    fold_df.groupby("Model")[metrics]
    .agg(["mean", "std"])
    .round(4)
)

summary_path = REPORT_DIR / "ames_scaffold_cv_summary.csv"
summary.to_csv(summary_path)

print("\nCROSS-VALIDATION SUMMARY (mean and standard deviation)")
print(summary.to_string())

print("\nFold-level results saved to:", fold_path)
print("Summary saved to:", summary_path)
