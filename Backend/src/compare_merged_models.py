"""Compare classical ML algorithms via 5-fold StratifiedGroupKFold CV on TOIP training sets."""

from pathlib import Path
import json
import sys
import warnings

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from xgboost import XGBClassifier

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from chemistry import DESCRIPTOR_FUNCTIONS, FEATURE_COLUMNS, MORGAN_N_BITS, MACCS_N_BITS  # noqa: E402

DATA_DIR = ROOT / "data"
REPORT_DIR = ROOT / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

ENDPOINTS = [
    "Carcinogenicity",
    "Cardiotoxicity",
    "Developmental toxicity",
    "Hepatotoxicity",
    "Nephrotoxicity",
    "Neurotoxicity",
    "Reproductive toxicity",
]

RANDOM_STATE = 42
N_SPLITS = 5
BINARY_COUNT = MORGAN_N_BITS + MACCS_N_BITS
DESC_INDICES = list(range(BINARY_COUNT, len(FEATURE_COLUMNS)))
BIN_INDICES = list(range(BINARY_COUNT))


def make_descriptor_scaler() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("binary", "passthrough", BIN_INDICES),
            ("desc", StandardScaler(), DESC_INDICES),
        ],
        remainder="drop",
    )


def make_candidate_models(scale_pos_weight: float) -> dict:
    return {
        "RandomForest": RandomForestClassifier(
            n_estimators=400,
            max_features="sqrt",
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
        "ExtraTrees": ExtraTreesClassifier(
            n_estimators=400,
            max_features="sqrt",
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
        "XGBoost": XGBClassifier(
            n_estimators=350,
            max_depth=5,
            learning_rate=0.04,
            subsample=0.8,
            colsample_bytree=0.7,
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            random_state=RANDOM_STATE,
            n_jobs=-1,
            tree_method="hist",
        ),
        "SVM_RBF": Pipeline([
            ("scaler", make_descriptor_scaler()),
            ("clf", SVC(
                kernel="rbf",
                C=2.0,
                gamma="scale",
                probability=False,
                class_weight="balanced",
                random_state=RANDOM_STATE,
            )),
        ]),
        "LogisticRegression": Pipeline([
            ("scaler", make_descriptor_scaler()),
            ("clf", LogisticRegression(
                C=0.2,
                max_iter=2000,
                class_weight="balanced",
                random_state=RANDOM_STATE,
            )),
        ]),
    }


def main():
    all_results = []

    for endpoint in ENDPOINTS:
        key = endpoint.lower().replace(" ", "_")
        train_df = pd.read_csv(DATA_DIR / f"merged_{key}_train.csv")
        meta_df = pd.read_csv(DATA_DIR / f"merged_{key}_train_meta.csv")

        if len(train_df) != len(meta_df):
            raise ValueError(f"Train/meta row mismatch for {endpoint}")

        X = train_df[FEATURE_COLUMNS].to_numpy(dtype=np.float32)
        y = train_df[endpoint].to_numpy(dtype=int)
        groups = meta_df["scaffold_group"].to_numpy()

        neg = int((y == 0).sum())
        pos = int((y == 1).sum())
        spw = neg / max(pos, 1)

        cv = StratifiedGroupKFold(n_splits=N_SPLITS, shuffle=True, random_state=RANDOM_STATE)
        print(f"\n{'=' * 70}\nEndpoint: {endpoint} (train={len(y)}, pos={pos}, neg={neg})", flush=True)

        for model_name, template in make_candidate_models(spw).items():
            fold_rows = []
            for fit_idx, val_idx in cv.split(X, y, groups=groups):
                m = clone(template)
                m.fit(X[fit_idx], y[fit_idx])
                if hasattr(m, "predict_proba"):
                    scores = m.predict_proba(X[val_idx])[:, 1]
                else:
                    scores = m.decision_function(X[val_idx])
                preds = m.predict(X[val_idx])

                fold_rows.append({
                    "roc_auc": roc_auc_score(y[val_idx], scores),
                    "average_precision": average_precision_score(y[val_idx], scores),
                    "balanced_accuracy": balanced_accuracy_score(y[val_idx], preds),
                    "precision": precision_score(y[val_idx], preds, zero_division=0),
                    "recall": recall_score(y[val_idx], preds, zero_division=0),
                    "f1": f1_score(y[val_idx], preds, zero_division=0),
                })

            fdf = pd.DataFrame(fold_rows)
            rec = {
                "endpoint": endpoint,
                "model": model_name,
                "folds": N_SPLITS,
                "roc_auc_mean": float(fdf["roc_auc"].mean()),
                "roc_auc_std": float(fdf["roc_auc"].std()),
                "average_precision_mean": float(fdf["average_precision"].mean()),
                "average_precision_std": float(fdf["average_precision"].std()),
                "balanced_accuracy_mean": float(fdf["balanced_accuracy"].mean()),
                "precision_mean": float(fdf["precision"].mean()),
                "recall_mean": float(fdf["recall"].mean()),
                "f1_mean": float(fdf["f1"].mean()),
            }
            all_results.append(rec)
            print(
                f"  {model_name:18s}: AUC={rec['roc_auc_mean']:.3f}+/-{rec['roc_auc_std']:.3f} | "
                f"PR={rec['average_precision_mean']:.3f} | BAcc={rec['balanced_accuracy_mean']:.3f} | "
                f"Rec={rec['recall_mean']:.3f} | F1={rec['f1_mean']:.3f}",
                flush=True,
            )

    out_df = pd.DataFrame(all_results)
    out_df.to_csv(REPORT_DIR / "merged_scaffold_cv_comparison.csv", index=False)
    (REPORT_DIR / "merged_scaffold_cv_comparison.json").write_text(
        json.dumps(all_results, indent=2), encoding="utf-8"
    )
    print("\nSaved merged_scaffold_cv_comparison.csv and .json")


if __name__ == "__main__":
    main()
