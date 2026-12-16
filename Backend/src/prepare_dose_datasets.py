"""Curate LD50 (Zhu/TDC) and NOAEL (EFSA OpenFoodTox + EPA ToxRefDB) datasets with shared RDKit features and scaffold splits."""

from pathlib import Path
import json
import re
import sys

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from chemistry import (  # noqa: E402
    FEATURE_COLUMNS,
    compute_scaffold_group,
    extract_features,
    standardize_smiles,
)

DATA_DIR = ROOT / "data"
REPORT_DIR = ROOT / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42
_EXCEL_HEX_RE = re.compile(r"_x([0-9A-Fa-f]{4})_")


def _decode_efsa(val) -> str:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return ""
    s = str(val)
    if "_x" in s:
        s = _EXCEL_HEX_RE.sub(lambda m: chr(int(m.group(1), 16)), s)
    return s.strip()


def _pick_scaffold_split(X: pd.DataFrame, y: np.ndarray, groups: np.ndarray, n_splits: int = 5):
    """Select an 80/20 scaffold-separated split stratified across target quantiles."""
    bins = pd.qcut(y, q=min(5, len(np.unique(y))), labels=False, duplicates="drop")
    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=RANDOM_STATE)
    target_mean = float(np.mean(y))
    splits = list(sgkf.split(X, bins, groups))
    return min(
        splits,
        key=lambda sp: abs(len(sp[1]) / len(y) - 0.20) + 0.1 * abs(float(np.mean(y[sp[1]])) - target_mean),
    )


def _featurize_and_split(df: pd.DataFrame, target_col: str, prefix: str) -> dict:
    feat_rows: list[dict] = []
    meta_rows: list[dict] = []

    for _, row in df.iterrows():
        smi = str(row["canonical_smiles"])
        std = standardize_smiles(smi)
        feats = extract_features(std.mol)
        feats[target_col] = float(row[target_col])
        feat_rows.append(feats)
        meta_rows.append(
            {
                "canonical_smiles": std.canonical_smiles,
                "connectivity_smiles": std.connectivity_smiles,
                "scaffold_group": compute_scaffold_group(std.mol, std.connectivity_smiles),
                target_col: float(row[target_col]),
                "source": str(row.get("source", "")),
            }
        )

    feat_df = pd.DataFrame(feat_rows)[FEATURE_COLUMNS + [target_col]]
    meta_df = pd.DataFrame(meta_rows)

    groups_arr = meta_df["scaffold_group"].to_numpy()
    y_arr = feat_df[target_col].to_numpy(dtype=float)
    train_idx, test_idx = _pick_scaffold_split(feat_df[FEATURE_COLUMNS], y_arr, groups_arr)

    overlap = set(groups_arr[train_idx]).intersection(set(groups_arr[test_idx]))
    if overlap:
        raise RuntimeError(f"Scaffold leakage detected for {prefix}: {len(overlap)}")

    feat_df.to_csv(DATA_DIR / f"{prefix}_features.csv", index=False)
    feat_df.iloc[train_idx].reset_index(drop=True).to_csv(DATA_DIR / f"{prefix}_train.csv", index=False)
    feat_df.iloc[test_idx].reset_index(drop=True).to_csv(DATA_DIR / f"{prefix}_test.csv", index=False)
    meta_df.to_csv(DATA_DIR / f"{prefix}_model_ready.csv", index=False)
    meta_df.iloc[train_idx].reset_index(drop=True).to_csv(DATA_DIR / f"{prefix}_train_meta.csv", index=False)
    meta_df.iloc[test_idx].reset_index(drop=True).to_csv(DATA_DIR / f"{prefix}_test_meta.csv", index=False)

    return {
        "prefix": prefix,
        "target_col": target_col,
        "total_molecules": int(len(feat_df)),
        "train_molecules": int(len(train_idx)),
        "test_molecules": int(len(test_idx)),
        "test_fraction": round(float(len(test_idx) / len(feat_df)), 4),
        "scaffold_overlap": 0,
        "target_min": round(float(y_arr.min()), 4),
        "target_max": round(float(y_arr.max()), 4),
        "target_mean": round(float(y_arr.mean()), 4),
        "target_std": round(float(y_arr.std()), 4),
    }


