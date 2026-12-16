"""Prepare standardized, organic-domain, conflict-free Ames mutagenicity dataset and scaffold split."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from chemistry import compute_scaffold_group, standardize_smiles  # noqa: E402

INPUT = ROOT / "data" / "ames_genotoxicity_dataset.csv"
OUTPUT = ROOT / "data" / "ames_genotoxicity_final.csv"
REPORT = ROOT / "reports" / "ames_final_summary.txt"


def main():
    df = pd.read_csv(INPUT)
    rows = []
    invalid_count = 0
    non_organic_count = 0

    for _, r in df.iterrows():
        act = r.get("Activity")
        if pd.isna(act) or act not in (0, 1, 0.0, 1.0):
            continue
        try:
            std = standardize_smiles(str(r["SMILES"]))
        except ValueError:
            invalid_count += 1
            continue
        if not std.is_organic_small_molecule:
            non_organic_count += 1
            continue
        rows.append({
            "SMILES": str(r["SMILES"]),
            "CAS": str(r.get("CAS", "")),
            "Activity": int(act),
            "Endpoint": "Ames mutagenicity",
            "canonical_smiles": std.canonical_smiles,
            "connectivity_smiles": std.connectivity_smiles,
            "scaffold_group": compute_scaffold_group(std.mol, std.connectivity_smiles),
        })

    clean_df = pd.DataFrame(rows)
    label_counts = clean_df.groupby("connectivity_smiles")["Activity"].nunique()
    conflicting = set(label_counts[label_counts > 1].index)

    final_df = (
        clean_df[~clean_df["connectivity_smiles"].isin(conflicting)]
        .drop_duplicates(subset=["connectivity_smiles"], keep="first")
        .reset_index(drop=True)
    )

    # Assign deterministic 80/20 scaffold split (fold closest to 20% test)
    sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    y = final_df["Activity"]
    groups = final_df["scaffold_group"].to_numpy()
    target_rate = float(y.mean())
    _, test_idx = min(
        sgkf.split(final_df, y, groups),
        key=lambda sp: abs(len(sp[1]) / len(y) - 0.20) + 0.5 * abs(float(y.iloc[sp[1]].mean()) - target_rate),
    )
    split_labels = np.array(["train"] * len(final_df), dtype=object)
    split_labels[test_idx] = "test"
    final_df["split"] = split_labels

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    final_df.to_csv(OUTPUT, index=False)

    summary = (
        f"Final records: {len(final_df)}\n"
        f"Invalid SMILES excluded: {invalid_count}\n"
        f"Non-organic/metal excluded: {non_organic_count}\n"
        f"Conflicting parent structures excluded: {len(conflicting)}\n"
        f"Unique structures: {final_df['connectivity_smiles'].nunique()}\n"
        f"Ames-negative (0): {(final_df['Activity'] == 0).sum()}\n"
        f"Ames-positive (1): {(final_df['Activity'] == 1).sum()}\n"
        f"Train split: {(final_df['split'] == 'train').sum()}\n"
        f"Test split: {(final_df['split'] == 'test').sum()}\n"
    )
    REPORT.write_text(summary, encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    main()
