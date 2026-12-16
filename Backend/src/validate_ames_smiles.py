
import pandas as pd
from pathlib import Path
from rdkit import Chem

ROOT = Path(__file__).resolve().parent.parent

INPUT = ROOT / "data" / "ames_genotoxicity_dataset.csv"
OUTPUT = ROOT / "data" / "ames_genotoxicity_validated.csv"
REPORT = ROOT / "reports" / "ames_smiles_validation.txt"

df = pd.read_csv(INPUT)

valid_flags = []
canonical_smiles = []

for smiles in df["SMILES"]:
    mol = Chem.MolFromSmiles(str(smiles))

    if mol is None:
        valid_flags.append(False)
        canonical_smiles.append(None)
    else:
        valid_flags.append(True)
        canonical_smiles.append(Chem.MolToSmiles(mol))

df["smiles_valid"] = valid_flags
df["canonical_smiles"] = canonical_smiles

valid_df = df[df["smiles_valid"]].copy()
valid_df.to_csv(OUTPUT, index=False)

report = (
    f"Total records: {len(df)}\n"
    f"Valid SMILES: {df['smiles_valid'].sum()}\n"
    f"Invalid SMILES: {(~df['smiles_valid']).sum()}\n"
    f"Unique valid structures: "
    f"{valid_df['canonical_smiles'].nunique()}\n"
    f"Validated dataset: {OUTPUT}\n"
)

REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text(report, encoding="utf-8")

print(report)
