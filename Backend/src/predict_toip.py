"""Unified TOIP multi-endpoint toxicity prediction with structure standardization, AD, and hazard scope."""

from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import json
import os
import sys

import joblib
import numpy as np
import pandas as pd
from rdkit import Chem, DataStructs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chemistry import (  # noqa: E402
    StandardizedStructure,
    assess_structural_hazard_notices,
    build_feature_matrix,
    extract_features,
    get_molecular_info,
    get_morgan_fingerprint,
    load_domain_fingerprints_cached,
    optimize_loaded_model_for_inference,
    standardize_smiles,
)
from check_ames_reliability import _load_ames_training_domain  # noqa: E402
from predict_ames import _load_ames_artifacts, predict_ames  # noqa: E402
from predict_corrosion import _load_corrosion_artifacts, _load_corrosion_domain, predict_corrosion  # noqa: E402
from predict_dose_exposure import _load_dose_artifact, _load_dose_domain, predict_dose_and_exposure  # noqa: E402

_PREDICTION_EXECUTOR = ThreadPoolExecutor(max_workers=min(10, max(4, os.cpu_count() or 4)))

DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"

ENDPOINTS = {
    "carcinogenicity": "Carcinogenicity",
    "cardiotoxicity": "Cardiotoxicity",
    "developmental_toxicity": "Developmental toxicity",
    "hepatotoxicity": "Hepatotoxicity",
    "nephrotoxicity": "Nephrotoxicity",
    "neurotoxicity": "Neurotoxicity",
    "reproductive_toxicity": "Reproductive toxicity",
}

ENDPOINT_TARGET_ORGANS = {
    "carcinogenicity": ["Cancer Risk"],
    "cardiotoxicity": ["Heart"],
    "developmental_toxicity": ["Embryo", "Fetus"],
    "hepatotoxicity": ["Liver"],
    "nephrotoxicity": ["Kidneys"],
    "neurotoxicity": ["Brain", "Nervous System"],
    "reproductive_toxicity": ["Ovaries", "Testes", "Uterus"],
}


@lru_cache(maxsize=8)
def _load_endpoint_artifacts(key: str):
    model_path = MODEL_DIR / f"{key}_model.joblib"
    columns_path = MODEL_DIR / f"{key}_feature_columns.json"
    config_path = MODEL_DIR / f"{key}_model_config.json"

    if not model_path.exists():
        raise FileNotFoundError(f"Model file not found: {model_path}")
    if not columns_path.exists():
        raise FileNotFoundError(f"Feature columns file not found: {columns_path}")

    model = optimize_loaded_model_for_inference(joblib.load(model_path))
    feature_columns = json.loads(columns_path.read_text(encoding="utf-8"))
    threshold = 0.5
    model_type = type(model).__name__
    base_estimator = model_type
    if config_path.exists():
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
        threshold = float(cfg.get("decision_threshold", 0.5))
        model_type = str(cfg.get("model_type", model_type))
        base_estimator = str(cfg.get("base_estimator", base_estimator))

    return model, feature_columns, threshold, model_type, base_estimator


@lru_cache(maxsize=1)
def _load_training_domain():
    """Load unique organic training canonical SMILES and Morgan fingerprints across all 7 training splits."""
    meta_paths = [DATA_DIR / f"merged_{key}_train_meta.csv" for key in ENDPOINTS]

    def _build():
        fps = []
        canonical_set = set()

        for meta_path in meta_paths:
            if not meta_path.exists():
                continue
            df = pd.read_csv(meta_path, usecols=["canonical_smiles"], dtype=str).dropna()
            for smi in df["canonical_smiles"]:
                smi_clean = smi.strip()
                if not smi_clean or smi_clean in canonical_set:
                    continue
                mol = Chem.MolFromSmiles(smi_clean)
                if mol is None:
                    continue
                canonical_set.add(smi_clean)
                fps.append(get_morgan_fingerprint(mol))

        return canonical_set, fps

    return load_domain_fingerprints_cached("toip_training_domain", meta_paths, _build)


def warmup_toip_artifacts() -> None:
    """Preload all endpoint models and applicability-domain caches at server startup."""
    _load_training_domain()
    _load_ames_training_domain()
    _load_corrosion_domain()
    _load_dose_domain("ld50")
    _load_dose_domain("noael")
    _load_ames_artifacts()
    _load_corrosion_artifacts()
    _load_dose_artifact("ld50")
    _load_dose_artifact("noael")
    for key in ENDPOINTS:
        _load_endpoint_artifacts(key)


