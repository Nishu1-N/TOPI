"""Quantitative dose (LD50, NOAEL, Margin of Exposure) and concentration/pH (GHS) assessment."""

from functools import lru_cache
from pathlib import Path
import json
import math

import joblib
import numpy as np
import pandas as pd
from rdkit import Chem, DataStructs

from chemistry import (
    FEATURE_COLUMNS,
    StandardizedStructure,
    get_morgan_fingerprint,
    load_domain_fingerprints_cached,
    optimize_loaded_model_for_inference,
    standardize_smiles,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"

_STRONG_MINERAL_OXOACID_SMARTS = Chem.MolFromSmarts("[S,P,N,Cl,Br,I](=[O])([OX2H1])")
_HYDROHALIC_ACID_SMARTS = Chem.MolFromSmarts("[F,Cl,Br,I;X1H1]")
_CARBOXYLIC_ACID_SMARTS = Chem.MolFromSmarts("[CX3](=O)[OX2H1]")
_HALO_ACID_SMARTS = Chem.MolFromSmarts("[CX3](=O)([OX2H1])[CX4]([F,Cl,Br])([F,Cl,Br])")
_ALIPHATIC_AMINE_SMARTS = Chem.MolFromSmarts("[NX3;H2,H1,H0;!$(NC=O);!$(N[S,P]=O);!$([n])]")
_HYDROXIDE_ION_SMARTS = Chem.MolFromSmarts("[OX2H1-]")


@lru_cache(maxsize=2)
def _load_dose_artifact(prefix: str):
    model = optimize_loaded_model_for_inference(joblib.load(MODEL_DIR / f"{prefix}_model.joblib"))
    feature_cols = json.loads((MODEL_DIR / f"{prefix}_feature_columns.json").read_text(encoding="utf-8"))
    config = json.loads((MODEL_DIR / f"{prefix}_model_config.json").read_text(encoding="utf-8"))
    return model, feature_cols, config


@lru_cache(maxsize=2)
def _load_dose_domain(prefix: str):
    meta_path = DATA_DIR / f"{prefix}_train_meta.csv"

    def _build():
        canonical_set: set[str] = set()
        fps = []
        if not meta_path.exists():
            return canonical_set, fps
        df = pd.read_csv(meta_path, usecols=["canonical_smiles"], dtype=str).dropna()
        for smi in df["canonical_smiles"]:
            try:
                std = standardize_smiles(smi)
            except ValueError:
                continue
            if std.is_organic_small_molecule and std.canonical_smiles not in canonical_set:
                canonical_set.add(std.canonical_smiles)
                fps.append(get_morgan_fingerprint(std.mol))
        return canonical_set, fps

    return load_domain_fingerprints_cached(f"dose_{prefix}_domain", [meta_path], _build)


def _check_dose_domain(std: StandardizedStructure, prefix: str) -> dict:
    canonical_set, training_fps = _load_dose_domain(prefix)
    in_training = std.canonical_smiles in canonical_set
    query_fp = get_morgan_fingerprint(std.mol)
    sims = DataStructs.BulkTanimotoSimilarity(query_fp, training_fps) if training_fps else []
    max_sim = max(sims) if sims else 0.0

    if in_training or max_sim >= 0.70:
        status = "In-Domain"
        is_uncertain = False
    elif max_sim >= 0.40:
        status = "Boundary of Applicability Domain"
        is_uncertain = True
    else:
        status = "Out-of-Domain"
        is_uncertain = True

    return {
        "in_training_dataset": in_training,
        "closest_training_similarity": round(float(max_sim), 4),
        "domain_status": status,
        "is_uncertain": is_uncertain,
    }


def _classify_ghs_acute_oral(ld50_mg_kg: float) -> tuple[int | None, str]:
    if ld50_mg_kg <= 5.0:
        return 1, "GHS Category 1 (Fatal if swallowed, <= 5 mg/kg)"
    if ld50_mg_kg <= 50.0:
        return 2, "GHS Category 2 (Fatal if swallowed, 5–50 mg/kg)"
    if ld50_mg_kg <= 300.0:
        return 3, "GHS Category 3 (Toxic if swallowed, 50–300 mg/kg)"
    if ld50_mg_kg <= 2000.0:
        return 4, "GHS Category 4 (Harmful if swallowed, 300–2000 mg/kg)"
    if ld50_mg_kg <= 5000.0:
        return 5, "GHS Category 5 (May be harmful if swallowed, 2000–5000 mg/kg)"
    return None, "Above GHS Category 5 (> 5000 mg/kg)"


def _estimate_aqueous_ph(
    std: StandardizedStructure,
    mol_wt: float,
    concentration_percent: float,
) -> tuple[float | None, str]:
    """Estimate aqueous pH from general acid/base SMARTS classes and % w/w concentration."""
    if concentration_percent <= 0:
        return 7.0, "Zero solute concentration defaults to neutral aqueous reference (pH 7.0)."

    mol = std.raw_mol if not std.has_carbon else std.mol
    molarity = max(1e-7, (concentration_percent / 100.0) * 1000.0 / max(mol_wt, 1.0))

    has_strong_oxo = bool(_STRONG_MINERAL_OXOACID_SMARTS and mol.HasSubstructMatch(_STRONG_MINERAL_OXOACID_SMARTS))
    has_hydrohalic = (
        not std.has_carbon
        and bool(_HYDROHALIC_ACID_SMARTS and mol.HasSubstructMatch(_HYDROHALIC_ACID_SMARTS))
    )
    has_halo_acid = bool(_HALO_ACID_SMARTS and mol.HasSubstructMatch(_HALO_ACID_SMARTS))
    has_carboxylic = bool(_CARBOXYLIC_ACID_SMARTS and mol.HasSubstructMatch(_CARBOXYLIC_ACID_SMARTS))
    has_hydroxide = bool(_HYDROXIDE_ION_SMARTS and mol.HasSubstructMatch(_HYDROXIDE_ION_SMARTS))
    has_amine = bool(_ALIPHATIC_AMINE_SMARTS and mol.HasSubstructMatch(_ALIPHATIC_AMINE_SMARTS))

    if has_strong_oxo or has_hydrohalic or has_halo_acid:
        effective_h = min(molarity, 10.0)
        est_ph = max(0.0, -math.log10(effective_h))
        return round(est_ph, 2), (
            f"Estimated from strong-acid functional class at ~{round(molarity, 4)} M "
            "(dilute aqueous approximation)."
        )

    if has_hydroxide:
        effective_oh = min(molarity, 10.0)
        est_ph = min(14.0, 14.0 + math.log10(effective_oh))
        return round(est_ph, 2), (
            f"Estimated from strong hydroxide class at ~{round(molarity, 4)} M "
            "(dilute aqueous approximation)."
        )

    if has_carboxylic:
        # Typical weak carboxylic acid Ka ~ 1.8e-5 (pKa ~ 4.75)
        ka = 1.8e-5
        h_conc = 0.5 * (-ka + math.sqrt(ka * ka + 4.0 * ka * molarity))
        est_ph = max(1.0, min(7.0, -math.log10(max(h_conc, 1e-7))))
        return round(est_ph, 2), (
            f"Estimated from weak carboxylic acid class (pKa ~ 4.75) at ~{round(molarity, 4)} M."
        )

    if has_amine and not has_carboxylic:
        # Typical aliphatic amine Kb ~ 1e-4 (pKb ~ 4.0)
        kb = 1.0e-4
        oh_conc = 0.5 * (-kb + math.sqrt(kb * kb + 4.0 * kb * molarity))
        est_ph = min(13.0, max(7.0, 14.0 + math.log10(max(oh_conc, 1e-7))))
        return round(est_ph, 2), (
            f"Estimated from weak amine base class (pKb ~ 4.0) at ~{round(molarity, 4)} M."
        )

    return None, (
        "Compound does not match an ionizable strong acid/base SMARTS class; "
        "aqueous pH is not reliably auto-estimated without measured pH."
    )


def assess_concentration_and_ph(
    std: StandardizedStructure,
    mol_wt: float,
    corrosivity_prediction: dict | None = None,
    concentration_percent: float | None = None,
    ph: float | None = None,
) -> dict:
    """Assess concentration- and pH-dependent corrosivity/irritation under UN GHS rules."""
    if concentration_percent is None and ph is None:
        return {
            "provided": False,
            "status": "Not Provided",
            "summary": (
                "No concentration (% w/w) or pH entered. Results reflect neat / intrinsic chemical hazard only; "
                "diluted solutions can differ substantially."
            ),
        }

    if ph is not None:
        effective_ph = round(float(ph), 2)
        ph_source = "user_measured"
        ph_note = "Measured or user-supplied pH used directly."
    else:
        effective_ph, ph_note = _estimate_aqueous_ph(std, mol_wt, float(concentration_percent))
        ph_source = "estimated_from_concentration" if effective_ph is not None else "unavailable"

    mol_check = std.raw_mol if not std.has_carbon else std.mol
    is_inorganic_corrosive_class = (
        not std.has_carbon
        and bool(
            (_STRONG_MINERAL_OXOACID_SMARTS and mol_check.HasSubstructMatch(_STRONG_MINERAL_OXOACID_SMARTS))
            or (_HYDROHALIC_ACID_SMARTS and mol_check.HasSubstructMatch(_HYDROHALIC_ACID_SMARTS))
            or (_HYDROXIDE_ION_SMARTS and mol_check.HasSubstructMatch(_HYDROXIDE_ION_SMARTS))
        )
    )
    neat_corrosive = bool(
        (corrosivity_prediction and corrosivity_prediction.get("predicted_class") == 1)
        or is_inorganic_corrosive_class
    )

    if effective_ph is not None and (effective_ph <= 2.0 or effective_ph >= 11.5):
        level = "Corrosive Risk (Extreme pH Criterion)"
        ghs_note = "UN GHS Chapter 3.2 extreme pH criterion triggered (pH <= 2.0 or >= 11.5)."
    elif effective_ph is not None and (effective_ph <= 3.5 or effective_ph >= 10.0):
        level = "Irritant / Moderate pH Risk"
        ghs_note = "Moderately acidic or alkaline pH (2.0 < pH <= 3.5 or 10.0 <= pH < 11.5); skin/eye irritation plausible."
    elif concentration_percent is not None and neat_corrosive:
        pct = float(concentration_percent)
        if pct >= 5.0:
            level = "Corrosive Concentration Range (GHS >= 5%)"
            ghs_note = "Concentration meets or exceeds the UN GHS 5% generic cutoff for corrosive substances."
        elif pct >= 1.0:
            level = "Irritant / Diluted Range (GHS 1%–5%)"
            ghs_note = "Diluted to the UN GHS 1%–5% range; corrosive hazard typically attenuates to irritation depending on pH."
        else:
            level = "Low Concentration (< 1%)"
            ghs_note = "Heavily diluted (< 1% w/w) without extreme pH."
    elif concentration_percent is not None and float(concentration_percent) >= 5.0 and not neat_corrosive:
        level = "Low Corrosivity / Neutral Range"
        ghs_note = "Neither extreme pH nor corrosive intrinsic class was triggered."
    else:
        level = "Low Corrosivity / Mild Range"
        ghs_note = "Mild pH / low concentration range."

    return {
        "provided": True,
        "concentration_percent": round(float(concentration_percent), 4) if concentration_percent is not None else None,
        "effective_ph": effective_ph,
        "ph_source": ph_source,
        "ph_note": ph_note,
        "status": level,
        "summary": ghs_note,
    }


def predict_dose_and_exposure(
    std: StandardizedStructure,
    feature_row: dict[str, float],
    corrosivity_prediction: dict | None = None,
    dose_mg_per_day: float | None = None,
    body_weight_kg: float | None = None,
    exposure_route: str | None = None,
    concentration_percent: float | None = None,
    ph: float | None = None,
) -> dict:
    """Predict acute LD50, repeated-dose NOAEL, Margin of Exposure, and concentration/pH risk."""
    bw = float(body_weight_kg) if body_weight_kg is not None else 70.0
    route = (exposure_route or "oral").strip().lower()
    if route not in {"oral", "dermal", "inhalation"}:
        raise ValueError("exposure_route must be one of: oral, dermal, inhalation.")
    if bw <= 0:
        raise ValueError("body_weight_kg must be greater than zero.")
    if dose_mg_per_day is not None and dose_mg_per_day < 0:
        raise ValueError("dose_mg_per_day cannot be negative.")
    if concentration_percent is not None and not (0.0 <= concentration_percent <= 100.0):
        raise ValueError("concentration_percent must be between 0 and 100.")
    if ph is not None and not (0.0 <= ph <= 14.0):
        raise ValueError("ph must be between 0 and 14.")

    mol_wt = float(feature_row["MolWt"])
    conc_ph = assess_concentration_and_ph(
        std=std,
        mol_wt=mol_wt,
        corrosivity_prediction=corrosivity_prediction,
        concentration_percent=concentration_percent,
        ph=ph,
    )

    user_dose_mg_kg_day = (
        round(float(dose_mg_per_day) / bw, 6)
        if dose_mg_per_day is not None
        else None
    )

    if not std.is_organic_small_molecule:
        return {
            "is_evaluable": False,
            "body_weight_kg": round(bw, 2),
            "exposure_route": route,
            "dose_mg_per_day": round(float(dose_mg_per_day), 4) if dose_mg_per_day is not None else None,
            "dose_mg_per_kg_day": user_dose_mg_kg_day,
            "ld50": None,
            "noael": None,
            "exposure_assessment": {
                "provided": dose_mg_per_day is not None,
                "status": "Not Evaluable (Outside Organic Dose Domain)",
                "margin_of_exposure_noael": None,
                "acute_ld50_ratio": None,
                "summary": (
                    "Organic LD50 and NOAEL regression models cannot evaluate inorganic, metallic, "
                    "or minimal-atom species. Rely on concentration/pH assessment and safety data sheets."
                ),
            },
            "concentration_ph_assessment": conc_ph,
        }

    ld50_model, ld50_cols, ld50_cfg = _load_dose_artifact("ld50")
    noael_model, noael_cols, noael_cfg = _load_dose_artifact("noael")

    x_ld50 = np.array([[feature_row[col] for col in ld50_cols]], dtype=np.float32)
    x_noael = np.array([[feature_row[col] for col in noael_cols]], dtype=np.float32)

    pred_pld50 = float(ld50_model.predict(x_ld50)[0])
    ld50_rmse = float(ld50_cfg["oof_metrics"]["rmse"])
    ld50_mg_kg = float((10.0 ** (-pred_pld50)) * mol_wt * 1000.0)
    ld50_low_mg_kg = float((10.0 ** (-(pred_pld50 + ld50_rmse))) * mol_wt * 1000.0)
    ld50_high_mg_kg = float((10.0 ** (-(pred_pld50 - ld50_rmse))) * mol_wt * 1000.0)
    ghs_cat, ghs_label = _classify_ghs_acute_oral(ld50_mg_kg)
    ld50_domain = _check_dose_domain(std, "ld50")

    pred_log10_noael = float(noael_model.predict(x_noael)[0])
    noael_rmse = float(noael_cfg["oof_metrics"]["rmse"])
    noael_mg_kg_day = float(10.0 ** pred_log10_noael)
    noael_low_mg_kg_day = float(10.0 ** (pred_log10_noael - noael_rmse))
    noael_high_mg_kg_day = float(10.0 ** (pred_log10_noael + noael_rmse))
    screening_adi_mg_kg_day = noael_mg_kg_day / 100.0
    screening_adi_mg_day = screening_adi_mg_kg_day * bw
    noael_domain = _check_dose_domain(std, "noael")

    if dose_mg_per_day is None:
        exposure_assessment = {
            "provided": False,
            "status": "Dose Not Provided (Intrinsic Thresholds Only)",
            "margin_of_exposure_noael": None,
            "acute_ld50_ratio": None,
            "route_warning": None,
            "summary": (
                "No daily dose entered. TOIP shows predicted oral NOAEL, acute LD50, and an estimated "
                "UF=100 screening daily guidance limit. Enter a dose to compute Margin of Exposure (MoE)."
            ),
        }
    elif user_dose_mg_kg_day == 0.0:
        exposure_assessment = {
            "provided": True,
            "status": "Zero Dose Entered",
            "margin_of_exposure_noael": None,
            "acute_ld50_ratio": None,
            "route_warning": None,
            "summary": "Entered dose is 0 mg/day.",
        }
    else:
        moe_noael = noael_mg_kg_day / user_dose_mg_kg_day
        acute_ratio = ld50_mg_kg / user_dose_mg_kg_day
        route_warning = (
            f"Entered route '{route}' differs from oral training data for LD50/NOAEL; "
            "absorption and local tissue toxicity may differ substantially."
            if route != "oral"
            else None
        )
        if user_dose_mg_kg_day >= 0.1 * ld50_mg_kg:
            exp_status = "Critical Overdose / Acute Toxic Range"
            exp_summary = (
                f"Entered dose ({user_dose_mg_kg_day:.4g} mg/kg/day) reaches >= 10% of predicted acute oral LD50 "
                f"({ld50_mg_kg:.1f} mg/kg)."
            )
        elif moe_noael < 1.0:
            exp_status = "High Dose Concern (MoE < 1)"
            exp_summary = (
                f"Entered dose ({user_dose_mg_kg_day:.4g} mg/kg/day) meets or exceeds predicted oral NOAEL "
                f"({noael_mg_kg_day:.2f} mg/kg/day)."
            )
        elif moe_noael < 10.0:
            exp_status = "Elevated Dose Concern (MoE 1–10x)"
            exp_summary = (
                f"Margin of Exposure is {moe_noael:.1f}x below predicted oral NOAEL ({noael_mg_kg_day:.2f} mg/kg/day) — "
                "narrow safety margin."
            )
        elif moe_noael < 100.0:
            exp_status = "Moderate Exposure Concern (MoE 10–100x)"
            exp_summary = (
                f"Margin of Exposure is {moe_noael:.1f}x — below the conventional 100x screening uncertainty factor."
            )
        else:
            exp_status = "Low Exposure Concern (MoE >= 100x)"
            exp_summary = (
                f"Entered dose ({user_dose_mg_kg_day:.4g} mg/kg/day) is {moe_noael:.0f}x below predicted oral NOAEL "
                f"({noael_mg_kg_day:.2f} mg/kg/day)."
            )

        exposure_assessment = {
            "provided": True,
            "status": exp_status,
            "margin_of_exposure_noael": round(moe_noael, 2),
            "acute_ld50_ratio": round(acute_ratio, 2),
            "route_warning": route_warning,
            "summary": exp_summary,
        }

    return {
        "is_evaluable": True,
        "body_weight_kg": round(bw, 2),
        "exposure_route": route,
        "dose_mg_per_day": round(float(dose_mg_per_day), 4) if dose_mg_per_day is not None else None,
        "dose_mg_per_kg_day": user_dose_mg_kg_day,
        "ld50": {
            "model_type": ld50_cfg["selected_model"],
            "predicted_pld50": round(pred_pld50, 3),
            "predicted_ld50_mg_kg": round(ld50_mg_kg, 2),
            "uncertainty_interval_mg_kg": [round(ld50_low_mg_kg, 2), round(ld50_high_mg_kg, 2)],
            "ghs_category": ghs_cat,
            "ghs_label": ghs_label,
            "domain": ld50_domain,
        },
        "noael": {
            "model_type": noael_cfg["selected_model"],
            "predicted_log10_noael": round(pred_log10_noael, 3),
            "predicted_noael_mg_kg_day": round(noael_mg_kg_day, 3),
            "uncertainty_interval_mg_kg_day": [round(noael_low_mg_kg_day, 3), round(noael_high_mg_kg_day, 3)],
            "estimated_screening_adi_mg_kg_day": round(screening_adi_mg_kg_day, 4),
            "estimated_screening_daily_limit_mg_day": round(screening_adi_mg_day, 2),
            "domain": noael_domain,
        },
        "exposure_assessment": exposure_assessment,
        "concentration_ph_assessment": conc_ph,
    }
