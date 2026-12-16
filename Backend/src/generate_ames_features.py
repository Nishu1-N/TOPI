"""Generate unified Ames feature matrix using chemistry.py."""

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chemistry import FEATURE_COLUMNS, extract_features, standardize_smiles  # noqa: E402

INPUT_FILE = ROOT / "data" / "ames_genotoxicity_final.csv"
OUTPUT_FILE = ROOT / "data" / "ames_feature_matrix.csv"
SUMMARY_FILE = ROOT / "reports" / "ames_feature_summary.txt"


def main():
    df = pd.read_csv(INPUT_FILE)
    feature_rows = []
    for smi in df["canonical_smiles"]:
        std = standardize_smiles(str(smi))
        feature_rows.append(extract_features(std.mol))

    features_df = pd.DataFrame(feature_rows, columns=FEATURE_COLUMNS)
    if features_df.isna().any().any():
        raise ValueError("Missing feature values detected in Ames feature matrix.")

    features_df["Activity"] = df["Activity"].astype(int).to_numpy()
    features_df["split"] = df["split"].astype(str).to_numpy()

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)
    features_df.to_csv(OUTPUT_FILE, index=False)

    summary = [
        "AMES FEATURE GENERATION SUMMARY",
        f"Input molecules: {len(df)}",
        f"Output rows: {len(features_df)}",
        f"Total feature columns excluding target/split: {len(FEATURE_COLUMNS)}",
        f"Train rows: {(features_df['split'] == 'train').sum()}",
        f"Test rows: {(features_df['split'] == 'test').sum()}",
        f"Negative samples: {(features_df['Activity'] == 0).sum()}",
        f"Positive samples: {(features_df['Activity'] == 1).sum()}",
    ]
    SUMMARY_FILE.write_text("\n".join(summary), encoding="utf-8")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
