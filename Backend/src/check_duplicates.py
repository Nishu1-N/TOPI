
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT_FILE = ROOT / "reports" / "smiles_validation_results.csv"
OUTPUT_FILE = ROOT / "reports" / "duplicate_structures.csv"

df = pd.read_csv(INPUT_FILE)

# Only inspect rows with valid canonical SMILES
valid = df[df["canonical_smiles"].notna()].copy()

# Keep all rows belonging to duplicated structures
duplicates = valid[
    valid.duplicated(subset="canonical_smiles", keep=False)
].sort_values("canonical_smiles")

duplicates.to_csv(OUTPUT_FILE, index=False)

print("Valid structure rows:", len(valid))
print("Unique structures:", valid["canonical_smiles"].nunique())
print("Rows belonging to duplicate groups:", len(duplicates))
print("Duplicate report saved to:", OUTPUT_FILE)

if not duplicates.empty:
    print("\nDuplicate structure groups:")
    print(
        duplicates.groupby("canonical_smiles").size()
        .sort_values(ascending=False)
        .head(10)
    )
else:
    print("No duplicate canonical structures found.")
