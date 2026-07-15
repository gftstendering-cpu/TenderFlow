# TenderFlow

**Tender Operating System for Modern Bidders**

TenderFlow is a bidder-side tender management SaaS MVP for UAE government, semi-government, and enterprise opportunities. It manages tender intake, bid/no-bid, tasks, checklists, proposal inputs, clarifications, partner quotes, BOQ, approvals, risk review, submissions, and award/contract stages.

## Frontend-only demo mode
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Demo login: `owner@example.com` / `ChangeMe123!`.

Mock mode is the default when `VITE_USE_MOCK` is missing or set to `true`. It does not call the backend. Demo data persists in browser localStorage.

## Backend mode
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Copy `frontend/.env.example` to `frontend/.env.local`, set `VITE_USE_MOCK=false`, then run the frontend. API base defaults to `http://localhost:8000`.

## Create a tenant
Use **Create a company workspace** on the login screen. This works in mock mode and backend mode.

## Reset demo data
In browser developer tools, clear localStorage keys `tenderflow_store` and `tf_auth`, then refresh.

## Reset SQLite
Stop the backend and delete `backend/tenderflow.db`. It will be recreated on the next start.

## Common errors
- **Failed to fetch:** confirm `VITE_USE_MOCK=true` for frontend-only use, or start the backend when set to false.
- **CORS error:** ensure the frontend runs on `http://localhost:5173` or update `CORS_ORIGINS`.
- **Old environment setting:** delete `frontend/.env.local` to return to default mock mode.
- **Backend import failure:** run from `backend` with `PYTHONPATH=.`.

## Security notes
The MVP includes JWT authentication, password hashing, tenant-scoped queries, audit logging, input validation, CORS configuration, and environment-based secrets. Production requires stronger secret management, PostgreSQL, secure object storage, TLS, backups, monitoring, and formal penetration testing.

## IP ownership
This repository is proprietary and confidential. See `LICENSE.md`, `NOTICE.md`, and `docs/IP_PROTECTION.md`. Legal review is required before commercial launch.

## Known limitations
The MVP uses simplified generic workflow records, mock document metadata, basic RBAC readiness rather than complete policy enforcement, and no production AI, billing, email ingestion, object storage, or Word/PDF export.
