"""Train, compare via 5-fold scaffold CV, and evaluate LD50 and NOAEL regression models."""

from pathlib import Path
import json
import sys

import joblib
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
from sklearn.base import clone
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from xgboost import XGBRegressor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from chemistry import FEATURE_COLUMNS  # noqa: E402

DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42


def _build_candidates() -> dict[str, object]:
    return {
        "XGBRegressor": XGBRegressor(
            n_estimators=450,
            max_depth=6,
            learning_rate=0.04,
            subsample=0.8,
            colsample_bytree=0.7,
            reg_lambda=1.5,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
        "RandomForestRegressor": RandomForestRegressor(
            n_estimators=350,
            min_samples_leaf=2,
            max_features="sqrt",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
        "ExtraTreesRegressor": ExtraTreesRegressor(
            n_estimators=350,
            min_samples_leaf=2,
            max_features="sqrt",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
        "SVR_RBF": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("svr", SVR(kernel="rbf", C=3.0, epsilon=0.1)),
            ]
        ),
    }


def _regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    rmse = float(root_mean_squared_error(y_true, y_pred))
    mae = float(mean_absolute_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))
    sp = float(spearmanr(y_true, y_pred).statistic)
    pr = float(pearsonr(y_true, y_pred).statistic)
    within_1_log = float(np.mean(np.abs(y_true - y_pred) <= 1.0))
    within_05_log = float(np.mean(np.abs(y_true - y_pred) <= 0.5))
    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "spearman": round(sp, 4),
        "pearson": round(pr, 4),
        "within_0_5_log_fraction": round(within_05_log, 4),
        "within_1_0_log_fraction": round(within_1_log, 4),
    }


def train_and_evaluate_target(prefix: str, target_col: str, description: str) -> dict:
    train_df = pd.read_csv(DATA_DIR / f"{prefix}_train.csv")
    test_df = pd.read_csv(DATA_DIR / f"{prefix}_test.csv")
    train_meta = pd.read_csv(DATA_DIR / f"{prefix}_train_meta.csv")

    X_train = train_df[FEATURE_COLUMNS].to_numpy(dtype=np.float32)
    y_train = train_df[target_col].to_numpy(dtype=float)
    groups = train_meta["scaffold_group"].to_numpy()

    X_test = test_df[FEATURE_COLUMNS].to_numpy(dtype=np.float32)
    y_test = test_df[target_col].to_numpy(dtype=float)

    gkf = GroupKFold(n_splits=5)
    candidates = _build_candidates()
    cv_results: list[dict] = []
    oof_store: dict[str, np.ndarray] = {}

    for name, est in candidates.items():
        oof_pred = np.zeros(len(y_train), dtype=float)
        for tr_idx, va_idx in gkf.split(X_train, y_train, groups):
            model_fold = clone(est)
            model_fold.fit(X_train[tr_idx], y_train[tr_idx])
            oof_pred[va_idx] = model_fold.predict(X_train[va_idx])
        metrics = _regression_metrics(y_train, oof_pred)
        metrics["candidate"] = name
        cv_results.append(metrics)
        oof_store[name] = oof_pred
        print(f"[{prefix}] CV {name}: RMSE={metrics['rmse']} MAE={metrics['mae']} R2={metrics['r2']} Spearman={metrics['spearman']}")

    best_cv = min(cv_results, key=lambda r: r["rmse"])
    best_name = best_cv["candidate"]
    best_est = clone(candidates[best_name])
    best_est.fit(X_train, y_train)

    test_pred = best_est.predict(X_test)
    test_metrics = _regression_metrics(y_test, test_pred)
    print(f"[{prefix}] SELECTED {best_name} | TEST: {test_metrics}")

    joblib.dump(best_est, MODEL_DIR / f"{prefix}_model.joblib")
    (MODEL_DIR / f"{prefix}_feature_columns.json").write_text(
        json.dumps(FEATURE_COLUMNS, indent=2), encoding="utf-8"
    )
    config = {
        "endpoint": prefix,
        "description": description,
        "target_col": target_col,
        "selected_model": best_name,
        "feature_count": len(FEATURE_COLUMNS),
        "training_molecules": int(len(y_train)),
        "test_molecules": int(len(y_test)),
        "oof_metrics": best_cv,
        "test_metrics": test_metrics,
        "candidate_comparison": cv_results,
    }
    (MODEL_DIR / f"{prefix}_model_config.json").write_text(
        json.dumps(config, indent=2), encoding="utf-8"
    )
    return config


def main():
    ld50_cfg = train_and_evaluate_target(
        prefix="ld50",
        target_col="pLD50",
        description="Acute Oral Rat LD50 (-log10 mol/kg, TDC LD50_Zhu)",
    )
    noael_cfg = train_and_evaluate_target(
        prefix="noael",
        target_col="log10_NOAEL",
        description="Repeated-Dose Oral NOAEL (log10 mg/kg bw/day, EFSA OpenFoodTox + EPA ToxRefDB)",
    )
    report = {"ld50": ld50_cfg, "noael": noael_cfg}
    (REPORT_DIR / "dose_models_evaluation.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
