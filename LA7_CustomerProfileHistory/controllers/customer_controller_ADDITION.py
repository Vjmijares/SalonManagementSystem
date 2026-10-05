"""
Add this route to your existing controllers/customer_controller.py
(the file already has customer_bp, Customer, etc. from LA6).

Laboratory Activity 7 - Develop Customer Profile and History

Also add these two imports at the top of customer_controller.py:

    from decimal import Decimal
    from models.models import Appointment, Payment
"""


@customer_bp.route("/<int:customer_id>/profile")
def customer_profile(customer_id):
    customer = Customer.query.get_or_404(customer_id)

    appointments = (
        Appointment.query.filter_by(customer_id=customer_id)
        .order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc())
        .all()
    )

    appointment_ids = [a.appointment_id for a in appointments]

    payments = []
    if appointment_ids:
        payments = (
            Payment.query.filter(Payment.appointment_id.in_(appointment_ids))
            .order_by(Payment.payment_date.desc())
            .all()
        )

    total_spent = sum(
        (p.total_amount for p in payments if p.payment_status == "paid"),
        Decimal("0.00"),
    )

    return render_template(
        "customers/profile.html",
        customer=customer,
        appointments=appointments,
        payments=payments,
        total_spent=total_spent,
    )
