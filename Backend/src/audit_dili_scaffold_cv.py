
import pandas as pd
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold
from sklearn.model_selection import StratifiedGroupKFold

features = pd.read_csv("data/dili_train_features.csv")
molecules = pd.read_csv("data/dili_train.csv")

if len(features) != len(molecules):
    raise ValueError("Feature and molecule row counts differ.")

if not features["label"].equals(molecules["label"]):
    raise ValueError("Feature and molecule labels/order differ.")

y = features["label"].astype(int)

groups = []

for index, smiles in enumerate(molecules["SMILES"]):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES at row {index}")

    scaffold = MurckoScaffold.GetScaffoldForMol(mol)

    if scaffold is None or scaffold.GetNumAtoms() == 0:
        group = f"ACYCLIC_{index}"
    else:
        group = Chem.MolToSmiles(scaffold, canonical=True)

    groups.append(group)

cv = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42,
)

print("DILI SCAFFOLD CV AUDIT")
print("----------------------")
print("Molecules:", len(molecules))
print("Unique groups:", len(set(groups)))

for fold, (train_idx, val_idx) in enumerate(
    cv.split(features.drop(columns=["label"]), y, groups),
    start=1,
):
    train_groups = {groups[i] for i in train_idx}
    val_groups = {groups[i] for i in val_idx}
    overlap = train_groups.intersection(val_groups)

    train_labels = y.iloc[train_idx]
    val_labels = y.iloc[val_idx]

    print(f"\nFold {fold}")
    print("Train molecules:", len(train_idx))
    print("Validation molecules:", len(val_idx))
    print("Train positives:", int(train_labels.sum()))
    print("Train negatives:", int((train_labels == 0).sum()))
    print("Validation positives:", int(val_labels.sum()))
    print("Validation negatives:", int((val_labels == 0).sum()))
    print("Shared scaffold groups:", len(overlap))
    print("PASS: no shared groups" if not overlap else "FAIL: group leakage")

print("\nAudit completed.")
