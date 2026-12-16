"""Prepare and audit standardized, organic-domain, conflict-free datasets for all 7 TOIP endpoints."""

import argparse
from pathlib import Path
import json
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from chemistry import standardize_smiles  # noqa: E402

DATA_DIR = ROOT / "data"
SRC_DIR = DATA_DIR / "sources"
REPORT_DIR = ROOT / "reports"

ALL_ENDPOINTS = [
    "Carcinogenicity",
    "Cardiotoxicity",
    "Developmental toxicity",
    "Hepatotoxicity",
    "Nephrotoxicity",
    "Neurotoxicity",
    "Reproductive toxicity",
]

RANDOM_STATE = 42

# Verified FDA GRAS food nutrients, dietary sugars, essential amino acids, and vitamins
# used as safe (0) reference anchors across systemic/organ toxicity models.
_GRAS_SAFE_NUTRIENTS: list[tuple[str, str]] = [
    ("Sucrose", "OC[C@H]1O[C@H](O[C@]2(CO)O[C@H](CO)[C@@H](O)[C@@H]2O)[C@H](O)[C@@H](O)[C@@H]1O"),
    ("D-Glucose", "OC[C@H]1OC(O)[C@H](O)[C@@H](O)[C@@H]1O"),
    ("D-Fructose", "OC[C@H]1OC(O)(CO)[C@@H](O)[C@@H]1O"),
    ("Lactose", "OC[C@H]1O[C@@H](O[C@H]2[C@H](O)[C@@H](O)[C@H](O)O[C@@H]2CO)[C@H](O)[C@@H](O)[C@@H]1O"),
    ("Maltose", "OC[C@H]1O[C@H](O[C@H]2[C@H](O)[C@@H](O)[C@H](O)O[C@@H]2CO)[C@H](O)[C@@H](O)[C@@H]1O"),
    ("L-Sorbitol", "OC[C@H](O)[C@H](O)[C@@H](O)[C@H](O)CO"),
    ("D-Mannitol", "OC[C@@H](O)[C@@H](O)[C@H](O)[C@H](O)CO"),
    ("Xylitol", "OC[C@H](O)[C@@H](O)[C@H](O)CO"),
    ("Glycerol", "OCC(O)CO"),
    ("Citric Acid", "O=C(O)CC(O)(CC(=O)O)C(=O)O"),
    ("L-Malic Acid", "O=C(O)C[C@H](O)C(=O)O"),
    ("L-Tartaric Acid", "O=C(O)[C@H](O)[C@@H](O)C(=O)O"),
    ("L-Ascorbic Acid", "OC[C@H](O)[C@H]1OC(=O)C(O)=C1O"),
    ("Vitamin E", "CC(C)CCC[C@@H](C)CCC[C@@H](C)CCC[C@]1(C)CCC2=C(C)C(O)=C(C)C(C)=C2O1"),
    ("Biotin", "OC(=O)CCCC[C@@H]1SC[C@@H]2NC(=O)N[C@H]12"),
    ("Niacin", "O=C(O)c1cccnc1"),
    ("Riboflavin", "Cc1cc2nc3c(=O)[nH]c(=O)nc-3n(C[C@H](O)[C@H](O)[C@H](O)CO)c2cc1C"),
    ("Pantothenic Acid", "CC(C)(CO)[C@@H](O)C(=O)NCCC(=O)O"),
    ("L-Alanine", "C[C@H](N)C(=O)O"),
    ("Glycine", "NCC(=O)O"),
    ("L-Leucine", "CC(C)C[C@H](N)C(=O)O"),
    ("L-Valine", "CC(C)[C@H](N)C(=O)O"),
    ("L-Serine", "NC(CO)C(=O)O"),
    ("L-Glutamine", "NC(=O)CC[C@H](N)C(=O)O"),
    ("Taurine", "NCCS(=O)(=O)O"),
]


def _has_dummy_atom(mol) -> bool:
    return any(atom.GetAtomicNum() == 0 for atom in mol.GetAtoms())


