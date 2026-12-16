
import pandas as pd
from pathlib import Path
from rdkit import Chem

# Locate the merged dataset in the project root
ROOT = Path(__file__).resolve().parent.parent
INPUT_FILE = ROOT / "toip_step1_merged_dataset.csv"
REPORT_DIR = ROOT / "reports"
REPORT_DIR.mkdir(exist_ok=True)

df = pd.read_csv(INPUT_FILE)

print("Dataset shape:", df.shape)
print("Available columns:")
print(df.columns.tolist())

# Find the SMILES column
smiles_col = next(
    (col for col in df.columns if col.lower() == "smiles"),
    None
)

if smiles_col is None:
    raise ValueError("SMILES column not found in the CSV.")

# Validate each SMILES with RDKit
def validate_smiles(value):
    if pd.isna(value) or not str(value).strip():
        return False

    mol = Chem.MolFromSmiles(str(value))
    return mol is not None

df["smiles_valid"] = df[smiles_col].apply(validate_smiles)

# Generate canonical SMILES for valid molecules
def canonicalize(value):
    if pd.isna(value) or not str(value).strip():
        return None

    mol = Chem.MolFromSmiles(str(value))
    if mol is None:
        return None

    return Chem.MolToSmiles(mol, canonical=True)

df["canonical_smiles"] = df[smiles_col].apply(canonicalize)

# Summarize validation
total = len(df)
valid_count = int(df["smiles_valid"].sum())
invalid_count = total - valid_count
unique_valid = df.loc[
    df["smiles_valid"], "canonical_smiles"
].nunique()

print("\n--- SMILES Validation Report ---")
print("Total rows:", total)
print("Valid SMILES:", valid_count)
print("Missing or invalid SMILES:", invalid_count)
print("Unique valid canonical structures:", unique_valid)

# Save all rows; do not discard data yet
output_file = REPORT_DIR / "smiles_validation_results.csv"
df.to_csv(output_file, index=False)

# Save a short text summary
summary_file = REPORT_DIR / "smiles_validation_summary.txt"
with open(summary_file, "w", encoding="utf-8") as f:
    f.write(f"Total rows: {total}\n")
    f.write(f"Valid SMILES: {valid_count}\n")
    f.write(f"Missing or invalid SMILES: {invalid_count}\n")
    f.write(f"Unique valid canonical structures: {unique_valid}\n")

print("\nSaved results to:", output_file)
print("Saved summary to:", summary_file)
