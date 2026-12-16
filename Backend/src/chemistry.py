"""Shared chemical validation, standardization, feature extraction, and hazard scope utilities."""

from dataclasses import dataclass
from pathlib import Path
import pickle
from typing import Any, Callable

import numpy as np
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import Descriptors, MACCSkeys, rdFingerprintGenerator, rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize
from rdkit.Chem.Scaffolds import MurckoScaffold

RDLogger.DisableLog("rdApp.*")

MORGAN_RADIUS = 2
MORGAN_N_BITS = 2048
MACCS_N_BITS = 167

_MORGAN_GENERATOR = rdFingerprintGenerator.GetMorganGenerator(
    radius=MORGAN_RADIUS,
    fpSize=MORGAN_N_BITS,
)
_UNCHARGER = rdMolStandardize.Uncharger()

DESCRIPTOR_FUNCTIONS: list[tuple[str, Any]] = [
    ("MolWt", Descriptors.MolWt),
    ("MolLogP", Descriptors.MolLogP),
    ("TPSA", Descriptors.TPSA),
    ("HBD", Descriptors.NumHDonors),
    ("HBA", Descriptors.NumHAcceptors),
    ("RotatableBonds", Descriptors.NumRotatableBonds),
    ("RingCount", Descriptors.RingCount),
    ("HeavyAtomCount", Descriptors.HeavyAtomCount),
    ("FractionCSP3", Descriptors.FractionCSP3),
]

FEATURE_COLUMNS: list[str] = (
    [f"FP_{i}" for i in range(MORGAN_N_BITS)]
    + [f"MACCS_{i}" for i in range(MACCS_N_BITS)]
    + [name for name, _ in DESCRIPTOR_FUNCTIONS]
)

# Common non-parent counterions, hydrates, and pharmaceutical salt fragments
# (canonical uncharged SMILES) used to distinguish salts from true mixtures.
_COMMON_COUNTERIONS = {
    "O",  # hydrate
    "Cl",  # hydrochloride
    "Br",  # hydrobromide
    "I",  # hydroiodide
    "F",  # hydrofluoride
    "N",  # ammonia
    "[Na+]",
    "[K+]",
    "[Li+]",
    "[Ca+2]",
    "[Mg+2]",
    "[Zn+2]",
    "[Fe+2]",
    "[Fe+3]",
    "O=S(=O)(O)O",  # sulfate / bisulfate
    "O=P(O)(O)O",  # phosphate
    "O=[N+]([O-])O",  # nitrate
    "CC(=O)O",  # acetate
    "O=C(O)O",  # carbonate / bicarbonate
    "O=C(O)C(=O)O",  # oxalate
    "O=C(O)CCC(=O)O",  # succinate
    "O=C(/C=C/C(=O)O)O",  # fumarate
    "O=C(/C=C\\C(=O)O)O",  # maleate
    "O=C(O)C=CC(=O)O",  # maleate/fumarate (non-isomeric)
    "O=C(O)CC(O)(CC(=O)O)C(=O)O",  # citrate
    "O=C(O)C(O)C(O)C(=O)O",  # tartrate
    "CS(=O)(=O)O",  # mesylate
    "Cc1ccc(S(=O)(=O)O)cc1",  # tosylate
    "O=S(=O)(O)c1ccccc1",  # besylate
    "O=C(O)C(F)(F)F",  # trifluoroacetate
}

_ORGANIC_NONMETALS = {1, 5, 6, 7, 8, 9, 14, 15, 16, 17, 35, 53}
_METAL_METALLOID_NUMS = {
    3, 4, 11, 12, 13, 19, 20, 22, 23, 24, 25, 26, 27, 28, 29, 30,
    31, 32, 33, 34, 38, 40, 42, 46, 47, 48, 49, 50, 51, 52, 56,
    74, 78, 79, 80, 81, 82, 83,
}

# General SMARTS for non-carbon reactive/corrosive classes (no compound names)
_INORGANIC_OXOACID_SMARTS = Chem.MolFromSmarts("[S,P,N,Cl,Br,I](=[O])([OX2H1])")
_HYDROXIDE_SMARTS = Chem.MolFromSmarts("[OX2H1-]")


@dataclass(frozen=True)
class StandardizedStructure:
    raw_smiles: str
    raw_canonical_smiles: str
    canonical_smiles: str
    connectivity_smiles: str
    mol: Chem.Mol
    raw_mol: Chem.Mol
    fragment_count: int
    was_salt_stripped: bool
    is_multi_component_mixture: bool
    has_carbon: bool
    heavy_atom_count: int
    contains_metal_or_metalloid: bool
    is_inorganic_or_minimal: bool
    is_organic_small_molecule: bool


