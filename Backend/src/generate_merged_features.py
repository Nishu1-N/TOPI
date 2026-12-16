"""Generate identical molecular feature matrices for all 7 TOIP endpoints using chemistry.py."""

import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from rdkit import DataStructs
from rdkit.Chem import MACCSkeys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from chemistry import (  # noqa: E402
    DESCRIPTOR_FUNCTIONS,
    FEATURE_COLUMNS,
    MACCS_N_BITS,
    MORGAN_N_BITS,
    _MORGAN_GENERATOR,
    standardize_smiles,
)

DATA_DIR = ROOT / "data"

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
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoints", nargs="*", default=ENDPOINTS)
    args = parser.parse_args()
    selected = [ep for ep in ENDPOINTS if ep in set(args.endpoints)]

    n_cols = len(FEATURE_COLUMNS)
    morgan_buf = np.zeros(MORGAN_N_BITS, dtype=np.int8)
    maccs_buf = np.zeros(MACCS_N_BITS, dtype=np.int8)

    for endpoint in selected:
        endpoint_key = endpoint.lower().replace(" ", "_")
        input_file = DATA_DIR / f"merged_{endpoint_key}_model_ready.csv"
        output_file = DATA_DIR / f"merged_{endpoint_key}_features.csv"

        if not input_file.exists():
            raise FileNotFoundError(f"Input file not found: {input_file}")

        df = pd.read_csv(input_file)
        if df.empty or "canonical_smiles" not in df.columns or endpoint not in df.columns:
            raise ValueError(f"Unexpected format in {input_file.name}")

        n_rows = len(df)
        print(f"\nProcessing features: {endpoint} ({n_rows} molecules)", flush=True)
        mat = np.zeros((n_rows, n_cols), dtype=np.float32)

        for idx, smi in enumerate(df["canonical_smiles"]):
            std = standardize_smiles(str(smi))
            fp = _MORGAN_GENERATOR.GetFingerprint(std.mol)
            DataStructs.ConvertToNumpyArray(fp, morgan_buf)
            maccs = MACCSkeys.GenMACCSKeys(std.mol)
            DataStructs.ConvertToNumpyArray(maccs, maccs_buf)

            mat[idx, :MORGAN_N_BITS] = morgan_buf
            mat[idx, MORGAN_N_BITS : MORGAN_N_BITS + MACCS_N_BITS] = maccs_buf
            offset = MORGAN_N_BITS + MACCS_N_BITS
            for j, (_, fn) in enumerate(DESCRIPTOR_FUNCTIONS):
                mat[idx, offset + j] = float(fn(std.mol))

            if (idx + 1) % 2000 == 0:
                print(f"  Processed {idx + 1}/{n_rows}", flush=True)

        if np.isnan(mat).any():
            raise ValueError(f"NaN features produced for {endpoint}")

        feature_df = pd.DataFrame(mat, columns=FEATURE_COLUMNS)
        # Keep binary bit columns as compact ints so CSV size stays lean
        bit_cols = FEATURE_COLUMNS[: MORGAN_N_BITS + MACCS_N_BITS]
        feature_df[bit_cols] = feature_df[bit_cols].astype(np.int8)
        target_series = pd.Series(df[endpoint].astype(int).to_numpy(), name=endpoint)
        feature_df = pd.concat([feature_df, target_series], axis=1)
        feature_df.to_csv(output_file, index=False)
        print(f"  Saved {output_file.name}: shape={feature_df.shape}", flush=True)

    print("\nAll 7 TOIP endpoint feature matrices generated successfully.")


if __name__ == "__main__":
    main()
