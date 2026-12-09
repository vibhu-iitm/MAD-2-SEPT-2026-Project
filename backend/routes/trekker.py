import json
from datetime import datetime
from io import BytesIO
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from flask import Blueprint, jsonify, request, send_file
from flask_login import current_user
from PIL import Image as PILImage, ImageOps, UnidentifiedImageError
import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Flowable, Image as PdfImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from xml.sax.saxutils import escape
from backend.models import db, Trek, Booking
from backend.routes.auth import role_required
from backend.serializers import booking_data, trek_data

trekker = Blueprint("trekker", __name__)

def current_profile():
    return current_user.trekker_profile


class TicketPhotoError(Exception):
    pass


class CircularPhoto(Flowable):
    def __init__(self, image_buffer, size):
        super().__init__()
        self.image = ImageReader(image_buffer)
        self.width = size
        self.height = size
        self.border_width = 1.5

    def draw(self):
        canvas = self.canv
        center = self.width / 2
        radius = center - self.border_width / 2

        canvas.saveState()
        clip = canvas.beginPath()
        clip.circle(center, center, radius)
        canvas.clipPath(clip, stroke=0, fill=0)
        canvas.drawImage(
            self.image,
            0,
            0,
            width=self.width,
            height=self.height,
            mask="auto",
        )
        canvas.restoreState()

        canvas.setStrokeColor(colors.HexColor("#4f8060"))
        canvas.setLineWidth(self.border_width)
        canvas.circle(center, center, radius, stroke=1, fill=0)


def is_allowed_ticket_photo_url(url, initial=False):
    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return False

    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
        or port not in (None, 443)
        or not hostname
    ):
        return False

    if initial:
        return hostname in (
            "drive.google.com",
            "www.drive.google.com",
            "drive.usercontent.google.com",
            "imgs.search.brave.com",
        ) or hostname == "googleusercontent.com" or hostname.endswith(
            ".googleusercontent.com"
        )
    return (
        hostname in (
            "drive.google.com",
            "www.drive.google.com",
            "drive.usercontent.google.com",
            "imgs.search.brave.com",
        )
        or hostname == "googleusercontent.com"
        or hostname.endswith(".googleusercontent.com")
    )


class GooglePhotoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not is_allowed_ticket_photo_url(newurl):
            raise TicketPhotoError("The profile photo link redirected to an unsupported host")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def load_ticket_profile_photo(photo_url):
    if not photo_url:
        return None
    if not is_allowed_ticket_photo_url(photo_url, initial=True):
        raise TicketPhotoError("Use a publicly accessible Google Drive or supported image link for the ticket photo")

    request = Request(
        photo_url,
        headers={
            "Accept": "image/*",
            "User-Agent": "TrekkingManagement/1.0",
        },
    )
    try:
        opener = build_opener(GooglePhotoRedirectHandler())
        with opener.open(request, timeout=5) as response:
            if not is_allowed_ticket_photo_url(response.geturl()):
                raise TicketPhotoError("The profile photo link redirected to an unsupported host")
            image_data = response.read(5 * 1024 * 1024 + 1)
    except TicketPhotoError:
        raise
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        raise TicketPhotoError(
            "Could not load the profile photo. Check that its Google Drive access is set to anyone with the link."
        ) from exc

    if len(image_data) > 5 * 1024 * 1024:
        raise TicketPhotoError("The profile photo is too large to include in the ticket")

    try:
        with PILImage.open(BytesIO(image_data)) as source:
            if source.format not in ("JPEG", "PNG", "GIF", "WEBP"):
                raise TicketPhotoError("The profile photo must be a JPEG, PNG, GIF, or WebP image")
            if source.width > 5000 or source.height > 5000 or source.width * source.height > 16_000_000:
                raise TicketPhotoError("The profile photo dimensions are too large for the ticket")

            source.load()
            photo = ImageOps.exif_transpose(source)
            if "A" in photo.getbands() or "transparency" in photo.info:
                rgba_photo = photo.convert("RGBA")
                photo = PILImage.new("RGB", rgba_photo.size, "white")
                photo.paste(rgba_photo, mask=rgba_photo.getchannel("A"))
            else:
                photo = photo.convert("RGB")

            photo = ImageOps.fit(photo, (360, 360), method=PILImage.Resampling.LANCZOS)
            photo_buffer = BytesIO()
            photo.save(photo_buffer, format="JPEG", quality=88)
    except TicketPhotoError:
        raise
    except (UnidentifiedImageError, PILImage.DecompressionBombError, OSError) as exc:
        raise TicketPhotoError("The profile photo is not a supported image") from exc

    photo_buffer.seek(0)
    return photo_buffer


