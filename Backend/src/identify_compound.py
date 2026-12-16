"""Compound lookup via local catalog (optional) and PubChem PUG REST name-to-SMILES resolver."""

import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

import pandas as pd
from rdkit import Chem

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "data" / "compound_catalog.csv"

PUBCHEM_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"


def _canonicalize_smiles(smiles: str) -> str | None:
    if not smiles:
        return None
    mol = Chem.MolFromSmiles(smiles.strip())
    if mol is None or mol.GetNumAtoms() == 0:
        return None
    return Chem.MolToSmiles(mol)


def _looks_like_smiles(query: str) -> str | None:
    """Return canonical SMILES if query is explicitly a structured SMILES (not a plain single-word name)."""
    q = query.strip()
    if not q or " " in q:
        return None
    smiles_markers = set("=#()[]@+-.0123456789/\\")
    if not (any(ch in smiles_markers for ch in q) or (q.upper() != q and q.lower() != q and len(q) <= 6)):
        return None
    return _canonicalize_smiles(q)


def _search_local_catalog(query: str, limit: int = 8) -> list[dict]:
    if not CATALOG_PATH.exists():
        return []

    catalog = pd.read_csv(CATALOG_PATH, dtype=str).fillna("")
    cleaned = query.strip()
    term = cleaned.lower()
    if not term:
        return []

    query_canonical = _canonicalize_smiles(cleaned)

    exact_mask = (
        (catalog["compound_name"].str.strip().str.lower() == term)
        | (catalog["cas_number"].str.strip().str.lower() == term)
        | (catalog["smiles"].str.strip() == cleaned)
    )
    if query_canonical and "canonical_smiles" in catalog.columns:
        exact_mask = exact_mask | (catalog["canonical_smiles"].str.strip() == query_canonical)

    # Partial matching is restricted to compound_name and cas_number so short SMILES like "CCO"
    # do not match arbitrary unrelated compounds containing "cco" as a SMILES substring.
    partial_mask = (
        catalog["compound_name"].str.lower().str.contains(term, regex=False)
        | catalog["cas_number"].str.lower().str.contains(term, regex=False)
    )

    exact_df = catalog[exact_mask]
    partial_df = catalog[partial_mask & ~exact_mask]
    combined = pd.concat([exact_df, partial_df], ignore_index=True).head(limit)

    items: list[dict] = []
    for _, row in combined.iterrows():
        raw_smiles = row.get("smiles", "").strip()
        canonical = _canonicalize_smiles(raw_smiles) or raw_smiles
        if not canonical:
            continue
        is_exact = (
            row.get("compound_name", "").strip().lower() == term
            or row.get("cas_number", "").strip().lower() == term
            or row.get("smiles", "").strip() == cleaned
            or (
                query_canonical is not None
                and row.get("canonical_smiles", "").strip() == query_canonical
            )
        )
        items.append(
            {
                "source": "catalog",
                "cid": None,
                "source_id": row.get("source_id", ""),
                "compound_name": row.get("compound_name", "").strip(),
                "iupac_name": None,
                "molecular_formula": None,
                "molecular_weight": None,
                "cas_number": row.get("cas_number", "").strip() or None,
                "smiles": canonical,
                "in_catalog": True,
                "is_exact_match": bool(is_exact),
            }
        )
    return items


