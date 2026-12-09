# Trekking Management App

The project is organized as a Vue frontend and Flask API backend:

- `frontend/src/components/` contains the Vue pages and components.
- `backend/routes/` contains the JSON API routes.
- `backend/models/` contains the SQLAlchemy models.
- `backend/app.py` creates the Flask app and serves the production frontend.

## Install

From the project folder:

```powershell
python -m pip install -r requirements.txt
Set-Location frontend
npm install
npm run build
Set-Location ..
python -m backend.app
```

Open `http://127.0.0.1:5000`.

For deployment, set a persistent, randomly generated `SECRET_KEY` environment
variable before starting the backend. If it is not set, the app generates a
temporary key at startup, which invalidates sessions whenever the app restarts.

For frontend development, start `python -m backend.app` in one terminal, then run
`npm run dev` from `frontend` in another terminal. Open `http://127.0.0.1:5173`.

The optional `python -m backend.seed` command resets application data and creates
demo accounts. It preserves the protected admin account but deletes all treks,
bookings, and other user accounts.
