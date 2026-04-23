# BetaTrax

A defect tracking system built with Django and Django REST Framework.

---

## Getting Started

### Prerequisites
- Python 3.12
- Conda

### Installation

1. Clone the repository

~~~bash
git clone https://github.com/eric021129/COMP-3297-BetaTrax.git
cd COMP-3297-BetaTrax/BetaTrax
~~~

2. Create and activate a conda environment

~~~bash
conda create --name betaTrax python=3.12
conda activate betaTrax
~~~

3. Install dependencies

~~~bash
conda install anaconda::django conda-forge::djangorestframework
pip install djangorestframework django-pgschemas django-tenants
# in case you don't have postgresql installed install with: sudo apt install postgresql
~~~

4. Postgresql databse creation
~~~bash
sudo -u postgres psql
CREATE USER username WITH PASSWORD 'password';
CREATE DATABASE databasename WITH OWNER username;
~~~
5. Run shared migrations (fresh DB bootstrap)

~~~bash
python manage.py migrate_schemas --shared
~~~

6. Create first tenant (schema + domain)

~~~bash
python manage.py create_sample_tenant --schema tenant1 --name "Tenant One" --domain tenant1.localhost
~~~

7. Create tenant admin user

~~~bash
python manage.py create_tenant_superuser --schema tenant1 --username admin1 --email admin1@example.com
~~~

8. Start the server

~~~bash
python manage.py runserver
~~~

9. Access tenant admin and API
- http://tenant1.localhost:8000/admin/
- http://tenant1.localhost:8000

10. (Optional) Create a second tenant

~~~bash
python manage.py create_sample_tenant --schema tenant2 --name "Tenant Two" --domain tenant2.localhost
python manage.py create_tenant_superuser --schema tenant2 --username admin2 --email admin2@example.com
~~~

Use these URLs for the second tenant:
- http://tenant2.localhost:8000/admin/
- http://tenant2.localhost:8000

---

## REST API Guide

Base URL: `http://tenant1.localhost:8000` (replace tenant1 with your tenant domain)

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

FIXED → OPEN (reopen)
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
- Log in on each tenant domain separately and use that tenant token for subsequent calls.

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

Tenant host examples:

| Tenant 1 | Tenant 2 |
|---|---|
| `POST http://tenant1.localhost:8000/auth/login/` | `POST http://tenant2.localhost:8000/auth/login/` |

### Product Endpoints

| Method | Endpoint | Who | Description |
|---|---|---|---|
| GET | /products/ | PO, Developer | List all products |
| POST | /products/create/ | PO | Create a new product |

Tenant host examples:

| Tenant 1 | Tenant 2 |
|---|---|
| `GET http://tenant1.localhost:8000/products/` | `GET http://tenant2.localhost:8000/products/` |
| `POST http://tenant1.localhost:8000/products/create/` | `POST http://tenant2.localhost:8000/products/create/` |

### Defect Endpoints

| Method | Endpoint | Who | Description |
|---|---|---|---|
| POST | /defects/submit/ | Tester | Submit a new defect (status set to NEW) |
| GET | /defects/ | PO, Developer | List all defects. Optional `?status=` filter |
| GET | /defects/\<status\>/ | PO, Developer | List defects filtered by status |
| PATCH | /defects/\<id\>/accept/ | PO | NEW → OPEN (requires severity and priority) |
| PATCH | /defects/\<id\>/reject/ | PO | NEW → REJECTED (requires reason) |
| PATCH | /defects/\<id\>/duplicate/ | PO | NEW → DUPLICATE (requires parent_defect_id) |
| PATCH | /defects/\<id\>/assign/ | Developer | OPEN → ASSIGNED |
| PATCH | /defects/\<id\>/fix/ | Developer | ASSIGNED → FIXED (only assigned developer) |
| PATCH | /defects/\<id\>/cannot-reproduce/ | Developer | ASSIGNED → CANNOT REPRODUCE (only assigned developer) |
| PATCH | /defects/\<id\>/resolve/ | PO | FIXED → RESOLVED |
| PATCH | /defects/\<id\>/reopen/ | PO | FIXED → OPEN |

Tenant host examples:

| Tenant 1 | Tenant 2 |
|---|---|
| `GET http://tenant1.localhost:8000/defects/` | `GET http://tenant2.localhost:8000/defects/` |
| `GET http://tenant1.localhost:8000/defects/OPEN/` | `GET http://tenant2.localhost:8000/defects/OPEN/` |
| `POST http://tenant1.localhost:8000/defects/submit/` | `POST http://tenant2.localhost:8000/defects/submit/` |

### Comment Endpoints

| Method | Endpoint | Who | Description |
|---|---|---|---|
| GET | /defects/\<id\>/comments/ | PO, Developer | List all comments on a defect in chronological order |
| POST | /defects/\<id\>/comments/ | PO, Developer | Add a comment to a defect |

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
