
import pandas as pd
from pathlib import Path

# Project root directory
ROOT = Path(__file__).resolve().parent.parent

# Validated dataset path
FILE = ROOT / "data" / "ames_genotoxicity_validated.csv"

# Load dataset FIRST
df = pd.read_csv(FILE)

print("Dataset shape:", df.shape)

print("\nColumns:")
print(df.columns.tolist())

print("\nFirst 5 records:")
print(df.head().to_string())

print("\nMissing values:")
print(df.isna().sum())

# Ames label distribution
print("\nAmes Activity Distribution:")
print(df["Activity"].value_counts(dropna=False).sort_index())

print("\nActivity percentages:")
print(
    (df["Activity"].value_counts(normalize=True, dropna=False) * 100)
    .sort_index()
    .round(2)
)

# Structure checks
print("\nUnique canonical structures:",
      df["canonical_smiles"].nunique())

print("\nDuplicate canonical structure rows:",
      df["canonical_smiles"].duplicated(keep=False).sum())

print("\nEndpoint distribution:")
print(df["Endpoint"].value_counts(dropna=False))
