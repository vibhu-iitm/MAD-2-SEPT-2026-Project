from functools import wraps
from urllib.parse import parse_qs, quote, urlparse

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_user, logout_user

from backend.models import db, StaffProfile, TrekkerProfile, User
from backend.serializers import user_data

auth = Blueprint("auth", __name__)


def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify(error="Authentication required"), 401
            if current_user.role != role:
                return jsonify(error="You are not allowed to perform this action"), 403
            return view(*args, **kwargs)

        return wrapped

    return decorator


@auth.get("/me")
def me():
    if not current_user.is_authenticated:
        return jsonify(user=None)
    return jsonify(user=user_data(current_user))


@auth.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    identifier = str(data.get("identifier", "")).strip()
    password = str(data.get("password", ""))
    user = User.query.filter_by(user_id=identifier, is_deleted=False).first()
    if not user and identifier.isdigit():
        user = User.query.filter_by(id=int(identifier), is_deleted=False).first()
    if not user:
        user = User.query.filter_by(email=identifier, is_deleted=False).first()
    if not user or not user.check_password(password):
        return jsonify(error="Invalid user ID/email or password"), 401
    if user.role == "staff" and (
        not user.staff_profile
        or user.staff_profile.status not in ("active", "approved")
    ):
        return jsonify(error="Your staff account is waiting for admin approval"), 403
    login_user(user)
    return jsonify(user=user_data(user))


