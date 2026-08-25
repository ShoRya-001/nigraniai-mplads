# NigraniAI MPLADS

**Explainable AI risk intelligence for MPLADS monitoring** — SIH 2026 prototype.

## What is real in this prototype
- SQLite relational data store: works, payments, alerts and audit actions
- Seeded synthetic MPLADS-like portfolio (120 works; no real personal or scheme data)
- `IsolationForest` anomaly model over financial and delivery features
- Hybrid risk engine with deterministic mismatch controls and ML anomaly score
- REST API with rescore, alerts, work/case evidence and persistent action endpoints
- Interactive dashboard and role-oriented case workflow

## Run
```bash
cd backend
python app.py
# visit http://localhost:8001
```

## API
| Endpoint | Purpose |
|---|---|
| `GET /api/health` | service/model health |
| `GET /api/overview` | portfolio KPIs |
| `GET /api/alerts?band=critical` | priority alert queue |
| `GET /api/cases/{work_id}` | work, alert, payment and action evidence |
| `GET /api/works` | portfolio master |
| `POST /api/rescore` | rerun hybrid risk pipeline |
| `POST /api/actions/{alert_id}` | persist reviewer action |

## Responsible use
Risk scores are triage indicators—not proof of fraud. The app contains synthetic records, uses human-in-the-loop review, and must integrate only through authorised MoSPI/MPLADS data channels for any real deployment.

## Phase 1 industry rebuild
The legacy `backend/` service remains available only for the current lightweight MVP preview. The new production migration path is under `apps/`:

- `apps/web`: React + TypeScript + Vite dashboard source
- `apps/api`: FastAPI service with generated OpenAPI documentation at `/docs`
- `docker-compose.yml`: PostgreSQL + API local stack (API exposed on port `8002`)

### Run Phase 1
```bash
# API and Postgres
cp .env.example .env   # set non-demo secrets before deployment
docker compose up --build

# Web client (separate terminal)
cd apps/web
npm install
VITE_API_URL=http://localhost:8002 npm run dev
```

Production deployment must use managed secrets, an approved identity provider, TLS, database backups, and authorised data integrations.

## SIH Finals package
- **Demo script:** `docs/SIH_FINALS_DEMO.md`
- **Architecture visual:** `docs/architecture.svg`
- **Deployment guide:** `docs/DEPLOYMENT_GUIDE.md`
- **Synthetic profile-ready data:** generate with `python data/generate_sih_demo_data.py`

The generated datasets include clearly marked, deterministic scenarios for financial-progress mismatch, a duplicate-work candidate, repeated invoice signal and asset-evidence gap. They are synthetic and must never be presented as actual MPLADS records.