def check_toip_applicability_domain(std: StandardizedStructure) -> dict:
    canonical_set, training_fps = _load_training_domain()

    if not std.is_organic_small_molecule:
        reason = (
            "Inorganic or minimal-atom species fall outside the organic small-molecule training domain."
            if std.is_inorganic_or_minimal
            else "Metal/metalloid or high-molecular-weight species fall outside the organic small-molecule training domain."
        )
        return {
            "in_training_dataset": False,
            "is_unseen_compound": True,
            "is_uncertain": True,
            "is_evaluable": False,
            "is_inorganic_or_elemental": std.is_inorganic_or_minimal,
            "contains_metal_or_metalloid": std.contains_metal_or_metalloid,
            "closest_training_similarity": 0.0,
            "mean_top_5_similarity": 0.0,
            "domain_status": "Out-of-Domain",
            "warning": (
                f"Compound is outside the applicability domain of TOIP's organic small-molecule QSAR models. {reason} "
                "Endpoint predictions cannot be reliably computed and are suppressed to avoid misleading safety claims."
            ),
        }

    if not training_fps:
        return {
            "in_training_dataset": False,
            "is_unseen_compound": True,
            "is_uncertain": True,
            "is_evaluable": True,
            "is_inorganic_or_elemental": False,
            "contains_metal_or_metalloid": False,
            "closest_training_similarity": None,
            "mean_top_5_similarity": None,
            "domain_status": "Out-of-Domain",
            "warning": (
                "Training domain reference unavailable; prediction reliability cannot be verified."
            ),
        }

    in_training = std.canonical_smiles in canonical_set
    query_fp = get_morgan_fingerprint(std.mol)
    similarities = DataStructs.BulkTanimotoSimilarity(query_fp, training_fps)
    max_sim = max(similarities) if similarities else 0.0
    top5 = sorted(similarities, reverse=True)[:5]
    mean_top5 = sum(top5) / len(top5) if top5 else 0.0

    boundary_warning = (
        "Boundary of Applicability Domain: Moderate structural similarity to training molecules. "
        "Interpret predictions cautiously."
    )
    out_of_domain_organic_warning = (
        "Experimental / Out-of-Domain Prediction: This organic molecule has low structural similarity "
        "to the training set (< 40% Tanimoto). Predictions are extrapolations and must not be treated "
        "as reliable toxicity or safety conclusions."
    )

    if in_training or max_sim >= 0.70:
        domain_status = "In-Domain"
        is_uncertain = False
        warning = None
    elif max_sim >= 0.40:
        domain_status = "Boundary of Applicability Domain"
        is_uncertain = True
        warning = boundary_warning
    else:
        domain_status = "Out-of-Domain"
        is_uncertain = True
        warning = out_of_domain_organic_warning

    return {
        "in_training_dataset": in_training,
        "is_unseen_compound": not in_training,
        "is_uncertain": is_uncertain,
        "is_evaluable": True,
        "is_inorganic_or_elemental": False,
        "contains_metal_or_metalloid": False,
        "closest_training_similarity": round(float(max_sim), 4),
        "mean_top_5_similarity": round(float(mean_top5), 4),
        "domain_status": domain_status,
        "warning": warning,
    }


def _predict_single_endpoint(
    key: str,
    endpoint_name: str,
    feature_row: dict[str, float],
    is_evaluable: bool,
) -> dict:
    model, feature_columns, threshold, _model_type, base_estimator = _load_endpoint_artifacts(key)

    if not is_evaluable:
        return {
            "endpoint": endpoint_name,
            "target_organs": ENDPOINT_TARGET_ORGANS[key],
            "model_type": base_estimator,
            "predicted_class": None,
            "prediction": "Not Evaluable (Out-of-Domain)",
            "positive_class_probability_percent": None,
            "score_valid": False,
            "score_is_calibrated": False,
            "decision_threshold_percent": round(threshold * 100, 1),
        }

    X = build_feature_matrix(feature_row, feature_columns)
    probabilities = model.predict_proba(X)[0]
    positive_index = list(model.classes_).index(1)
    positive_probability = float(probabilities[positive_index])
    predicted_class = int(positive_probability >= threshold)

    return {
        "endpoint": endpoint_name,
        "target_organs": ENDPOINT_TARGET_ORGANS[key],
        "model_type": base_estimator,
        "predicted_class": predicted_class,
        "prediction": "Positive" if predicted_class == 1 else "Negative",
        "positive_class_probability_percent": round(positive_probability * 100, 2),
        "score_valid": True,
        "score_is_calibrated": True,
        "decision_threshold_percent": round(threshold * 100, 1),
    }