@auth.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    email = str(data.get("email", "")).strip()
    role = data.get("role")
    contact_number = str(data.get("contact_number", "")).strip()
    password = str(data.get("password", ""))
    confirm_password = str(data.get("confirm_password", ""))

    if role not in ("trekker", "staff"):
        return jsonify(error="Choose Trekker User or Staff to register"), 400
    if not username or not email or not contact_number:
        return jsonify(error="Name, email, and contact number are required"), 400
    if User.query.filter_by(email=email).first():
        return jsonify(error="Email already registered"), 409
    if len(password) < 6:
        return jsonify(error="Password must be at least 6 characters"), 400
    if password != confirm_password:
        return jsonify(error="Passwords do not match"), 400

    prefix = "TR-" if role == "trekker" else "ST-"
    user_id = prefix + email.split("@")[0]
    if User.query.filter_by(user_id=user_id).first():
        return jsonify(error="A user with this login ID already exists"), 409

    user = User(
        user_id=user_id,
        username=username,
        email=email,
        role=role,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    if role == "trekker":
        db.session.add(TrekkerProfile(user_id=user.id, contact_number=contact_number))
        message = "Registration successful"
    else:
        db.session.add(
            StaffProfile(
                user_id=user.id,
                contact_number=contact_number,
                status="pending",
            )
        )
        message = "Staff registration submitted and is waiting for admin approval"
    db.session.commit()
    return jsonify(message=message, user_id=user_id), 201


@auth.post("/logout")
def logout():
    if current_user.is_authenticated:
        logout_user()
    return jsonify(message="Logged out")


def normalize_profile_photo_url(value):
    value = value.strip()
    if not value:
        return ""

    try:
        parsed = urlparse(value)
        hostname = (parsed.hostname or "").lower()
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Enter a valid Google Drive image link") from exc

    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Enter a valid image URL or Google Drive share link")

    drive_hosts = (
        "drive.google.com",
        "www.drive.google.com",
        "drive.usercontent.google.com",
    )
    if hostname in drive_hosts:
        file_id = ""
        path_parts = parsed.path.split("/")
        if "d" in path_parts:
            id_index = path_parts.index("d") + 1
            if id_index < len(path_parts):
                file_id = path_parts[id_index]
        if not file_id:
            file_id = parse_qs(parsed.query).get("id", [""])[0]
        if not file_id:
            raise ValueError("The Google Drive link does not contain a file ID")
        resource_key = parse_qs(parsed.query).get("resourcekey", [""])[0]
        thumbnail_url = (
            "https://drive.google.com/thumbnail?id="
            + quote(file_id, safe="")
            + "&sz=w600"
        )
        if resource_key:
            thumbnail_url += "&resourcekey=" + quote(resource_key, safe="")
        return thumbnail_url

    is_googleusercontent = hostname == "googleusercontent.com" or hostname.endswith(
        ".googleusercontent.com"
    )
    if (
        is_googleusercontent
        and not parsed.username
        and not parsed.password
        and port in (None, 443)
    ):
        return parsed._replace(scheme="https", netloc=parsed.netloc).geturl()

    if (
        hostname == "imgs.search.brave.com"
        and not parsed.username
        and not parsed.password
        and port in (None, 443)
    ):
        return parsed._replace(scheme="https", netloc=parsed.netloc).geturl()

    raise ValueError("Use a Google Drive share link or a supported public image URL")


@auth.get("/profile")
def get_profile():
    if not current_user.is_authenticated:
        return jsonify(error="Authentication required"), 401
    return jsonify(user=user_data(current_user))


@auth.put("/profile")
def update_profile():
    if not current_user.is_authenticated:
        return jsonify(error="Authentication required"), 401
    data = request.get_json(silent=True) or {}
    if current_user.role == "admin":
        if set(data) - {"contact_number"}:
            return jsonify(error="Admins may only update their contact number"), 403
        current_user.contact_number = str(data.get("contact_number", "")).strip()
        db.session.commit()
        return jsonify(message="Contact number updated successfully", user=user_data(current_user))

    if current_user.role == "staff":
        if set(data) - {"contact_number", "new_password", "confirm_password"}:
            return jsonify(error="Staff may only update their contact number and password"), 403
        if not current_user.staff_profile:
            return jsonify(error="Staff profile not found"), 409
        new_password = str(data.get("new_password", "")).strip()
        confirm_password = str(data.get("confirm_password", "")).strip()
        if new_password and len(new_password) < 6:
            return jsonify(error="New password must be at least 6 characters"), 400
        if new_password != confirm_password:
            return jsonify(error="New password and confirmation do not match"), 400
        current_user.staff_profile.contact_number = str(
            data.get("contact_number", "")
        ).strip()
        if new_password:
            current_user.set_password(new_password)
        db.session.commit()
        return jsonify(message="Profile updated successfully", user=user_data(current_user))

    profile = current_user.trekker_profile
    username = str(data.get("username", "")).strip()
    contact_number = str(data.get("contact_number", "")).strip()
    new_password = str(data.get("new_password", "")).strip()
    confirm_password = str(data.get("confirm_password", "")).strip()
    gender = str(data.get("gender", "")).strip()
    blood_group = str(data.get("blood_group", "")).strip()
    profile_photo_url = profile.profile_photo_url or "" if profile else ""

    if not username:
        return jsonify(error="Name is required"), 400
    if new_password and len(new_password) < 6:
        return jsonify(error="New password must be at least 6 characters"), 400
    if new_password != confirm_password:
        return jsonify(error="New password and confirmation do not match"), 400
    if profile and gender not in ("", "Male", "Female", "Non-binary", "Prefer not to say"):
        return jsonify(error="Choose a valid gender option"), 400
    if profile and blood_group not in ("", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"):
        return jsonify(error="Choose a valid blood group"), 400
    if profile:
        try:
            profile_photo_url = normalize_profile_photo_url(
                str(data.get("profile_photo_url", ""))
            )
        except ValueError as exc:
            return jsonify(error=str(exc)), 400

    current_user.username = username
    if profile:
        profile.contact_number = contact_number
        profile.profile_photo_url = profile_photo_url
        profile.gender = gender or None
        profile.blood_group = blood_group or None
    elif current_user.staff_profile:
        current_user.staff_profile.contact_number = contact_number
    if new_password:
        current_user.set_password(new_password)
    db.session.commit()
    return jsonify(message="Profile updated successfully", user=user_data(current_user))
