
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
import queue
from urllib.parse import quote, unquote
import pandas as pd
from rdkit import Chem
import sys
import os

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


# Project paths
ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
CATALOG_PATH = ROOT / "data" / "compound_catalog.csv"


# Load environment variables
load_dotenv(ROOT / ".env")
sys.path.insert(0, str(SRC))


# Import prediction functions
from chemistry import standardize_smiles
from identify_compound import identify_compound
from predict_ames import predict_ames
from predict_corrosion import predict_corrosion
from predict_dose_exposure import assess_concentration_and_ph
from predict_toip import predict_toip, warmup_toip_artifacts


@asynccontextmanager
async def lifespan(_app: FastAPI):
    warmup_toip_artifacts()
    _load_smiles_name_map()
    try:
        conn = get_db_connection()
        try:
            _DB_POOL.put_nowait(conn)
        except queue.Full:
            conn.close()
    except Exception:
        pass
    yield
    while not _DB_POOL.empty():
        try:
            conn = _DB_POOL.get_nowait()
            if not conn.closed:
                conn.close()
        except Exception:
            break


# Initialize FastAPI
app = FastAPI(
    title="TOIP - Molecular Toxicity Prediction API",
    description=(
        "Machine-learning molecular toxicity prediction API "
        "with MySQL prediction history and local compound search."
    ),
    version="1.3.0",
    lifespan=lifespan,
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request model
class MoleculeRequest(BaseModel):
    smiles: str | None = Field(
        default=None,
        description="Molecule represented as a SMILES string (optional if compound_name is provided)",
    )
    compound_name: str | None = Field(
        default=None,
        description="Optional compound name (used as label or resolved to SMILES if smiles is omitted)",
    )
    dose_mg_per_day: float | None = Field(
        default=None,
        ge=0,
        description="Optional estimated daily exposure dose in mg/day for Margin of Exposure (MoE)",
    )
    body_weight_kg: float | None = Field(
        default=None,
        gt=0,
        description="Optional body weight in kg (defaults to 70 kg)",
    )
    exposure_route: str | None = Field(
        default=None,
        description="Optional exposure route: oral, dermal, or inhalation",
    )
    concentration_percent: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Optional solution concentration (% w/w) for dilution/pH hazard assessment",
    )
    ph: float | None = Field(
        default=None,
        ge=0,
        le=14,
        description="Optional measured/known aqueous pH (0-14)",
    )


# Database connection
def _normalize_database_url(database_url: str) -> str:
    """Ensure special characters in the password portion of DATABASE_URL are percent-encoded."""
    if "://" not in database_url or "@" not in database_url:
        return database_url
    scheme, rest = database_url.split("://", 1)
    userinfo, hostpart = rest.rsplit("@", 1)
    if ":" not in userinfo:
        return database_url
    user, password = userinfo.split(":", 1)
    encoded_password = quote(unquote(password), safe="")
    return f"{scheme}://{user}:{encoded_password}@{hostpart}"


@lru_cache(maxsize=1)
def _load_smiles_name_map() -> dict[str, str]:
    """Build a lookup from raw, canonical, and catalog canonical SMILES to compound_name."""
    mapping: dict[str, str] = {}
    if not CATALOG_PATH.exists():
        return mapping
    try:
        catalog = pd.read_csv(CATALOG_PATH, dtype=str).fillna("")
        for _, row in catalog.iterrows():
            name = row.get("compound_name", "").strip()
            raw_smiles = row.get("smiles", "").strip()
            can_smiles = row.get("canonical_smiles", "").strip()
            if not name or not raw_smiles:
                continue
            mapping.setdefault(raw_smiles, name)
            if can_smiles:
                mapping.setdefault(can_smiles, name)
            mol = Chem.MolFromSmiles(raw_smiles)
            if mol is not None:
                mapping.setdefault(Chem.MolToSmiles(mol), name)
    except (OSError, ValueError, KeyError):
        pass
    return mapping


def _is_in_catalog(smiles: str, canonical_smiles: str | None = None, raw_canonical_smiles: str | None = None) -> bool:
    smiles_map = _load_smiles_name_map()
    return any(
        candidate and candidate in smiles_map
        for candidate in (canonical_smiles, raw_canonical_smiles, smiles)
    )


def resolve_compound_name(
    provided_name: str | None,
    smiles: str,
    canonical_smiles: str | None = None,
    raw_canonical_smiles: str | None = None,
) -> str | None:
    if provided_name and provided_name.strip():
        return provided_name.strip()
    smiles_map = _load_smiles_name_map()
    for candidate in (canonical_smiles, raw_canonical_smiles, smiles):
        if candidate and candidate in smiles_map:
            return smiles_map[candidate]
    return None


