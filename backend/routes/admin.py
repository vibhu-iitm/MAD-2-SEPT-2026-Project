from datetime import datetime

from flask import Blueprint, jsonify, request

from backend.models import Booking, StaffProfile, Trek, User, db
from backend.routes.auth import role_required
from backend.serializers import booking_data, staff_data, trek_data, user_data

admin = Blueprint("admin", __name__)
VALID_STATUSES = ("Open", "Full", "Pending", "Completed", "Closed")


def trek_values(data, trek=None):
    required = ("name", "location", "duration", "description", "difficulty")
    missing = [field for field in required if not str(data.get(field, "")).strip()]
    if missing:
        return None, "Complete all required trek fields"
    try:
        slots = int(data.get("slots", data.get("available_slots")))
        if slots < 0:
            raise ValueError
    except (TypeError, ValueError):
        return None, "Slots must be a non-negative number"

    start_date = data.get("start_date")
    end_date = data.get("end_date")
    try:
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date() if start_date else None
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date() if end_date else None
    except (TypeError, ValueError):
        return None, "Enter valid trek dates"
    if start_date and end_date and end_date < start_date:
        return None, "End date cannot be before start date"

    status = data.get("status", "Open")
    if status not in VALID_STATUSES:
        return None, "Choose a valid trek status"
    values = {
        "name": str(data["name"]).strip(),
        "location": str(data["location"]).strip(),
        "duration": str(data["duration"]).strip(),
        "available_slots": slots,
        "total_slots": slots,
        "description": str(data["description"]).strip(),
        "difficulty": data["difficulty"],
        "image_url": str(data.get("image_url", "")).strip() or None,
        "start_date": start_date,
        "end_date": end_date,
    }
    if trek is not None:
        values["status"] = status
    return values, None


@admin.get("/dashboard")
@role_required("admin")
def dashboard():
    treks = Trek.query.filter_by(is_deleted=False).order_by(Trek.id.desc()).all()
    bookings = (
        Booking.query.filter_by(is_deleted=False)
        .order_by(Booking.booking_date.desc())
        .all()
    )
    stats = {
        "treks": len(treks),
        "users": User.query.filter_by(role="trekker", is_deleted=False).count(),
        "staff": StaffProfile.query.filter_by(is_deleted=False).count(),
        "bookings": len(bookings),
    }
    data = [
        sum(1 for booking in trek.bookings if not booking.is_deleted)
        for trek in treks
    ]
    return jsonify(
        stats=stats,
        treks=[trek_data(trek) for trek in treks],
        labels=[trek.name for trek in treks],
        data=data,
        bookings=[booking_data(booking, include_trekker=True) for booking in bookings],
    )


@admin.get("/treks")
@role_required("admin")
def list_treks():
    treks = Trek.query.filter_by(is_deleted=False).order_by(Trek.id.desc()).all()
    return jsonify(treks=[trek_data(trek) for trek in treks])


@admin.post("/treks")
@role_required("admin")
def create_trek():
    data = request.get_json(silent=True) or {}
    values, error = trek_values(data)
    if error:
        return jsonify(error=error), 400
    trek = Trek(**values)
    trek.update_status()
    db.session.add(trek)
    db.session.commit()
    return jsonify(trek=trek_data(trek)), 201


@admin.get("/treks/<int:trek_id>")
@role_required("admin")
def get_trek(trek_id):
    trek = Trek.query.filter_by(id=trek_id, is_deleted=False).first_or_404()
    return jsonify(trek=trek_data(trek))


@admin.put("/treks/<int:trek_id>")
@role_required("admin")
def update_trek(trek_id):
    trek = Trek.query.filter_by(id=trek_id, is_deleted=False).first_or_404()
    data = request.get_json(silent=True) or {}
    values, error = trek_values(data, trek)
    if error:
        return jsonify(error=error), 400
    for key, value in values.items():
        setattr(trek, key, value)
    db.session.commit()
    return jsonify(trek=trek_data(trek))


@admin.delete("/treks/<int:trek_id>")
@role_required("admin")
def delete_trek(trek_id):
    trek = Trek.query.filter_by(id=trek_id, is_deleted=False).first_or_404()
    trek.is_deleted = True
    db.session.commit()
    return jsonify(message="Trek deleted")


@admin.get("/staff")
@role_required("admin")
def list_staff():
    staff = StaffProfile.query.filter_by(is_deleted=False).all()
    treks = Trek.query.filter_by(is_deleted=False, staff_id=None).all()
    return jsonify(
        staff=[staff_data(profile) for profile in staff],
        unassigned_treks=[trek_data(trek) for trek in treks],
    )


@admin.post("/staff")
@role_required("admin")
def create_staff():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    email = str(data.get("email", "")).strip()
    password = str(data.get("password", ""))
    contact = str(data.get("contact", "")).strip()
    experience = str(data.get("experience", "")).strip()
    specialization = str(data.get("specialization", "")).strip()
    if not all((username, email, password, contact, experience, specialization)):
        return jsonify(error="Complete all staff fields"), 400
    if len(password) < 6:
        return jsonify(error="Password must be at least 6 characters"), 400
    if User.query.filter_by(email=email).first():
        return jsonify(error="Email already registered"), 409
    user = User(username=username, email=email, role="staff")
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    profile = StaffProfile(
        user_id=user.id,
        contact_number=contact,
        experience=experience,
        specialization=specialization,
        status="pending",
        is_deleted=False,
    )
    db.session.add(profile)
    db.session.commit()
    return jsonify(staff=staff_data(profile)), 201


@admin.patch("/staff/<int:profile_id>/status")
@role_required("admin")
def update_staff_status(profile_id):
    profile = StaffProfile.query.filter_by(id=profile_id, is_deleted=False).first_or_404()
    action = (request.get_json(silent=True) or {}).get("action")
    if action not in ("approve", "blacklist"):
        return jsonify(error="Invalid staff action"), 400
    profile.status = "active" if action == "approve" else "blacklisted"
    db.session.commit()
    return jsonify(staff=staff_data(profile))


@admin.post("/staff/<int:profile_id>/assign/<int:trek_id>")
@role_required("admin")
def assign_staff(profile_id, trek_id):
    profile = StaffProfile.query.filter_by(id=profile_id, is_deleted=False).first_or_404()
    trek = Trek.query.filter_by(
        id=trek_id,
        is_deleted=False,
        staff_id=None,
    ).first_or_404()
    trek.staff_id = profile.id
    db.session.commit()
    return jsonify(message="Trek assigned")


@admin.get("/users")
@role_required("admin")
def list_users():
    users = User.query.filter_by(role="trekker", is_deleted=False).all()
    return jsonify(users=[user_data(user) for user in users])


@admin.patch("/users/<int:user_id>/status")
@role_required("admin")
def update_user_status(user_id):
    user = User.query.filter_by(
        id=user_id,
        role="trekker",
        is_deleted=False,
    ).first_or_404()
    action = (request.get_json(silent=True) or {}).get("action")
    if action != "blacklist":
        return jsonify(error="Invalid user action"), 400
    user.is_deleted = True
    db.session.commit()
    return jsonify(message="Trekker blacklisted")