def prepare_ld50() -> tuple[pd.DataFrame, dict]:
    raw_df = pd.read_csv(DATA_DIR / "tdc_ld50_zhu.csv")
    records = []
    excluded_invalid = 0
    excluded_non_organic = 0

    for _, row in raw_df.iterrows():
        raw_smi = "" if pd.isna(row.get("SMILES")) else str(row["SMILES"])
        y_val = pd.to_numeric(row.get("Y"), errors="coerce")
        if pd.isna(y_val):
            continue
        try:
            std = standardize_smiles(raw_smi)
        except ValueError:
            excluded_invalid += 1
            continue
        if not std.is_organic_small_molecule:
            excluded_non_organic += 1
            continue
        records.append(
            {
                "connectivity_smiles": std.connectivity_smiles,
                "canonical_smiles": std.canonical_smiles,
                "pLD50": float(y_val),
                "source": "TDC_LD50_Zhu",
            }
        )

    clean_df = pd.DataFrame(records)
    agg_df = (
        clean_df.groupby("connectivity_smiles", as_index=False)
        .agg(
            canonical_smiles=("canonical_smiles", "first"),
            pLD50=("pLD50", "median"),
            source=("source", "first"),
        )
        .reset_index(drop=True)
    )
    audit = {
        "raw_rows": int(len(raw_df)),
        "excluded_invalid_smiles": excluded_invalid,
        "excluded_non_organic": excluded_non_organic,
        "unique_organic_molecules": int(len(agg_df)),
    }
    return agg_df, audit


def _build_cas_smiles_map(sc_df: pd.DataFrame) -> dict[str, str]:
    cas_map: dict[str, str] = {}
    for _, row in sc_df.dropna(subset=["smiles"]).iterrows():
        cas = _decode_efsa(row.get("CASNumber"))
        smi = _decode_efsa(row.get("smiles"))
        if cas and smi:
            cas_map.setdefault(cas, smi)

    for path, cas_col, smi_col in [
        (DATA_DIR / "compound_catalog.csv", "cas_number", "smiles"),
        (DATA_DIR / "toip_step1_merged_dataset.csv", "CAS", "SMILES"),
    ]:
        if not path.exists():
            continue
        df = pd.read_csv(path, dtype=str)
        for _, row in df.dropna(subset=[cas_col, smi_col]).iterrows():
            cas = str(row[cas_col]).strip()
            smi = str(row[smi_col]).strip()
            if cas and smi and cas not in cas_map:
                cas_map[cas] = smi

    cache_path = DATA_DIR / "toxrefdb_cas_smiles_cache.json"
    if cache_path.exists():
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        for cas, smi in cached.items():
            if cas and smi and cas not in cas_map:
                cas_map[cas] = smi

    return cas_map