def _has_carbon(mol: Chem.Mol) -> bool:
    return any(atom.GetAtomicNum() == 6 for atom in mol.GetAtoms())


def _uncharge_copy(mol: Chem.Mol) -> Chem.Mol:
    copy_mol = Chem.Mol(mol)
    try:
        uncharged = _UNCHARGER.uncharge(copy_mol)
        Chem.SanitizeMol(uncharged)
        return uncharged
    except Exception:
        return copy_mol


def standardize_smiles(smiles: str) -> StandardizedStructure:
    """Validate, parse, strip counterions/salts, neutralize, and canonicalize a SMILES string."""
    if not isinstance(smiles, str) or not smiles.strip():
        raise ValueError("SMILES cannot be empty.")

    cleaned = smiles.strip()
    if any(ch in cleaned for ch in ("\n", "\r", "\t")):
        raise ValueError("Invalid SMILES: multiline or tabbed input is not allowed.")

    raw_mol = Chem.MolFromSmiles(cleaned)
    if raw_mol is None or raw_mol.GetNumAtoms() == 0:
        raise ValueError("Invalid SMILES. Please check the chemical structure input.")

    raw_canonical = Chem.MolToSmiles(raw_mol, canonical=True)
    frags = Chem.GetMolFrags(raw_mol, asMols=True, sanitizeFrags=True)
    fragment_count = len(frags)

    organic_frags = [f for f in frags if _has_carbon(f)]

    was_salt_stripped = False
    is_multi_component_mixture = False

    if fragment_count > 1 and organic_frags:
        # Neutralize each fragment to test against common pharmaceutical counterions/solvents
        non_counterion_organic = []
        for frag in organic_frags:
            ufrag = _uncharge_copy(frag)
            non_iso = Chem.MolToSmiles(ufrag, isomericSmiles=False, canonical=True)
            if non_iso not in _COMMON_COUNTERIONS:
                non_counterion_organic.append(ufrag)

        candidates = non_counterion_organic if non_counterion_organic else [
            _uncharge_copy(f) for f in organic_frags
        ]
        # Flag mixtures containing >=2 distinct substantial organic components
        distinct_large = {
            Chem.MolToSmiles(c, isomericSmiles=False, canonical=True)
            for c in candidates
            if c.GetNumHeavyAtoms() >= 3
        }
        is_multi_component_mixture = len(distinct_large) > 1

        parent_mol = max(
            candidates,
            key=lambda m: (m.GetNumHeavyAtoms(), m.GetNumAtoms(), Descriptors.MolWt(m)),
        )
        was_salt_stripped = True
    elif fragment_count > 1 and not organic_frags:
        # Purely inorganic multi-fragment salts (e.g., [Na+].[Cl-], hydrates) remain inorganic
        parent_mol = raw_mol
    else:
        parent_mol = _uncharge_copy(raw_mol)

    canonical_smiles = Chem.MolToSmiles(parent_mol, isomericSmiles=True, canonical=True)
    connectivity_smiles = Chem.MolToSmiles(parent_mol, isomericSmiles=False, canonical=True)

    has_carbon = _has_carbon(parent_mol)
    heavy_atoms = int(parent_mol.GetNumHeavyAtoms())
    atomic_nums = {atom.GetAtomicNum() for atom in parent_mol.GetAtoms()}
    contains_metal_or_metalloid = bool(atomic_nums & _METAL_METALLOID_NUMS)

    # Organic small-molecule QSAR domain requires carbon, >=2 heavy atoms, and reasonable MW
    mol_wt = float(Descriptors.MolWt(parent_mol))
    is_inorganic_or_minimal = (not has_carbon) or (heavy_atoms < 2)
    is_organic_small_molecule = (
        has_carbon
        and heavy_atoms >= 2
        and mol_wt <= 1500.0
        and not contains_metal_or_metalloid
    )

    return StandardizedStructure(
        raw_smiles=cleaned,
        raw_canonical_smiles=raw_canonical,
        canonical_smiles=canonical_smiles,
        connectivity_smiles=connectivity_smiles,
        mol=parent_mol,
        raw_mol=raw_mol,
        fragment_count=fragment_count,
        was_salt_stripped=was_salt_stripped,
        is_multi_component_mixture=is_multi_component_mixture,
        has_carbon=has_carbon,
        heavy_atom_count=heavy_atoms,
        contains_metal_or_metalloid=contains_metal_or_metalloid,
        is_inorganic_or_minimal=is_inorganic_or_minimal,
        is_organic_small_molecule=is_organic_small_molecule,
    )


