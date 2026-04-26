# BetaTrax

A multi-tenant defect tracking SaaS built with Django and Django REST Framework. Each customer (tenant) gets a fully isolated PostgreSQL schema for their data, while sharing a single codebase and database.

---

## Getting Started

### Prerequisites
- Python 3.12
- Conda
- PostgreSQL 14+

### Installation

1. **Clone the repository**

   ~~~bash
   git clone https://github.com/eric021129/COMP-3297-BetaTrax.git
   cd COMP-3297-BetaTrax/BetaTrax
   ~~~

2. **Create and activate a conda environment**

   ~~~bash
   conda create --name betaTrax python=3.12
   conda activate betaTrax
   ~~~

3. **Install dependencies**

   ~~~bash
   pip install -r requirements.txt
   ~~~

   Or, manually:

   ~~~bash
   pip install django djangorestframework django-tenants psycopg2-binary drf-spectacular coverage
   ~~~

4. **Set up PostgreSQL**

   Connect as the `postgres` superuser:

   ~~~bash
   sudo -u postgres psql        # Linux/Mac
   psql -U postgres             # Windows (SQL Shell)
   ~~~

   Create a database user and database, then grant CREATEDB privilege (required for running tests):

   ~~~sql
   CREATE USER username WITH PASSWORD 'password';
   CREATE DATABASE databasename WITH OWNER username;
   ALTER USER username CREATEDB;
   \q
   ~~~

   Update `betatrax/settings.py` `DATABASES` block with these credentials.

5. **Configure subdomains for local testing**

   Add the following lines to your hosts file so tenant subdomains resolve to your local machine:

   - **Linux/Mac:** `/etc/hosts`
   - **Windows:** `C:\Windows\System32\drivers\etc\hosts` (open Notepad as Administrator)

   ~~~
   127.0.0.1 tenant1.localhost
   127.0.0.1 tenant2.localhost
   ~~~

   *(Modern Windows often resolves `*.localhost` automatically, but adding the lines is safe.)*

6. **Run shared migrations (creates the public schema)**

   ~~~bash
   python manage.py migrate_schemas --shared
   ~~~

7. **Create a superuser** (one is sufficient — works across all tenants since auth is shared)

   ~~~bash
   python manage.py createsuperuser
   ~~~

8. **Create the public tenant and the first real tenant**

   ~~~bash
   python manage.py shell
   ~~~

   In the Python shell:

   ~~~python
   from customers.models import Client, Domain

   # Public tenant (required by django-tenants)
   public = Client(schema_name='public', name='Public Tenant')
   public.save()
   Domain.objects.create(domain='localhost', tenant=public, is_primary=True)

   # First real tenant
   t1 = Client(schema_name='tenant1', name='Tenant One')
   t1.save()  # auto-creates the schema and runs all TENANT_APPS migrations into it
   Domain.objects.create(domain='tenant1.localhost', tenant=t1, is_primary=True)

   exit()
   ~~~

9. **Start the server**

   ~~~bash
   python manage.py runserver
   ~~~

10. **Access tenant admin and API**

    - http://tenant1.localhost:8000/admin/
    - http://tenant1.localhost:8000

11. **(Optional) Create a second tenant** to demonstrate multi-tenant isolation

    ~~~bash
    python manage.py shell
    ~~~

    ~~~python
    from customers.models import Client, Domain
    t2 = Client(schema_name='tenant2', name='Tenant Two')
    t2.save()
    Domain.objects.create(domain='tenant2.localhost', tenant=t2, is_primary=True)
    exit()
    ~~~

    URLs for the second tenant:
    - http://tenant2.localhost:8000/admin/
    - http://tenant2.localhost:8000

---

## Running Tests

The project includes 22 automated tests covering all 17 API endpoint methods and the Developer Effectiveness classification (with 100% statement and branch coverage).

~~~bash
python manage.py test defects
~~~

Expected output: `Ran 22 tests in X.XXs   OK`

### Coverage Report

To verify code coverage on the developer effectiveness classification:

~~~bash
coverage run --branch --source=defects.services manage.py test defects
coverage report -m
coverage html
~~~

Open `htmlcov/index.html` to view the detailed coverage report.

---

## API Documentation

