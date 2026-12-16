
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

ENDPOINTS = [
    "Carcinogenicity",
    "Cardiotoxicity",
    "Developmental toxicity",
    "Hepatotoxicity",
    "Nephrotoxicity",
    "Neurotoxicity",
    "Reproductive toxicity",
]

print("Endpoint | Rows | Unique structures | Remaining conflicts")
total_conflicts = 0

for endpoint in ENDPOINTS:
    filename = f"merged_{endpoint.lower().replace(' ', '_')}_model_ready.csv"
    filepath = DATA_DIR / filename

    df = pd.read_csv(filepath)

    conflicts = (
        df.groupby("canonical_smiles")[endpoint]
        .nunique()
        .gt(1)
        .sum()
    )

    total_conflicts += int(conflicts)

    print(
        f"{endpoint} | {len(df)} | "
        f"{df['canonical_smiles'].nunique()} | {conflicts}"
    )

print(f"\nTotal remaining conflicts: {total_conflicts}")
