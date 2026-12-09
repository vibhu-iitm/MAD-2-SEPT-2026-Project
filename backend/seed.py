from backend.app import app
from backend.models import (
    SYSTEM_ADMIN_USER_ID,
    Booking,
    db,
    StaffProfile,
    Trek,
    TrekkerProfile,
    User,
)

with app.app_context():
    db.create_all()
    admin = User.query.filter_by(user_id=SYSTEM_ADMIN_USER_ID).first()
    if not admin:
        admin = User.query.filter_by(role="admin").order_by(User.id).first()
        if admin:
            admin.user_id = SYSTEM_ADMIN_USER_ID
    if admin:
        admin.role = "admin"
        admin.is_deleted = False

    Booking.query.delete(synchronize_session=False)
    Trek.query.delete(synchronize_session=False)
    StaffProfile.query.delete(synchronize_session=False)
    TrekkerProfile.query.delete(synchronize_session=False)
    if admin:
        User.query.filter(User.id != admin.id).delete(synchronize_session=False)
    else:
        User.query.delete(synchronize_session=False)
        admin = User(
            user_id=SYSTEM_ADMIN_USER_ID,
            username="Admin",
            email="admin@trek.com",
            role="admin",
        )
        admin.set_password("admin@123")
        db.session.add(admin)

    db.session.flush()
    # for number in range(1, 5):
    #     user_id = "user" + str(number)
    #     email = user_id + "@trek.com"
    #     user = User(user_id=user_id, username="Dummy Trekker " + str(number), email=email, role="trekker")
    #     user.set_password("passworduser@123")
    #     db.session.add(user)
    #     db.session.flush()
    #     db.session.add(TrekkerProfile(user_id=user.id, contact_number="900000000" + str(number), is_deleted=False))
    # for number in range(1, 5):
    #     user_id = "staff" + str(number)
    #     email = user_id + "@trek.com"
    #     user = User(user_id=user_id, username="Dummy Staff " + str(number), email=email, role="staff")
    #     user.set_password("staff@123")
    #     db.session.add(user)
    #     db.session.flush()
    #     db.session.add(StaffProfile(user_id=user.id, contact_number="800000000" + str(number), experience=str(number) + " years", specialization="Mountain Trek", status="pending", is_deleted=False))
    # db.session.commit()
    # print("Database seeded")
    # print("admin | admin@trek.com | admin@123")
    # for number in range(1, 5):
    #     print("user" + str(number) + " | user" + str(number) + "@trek.com | passworduser@123")
    # for number in range(1, 5):
    #     print("staff" + str(number) + " | staff" + str(number) + "@trek.com | staff@123")


# cd D:\trekking_management_23f2003053
# python -m pip install -r requirements.txt
# Set-Location frontend
# npm install
# npm run build
# Set-Location ..
# python -m backend.app