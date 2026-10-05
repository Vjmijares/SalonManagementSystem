"""
Shared helpers for checking staff availability and appointment conflicts.

Laboratory Activity 9  - Develop Staff Management and Availability
Laboratory Activity 11 - Implement Appointment Availability Checking

REPLACE your existing utils/availability.py with this whole file — it
keeps everything from Lab 9 (is_staff_available) and adds the conflict-
detection functions Lab 11 needs.
"""
from datetime import datetime, timedelta
from models.models import Staff, StaffSchedule, Appointment

DAY_NAMES = [
    "Monday", "Tuesday", "Wednesday", "Thursday",
    "Friday", "Saturday", "Sunday",
]


def is_staff_available(staff_id, check_date, check_time=None):
    """
    Returns (available: bool, reason: str).

    - False + reason if the staff member's overall status is
      'unavailable' or 'on_leave'.
    - False + reason if there's no working-schedule entry for that
      weekday, or that weekday is marked as not working.
    - False + reason if check_time is given and falls outside the
      staff member's start_time/end_time for that day.
    - True, "" otherwise.
    """
    staff = Staff.query.get(staff_id)
    if staff is None:
        return False, "Staff member not found."

    if staff.status == "unavailable":
        return False, f"{staff.full_name} is currently marked unavailable."
    if staff.status == "on_leave":
        return False, f"{staff.full_name} is on leave."

    day_name = DAY_NAMES[check_date.weekday()]
    schedule = StaffSchedule.query.filter_by(
        staff_id=staff_id, day_of_week=day_name
    ).first()

    if schedule is None or not schedule.is_working:
        return False, f"{staff.full_name} does not work on {day_name}."

    if check_time is not None and schedule.start_time and schedule.end_time:
        if not (schedule.start_time <= check_time <= schedule.end_time):
            return False, (
                f"{staff.full_name} is scheduled {schedule.start_time.strftime('%H:%M')}"
                f"-{schedule.end_time.strftime('%H:%M')} on {day_name}."
            )

    return True, ""


def add_minutes(t, minutes):
    """Add a number of minutes to a datetime.time, returning a new time."""
    dt = datetime.combine(datetime.min, t) + timedelta(minutes=minutes)
    return dt.time()


def get_total_duration(service_list):
    """Sum duration_minutes across a list of Service objects. Falls back
    to 30 minutes if the list is empty, so a booking always occupies
    a real slot."""
    total = sum((s.duration_minutes for s in service_list), 0)
    return total if total > 0 else 30


def check_working_hours(staff_id, check_date, start_time, end_time):
    """
    Returns (ok: bool, reason: str). Confirms the WHOLE appointment
    (start_time through end_time) fits inside the staff member's
    working hours for that day - not just the start.
    """
    day_name = DAY_NAMES[check_date.weekday()]
    schedule = StaffSchedule.query.filter_by(
        staff_id=staff_id, day_of_week=day_name
    ).first()

    if schedule is None or not schedule.is_working:
        return False, f"Staff does not work on {day_name}."

    if schedule.start_time and end_time > schedule.end_time:
        return False, (
            f"This appointment would end at {end_time.strftime('%H:%M')}, "
            f"after the staff member's shift ends at {schedule.end_time.strftime('%H:%M')}."
        )
    if schedule.start_time and start_time < schedule.start_time:
        return False, (
            f"This appointment starts before the staff member's shift "
            f"begins at {schedule.start_time.strftime('%H:%M')}."
        )

    return True, ""


def check_time_conflict(staff_id, appointment_date, start_time, end_time, exclude_appointment_id=None):
    """
    Returns (ok: bool, reason: str). Checks the new appointment's
    [start_time, end_time) window against every other non-cancelled
    appointment already booked for this staff member on this date,
    using each existing appointment's own service durations to compute
    its occupied window. Also catches an exact duplicate (same staff,
    date, and start time) as a special case of overlap.
    """
    query = Appointment.query.filter(
        Appointment.staff_id == staff_id,
        Appointment.appointment_date == appointment_date,
        Appointment.status != "cancelled",
    )
    if exclude_appointment_id:
        query = query.filter(Appointment.appointment_id != exclude_appointment_id)

    for existing in query.all():
        existing_services = [asvc.service for asvc in existing.appointment_services]
        existing_duration = get_total_duration(existing_services)
        existing_end = add_minutes(existing.appointment_time, existing_duration)

        overlaps = start_time < existing_end and existing.appointment_time < end_time
        if overlaps:
            return False, (
                f"This staff member already has an appointment from "
                f"{existing.appointment_time.strftime('%H:%M')} to "
                f"{existing_end.strftime('%H:%M')} on this date."
            )

    return True, ""


def check_appointment_date(appointment_date):
    """Returns (ok: bool, reason: str). Appointments can't be booked
    in the past."""
    if appointment_date < datetime.now().date():
        return False, "Appointment date can't be in the past."
    return True, ""