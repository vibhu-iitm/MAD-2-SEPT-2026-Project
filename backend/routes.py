import csv
import io
import re
from datetime import datetime
from functools import wraps
from pathlib import Path

import redis
from flask import Blueprint, Response, current_app, g, jsonify, request, send_from_directory
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from backend.models import Booking, Trek, User, db

api = Blueprint("api", __name__, url_prefix="/api")
redis_client = redis.Redis.from_url("redis://localhost:6379/0", decode_responses=True)
DIFFICULTIES = {"Easy", "Moderate", "Hard"}
TREK_STATUSES = {"Open", "Closed", "Completed"}


# Authentication and authorization helpers
def token_serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="tma-auth")


def current_user_required(*roles):
    """Require a valid login and, when provided, one of the listed roles."""
    def decorate(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            authorization = request.headers.get("Authorization", "")
            token = authorization.removeprefix("Bearer ").strip()
            if not token:
                return jsonify(error="Authentication required."), 401
            try:
                data = token_serializer().loads(token, max_age=604800)
            except (BadSignature, SignatureExpired):
                return jsonify(error="Your session is invalid or has expired."), 401
            user = db.session.get(User, data.get("user_id"))
            if user is None or not user.is_active or not user.is_approved:
                return jsonify(error="This account cannot access the application."), 403
            if roles and user.role not in roles:
                return jsonify(error="You do not have permission to do that."), 403
            g.current_user = user
            return view(*args, **kwargs)

        return wrapped

    return decorate


# Convert model objects into dictionaries for API responses.
def user_data(user):
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "mobile": user.mobile,
        "role": user.role,
        "is_approved": user.is_approved,
        "is_active": user.is_active,
    }


def trek_data(trek):
    return {
        "id": trek.id,
        "name": trek.name,
        "location": trek.location,
        "difficulty": trek.difficulty,
        "duration": trek.duration,
        "available_slots": trek.available_slots,
        "price": trek.price,
        "start_date": trek.start_date,
        "end_date": trek.end_date,
        "description": trek.description,
        "status": trek.status,
        "assigned_staff_id": trek.assigned_staff_id,
    }


def booking_data(booking):
    return {
        "id": booking.id,
        "user_id": booking.user_id,
        "trek_id": booking.trek_id,
        "booking_date": booking.booking_date.isoformat(),
        "status": booking.status,
        "trek": trek_data(booking.trek),
        "user": user_data(booking.user),
    }


def invalidate_treks_cache():
    # Keep cached trek listings in sync with all booking and admin changes.
    redis_client.delete("tma:treks")


