from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from sqlalchemy import event, inspect
from sqlalchemy.orm import Session
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()
SYSTEM_ADMIN_USER_ID = "admin"

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(50), unique=True)
    username = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)
    contact_number = db.Column(db.String(30))
    role = db.Column(db.String(20), nullable=False)
    is_deleted = db.Column(db.Boolean, default=False)
    staff_profile = db.relationship("StaffProfile", back_populates="user", uselist=False)
    trekker_profile = db.relationship("TrekkerProfile", back_populates="user", uselist=False)

    def set_password(self, value):
        self.password = generate_password_hash(value)

    def check_password(self, value):
        return check_password_hash(self.password, value)

class StaffProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True)
    contact_number = db.Column(db.String(30))
    experience = db.Column(db.String(120))
    specialization = db.Column(db.String(120))
    status = db.Column(db.String(20), default="pending")
    is_deleted = db.Column(db.Boolean, default=False)
    user = db.relationship("User", back_populates="staff_profile")
    treks = db.relationship("Trek", back_populates="staff")

class TrekkerProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True)
    contact_number = db.Column(db.String(30))
    profile_photo_url = db.Column(db.String(500))
    gender = db.Column(db.String(30))
    blood_group = db.Column(db.String(10))
    is_deleted = db.Column(db.Boolean, default=False)
    user = db.relationship("User", back_populates="trekker_profile")
    bookings = db.relationship("Booking", back_populates="trekker")

class Trek(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.Integer, db.ForeignKey("staff_profile.id"), nullable=True)
    name = db.Column(db.String(120), nullable=False)
    location = db.Column(db.String(120), nullable=False)
    duration = db.Column(db.String(50))
    available_slots = db.Column(db.Integer, default=0)
    total_slots = db.Column(db.Integer, default=0)
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    description = db.Column(db.Text)
    image_url = db.Column(db.String(300))
    difficulty = db.Column(db.String(20), default="Moderate")
    status = db.Column(db.String(20), default="Open")
    is_deleted = db.Column(db.Boolean, default=False)
    staff = db.relationship("StaffProfile", back_populates="treks")
    bookings = db.relationship("Booking", back_populates="trek")

    def update_status(self):
        if self.status not in ("Open", "Full"):
            return
        self.status = "Full" if self.available_slots == 0 else "Open"

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    trek_id = db.Column(db.Integer, db.ForeignKey("trek.id"), nullable=False)
    trekker_id = db.Column(db.Integer, db.ForeignKey("trekker_profile.id"), nullable=False)
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    participants = db.Column(db.Integer, default=1)
    status = db.Column(db.String(20), default="Booked")
    payment_status = db.Column(db.String(20), default="Paid")
    is_deleted = db.Column(db.Boolean, default=False)
    trek = db.relationship("Trek", back_populates="bookings")
    trekker = db.relationship("TrekkerProfile", back_populates="bookings")


@event.listens_for(Session, "before_flush")
def protect_system_admin(session, flush_context, instances):
    for user in session.deleted:
        if isinstance(user, User) and user.user_id == SYSTEM_ADMIN_USER_ID:
            raise ValueError("The system admin account cannot be deleted")

    for user in session.dirty:
        if not isinstance(user, User):
            continue
        previous_ids = inspect(user).attrs.user_id.history.deleted
        was_system_admin = (
            user.user_id == SYSTEM_ADMIN_USER_ID
            or SYSTEM_ADMIN_USER_ID in previous_ids
        )
        if was_system_admin and (
            user.user_id != SYSTEM_ADMIN_USER_ID
            or user.role != "admin"
            or user.is_deleted
        ):
            raise ValueError("The system admin account cannot be deleted or disabled")