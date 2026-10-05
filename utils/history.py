"""
Laboratory Activity 20 - Update Customer Service History

AUTOMATIC history recording.

Whenever a payment is saved, changed, or deleted (from ANY controller),
SQLAlchemy calls the listeners below, and the customer's history row for
that appointment is created or refreshed:

    Customer, Date, Services, Staff, Amount, Payment status

No existing controller has to be edited - importing this module once in
app.py is enough to switch it on.
"""
import logging
from datetime import datetime
from decimal import Decimal

from sqlalchemy import event, select, inspect

from models.database import db
from models.models import Payment, Appointment, AppointmentService, Service, Customer, Staff
from models.history import CustomerServiceHistory

log = logging.getLogger(__name__)

H = CustomerServiceHistory.__table__
P = Payment.__table__
A = Appointment.__table__
AS = AppointmentService.__table__
S = Service.__table__
C = Customer.__table__
ST = Staff.__table__

_table_ready = False


def _table_exists(conn):
    """Skip quietly (instead of breaking payments) if the SQL file wasn't run yet."""
    global _table_ready
    if not _table_ready:
        _table_ready = inspect(conn).has_table(H.name)
        if not _table_ready:
            log.warning("customer_service_history table missing - run database/lab20_customer_service_history.sql")
    return _table_ready


def _pick_payment(conn, appointment_id):
    """The payment that represents this visit: a 'paid' one if there is one,
    otherwise the most recent payment."""
    rows = conn.execute(
        select(P).where(P.c.appointment_id == appointment_id)
        .order_by(P.c.payment_date.desc(), P.c.payment_id.desc())
    ).mappings().all()
    for r in rows:
        if r["payment_status"] == "paid":
            return r
    return rows[0] if rows else None


def record_history(conn, appointment_id):
    """Create or refresh the history row for one appointment."""
    if not _table_exists(conn):
        return

    existing = conn.execute(
        select(H.c.history_id).where(H.c.appointment_id == appointment_id)
    ).first()

    payment = _pick_payment(conn, appointment_id)
    if payment is None:
        # every payment for this appointment was deleted -> no history entry
        if existing:
            conn.execute(H.delete().where(H.c.history_id == existing.history_id))
        return

    appt = conn.execute(
        select(A.c.customer_id, A.c.appointment_date,
               C.c.first_name, C.c.last_name, ST.c.full_name)
        .select_from(A.join(C, A.c.customer_id == C.c.customer_id)
                      .outerjoin(ST, A.c.staff_id == ST.c.staff_id))
        .where(A.c.appointment_id == appointment_id)
    ).first()
    if appt is None:
        return

    service_names = conn.execute(
        select(S.c.name)
        .select_from(AS.join(S, AS.c.service_id == S.c.service_id))
        .where(AS.c.appointment_id == appointment_id)
        .order_by(AS.c.appointment_service_id)
    ).scalars().all()

    now = datetime.utcnow()
    values = {
        "customer_id": appt.customer_id,
        "payment_id": payment["payment_id"],
        "customer_name": f"{appt.first_name} {appt.last_name}",
        "service_date": appt.appointment_date,
        "services": ", ".join(service_names) or "-",
        "staff_name": appt.full_name,
        "amount": payment["total_amount"] or Decimal("0"),
        "payment_status": payment["payment_status"],
        "updated_at": now,
    }

    if existing:
        conn.execute(H.update().where(H.c.history_id == existing.history_id).values(**values))
    else:
        conn.execute(H.insert().values(appointment_id=appointment_id, recorded_at=now, **values))


# ---- automatic triggers -------------------------------------------------

@event.listens_for(Payment, "after_insert")
def _payment_added(mapper, connection, target):
    record_history(connection, target.appointment_id)


@event.listens_for(Payment, "after_update")
def _payment_changed(mapper, connection, target):
    record_history(connection, target.appointment_id)


@event.listens_for(Payment, "after_delete")
def _payment_removed(mapper, connection, target):
    record_history(connection, target.appointment_id)


# ---- one-time catch-up --------------------------------------------------

def sync_all_history():
    """Build history rows for payments recorded BEFORE Lab 20 existed.
    Safe to run any number of times. Returns how many appointments were synced."""
    conn = db.session.connection()
    if not _table_exists(conn):
        return None
    ids = conn.execute(select(P.c.appointment_id).distinct()).scalars().all()
    for appointment_id in ids:
        record_history(conn, appointment_id)
    db.session.commit()
    return len(ids)
