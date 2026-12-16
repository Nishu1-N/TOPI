
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "toip_step1_merged_dataset.csv"

df = pd.read_csv(INPUT)

print("\nDATASET SHAPE")
print(df.shape)

print("\nALL COLUMN NAMES")
for col in df.columns:
    print(repr(col))

print("\nFIRST FIVE ROWS")
print(df.head().to_string())

print("\nMISSING VALUES")
print(df.isna().sum().to_string())

print("\nENDPOINT LABEL COUNTS")
targets = [
    "Hepatotoxicity",
    "Cardiotoxicity",
    "Nephrotoxicity",
    "Neurotoxicity",
    "Genotoxicity",
    "Carcinogenicity",
]

for col in targets:
    if col in df.columns:
        print(f"\n{col}")
        print(df[col].value_counts(dropna=False).to_string())
