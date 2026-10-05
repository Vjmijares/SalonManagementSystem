# Laboratory Activity 6 — Develop Customer Registration

This is a **drop-in addition** to your existing `SalonManagementSystem` project
(the one with LA1–LA4 already working). It does not touch any existing files
except two small edits noted below.

## 1. Copy these files into your project

```
controllers/customer_controller.py      -> controllers/customer_controller.py
views/customers/list.html               -> views/customers/list.html
views/customers/add.html                -> views/customers/add.html
views/customers/edit.html               -> views/customers/edit.html
database/migrations/002_align_customers_table.sql -> database/migrations/002_align_customers_table.sql
```

## 2. Add the Customer model

Open `models/models.py` and paste in the class from
`models/customer_model_ADDITION.py` (do not overwrite the file — just add
the class alongside your existing `ServiceCategory` / `Service` classes).

## 3. Register the blueprint in `app.py`

Find where `service_bp` and `category_bp` are imported/registered, and add
the same pattern for customers:

```python
from controllers.customer_controller import customer_bp
# ...
app.register_blueprint(customer_bp)
```

## 4. Add a nav link

In `views/base.html`, alongside your existing "Service Categories" /
"Services" links, add:

```html
<a href="{{ url_for('customers.list_customers') }}">Customers</a>
```

## 5. Run the migration

Your LA2 schema already created a `customers` table, but this migration
makes sure its columns match this module exactly (safe to run even if the
table already looks right — every step uses `IF NOT EXISTS`):

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -d salon_management_system -f database/migrations/002_align_customers_table.sql
```

## 6. Restart the app

Press **F5** in Visual Studio and go to `http://127.0.0.1:5000/customers/`.

## What this module does

- ✅ **Add customer** — `/customers/add`, validates required fields, phone
  format, and email format
- ✅ **Edit customer** — `/customers/<id>/edit`, pre-fills existing data
- ✅ **Deactivate / reactivate** — soft-delete via a status toggle
  (`active`/`inactive`), consistent with how LA3 handled categories —
  customers shouldn't be hard-deleted since appointments may reference them
- ✅ **View customers** — table listing with status badges
- ✅ **Search customers** — by name, phone, or email, plus a status filter

## Status

- Laboratory Activity 1 (Project Setup) — complete.
- Laboratory Activity 2 (Database Construction) — complete.
- Laboratory Activity 3 (Service Category Management) — complete.
- Laboratory Activity 4 (Salon Service Registration) — complete.
- Laboratory Activity 5 (Service Search and Display) — covered by the
  search/filter functionality already built and tested in LA4.
- **Laboratory Activity 6 (Customer Registration) — complete (this drop).**
