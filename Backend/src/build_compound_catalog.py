import pandas as pd
from pathlib import Path

source = Path("reports/smiles_validation_results.csv")
output = Path("data/compound_catalog.csv")

df = pd.read_csv(source)

df = df[
    df["Name"].notna()
    & df["CAS"].notna()
    & df["canonical_smiles"].notna()
    & df["smiles_valid"].astype(str).str.lower().eq("true")
].copy()

catalog = pd.DataFrame({
    "source_id": df["ID"],
    "compound_name": df["Name"].astype(str).str.strip(),
    "cas_number": df["CAS"].astype(str).str.strip(),
    "smiles": df["SMILES"].astype(str).str.strip(),
    "canonical_smiles": df["canonical_smiles"].astype(str).str.strip(),
    "source_file": "smiles_validation_results.csv",
})

catalog = catalog[
    catalog["compound_name"].ne("")
    & catalog["smiles"].ne("")
    & catalog["canonical_smiles"].ne("")
]

catalog = catalog.drop_duplicates(
    subset=["canonical_smiles"]
).reset_index(drop=True)

catalog.to_csv(output, index=False)

print("Catalog created:", output)
print("Unique structures:", len(catalog))
print("Columns:", ", ".join(catalog.columns))
print(catalog[["compound_name", "cas_number"]].head(5).to_string(index=False))
