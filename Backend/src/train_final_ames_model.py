"""Compare, tune, calibrate, and evaluate the Ames mutagenicity model on scaffold-separated train/test splits."""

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
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    fbeta_score,
    matthews_corrcoef,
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chemistry import FEATURE_COLUMNS, MACCS_N_BITS, MORGAN_N_BITS  # noqa: E402

FEATURE_FILE = ROOT / "data" / "ames_feature_matrix.csv"
MOLECULE_FILE = ROOT / "data" / "ames_genotoxicity_final.csv"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42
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


def main():
    feat_df = pd.read_csv(FEATURE_FILE)
    mol_df = pd.read_csv(MOLECULE_FILE)

    if len(feat_df) != len(mol_df):
        raise ValueError("Ames feature and molecule row counts differ.")

    train_mask = feat_df["split"] == "train"
    test_mask = feat_df["split"] == "test"

    X_train = feat_df.loc[train_mask, FEATURE_COLUMNS].to_numpy(dtype=np.float32)
    y_train = feat_df.loc[train_mask, "Activity"].to_numpy(dtype=int)
    g_train = mol_df.loc[train_mask, "scaffold_group"].to_numpy()

    X_test = feat_df.loc[test_mask, FEATURE_COLUMNS].to_numpy(dtype=np.float32)
    y_test = feat_df.loc[test_mask, "Activity"].to_numpy(dtype=int)

    spw = float((y_train == 0).sum()) / max(float((y_train == 1).sum()), 1.0)
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    cv_splits = list(cv.split(X_train, y_train, groups=g_train))

    candidates = [
        (
            "RandomForest",
            RandomForestClassifier(
                n_estimators=500, max_features="sqrt", min_samples_leaf=1,
                class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1
            ),
            {"n_estimators": 500, "max_features": "sqrt", "min_samples_leaf": 1, "class_weight": "balanced"},
        ),
        (
            "ExtraTrees",
            ExtraTreesClassifier(
                n_estimators=500, max_features="sqrt", min_samples_leaf=1,
                class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1
            ),
            {"n_estimators": 500, "max_features": "sqrt", "min_samples_leaf": 1, "class_weight": "balanced"},
        ),
        (
            "XGBoost",
            XGBClassifier(
                n_estimators=400, max_depth=6, learning_rate=0.05,
                subsample=0.8, colsample_bytree=0.7, scale_pos_weight=spw,
                eval_metric="logloss", random_state=RANDOM_STATE, n_jobs=-1, tree_method="hist"
            ),
            {"n_estimators": 400, "max_depth": 6, "learning_rate": 0.05, "scale_pos_weight": round(spw, 3)},
        ),
        (
            "SVM_RBF",
            Pipeline([
                ("scaler", make_descriptor_scaler()),
                ("clf", SVC(
                    kernel="rbf", C=2.0, gamma="scale", probability=False,
                    class_weight="balanced", random_state=RANDOM_STATE
                )),
            ]),
            {"kernel": "rbf", "C": 2.0, "class_weight": "balanced", "descriptor_scaling": True},
        ),
        (
            "LogisticRegression",
            Pipeline([
                ("scaler", make_descriptor_scaler()),
                ("clf", LogisticRegression(
                    C=0.2, max_iter=2000, class_weight="balanced", random_state=RANDOM_STATE
                )),
            ]),
            {"C": 0.2, "class_weight": "balanced", "descriptor_scaling": True},
        ),
    ]

    cv_rows = []
    best_name, best_tmpl, best_params, best_score = None, None, None, -1.0

    print(f"Ames train={len(y_train)}, held-out test={len(y_test)}", flush=True)
    for name, tmpl, params in candidates:
        oof_scores = np.zeros(len(y_train), dtype=np.float64)
        for fi, vi in cv_splits:
            m = clone(tmpl)
            if name == "SVM_RBF":
                m.set_params(clf__probability=False)
                m.fit(X_train[fi], y_train[fi])
                oof_scores[vi] = m.decision_function(X_train[vi])
            else:
                m.fit(X_train[fi], y_train[fi])
                oof_scores[vi] = m.predict_proba(X_train[vi])[:, 1]

        auc = float(roc_auc_score(y_train, oof_scores))
        pr = float(average_precision_score(y_train, oof_scores))
        rank = 0.5 * auc + 0.5 * pr
        cv_rows.append({"Model": name, "CV_ROC_AUC": round(auc, 4), "CV_PR_AUC": round(pr, 4), "Rank_Score": round(rank, 4)})
        print(f"  {name:18s}: CV ROC-AUC={auc:.4f}, PR-AUC={pr:.4f}", flush=True)
        if rank > best_score:
            best_score = rank
            best_name, best_tmpl, best_params = name, tmpl, params

    print(f"Selected Ames model: {best_name}", flush=True)

    print("Computing OOF calibrated scores for threshold tuning...", flush=True)
    # Fast OOF Platt calibration for unbiased threshold selection
    oof_raw = np.zeros(len(y_train), dtype=np.float64)
    for idx, (fi, vi) in enumerate(cv_splits, start=1):
        m = clone(best_tmpl)
        if best_name == "SVM_RBF":
            m.set_params(clf__probability=False)
            m.fit(X_train[fi], y_train[fi])
            oof_raw[vi] = m.decision_function(X_train[vi])
        else:
            m.fit(X_train[fi], y_train[fi])
            p = np.clip(m.predict_proba(X_train[vi])[:, 1], 1e-6, 1 - 1e-6)
            oof_raw[vi] = np.log(p / (1.0 - p))
        print(f"  OOF fold {idx}/{len(cv_splits)} done", flush=True)

    oof_cal = np.zeros(len(y_train), dtype=np.float64)
    for fi, vi in cv_splits:
        platt = LogisticRegression()
        platt.fit(oof_raw[fi].reshape(-1, 1), y_train[fi])
        oof_cal[vi] = platt.predict_proba(oof_raw[vi].reshape(-1, 1))[:, 1]

    best_th, best_obj = 0.50, -1.0
    for th in np.linspace(0.25, 0.70, 46):
        preds = (oof_cal >= th).astype(int)
        obj = 0.5 * balanced_accuracy_score(y_train, preds) + 0.5 * fbeta_score(y_train, preds, beta=1.2, zero_division=0)
        if obj > best_obj:
            best_obj = obj
            best_th = float(round(th, 4))

    print(f"Fitting final CalibratedClassifierCV (threshold={best_th})...", flush=True)
    final_model = CalibratedClassifierCV(clone(best_tmpl), method="sigmoid", cv=cv_splits, n_jobs=1)
    final_model.fit(X_train, y_train)
    print("Evaluating Ames model on held-out test set...", flush=True)

    # Evaluate on held-out scaffold test set
    test_probs = final_model.predict_proba(X_test)[:, 1]
    test_preds = (test_probs >= best_th).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, test_preds, labels=[0, 1]).ravel()

    test_metrics = {
        "endpoint": "Ames bacterial mutagenicity",
        "selected_model": best_name,
        "decision_threshold": best_th,
        "test_molecules": int(len(y_test)),
        "negative_count": int((y_test == 0).sum()),
        "positive_count": int((y_test == 1).sum()),
        "accuracy": round(float(accuracy_score(y_test, test_preds)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_test, test_preds)), 4),
        "precision": round(float(precision_score(y_test, test_preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, test_preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, test_preds, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, test_probs)), 4),
        "average_precision": round(float(average_precision_score(y_test, test_probs)), 4),
        "mcc": round(float(matthews_corrcoef(y_test, test_preds)), 4),
        "brier_score": round(float(brier_score_loss(y_test, test_probs)), 4),
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
    }

    joblib.dump(final_model, MODEL_DIR / "ames_model.joblib")
    (MODEL_DIR / "ames_feature_columns.json").write_text(json.dumps(FEATURE_COLUMNS, indent=2), encoding="utf-8")

    config = {
        "endpoint": "Ames bacterial mutagenicity",
        "model_type": f"Calibrated({best_name}, sigmoid)",
        "base_estimator": best_name,
        "base_params": best_params,
        "calibration_method": "sigmoid (Platt scaling via 5-fold StratifiedGroupKFold)",
        "decision_threshold": best_th,
        "training_molecules": int(len(y_train)),
        "held_out_test_molecules": int(len(y_test)),
        "feature_count": len(FEATURE_COLUMNS),
        "candidate_comparison": cv_rows,
        "held_out_test_metrics": test_metrics,
        "test_data_used_for_training": False,
    }
    (REPORT_DIR / "ames_final_model_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    pd.DataFrame(cv_rows).to_csv(REPORT_DIR / "ames_model_comparison.csv", index=False)
    (REPORT_DIR / "ames_test_evaluation.json").write_text(json.dumps(test_metrics, indent=2), encoding="utf-8")

    print("\nAMES HELD-OUT TEST EVALUATION:")
    print(json.dumps(test_metrics, indent=2))


if __name__ == "__main__":
    main()
