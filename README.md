# BetaTrax

BetaTrax is a Django REST API for tracking software defects across multiple organizations. Testers submit reports, product owners decide which issues to address, and developers record fixes. If a fix fails verification, the product owner can reopen the report. BetaTrax keeps a record of who made the original fix.

**COMP3297 Software Engineering · The University of Hong Kong**  
Team project · February–May 2026 · My role was backend development.

[Setup](#getting-started) · [Tests](#running-tests) · [API reference](#api-reference) · [Example workflow](#example-workflow) · [OpenAPI specification](./betatrax_api.yaml)

## My contributions

I worked with the backend team on authentication, defect handling and product-specific queries. The links below point to my contributions in the earlier development history.

| Area | What I worked on |
| --- | --- |
| [Defect workflows and authentication](https://github.com/eric021129/BetaTrax/commit/f6a61bc9c06f841420d65043109a7e9126005add) | Implemented reopening and cannot-reproduce actions and contributed to token authentication. |
| [Status changes and notifications](https://github.com/eric021129/BetaTrax/commit/76ef8674868d5751b802e8cadb0fcee3ca9804ba) | Updated how reopened defects change state and how testers receive notifications. |
| [Product-specific queries](https://github.com/eric021129/BetaTrax/commit/a7be2d5f96bed34b97e65fb1ea385c3ed0cee563) | Worked on retrieving defects for a specific product. |

## Architecture

BetaTrax uses one PostgreSQL database. The request hostname selects an organization's schema through `django-tenants`. Both organizations use the same API paths. For example, `GET /products/` reads a different product table on each tenant domain.

```mermaid
flowchart TD
    A["HTTP request with tenant hostname"] --> B["TenantMainMiddleware"]
    B --> C["Public schema · domain and tenant lookup"]
    C --> D["Django REST Framework"]
    D --> E["Shared users and tokens"]
    D --> F["Selected tenant schema"]
    F --> G["Roles, products and defects"]
    F --> H["Comments, fixes and reopen events"]
```

- **Shared data** includes tenant registrations, domains, Django users and authentication tokens.
- **Tenant data** includes role profiles, product associations, defect reports, comments and event history. A user needs the appropriate role in the selected tenant to perform a role-restricted action.
- **Duplicate reports** link to the original defect so status changes can propagate to related reports.
- **Notifications** use Django's email backend when a tester supplies an email address. The development configuration prints messages to the server console.

| Component | Technology |
| --- | --- |
| Application | Python 3.12, Django 6.0.3, Django REST Framework 3.17.1 |
| Persistence | PostgreSQL, django-tenants, psycopg2 |
| Authentication | Django REST Framework token authentication |
| API documentation | drf-spectacular, OpenAPI |
| Testing | Django test runner, django-tenants test utilities, coverage.py |

## Defect lifecycle

```mermaid
stateDiagram-v2
    [*] --> NEW : Tester submits
    NEW --> OPEN : Owner accepts
    NEW --> REJECTED : Owner rejects
    NEW --> DUPLICATE : Owner links original
    OPEN --> ASSIGNED : Developer claims
    ASSIGNED --> FIXED : Assignee fixes
    ASSIGNED --> CannotReproduce : Assignee cannot reproduce
    FIXED --> RESOLVED : Owner verifies
    FIXED --> REOPEN : Owner reopens
    state "CANNOT REPRODUCE" as CannotReproduce
```

### Developer effectiveness

A defect's current assignee can change. To preserve attribution, BetaTrax records fixes and reopens separately in `DefectFixEvent` and `DefectReopenEvent`. When a product owner reopens a fixed report, the event counts against the developer who made that fix.

The [classification function](./defects/services.py) counts each developer's fix events. Once the developer has 20 fixes, it divides the number of reopen events by the number of fix events.

| Condition | Classification |
| --- | --- |
| Fewer than 20 fixes | Insufficient data |
| At least 20 fixes and ratio below 1/32 | Good |
| At least 20 fixes and ratio from 1/32 up to but excluding 1/8 | Fair |
| At least 20 fixes and ratio of 1/8 or higher | Poor |

For example, one reopen in 32 fixes is exactly 1/32, so the result is **Fair**. The test suite checks both threshold values.

## Getting started

Use Python 3.12, PostgreSQL 14 or later, Git and the PostgreSQL command-line tools. The examples use a fresh local database. Run the shell commands from the directory containing `manage.py`.

### 1. Clone the project and install dependencies

```bash
git clone --branch master https://github.com/eric021129/BetaTrax.git
cd BetaTrax
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, replace the environment creation and activation commands with the following before installing dependencies.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Alternatively, use Conda in place of the virtual environment.

```bash
conda create -n betatrax python=3.12
conda activate betatrax
python -m pip install -r requirements.txt
```

### 2. Configure PostgreSQL

Open `psql` as a local PostgreSQL administrator. For example, use `sudo -u postgres psql` on Linux or `psql -U postgres` on Windows. Create a local role and database. The password prompt lets you choose a password without putting it in this file.

```sql
CREATE ROLE betatrax_dev LOGIN;
\password betatrax_dev
CREATE DATABASE betatrax OWNER betatrax_dev;
```

The Django test runner also needs permission to create a temporary database. If you plan to run tests locally, grant this privilege to the development role.

```sql
ALTER ROLE betatrax_dev CREATEDB;
```

Exit with `\q`. In [BetaTrax/settings.py](./BetaTrax/settings.py), update the existing `DATABASES["default"]` values to match your local installation. Keep the tenant backend and database router. For example, add the following immediately after the `DATABASES` definition in your local copy.

```python
import os

DATABASES["default"].update(
    NAME="betatrax",
    USER="betatrax_dev",
    PASSWORD=os.environ["BETATRAX_DB_PASSWORD"],
    HOST="localhost",
    PORT="5432",
)
```

Set `BETATRAX_DB_PASSWORD` in each shell that runs Django. In Bash, enter the password at the prompt.

```bash
read -rs -p "PostgreSQL password: " BETATRAX_DB_PASSWORD
echo
export BETATRAX_DB_PASSWORD
```

In PowerShell, use the following command.

```powershell
$env:BETATRAX_DB_PASSWORD = (Get-Credential -UserName betatrax_dev -Message "Local PostgreSQL login").GetNetworkCredential().Password
```

Keep local credentials out of version control.

### 3. Initialize the shared schema

```bash
python manage.py migrate_schemas --shared
python manage.py createsuperuser
python manage.py shell
```

### 4. Register the tenant domains

Run this once in the Django shell on a fresh database. Saving a new tenant creates its schema and runs the tenant migrations. The second organization lets you compare the same endpoint across two domains.

```python
from customers.models import Client, Domain

public = Client.objects.create(schema_name="public", name="Public")
Domain.objects.create(domain="localhost", tenant=public, is_primary=True)

first = Client.objects.create(schema_name="tenant1", name="Tenant One")
Domain.objects.create(domain="tenant1.localhost", tenant=first, is_primary=True)

second = Client.objects.create(schema_name="tenant2", name="Tenant Two")
Domain.objects.create(domain="tenant2.localhost", tenant=second, is_primary=True)

exit()
```

If the tenant hostnames do not resolve locally, add this entry to `/etc/hosts` on macOS or Linux, or `C:\Windows\System32\drivers\etc\hosts` on Windows.

```text
127.0.0.1 tenant1.localhost tenant2.localhost
```

### 5. Start the server and set up roles

```bash
python manage.py runserver
```

1. Sign in to [Tenant One admin](http://tenant1.localhost:8000/admin/) with the superuser account.
2. Create three Django users for the example workflow. Give each a local password.
3. Link one user each to a `ProductOwner`, a `Tester` and a `Developer` profile. Set the required names and IDs. The examples use developer ID `D001`.
4. Create the product through the owner API in the [example workflow](#example-workflow). This creates the owner's product association automatically.
5. In the admin panel, add a `DeveloperAndProduct` record linking the developer to that product before assigning the defect. If you created the product through the admin panel, also add a `ProductOwnerAndProduct` record.

To try [Tenant Two admin](http://tenant2.localhost:8000/admin/), create role profiles in that tenant for the users you want to test. You can reuse the shared Django accounts.

## Running tests

The [test suite](./defects/tests.py) contains **22 automated tests**. There are 17 API tests covering login, products, defect actions, comments and the effectiveness endpoint, plus 5 tests for classification rules and boundary values.

```bash
python manage.py test defects
```

The original project report records **100% statement coverage and 100% branch coverage for the classification logic in [defects/services.py](./defects/services.py)**. These percentages apply only to that module. To measure them locally, run the following commands.

```bash
python -m coverage run --branch --source=defects.services manage.py test defects
python -m coverage report -m
python -m coverage html
```

Open `htmlcov/index.html` to inspect the annotated report.

## API reference

Use [betatrax_api.yaml](./betatrax_api.yaml) for the OpenAPI schema. To explore it interactively, import the file into [Swagger Editor](https://editor.swagger.io/). The [routes](./defects/urls.py) and [views](./defects/views.py) define the application behavior.

The examples use `http://tenant1.localhost:8000`. Include the trailing slash on each endpoint. Send JSON bodies with `Content-Type: application/json`. After login, send the user's token with each protected request.

```http
Authorization: Token <token>
```

### Endpoints

Here, **Owner** means Product Owner. Replace `{id}` with the numeric defect ID, `{status}` with a status value and `{developer_id}` with the developer's identifier.

| Method | Path | Access | Action or required input |
| --- | --- | --- | --- |
| POST | `/auth/login/` | Public | Exchange `username` and `password` for a token and role |
| GET | `/products/` | Owner, Developer | List products in the current tenant |
| POST | `/products/create/` | Owner | Supply `product_id`, `name` and `version` |
| POST | `/defects/submit/` | Tester | Submit a report for an existing product |
| GET | `/defects/` | Owner, Developer | List defects |
| GET | `/defects/{status}/` | Owner, Developer | Filter by status, for example `/defects/OPEN/` |
| PATCH | `/defects/{id}/accept/` | Owner | Supply `severity` and `priority` |
| PATCH | `/defects/{id}/reject/` | Owner | Supply a `reason` |
| PATCH | `/defects/{id}/duplicate/` | Owner | Supply an existing `parent_defect_id` |
| PATCH | `/defects/{id}/assign/` | Developer | Claim an open report for a linked product |
| PATCH | `/defects/{id}/fix/` | Assignee | Record the fix |
| PATCH | `/defects/{id}/cannot-reproduce/` | Assignee | Mark an assigned report as unreproducible |
| PATCH | `/defects/{id}/resolve/` | Owner | Verify a fix and close the report |
| PATCH | `/defects/{id}/reopen/` | Owner | Reopen a fixed report |
| GET | `/defects/{id}/comments/` | Owner, Developer | Read comments |
| POST | `/defects/{id}/comments/` | Owner, Developer | Supply comment `text` |
| GET | `/developers/{developer_id}/effectiveness/` | Authenticated user | Retrieve the classification |

### Field values

| Field | Accepted values |
| --- | --- |
| Status | `NEW`, `OPEN`, `ASSIGNED`, `FIXED`, `RESOLVED`, `REOPEN`, `REJECTED`, `DUPLICATE`, `CANNOT REPRODUCE` |
| Severity | `LOW`, `MINOR`, `MAJOR`, `CRIT` |
| Priority | `LOW`, `MEDIUM`, `HIGH`, `CRIT` |

Use `/defects/CANNOT%20REPRODUCE/` when filtering for the status that contains a space.

## Example workflow

The examples use Bash and curl in a second terminal. The normal path takes one report from submission to resolution. Alternative actions below require a report in the indicated state.

### 1. Log in as each user

```bash
BASE=http://tenant1.localhost:8000
curl -sS "$BASE/auth/login/" \
  -H 'Content-Type: application/json' \
  -d '{"username":"owner","password":"<local-password>"}'
```

Replace the example credentials with the ones you configured in the admin panel. A successful owner login returns a response like this.

```json
{
  "token": "<owner-token>",
  "role": "product_owner"
}
```

Repeat for the tester and developer. Enter each returned token when prompted. These variables last for the current shell session.

```bash
read -rs -p "Owner token: " OWNER_TOKEN; echo
read -rs -p "Tester token: " TESTER_TOKEN; echo
read -rs -p "Developer token: " DEV_TOKEN; echo
```

### 2. Create a product as the owner

```bash
curl -sS "$BASE/products/create/" \
  -H "Authorization: Token $OWNER_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"product_id":"P-100","name":"Checkout","version":"1.0"}'
```

Link developer `D001` to `P-100` through `DeveloperAndProduct` in the tenant admin panel.

### 3. Submit a report as the tester

```bash
curl -sS "$BASE/defects/submit/" \
  -H "Authorization: Token $TESTER_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{
    "product_id": "P-100",
    "version": "1.0",
    "title": "Checkout button does not respond",
    "description": "The cart stays open after clicking Checkout.",
    "steps": "Add an item, open the cart and click Checkout.",
    "tester_email": "tester@example.com"
  }'
```

Use the returned `id` for the remaining requests. The following example assumes the response contained `"id": 10`.

```bash
ID=10
REPORT="$BASE/defects/$ID"
```

### 4. Accept the report, then claim it as the developer

```bash
curl -sS -X PATCH "$REPORT/accept/" \
  -H "Authorization: Token $OWNER_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"severity":"MAJOR","priority":"HIGH"}'

curl -sS -X PATCH "$REPORT/assign/" \
  -H "Authorization: Token $DEV_TOKEN"
```

### 5. Comment on the issue and record the fix

```bash
curl -sS "$REPORT/comments/" \
  -H "Authorization: Token $DEV_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"text":"Reproduced the issue in version 1.0."}'

curl -sS "$REPORT/comments/" -H "Authorization: Token $OWNER_TOKEN"

curl -sS -X PATCH "$REPORT/fix/" \
  -H "Authorization: Token $DEV_TOKEN"
```

### 6. Verify and resolve the report

```bash
curl -sS -X PATCH "$REPORT/resolve/" \
  -H "Authorization: Token $OWNER_TOKEN"

curl -sS "$BASE/defects/RESOLVED/" -H "Authorization: Token $OWNER_TOKEN"
```

### Alternative actions

Each row describes a separate decision. Use the corresponding role token and the ID of a report in the required state.

| Current state | Role | PATCH path | JSON body |
| --- | --- | --- | --- |
| `NEW` | Owner | `/defects/{id}/reject/` | `{"reason":"This version is no longer supported."}` |
| `NEW` | Owner | `/defects/{id}/duplicate/` | `{"parent_defect_id":3}` if report 3 is the original |
| `ASSIGNED` | Assignee | `/defects/{id}/cannot-reproduce/` | None |
| `FIXED` | Owner | `/defects/{id}/reopen/` | None |

### Check developer effectiveness

```bash
curl -sS "$BASE/developers/D001/effectiveness/" \
  -H "Authorization: Token $OWNER_TOKEN"
```

A developer with one recorded fix on a fresh tenant receives the following result.

```json
{
  "developer_id": "D001",
  "classification": "Insufficient data"
}
```

### Compare tenants

Give the same user an owner role in both tenants. Create `P-100` only in Tenant One, then request both product lists. Using an explicit host header also works when local subdomain resolution is unavailable.

```bash
curl -sS http://127.0.0.1:8000/products/ \
  -H 'Host: tenant1.localhost' -H "Authorization: Token $OWNER_TOKEN"

curl -sS http://127.0.0.1:8000/products/ \
  -H 'Host: tenant2.localhost' -H "Authorization: Token $OWNER_TOKEN"
```

Only the first response should contain `P-100`. If you receive a 403 on Tenant Two, check that the shared user has a Product Owner profile in that tenant.

## Troubleshooting

| HTTP status | What to check |
| --- | --- |
| 200 / 201 | The request succeeded or a resource was created. |
| 400 | Check required fields, allowed values and the report's current state. |
| 401 | Verify the token and the `Authorization: Token` prefix. |
| 403 | Check the role in the selected tenant, product association and current assignee. |
| 404 | Check the tenant hostname, endpoint path and resource ID. |
| 405 | Check the HTTP method against the endpoint table. |

For the original course setup notes and API examples, see the [Sprint 3 README](https://github.com/eric021129/BetaTrax/blob/880ce1ac3acf7aaa45ede74c08cb961dd42beeda/README.md).
