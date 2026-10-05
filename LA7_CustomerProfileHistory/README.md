# Laboratory Activity 7 — Develop Customer Profile and History

Built against your real schema (from `models.py`): `Appointment`,
`AppointmentService`, `Service`, `Staff`, and `Payment`, all joined off the
`Customer` you're viewing.

No new database changes needed — every table this uses already exists
from Lab 2.

## 1. Add the route

Open `controllers/customer_controller.py` and:

- Add these two imports at the top:
  ```python
  from decimal import Decimal
  from models.models import Appointment, Payment
  ```
- Paste in the `customer_profile` route from
  `controllers/customer_controller_ADDITION.py`.

## 2. Add the template

Copy `views/customers/profile.html` into your project at
`views/customers/profile.html`.

## 3. Add a "View" link

In `views/customers/list.html`, add the "View" link shown in
`views/customers/list_html_PATCH_NOTE.txt` — it links to the new profile
page.

## 4. Restart and test

Press F5, go to `/customers/`, and click **View** on any customer.

Since no appointments/payments modules exist yet (those are Labs 8–19),
every profile will currently show "No appointments yet" / "No payments
yet" with ₱0.00 total spent — that's expected, not a bug. The page is
already wired to show real data the moment appointments and payments
start getting created in later labs, per the WBS connection note:
*"Customer history will be automatically updated after appointments and
payments."*

## What this module does

- ✅ **Personal information** — name, contact, email, address, registration date, status
- ✅ **Appointment history** — date, time, staff, services, status, notes
- ✅ **Services received** — per appointment, with price at time of booking
- ✅ **Staff who performed services** — shown per appointment row
- ✅ **Payment history** — subtotal, discount, total, amount paid, method, status
- ✅ **Total amount spent** — sum of all `paid` payments across the customer's appointments

## Status

- LA1–LA4 — complete.
- LA5 (Service Search and Display) — covered by LA4's search/filter.
- LA6 (Customer Registration) — complete.
- **LA7 (Customer Profile and History) — complete (this drop).**
