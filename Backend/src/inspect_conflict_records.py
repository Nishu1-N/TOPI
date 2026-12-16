
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "toip_step1_merged_dataset.csv"
CONFLICT_FILE = ROOT / "reports" / "duplicate_label_conflicts.csv"

ENDPOINT_COLUMNS = {
    "Hepatotoxicity",
    "Cardiotoxicity",
    "Nephrotoxicity",
    "Neurotoxicity",
    "Carcinogenicity",
    "Developmental toxicity",
    "Reproductive toxicity",
}


def main():
    if not DATA_FILE.exists():
        print(f"Dataset not found: {DATA_FILE}")
        return

    if not CONFLICT_FILE.exists():
        print(f"Conflict report not found: {CONFLICT_FILE}")
        return

    df = pd.read_csv(DATA_FILE)
    conflicts = pd.read_csv(CONFLICT_FILE)

    required = {"SMILES", "ID", "CAS", "Name"}
    missing = required - set(df.columns)

    if missing:
        print("Missing required columns:", sorted(missing))
        return

    # Rebuild the canonical SMILES mapping used by the conflict report.
    from rdkit import Chem

    def canonicalize(smiles):
        if pd.isna(smiles):
            return None
        mol = Chem.MolFromSmiles(str(smiles))
        if mol is None:
            return None
        return Chem.MolToSmiles(mol, canonical=True)

    df["canonical_smiles"] = df["SMILES"].apply(canonicalize)

    for _, conflict in conflicts.iterrows():
        endpoint = conflict["endpoint"]
        smiles = conflict["canonical_smiles"]

        if endpoint not in ENDPOINT_COLUMNS or endpoint not in df.columns:
            print(f"\nSkipping unsupported endpoint: {endpoint}")
            continue

        matched = df[
            (df["canonical_smiles"] == smiles)
            & df[endpoint].isin([0, 1, 0.0, 1.0])
        ]

        if matched[endpoint].nunique() < 2:
            continue

        print(f"\n{'=' * 70}")
        print("Endpoint:", endpoint)
        print("Canonical SMILES:", smiles)
        print(
            matched[
                ["ID", "CAS", "Name", "SMILES", endpoint]
            ].to_string(index=False)
        )

    print("\nInspection completed. Original dataset was not modified.")


if __name__ == "__main__":
    main()