# Check trek form data before creating or updating a trek.
def validate_trek(data):
    """Return an error message for invalid data, or None when it is valid."""
    required = (
        "name", "location", "difficulty", "duration", "available_slots",
        "price", "start_date", "end_date",
    )
    if any(data.get(field) in (None, "") for field in required):
        return "Complete all required trek fields."
    if data["difficulty"] not in DIFFICULTIES:
        return "Choose a valid difficulty."
    if data.get("status", "Open") not in TREK_STATUSES:
        return "Choose a valid trek status."
    try:
        duration = int(data["duration"])
        slots = int(data["available_slots"])
        price = float(data["price"])
        start = datetime.strptime(data["start_date"], "%Y-%m-%d").date()
        end = datetime.strptime(data["end_date"], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return "Dates, duration, slots, and price must be valid."
    if duration < 1 or slots < 0 or price < 0 or end < start:
        return "Use positive duration, non-negative slots and price, and valid dates."
    return None


def save_trek_fields(trek, data):
    """Copy validated form values onto a trek."""
    trek.name = data["name"].strip()
    trek.location = data["location"].strip()
    trek.difficulty = data["difficulty"]
    trek.duration = int(data["duration"])
    trek.available_slots = int(data["available_slots"])
    trek.price = float(data["price"])
    trek.start_date = data["start_date"]
    trek.end_date = data["end_date"]
    trek.description = (data.get("description") or "").strip()
    trek.status = data.get("status", trek.status or "Open")


def assigned_trek(trek_id):
    """Return a staff member's assigned trek or an API error response."""
    trek = db.session.get(Trek, trek_id)
    if trek is None:
        return None, (jsonify(error="Trek not found."), 404)
    if trek.assigned_staff_id != g.current_user.id:
        return None, (jsonify(error="This trek is not assigned to you."), 403)
    return trek, None


# Registration and login
@api.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    mobile = (data.get("mobile") or "").strip()
    password = data.get("password") or ""
    role = data.get("role", "user")
    if not username or len(password) < 8:
        return jsonify(error="Enter a username and a password of at least 8 characters."), 400
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify(error="Enter a valid email address."), 400
    if not re.fullmatch(r"\d{10}", mobile):
        return jsonify(error="Mobile number must contain exactly 10 digits."), 400
    if role not in {"user", "staff"}:
        return jsonify(error="Choose User or Trek Staff."), 400
    if User.query.filter(
        (User.username == username) | (User.email == email)
    ).first():
        return jsonify(error="That username or email address is already registered."), 409
    user = User(
        username=username,
        password_hash=generate_password_hash(password),
        email=email,
        mobile=mobile,
        role=role,
        is_approved=(role == "user"),
    )
    db.session.add(user)
    db.session.commit()
    message = "Registration complete."
    if role == "staff":
        message = "Registration complete. Admin approval is required before staff can log in."
    return jsonify(message=message), 201


@api.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(username=(data.get("username") or "").strip()).first()
    if user is None or not check_password_hash(user.password_hash, data.get("password") or ""):
        return jsonify(error="Invalid username or password."), 401
    if not user.is_active:
        return jsonify(error="This account has been deactivated. Contact an administrator."), 403
    if not user.is_approved:
        return jsonify(error="Your staff account is waiting for admin approval."), 403
    return jsonify(token=token_serializer().dumps({"user_id": user.id}), user=user_data(user))


# Trek listings and administration
@api.get("/treks")
@current_user_required()
def get_treks():
    if g.current_user.role == "staff":
        trek_list = Trek.query.filter_by(assigned_staff_id=g.current_user.id).order_by(Trek.id.desc()).all()
        return jsonify(
            treks=[
                {
                    **trek_data(trek),
                    "participant_count": Booking.query.filter_by(
                        trek_id=trek.id, status="Booked"
                    ).count(),
                }
                for trek in trek_list
            ]
        )
    try:
        cached = redis_client.get("tma:treks")
        if cached:
            return current_app.response_class(cached, mimetype="application/json")
        trek_list = Trek.query.order_by(Trek.id.desc()).all()
        response = jsonify(treks=[trek_data(trek) for trek in trek_list])
        redis_client.setex("tma:treks", 60, response.get_data(as_text=True))
        return response
    except redis.RedisError:
        current_app.logger.exception("Redis could not serve the trek listing.")
        return jsonify(error="Trek listing cache is unavailable. Try again shortly."), 503


@api.get("/admin/summary")
@current_user_required("admin")
def admin_summary():
    return jsonify(
        treks=Trek.query.count(),
        users=User.query.filter_by(role="user").count(),
        staff=User.query.filter_by(role="staff").count(),
        bookings=Booking.query.count(),
    )


@api.get("/admin/personnel")
@current_user_required("admin")
def list_personnel():
    people = User.query.filter(User.role != "admin").order_by(User.username).all()
    return jsonify(personnel=[user_data(person) for person in people])


@api.post("/admin/personnel")
@current_user_required("admin")
def create_staff():
    data = request.get_json(silent=True) or {}
    username = data.get("username") or ""
    email = data.get("email") or ""
    mobile = data.get("mobile") or ""
    password = data.get("password") or ""

    if not all(isinstance(value, str) for value in (username, email, mobile, password)):
        return jsonify(error="Staff details must be text."), 400
    username = username.strip()
    email = email.strip().lower()
    mobile = mobile.strip()
    if not username or len(password) < 8:
        return jsonify(error="Enter a username and a password of at least 8 characters."), 400
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify(error="Enter a valid email address."), 400
    if not re.fullmatch(r"\d{10}", mobile):
        return jsonify(error="Mobile number must contain exactly 10 digits."), 400
    if User.query.filter(
        (User.username == username) | (User.email == email)
    ).first():
        return jsonify(error="That username or email address is already registered."), 409

    staff = User(
        username=username,
        password_hash=generate_password_hash(password),
        email=email,
        mobile=mobile,
        role="staff",
        is_approved=True,
        is_active=True,
    )
    db.session.add(staff)
    db.session.commit()
    return jsonify(personnel=user_data(staff)), 201


@api.get("/admin/reports")
@current_user_required("admin")
def admin_trek_reports():
    trek_list = Trek.query.order_by(Trek.start_date.desc(), Trek.id.desc()).all()
    reports = []
    for trek in trek_list:
        bookings = Booking.query.filter_by(trek_id=trek.id).order_by(
            Booking.booking_date.asc()
        ).all()
        booked = sum(booking.status == "Booked" for booking in bookings)
        completed = sum(booking.status == "Completed" for booking in bookings)
        cancelled = sum(booking.status == "Cancelled" for booking in bookings)
        report = trek_data(trek)
        report.update(
            booked_participants=booked,
            completed_participants=completed,
            cancelled_bookings=cancelled,
            estimated_value=round(trek.price * booked, 2),
            participants=[
                {
                    "username": booking.user.username,
                    "email": booking.user.email,
                    "mobile": booking.user.mobile,
                    "status": booking.status,
                    "booking_date": booking.booking_date.isoformat(),
                }
                for booking in bookings
            ],
        )
        reports.append(report)
    return jsonify(reports=reports)


@api.patch("/admin/personnel/<int:user_id>")
@current_user_required("admin")
def update_personnel(user_id):
    person = db.session.get(User, user_id)
    if person is None or person.role == "admin":
        return jsonify(error="Personnel member not found."), 404
    data = request.get_json(silent=True) or {}
    if "is_approved" in data:
        person.is_approved = bool(data["is_approved"])
    if "is_active" in data:
        person.is_active = bool(data["is_active"])
    db.session.commit()
    return jsonify(person=user_data(person))


@api.patch("/profile")
@current_user_required()
def update_profile():
    data = request.get_json(silent=True) or {}
    username = data.get("username") or ""
    email = data.get("email") or ""
    mobile = data.get("mobile") or ""
    password = data.get("password") or ""

    if not all(isinstance(value, str) for value in (username, email, mobile, password)):
        return jsonify(error="Profile details must be text."), 400
    username = username.strip()
    email = email.strip().lower()
    mobile = mobile.strip()
    if not username:
        return jsonify(error="Username is required."), 400
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify(error="Enter a valid email address."), 400
    if not re.fullmatch(r"\d{10}", mobile):
        return jsonify(error="Mobile number must contain exactly 10 digits."), 400
    if password and len(password) < 8:
        return jsonify(error="A new password must contain at least 8 characters."), 400

    duplicate = User.query.filter(
        ((User.username == username) | (User.email == email)),
        User.id != g.current_user.id,
    ).first()
    if duplicate:
        return jsonify(error="That username or email address is already in use."), 409

    user = g.current_user
    user.username = username
    user.email = email
    user.mobile = mobile
    if password:
        user.password_hash = generate_password_hash(password)
    db.session.commit()
    return jsonify(user=user_data(user))


@api.post("/admin/treks")
@current_user_required("admin")
def create_trek():
    data = request.get_json(silent=True) or {}
    error = validate_trek(data)
    if error:
        return jsonify(error=error), 400
    trek = Trek()
    save_trek_fields(trek, data)
    staff_id = data.get("assigned_staff_id")
    if staff_id:
        staff = db.session.get(User, staff_id)
        if staff is None or staff.role != "staff":
            return jsonify(error="Choose a valid staff member."), 400
        trek.assigned_staff_id = staff.id
    db.session.add(trek)
    db.session.commit()
    try:
        invalidate_treks_cache()
    except redis.RedisError:
        current_app.logger.exception("Trek was saved but Redis cache invalidation failed.")
        return jsonify(error="Trek saved, but cache invalidation failed. Retry after checking Redis."), 503
    return jsonify(trek=trek_data(trek)), 201


@api.patch("/admin/treks/<int:trek_id>")
@current_user_required("admin")
def admin_update_trek(trek_id):
    trek = db.session.get(Trek, trek_id)
    if trek is None:
        return jsonify(error="Trek not found."), 404
    data = request.get_json(silent=True) or {}
    if "assigned_staff_id" in data:
        staff_id = data["assigned_staff_id"]
        staff = db.session.get(User, staff_id) if staff_id else None
        if staff_id and (staff is None or staff.role != "staff"):
            return jsonify(error="Choose a valid staff member."), 400
        trek.assigned_staff_id = staff.id if staff else None
    if "available_slots" in data and "name" not in data:
        try:
            slots = int(data["available_slots"])
        except (TypeError, ValueError):
            return jsonify(error="Available slots must be a non-negative number."), 400
        if slots < 0:
            return jsonify(error="Available slots must be a non-negative number."), 400
        trek.available_slots = slots
        if "status" in data:
            if data["status"] not in TREK_STATUSES:
                return jsonify(error="Choose a valid trek status."), 400
            trek.status = data["status"]
    elif "name" in data:
        error = validate_trek(data)
        if error:
            return jsonify(error=error), 400
        save_trek_fields(trek, data)
    db.session.commit()
    try:
        invalidate_treks_cache()
    except redis.RedisError:
        current_app.logger.exception("Trek was updated but Redis cache invalidation failed.")
        return jsonify(error="Trek updated, but cache invalidation failed. Retry after checking Redis."), 503
    return jsonify(trek=trek_data(trek))


@api.delete("/admin/treks/<int:trek_id>")
@current_user_required("admin")
def delete_trek(trek_id):
    trek = db.session.get(Trek, trek_id)
    if trek is None:
        return jsonify(error="Trek not found."), 404
    Booking.query.filter_by(trek_id=trek.id).delete()
    db.session.delete(trek)
    db.session.commit()
    try:
        invalidate_treks_cache()
    except redis.RedisError:
        current_app.logger.exception("Trek was deleted but Redis cache invalidation failed.")
        return jsonify(error="Trek deleted, but cache invalidation failed. Retry after checking Redis."), 503
    return jsonify(message="Trek deleted.")


# User booking management
@api.post("/bookings")
@current_user_required("user")
def create_booking():
    data = request.get_json(silent=True) or {}
    trek = db.session.get(Trek, data.get("trek_id"))
    if trek is None:
        return jsonify(error="Trek not found."), 404
    if trek.status != "Open" or trek.available_slots <= 0:
        return jsonify(error="This trek is not available for booking."), 409
    existing = Booking.query.filter_by(
        user_id=g.current_user.id, trek_id=trek.id, status="Booked"
    ).first()
    if existing:
        return jsonify(error="You already have an active booking for this trek."), 409
    trek.available_slots -= 1
    booking = Booking(user_id=g.current_user.id, trek_id=trek.id)
    db.session.add(booking)
    db.session.commit()
    try:
        invalidate_treks_cache()
    except redis.RedisError:
        current_app.logger.exception("Booking saved but Redis cache invalidation failed.")
        return jsonify(error="Booking saved, but cache invalidation failed. Retry after checking Redis."), 503
    return jsonify(booking=booking_data(booking)), 201


@api.get("/bookings")
@current_user_required("user")
def my_bookings():
    bookings = Booking.query.filter_by(user_id=g.current_user.id).order_by(
        Booking.booking_date.desc()
    ).all()
    return jsonify(bookings=[booking_data(booking) for booking in bookings])


def cancel_booking(booking):
    """Cancel an active booking and return its slot to the trek."""
    if booking.status != "Booked":
        return jsonify(error="This booking is not active."), 409
    booking.status = "Cancelled"
    booking.trek.available_slots += 1
    db.session.commit()
    try:
        invalidate_treks_cache()
    except redis.RedisError:
        current_app.logger.exception("Booking cancelled but Redis cache invalidation failed.")
        return jsonify(error="Booking cancelled, but cache invalidation failed. Retry after checking Redis."), 503
    return jsonify(message="Booking cancelled.")


@api.delete("/bookings/<int:booking_id>")
@current_user_required("user", "staff")
def remove_booking(booking_id):
    booking = db.session.get(Booking, booking_id)
    if booking is None:
        return jsonify(error="Booking not found."), 404
    if g.current_user.role == "user":
        if booking.user_id != g.current_user.id:
            return jsonify(error="You can only cancel your own bookings."), 403
    elif booking.trek.assigned_staff_id != g.current_user.id:
        return jsonify(error="This trek is not assigned to you."), 403
    return cancel_booking(booking)


# Staff trek and participant management
@api.patch("/staff/treks/<int:trek_id>")
@current_user_required("staff")
def update_assigned_trek(trek_id):
    trek, error_response = assigned_trek(trek_id)
    if error_response:
        return error_response
    data = request.get_json(silent=True) or {}
    try:
        slots = int(data.get("available_slots", trek.available_slots))
    except (TypeError, ValueError):
        return jsonify(error="Available slots must be a non-negative number."), 400
    status = data.get("status", trek.status)
    if slots < 0 or status not in TREK_STATUSES:
        return jsonify(error="Choose a valid status and non-negative slot count."), 400
    trek.available_slots = slots
    trek.status = status
    db.session.commit()
    try:
        invalidate_treks_cache()
    except redis.RedisError:
        current_app.logger.exception("Trek was updated but Redis cache invalidation failed.")
        return jsonify(error="Trek updated, but cache invalidation failed. Retry after checking Redis."), 503
    return jsonify(trek=trek_data(trek))


@api.get("/staff/treks/<int:trek_id>/participants")
@current_user_required("staff")
def trek_participants(trek_id):
    trek, error_response = assigned_trek(trek_id)
    if error_response:
        return error_response
    bookings = Booking.query.filter_by(trek_id=trek.id, status="Booked").all()
    return jsonify(participants=[booking_data(booking) for booking in bookings])


@api.get("/staff/treks/<int:trek_id>/participants/export")
@current_user_required("staff")
def export_trek_participants(trek_id):
    trek, error_response = assigned_trek(trek_id)
    if error_response:
        return error_response
    bookings = Booking.query.filter_by(
        trek_id=trek.id, status="Booked"
    ).order_by(Booking.booking_date.asc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["User ID", "Username", "Email", "Mobile", "Booking Status", "Booking Date"])
    for booking in bookings:
        writer.writerow([
            booking.user_id,
            booking.user.username,
            booking.user.email,
            booking.user.mobile,
            booking.status,
            booking.booking_date.isoformat(),
        ])
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="trek-{trek.id}-participants.csv"'},
    )


