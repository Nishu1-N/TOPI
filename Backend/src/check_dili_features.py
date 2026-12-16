
import numpy as np
import pandas as pd

for split in ["train", "test"]:
    path = f"data/dili_{split}_features.csv"
    df = pd.read_csv(path)

    X = df.drop(columns=["label"])
    y = df["label"]

    print(f"\n{split.upper()} DATA")
    print("-" * 35)
    print("Shape:", df.shape)
    print("Missing feature values:", int(X.isna().sum().sum()))
    print(
        "Infinite feature values:",
        int(np.isinf(X.to_numpy(dtype=float)).sum())
    )
    print("Class counts:", y.value_counts().sort_index().to_dict())
    print("Positive class proportion:", round(float(y.mean()), 4))
    print("Duplicate feature rows:", int(X.duplicated().sum()))
