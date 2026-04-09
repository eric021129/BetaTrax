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
~~~

4. Run migrations

~~~bash
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations defects
python manage.py migrate defects
~~~

5. Start the server

~~~bash
python manage.py runserver
~~~

6. Access the API
- http://127.0.0.1:8000

---

## REST API Guide

Base URL: http://127.0.0.1:8000

### Authentication Model

This project uses simple credential checks for Product Owner and Developer routes.

- Any route containing <po_id>, <dev_id>, or <user_id> requires a credential value.
- For GET requests, send credential in query params.
- For PATCH requests, send credential in the JSON body.
- If credential is missing, API returns 400 with {"credential": "REQUIRED"}.
- If credential is wrong, API returns 403 with {"error": "Invalid credential"}.

Examples:

~~~text
PATCH /dev_001/defects/fix/10
{
    "credential": "dev-secret"
}
~~~

### Defect Lifecycle

NEW -> OPEN -> ASSIGNED -> FIXED -> RESOLVED

### Valid Enum Values

Status values:
- NEW
- OPEN
- ASSIGNED
- FIXED
- RESOLVED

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

### Public Read Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /products/all/ | List all products |
| GET | /defects/all/ | List all defects |

### Defect Submission

| Method | Endpoint | Description |
|---|---|---|
| POST | /defects/submit/ | Submit a new defect. Status is set to NEW automatically. |

Required request fields for submit:
- product_id
- version
- title
- description
- steps
- tester_email

### Product Owner Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /<user_id>/defects | If user_id belongs to a Product Owner, list defects for owned products. Optional status filter. |
| PATCH | /<po_id>/defects/accept/<defect_id> | NEW -> OPEN (requires severity and priority) |
| PATCH | /<po_id>/defects/reject/<defect_id> | NEW -> REJECTED (requires reason) |
| PATCH | /<po_id>/defects/duplicate/<defect_id> | NEW -> DUPLICATE (requires original_defect_id) |
| PATCH | /<po_id>/defects/resolve/<defect_id> | FIXED -> RESOLVED |

### Developer Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /<user_id>/defects | If user_id belongs to a Developer, list OPEN and ASSIGNED defects for associated products |
| PATCH | /<dev_id>/defects/assign/<defect_id> | OPEN -> ASSIGNED and sets assigned_to to dev_id from URL |
| PATCH | /<dev_id>/defects/fix/<defect_id> | ASSIGNED -> FIXED (only assigned developer can fix) |

---

## Request Examples

### 1. Submit a defect

~~~http
POST /defects/submit/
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

### 2. List defects for a Product Owner

~~~http
GET /po_001/defects/
Content-Type: application/json

{
    "credential": "po-secret",
    "status": <optional: NEW, FIXED, OPEN, RESOLVED, ASSIGNED>
}
~~~

### 3. Accept a defect (Product Owner)

~~~http
PATCH /po_001/defects/accept/10
Content-Type: application/json

{
    "credential": "po-secret",
    "severity": "MAJOR",
    "priority": "HIGH"
}
~~~

### 4. Assign a defect (Developer)

~~~http
PATCH /dev_001/defects/assign/10
Content-Type: application/json

{
    "credential": "dev-secret"
}
~~~

### 5. Fix a defect (Developer)

~~~http
PATCH /dev_001/defects/fix/10
Content-Type: application/json

{
    "credential": "dev-secret"
}
~~~

### 6. Resolve a defect (Product Owner)

~~~http
PATCH /po_001/defects/resolve/10
Content-Type: application/json

{
    "credential": "po-secret"
}
~~~

### 7. Reject a defect (Product Owner)

~~~http
PATCH /po_001/defects/reject/10
Content-Type: application/json

{
    "credential": "po-secret",
    "reason": "Cannot reproduce this issue in supported environment"
}
~~~

### 8. Mark a defect as duplicate (Product Owner)

~~~http
PATCH /po_001/defects/duplicate/10
Content-Type: application/json

{
    "credential": "po-secret",
    "original_defect_id": 3
}
~~~

---

## Response Codes

| Code | Meaning |
|---|---|
| 200 | Success |
| 201 | Created |
| 400 | Bad request |
| 403 | Forbidden (invalid credential or unauthorized association) |
| 404 | Not found |
| 405 | Method not allowed |

---

## Notes

- Product, Product Owner, Developer, and association records should be created in admin before testing role-based endpoints.
- Defect notifications are sent using Django send_mail configuration.
