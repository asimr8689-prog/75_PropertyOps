# PropertyOps – Project Report

## 1. Summary

PropertyOps is a medium-sized full-stack platform for managing rental properties. It covers the day-to-day work of a property management office: portfolio setup, tenant onboarding, lease lifecycle, rent tracking, maintenance and inspections, with role-based access for administrators, property managers and tenants.

The scope was kept deliberately controlled. There is no real payment gateway, no messaging, no AI and no microservices.

## 2. Goals and scope

| Requirement | Status in this build |
|---|---|
| Authentication and role-based permissions | Implemented (JWT, three roles, object scoping for tenants) |
| Property, building and rental-unit management | Implemented |
| Tenant registration and assignment to units | Implemented (tenants are assigned to units by creating leases) |
| Lease creation, renewal, expiry and status tracking | Implemented (draft/active/expired/terminated/renewed, overlap checks, expiry command) |
| Rent schedules and payment-record tracking | Implemented (no gateway; manual recording with partial/paid/overdue) |
| Maintenance submission, assignment and progress | Implemented (validated status workflow and progress notes) |
| Property inspection records and notes | Implemented |
| Dashboard: occupancy, leases, rent, maintenance | Implemented (management and tenant views) |
| Search, filtering, pagination, validation, error handling | Implemented on list endpoints; validation in serializers and services |
| Responsive React frontend integrated with the API | Implemented (sidebar layout that collapses on narrow screens) |
| Django ORM, migrations, serializers, service logic, secure passwords, PostgreSQL | Implemented; migrations are hand-written (see section 7) |
| Docker Compose | Configured (db, backend, frontend) |

## 3. Architecture

```
Browser (React SPA, nginx)
        │  JSON over HTTPS, Bearer JWT
        ▼
Django REST Framework (gunicorn)
  ├── accounts    users, roles, permission classes, auth endpoints
  ├── properties  properties, buildings, units
  ├── leasing     tenants, leases, rent charges, payments, services
  ├── maintenance requests, notes, status workflow
  ├── inspections inspection records
  └── dashboard   summary statistics
        │
        ▼
PostgreSQL 16
```

### Design decisions

- **Business rules live in service functions**, not views. `leasing/services.py` and `maintenance/services.py` hold the rules for activation, renewal, expiry, payments and status transitions. Views and the seed command call the same functions, so the rules cannot drift.
- **Derived state is maintained in one place.** Unit occupancy is recalculated by `sync_unit_status` whenever a lease is activated, terminated or expired. Rent charge status is recalculated from the paid amount when a payment is recorded. Managers cannot set a unit to occupied by hand.
- **Ledger safety.** Payments cannot be edited or deleted through the API, and overpayment is rejected. Draft leases can be edited or deleted, but active leases must be renewed or terminated, so history is preserved.
- **Tenant scoping.** Querysets are filtered per role. Tenants see only their own leases, charges, payments, maintenance requests and dashboard summary. Tenants can only report issues for a unit on which they hold an active lease.
- **Permissions by method.** A shared permission class allows any authenticated user to read and only management to write. Administration of users is restricted to administrators. Inspections are restricted to management.
- **Hand-checked status workflow.** Maintenance moves are validated against an explicit transition table, so a request cannot skip from open to resolved without being assigned or worked on.
- **Passwords** are hashed by Django's password framework and validated with the standard password validators.

## 4. Data model (summary)

| Model | Key fields and constraints |
|---|---|
| `User` (custom) | `role` ∈ {administrator, property_manager, tenant} |
| `Property` | name, address, city, manager (FK user) |
| `Building` | property (FK), name, floors; unique per property |
| `Unit` | building (FK), unit_number, bedrooms, bathrooms, base_rent, status; unique per building |
| `Tenant` | optional user (1:1), contact details |
| `Lease` | tenant (FK), unit (FK), start/end dates, monthly_rent, deposit, status, renewed_from (self FK) |
| `RentCharge` | lease (FK), due_date, amount, paid_amount, status; unique per lease and due date |
| `Payment` | charge (FK), amount, paid_on, method, reference, recorded_by |
| `MaintenanceRequest` | unit, reported_by (tenant), title, description, priority, status, assigned_to, resolved_at |
| `MaintenanceNote` | request (FK), author, body, created_at |
| `Inspection` | unit, inspector, inspected_on, overall_condition, summary, notes |

