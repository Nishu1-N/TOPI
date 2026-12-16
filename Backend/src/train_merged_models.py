"""Tune, select, calibrate (Platt sigmoid), and threshold-optimize models for all 7 TOIP endpoints."""

import argparse
from pathlib import Path
import json
import sys
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    f1_score,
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

from chemistry import FEATURE_COLUMNS, MACCS_N_BITS, MORGAN_N_BITS  # noqa: E402

DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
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
BIN_INDICES = list(range(BINARY_COUNT))
DESC_INDICES = list(range(BINARY_COUNT, len(FEATURE_COLUMNS)))


def make_descriptor_scaler() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("binary", "passthrough", BIN_INDICES),
            ("desc", StandardScaler(), DESC_INDICES),
        ],
        remainder="drop",
    )


def get_candidates(spw: float, n_rows: int) -> list[tuple[str, object, dict]]:
    is_large = n_rows > 10000
    n_trees = 250 if is_large else 500
    cands: list[tuple[str, object, dict]] = [
        (
            "RandomForestClassifier",
            RandomForestClassifier(
                n_estimators=n_trees,
                max_features="sqrt",
                min_samples_leaf=3 if is_large else 2,
                class_weight="balanced",
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
            {"n_estimators": n_trees, "max_features": "sqrt", "min_samples_leaf": 3 if is_large else 2, "class_weight": "balanced"},
        ),
        (
            "ExtraTreesClassifier",
            ExtraTreesClassifier(
                n_estimators=n_trees,
                max_features="sqrt",
                min_samples_leaf=3 if is_large else 2,
                class_weight="balanced",
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
            {"n_estimators": n_trees, "max_features": "sqrt", "min_samples_leaf": 3 if is_large else 2, "class_weight": "balanced"},
        ),
        (
            "XGBClassifier",
            XGBClassifier(
                n_estimators=350,
                max_depth=5,
                learning_rate=0.04,
                subsample=0.8,
                colsample_bytree=0.7,
                scale_pos_weight=spw,
                eval_metric="logloss",
                random_state=RANDOM_STATE,
                n_jobs=-1,
                tree_method="hist",
            ),
            {"n_estimators": 350, "max_depth": 5, "learning_rate": 0.04, "scale_pos_weight": round(spw, 3)},
        ),
        (
            "LogisticRegression_L2",
            Pipeline([
                ("scaler", make_descriptor_scaler()),
                ("clf", LogisticRegression(
                    C=0.25,
                    max_iter=1000,
                    class_weight="balanced",
                    random_state=RANDOM_STATE,
                )),
            ]),
            {"C": 0.25, "penalty": "l2", "class_weight": "balanced", "descriptor_scaling": True},
        ),
    ]
    if not is_large:
        cands.append((
            "RandomForestClassifier_leaf1",
            RandomForestClassifier(
                n_estimators=500,
                max_features="sqrt",
                min_samples_leaf=1,
                class_weight="balanced_subsample",
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
            {"n_estimators": 500, "max_features": "sqrt", "min_samples_leaf": 1, "class_weight": "balanced_subsample"},
        ))
        cands.append((
            "SVC_RBF",
            Pipeline([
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
            {"kernel": "rbf", "C": 2.0, "class_weight": "balanced", "descriptor_scaling": True},
        ))
    return cands


def select_optimal_threshold(y_true: np.ndarray, oof_probs: np.ndarray) -> tuple[float, dict]:
    """Choose calibrated threshold balancing F1 and balanced accuracy without overly low cutoffs."""
    best_th = 0.50
    best_obj = -1.0
    best_stats = {}

    for th in np.linspace(0.35, 0.70, 36):
        preds = (oof_probs >= th).astype(int)
        bacc = float(balanced_accuracy_score(y_true, preds))
        f1 = float(f1_score(y_true, preds, zero_division=0))
        rec = float(recall_score(y_true, preds, zero_division=0))
        obj = 0.5 * bacc + 0.5 * f1
        if obj > best_obj:
            best_obj = obj
            best_th = float(round(th, 4))
            best_stats = {"balanced_accuracy": round(bacc, 4), "f1": round(f1, 4), "recall": round(rec, 4)}

    return best_th, best_stats


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoints", nargs="*", default=ENDPOINTS)
    args = parser.parse_args()
    selected = [ep for ep in ENDPOINTS if ep in set(args.endpoints)]

    summary_path = REPORT_DIR / "merged_model_training_summary.csv"
    existing_summary = {}
    if summary_path.exists():
        for row in pd.read_csv(summary_path).to_dict(orient="records"):
            existing_summary[row["endpoint"]] = row

    for endpoint in selected:
        key = endpoint.lower().replace(" ", "_")
        train_df = pd.read_csv(DATA_DIR / f"merged_{key}_train.csv")
        meta_df = pd.read_csv(DATA_DIR / f"merged_{key}_train_meta.csv")

        X = train_df[FEATURE_COLUMNS].to_numpy(dtype=np.float32)
        y = train_df[endpoint].to_numpy(dtype=int)
        groups = meta_df["scaffold_group"].to_numpy()

        neg = int((y == 0).sum())
        pos = int((y == 1).sum())
        spw = neg / max(pos, 1)

        cv = StratifiedGroupKFold(n_splits=N_SPLITS, shuffle=True, random_state=RANDOM_STATE)
        cv_splits = list(cv.split(X, y, groups=groups))

        best_candidate = None
        best_rank_score = -1.0
        candidate_reports = []

        print(f"\n{'=' * 70}\nTuning & selecting model for: {endpoint} (n={len(y)}, pos={pos})", flush=True)

        for cand_name, template, params in get_candidates(spw, len(y)):
            # Evaluate uncalibrated OOF ranking score (ROC-AUC + PR-AUC) via fast SVC decision_function or predict_proba
            oof_scores = np.zeros(len(y), dtype=np.float64)
            for fit_idx, val_idx in cv_splits:
                m = clone(template)
                # Speed up SVC inside selection loop by avoiding nested Platt CV
                if cand_name == "SVC_RBF":
                    m.set_params(clf__probability=False)
                    m.fit(X[fit_idx], y[fit_idx])
                    oof_scores[val_idx] = m.decision_function(X[val_idx])
                else:
                    m.fit(X[fit_idx], y[fit_idx])
                    oof_scores[val_idx] = m.predict_proba(X[val_idx])[:, 1]

            auc = float(roc_auc_score(y, oof_scores))
            pr = float(average_precision_score(y, oof_scores))
            rank_score = 0.5 * auc + 0.5 * pr
            candidate_reports.append({
                "candidate": cand_name,
                "cv_roc_auc": round(auc, 4),
                "cv_pr_auc": round(pr, 4),
                "rank_score": round(rank_score, 4),
            })
            print(f"  {cand_name:28s}: CV ROC-AUC={auc:.4f}, PR-AUC={pr:.4f}, score={rank_score:.4f}", flush=True)

            if rank_score > best_rank_score:
                best_rank_score = rank_score
                best_candidate = (cand_name, template, params)

        winner_name, winner_template, winner_params = best_candidate
        print(f"  -> Selected: {winner_name}", flush=True)

        # Compute true OOF calibrated probabilities (nested inner calibration per outer fold)
        # so threshold tuning has zero optimistic bias
        oof_cal_probs = np.zeros(len(y), dtype=np.float64)
        for fit_idx, val_idx in cv_splits:
            inner_cv = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=RANDOM_STATE)
            inner_splits = list(inner_cv.split(X[fit_idx], y[fit_idx], groups=groups[fit_idx]))
            cal_inner = CalibratedClassifierCV(clone(winner_template), method="sigmoid", cv=inner_splits)
            cal_inner.fit(X[fit_idx], y[fit_idx])
            oof_cal_probs[val_idx] = cal_inner.predict_proba(X[val_idx])[:, 1]

        decision_threshold, oof_th_stats = select_optimal_threshold(y, oof_cal_probs)
        oof_brier = float(brier_score_loss(y, oof_cal_probs))
        oof_auc = float(roc_auc_score(y, oof_cal_probs))
        oof_pr = float(average_precision_score(y, oof_cal_probs))

        # Fit final Platt-calibrated ensemble over the 5 scaffold CV folds
        final_model = CalibratedClassifierCV(clone(winner_template), method="sigmoid", cv=cv_splits)
        final_model.fit(X, y)

        model_path = MODEL_DIR / f"{key}_model.joblib"
        columns_path = MODEL_DIR / f"{key}_feature_columns.json"
        config_path = MODEL_DIR / f"{key}_model_config.json"

        joblib.dump(final_model, model_path)
        columns_path.write_text(json.dumps(FEATURE_COLUMNS, indent=2), encoding="utf-8")

        config = {
            "endpoint": endpoint,
            "model_type": f"Calibrated({winner_name}, sigmoid)",
            "base_estimator": winner_name,
            "base_params": winner_params,
            "calibration_method": "sigmoid (Platt scaling via 5-fold StratifiedGroupKFold)",
            "decision_threshold": decision_threshold,
            "oof_calibrated_roc_auc": round(oof_auc, 4),
            "oof_calibrated_pr_auc": round(oof_pr, 4),
            "oof_calibrated_brier": round(oof_brier, 4),
            "oof_threshold_metrics": oof_th_stats,
            "candidate_comparison": candidate_reports,
            "training_rows": int(len(y)),
            "training_positive": pos,
            "training_negative": neg,
            "feature_count": len(FEATURE_COLUMNS),
            "training_data": f"merged_{key}_train.csv",
            "test_data_used_for_training": False,
        }
        config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

        existing_summary[endpoint] = {
            "endpoint": endpoint,
            "selected_model": winner_name,
            "decision_threshold": decision_threshold,
            "oof_roc_auc": round(oof_auc, 4),
            "oof_pr_auc": round(oof_pr, 4),
            "oof_brier": round(oof_brier, 4),
            "training_rows": int(len(y)),
            "feature_count": len(FEATURE_COLUMNS),
            "model_file": model_path.name,
        }

        print(
            f"  Saved {model_path.name} | OOF Cal AUC={oof_auc:.4f}, PR={oof_pr:.4f}, "
            f"Brier={oof_brier:.4f}, threshold={decision_threshold:.2f} {oof_th_stats}",
            flush=True,
        )

    ordered_summary = [existing_summary[ep] for ep in ENDPOINTS if ep in existing_summary]
    pd.DataFrame(ordered_summary).to_csv(summary_path, index=False)
    print(f"\nTOIP calibrated models trained. Summary saved to: {summary_path}")


if __name__ == "__main__":
    main()