def _resolve_request_smiles(request: MoleculeRequest) -> tuple[str, str | None]:
    """Accept direct SMILES or resolve a compound_name to SMILES when SMILES is omitted."""
    smiles = (request.smiles or "").strip()
    provided_name = request.compound_name.strip() if request.compound_name else None

    if smiles:
        return smiles, provided_name

    if not provided_name:
        raise ValueError("Provide a valid SMILES string or a resolvable compound_name.")

    identified = identify_compound(provided_name, limit=5)
    if identified["status"] == "not_found" or not identified["results"]:
        pubchem_err = identified.get("pubchem_error")
        suffix = f" ({pubchem_err})" if pubchem_err else ""
        raise ValueError(
            f"Could not resolve compound name '{provided_name}' to a structure{suffix}. "
            "Please provide a valid SMILES directly."
        )
    if identified["status"] == "ambiguous":
        raise ValueError(
            f"Multiple structures matched '{provided_name}'. Please select an exact match or provide SMILES directly."
        )
    match = next((r for r in identified["results"] if r.get("is_exact_match")), identified["results"][0])
    return match["smiles"], match.get("compound_name") or provided_name


_DB_POOL: queue.LifoQueue[psycopg.Connection] = queue.LifoQueue(maxsize=4)


def get_db_connection():
    database_url = os.getenv("DATABASE_URL", "").strip()
    if database_url:
        return psycopg.connect(_normalize_database_url(database_url))

    return psycopg.connect(
        host=os.getenv("DB_HOST", "db.xxswuzeoivrcflxyufhm.supabase.co"),
        port=int(os.getenv("DB_PORT", "5432")),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        dbname=os.getenv("DB_NAME", "postgres"),
        sslmode=os.getenv("DB_SSLMODE", "require"),
    )


def _run_db_operation(operation):
    """Run a DB callback using a pooled connection, retrying once if a pooled socket is stale."""
    conn = None
    reused = False
    while not _DB_POOL.empty():
        try:
            candidate = _DB_POOL.get_nowait()
            if candidate is not None and not candidate.closed:
                conn = candidate
                reused = True
                break
        except queue.Empty:
            break

    if conn is None:
        conn = get_db_connection()

    try:
        result = operation(conn)
    except (psycopg.OperationalError, psycopg.InterfaceError):
        if not conn.closed:
            try:
                conn.close()
            except Exception:
                pass
        if not reused:
            raise
        conn = get_db_connection()
        try:
            result = operation(conn)
        except Exception:
            if not conn.closed:
                try:
                    conn.rollback()
                    conn.close()
                except Exception:
                    pass
            raise
    except Exception:
        if not conn.closed:
            try:
                conn.rollback()
            except Exception:
                pass
            try:
                _DB_POOL.put_nowait(conn)
            except queue.Full:
                conn.close()
        raise

    if not conn.closed:
        try:
            _DB_POOL.put_nowait(conn)
        except queue.Full:
            conn.close()
    return result