def _standardize_records(df: pd.DataFrame, smiles_col: str, id_col: str | None = None, name_col: str | None = None):
    valid_rows = []
    invalid_rows = []
    non_organic_rows = []

    for _, row in df.iterrows():
        raw_smi = row.get(smiles_col)
        try:
            std = standardize_smiles("" if pd.isna(raw_smi) else str(raw_smi))
        except ValueError as err:
            rec = row.to_dict()
            rec["validation_error"] = str(err)
            invalid_rows.append(rec)
            continue

        if not std.is_organic_small_molecule or _has_dummy_atom(std.mol):
            rec = row.to_dict()
            rec["canonical_smiles"] = std.canonical_smiles
            rec["connectivity_smiles"] = std.connectivity_smiles
            rec["exclusion_reason"] = (
                "dummy_wildcard_atom" if _has_dummy_atom(std.mol)
                else "inorganic_or_minimal" if std.is_inorganic_or_minimal
                else "contains_metal_or_metalloid" if std.contains_metal_or_metalloid
                else "exceeds_molecular_weight_limit"
            )
            non_organic_rows.append(rec)
            continue

        rec = row.to_dict()
        rec["canonical_smiles"] = std.canonical_smiles
        rec["connectivity_smiles"] = std.connectivity_smiles
        rec["was_salt_stripped"] = std.was_salt_stripped
        valid_rows.append(rec)

    return (
        pd.DataFrame(valid_rows),
        pd.DataFrame(invalid_rows),
        pd.DataFrame(non_organic_rows),
    )


def _apply_gras_safe_anchors(raw_df: pd.DataFrame, smiles_col: str, target_col: str) -> pd.DataFrame:
    """Ensure curated GRAS nutrients/vitamins/amino acids act as clean 0 anchors without conflicts."""
    gras_conns: set[str] = set()
    gras_rows: list[dict] = []
    for idx, (gname, gsmi) in enumerate(_GRAS_SAFE_NUTRIENTS):
        std = standardize_smiles(gsmi)
        gras_conns.add(std.connectivity_smiles)
        gras_rows.append({
            "ID": f"GRAS_{idx}",
            "Name": gname,
            smiles_col: std.canonical_smiles,
            target_col: 0,
        })

    keep_mask = []
    for smi in raw_df[smiles_col]:
        try:
            conn = standardize_smiles(str(smi)).connectivity_smiles
            keep_mask.append(conn not in gras_conns)
        except ValueError:
            keep_mask.append(True)

    filtered = raw_df.loc[keep_mask].copy()
    return pd.concat([filtered, pd.DataFrame(gras_rows)], ignore_index=True)


def _process_endpoint(
    raw_df: pd.DataFrame,
    smiles_col: str,
    endpoint: str,
    source_desc: str,
    id_col: str | None,
    name_col: str | None,
    conflict_rows: list[dict],
) -> dict:
    valid_df, invalid_df, non_org_df = _standardize_records(
        raw_df, smiles_col=smiles_col, id_col=id_col, name_col=name_col
    )
    if valid_df.empty:
        raise ValueError(f"No valid organic structures remained for {endpoint}")

    labeled = valid_df.dropna(subset=[endpoint]).copy()
    labeled[endpoint] = pd.to_numeric(labeled[endpoint], errors="coerce")
    labeled = labeled[labeled[endpoint].isin([0, 1])].copy()
    labeled[endpoint] = labeled[endpoint].astype(int)

    label_counts = labeled.groupby("connectivity_smiles")[endpoint].nunique()
    conflicting_keys = set(label_counts[label_counts > 1].index)

    for conn_smi in sorted(conflicting_keys):
        group = labeled.loc[labeled["connectivity_smiles"] == conn_smi]
        conflict_rows.append({
            "connectivity_smiles": conn_smi,
            "endpoint": endpoint,
            "records_in_group": int(len(group)),
            "labels": sorted(group[endpoint].unique().tolist()),
            "IDs": ";".join(group[id_col].dropna().astype(str).tolist()) if id_col and id_col in group.columns else "",
            "names": ";".join(group[name_col].dropna().astype(str).tolist()) if name_col and name_col in group.columns else "",
        })

    endpoint_df = labeled.loc[~labeled["connectivity_smiles"].isin(conflicting_keys)].copy()
    endpoint_df = endpoint_df.drop_duplicates(subset=["connectivity_smiles"], keep="first").reset_index(drop=True)

    safe_name = endpoint.lower().replace(" ", "_")
    output_file = DATA_DIR / f"merged_{safe_name}_model_ready.csv"
    endpoint_df.to_csv(output_file, index=False)

    return {
        "rows_input": int(len(raw_df)),
        "invalid_smiles_excluded": int(len(invalid_df)),
        "non_organic_excluded": int(len(non_org_df)),
        "conflicting_structures_excluded": len(conflicting_keys),
        "rows_saved": int(len(endpoint_df)),
        "negative_labels": int((endpoint_df[endpoint] == 0).sum()),
        "positive_labels": int((endpoint_df[endpoint] == 1).sum()),
        "positive_rate": round(float(endpoint_df[endpoint].mean()), 4),
        "unique_structures_saved": int(endpoint_df["connectivity_smiles"].nunique()),
        "output_file": str(output_file.relative_to(ROOT)),
        "dataset_source": source_desc,
    }