def get_morgan_fingerprint(mol: Chem.Mol):
    return _MORGAN_GENERATOR.GetFingerprint(mol)


def build_feature_matrix(feature_row: dict[str, float], feature_columns: list[str]) -> np.ndarray:
    """Build a (1, n_features) float32 feature matrix without DataFrame overhead."""
    return np.array(
        [[feature_row.get(col, 0.0) for col in feature_columns]],
        dtype=np.float32,
    )


def optimize_loaded_model_for_inference(model: Any) -> Any:
    """Set n_jobs=1 recursively on fitted sklearn estimators to avoid 1-row thread overhead."""
    visited: set[int] = set()

    def _walk(obj: Any) -> None:
        if obj is None:
            return
        obj_id = id(obj)
        if obj_id in visited:
            return
        visited.add(obj_id)

        if hasattr(obj, "n_jobs"):
            try:
                obj.n_jobs = 1
            except Exception:
                pass

        for attr in ("calibrated_classifiers_", "estimators_", "transformers_"):
            children = getattr(obj, attr, None)
            if children is not None:
                for child in children:
                    if isinstance(child, tuple):
                        for item in child:
                            _walk(item)
                    else:
                        _walk(child)

        for attr in ("estimator", "base_estimator", "steps", "transformers"):
            val = getattr(obj, attr, None)
            if val is not None:
                if isinstance(val, list):
                    for item in val:
                        if isinstance(item, tuple):
                            for sub in item:
                                _walk(sub)
                        else:
                            _walk(item)
                else:
                    _walk(val)

    _walk(model)
    return model


def _source_signature(source_paths: list[Path]) -> list[tuple[str, int, int]]:
    sig: list[tuple[str, int, int]] = []
    for path in source_paths:
        if path.exists():
            st = path.stat()
            sig.append((str(path.name), int(st.st_mtime_ns), int(st.st_size)))
        else:
            sig.append((str(path.name), -1, -1))
    return sig


def load_domain_fingerprints_cached(
    cache_name: str,
    source_paths: list[Path],
    builder_fn: Callable[[], tuple[set[str], list[Any]]],
) -> tuple[set[str], list[Any]]:
    """Load or build and disk-cache applicability domain SMILES sets and Morgan fingerprints."""
    cache_dir = Path(__file__).resolve().parents[1] / "data" / ".cache"
    cache_path = cache_dir / f"{cache_name}.pkl"
    sig = _source_signature(source_paths)

    if cache_path.exists():
        try:
            with cache_path.open("rb") as fh:
                payload = pickle.load(fh)
            if payload.get("sig") == sig:
                canonical_set = payload["canonical_set"]
                fps = [DataStructs.ExplicitBitVect(raw) for raw in payload["fps_bytes"]]
                return canonical_set, fps
        except Exception:
            pass

    canonical_set, fps = builder_fn()
    try:
        cache_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "sig": sig,
            "canonical_set": canonical_set,
            "fps_bytes": [fp.ToBinary() for fp in fps],
        }
        tmp_path = cache_path.with_suffix(".tmp")
        with tmp_path.open("wb") as fh:
            pickle.dump(payload, fh, protocol=pickle.HIGHEST_PROTOCOL)
        tmp_path.replace(cache_path)
    except Exception:
        pass

    return canonical_set, fps


def extract_features(mol: Chem.Mol) -> dict[str, float]:
    """Extract 2048 Morgan bits + 167 MACCS keys + 9 physicochemical descriptors."""
    fp = _MORGAN_GENERATOR.GetFingerprint(mol)
    bits = np.zeros(MORGAN_N_BITS, dtype=np.int8)
    DataStructs.ConvertToNumpyArray(fp, bits)

    maccs = MACCSkeys.GenMACCSKeys(mol)
    maccs_bits = np.zeros(MACCS_N_BITS, dtype=np.int8)
    DataStructs.ConvertToNumpyArray(maccs, maccs_bits)

    features: dict[str, float] = {f"FP_{i}": int(bits[i]) for i in range(MORGAN_N_BITS)}
    for i in range(MACCS_N_BITS):
        features[f"MACCS_{i}"] = int(maccs_bits[i])
    for name, fn in DESCRIPTOR_FUNCTIONS:
        features[name] = float(fn(mol))
    return features