def predict_toip(
    smiles: str,
    dose_mg_per_day: float | None = None,
    body_weight_kg: float | None = None,
    exposure_route: str | None = None,
    concentration_percent: float | None = None,
    ph: float | None = None,
) -> dict:
    std = standardize_smiles(smiles)
    feature_row = extract_features(std.mol)
    molecular_info = get_molecular_info(std.mol, feature_row)
    hazard_notices = assess_structural_hazard_notices(std)

    is_evaluable = bool(std.is_organic_small_molecule)

    ad_fut = _PREDICTION_EXECUTOR.submit(check_toip_applicability_domain, std)
    ames_fut = _PREDICTION_EXECUTOR.submit(predict_ames, std.raw_smiles, std, feature_row)
    corrosion_fut = _PREDICTION_EXECUTOR.submit(predict_corrosion, std.raw_smiles, std, feature_row)
    endpoint_futs = {
        key: _PREDICTION_EXECUTOR.submit(
            _predict_single_endpoint,
            key,
            endpoint_name,
            feature_row,
            is_evaluable,
        )
        for key, endpoint_name in ENDPOINTS.items()
    }

    corrosion_result = corrosion_fut.result()
    dose_fut = _PREDICTION_EXECUTOR.submit(
        predict_dose_and_exposure,
        std=std,
        feature_row=feature_row,
        corrosivity_prediction=corrosion_result,
        dose_mg_per_day=dose_mg_per_day,
        body_weight_kg=body_weight_kg,
        exposure_route=exposure_route,
        concentration_percent=concentration_percent,
        ph=ph,
    )

    applicability_domain = ad_fut.result()
    predictions = {key: fut.result() for key, fut in endpoint_futs.items()}
    ames_result = ames_fut.result()
    dose_exposure_assessment = dose_fut.result()

    if not is_evaluable:
        prediction_category = "Unsupported Compound (Not Evaluable)"
    elif applicability_domain.get("domain_status") == "Out-of-Domain":
        prediction_category = "Out-of-Domain Prediction (Experimental)"
    else:
        prediction_category = "Supported Prediction"

    if std.is_organic_small_molecule:
        chemical_domain_class = "Organic small molecule"
    elif std.contains_metal_or_metalloid:
        chemical_domain_class = "Inorganic / Metal / Metalloid species"
    elif std.is_inorganic_or_minimal:
        chemical_domain_class = "Inorganic or minimal-atom species"
    else:
        chemical_domain_class = "High-molecular-weight species (>1500 Da)"

    organ_profile = {
        "liver": predictions["hepatotoxicity"],
        "heart": predictions["cardiotoxicity"],
        "kidney": predictions["nephrotoxicity"],
        "brain": predictions["neurotoxicity"],
        "dna": {
            "endpoint": "Ames bacterial mutagenicity",
            "target_organs": ["DNA"],
            "model_type": ames_result.get("model_type"),
            "ml_model_executed": ames_result.get("ml_model_executed", is_evaluable),
            "predicted_class": ames_result["predicted_class"],
            "prediction": ames_result["prediction"],
            "positive_class_probability_percent": ames_result["positive_class_probability_percent"],
            "score_valid": ames_result["score_valid"],
            "score_is_calibrated": ames_result["score_is_calibrated"],
            "decision_threshold_percent": ames_result["decision_threshold_percent"],
            "reliability": ames_result["reliability"],
            "interpretation_note": (
                "Ames assesses bacterial mutagenicity; it does not establish "
                "all forms of DNA toxicity or human clinical risk."
            ),
        },
    }

    return {
        "canonical_smiles": std.canonical_smiles,
        "raw_canonical_smiles": std.raw_canonical_smiles,
        "profile_name": "TOIP - Molecular Toxicity Profile",
        "structure_valid": True,
        "ml_model_executed": is_evaluable,
        "prediction_category": prediction_category,
        "chemical_domain_class": chemical_domain_class,
        "standardization": {
            "fragment_count": std.fragment_count,
            "was_salt_stripped": std.was_salt_stripped,
            "is_multi_component_mixture": std.is_multi_component_mixture,
        },
        "molecular_info": molecular_info,
        "applicability_domain": applicability_domain,
        "hazard_notices": hazard_notices,
        "endpoint_scope": {
            "covered_endpoints": [
                *ENDPOINTS.values(),
                "Ames bacterial mutagenicity",
                "Skin Corrosion (GHS, organic small molecules)",
                "Acute oral LD50 & repeated-dose oral NOAEL (organic small molecules)",
                "Concentration (% w/w) & pH UN GHS screening rules",
            ],
            "not_covered_hazards": [
                "Inorganic mineral acid/base QSAR classification (handled via pH/concentration and scope notices)",
                "Route-specific pharmacokinetics, metabolism, and chronic inhalation LC50",
            ],
        },
        "predictions": predictions,
        "organ_profile": organ_profile,
        "corrosivity_prediction": corrosion_result,
        "dose_exposure_assessment": dose_exposure_assessment,
        "interpretation_note": (
            "Predictions reflect statistical estimates from curated organic small-molecule datasets using "
            "Platt-calibrated scaffold-CV models, not confirmed human clinical toxicity or overall safety. "
            "Skin Corrosion (GHS) is modeled separately and never equated to systemic organ toxicity."
        ),
    }