## 5. Key workflows

1. **Onboard a tenant:** register the tenant (optionally with a portal login), create a draft lease for a unit, then activate it. Activation checks for overlapping leases, generates one charge per month across the term, and marks the unit occupied if the lease covers today.
2. **Collect rent:** the charges list shows outstanding amounts and overdue items. Recording a payment updates the charge to partial or paid.
3. **Renew:** renewing an active lease closes it as renewed and creates a new active lease starting the day after, with its own schedule.
4. **Expire:** the `expire_leases` command closes leases whose end date has passed and releases their units.
5. **Maintenance:** a tenant reports an issue for their unit. A manager assigns it, moves it through in-progress and resolved, and adds notes. The tenant can follow progress and add notes to their own requests.

## 6. Test strategy

Backend tests use Django's test runner and DRF's `APITestCase`. They cover:

- authentication (token issue, rejection, `/me`) and role matrix (administrator, manager, tenant access);
- lease lifecycle: schedule generation, overlap rejection, partial and full payment, overpayment rejection, renewal, expiry, termination guard, and the expiry command;
- API scoping: tenants see only their own leases and charges, cannot record payments, and draft-only editing of leases;
- maintenance: tenant reporting for a leased unit only, scoped listing, assignment, valid and invalid transitions, direct status edits blocked, resolution timestamps, and tenant action restrictions;
- dashboard: management occupancy figures and tenant summary contents;
- inspections: management-only access and future-date validation.

Frontend tests (Vitest) cover the query-string builder, money formatting and label helpers.

## 7. Verification status (honest account)

This build was produced in a sandbox without access to the package registries (PyPI and npm). The following was therefore **not** possible in this environment, and should be run before relying on the code:

| Check | Result |
|---|---|
| Python syntax check of all 53 backend `.py` files (`py_compile`) | **Passed** |
| Backend automated tests (39 tests across accounts, leasing, maintenance, dashboard, inspections) | **Written but not executed.** Django and DRF could not be installed in the sandbox. |
| Migrations | **Hand-written** from the model definitions. Not generated or validated by `makemigrations`. Run `python manage.py makemigrations --check --dry-run` to confirm. |
| Frontend syntax check of all JSX/JS files (esbuild transform) | **Passed** |
| Frontend helper logic (`buildQuery`, `formatMoney`, `labelize`) with equivalent assertions under Node | **Passed** |
| Frontend Vitest suite | **Not run** (dependencies not installable) |
| `vite build` production bundle | **Not run** (dependencies not installable) |
| Docker image builds and `docker compose up` | **Not run** (no Docker daemon access in the sandbox) |

**Recommended first run:** `cd backend && DB_ENGINE=sqlite python manage.py makemigrations --check --dry-run && DB_ENGINE=sqlite python manage.py test`, then `cd frontend && npm install && npm test && npm run build`, then `docker compose up --build`.

## 8. Known limitations

- Lease expiry is a management command, not an in-process scheduler. It must be scheduled externally.
- Tenant assignment is done through leases; there is no separate "move tenant to unit" action.
- Payments are manual records. Card payments are recorded after the fact, not processed.
- The Django admin is available but not styled for production; static file serving is not configured for `DJANGO_DEBUG=0`.
- The frontend is built for desktop and tablet widths first; the sidebar collapses to a stacked layout on narrow screens, but the data tables scroll horizontally rather than reflowing.
- JWT tokens are stored in `localStorage`. This is acceptable for a portfolio project; a production system should consider httpOnly cookies.
- Demo credentials are fixed and documented. They must not be used outside local demonstration.

## 9. Future work (out of current scope)

- Scheduled jobs for expiry reminders and overdue notices.
- Document uploads for leases and inspections.
- Tenant-side payment submission with management approval.
- Audit log of status changes beyond the maintenance notes.
