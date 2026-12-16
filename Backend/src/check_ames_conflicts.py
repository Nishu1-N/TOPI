
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "data" / "ames_genotoxicity_validated.csv"
REPORT = ROOT / "reports" / "ames_label_conflicts.csv"

df = pd.read_csv(INPUT)

# Find structures with more than one distinct Activity label
label_counts = df.groupby("canonical_smiles")["Activity"].nunique()
conflicting_smiles = label_counts[label_counts > 1].index

conflicts = df[df["canonical_smiles"].isin(conflicting_smiles)].copy()

REPORT.parent.mkdir(parents=True, exist_ok=True)
conflicts.to_csv(REPORT, index=False)

print("Total records:", len(df))
print("Unique structures:", df["canonical_smiles"].nunique())
print("Duplicate rows beyond first occurrence:",
      df["canonical_smiles"].duplicated().sum())
print("Structures with conflicting labels:", len(conflicting_smiles))
print("Rows requiring label review:", len(conflicts))
print("Report saved to:", REPORT)

if conflicts.empty:
    print("\nNo conflicting labels found.")
else:
    print("\nConflicting records:")
    print(
        conflicts[
            ["SMILES", "CAS", "Activity", "canonical_smiles"]
        ].to_string(index=False)
    )
