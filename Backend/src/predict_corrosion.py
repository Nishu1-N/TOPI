"""Dedicated Skin Corrosion (GHS) prediction module using standardized features and applicability domain."""

from functools import lru_cache
from pathlib import Path
import json
import sys

import joblib
import numpy as np
import pandas as pd
from rdkit import DataStructs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chemistry import (  # noqa: E402
    StandardizedStructure,
    build_feature_matrix,
    extract_features,
    get_molecular_info,
    get_morgan_fingerprint,
    load_domain_fingerprints_cached,
    optimize_loaded_model_for_inference,
    standardize_smiles,
)

MODEL_PATH = ROOT / "models" / "skin_corrosion_model.joblib"
FEATURE_PATH = ROOT / "models" / "skin_corrosion_feature_columns.json"
CONFIG_PATH = ROOT / "reports" / "skin_corrosion_model_config.json"
TRAIN_META_PATH = ROOT / "data" / "skin_corrosion_train_meta.csv"


@lru_cache(maxsize=1)
def _load_corrosion_artifacts():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Skin corrosion model file not found: {MODEL_PATH}")
    if not FEATURE_PATH.exists():
        raise FileNotFoundError(f"Skin corrosion feature columns file not found: {FEATURE_PATH}")

    model = optimize_loaded_model_for_inference(joblib.load(MODEL_PATH))
    feature_columns = json.loads(FEATURE_PATH.read_text(encoding="utf-8"))
    threshold = 0.5
    model_type = type(model).__name__
    base_estimator = model_type
    if CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        threshold = float(cfg.get("decision_threshold", 0.5))
        model_type = str(cfg.get("model_type", model_type))
        base_estimator = str(cfg.get("base_estimator", base_estimator))
    return model, feature_columns, threshold, model_type, base_estimator


@lru_cache(maxsize=1)
def _load_corrosion_domain():
    def _build():
        fps = []
        canonical_set = set()
        if not TRAIN_META_PATH.exists():
            return canonical_set, fps
        df = pd.read_csv(TRAIN_META_PATH, usecols=["canonical_smiles"], dtype=str).dropna()
        for smi in df["canonical_smiles"]:
            try:
                std = standardize_smiles(smi)
            except ValueError:
                continue
            if std.is_organic_small_molecule and std.canonical_smiles not in canonical_set:
                canonical_set.add(std.canonical_smiles)
                fps.append(get_morgan_fingerprint(std.mol))
        return canonical_set, fps

    return load_domain_fingerprints_cached("corrosion_domain", [TRAIN_META_PATH], _build)


def check_corrosion_domain(smiles: str, std: StandardizedStructure | None = None) -> dict:
    if std is None:
        std = standardize_smiles(smiles)
    canonical_set, training_fps = _load_corrosion_domain()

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
            "warning": (
                "The regulatory GHS Skin Corrosion training dataset contains only organic chemicals "
                "(0 inorganic compounds). Non-organic or minimal-atom species cannot be reliably evaluated "
                "by this organic QSAR model."
            ),
        }

    in_training = std.canonical_smiles in canonical_set
    query_fp = get_morgan_fingerprint(std.mol)
    similarities = DataStructs.BulkTanimotoSimilarity(query_fp, training_fps) if training_fps else []
    max_sim = max(similarities) if similarities else 0.0
    top5 = sorted(similarities, reverse=True)[:5]
    mean_top5 = sum(top5) / len(top5) if top5 else 0.0

    if in_training or max_sim >= 0.70:
        domain_status = "In-Domain"
        is_uncertain = False
        warning = None
    elif max_sim >= 0.40:
        domain_status = "Boundary of Applicability Domain"
        is_uncertain = True
        warning = "Moderate structural similarity to skin corrosion training chemicals; interpret cautiously."
    else:
        domain_status = "Out-of-Domain"
        is_uncertain = True
        warning = (
            "Low structural similarity to the skin corrosion training set (< 40% Tanimoto). "
            "Prediction is an experimental extrapolation."
        )

    return {
        "canonical_smiles": std.canonical_smiles,
        "in_training_dataset": in_training,
        "is_organic_small_molecule": True,
        "is_evaluable": True,
        "is_uncertain": is_uncertain,
        "closest_training_similarity": round(float(max_sim), 4),
        "mean_top_5_similarity": round(float(mean_top5), 4),
        "domain_status": domain_status,
        "warning": warning,
    }


def predict_corrosion(
    smiles: str,
    std: StandardizedStructure | None = None,
    feature_row: dict[str, float] | None = None,
) -> dict:
    if std is None:
        std = standardize_smiles(smiles)
    domain = check_corrosion_domain(std.raw_smiles, std=std)
    mol_info = get_molecular_info(std.mol, feature_row)

    if not std.is_organic_small_molecule:
        return {
            "canonical_smiles": std.canonical_smiles,
            "raw_canonical_smiles": std.raw_canonical_smiles,
            "endpoint": "Skin Corrosion (GHS)",
            "target_organs": ["Skin / Surface Contact"],
            "model_type": None,
            "ml_model_executed": False,
            "predicted_class": None,
            "prediction": "Not Evaluable (Out-of-Domain)",
            "positive_class_probability_percent": None,
            "score_valid": False,
            "score_is_calibrated": False,
            "decision_threshold_percent": None,
            "molecular_info": mol_info,
            "reliability": domain,
            "interpretation_note": (
                "Skin Corrosion (GHS) assesses acute dermal tissue corrosion for organic compounds; "
                "it is independent of systemic organ-specific toxicities."
            ),
        }

    model, feature_columns, threshold, model_type, base_estimator = _load_corrosion_artifacts()
    row = feature_row if feature_row is not None else extract_features(std.mol)
    X_new = build_feature_matrix(row, feature_columns)

    probabilities = model.predict_proba(X_new)[0]
    positive_index = list(model.classes_).index(1)
    positive_probability = float(probabilities[positive_index])
    predicted_class = int(positive_probability >= threshold)

    return {
        "canonical_smiles": std.canonical_smiles,
        "raw_canonical_smiles": std.raw_canonical_smiles,
        "endpoint": "Skin Corrosion (GHS)",
        "target_organs": ["Skin / Surface Contact"],
        "model_type": base_estimator,
        "ml_model_executed": True,
        "predicted_class": predicted_class,
        "prediction": (
            "Positive — Skin corrosion predicted"
            if predicted_class == 1
            else "Negative — Skin corrosion not predicted"
        ),
        "positive_class_probability_percent": round(positive_probability * 100, 2),
        "score_valid": True,
        "score_is_calibrated": True,
        "decision_threshold_percent": round(threshold * 100, 1),
        "molecular_info": mol_info,
        "reliability": domain,
        "interpretation_note": (
            "Skin Corrosion (GHS) assesses acute dermal tissue corrosion for organic compounds; "
            "it is independent of systemic organ-specific toxicities."
        ),
    }
