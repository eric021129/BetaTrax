# BetaTrax

A multi-tenant defect tracking platform that enables software
development teams to report, assign, track, and resolve defects
throughout the software development lifecycle.

Developed as a team project for COMP3297 Software Engineering
at The University of Hong Kong.

**Duration:** February – May 2026  
**Role:** Backend Developer (Team Project)

## Overview

BetaTrax allows multiple organizations to use a shared application
while keeping their defect tracking data separated through
PostgreSQL schemas.

The platform supports three user roles — Product Owner,
Developer, and Tester — with different permissions throughout
the defect lifecycle.

## Tech Stack

| Category | Technologies |
| --- | --- |
| Language | Python 3.12 |
| Backend | Django, Django REST Framework |
| Database | PostgreSQL |
| Multi-tenancy | django-tenants |
| Authentication | DRF Token Authentication |
| API Documentation | drf-spectacular, OpenAPI 3.0 |
| Testing | Django Test Framework, Coverage.py |

## Key Features

- **Multi-tenancy** — Schema-based tenant isolation using PostgreSQL.
- **Authentication** — Token-based authentication for REST API access.
- **Role-Based Access Control** — Permissions for Product Owners, Developers, and Testers.
- **Defect Management** — Submission, acceptance, assignment, resolution, and reopening of defects.
- **Duplicate Tracking** — Synchronization of status changes across related defects.
- **Developer Effectiveness** — Classification based on defect fixes and reopening rates.
- **Email Notifications** — Status updates for testers.

## System Architecture

```mermaid
flowchart TD
    A[API Client] --> B[Django Tenant Middleware]
    B --> C[Authentication and Permissions]
    C --> D[Django REST Framework]
    D --> E[Defect Management]
    D --> F[Developer Effectiveness]
    E --> G[(PostgreSQL)]
    F --> G
    G --> H[Public Schema]
    G --> I[Tenant A Schema]
    G --> J[Tenant B Schema]
```

## My Contributions

Collaborated with team members throughout the development
of the backend application.

My contributions included:

- Implementing defect reopening and cannot-reproduce workflows.
- Contributing to token-based authentication.
- Improving product-specific defect retrieval.
- Updating defect status transitions and related notifications.

### Selected Commits

- [Defect workflows and authentication](https://github.com/eric021129/BetaTrax/commit/f6a61bc9c06f841420d65043109a7e9126005add)
- [Defect reopening status and notifications](https://github.com/eric021129/BetaTrax/commit/76ef8674868d5751b802e8cadb0fcee3ca9804ba)
- [Product-specific defect retrieval](https://github.com/eric021129/BetaTrax/commit/a7be2d5f96bed34b97e65fb1ea385c3ed0cee563)

## Testing

| Metric | Result |
| --- | ---: |
| Automated Tests | 22 |
| API Endpoint Tests | 17 |
| Classification Logic Tests | 5 |
| Statement Coverage — Classification Logic | 100% |
| Branch Coverage — Classification Logic | 100% |

Coverage figures refer specifically to the developer
effectiveness classification logic in `defects/services.py`.

- [Test Suite](defects/tests.py)
- [Classification Logic](defects/services.py)
- [OpenAPI Specification](betatrax_api.yaml)

---
