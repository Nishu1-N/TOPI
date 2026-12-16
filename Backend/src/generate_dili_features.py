
import pandas as pd
import numpy as np

from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors

RDLogger.DisableLog("rdApp.*")

DESCRIPTORS = [
    ("MolWt", Descriptors.MolWt),
    ("MolLogP", Descriptors.MolLogP),
    ("TPSA", rdMolDescriptors.CalcTPSA),
    ("HBD", rdMolDescriptors.CalcNumHBD),
    ("HBA", rdMolDescriptors.CalcNumHBA),
    ("RotatableBonds", rdMolDescriptors.CalcNumRotatableBonds),
    ("RingCount", rdMolDescriptors.CalcNumRings),
    ("HeavyAtomCount", Descriptors.HeavyAtomCount),
    ("FractionCSP3", rdMolDescriptors.CalcFractionCSP3),
]

for split in ["train", "test"]:
    input_path = f"data/dili_{split}.csv"
    output_path = f"data/dili_{split}_features.csv"

    df = pd.read_csv(input_path)
    feature_rows = []

    for index, smiles in enumerate(df["SMILES"]):
        mol = Chem.MolFromSmiles(smiles)

        if mol is None:
            raise ValueError(
                f"Invalid SMILES in {split} dataset, row {index}"
            )

        fingerprint = AllChem.GetMorganFingerprintAsBitVect(
            mol, radius=2, nBits=2048
        )

        bits = np.zeros(2048, dtype=np.int8)
        DataStructs.ConvertToNumpyArray(fingerprint, bits)

        descriptor_values = [
            function(mol) for _, function in DESCRIPTORS
        ]

        feature_rows.append(list(bits) + descriptor_values)

    columns = (
        [f"Morgan_{i}" for i in range(2048)]
        + [name for name, _ in DESCRIPTORS]
    )

    features = pd.DataFrame(feature_rows, columns=columns)
    features["label"] = df["label"].to_numpy()
    features.to_csv(output_path, index=False)

    print(f"{split.upper()} features: {features.shape}")
    print(f"Saved: {output_path}")

print("Feature generation completed.")
