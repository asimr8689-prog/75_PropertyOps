# PropertyOps

A full-stack property and rental management platform for administrators, property managers and tenants.

- **Frontend:** React 18 + JavaScript (Vite), React Router
- **Backend:** Python 3.12, Django 5.1, Django REST Framework, JWT auth (SimpleJWT)
- **Database:** PostgreSQL 16
- **Deployment:** Docker Compose (database, API, static frontend served by nginx)

No real payment gateway is included. Rent payments are recorded manually by management.

## Features

| Area | What it does |
|---|---|
| Authentication | JWT login with refresh; hashed passwords; role-based permissions |
| Roles | Administrator (users + everything), Property Manager (operations), Tenant (own data only) |
| Portfolio | Properties, buildings and rental units; unit status (available / occupied / under maintenance) |
| Tenants | Registration, optional portal login, shows current unit |
| Leases | Draft → activate → renew / terminate / expire; overlap protection; expiry command |
| Rent | Monthly schedule generated on activation; manual payments with partial/paid status; overdue detection |
| Maintenance | Tenant issue reports tied to their leased unit; assignment; validated status workflow; progress notes |
| Inspections | Inspection records with condition and notes (management only) |
| Dashboard | Occupancy, lease status, rent collected/outstanding/overdue, maintenance by status |
| Querying | Search, filters and pagination (`?page=`, `?page_size=` up to 100) on list endpoints |

## Quick start (Docker)

```bash
cp .env.example .env          # then edit secrets for anything beyond local demo use
docker compose up --build
```

- Frontend: http://localhost:8080
- API: http://localhost:8000/api/
- Django admin: http://localhost:8000/admin/

On first start the backend runs migrations and loads demo data.

### Demo accounts

| Username | Role | Password |
|---|---|---|
| `admin` | Administrator | `DemoPass123!` |
| `manager` | Property Manager | `DemoPass123!` |
| `technician` | Property Manager (maintenance) | `DemoPass123!` |
| `ayesha` | Tenant (Harbor View, unit A-101) | `DemoPass123!` |
| `bilal` | Tenant (Harbor View, unit A-201) | `DemoPass123!` |
| `hina` | Tenant (Garden Court, unit G-01) | `DemoPass123!` |

## Running without Docker (local development)

Backend (SQLite is used when `DB_ENGINE=sqlite`):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DB_ENGINE=sqlite
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Frontend:

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

Set `VITE_API_URL` if the API is not at `http://localhost:8000/api`.

## Running the tests

```bash
# Backend (uses SQLite via DB_ENGINE=sqlite)
cd backend
DB_ENGINE=sqlite python manage.py test

# Frontend unit tests
cd frontend
npm install
npm test
```

## Operations

- **Expire leases daily:** `python manage.py expire_leases` marks active leases past their end date as expired and frees their units. Schedule it with cron or a task scheduler (for example, `docker compose exec backend python manage.py expire_leases`).
- **Migrations:** `python manage.py migrate`. To confirm the models and migrations agree: `python manage.py makemigrations --check --dry-run`.

## API overview

All endpoints except the token endpoints require `Authorization: Bearer <access>`.

| Endpoint | Methods | Notes |
|---|---|---|
| `/api/auth/token/` | POST | `{username, password}` → `{access, refresh}` |
| `/api/auth/token/refresh/` | POST | `{refresh}` → `{access}` |
| `/api/auth/me/` | GET | Current user and role |
| `/api/users/` | CRUD | Administrators only |
| `/api/properties/`, `/api/buildings/`, `/api/units/` | CRUD | Management writes; tenants read their own units |
| `/api/tenants/` | CRUD | Optional `username` + `password` creates a portal login |
| `/api/leases/` | CRUD | Drafts editable/deletable; `POST {id}/activate/`, `{id}/renew/`, `{id}/terminate/` |
| `/api/rent-charges/` | GET | Generated schedule; filters `lease`, `status`, `overdue=1` |
| `/api/payments/` | GET, POST | Record payments; no edit or delete (ledger integrity) |
| `/api/maintenance/` | GET, POST, PATCH | Status via `{id}/update-status/`, owner via `{id}/assign/`, notes via `{id}/notes/` |
| `/api/inspections/` | CRUD | Management only |
| `/api/dashboard/` | GET | Management summary, or the tenant's own summary |

## Project layout

```
75_PropertyOps/
├── backend/
│   ├── config/          Django settings, root URLs, WSGI
│   ├── core/            Shared pagination and the seed_demo command
│   ├── accounts/        Custom user with roles, permissions, auth endpoints
│   ├── properties/      Property, building and unit models and APIs
│   ├── leasing/         Tenants, leases, rent charges, payments, services, expire_leases command
│   ├── maintenance/     Maintenance requests, notes, status workflow
│   ├── inspections/     Inspection records
│   ├── dashboard/       Summary statistics
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/api/         HTTP client with token refresh; query helpers and tests
│   ├── src/auth/        Auth context and session restore
│   ├── src/components/  Layout and shared UI components
│   ├── src/pages/       One page per feature
│   ├── Dockerfile       Multi-stage build served by nginx
│   └── nginx.conf
├── docker-compose.yml
├── .env.example
└── PROJECT_REPORT.md
```

## Configuration

See `.env.example`. Important settings:

- `DJANGO_SECRET_KEY`: set a long random value outside local development.
- `DJANGO_DEBUG=0` and `DJANGO_ALLOWED_HOSTS`: required for any non-local deployment.
- `CORS_ALLOWED_ORIGINS`: must include the frontend origin.
- `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS`: token lifetimes.
