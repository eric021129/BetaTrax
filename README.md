# BetaTrax (Sprint 1)

A defect tracking system built with Django and Django REST Framework.

---

## Getting Started

### Prerequisites
- Python 3.12
- Conda

### Installation

**1. Clone the repository**
```bash
git clone https://github.com/yourteam/betaTrax.git
cd BetaTrax
```

**2. Create and activate virtual environment**
```bash
conda create --name betaTrax python=3.12
conda activate betaTrax
```

**3. Install dependencies**
```bash
pip install django djangorestframework
```

**4. Run migrations**
```bash
python manage.py migrate
```

**5. Create superuser**
```bash
python manage.py createsuperuser
```

**6. Start the server**
```bash
python manage.py runserver
```

**7. Access the application**
- API: http://127.0.0.1:8000
- Admin: http://127.0.0.1:8000/admin

---
## API Endpoints

Base URL: `http://127.0.0.1:8000`

### Viewing Defects
| Method | URL | Actor | Description |
|--------|-----|-------|-------------|
| GET | /defects/all/ | All | List all defects |
| GET | /defects/po/ | Product Owner | List NEW and FIXED defects |
| GET | /defects/dev/ | Developer | List OPEN and ASSIGNED defects |
| GET | /defects/fin/ | All | List RESOLVED defects |

### Defect Lifecycle
| Method | URL | Actor | Status Change | Required Fields |
|--------|-----|-------|---------------|-----------------|
| POST | /defects/submit/ | Tester | → NEW | version, title, description, steps, tester_email |
| PATCH | /defects/accept/\<id\>/ | Product Owner | NEW → OPEN | severity, priority |
| PATCH | /defects/assign/\<id\>/ | Developer | OPEN → ASSIGNED | assigned_to |
| PATCH | /defects/fix/\<id\>/ | Developer | ASSIGNED → FIXED | none |
| PATCH | /defects/resolve/\<id\>/ | Product Owner | FIXED → RESOLVED | none |

### Lifecycle Flow
```
NEW → OPEN → ASSIGNED → FIXED → RESOLVED
```

---

## Field Values

### Severity
| Value | Description |
|-------|-------------|
| `CRITICAL` | Critical |
| `MAJOR` | Major |
| `MINOR` | Minor |
| `LOW` | Low |

### Priority
| Value | Description |
|-------|-------------|
| `CRITICAL` | Critical |
| `HIGH` | High |
| `MEDIUM` | Medium |
| `LOW` | Low |

---

## Example Requests

### Submit a Defect
```json
POST /defects/submit/
{
    "version": "1.0",
    "title": "Login button not responding",
    "description": "Clicking the login button does nothing",
    "steps": "1. Go to login page 2. Enter credentials 3. Click login",
    "tester_email": "tester@test.com"
}
```

### Accept a Defect
```json
PATCH /defects/accept/1/
{
    "severity": "MAJOR",
    "priority": "HIGH"
}
```

### Assign a Defect
```json
PATCH /defects/assign/1/
{
    "assigned_to": "John"
}
```

### Fix a Defect
```
PATCH /defects/fix/1/
No body required
```

### Resolve a Defect
```
PATCH /defects/resolve/1/
No body required
```

---

## Response Codes
| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad request |
| 404 | Not found |
| 405 | Method not allowed |

---

## Limitations
- User authentication is not implemented in Sprint 1
- Product registration is handled through Django Admin
- Emails are printed to the console instead of being sent