def _load_carcinogenicity() -> tuple[pd.DataFrame, str]:
    cpdb_path = SRC_DIR / "toxric_30" / "toxric_30_datasets" / "Carcinogenicity_Carcinogenicity.csv"
    lag_path = SRC_DIR / "carcinogens_lagunin.tab"
    cpdb = pd.read_csv(cpdb_path)[["Canonical SMILES", "Toxicity Value", "TAID", "Name"]].rename(
        columns={"Canonical SMILES": "smiles", "Toxicity Value": "Carcinogenicity", "TAID": "ID", "Name": "Name"}
    )
    lag = pd.read_csv(lag_path, sep="\t")[["Drug", "Y", "Drug_ID"]].rename(
        columns={"Drug": "smiles", "Y": "Carcinogenicity", "Drug_ID": "ID"}
    )
    lag["Name"] = lag["ID"]
    combined = pd.concat([cpdb, lag], ignore_index=True)
    combined = _apply_gras_safe_anchors(combined, "smiles", "Carcinogenicity")
    return combined, "CPDB/TOXRIC Carcinogenicity + Lagunin Carcinogens + GRAS safe anchors"


def _load_cardiotoxicity() -> tuple[pd.DataFrame, str]:
    hc_path = SRC_DIR / "herg_central.tab"
    hc = pd.read_csv(hc_path, sep="\t")[["ID", "X", "hERG_inhib"]].rename(
        columns={"X": "smiles", "hERG_inhib": "Cardiotoxicity"}
    )
    hc["Name"] = hc["ID"].astype(str)
    pos = hc[hc["Cardiotoxicity"] == 1]
    neg = hc[hc["Cardiotoxicity"] == 0].sample(
        n=min(15000, int((hc["Cardiotoxicity"] == 0).sum())),
        random_state=RANDOM_STATE,
    )
    balanced = pd.concat([pos, neg], ignore_index=True)
    return balanced, "hERG Central (all positives + 15,000 stratified negatives)"


def _aggregate_dart_endpoint(dart: pd.DataFrame, cas_map: dict[str, str], assays: set[str], target_col: str, include_fetal_lifestage: bool = False) -> pd.DataFrame:
    mask = dart["Assay"].isin(assays)
    if include_fetal_lifestage:
        mask = mask | dart["Lifestage"].isin(["Fetal", "Juvenile"])
    sub = dart[mask & dart["Critical Effect"].isin(["Yes", "No"])].copy()
    sub["CASRN"] = sub["CASRN"].astype(str).str.strip()
    grouped = sub.groupby("CASRN", as_index=False).agg(
        has_yes=("Critical Effect", lambda s: (s == "Yes").any()),
        Name=("Chemical Name", "first"),
    )
    grouped[target_col] = grouped["has_yes"].astype(int)
    grouped["smiles"] = grouped["CASRN"].map(lambda c: cas_map.get(c, ""))
    grouped["ID"] = grouped["CASRN"]
    return grouped[grouped["smiles"] != ""][["ID", "Name", "smiles", target_col]].reset_index(drop=True)


def _load_dart_tables() -> tuple[pd.DataFrame, dict[str, str]]:
    dart = pd.read_excel(SRC_DIR / "NICEATM_DART.xlsx", sheet_name="Data")
    cas_df = pd.read_csv(SRC_DIR / "niceatm_dart_cas_smiles.csv", dtype=str).fillna("")
    cas_map = dict(zip(cas_df["CASRN"].str.strip(), cas_df["smiles"].str.strip()))
    return dart, cas_map


