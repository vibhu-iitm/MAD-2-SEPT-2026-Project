import csv
import os
import smtplib
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path

from celery import Celery
from celery.schedules import crontab
from sqlalchemy import func

from backend.app import app
from backend.models import Booking, Trek, User, db

# Celery uses Redis to queue tasks and keep their results.
celery = Celery(
    "tma_v2",
    broker=os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/1"),
    backend=os.environ.get("CELERY_RESULT_BACKEND", "redis://localhost:6379/1"),
)

# Celery Beat runs reminders daily and the report on the first of each month.
celery.conf.update(
    timezone="UTC",
    beat_schedule={
        "daily-trek-reminders": {
            "task": "backend.tasks.send_trek_reminders",
            "schedule": 86400.0,
        },
        "monthly-activity-report": {
            "task": "backend.tasks.send_monthly_report",
            "schedule": crontab(day_of_month=1, hour=8, minute=0),
        },
    },
)
EXPORT_FOLDER = Path(__file__).resolve().parent.parent / "exports"


def send_email(recipient, subject, body, html=False):
    """Send an email if SMTP is configured and a recipient is available."""
    host = os.environ.get("SMTP_HOST")
    if not host or not recipient:
        return False
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = os.environ.get("SMTP_FROM", "tma@localhost")
    message["To"] = recipient
    if html:
        message.set_content("This report is available in HTML format.")
        message.add_alternative(body, subtype="html")
    else:
        message.set_content(body)
    port = int(os.environ.get("SMTP_PORT", "1025"))
    with smtplib.SMTP(host, port, timeout=10) as server:
        if os.environ.get("SMTP_USERNAME"):
            server.starttls()
            server.login(os.environ["SMTP_USERNAME"], os.environ["SMTP_PASSWORD"])
        server.send_message(message)
    return True


@celery.task(name="backend.tasks.send_trek_reminders")
def send_trek_reminders():
    """Email users who have a booked trek starting tomorrow."""
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    with app.app_context():
        treks = Trek.query.filter_by(start_date=tomorrow).all()
        for trek in treks:
            bookings = Booking.query.filter_by(trek_id=trek.id, status="Booked").all()
            for booking in bookings:
                text = (
                    f"Reminder: your trek {trek.name} in {trek.location} "
                    f"starts on {trek.start_date}."
                )
                print(f"{booking.user.email}: {text}")
                send_email(booking.user.email, "Upcoming trek reminder", text)
    return f"Processed reminders for {tomorrow}."


@celery.task(name="backend.tasks.send_monthly_report")
def send_monthly_report():
    """Build and email a summary of the previous month's trek activity."""
    today = date.today()
    month_start = today.replace(day=1)
    previous_month_end = month_start - timedelta(days=1)
    previous_month_start = previous_month_end.replace(day=1)

    with app.app_context():
        # Find completed treks that ended during the previous month.
        conducted = Trek.query.filter(
            Trek.status == "Completed",
            Trek.end_date >= previous_month_start.isoformat(),
            Trek.end_date <= previous_month_end.isoformat(),
        ).all()
        trek_ids = [trek.id for trek in conducted]

        # Count booked and completed participants on those treks.
        participant_total = 0
        if trek_ids:
            participant_total = Booking.query.filter(
                Booking.trek_id.in_(trek_ids),
                Booking.status.in_(("Booked", "Completed")),
            ).count()

        # Find the five treks with the most bookings during the month.
        popular_query = (
            db.session.query(
                Trek.name,
                func.count(Booking.id).label("participants"),
            )
            .join(Booking)
            .filter(
                Booking.booking_date
                >= datetime.combine(previous_month_start, datetime.min.time()),
                Booking.booking_date
                <= datetime.combine(previous_month_end, datetime.max.time()),
            )
            .group_by(Trek.id)
            .order_by(func.count(Booking.id).desc())
            .limit(5)
        )
        popular = popular_query.all()

        popular_items = []
        for name, participant_count in popular:
            popular_items.append(
                f"<li>{name}: {participant_count} participants</li>"
            )
        if not popular_items:
            popular_items.append("<li>No bookings recorded</li>")
        popular_html = "".join(popular_items)

        report = (
            f"<h1>Monthly TMA activity report</h1>"
            f"<p>Period: {previous_month_start} to {previous_month_end}</p>"
            f"<p>Treks conducted: {len(conducted)}</p>"
            f"<p>Participants on conducted treks: {participant_total}</p>"
            f"<h2>Popular treks</h2><ol>{popular_html}</ol>"
        )
        admin = User.query.filter_by(role="admin").first()
        if admin:
            send_email(
                admin.email,
                "TMA monthly activity report",
                report,
                html=True,
            )
        print(
            f"Monthly report for {previous_month_start} to {previous_month_end}: "
            f"{len(conducted)} treks, {participant_total} participants."
        )
    return "Monthly activity report generated."


@celery.task(name="backend.tasks.export_bookings")
def export_bookings(user_id):
    """Create a CSV file containing one user's booking history."""
    EXPORT_FOLDER.mkdir(parents=True, exist_ok=True)
    filename = f"user_{user_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}.csv"
    export_path = EXPORT_FOLDER / filename
    with app.app_context():
        bookings = Booking.query.filter_by(user_id=user_id).order_by(
            Booking.booking_date.desc()
        ).all()
        with export_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(
                ["User ID", "Trek Name", "Location", "Booking Status", "Booking Date", "Trek Dates"]
            )
            for booking in bookings:
                trek_dates = f"{booking.trek.start_date} to {booking.trek.end_date}"
                writer.writerow(
                    [
                        user_id,
                        booking.trek.name,
                        booking.trek.location,
                        booking.status,
                        booking.booking_date.isoformat(),
                        trek_dates,
                    ]
                )
    return filename
