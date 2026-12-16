
from collections import Counter
from pathlib import Path

import pandas as pd
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "dili_train.csv"


def get_scaffold(smiles, index):
    """Return Bemis-Murcko scaffold for a molecule."""
    mol = Chem.MolFromSmiles(str(smiles))

    if mol is None:
        return None

    scaffold = MurckoScaffold.GetScaffoldForMol(mol)

    # Give acyclic molecules separate groups
    if scaffold.GetNumAtoms() == 0:
        return f"ACYCLIC_{index}"

    return Chem.MolToSmiles(scaffold)


def main():
    if not DATA_PATH.exists():
        print(f"Dataset not found: {DATA_PATH}")
        return

    df = pd.read_csv(DATA_PATH)

    if "SMILES" not in df.columns:
        print("Error: 'SMILES' column not found.")
        print("Available columns:", list(df.columns))
        return

    scaffolds = []
    for index, smiles in enumerate(df["SMILES"]):
        scaffold = get_scaffold(smiles, index)

        if scaffold is not None:
            scaffolds.append(scaffold)

    counts = Counter(scaffolds)

    print("Total molecules:", len(df))
    print("Valid molecules:", len(scaffolds))
    print("Unique scaffold groups:", len(counts))

    print(
        "Largest scaffold group sizes:",
        [count for _, count in counts.most_common(15)]
    )

    print(
        "Groups with 1 molecule:",
        sum(1 for count in counts.values() if count == 1)
    )

    print(
        "Groups with 2-5 molecules:",
        sum(1 for count in counts.values() if 2 <= count <= 5)
    )

    print(
        "Groups with more than 5 molecules:",
        sum(1 for count in counts.values() if count > 5)
    )

    if not counts:
        print("No valid scaffold groups found.")
        return

    largest_scaffold, largest_count = counts.most_common(1)[0]

    print(
        "Largest group percentage:",
        round(largest_count / len(df) * 100, 2)
    )

    print("\nLargest scaffold key:")
    print(largest_scaffold)
    print("Molecule count:", largest_count)
    print(
        "Is acyclic placeholder:",
        largest_scaffold.startswith("ACYCLIC_")
    )


if __name__ == "__main__":
    main()
