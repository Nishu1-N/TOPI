
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

train = pd.read_csv("data/dili_train_features.csv")

X_train = train.drop(columns=["label"])
y_train = train["label"].astype(int)

model = RandomForestClassifier(
    n_estimators=400,
    max_features="sqrt",
    max_depth=None,
    min_samples_leaf=2,
    class_weight="balanced",
    random_state=42,
    n_jobs=-1,
)

model.fit(X_train, y_train)

Path("models").mkdir(exist_ok=True)

joblib.dump(model, "models/dili_random_forest.joblib")

with open("models/dili_feature_columns.json", "w") as f:
    json.dump(list(X_train.columns), f, indent=2)

metadata = {
    "endpoint": "Drug-induced liver injury (DILI)",
    "model": "RandomForestClassifier",
    "n_estimators": 400,
    "max_features": "sqrt",
    "max_depth": None,
    "min_samples_leaf": 2,
    "class_weight": "balanced",
    "training_rows": len(X_train),
    "feature_count": X_train.shape[1],
    "positive_label": 1,
    "negative_label": 0,
    "test_evaluated": False,
    "selection_method": "5-fold stratified CV on training set",
    "cv_mean_roc_auc": 0.687642,
    "cv_std_roc_auc": 0.015183,
}

with open("models/dili_model_metadata.json", "w") as f:
    json.dump(metadata, f, indent=2)

print("Tuned DILI model trained and saved.")
print("Training molecules:", len(X_train))
print("Feature count:", X_train.shape[1])
print("Model: models/dili_random_forest.joblib")
print("Test set used for training: No")
