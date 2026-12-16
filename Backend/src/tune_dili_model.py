
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GridSearchCV, StratifiedKFold

train = pd.read_csv("data/dili_train_features.csv")

X = train.drop(columns=["label"])
y = train["label"].astype(int)

model = RandomForestClassifier(
    n_estimators=400,
    max_features="sqrt",
    random_state=42,
    n_jobs=-1,
)

param_grid = {
    "max_depth": [None, 15, 25],
    "min_samples_leaf": [1, 2, 4],
    "class_weight": [None, "balanced"],
}

cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42,
)

search = GridSearchCV(
    estimator=model,
    param_grid=param_grid,
    scoring="roc_auc",
    cv=cv,
    n_jobs=1,
    refit=True,
    verbose=1,
)

search.fit(X, y)

print("\nBest parameters:")
print(search.best_params_)

print("\nBest mean CV ROC-AUC:")
print(round(search.best_score_, 4))

print("\nBest configuration CV standard deviation:")
best_index = search.best_index_
print(round(search.cv_results_["std_test_score"][best_index], 4))

print("\nTop 5 configurations:")
results = pd.DataFrame(search.cv_results_)
print(
    results[
        [
            "mean_test_score",
            "std_test_score",
            "param_max_depth",
            "param_min_samples_leaf",
            "param_class_weight",
        ]
    ]
    .sort_values("mean_test_score", ascending=False)
    .head(5)
    .to_string(index=False)
)
