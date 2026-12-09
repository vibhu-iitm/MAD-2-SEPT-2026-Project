from flask import Blueprint, jsonify, request
from flask_login import current_user

from backend.models import Booking, Trek, db
from backend.routes.auth import role_required
from backend.serializers import booking_data, trek_data

staff = Blueprint("staff", __name__)
VALID_STATUSES = ("Open", "Full", "Pending", "Completed", "Closed")


def active_staff():
    profile = current_user.staff_profile
    if not profile or profile.status not in ("active", "approved"):
        return None
    return profile


@staff.get("/dashboard")
@role_required("staff")
def dashboard():
    profile = active_staff()
    if not profile:
        return jsonify(error="Your staff account is waiting for admin approval"), 403
    treks = Trek.query.filter_by(staff_id=profile.id, is_deleted=False).all()
    reports = []
    for trek in treks:
        bookings = [
            booking
            for booking in trek.bookings
            if not booking.is_deleted and booking.status == "Booked"
        ]
        reports.append(
            {
                "trek": trek_data(trek),
                "bookings": [
                    booking_data(booking, include_trekker=True)
                    for booking in bookings
                ],
                "count": sum(booking.participants for booking in bookings),
            }
        )
    participants = sum(report["count"] for report in reports)
    ongoing = sum(1 for trek in treks if trek.status != "Completed")
    return jsonify(
        treks=[trek_data(trek) for trek in treks],
        reports=reports,
        participants=participants,
        ongoing=ongoing,
    )


@staff.get("/treks/<int:trek_id>/participants")
@role_required("staff")
def participants(trek_id):
    profile = active_staff()
    if not profile:
        return jsonify(error="Your staff account is waiting for admin approval"), 403
    trek = Trek.query.filter_by(
        id=trek_id,
        staff_id=profile.id,
        is_deleted=False,
    ).first_or_404()
    bookings = Booking.query.filter_by(trek_id=trek.id, is_deleted=False).all()
    return jsonify(
        trek=trek_data(trek),
        bookings=[booking_data(booking, include_trekker=True) for booking in bookings],
    )


@staff.patch("/treks/<int:trek_id>")
@role_required("staff")
def update_trek(trek_id):
    profile = active_staff()
    if not profile:
        return jsonify(error="Your staff account is waiting for admin approval"), 403
    trek = Trek.query.filter_by(
        id=trek_id,
        staff_id=profile.id,
        is_deleted=False,
    ).first_or_404()
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    try:
        slots = int(data.get("slots"))
    except (TypeError, ValueError):
        return jsonify(error="Slots must be a non-negative number"), 400
    if slots < 0:
        return jsonify(error="Slots must be a non-negative number"), 400
    if status not in VALID_STATUSES:
        return jsonify(error="Choose a valid trek status"), 400
    trek.available_slots = slots
    trek.status = status
    db.session.commit()
    return jsonify(trek=trek_data(trek))