# Asynchronous booking exports
@api.post("/exports")
@current_user_required("user")
def start_export():
    from backend.tasks import export_bookings

    task = export_bookings.delay(g.current_user.id)
    return jsonify(task_id=task.id), 202


@api.get("/exports/<task_id>")
@current_user_required("user")
def export_status(task_id):
    from backend.tasks import celery

    result = celery.AsyncResult(task_id)
    if result.failed():
        current_app.logger.error("Booking export task %s failed: %s", task_id, result.info)
        return jsonify(error="The booking export failed. Please try again."), 500
    if not result.ready():
        return jsonify(status="processing")
    filename = result.result
    if not isinstance(filename, str) or not filename.startswith(
        "user_" + str(g.current_user.id) + "_"
    ):
        return jsonify(error="Export is unavailable for this account."), 403
    return jsonify(status="ready", download_url=f"/api/exports/download/{filename}")


@api.get("/exports/download/<path:filename>")
@current_user_required("user")
def download_export(filename):
    if not filename.startswith("user_" + str(g.current_user.id) + "_") or "/" in filename or "\\" in filename:
        return jsonify(error="Export is unavailable for this account."), 403
    export_folder = Path(current_app.root_path).parent / "exports"
    return send_from_directory(export_folder, filename, as_attachment=True)