@trekker.get("/dashboard")
@role_required("trekker")
def dashboard():
    treks = Trek.query.filter_by(is_deleted=False).filter(Trek.available_slots > 0).all()
    bookings = Booking.query.filter_by(
        trekker_id=current_profile().id,
        is_deleted=False,
    ).order_by(Booking.booking_date.desc()).all()
    return jsonify(
        treks=[trek_data(trek) for trek in treks],
        bookings=[booking_data(booking) for booking in bookings],
    )


@trekker.get("/treks")
@role_required("trekker")
def treks():
    query = Trek.query.filter_by(is_deleted=False)
    difficulty = request.args.get("difficulty")
    location = request.args.get("location")
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    if location:
        query = query.filter(Trek.location.ilike("%" + location + "%"))
    return jsonify(treks=[trek_data(trek) for trek in query.all()])


@trekker.get("/treks/<int:trek_id>")
@role_required("trekker")
def trek_detail(trek_id):
    trek = Trek.query.filter_by(id=trek_id, is_deleted=False).first_or_404()
    active_booking = Booking.query.filter_by(
        trek_id=trek.id,
        trekker_id=current_profile().id,
        is_deleted=False,
        status="Booked",
    ).first()
    return jsonify(trek=trek_data(trek), already_booked=active_booking is not None)


@trekker.get("/history")
@role_required("trekker")
def history():
    rows = (
        Booking.query.filter_by(trekker_id=current_profile().id, is_deleted=False)
        .order_by(Booking.booking_date.desc(), Booking.id.desc())
        .all()
    )
    return jsonify(bookings=[booking_data(booking) for booking in rows])


@trekker.post("/treks/<int:trek_id>/book")
@role_required("trekker")
def book(trek_id):
    trek = Trek.query.filter_by(id=trek_id, is_deleted=False).first_or_404()
    if trek.status != "Open":
        return jsonify(error="This trek is not open for booking"), 409
    profile = current_profile()
    existing_booking = Booking.query.filter_by(
        trek_id=trek.id,
        trekker_id=profile.id,
        is_deleted=False,
        status="Booked",
    ).first()
    if existing_booking:
        return jsonify(error="You can book only one slot for this trip"), 409
    if trek.available_slots < 1:
        return jsonify(error="No slots available"), 409
    booking = Booking(
        trek_id=trek.id,
        trekker_id=profile.id,
        participants=1,
        status="Booked",
        payment_status="Paid",
    )
    trek.available_slots -= 1
    trek.update_status()
    db.session.add(booking)
    db.session.commit()
    return jsonify(message="Booking paid successfully", booking=booking_data(booking)), 201


@trekker.post("/bookings/<int:booking_id>/cancel")
@role_required("trekker")
def cancel(booking_id):
    booking = Booking.query.filter_by(id=booking_id, trekker_id=current_profile().id, is_deleted=False).first_or_404()
    if booking.status == "Booked":
        booking.status = "Cancelled"
        booking.trek.available_slots += booking.participants
        booking.trek.update_status()
        db.session.commit()
    return jsonify(message="Booking cancelled", booking=booking_data(booking))

