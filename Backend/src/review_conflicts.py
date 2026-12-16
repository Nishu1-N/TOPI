
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "reports" / "duplicate_structures.csv"
OUTPUT = ROOT / "reports" / "conflict_record_details.csv"

df = pd.read_csv(INPUT)

targets = [
    "Hepatotoxicity",
    "Cardiotoxicity",
    "Nephrotoxicity",
    "Neurotoxicity",
]

targets = [c for c in targets if c in df.columns]

# Keep only structure groups with conflicting labels
conflict_keys = []

for smiles, group in df.groupby("canonical_smiles"):
    for target in targets:
        labels = group[target].dropna().unique()
        if len(labels) > 1:
            conflict_keys.append((smiles, target))

rows = []

for smiles, target in conflict_keys:
    group = df[df["canonical_smiles"] == smiles]

    for _, row in group.iterrows():
        rows.append({
            "canonical_smiles": smiles,
            "endpoint": target,
            "label": row[target],
            "CAS": row.get("CAS", None),
            "original_smiles": row.get("SMILES", None),
        })

details = pd.DataFrame(rows)
details.to_csv(OUTPUT, index=False)

print("Conflicting structure-endpoint pairs:", len(conflict_keys))
print("Records saved for review:", len(details))
print("Output:", OUTPUT)
print(details.head(20).to_string(index=False))
