def user_data(user):
    profile = user.trekker_profile or user.staff_profile
    data = {
        "id": user.id,
        "user_id": user.user_id,
        "username": user.username,
        "email": user.email,
        "role": user.role,
    }
    if user.trekker_profile:
        data.update(
            contact_number=profile.contact_number or "",
            profile_photo_url=profile.profile_photo_url or "",
            gender=profile.gender or "",
            blood_group=profile.blood_group or "",
        )
    elif user.staff_profile:
        data.update(
            contact_number=profile.contact_number or "",
            staff_status=profile.status,
        )
    elif user.role == "admin":
        data["contact_number"] = user.contact_number or ""
    return data


def trek_data(trek):
    return {
        "id": trek.id,
        "name": trek.name,
        "location": trek.location,
        "duration": trek.duration or "",
        "available_slots": trek.available_slots,
        "total_slots": trek.total_slots,
        "start_date": trek.start_date.isoformat() if trek.start_date else None,
        "end_date": trek.end_date.isoformat() if trek.end_date else None,
        "description": trek.description or "",
        "image_url": trek.image_url or "",
        "difficulty": trek.difficulty or "Moderate",
        "status": trek.status,
        "staff_id": trek.staff_id,
    }


def booking_data(booking, include_trekker=False):
    data = {
        "id": booking.id,
        "booking_date": booking.booking_date.isoformat() if booking.booking_date else None,
        "participants": booking.participants,
        "status": booking.status,
        "payment_status": booking.payment_status,
        "trek": trek_data(booking.trek),
    }
    if include_trekker:
        data["trekker"] = {
            "username": booking.trekker.user.username,
            "email": booking.trekker.user.email,
            "contact_number": booking.trekker.contact_number or "",
        }
    return data


def staff_data(profile):
    return {
        "id": profile.id,
        "user_id": profile.user_id,
        "username": profile.user.username,
        "email": profile.user.email,
        "contact_number": profile.contact_number or "",
        "experience": profile.experience or "",
        "specialization": profile.specialization or "",
        "status": profile.status,
    }
