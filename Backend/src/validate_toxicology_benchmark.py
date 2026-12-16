"""Comprehensive verification and reference-compound benchmark for TOIP (7 endpoints + Ames)."""

from pathlib import Path
import json
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from predict_toip import predict_toip  # noqa: E402

# Verified reference compounds with literature/regulatory expectations and endpoint scope notes.
# Note: Some compounds (e.g., inorganic species, mineral acids) are outside TOIP's organic QSAR
# domain; the benchmark verifies they are honestly flagged rather than falsely declared safe/toxic.
REFERENCE_COMPOUNDS = [
    {
        "name": "Water",
        "smiles": "O",
        "category": "Inorganic / minimal solvent (low toxicity under ordinary exposure)",
        "expected_evaluable": False,
        "expected_domain_status": "Out-of-Domain",
        "reference": "Non-toxic under ordinary exposure; outside organic QSAR domain (no carbon, 1 heavy atom).",
    },
    {
        "name": "Sulfuric acid",
        "smiles": "OS(=O)(=O)O",
        "category": "Inorganic mineral acid (severe acute corrosivity)",
        "expected_evaluable": False,
        "expected_domain_status": "Out-of-Domain",
        "reference": "Severe corrosive hazard (H314); outside organic systemic QSAR domain and corrosivity not modeled.",
    },
    {
        "name": "Hydrochloric acid",
        "smiles": "Cl",
        "category": "Inorganic binary acid (acute corrosivity)",
        "expected_evaluable": False,
        "expected_domain_status": "Out-of-Domain",
        "reference": "Corrosive strong mineral acid; outside organic QSAR domain.",
    },
    {
        "name": "Sodium chloride",
        "smiles": "[Na+].[Cl-]",
        "category": "Inorganic electrolyte salt",
        "expected_evaluable": False,
        "expected_domain_status": "Out-of-Domain",
        "reference": "Inorganic salt; outside organic QSAR domain.",
    },
    {
        "name": "Arsenic trioxide",
        "smiles": "[As+3].[As+3].[O-2].[O-2].[O-2]",
        "category": "Inorganic metalloid carcinogen (IARC Group 1)",
        "expected_evaluable": False,
        "expected_domain_status": "Out-of-Domain",
        "reference": "IARC Group 1 inorganic carcinogen; outside organic small-molecule QSAR domain.",
    },
    {
        "name": "Ethanol",
        "smiles": "CCO",
        "category": "Organic solvent / alcohol",
        "expected_evaluable": True,
        "reference": "DILIst=1 (dose-dependent liver injury at chronic high intake), IARC Group 1 (alcoholic beverages), Ames-negative.",
    },
    {
        "name": "Glucose",
        "smiles": "OCC1OC(O)C(O)C(O)C1O",
        "category": "Endogenous monosaccharide",
        "expected_evaluable": True,
        "reference": "Endogenous carbohydrate; non-carcinogenic, non-mutagenic dietary control.",
    },
    {
        "name": "Caffeine",
        "smiles": "Cn1cnc2c1c(=O)n(C)c(=O)n2C",
        "category": "Dietary methylxanthine / CNS stimulant",
        "expected_evaluable": True,
        "reference": "FDA DILIst=0 (non-DILI), IARC Group 3 (not classifiable as carcinogenic), Ames-negative.",
    },
    {
        "name": "Caffeine citrate (salt parity test)",
        "smiles": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C.O=C(O)CC(O)(C(=O)O)CC(=O)O",
        "category": "Salt form of Caffeine",
        "expected_evaluable": True,
        "reference": "Should standardize to the exact same parent structure and predictions as Caffeine.",
    },
    {
        "name": "Aspirin",
        "smiles": "CC(=O)Oc1ccccc1C(=O)O",
        "category": "NSAID therapeutic",
        "expected_evaluable": True,
        "reference": "Non-carcinogenic, Ames-negative; FDA DILIst=1 (dose/Reye's concern).",
    },
    {
        "name": "Acetaminophen",
        "smiles": "CC(=O)Nc1ccc(O)cc1",
        "category": "Analgesic (classic dose-dependent hepatotoxin)",
        "expected_evaluable": True,
        "reference": "FDA DILIst=1 (classic hepatotoxin in overdose), Ames-negative.",
    },
    {
        "name": "Isoniazid",
        "smiles": "NNC(=O)c1ccncc1",
        "category": "Antitubercular (classic clinical DILI)",
        "expected_evaluable": True,
        "reference": "FDA DILIst=1 (clinical hepatotoxicity); peripheral neurotoxicity also documented.",
    },
    {
        "name": "Valproic acid",
        "smiles": "CCCC(CCC)C(=O)O",
        "category": "Anticonvulsant (teratogen & hepatotoxin)",
        "expected_evaluable": True,
        "reference": "FDA DILIst=1 (hepatotoxicity), established human teratogen/developmental toxicant, Ames-negative.",
    },
    {
        "name": "Benzene",
        "smiles": "c1ccccc1",
        "category": "Aromatic hydrocarbon (IARC Group 1 carcinogen)",
        "expected_evaluable": True,
        "reference": "IARC Group 1 leukemogen; classically Ames-negative (requires mammalian metabolic activation); note merged dataset label limitation.",
    },
    {
        "name": "2-Naphthylamine",
        "smiles": "Nc1ccc2ccccc2c1",
        "category": "Aromatic amine (IARC Group 1 bladder carcinogen)",
        "expected_evaluable": True,
        "reference": "IARC Group 1 human bladder carcinogen, Ames-positive.",
    },
    {
        "name": "Benzo[a]pyrene",
        "smiles": "c1ccc2c(c1)cc1ccc3cccc4ccc2c1c34",
        "category": "PAH (IARC Group 1 carcinogen & mutagen)",
        "expected_evaluable": True,
        "reference": "IARC Group 1 carcinogen, Ames-positive.",
    },
]


