
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

INPUT = ROOT / "smiles_cas_N6512.smi"
OUTPUT = ROOT / "data" / "ames_genotoxicity_dataset.csv"
SUMMARY = ROOT / "reports" / "ames_dataset_summary.txt"

# Read the benchmark: SMILES, CAS identifier, Activity
ames = pd.read_csv(
    INPUT,
    sep=r"\s+",
    header=None,
    names=["SMILES", "CAS", "Activity"],
    engine="python",
)

# Basic validation
ames["SMILES"] = ames["SMILES"].astype("string").str.strip()
ames["CAS"] = ames["CAS"].astype("string").str.strip()
ames["Activity"] = pd.to_numeric(
    ames["Activity"], errors="coerce"
)

ames = ames.dropna(subset=["SMILES", "CAS", "Activity"])
ames = ames[ames["Activity"].isin([0, 1])].copy()
ames["Activity"] = ames["Activity"].astype(int)

# Remove exact duplicate records only
ames = ames.drop_duplicates(
    subset=["SMILES", "CAS", "Activity"]
).reset_index(drop=True)

ames["Endpoint"] = "Ames mutagenicity"

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
SUMMARY.parent.mkdir(parents=True, exist_ok=True)

ames.to_csv(OUTPUT, index=False)

counts = ames["Activity"].value_counts().to_dict()

report = (
    f"Rows saved: {len(ames)}\n"
    f"Unique CAS identifiers: {ames['CAS'].nunique()}\n"
    f"Negative labels (0): {counts.get(0, 0)}\n"
    f"Positive labels (1): {counts.get(1, 0)}\n"
    f"Output: {OUTPUT}\n"
)

SUMMARY.write_text(report, encoding="utf-8")

print(report)
