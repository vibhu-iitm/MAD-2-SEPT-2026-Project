# TMA V2 — Trekking Management Application

IIT Madras MAD-2 September 2026 project: a trekking management app built with Flask, SQLAlchemy, SQLite, Redis, Celery, Vue 3, Vue Router, Axios, and Bootstrap 5.

## Features

- Admin, trek staff, and trekker roles with approval and active-account checks.
- Admin pages for staff creation and approval, account management, trek create/edit/search, staff assignment, and booking reports.
- Staff dashboards show participant counts and support participant management and CSV export.
- Trekkers can update their profiles and search treks by name, location, difficulty, and maximum duration.
- Report totals show booking estimates only; the app does not process or record payments.
- Redis-cached trek listings with a 60-second lifetime and invalidation on trek and booking changes.
- Celery reminders, monthly activity reports, and per-user CSV booking exports.
- SQLite database and the seeded admin account are created automatically when Flask starts.

## Setup

Use Python 3.10 or later. From the project root, create and activate a virtual environment, then install the backend dependencies:

```text
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
```

The seeded administrator is `admin` with password `admin123`. Change the credentials after the first login before using this app outside a local demo.

Optional email settings can be provided as environment variables: `SMTP_HOST`, `SMTP_PORT` (default `1025`), `SMTP_FROM`, `SMTP_USERNAME`, and `SMTP_PASSWORD`. Without an SMTP host, scheduled reminders and reports are written to the worker console.

Set `TMA_SECRET_KEY` to a private, persistent secret before deployment. Redis runs locally at `localhost:6379`; Celery broker and result backend can be changed with `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND`.

## Sources and academic integrity

This project was assembled with AI assistance from the supplied requirements. Follow your course rules for disclosing that assistance, review the implementation yourself, and be prepared to explain and adapt it. Similarity or AI-detector results are not a guarantee of authorship or originality.

The frontend loads Vue, Vue Router, Axios, Bootstrap, Bootstrap Icons, and the Outfit font from their CDNs. Refer to the official project documentation when describing these dependencies:

- [Flask](https://flask.palletsprojects.com/)
- [Flask-SQLAlchemy](https://flask-sqlalchemy.palletsprojects.com/)
- [Vue](https://vuejs.org/guide/introduction.html) and [Vue Router](https://router.vuejs.org/)
- [Axios](https://axios-http.com/docs/intro)
- [Bootstrap](https://getbootstrap.com/docs/5.3/getting-started/introduction/) and [Bootstrap Icons](https://icons.getbootstrap.com/)
- [Redis](https://redis.io/docs/latest/) and [Celery](https://docs.celeryq.dev/en/stable/)
- [Google Fonts](https://fonts.google.com/) (Outfit)

## Local execution guide

Run each command in its own terminal from the project root:

1. Start Redis:
   ```text
   redis-server
   ```
2. Start the Celery worker:
   ```text
   celery -A backend.tasks.celery worker --loglevel=info
   ```
   On Windows, use `celery -A backend.tasks.celery worker --loglevel=info --pool=solo`.
3. Start Celery Beat:
   ```text
   celery -A backend.tasks.celery beat --loglevel=info
   ```
4. Start Flask:
   ```text
   python backend/app.py
   ```

Open `http://127.0.0.1:5000`. The CSV exports are saved under the project `exports` folder and can be downloaded from the user's dashboard after the background job completes.
