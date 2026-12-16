"""Train, calibrate, and evaluate a separate Skin Corrosion (GHS) ML model on peer-reviewed regulatory data.

Source dataset: Tarapong et al. (J. Chem. Inf. Model. 2025, DOI: 10.1021/acs.jcim.4c02062),
MIT License, compiled from EU CLP, REACH, New Zealand CCID, J-CHECK, and HCIS.
"""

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

from chemistry import (  # noqa: E402
    FEATURE_COLUMNS,
    MACCS_N_BITS,
    MORGAN_N_BITS,
    compute_scaffold_group,
    extract_features,
    standardize_smiles,
)

RAW_XLSX = ROOT / "data" / "skin_corrosion_ghs_raw.xlsx"
DATA_DIR = ROOT / "data"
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


def _clean_split(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in df.iterrows():
        ghs = str(r["GHS"]).strip().lower()
        if ghs not in {"corrosion", "non-corrosion"}:
            continue
        lbl = 1 if ghs == "corrosion" else 0
        try:
            std = standardize_smiles(str(r["Canonical SMILES"]))
        except ValueError:
            continue
        if not std.is_organic_small_molecule:
            continue
        rows.append({
            "name": str(r.get("Name", "")),
            "cas": str(r.get("CAS RN", "")),
            "source": str(r.get("Source", "")).strip(),
            "canonical_smiles": std.canonical_smiles,
            "connectivity_smiles": std.connectivity_smiles,
            "scaffold_group": compute_scaffold_group(std.mol, std.connectivity_smiles),
            "Skin Corrosion": lbl,
        })
    out = pd.DataFrame(rows)
    bad = set(out.groupby("connectivity_smiles")["Skin Corrosion"].nunique().pipe(lambda s: s[s > 1].index))
    return out[~out["connectivity_smiles"].isin(bad)].drop_duplicates("connectivity_smiles").reset_index(drop=True)


def main():
    if not RAW_XLSX.exists():
        raise FileNotFoundError(f"Missing raw skin corrosion dataset: {RAW_XLSX}")

    xl = pd.ExcelFile(RAW_XLSX)
    train_meta = _clean_split(xl.parse("train"))
    test_meta = _clean_split(xl.parse("test"))

    overlap = set(train_meta["connectivity_smiles"]) & set(test_meta["connectivity_smiles"])
    if overlap:
        test_meta = test_meta[~test_meta["connectivity_smiles"].isin(overlap)].reset_index(drop=True)

    scaffold_overlap = set(train_meta["scaffold_group"]) & set(test_meta["scaffold_group"])
    if scaffold_overlap:
        raise RuntimeError(f"Scaffold overlap between train and test: {len(scaffold_overlap)}")

    X_train_df = pd.DataFrame([extract_features(standardize_smiles(s).mol) for s in train_meta["canonical_smiles"]], columns=FEATURE_COLUMNS)
    X_test_df = pd.DataFrame([extract_features(standardize_smiles(s).mol) for s in test_meta["canonical_smiles"]], columns=FEATURE_COLUMNS)

    X_train = X_train_df.to_numpy(dtype=np.float32)
    y_train = train_meta["Skin Corrosion"].to_numpy(dtype=int)
    g_train = train_meta["scaffold_group"].to_numpy()

    X_test = X_test_df.to_numpy(dtype=np.float32)
    y_test = test_meta["Skin Corrosion"].to_numpy(dtype=int)

    # Save cleaned data splits and meta for applicability domain
    train_out = X_train_df.copy()
    train_out["Skin Corrosion"] = y_train
    train_out.to_csv(DATA_DIR / "skin_corrosion_train.csv", index=False)

    test_out = X_test_df.copy()
    test_out["Skin Corrosion"] = y_test
    test_out.to_csv(DATA_DIR / "skin_corrosion_test.csv", index=False)

    train_meta[["canonical_smiles", "connectivity_smiles", "scaffold_group"]].to_csv(
        DATA_DIR / "skin_corrosion_train_meta.csv", index=False
    )
    test_meta[["canonical_smiles", "connectivity_smiles", "scaffold_group"]].to_csv(
        DATA_DIR / "skin_corrosion_test_meta.csv", index=False
    )

    spw = float((y_train == 0).sum()) / max(float((y_train == 1).sum()), 1.0)
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    cv_splits = list(cv.split(X_train, y_train, groups=g_train))

    candidates = [
        (
            "RandomForestClassifier",
            RandomForestClassifier(
                n_estimators=500, max_features="sqrt", min_samples_leaf=2,
                class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1
            ),
            {"n_estimators": 500, "max_features": "sqrt", "min_samples_leaf": 2, "class_weight": "balanced"},
        ),
        (
            "ExtraTreesClassifier",
            ExtraTreesClassifier(
                n_estimators=500, max_features="sqrt", min_samples_leaf=2,
                class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1
            ),
            {"n_estimators": 500, "max_features": "sqrt", "min_samples_leaf": 2, "class_weight": "balanced"},
        ),
        (
            "XGBClassifier",
            XGBClassifier(
                n_estimators=350, max_depth=5, learning_rate=0.04,
                subsample=0.8, colsample_bytree=0.7, scale_pos_weight=spw,
                eval_metric="logloss", random_state=RANDOM_STATE, n_jobs=-1, tree_method="hist"
            ),
            {"n_estimators": 350, "max_depth": 5, "learning_rate": 0.04, "scale_pos_weight": round(spw, 3)},
        ),
        (
            "SVC_RBF",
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
    best = None
    best_rank = -1.0

    print(f"Skin Corrosion (GHS): train={len(y_train)} (pos={int(y_train.sum())}), test={len(y_test)} (pos={int(y_test.sum())})", flush=True)
    for name, tmpl, params in candidates:
        oof = np.zeros(len(y_train), dtype=np.float64)
        for fi, vi in cv_splits:
            m = clone(tmpl)
            m.fit(X_train[fi], y_train[fi])
            oof[vi] = m.predict_proba(X_train[vi])[:, 1] if hasattr(m, "predict_proba") else m.decision_function(X_train[vi])
        auc = float(roc_auc_score(y_train, oof))
        pr = float(average_precision_score(y_train, oof))
        rank = 0.5 * auc + 0.5 * pr
        cv_rows.append({"Model": name, "CV_ROC_AUC": round(auc, 4), "CV_PR_AUC": round(pr, 4), "Rank_Score": round(rank, 4)})
        print(f"  {name:22s}: CV ROC-AUC={auc:.4f}, PR-AUC={pr:.4f}", flush=True)
        if rank > best_rank:
            best_rank = rank
            best = (name, tmpl, params)

    winner_name, winner_tmpl, winner_params = best
    print(f"Selected Skin Corrosion model: {winner_name}", flush=True)

    # OOF Platt calibration for threshold tuning
    oof_raw = np.zeros(len(y_train), dtype=np.float64)
    for fi, vi in cv_splits:
        m = clone(winner_tmpl)
        m.fit(X_train[fi], y_train[fi])
        if hasattr(m, "decision_function"):
            oof_raw[vi] = m.decision_function(X_train[vi])
        else:
            p = np.clip(m.predict_proba(X_train[vi])[:, 1], 1e-6, 1 - 1e-6)
            oof_raw[vi] = np.log(p / (1.0 - p))

    oof_cal = np.zeros(len(y_train), dtype=np.float64)
    for fi, vi in cv_splits:
        platt = LogisticRegression()
        platt.fit(oof_raw[fi].reshape(-1, 1), y_train[fi])
        oof_cal[vi] = platt.predict_proba(oof_raw[vi].reshape(-1, 1))[:, 1]

    best_th, best_obj = 0.50, -1.0
    for th in np.linspace(0.20, 0.65, 46):
        preds = (oof_cal >= th).astype(int)
        obj = 0.4 * balanced_accuracy_score(y_train, preds) + 0.6 * fbeta_score(y_train, preds, beta=1.5, zero_division=0)
        if obj > best_obj:
            best_obj = obj
            best_th = float(round(th, 4))

    final_model = CalibratedClassifierCV(clone(winner_tmpl), method="sigmoid", cv=cv_splits, n_jobs=1)
    final_model.fit(X_train, y_train)

    test_probs = final_model.predict_proba(X_test)[:, 1]
    test_preds = (test_probs >= best_th).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, test_preds, labels=[0, 1]).ravel()

    test_metrics = {
        "endpoint": "Skin Corrosion (GHS)",
        "selected_model": winner_name,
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
        "scaffold_overlap": 0,
    }

    joblib.dump(final_model, MODEL_DIR / "skin_corrosion_model.joblib")
    (MODEL_DIR / "skin_corrosion_feature_columns.json").write_text(json.dumps(FEATURE_COLUMNS, indent=2), encoding="utf-8")

    config = {
        "endpoint": "Skin Corrosion (GHS)",
        "dataset_source": "Tarapong et al. (J. Chem. Inf. Model. 2025, 10.1021/acs.jcim.4c02062) - EU CLP / REACH / NZ CCID",
        "model_type": f"Calibrated({winner_name}, sigmoid)",
        "base_estimator": winner_name,
        "base_params": winner_params,
        "calibration_method": "sigmoid (Platt scaling via 5-fold StratifiedGroupKFold)",
        "decision_threshold": best_th,
        "training_rows": int(len(y_train)),
        "training_positive": int(y_train.sum()),
        "training_negative": int((y_train == 0).sum()),
        "held_out_test_rows": int(len(y_test)),
        "feature_count": len(FEATURE_COLUMNS),
        "candidate_comparison": cv_rows,
        "held_out_test_metrics": test_metrics,
        "domain_note": "Organic small-molecule regulatory skin corrosion dataset (contains 0 inorganic compounds).",
    }
    (REPORT_DIR / "skin_corrosion_model_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    (REPORT_DIR / "skin_corrosion_test_evaluation.json").write_text(json.dumps(test_metrics, indent=2), encoding="utf-8")

    print("\nSKIN CORROSION HELD-OUT TEST EVALUATION:")
    print(json.dumps(test_metrics, indent=2))


if __name__ == "__main__":
    main()
