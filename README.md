# Salon Management System

A Flask + MySQL web application for managing salon services, customers,
staff, appointments, billing, and reporting.

## Status
Laboratory Activity 1 (Project Setup) — complete.

## Stack
- **Language/Framework:** Python 3, Flask
- **Database:** PostgreSQL (via SQLAlchemy + psycopg2)

## Project Structure
```
SalonManagementSystem/
├── app.py                 # Application entry point
├── config.py               # App + database configuration
├── models/                 # Database models (Laboratory Activity 2+)
│   └── database.py         # SQLAlchemy connection setup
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
│   └── schema.sql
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
3. Create the database:
   ```
   psql -U postgres -f database/schema.sql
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