Full OpenAPI 3.0 schema is available in `betatrax_api.yaml`.

To view it interactively:
1. Open [Swagger Editor](https://editor.swagger.io/)
2. File → Import file → select `betatrax_api.yaml`

---

## REST API Guide

Base URL: `http://tenant1.localhost:8000` (replace `tenant1` with your tenant domain).

### Authentication

This project uses **Token-based authentication** (Django REST Framework `authtoken`).

1. Log in via `POST /auth/login/` with your username and password
2. You will receive a token in the response
3. Include the token in the `Authorization` header for all subsequent requests:

~~~text
Authorization: Token <your_token_here>
~~~

If the token is missing or invalid, the API returns `401 Unauthorized` or `403 Forbidden`.

### Roles

| Role | Who |
|---|---|
| Product Owner | Evaluates, accepts, rejects, resolves, reopens defects. Creates and manages products. |
| Developer | Assigns, fixes, and marks defects as cannot reproduce. |
| Tester | Submits defect reports. |

Users and roles are created via the Django admin panel at `http://tenant1.localhost:8000/admin/`.

---

### Defect Lifecycle

~~~
NEW → OPEN → ASSIGNED → FIXED → RESOLVED
                  ↓
            CANNOT REPRODUCE

NEW → REJECTED
NEW → DUPLICATE

FIXED → REOPEN  (PO reopens — recorded against the developer who fixed it)
~~~

### Valid Enum Values

Status values:
- NEW
- OPEN
- ASSIGNED
- FIXED
- RESOLVED
- REJECTED
- DUPLICATE
- CANNOT REPRODUCE
- REOPEN

Severity values:
- LOW
- MINOR
- MAJOR
- CRIT

Priority values:
- LOW
- MEDIUM
- HIGH
- CRIT

---

## Endpoints

### Multi-tenant Endpoint Usage

- Endpoint paths are the same for every tenant.
- Tenant context is selected by domain/host, not by URL path prefix.
- Log in on each tenant domain separately and use that tenant's token for subsequent calls.

Examples:
- `http://tenant1.localhost:8000/products/`
- `http://tenant2.localhost:8000/products/`

If you test against `127.0.0.1`, include a Host header:

~~~bash
curl -H "Host: tenant1.localhost" http://127.0.0.1:8000/products/
curl -H "Host: tenant2.localhost" http://127.0.0.1:8000/products/
~~~

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | /auth/login/ | Log in and receive an auth token |

### Product Endpoints

| Method | Endpoint | Who | Description |
|---|---|---|---|
| GET | /products/ | PO, Developer | List all products |
| POST | /products/create/ | PO | Create a new product |

### Defect Endpoints

| Method | Endpoint | Who | Description |
|---|---|---|---|
| POST | /defects/submit/ | Tester | Submit a new defect (status set to NEW) |
| GET | /defects/ | PO, Developer | List all defects |
| GET | /defects/\<status\>/ | PO, Developer | List defects filtered by status |
| PATCH | /defects/\<id\>/accept/ | PO | NEW → OPEN (requires severity and priority) |
| PATCH | /defects/\<id\>/reject/ | PO | NEW → REJECTED (requires reason) |
| PATCH | /defects/\<id\>/duplicate/ | PO | NEW → DUPLICATE (requires parent_defect_id) |
| PATCH | /defects/\<id\>/assign/ | Developer | OPEN → ASSIGNED |
| PATCH | /defects/\<id\>/fix/ | Developer | ASSIGNED → FIXED (only assigned developer) |
| PATCH | /defects/\<id\>/cannot-reproduce/ | Developer | ASSIGNED → CANNOT REPRODUCE (only assigned developer) |
| PATCH | /defects/\<id\>/resolve/ | PO | FIXED → RESOLVED |
| PATCH | /defects/\<id\>/reopen/ | PO | FIXED → REOPEN (recorded against the fixing developer) |

### Comment Endpoints

| Method | Endpoint | Who | Description |
|---|---|---|---|
| GET | /defects/\<id\>/comments/ | PO, Developer | List all comments on a defect in chronological order |
| POST | /defects/\<id\>/comments/ | PO, Developer | Add a comment to a defect |

### Developer Effectiveness Endpoint (Sprint 3)

| Method | Endpoint | Who | Description |
|---|---|---|---|
| GET | /developers/\<developer_id\>/effectiveness/ | Authenticated | Classify a developer's effectiveness based on the ratio of reopened to fixed defects |

The classification returns one of:
- `"Insufficient data"` — fewer than 20 fixes
- `"Good"` — ratio < 1/32
- `"Fair"` — ratio < 1/8
- `"Poor"` — otherwise

---

## Request Examples

### 1. Login

~~~http
POST /auth/login/
Content-Type: application/json

{
    "username": "alice",
    "password": "password123"
}
~~~

Response:
~~~json
{
    "token": "abc123...",
    "role": "product_owner"
}
~~~

### 2. Create a Product (Product Owner)

~~~http
POST /products/create/
Authorization: Token <token>
Content-Type: application/json

{
    "product_id": "P-100",
    "name": "My App",
    "version": "1.0"
}
~~~

### 3. Submit a Defect (Tester)

~~~http
POST /defects/submit/
Authorization: Token <token>
Content-Type: application/json

{
    "product_id": "P-100",
    "version": "1.0",
    "title": "Login button not responding",
    "description": "Clicking the login button does nothing",
    "steps": "1. Go to login page 2. Enter credentials 3. Click login",
    "tester_email": "tester@test.com"
}
~~~

### 4. Accept a Defect (Product Owner)

~~~http
PATCH /defects/10/accept/
Authorization: Token <token>
Content-Type: application/json

{
    "severity": "MAJOR",
    "priority": "HIGH"
}
~~~

### 5. Reject a Defect (Product Owner)

~~~http
PATCH /defects/10/reject/
Authorization: Token <token>
Content-Type: application/json

{
    "reason": "Cannot reproduce in supported environment"
}
~~~

### 6. Mark as Duplicate (Product Owner)

~~~http
PATCH /defects/10/duplicate/
Authorization: Token <token>
Content-Type: application/json

{
    "parent_defect_id": 3
}
~~~

### 7. Assign a Defect (Developer)

~~~http
PATCH /defects/10/assign/
Authorization: Token <token>
~~~

### 8. Fix a Defect (Developer)

~~~http
PATCH /defects/10/fix/
Authorization: Token <token>
~~~

### 9. Mark as Cannot Reproduce (Developer)

~~~http
PATCH /defects/10/cannot-reproduce/
Authorization: Token <token>
~~~

### 10. Resolve a Defect (Product Owner)

~~~http
PATCH /defects/10/resolve/
Authorization: Token <token>
~~~

### 11. Reopen a Defect (Product Owner)

~~~http
PATCH /defects/10/reopen/
Authorization: Token <token>
~~~

### 12. Add a Comment (Product Owner or Developer)

~~~http
POST /defects/10/comments/
Authorization: Token <token>
Content-Type: application/json

{
    "text": "Investigated and confirmed the issue exists on version 1.0"
}
~~~

### 13. List Comments on a Defect

~~~http
GET /defects/10/comments/
Authorization: Token <token>
~~~

### 14. Get Developer Effectiveness

~~~http
GET /developers/D001/effectiveness/
Authorization: Token <token>
~~~

Response:
~~~json
{
    "developer_id": "D001",
    "classification": "Good"
}
~~~

---

## Response Codes

| Code | Meaning |
|---|---|
| 200 | Success |
| 201 | Created |
| 400 | Bad request (missing or invalid fields) |
| 401 | Unauthorized (missing token) |
| 403 | Forbidden (wrong role or not associated with product) |
| 404 | Not found |
| 405 | Method not allowed |

---

## Notes

- Users (Product Owner, Developer, Tester) and their product associations must be created via the Django admin panel before using role-based endpoints.
- Email notifications are sent to the Tester on every status change if a `tester_email` was provided on submission.
- For duplicate defects, testers of linked duplicates are also notified when the parent defect's status changes.
- Emails are configured via Django's `send_mail` — set up `EMAIL_BACKEND` in `settings.py` accordingly.
- The Developer Effectiveness metric is computed from immutable event logs (`DefectFixEvent` and `DefectReopenEvent`), preserving historical attribution even when defects are reassigned between developers.