def prepare_noael() -> tuple[pd.DataFrame, dict]:
    sc_df = pd.read_excel(DATA_DIR / "SubstanceCharacterisation_KJ_2023.xlsx")
    sc_df["Sub"] = sc_df["Substance"].map(_decode_efsa)
    sc_df["smiles_decoded"] = sc_df["smiles"].map(_decode_efsa)
    sub_to_smi = (
        sc_df[sc_df["smiles_decoded"] != ""]
        .drop_duplicates("Sub")
        .set_index("Sub")["smiles_decoded"]
        .to_dict()
    )
    cas_to_smi = _build_cas_smiles_map(sc_df)

    rp_df = pd.read_excel(DATA_DIR / "ReferencePoints_KJ_2023.xlsx")
    rp_df["Sub"] = rp_df["Substance"].map(_decode_efsa)
    rp_df["Endpoint_clean"] = rp_df["Endpoint"].map(_decode_efsa)
    rp_df["Route_clean"] = rp_df["Route"].map(_decode_efsa).str.lower()
    rp_df["unit_clean"] = rp_df["unit"].map(_decode_efsa)
    rp_df["qual_clean"] = rp_df["qualifier"].map(_decode_efsa)
    rp_df["val_num"] = pd.to_numeric(rp_df["value"], errors="coerce")

    unit_factors = {
        "mg/kg bw/day": 1.0,
        "µg/kg bw/day": 0.001,
        "ug/kg bw/day": 0.001,
        "g/kg bw/day": 1000.0,
    }
    valid_routes = {"not reported", ""}

    efsa_rows = rp_df[
        (rp_df["Endpoint_clean"] == "NOAEL")
        & (rp_df["qual_clean"].isin(["=", "ca."]))
        & (rp_df["unit_clean"].isin(unit_factors.keys()))
        & (rp_df["val_num"] > 0)
        & (rp_df["Route_clean"].str.startswith("oral") | rp_df["Route_clean"].isin(valid_routes))
    ].copy()

    records: list[dict] = []
    efsa_used = 0
    tr_used = 0
    excluded_non_organic = 0
    excluded_invalid = 0

    for _, row in efsa_rows.iterrows():
        raw_smi = sub_to_smi.get(row["Sub"], "")
        if not raw_smi:
            continue
        try:
            std = standardize_smiles(raw_smi)
        except ValueError:
            excluded_invalid += 1
            continue
        if not std.is_organic_small_molecule:
            excluded_non_organic += 1
            continue
        mg_kg_day = float(row["val_num"]) * unit_factors[row["unit_clean"]]
        if not (1e-5 <= mg_kg_day <= 1e5):
            continue
        records.append(
            {
                "connectivity_smiles": std.connectivity_smiles,
                "canonical_smiles": std.canonical_smiles,
                "log10_NOAEL": float(np.log10(mg_kg_day)),
                "source": "EFSA_OpenFoodTox",
            }
        )
        efsa_used += 1

    tr_df = pd.read_excel(DATA_DIR / "toxrefdb_chemical_pods.xlsx")
    tr_df["pod_clean"] = tr_df["pod_type"].astype(str).str.strip().str.lower()
    tr_df["qual_clean"] = tr_df["qualifier"].astype(str).str.strip().str.strip("'")
    tr_df["val_num"] = pd.to_numeric(tr_df["mg_kg_day_value"], errors="coerce")
    tr_rows = tr_df[
        (tr_df["pod_clean"] == "noael")
        & (tr_df["qual_clean"] == "=")
        & (tr_df["val_num"] > 0)
    ]

    for _, row in tr_rows.iterrows():
        cas = str(row.get("casrn", "")).strip()
        raw_smi = cas_to_smi.get(cas, "")
        if not raw_smi:
            continue
        try:
            std = standardize_smiles(raw_smi)
        except ValueError:
            excluded_invalid += 1
            continue
        if not std.is_organic_small_molecule:
            excluded_non_organic += 1
            continue
        mg_kg_day = float(row["val_num"])
        if not (1e-5 <= mg_kg_day <= 1e5):
            continue
        records.append(
            {
                "connectivity_smiles": std.connectivity_smiles,
                "canonical_smiles": std.canonical_smiles,
                "log10_NOAEL": float(np.log10(mg_kg_day)),
                "source": "EPA_ToxRefDB",
            }
        )
        tr_used += 1

    clean_df = pd.DataFrame(records)
    agg_df = (
        clean_df.groupby("connectivity_smiles", as_index=False)
        .agg(
            canonical_smiles=("canonical_smiles", "first"),
            log10_NOAEL=("log10_NOAEL", "median"),
            source=("source", lambda s: "+".join(sorted(set(s)))),
        )
        .reset_index(drop=True)
    )
    audit = {
        "efsa_study_rows_used": efsa_used,
        "toxrefdb_study_rows_used": tr_used,
        "excluded_invalid_smiles": excluded_invalid,
        "excluded_non_organic": excluded_non_organic,
        "unique_organic_molecules": int(len(agg_df)),
    }
    return agg_df, audit


def main():
    ld50_df, ld50_audit = prepare_ld50()
    ld50_split_stats = _featurize_and_split(ld50_df, "pLD50", "ld50")

    noael_df, noael_audit = prepare_noael()
    noael_split_stats = _featurize_and_split(noael_df, "log10_NOAEL", "noael")

    summary = {
        "ld50": {"audit": ld50_audit, "split": ld50_split_stats},
        "noael": {"audit": noael_audit, "split": noael_split_stats},
    }
    (REPORT_DIR / "dose_dataset_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