def _load_hepatotoxicity() -> tuple[pd.DataFrame, str]:
    dili_gs = pd.read_csv(DATA_DIR / "DILI_Goldstandard_1111.csv")[["smiles_r", "TOXICITY", "InChIKey", "Source"]].rename(
        columns={"smiles_r": "smiles", "TOXICITY": "Hepatotoxicity", "InChIKey": "ID", "Source": "Name"}
    )
    dr = pd.read_excel(SRC_DIR / "dilirank_raw.xlsx", sheet_name=0)
    dr = dr[dr["vDILIConcern"].isin(["vMost-DILI-Concern", "vLess-DILI-Concern", "vNo-DILI-Concern"])].copy()
    dr["Hepatotoxicity"] = (dr["vDILIConcern"] != "vNo-DILI-Concern").astype(int)
    dr = dr[["SMILES", "Hepatotoxicity", "LTKBID", "LabelCompoundName"]].rename(
        columns={"SMILES": "smiles", "LTKBID": "ID", "LabelCompoundName": "Name"}
    )
    combined = pd.concat([dili_gs, dr], ignore_index=True)
    combined = _apply_gras_safe_anchors(combined, "smiles", "Hepatotoxicity")
    return combined, "FDA DILIrank + DILI_Goldstandard_1111 + GRAS safe anchors"


def _merge_primary_with_unitox(primary_df: pd.DataFrame, unitox_col: str, target_col: str) -> pd.DataFrame:
    """Keep primary dataset labels authoritative and supplement only with non-overlapping UniTox entries."""
    ut = pd.read_csv(SRC_DIR / "UniTox_Small_Molecule.csv")
    ut = ut.dropna(subset=[unitox_col, "smiles"]).copy()
    ut = ut[["smiles", unitox_col, "generic_name"]].rename(
        columns={unitox_col: target_col, "generic_name": "Name"}
    )
    ut["ID"] = "UniTox_" + ut["Name"].astype(str)

    primary_conns = set()
    for smi in primary_df["smiles"]:
        try:
            primary_conns.add(standardize_smiles(str(smi)).connectivity_smiles)
        except ValueError:
            pass

    keep_rows = []
    for _, row in ut.iterrows():
        try:
            conn = standardize_smiles(str(row["smiles"])).connectivity_smiles
        except ValueError:
            continue
        if conn not in primary_conns:
            keep_rows.append(row)

    if not keep_rows:
        return primary_df
    return pd.concat([primary_df, pd.DataFrame(keep_rows)], ignore_index=True)


def _load_nephrotoxicity() -> tuple[pd.DataFrame, str]:
    diril = pd.read_csv(SRC_DIR / "DIRIL_317.csv").copy()
    diril["Nephrotoxicity"] = (diril["My Findings  (Toxicity)"].astype(str).str.strip() == "Nephrotoxic").astype(int)
    diril_clean = diril[["smiles", "Nephrotoxicity", "name", "drugbank_id"]].rename(
        columns={"name": "Name", "drugbank_id": "ID"}
    )
    combined = _merge_primary_with_unitox(diril_clean, "renal_toxicity_confident_ternary_rating_0_1", "Nephrotoxicity")
    combined = _apply_gras_safe_anchors(combined, "smiles", "Nephrotoxicity")
    return combined, "FDA DIRIL (317) + UniTox Renal + GRAS safe anchors"