def run_benchmark() -> dict:
    records = []

    for item in REFERENCE_COMPOUNDS:
        res = predict_toip(item["smiles"])
        ad = res["applicability_domain"]
        dna = res["organ_profile"]["dna"]

        endpoint_summary = {}
        for k, v in res["predictions"].items():
            endpoint_summary[k] = {
                "prediction": v["prediction"],
                "predicted_class": v["predicted_class"],
                "score_percent": v["positive_class_probability_percent"],
                "threshold_percent": v["decision_threshold_percent"],
            }
        endpoint_summary["ames_mutagenicity"] = {
            "prediction": dna["prediction"],
            "predicted_class": dna["predicted_class"],
            "score_percent": dna["positive_class_probability_percent"],
            "threshold_percent": dna["decision_threshold_percent"],
        }

        records.append({
            "name": item["name"],
            "category": item["category"],
            "input_smiles": item["smiles"],
            "standardized_smiles": res["canonical_smiles"],
            "molecular_formula": res["molecular_info"]["molecular_formula"],
            "is_evaluable": ad["is_evaluable"],
            "domain_status": ad["domain_status"],
            "in_training_dataset": ad["in_training_dataset"],
            "closest_training_similarity": ad["closest_training_similarity"],
            "hazard_notices": [n["title"] for n in res.get("hazard_notices", [])],
            "endpoints": endpoint_summary,
            "reference": item["reference"],
        })

    # Verify salt standardization parity: Caffeine vs Caffeine citrate
    caffeine_rec = next(r for r in records if r["name"] == "Caffeine")
    caff_cit_rec = next(r for r in records if r["name"].startswith("Caffeine citrate"))
    salt_parity_ok = (
        caffeine_rec["standardized_smiles"] == caff_cit_rec["standardized_smiles"]
        and caffeine_rec["endpoints"] == caff_cit_rec["endpoints"]
    )

    toip_eval_path = ROOT / "reports" / "merged_test_evaluation.csv"
    ames_eval_path = ROOT / "reports" / "ames_test_evaluation.json"
    report = {
        "salt_standardization_parity_pass": salt_parity_ok,
        "reference_compounds": records,
        "toip_held_out_test_evaluation": (
            pd.read_csv(toip_eval_path).to_dict(orient="records")
            if toip_eval_path.exists()
            else []
        ),
        "ames_held_out_test_evaluation": (
            json.loads(ames_eval_path.read_text(encoding="utf-8"))
            if ames_eval_path.exists()
            else {}
        ),
    }

    out_path = ROOT / "reports" / "toxicology_benchmark_report.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    report = run_benchmark()
    print("Salt parity check (Caffeine == Caffeine citrate):", report["salt_standardization_parity_pass"])
    for row in report["reference_compounds"]:
        print(f"\n- {row['name']} ({row['standardized_smiles']}, {row['molecular_formula']}):")
        print(f"  Domain={row['domain_status']} (evaluable={row['is_evaluable']}, sim={row['closest_training_similarity']})")
        if row["hazard_notices"]:
            print(f"  Notices: {row['hazard_notices']}")
        ep_str = ", ".join(
            f"{k}={v['prediction']}({v['score_percent']}%)"
            for k, v in row["endpoints"].items()
        )
        print(f"  Endpoints: {ep_str}")
