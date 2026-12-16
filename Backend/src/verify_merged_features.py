
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from chemistry import FEATURE_COLUMNS  # noqa: E402

DATA_DIR = ROOT / "data"

ENDPOINTS = [
    "Carcinogenicity",
    "Cardiotoxicity",
    "Developmental toxicity",
    "Hepatotoxicity",
    "Nephrotoxicity",
    "Neurotoxicity",
    "Reproductive toxicity",
]

print("ENDPOINT FEATURE VERIFICATION")
print("-" * 85)

all_passed = True

for endpoint in ENDPOINTS:
    key = endpoint.lower().replace(" ", "_")
    filepath = DATA_DIR / f"merged_{key}_features.csv"

    df = pd.read_csv(filepath)

    missing_values = int(df.isna().sum().sum())
    invalid_labels = sorted(
        set(df[endpoint].dropna().unique()) - {0, 1}
    )

    checks_passed = (
        len(df.columns) == len(FEATURE_COLUMNS) + 1
        and missing_values == 0
        and len(df) > 0
        and not invalid_labels
    )

    all_passed = all_passed and checks_passed

    print(f"\nEndpoint: {endpoint}")
    print(f"Rows: {len(df)}")
    print(f"Feature columns: {len(df.columns) - 1}")
    print(f"Missing values: {missing_values}")
    print(f"Label counts:\n{df[endpoint].value_counts().sort_index()}")
    print(f"Status: {'PASS' if checks_passed else 'CHECK FAILED'}")

print("\n" + "-" * 85)
print("FINAL RESULT:", "ALL CHECKS PASSED" if all_passed else "CHECKS FAILED")
