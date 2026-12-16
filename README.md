# TOIP — Toxicity and Organ Impact Prediction

Full-stack molecular toxicity & multi-organ impact prediction web platform featuring a FastAPI + RDKit/XGBoost/scikit-learn ML backend and a React + TypeScript + Three.js 3D anatomical visualization dashboard.

## Features

- **7 Organ & Toxicity Endpoints:** Hepatotoxicity, Cardiotoxicity, Nephrotoxicity, Neurotoxicity, Carcinogenicity, Developmental Toxicity, and Reproductive Toxicity
- **Ames Mutagenicity Screening:** Dedicated genotoxicity prediction with applicability-domain checks and confidence calibration
- **Interactive 3D Human Anatomy & Molecule Viewer:** Built with Three.js (`GLTFLoader` + `DRACOLoader`) rendering realistic human anatomy (`Brain`, `Lungs`, `Heart`, `Liver`, `Stomach`, `Kidneys`, `Intestines`) with organ highlighting and 360° camera controls (`Front`, `Side`, `Back`, `Top`, Play/Pause, Reset)
- **Dose, Route, Concentration & pH Context:** Oral / dermal / inhalation context and corrosive/skin-irritation estimation

## Repository Structure

```text
TOIP/
├── Backend/
│   ├── main.py                  # FastAPI server & inference API
│   ├── requirements.txt         # Python dependencies
│   ├── src/                     # Chemistry standardization, training & prediction modules
│   ├── models/                  # Endpoint JSON configs (trained .joblib files gitignored)
│   ├── reports/                 # Evaluation summaries & benchmark reports
│   └── data/compound_catalog.csv
└── Frontend/
    ├── src/                     # React + TypeScript UI & Three.js components
    ├── public/models/anatomy/   # Z-Anatomy GLB assets (Draco-compressed)
    ├── public/draco/gltf/       # Local Three.js Draco WASM decoder
    └── package.json
```

## Setup

### 1. Backend (FastAPI + ML Pipeline)

```bash
cd Backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Create `Backend/.env` with your PostgreSQL connection string if using persistent analysis history (optional — in-memory fallback is supported), then prepare datasets and train endpoint models using the scripts in `Backend/src/` (`prepare_merged_dataset.py`, `split_merged_datasets.py`, `generate_merged_features.py`, `train_merged_models.py`, `train_final_ames_model.py`, `train_dose_models.py`, `train_corrosion_model.py`).

Start the API server:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend (React + Vite + Three.js)

```bash
cd Frontend
npm install
npm run dev
```

Open `http://localhost:5173/` in your browser.
