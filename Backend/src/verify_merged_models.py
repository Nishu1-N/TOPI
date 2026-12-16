
from pathlib import Path
import json
import joblib

ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = ROOT / "models"

ENDPOINTS = [
    "carcinogenicity",
    "cardiotoxicity",
    "developmental_toxicity",
    "hepatotoxicity",
    "nephrotoxicity",
    "neurotoxicity",
    "reproductive_toxicity",
]

all_ok = True

for key in ENDPOINTS:
    model_path = MODEL_DIR / f"{key}_model.joblib"
    columns_path = MODEL_DIR / f"{key}_feature_columns.json"
    config_path = MODEL_DIR / f"{key}_model_config.json"

    print(f"\nChecking: {key}")

    for path in [model_path, columns_path, config_path]:
        if not path.exists():
            print(f"  MISSING: {path.name}")
            all_ok = False

    if not all(
        path.exists()
        for path in [model_path, columns_path, config_path]
    ):
        continue

    model = joblib.load(model_path)

    with open(columns_path, encoding="utf-8") as f:
        columns = json.load(f)

    with open(config_path, encoding="utf-8") as f:
        config = json.load(f)

    print(f"  Model loaded: {type(model).__name__}")
    print(f"  Feature columns: {len(columns)}")
    print(f"  Model expects: {model.n_features_in_}")
    print(f"  Training rows: {config['training_rows']}")

    if len(columns) != model.n_features_in_:
        print("  ERROR: Feature count mismatch!")
        all_ok = False
    else:
        print("  PASS")

print("\n" + ("ALL MODELS VERIFIED" if all_ok else "CHECK ERRORS ABOVE"))
