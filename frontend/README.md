# Customer360 Frontend

React + Vite dashboard for the Customer360 FastAPI backend.

## Run locally

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Set `VITE_API_URL` in `.env` if the backend is not running at `http://127.0.0.1:8000`.

The backend must be running and configured with PostgreSQL. Create an account from the sign-in screen, then use the Customers, Churn prediction, and Prediction history sections.

## Build

```powershell
npm run build
npm run preview
```