def create_booking_ticket_pdf(booking):
    profile = booking.trekker
    user = profile.user
    trek = booking.trek
    ticket_id = "BK-" + format(booking.id, "06d")
    profile_photo = load_ticket_profile_photo(profile.profile_photo_url)
    ticket_details = {
        "ticket_id": ticket_id,
        "booking_date": booking.booking_date.strftime("%Y-%m-%d %H:%M"),
        "booking_status": booking.status,
        "payment_status": booking.payment_status,
        "slots": booking.participants,
        "trekker": {
            "name": user.username,
            "login_id": user.user_id,
            "email": user.email,
            "contact_number": profile.contact_number or "",
            "profile_photo_url": profile.profile_photo_url or "",
            "gender": profile.gender or "",
            "blood_group": profile.blood_group or "",
        },
        "trek": {
            "name": trek.name,
            "location": trek.location,
            "difficulty": trek.difficulty or "",
            "duration": trek.duration or "",
            "start_date": trek.start_date.isoformat() if trek.start_date else "",
            "end_date": trek.end_date.isoformat() if trek.end_date else "",
        },
    }

    qr = qrcode.QRCode(box_size=7, border=2)
    qr.add_data(json.dumps(ticket_details, ensure_ascii=True, separators=(",", ":")))
    qr.make(fit=True)
    qr_buffer = BytesIO()
    qr.make_image(fill_color="#173b2b", back_color="white").save(qr_buffer, format="PNG")
    qr_buffer.seek(0)

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=8 * mm,
        leftMargin=8 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm,
        title="Trek Booking Receipt " + ticket_id,
        author="Trekking Management",
    )
    styles = getSampleStyleSheet()
    report_red = colors.HexColor("#7d1f2f")
    grid_color = colors.HexColor("#d9dde3")
    title_style = ParagraphStyle(
        "TicketTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=16.5,
        leading=19,
        textColor=report_red,
        alignment=0,
        spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        "TicketSubtitle",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=10,
        textColor=colors.HexColor("#4b5563"),
    )
    label_style = ParagraphStyle(
        "TicketLabel",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9,
        textColor=report_red,
    )
    value_style = ParagraphStyle(
        "TicketValue",
        parent=styles["Normal"],
        fontSize=8,
        leading=9.5,
        textColor=colors.HexColor("#1f2933"),
        wordWrap="CJK",
    )
    meta_label_style = ParagraphStyle(
        "TicketMetaLabel",
        parent=label_style,
        fontSize=7,
        leading=8,
    )
    summary_label_style = ParagraphStyle(
        "TicketSummaryLabel",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=6.5,
        leading=8,
        textColor=colors.HexColor("#667085"),
    )
    summary_value_style = ParagraphStyle(
        "TicketSummaryValue",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=10,
        textColor=report_red,
    )
    section_style = ParagraphStyle(
        "TicketSection",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9,
        textColor=colors.white,
    )
    table_header_style = ParagraphStyle(
        "TicketTableHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=8,
        textColor=colors.white,
    )
    asset_note_style = ParagraphStyle(
        "TicketAssetNote",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#4b5563"),
    )

    def safe_paragraph(value, style):
        return Paragraph(escape(str(value if value not in (None, "") else "Not provided")), style)

    report_header_content = [
        Paragraph("TREKKING MANAGEMENT", title_style),
        Paragraph("Booking Receipt | Event Participant Report", subtitle_style),
    ]
    report_meta = Table(
        [
            [safe_paragraph("TICKET ID", meta_label_style), safe_paragraph(ticket_id, value_style)],
            [
                safe_paragraph("PRINTED", meta_label_style),
                safe_paragraph(datetime.now().strftime("%d %b %Y, %H:%M"), value_style),
            ],
            [
                safe_paragraph("BOOKED", meta_label_style),
                safe_paragraph(booking.booking_date.strftime("%d %b %Y, %H:%M"), value_style),
            ],
        ],
        colWidths=[22 * mm, 42 * mm],
    )
    report_meta.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1 * mm),
    ]))
    report_header = Table([[report_header_content, report_meta]], colWidths=[130 * mm, 64 * mm])
    report_header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 2, report_red),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
    ]))

    summary_items = [
        ("TREK", trek.name),
        ("BOOKED SLOTS", booking.participants),
        ("BOOKING STATUS", booking.status),
        ("PAYMENT STATUS", booking.payment_status),
    ]
    summary_cells = [
        [
            safe_paragraph(label, summary_label_style),
            safe_paragraph(value, summary_value_style),
        ]
        for label, value in summary_items
    ]
    summary_table = Table([summary_cells], colWidths=[48.5 * mm] * 4)
    summary_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.6, grid_color),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 2 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
    ]))

    def section_heading(text):
        heading = Table(
            [[safe_paragraph(text.upper(), section_style)]],
            colWidths=[194 * mm],
        )
        heading.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), report_red),
            ("LEFTPADDING", (0, 0), (-1, -1), 2 * mm),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2 * mm),
            ("TOPPADDING", (0, 0), (-1, -1), 1.5 * mm),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5 * mm),
        ]))
        return heading

    qr_image = PdfImage(qr_buffer, width=33 * mm, height=33 * mm)
    participant_table = Table(
        [
            [
                safe_paragraph(label, table_header_style)
                for label in ("Participant", "Email", "Contact", "Participants", "Booking Date")
            ],
            [
                safe_paragraph(user.username, value_style),
                safe_paragraph(user.email, value_style),
                safe_paragraph(profile.contact_number, value_style),
                safe_paragraph(booking.participants, value_style),
                safe_paragraph(booking.booking_date.strftime("%d %b %Y"), value_style),
            ],
        ],
        colWidths=[37 * mm, 58 * mm, 33 * mm, 20 * mm, 46 * mm],
        repeatRows=1,
    )
    participant_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), report_red),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f7f8fa")),
        ("GRID", (0, 0), (-1, -1), 0.6, grid_color),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 1.5 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 1.5 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5 * mm),
    ]))

    trip_dates = (
        (trek.start_date.strftime("%d %b %Y") if trek.start_date else "Not set")
        + " to "
        + (trek.end_date.strftime("%d %b %Y") if trek.end_date else "Not set")
    )
    details = [
        (("Trip", trek.name), ("Location", trek.location)),
        (("Difficulty", trek.difficulty), ("Duration", trek.duration)),
        (("Trip dates", trip_dates), ("Gender", profile.gender)),
        (
            ("Blood group", profile.blood_group),
            ("Profile photo", "Included" if profile.profile_photo_url else "Not provided"),
        ),
    ]
    detail_rows = [
        [
            safe_paragraph(left_detail[0], label_style),
            safe_paragraph(left_detail[1], value_style),
            safe_paragraph(right_detail[0], label_style),
            safe_paragraph(right_detail[1], value_style),
        ]
        for left_detail, right_detail in details
    ]
    detail_table = Table(
        detail_rows,
        colWidths=[27 * mm, 70 * mm, 27 * mm, 70 * mm],
    )
    detail_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.6, grid_color),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f7f8fa")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f7f8fa")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5 * mm),
    ]))

    photo_content = (
        CircularPhoto(profile_photo, size=42 * mm)
        if profile_photo
        else safe_paragraph("No profile photo provided", asset_note_style)
    )
    photo_panel = Table(
        [[photo_content, [
            safe_paragraph("TREKKER PHOTO", label_style),
            safe_paragraph(
                "Photo included on this receipt" if profile_photo else "No photo on file",
                asset_note_style,
            ),
        ]]],
        colWidths=[46 * mm, 47 * mm],
        rowHeights=[48 * mm],
    )
    photo_panel.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, grid_color),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("ALIGN", (0, 0), (0, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 2 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
    ]))
    qr_panel = Table(
        [[qr_image, [
            safe_paragraph("BOOKING QR CODE", label_style),
            safe_paragraph(
                "Scan to view booking and trekker details.",
                asset_note_style,
            ),
        ]]],
        colWidths=[38 * mm, 55 * mm],
        rowHeights=[48 * mm],
    )
    qr_panel.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, grid_color),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("ALIGN", (0, 0), (0, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 2 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
    ]))
    assets_table = Table([[photo_panel, qr_panel]], colWidths=[97 * mm, 97 * mm])
    assets_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))

    story = [
        report_header,
        Spacer(1, 4 * mm),
        summary_table,
        Spacer(1, 4 * mm),
        section_heading("Event Participant Report"),
        participant_table,
        Spacer(1, 4 * mm),
        section_heading("Trek Details"),
        detail_table,
        Spacer(1, 5 * mm),
        assets_table,
        Spacer(1, 3 * mm),
        Paragraph(
            "Keep this receipt available for trip check-in.",
            subtitle_style,
        ),
    ]

    document.build(story)
    buffer.seek(0)
    return buffer, ticket_id

@trekker.get("/bookings/<int:booking_id>/receipt")
@role_required("trekker")
def receipt(booking_id):
    booking = Booking.query.filter_by(
        id=booking_id,
        trekker_id=current_profile().id,
        is_deleted=False,
    ).first_or_404()
    try:
        ticket, ticket_id = create_booking_ticket_pdf(booking)
    except TicketPhotoError as error:
        return jsonify(error=str(error)), 422
    return send_file(
        ticket,
        mimetype="application/pdf",
        as_attachment=True,
        download_name="trek-ticket-" + ticket_id + ".pdf",
    )

@trekker.get("/bookings")
@role_required("trekker")
def bookings():
    rows = (
        Booking.query.filter_by(trekker_id=current_profile().id, is_deleted=False)
        .order_by(Booking.booking_date.desc())
        .all()
    )
    return jsonify(bookings=[booking_data(booking) for booking in rows])