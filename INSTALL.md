# El Kalbo Salon Management System - Installation Guide

Version 1.0. Flask + PostgreSQL. Works on Windows, macOS and Linux.

## 1. What you need

| Software | Version | Get it from |
|---|---|---|
| Python | 3.9 or newer | python.org (tick "Add Python to PATH") |
| PostgreSQL + pgAdmin | 16 or newer (built on 18) | postgresql.org/download |

## 2. Copy the program

Unzip `ElKalbo_v1.0_<date>.zip` to a folder, e.g. `C:\ElKalbo`, and open a terminal in that folder.

## 3. Install the Python packages

```
python -m venv venv
venv\Scripts\activate          (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
```

## 4. Create the database

1. Open pgAdmin, right-click **Databases** > **Create** > **Database**, name it `salon_management_system`.
2. Open **Tools > Query Tool** on that database and run, in order:
   `database/schema.sql`, then every file in `database/migrations/` from the lowest number to the highest.

To move an existing salon's data instead: on the old computer run `python backup.py`, copy the
`.dump` file, and on the new one run `python restore.py <file>` after creating the empty database.

## 5. Settings

Copy `.env.example` to `.env` and fill in `SECRET_KEY` and `DATABASE_URL` (see the comments in the file).

## 6. Create the user accounts

```
python create_user.py
```

Create one account per role: Administrator, Manager, Receptionist, Staff (linked to a staff member)
and Cashier. Use passwords of 8+ characters with letters and numbers.

## 7. Check and start

```
python deploy_check.py        (every line should say PASS)
python app.py
```

Open http://127.0.0.1:5000 and log in. Stop the system with Ctrl+C.

## 8. Daily care

- Back up every evening: `python backup.py` (copy the newest file from `backups/` off the computer weekly).
- Restore if needed: stop the app, `python restore.py`.
- Errors are written to `logs/errors.log` with the reference code shown to the user.
