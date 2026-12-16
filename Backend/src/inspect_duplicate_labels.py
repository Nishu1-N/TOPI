
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "reports" / "duplicate_structures.csv"
OUTPUT_FILE = ROOT / "reports" / "duplicate_label_conflicts.csv"

df = pd.read_csv(INPUT_FILE)

# The four organ endpoints currently in your dataset
targets = [
    "Hepatotoxicity",
    "Cardiotoxicity",
    "Nephrotoxicity",
    "Neurotoxicity",
]

# Add any target columns that actually exist in this file
targets = [col for col in targets if col in df.columns]

if not targets:
    raise ValueError("None of the expected endpoint columns were found.")

results = []

for smiles, group in df.groupby("canonical_smiles"):
    for target in targets:
        # Ignore missing labels when checking disagreement
        labels = group[target].dropna().unique()

        if len(labels) > 1:
            results.append({
                "canonical_smiles": smiles,
                "endpoint": target,
                "records_in_group": len(group),
                "conflicting_labels": str(sorted(labels.tolist())),
            })

conflicts = pd.DataFrame(
    results,
    columns=[
        "canonical_smiles",
        "endpoint",
        "records_in_group",
        "conflicting_labels",
    ],
)

conflicts.to_csv(OUTPUT_FILE, index=False)

print("Duplicate groups checked:", df["canonical_smiles"].nunique())
print("Conflicting structure-endpoint pairs:", len(conflicts))
print("Conflict report saved to:", OUTPUT_FILE)

if conflicts.empty:
    print("No conflicting labels found for the checked endpoints.")
else:
    print(conflicts.to_string(index=False))