def _load_neurotoxicity() -> tuple[pd.DataFrame, str]:
    neuro = pd.read_csv(SRC_DIR / "neuro_mlzju.csv")[["canonical_smiles", "label", "source"]].rename(
        columns={"canonical_smiles": "smiles", "label": "Neurotoxicity", "source": "Name"}
    )
    neuro["ID"] = ["NEURO_" + str(i) for i in range(len(neuro))]

    # Supplement with curated ATC non-neurotoxic reference drugs from DNT benchmark
    dnt_frames = [pd.read_csv(SRC_DIR / fn) for fn in ("dnt_train.csv", "dnt_val.csv", "dnt_test.csv")]
    dnt = pd.concat(dnt_frames, ignore_index=True)
    atc_neg = dnt[dnt["source"] == "ATC_non_neuro_hard"][["smiles", "label", "source"]].rename(
        columns={"label": "Neurotoxicity", "source": "Name"}
    ).copy()
    atc_neg["ID"] = ["ATC_NON_NEURO_" + str(i) for i in range(len(atc_neg))]

    existing_conns = set()
    for smi in neuro["smiles"]:
        try:
            existing_conns.add(standardize_smiles(str(smi)).connectivity_smiles)
        except ValueError:
            pass

    keep_atc = []
    for _, row in atc_neg.iterrows():
        try:
            conn = standardize_smiles(str(row["smiles"])).connectivity_smiles
        except ValueError:
            continue
        if conn not in existing_conns:
            keep_atc.append(row)

    combined = pd.concat([neuro, pd.DataFrame(keep_atc)], ignore_index=True) if keep_atc else neuro
    combined = _apply_gras_safe_anchors(combined, "smiles", "Neurotoxicity")
    return combined, "Curated Neurotoxicity (CTD + Literature + EPA NEURO) + ATC non-neurotoxic drugs + GRAS safe anchors"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoints", nargs="*", default=ALL_ENDPOINTS)
    args = parser.parse_args()
    selected = [ep for ep in ALL_ENDPOINTS if ep in set(args.endpoints)]

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    dart_df, dart_cas_map = _load_dart_tables()

    dev_df = _aggregate_dart_endpoint(
        dart_df,
        dart_cas_map,
        assays={
            "DART, Developmental malformation",
            "Developmental",
            "DART, Developmental landmark",
            "DART, Offspring survival early",
            "DART, Offspring survival late",
        },
        target_col="Developmental toxicity",
        include_fetal_lifestage=True,
    )
    dev_df = _apply_gras_safe_anchors(dev_df, "smiles", "Developmental toxicity")

    repro_dart_df = _aggregate_dart_endpoint(
        dart_df,
        dart_cas_map,
        assays={"DART, Reproductive performance", "Reproductive"},
        target_col="Reproductive toxicity",
        include_fetal_lifestage=False,
    )
    repro_df = _merge_primary_with_unitox(
        repro_dart_df, "infertility_confident_ternary_rating_0_1", "Reproductive toxicity"
    )
    repro_df = _apply_gras_safe_anchors(repro_df, "smiles", "Reproductive toxicity")

    loaders = {
        "Carcinogenicity": _load_carcinogenicity,
        "Cardiotoxicity": _load_cardiotoxicity,
        "Developmental toxicity": lambda: (dev_df, "NICEATM DART In Vivo (Developmental / Fetal) + GRAS safe anchors"),
        "Hepatotoxicity": _load_hepatotoxicity,
        "Nephrotoxicity": _load_nephrotoxicity,
        "Neurotoxicity": _load_neurotoxicity,
        "Reproductive toxicity": lambda: (repro_df, "NICEATM DART In Vivo (Reproductive) + UniTox Infertility + GRAS safe anchors"),
    }

    conflict_rows: list[dict] = []
    endpoint_results: dict[str, dict] = {}
    summary_file = REPORT_DIR / "merged_dataset_preparation_summary.json"
    if summary_file.exists():
        try:
            endpoint_results = json.loads(summary_file.read_text(encoding="utf-8")).get("endpoint_results", {})
        except Exception:
            endpoint_results = {}

    for endpoint in selected:
        raw_df, source_desc = loaders[endpoint]()
        stats = _process_endpoint(
            raw_df,
            smiles_col="smiles",
            endpoint=endpoint,
            source_desc=source_desc,
            id_col="ID",
            name_col="Name",
            conflict_rows=conflict_rows,
        )
        endpoint_results[endpoint] = stats

    conflict_df = pd.DataFrame(
        conflict_rows,
        columns=["connectivity_smiles", "endpoint", "records_in_group", "labels", "IDs", "names"],
    )
    conflict_df.to_csv(REPORT_DIR / "merged_endpoint_label_conflicts.csv", index=False)

    summary = {
        "conflict_pairs": int(len(conflict_df)),
        "endpoint_results": {k: endpoint_results[k] for k in ALL_ENDPOINTS if k in endpoint_results},
        "policy": (
            "All structures standardized via RDKit (salt/counterion stripping to organic parent, "
            "charge neutralization, canonicalization). Invalid SMILES, wildcard/non-organic/metal species, "
            "and parent structures with contradictory labels are excluded without altering labels. "
            "Each endpoint uses dedicated curated toxicology datasets plus verified GRAS safe anchors."
        ),
    }
    summary_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("Prepared selected TOIP endpoint datasets:")
    for ep in selected:
        r = endpoint_results[ep]
        print(
            f"  {ep:24s}: rows={r['rows_saved']}, neg={r['negative_labels']}, "
            f"pos={r['positive_labels']} ({r['positive_rate']*100:.1f}%), conflicts_excluded={r['conflicting_structures_excluded']}"
        )


if __name__ == "__main__":
    main()
