# COMP-3297-BetaTrax, Sprint 1

## Setup Instructions

### 1. Clone the repository
git clone https://github.com/yourteam/betaTrax.git
cd BetaTrax

### 2. Create and activate conda environment
conda create --name betaTrax python=3.12
conda activate betaTrax

### 3. Install dependencies
pip install django djangorestframework

### 4. Run migrations
python manage.py migrate

### 5. Create superuser (for admin access)
python manage.py createsuperuser

### 6. Run the server
python manage.py runserver

## API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET    | /defects/all/ | List all defects |
| GET    | /defects/po/ | List NEW and FIXED defects |
| GET    | /defects/dev/ | List OPEN and ASSIGNED defects |
| GET    | /defects/fin/ | List RESOLVED defects |
| POST   | /defects/submit/ | Submit a new defect |
| PATCH  | /defects/accept/<id>/ | Accept a defect (PO) |
| PATCH  | /defects/assign/<id>/ | Assign a defect (Developer) |
| PATCH  | /defects/fix/<id>/ | Fix a defect (Developer) |
| PATCH  | /defects/resolve/<id>/ | Resolve a defect (PO) |
