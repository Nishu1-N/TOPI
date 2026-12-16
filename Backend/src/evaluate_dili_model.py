
import json
from pathlib import Path

import joblib
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    roc_auc_score,
    average_precision_score,
    matthews_corrcoef,
)

# Load saved model and held-out test data
model = joblib.load("models/dili_random_forest.joblib")
test = pd.read_csv("data/dili_test_features.csv")

with open("models/dili_feature_columns.json", "r") as f:
    feature_columns = json.load(f)

X_test = test[feature_columns]
y_test = test["label"].astype(int)

# Predict labels and positive-class scores
y_pred = model.predict(X_test)
y_score = model.predict_proba(X_test)[:, 1]

# Calculate evaluation metrics
results = {
    "test_molecules": len(test),
    "accuracy": accuracy_score(y_test, y_pred),
    "balanced_accuracy": balanced_accuracy_score(y_test, y_pred),
    "roc_auc": roc_auc_score(y_test, y_score),
    "average_precision": average_precision_score(y_test, y_score),
    "matthews_correlation": matthews_corrcoef(y_test, y_pred),
}

print("DILI MODEL — HELD-OUT SCAFFOLD TEST RESULTS")
print("-" * 45)

for metric, value in results.items():
    if isinstance(value, float):
        print(f"{metric}: {value:.4f}")
    else:
        print(f"{metric}: {value}")

print("\nClassification report:")
print(classification_report(
    y_test,
    y_pred,
    labels=[0, 1],
    target_names=["DILI-negative", "DILI-positive"],
    zero_division=0,
))

print("Confusion matrix (rows=actual, columns=predicted):")
print(confusion_matrix(y_test, y_pred, labels=[0, 1]))

# Save evaluation results
Path("reports").mkdir(exist_ok=True)

with open("reports/dili_test_metrics.json", "w") as f:
    json.dump(results, f, indent=2)

print("\nMetrics saved: reports/dili_test_metrics.json")
