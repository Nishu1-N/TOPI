"""Ames bacterial mutagenicity prediction using standardized features and calibrated model."""

from functools import lru_cache
from pathlib import Path
import json
import sys

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from check_ames_reliability import check_reliability  # noqa: E402
from chemistry import (  # noqa: E402
    StandardizedStructure,
    build_feature_matrix,
    extract_features,
    get_molecular_info,
    optimize_loaded_model_for_inference,
    standardize_smiles,
)

MODEL_PATH = ROOT / "models" / "ames_model.joblib"
FEATURE_PATH = ROOT / "models" / "ames_feature_columns.json"
CONFIG_PATH = ROOT / "reports" / "ames_final_model_config.json"


@lru_cache(maxsize=1)
def _load_ames_artifacts():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Ames model file not found: {MODEL_PATH}")
    if not FEATURE_PATH.exists():
        raise FileNotFoundError(f"Ames feature columns file not found: {FEATURE_PATH}")

    model = optimize_loaded_model_for_inference(joblib.load(MODEL_PATH))
    feature_columns = json.loads(FEATURE_PATH.read_text(encoding="utf-8"))
    threshold = 0.5
    model_type = type(model).__name__
    if CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        threshold = float(cfg.get("decision_threshold", 0.5))
        model_type = str(cfg.get("model_type", model_type))
    return model, feature_columns, threshold, model_type


def predict_ames(
    smiles: str,
    std: StandardizedStructure | None = None,
    feature_row: dict[str, float] | None = None,
) -> dict:
    if std is None:
        std = standardize_smiles(smiles)
    reliability = check_reliability(std.raw_smiles, std=std)
    mol_info = get_molecular_info(std.mol, feature_row)

    if not std.is_organic_small_molecule:
        return {
            "canonical_smiles": std.canonical_smiles,
            "raw_canonical_smiles": std.raw_canonical_smiles,
            "endpoint": "Ames bacterial mutagenicity",
            "ml_model_executed": False,
            "predicted_class": None,
            "prediction": "Not Evaluable (Out-of-Domain)",
            "positive_class_probability_percent": None,
            "score_valid": False,
            "score_is_calibrated": False,
            "decision_threshold_percent": None,
            "molecular_info": mol_info,
            "reliability": reliability,
        }

    model, feature_columns, threshold, model_type = _load_ames_artifacts()
    row = feature_row if feature_row is not None else extract_features(std.mol)
    X_new = build_feature_matrix(row, feature_columns)

    probabilities = model.predict_proba(X_new)[0]
    positive_index = list(model.classes_).index(1)
    positive_probability = float(probabilities[positive_index])
    predicted_class = int(positive_probability >= threshold)

    if predicted_class == 1:
        prediction_text = "Positive — Ames mutagenicity predicted"
    else:
        prediction_text = "Negative — Ames mutagenicity not predicted"

    return {
        "canonical_smiles": std.canonical_smiles,
        "raw_canonical_smiles": std.raw_canonical_smiles,
        "endpoint": "Ames bacterial mutagenicity",
        "model_type": model_type,
        "ml_model_executed": True,
        "predicted_class": predicted_class,
        "prediction": prediction_text,
        "positive_class_probability_percent": round(positive_probability * 100, 2),
        "score_valid": True,
        "score_is_calibrated": True,
        "decision_threshold_percent": round(threshold * 100, 1),
        "molecular_info": mol_info,
        "reliability": reliability,
    }


if __name__ == "__main__":
    if len(sys.argv) > 1:
        smiles = sys.argv[1]
    else:
        smiles = input("Enter molecule SMILES: ").strip()

    try:
        result = predict_ames(smiles)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except ValueError as error:
        print("Error:", error)