def _fetch_pubchem_by_name(query: str, limit: int = 5) -> list[dict]:
    encoded = quote(query.strip(), safe="")
    url = (
        f"{PUBCHEM_BASE}/compound/name/{encoded}/property/"
        "CanonicalSMILES,ConnectivitySMILES,IsomericSMILES,"
        "IUPACName,MolecularFormula,MolecularWeight,Title/JSON"
    )
    req = Request(url, headers={"User-Agent": "TOIP-Toxicity-Predictor/1.0"})

    try:
        with urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except HTTPError as err:
        if err.code == 404:
            return []
        raise RuntimeError(f"PubChem lookup failed with HTTP {err.code}.") from err
    except (URLError, TimeoutError, json.JSONDecodeError) as err:
        raise RuntimeError("PubChem service is currently unreachable.") from err

    props = payload.get("PropertyTable", {}).get("Properties", [])
    items: list[dict] = []

    for entry in props[:limit]:
        raw_smiles = (
            entry.get("CanonicalSMILES")
            or entry.get("ConnectivitySMILES")
            or entry.get("SMILES")
            or entry.get("IsomericSMILES")
            or ""
        )
        canonical = _canonicalize_smiles(raw_smiles)
        if not canonical:
            continue

        title = (entry.get("Title") or "").strip()
        iupac = (entry.get("IUPACName") or "").strip() or None
        display_name = title or query.strip()

        items.append(
            {
                "source": "pubchem",
                "cid": entry.get("CID"),
                "source_id": f"CID:{entry.get('CID')}" if entry.get("CID") else "",
                "compound_name": display_name,
                "iupac_name": iupac,
                "molecular_formula": entry.get("MolecularFormula"),
                "molecular_weight": (
                    round(float(entry["MolecularWeight"]), 2)
                    if entry.get("MolecularWeight") is not None
                    else None
                ),
                "cas_number": None,
                "smiles": canonical,
                "in_catalog": False,
                "is_exact_match": display_name.lower() == query.strip().lower(),
            }
        )

    return items


def identify_compound(query: str, limit: int = 8) -> dict:
    cleaned = query.strip()
    if not cleaned:
        raise ValueError("Enter a chemical name, CAS number, or SMILES.")

    catalog_hits = _search_local_catalog(cleaned, limit=limit)
    exact_catalog = [item for item in catalog_hits if item.get("is_exact_match")]

    # If the user entered an explicit SMILES string in the search box and it's not an exact catalog match,
    # recognize it directly rather than returning unrelated partial name matches or failing lookup.
    direct_smiles = _looks_like_smiles(cleaned)
    if direct_smiles and not exact_catalog:
        return {
            "query": cleaned,
            "status": "found",
            "count": 1,
            "results": [
                {
                    "source": "direct_smiles",
                    "cid": None,
                    "source_id": "",
                    "compound_name": "",
                    "iupac_name": None,
                    "molecular_formula": None,
                    "molecular_weight": None,
                    "cas_number": None,
                    "smiles": direct_smiles,
                    "in_catalog": False,
                    "is_exact_match": True,
                }
            ],
            "pubchem_error": None,
        }

    pubchem_hits: list[dict] = []
    pubchem_error: str | None = None

    if not exact_catalog:
        try:
            pubchem_hits = _fetch_pubchem_by_name(cleaned, limit=limit)
        except RuntimeError as err:
            pubchem_error = str(err)

    seen_smiles: set[str] = set()
    merged: list[dict] = []

    for item in [*catalog_hits, *pubchem_hits]:
        smi = item["smiles"]
        if smi in seen_smiles:
            if item["source"] == "pubchem":
                for existing in merged:
                    if existing["smiles"] == smi:
                        existing["iupac_name"] = existing["iupac_name"] or item["iupac_name"]
                        existing["molecular_formula"] = (
                            existing["molecular_formula"] or item["molecular_formula"]
                        )
                        existing["molecular_weight"] = (
                            existing["molecular_weight"] or item["molecular_weight"]
                        )
                        existing["cid"] = existing["cid"] or item["cid"]
                        break
            continue
        seen_smiles.add(smi)
        merged.append(item)

    merged = merged[:limit]

    if not merged:
        status = "not_found"
    elif len(merged) == 1 or any(item.get("is_exact_match") for item in merged):
        status = "found"
    else:
        status = "ambiguous"

    return {
        "query": cleaned,
        "status": status,
        "count": len(merged),
        "results": merged,
        "pubchem_error": pubchem_error,
    }
