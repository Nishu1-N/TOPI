"""Evaluate all 7 calibrated TOIP endpoint models on independent held-out scaffold test sets."""

from pathlib import Path
import json
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"

ENDPOINTS = [
    "Carcinogenicity",
    "Cardiotoxicity",
    "Developmental toxicity",
    "Hepatotoxicity",
    "Nephrotoxicity",
    "Neurotoxicity",
    "Reproductive toxicity",
]


def main():
    results = []

    for endpoint in ENDPOINTS:
        key = endpoint.lower().replace(" ", "_")

        test_df = pd.read_csv(DATA_DIR / f"merged_{key}_test.csv")
        model = joblib.load(MODEL_DIR / f"{key}_model.joblib")
        feature_columns = json.loads((MODEL_DIR / f"{key}_feature_columns.json").read_text(encoding="utf-8"))
        config = json.loads((MODEL_DIR / f"{key}_model_config.json").read_text(encoding="utf-8"))
        threshold = float(config.get("decision_threshold", 0.5))

        X_test = test_df[feature_columns].to_numpy(dtype=np.float32)
        y_test = test_df[endpoint].to_numpy(dtype=int)

        probabilities = model.predict_proba(X_test)[:, 1]
        predictions = (probabilities >= threshold).astype(int)

        auc = roc_auc_score(y_test, probabilities)
        ap = average_precision_score(y_test, probabilities)
        brier = brier_score_loss(y_test, probabilities)
        bal_acc = balanced_accuracy_score(y_test, predictions)
        accuracy = accuracy_score(y_test, predictions)
        prec = precision_score(y_test, predictions, zero_division=0)
        rec = recall_score(y_test, predictions, zero_division=0)
        f1 = f1_score(y_test, predictions, zero_division=0)
        mcc = matthews_corrcoef(y_test, predictions)
        tn, fp, fn, tp = confusion_matrix(y_test, predictions, labels=[0, 1]).ravel()

        print("\n" + "=" * 65)
        print(f"Endpoint: {endpoint} | Model: {config['model_type']} | Threshold: {threshold}")
        print(f"Test molecules: {len(test_df)} (pos={int((y_test==1).sum())}, neg={int((y_test==0).sum())})")
        print(f"Accuracy={accuracy:.4f} | BalancedAcc={bal_acc:.4f} | Precision={prec:.4f} | Recall={rec:.4f} | F1={f1:.4f}")
        print(f"ROC-AUC={auc:.4f} | PR-AUC={ap:.4f} | MCC={mcc:.4f} | Brier={brier:.4f}")
        print(f"Confusion matrix [[TN, FP], [FN, TP]]: [[{tn}, {fp}], [{fn}, {tp}]]")
        print(classification_report(y_test, predictions, labels=[0, 1], target_names=["Negative", "Positive"], zero_division=0))

        results.append({
            "endpoint": endpoint,
            "model_type": config["base_estimator"],
            "threshold": threshold,
            "test_molecules": int(len(test_df)),
            "negative_count": int((y_test == 0).sum()),
            "positive_count": int((y_test == 1).sum()),
            "accuracy": round(float(accuracy), 4),
            "balanced_accuracy": round(float(bal_acc), 4),
            "precision": round(float(prec), 4),
            "recall": round(float(rec), 4),
            "f1": round(float(f1), 4),
            "roc_auc": round(float(auc), 4),
            "average_precision": round(float(ap), 4),
            "mcc": round(float(mcc), 4),
            "brier_score": round(float(brier), 4),
            "true_negative": int(tn),
            "false_positive": int(fp),
            "false_negative": int(fn),
            "true_positive": int(tp),
        })

    out_path = REPORT_DIR / "merged_test_evaluation.csv"
    pd.DataFrame(results).to_csv(out_path, index=False)
    print(f"\nHeld-out scaffold test evaluation saved to: {out_path}")


if __name__ == "__main__":
    main()