# Save a single prediction, such as Ames
def save_prediction(smiles, result, compound_name=None):
    query = """
        INSERT INTO prediction_history
        (
            compound_name,
            smiles,
            canonical_smiles,
            endpoint,
            prediction,
            positive_probability,
            molecular_formula,
            is_new_compound,
            domain_status
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    reliability = result.get("reliability", {})
    prob_pct = result.get("positive_class_probability_percent")
    molecular_formula = result.get("molecular_info", {}).get("molecular_formula")
    is_new_compound = (
        not reliability.get("in_training_dataset", False)
        if "in_training_dataset" in reliability
        else None
    )
    domain_status = reliability.get("domain_status")
    params = (
        compound_name,
        smiles,
        result["canonical_smiles"],
        result["endpoint"],
        result["prediction"],
        0.0 if prob_pct is None else float(prob_pct),
        molecular_formula,
        is_new_compound,
        domain_status,
    )

    def _op(connection):
        with connection.cursor() as cursor:
            cursor.execute(query, params)
        connection.commit()

    _run_db_operation(_op)


# Save all TOIP endpoint predictions in one transaction
def save_toip_predictions(smiles, result, compound_name=None):
    molecular_formula = result.get("molecular_info", {}).get("molecular_formula")
    domain = result.get("applicability_domain", {})
    is_new_compound = domain.get("is_unseen_compound")
    domain_status = domain.get("domain_status")

    rows = []

    for item in result["predictions"].values():
        prob_pct = item.get("positive_class_probability_percent")
        rows.append(
            (
                compound_name,
                smiles,
                result["canonical_smiles"],
                item["endpoint"],
                item["prediction"],
                0.0 if prob_pct is None else float(prob_pct),
                molecular_formula,
                is_new_compound,
                domain_status,
            )
        )

    dna = result.get("organ_profile", {}).get("dna")
    if dna:
        dna_prob_pct = dna.get("positive_class_probability_percent")
        rows.append(
            (
                compound_name,
                smiles,
                result["canonical_smiles"],
                dna["endpoint"],
                dna["prediction"],
                0.0 if dna_prob_pct is None else float(dna_prob_pct),
                molecular_formula,
                is_new_compound,
                domain_status,
            )
        )

    corr = result.get("corrosivity_prediction")
    if corr:
        corr_prob_pct = corr.get("positive_class_probability_percent")
        corr_domain = corr.get("reliability", {}).get("domain_status") or domain_status
        rows.append(
            (
                compound_name,
                smiles,
                result["canonical_smiles"],
                corr["endpoint"],
                corr["prediction"],
                0.0 if corr_prob_pct is None else float(corr_prob_pct),
                molecular_formula,
                is_new_compound,
                corr_domain,
            )
        )

    if not rows:
        return

    placeholders = ", ".join(["(%s, %s, %s, %s, %s, %s, %s, %s, %s)"] * len(rows))
    query = f"""
        INSERT INTO prediction_history
        (
            compound_name,
            smiles,
            canonical_smiles,
            endpoint,
            prediction,
            positive_probability,
            molecular_formula,
            is_new_compound,
            domain_status
        )
        VALUES {placeholders}
    """
    flat_params = [value for row in rows for value in row]

    def _op(connection):
        with connection.cursor() as cursor:
            cursor.execute(query, flat_params)
        connection.commit()

    _run_db_operation(_op)


# Home endpoint
@app.get("/")
def home():
    return {
        "message": "TOIP API is running",
        "available_endpoints": [
            "/compounds/search",
            "/compounds/identify",
            "/predict/ames",
            "/predict/corrosion",
            "/predict/toip",
            "/history",
            "/health",
        ],
        "documentation": "/docs",
    }


# Health check
@app.get("/health")
def health():
    return {"status": "healthy"}


# Search the local compound catalog
@app.get("/compounds/search")
def search_compounds(q: str, limit: int = 10):
    query = q.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Enter a compound name, CAS number, or SMILES.",
        )

    if limit < 1 or limit > 50:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 50.",
        )

    if not CATALOG_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail="Compound catalog file not found.",
        )

    try:
        catalog = pd.read_csv(
            CATALOG_PATH,
            dtype=str,
        ).fillna("")

        required_columns = {
            "source_id",
            "compound_name",
            "cas_number",
            "smiles",
        }

        if not required_columns.issubset(catalog.columns):
            raise HTTPException(
                status_code=500,
                detail="Compound catalog has an unexpected format.",
            )

        search_term = query.lower()

        matches = catalog[
            catalog["compound_name"].str.lower().str.contains(
                search_term,
                regex=False,
            )
            | catalog["cas_number"].str.lower().str.contains(
                search_term,
                regex=False,
            )
            | catalog["smiles"].str.lower().str.contains(
                search_term,
                regex=False,
            )
        ].head(limit)

        results = matches[
            [
                "source_id",
                "compound_name",
                "cas_number",
                "smiles",
            ]
        ].to_dict(orient="records")

        return {
            "query": query,
            "count": len(results),
            "results": results,
        }

    except HTTPException:
        raise

    except (OSError, ValueError, KeyError) as error:
        raise HTTPException(
            status_code=500,
            detail="Could not read the compound catalog.",
        ) from error


# Identify compound dynamically via local catalog + PubChem PUG REST
@app.get("/compounds/identify")
def identify_compound_endpoint(q: str, limit: int = 8):
    if limit < 1 or limit > 25:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 25.",
        )

    try:
        return identify_compound(q, limit=limit)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error
    except (OSError, RuntimeError) as error:
        raise HTTPException(
            status_code=502,
            detail=str(error),
        ) from error


# Predict Ames genotoxicity
@app.post("/predict/ames")
def predict_ames_endpoint(request: MoleculeRequest):
    try:
        smiles, resolved_input_name = _resolve_request_smiles(request)
        result = predict_ames(smiles)
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    resolved_name = resolve_compound_name(
        resolved_input_name,
        smiles,
        result.get("canonical_smiles"),
        result.get("raw_canonical_smiles"),
    )
    in_catalog = _is_in_catalog(
        smiles,
        result.get("canonical_smiles"),
        result.get("raw_canonical_smiles"),
    )
    result["compound_name"] = resolved_name
    result["in_catalog"] = in_catalog
    result["structure_valid"] = True
    result["applicability_domain_status"] = result.get("reliability", {}).get("domain_status")

    try:
        save_prediction(smiles, result, compound_name=resolved_name)
    except psycopg.Error as error:
        raise HTTPException(
            status_code=503,
            detail=(
                "Prediction completed, but saving to the "
                "database failed."
            ),
        ) from error

    return result


# Predict GHS Skin Corrosion (separate model)
@app.post("/predict/corrosion")
def predict_corrosion_endpoint(request: MoleculeRequest):
    try:
        smiles, resolved_input_name = _resolve_request_smiles(request)
        result = predict_corrosion(smiles)
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    resolved_name = resolve_compound_name(
        resolved_input_name,
        smiles,
        result.get("canonical_smiles"),
        result.get("raw_canonical_smiles"),
    )
    in_catalog = _is_in_catalog(
        smiles,
        result.get("canonical_smiles"),
        result.get("raw_canonical_smiles"),
    )
    result["compound_name"] = resolved_name
    result["in_catalog"] = in_catalog
    result["structure_valid"] = True
    result["applicability_domain_status"] = result.get("reliability", {}).get("domain_status")
    if request.concentration_percent is not None or request.ph is not None:
        std_corr = standardize_smiles(smiles)
        mol_wt = float((result.get("molecular_info") or {}).get("molecular_weight") or 100.0)
        result["concentration_ph_assessment"] = assess_concentration_and_ph(
            std=std_corr,
            mol_wt=mol_wt,
            corrosivity_prediction=result,
            concentration_percent=request.concentration_percent,
            ph=request.ph,
        )

    try:
        save_prediction(smiles, result, compound_name=resolved_name)
    except psycopg.Error as error:
        raise HTTPException(
            status_code=503,
            detail=(
                "Prediction completed, but saving to the "
                "database failed."
            ),
        ) from error

    return result


# Predict the unified TOIP profile
@app.post("/predict/toip")
def predict_toip_endpoint(request: MoleculeRequest):
    try:
        smiles, resolved_input_name = _resolve_request_smiles(request)
        result = predict_toip(
            smiles,
            dose_mg_per_day=request.dose_mg_per_day,
            body_weight_kg=request.body_weight_kg,
            exposure_route=request.exposure_route,
            concentration_percent=request.concentration_percent,
            ph=request.ph,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    resolved_name = resolve_compound_name(
        resolved_input_name,
        smiles,
        result.get("canonical_smiles"),
        result.get("raw_canonical_smiles"),
    )
    in_catalog = _is_in_catalog(
        smiles,
        result.get("canonical_smiles"),
        result.get("raw_canonical_smiles"),
    )
    result["compound_name"] = resolved_name
    result["in_catalog"] = in_catalog
    result["structure_valid"] = True
    result["applicability_domain_status"] = result.get("applicability_domain", {}).get("domain_status")
    result["ames_prediction"] = result.get("organ_profile", {}).get("dna")

    try:
        save_toip_predictions(smiles, result, compound_name=resolved_name)
    except psycopg.Error as error:
        raise HTTPException(
            status_code=503,
            detail=(
                "Prediction completed, but saving to the "
                "database failed."
            ),
        ) from error

    return result


# Retrieve recent prediction history
@app.get("/history")
def get_prediction_history():
    try:
        def _op(connection):
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        compound_name,
                        smiles,
                        canonical_smiles,
                        endpoint,
                        prediction,
                        positive_probability,
                        molecular_formula,
                        is_new_compound,
                        domain_status,
                        created_at
                    FROM prediction_history
                    ORDER BY id DESC
                    LIMIT 100
                    """
                )
                return cursor.fetchall()

        rows = _run_db_operation(_op)

        for row in rows:
            if row["created_at"] is not None:
                row["created_at"] = row["created_at"].isoformat()
            if row["positive_probability"] is not None:
                row["positive_probability"] = float(row["positive_probability"])

        return {
            "count": len(rows),
            "history": rows,
        }

    except psycopg.Error as error:
        raise HTTPException(
            status_code=503,
            detail="Could not retrieve prediction history.",
        ) from error


# Clear all prediction history
@app.delete("/history")
def clear_prediction_history():
    try:
        def _op(connection):
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM prediction_history")
                deleted_count = cursor.rowcount
            connection.commit()
            return deleted_count

        deleted_count = _run_db_operation(_op)

        return {
            "message": "Prediction history cleared.",
            "deleted_count": deleted_count,
        }

    except psycopg.Error as error:
        raise HTTPException(
            status_code=503,
            detail="Could not clear prediction history.",
        ) from error
