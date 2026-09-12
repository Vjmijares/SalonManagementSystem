# Salon Management System

A Flask + MySQL web application for managing salon services, customers,
staff, appointments, billing, and reporting.

## Status
Laboratory Activity 1 (Project Setup) — complete.
Laboratory Activity 2 (Database Construction) — complete.
Laboratory Activity 3 (Service Category Management) — complete.
Laboratory Activity 4 (Salon Service Registration) — complete.

## Stack
- **Language/Framework:** Python 3, Flask
- **Database:** PostgreSQL (via SQLAlchemy + psycopg2)

## Project Structure
```
SalonManagementSystem/
├── app.py                 # Application entry point
├── config.py               # App + database configuration
├── models/                 # Database models
│   ├── database.py         # SQLAlchemy connection setup
│   └── models.py           # ORM models for all 12 tables
├── views/                  # HTML templates
│   ├── base.html
│   └── dashboard.html      # Initial homepage/dashboard
├── controllers/             # Route handlers / blueprints
│   └── dashboard_controller.py
├── assets/                 # Static files
│   ├── css/style.css
│   ├── js/
│   └── img/
├── database/                # SQL schema and migrations
│   ├── create_db.sql        # Creates the database itself
│   ├── schema.sql           # 12 tables, PKs/FKs, constraints
│   ├── seed_data.sql        # Initial test data
│   └── migrations/
│       └── 001_add_category_status.sql  # Adds status column (LA3)
├── reports/                  # Generated report output (Laboratory Activity 21-25)
├── requirements.txt
├── .env.example
└── .gitignore
```

## Setup
1. Create a virtual environment and install dependencies:
   ```
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill in your PostgreSQL credentials.
3. Create the database and load the schema + test data:
   ```
   psql -U postgres -f database/create_db.sql
   psql -U postgres -d salon_management_system -f database/schema.sql
   psql -U postgres -d salon_management_system -f database/seed_data.sql
   ```
   If you created the database before Laboratory Activity 3 was added, also run:
   ```
   psql -U postgres -d salon_management_system -f database/migrations/001_add_category_status.sql
   ```
4. Run the app:
   ```
   python app.py
   ```
5. Visit `http://localhost:5000/` to view the initial dashboard.

## Roadmap
This project follows the Salon Management System laboratory sequence:
Services → Customers → Staff → Appointments → Service Transactions →
Billing & Payment → Customer History → Reports → Dashboard →
Authentication → Integration → Validation & Testing → Deployment.

See the project's Work Breakdown Structure for the full schedule.
