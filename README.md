# AgriMarket Intelligence

AgriMarket Intelligence is a modular monolithic platform for agricultural market intelligence, buyer linkage, and lot-based trading.

## Tech stack
- Frontend: React + Vite
- Mobile: React Native + Expo
- Backend: FastAPI + SQLAlchemy + Alembic
- Database: PostgreSQL
- ML: scikit-learn, XGBoost, Pandas, NumPy
- Auth: JWT

## Repository structure
- apps/web: React web application
- apps/mobile: React Native mobile app
- packages/shared: shared contracts and validations
- backend: FastAPI application
- data: raw/processed datasets and sample data
- notebooks: ML exploratory notebooks and model experiments
- docs: architecture and product docs
- infra: deployment and docker config

## Quick start

### 1. Backend
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
set DATABASE_URL=postgresql://postgres:postgres@localhost:5432/agrimarket
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Frontend web
```powershell
npm install
npm run dev --workspace apps/web
```

### 3. Database migration
```powershell
alembic -c backend/alembic.ini revision --autogenerate -m "initial_schema"
alembic -c backend/alembic.ini upgrade head
```

## MVP roadmap
- Farmer market intelligence
- Buyer demand management and lot discovery
- Quality checks and lot grading
- Price forecasting and market comparison
- Transaction and payment tracking
- Grievance and notification workflows

## Notes
The project intentionally focuses on a modular monolith to keep the first release easy to operate while allowing future growth across states, crops, FPOs, and buyer ecosystems.
