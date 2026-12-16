"""Assess Ames model applicability domain via organic scope and Tanimoto similarity."""

from functools import lru_cache
from pathlib import Path
import json
import sys

import pandas as pd
from rdkit import DataStructs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chemistry import (  # noqa: E402
    StandardizedStructure,
    get_morgan_fingerprint,
    load_domain_fingerprints_cached,
    standardize_smiles,
)

DATA_FILE = ROOT / "data" / "ames_genotoxicity_final.csv"


@lru_cache(maxsize=1)
def _load_ames_training_domain():
    """Load canonical SMILES and Morgan fingerprints from the Ames training split only."""
    def _build():
        fps = []
        canonical_set = set()
        if not DATA_FILE.exists():
            return canonical_set, fps

        df = pd.read_csv(DATA_FILE)
        if "split" in df.columns:
            df = df[df["split"] == "train"]

        for smi in df["canonical_smiles"].dropna():
            try:
                std = standardize_smiles(str(smi))
            except ValueError:
                continue
            if std.canonical_smiles not in canonical_set:
                canonical_set.add(std.canonical_smiles)
                fps.append(get_morgan_fingerprint(std.mol))
        return canonical_set, fps

    return load_domain_fingerprints_cached("ames_domain", [DATA_FILE], _build)


def check_reliability(smiles: str, std: StandardizedStructure | None = None) -> dict:
    if std is None:
        std = standardize_smiles(smiles)
    canonical_set, training_fps = _load_ames_training_domain()

    if not std.is_organic_small_molecule:
        return {
            "canonical_smiles": std.canonical_smiles,
            "in_training_dataset": False,
            "is_organic_small_molecule": False,
            "is_evaluable": False,
            "is_uncertain": True,
            "closest_training_similarity": 0.0,
            "mean_top_5_similarity": 0.0,
            "domain_status": "Out-of-Domain",
            "reliability_assessment": "Outside organic small-molecule QSAR domain",
            "warning": (
                "Inorganic, elemental, metal-containing, or minimal-atom species fall outside "
                "the organic small-molecule Ames training domain and cannot be reliably evaluated."
            ),
        }

    if not training_fps:
        return {
            "canonical_smiles": std.canonical_smiles,
            "in_training_dataset": False,
            "is_organic_small_molecule": True,
            "is_evaluable": True,
            "is_uncertain": True,
            "closest_training_similarity": None,
            "mean_top_5_similarity": None,
            "domain_status": "Out-of-Domain",
            "reliability_assessment": "Training domain reference unavailable",
            "warning": "Training fingerprints unavailable; interpret cautiously.",
        }

    in_training = std.canonical_smiles in canonical_set
    query_fp = get_morgan_fingerprint(std.mol)
    similarities = DataStructs.BulkTanimotoSimilarity(query_fp, training_fps)
    max_similarity = max(similarities) if similarities else 0.0
    top5 = sorted(similarities, reverse=True)[:5]
    mean_top5 = sum(top5) / len(top5) if top5 else 0.0

    if in_training or max_similarity >= 0.70:
        domain_status = "In-Domain"
        is_uncertain = False
        assessment = "Higher structural similarity to Ames training data"
        warning = (
            "Similarity supports applicability domain membership, not guaranteed clinical or experimental accuracy."
        )
    elif max_similarity >= 0.40:
        domain_status = "Boundary of Applicability Domain"
        is_uncertain = True
        assessment = "Moderate structural similarity to Ames training data"
        warning = (
            "Moderate structural similarity to training molecules; interpret prediction cautiously."
        )
    else:
        domain_status = "Out-of-Domain"
        is_uncertain = True
        assessment = "Low structural similarity to Ames training data"
        warning = (
            "Prediction generated outside the structural similarity domain of the Ames training set; "
            "reliability is limited."
        )

    return {
        "canonical_smiles": std.canonical_smiles,
        "in_training_dataset": in_training,
        "is_organic_small_molecule": True,
        "is_evaluable": True,
        "is_uncertain": is_uncertain,
        "closest_training_similarity": round(float(max_similarity), 4),
        "mean_top_5_similarity": round(float(mean_top5), 4),
        "domain_status": domain_status,
        "reliability_assessment": assessment,
        "warning": warning,
    }


if __name__ == "__main__":
    smiles = input("Enter molecule SMILES: ").strip()
    try:
        print(json.dumps(check_reliability(smiles), indent=2))
    except ValueError as error:
        print("Error:", error)