def get_molecular_info(mol: Chem.Mol, feature_row: dict[str, float] | None = None) -> dict[str, Any]:
    feats = feature_row if feature_row is not None else extract_features(mol)
    return {
        "molecular_formula": rdMolDescriptors.CalcMolFormula(mol),
        "molecular_weight": round(float(feats["MolWt"]), 2),
        "logp": round(float(feats["MolLogP"]), 2),
        "tpsa": round(float(feats["TPSA"]), 2),
        "hbd": int(feats["HBD"]),
        "hba": int(feats["HBA"]),
        "rotatable_bonds": int(feats["RotatableBonds"]),
        "ring_count": int(feats["RingCount"]),
        "heavy_atom_count": int(feats["HeavyAtomCount"]),
    }


def compute_scaffold_group(mol: Chem.Mol, connectivity_smiles: str) -> str:
    """Return Bemis-Murcko scaffold SMILES, or deterministic acyclic key by connectivity."""
    scaffold = MurckoScaffold.MurckoScaffoldSmiles(mol=mol, includeChirality=False)
    if not scaffold:
        return f"ACYCLIC_{connectivity_smiles}"
    return scaffold


def assess_structural_hazard_notices(std: StandardizedStructure) -> list[dict[str, str]]:
    """Generate general structure-based scope and hazard distinction notices (never name-based)."""
    notices: list[dict[str, str]] = []
    mol = std.mol

    if not std.has_carbon:
        # Inorganic mineral acids (oxoacids or simple binary hydrogen halides like HCl/HBr/HI/HF)
        is_oxoacid = _INORGANIC_OXOACID_SMARTS is not None and mol.HasSubstructMatch(_INORGANIC_OXOACID_SMARTS)
        is_binary_halide_acid = (
            std.fragment_count == 1
            and std.heavy_atom_count == 1
            and mol.GetAtomWithIdx(0).GetAtomicNum() in {9, 17, 35, 53}
            and mol.GetAtomWithIdx(0).GetFormalCharge() == 0
        )
        is_caustic_hydroxide = _HYDROXIDE_SMARTS is not None and std.raw_mol.HasSubstructMatch(_HYDROXIDE_SMARTS)

        if is_oxoacid or is_binary_halide_acid:
            notices.append({
                "category": "corrosivity_scope_warning",
                "title": "Potential Acute Corrosivity / Strong Acid Hazard (Outside Model Scope)",
                "message": (
                    "Structure matches an inorganic mineral acid motif. Strong acids can cause severe "
                    "acute chemical burns, tissue corrosion, and pH-mediated injury depending on concentration "
                    "and exposure route. TOIP does NOT include a corrosivity, irritation, or acute lethality "
                    "endpoint; negative systemic organ-toxicity scores must NOT be interpreted as safety."
                ),
            })
        elif is_caustic_hydroxide:
            notices.append({
                "category": "corrosivity_scope_warning",
                "title": "Potential Caustic Alkali / Corrosivity Hazard (Outside Model Scope)",
                "message": (
                    "Structure contains an inorganic hydroxide motif. Strong bases can cause severe acute "
                    "corrosive tissue injury not assessed by TOIP's systemic organ-toxicity models."
                ),
            })

    if std.contains_metal_or_metalloid:
        notices.append({
            "category": "metal_scope_warning",
            "title": "Metal / Metalloid Species Outside Organic QSAR Domain",
            "message": (
                "Contains metal or metalloid atoms. 2D organic Morgan fingerprints and lipophilicity "
                "descriptors do not reliably model inorganic ion speciation, redox chemistry, bioaccumulation, "
                "or heavy-metal toxicity/carcinogenicity."
            ),
        })

    if std.is_inorganic_or_minimal and not std.contains_metal_or_metalloid:
        notices.append({
            "category": "inorganic_domain_warning",
            "title": "Inorganic or Minimal-Atom Species Outside QSAR Domain",
            "message": (
                "Compound lacks organic carbon scaffolds or has fewer than 2 heavy atoms. "
                "Models trained on organic small molecules cannot reliably predict toxicity for inorganic "
                "or minimal-atom species; toxicity strongly depends on dose, concentration, and exposure route."
            ),
        })

    if std.was_salt_stripped and not std.is_multi_component_mixture:
        notices.append({
            "category": "salt_standardization_info",
            "title": "Salt / Counterion Standardized to Organic Parent",
            "message": (
                f"Multi-fragment salt/hydrate standardized to parent structure ({std.canonical_smiles}) "
                "for consistent QSAR feature generation. Counterion-specific effects (e.g., pH or solubility) "
                "are not modeled separately."
            ),
        })
    elif std.is_multi_component_mixture:
        notices.append({
            "category": "mixture_warning",
            "title": "Multi-Component Organic Mixture Detected",
            "message": (
                f"Input contains multiple organic components; predictions reflect only the largest "
                f"component ({std.canonical_smiles}) and do not account for mixture interactions."
            ),
        })

    return notices
