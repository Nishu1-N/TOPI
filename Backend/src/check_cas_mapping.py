
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "reports" / "smiles_validation_results.csv"
OUTPUT = ROOT / "reports" / "cas_smiles_mapping_issues.csv"

df = pd.read_csv(INPUT)

# Identify the relevant columns
smiles_col = next(
    (c for c in df.columns if c.lower() == "smiles"), None
)
cas_col = next(
    (c for c in df.columns if c.lower() == "cas"), None
)

if smiles_col is None or cas_col is None:
    raise ValueError(
        f"Could not identify SMILES and CAS columns. "
        f"Available columns: {df.columns.tolist()}"
    )

df = df.dropna(subset=[cas_col, "canonical_smiles"]).copy()

# One CAS number should not map to multiple structures without review
cas_counts = df.groupby(cas_col)["canonical_smiles"].nunique()
bad_cas = cas_counts[cas_counts > 1].index

# One canonical structure linked to multiple CAS numbers also needs review
structure_counts = df.groupby("canonical_smiles")[cas_col].nunique()
bad_structures = structure_counts[structure_counts > 1].index

issues = df[
    df[cas_col].isin(bad_cas)
    | df["canonical_smiles"].isin(bad_structures)
].copy()

issues.to_csv(OUTPUT, index=False)

print("CAS numbers linked to multiple structures:", len(bad_cas))
print("Structures linked to multiple CAS numbers:", len(bad_structures))
print("Records needing review:", len(issues))
print("Saved:", OUTPUT)

if not issues.empty:
    print(issues[[cas_col, smiles_col, "canonical_smiles"]]
          .drop_duplicates()
          .head(30)
          .to_string(index=False))
