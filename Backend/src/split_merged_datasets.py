"""Create stratified scaffold-separated 80/20 train/test splits for all 7 TOIP endpoints."""

import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from chemistry import compute_scaffold_group, standardize_smiles  # noqa: E402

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


def pick_balanced_scaffold_split(X: pd.DataFrame, y: pd.Series, groups: np.ndarray, n_splits: int = 5):
    """Select the StratifiedGroupKFold split closest to 20% test size and overall class prevalence."""
    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=RANDOM_STATE)
    target_rate = float(y.mean())
    splits = list(sgkf.split(X, y, groups))
    return min(
        splits,
        key=lambda sp: abs(len(sp[1]) / len(y) - 0.20) + 0.5 * abs(float(y.iloc[sp[1]].mean()) - target_rate),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoints", nargs="*", default=ENDPOINTS)
    args = parser.parse_args()
    selected = [ep for ep in ENDPOINTS if ep in set(args.endpoints)]

    summary_path = REPORT_DIR / "merged_scaffold_split_summary.csv"
    existing = {}
    if summary_path.exists():
        for row in pd.read_csv(summary_path).to_dict(orient="records"):
            existing[row["endpoint"]] = row

    for endpoint in selected:
        key = endpoint.lower().replace(" ", "_")
        feat_file = DATA_DIR / f"merged_{key}_features.csv"
        ready_file = DATA_DIR / f"merged_{key}_model_ready.csv"

        df = pd.read_csv(feat_file)
        ready_df = pd.read_csv(ready_file)

        if len(df) != len(ready_df):
            raise ValueError(f"Row count mismatch for {endpoint}")

        if not (df[endpoint].astype(int).to_numpy() == ready_df[endpoint].astype(int).to_numpy()).all():
            raise ValueError(f"Label alignment mismatch for {endpoint}")

        groups = []
        for smi in ready_df["canonical_smiles"]:
            std = standardize_smiles(str(smi))
            groups.append(compute_scaffold_group(std.mol, std.connectivity_smiles))
        groups_arr = np.asarray(groups)

        train_idx, test_idx = pick_balanced_scaffold_split(df, df[endpoint].astype(int), groups_arr)

        train_df = df.iloc[train_idx].reset_index(drop=True)
        test_df = df.iloc[test_idx].reset_index(drop=True)
        train_meta = ready_df.iloc[train_idx][["canonical_smiles", "connectivity_smiles"]].copy()
        train_meta["scaffold_group"] = groups_arr[train_idx]
        test_meta = ready_df.iloc[test_idx][["canonical_smiles", "connectivity_smiles"]].copy()
        test_meta["scaffold_group"] = groups_arr[test_idx]

        train_groups = set(groups_arr[train_idx])
        test_groups = set(groups_arr[test_idx])
        overlap = train_groups.intersection(test_groups)
        if overlap:
            raise RuntimeError(f"Scaffold leakage detected for {endpoint}: {len(overlap)}")

        train_df.to_csv(DATA_DIR / f"merged_{key}_train.csv", index=False)
        test_df.to_csv(DATA_DIR / f"merged_{key}_test.csv", index=False)
        train_meta.to_csv(DATA_DIR / f"merged_{key}_train_meta.csv", index=False)
        test_meta.to_csv(DATA_DIR / f"merged_{key}_test_meta.csv", index=False)

        existing[endpoint] = {
            "endpoint": endpoint,
            "total_molecules": len(df),
            "train_molecules": len(train_df),
            "test_molecules": len(test_df),
            "train_positive": int(train_df[endpoint].sum()),
            "train_negative": int((train_df[endpoint] == 0).sum()),
            "test_positive": int(test_df[endpoint].sum()),
            "test_negative": int((test_df[endpoint] == 0).sum()),
            "unique_scaffolds": int(len(set(groups_arr))),
            "scaffold_overlap": int(len(overlap)),
        }

        print(
            f"{endpoint:24s}: total={len(df)}, train={len(train_df)} (pos={int(train_df[endpoint].sum())}), "
            f"test={len(test_df)} (pos={int(test_df[endpoint].sum())}), overlap={len(overlap)}"
        )

    ordered_summary = [existing[ep] for ep in ENDPOINTS if ep in existing]
    pd.DataFrame(ordered_summary).to_csv(summary_path, index=False)
    print(f"\nSplit summary saved to: {summary_path}")


if __name__ == "__main__":
    main()
