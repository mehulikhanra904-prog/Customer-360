# Customer360 — AI-Powered Customer Churn Prediction & Analytics

Customer360 is a full-stack customer intelligence application that combines a trained Random Forest churn classifier with customer records, saved predictions, risk segmentation, and retention recommendations.

## Implemented features

- Random Forest churn prediction using the IBM Telco Customer Churn dataset.
- FastAPI backend with input validation and interactive Swagger documentation.
- PostgreSQL persistence through SQLAlchemy.
- User registration, bcrypt password hashing, JWT authentication, and role-based admin access.
- Customer create, list, detail, update, and delete APIs with per-user ownership checks.
- Authenticated prediction endpoint that stores prediction history.
- User-scoped prediction history and analytics overview.
- Activity logging for customer and prediction actions.
- React + Vite dashboard with login/registration, customer management, churn prediction, overview cards, risk breakdown, and prediction history.

## Technology stack

Python, FastAPI, Pydantic, Pandas, scikit-learn, Joblib, SQLAlchemy, PostgreSQL, React, Vite, JavaScript, CSS.

## Repository structure

```text
Customer-360/
├── Customer360/
│   ├── backend/
│   │   ├── main.py
│   │   ├── auth.py
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── init_db.py
│   │   └── requirements.txt
│   ├── dataset/
│   ├── models/
│   └── customer-360.ipynb
├── frontend/
│   ├── src/
│   ├── package.json
│   └── .env.example
└── README.md
```

## Backend setup (Windows PowerShell)

```powershell
cd Customer360\backend
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create `Customer360/backend/.env` locally (never commit it):

```env
DATABASE_URL=postgresql+psycopg://USERNAME:PASSWORD@localhost:5432/customer360_db
SECRET_KEY=replace-with-a-long-random-secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Make sure PostgreSQL and the `customer360_db` database are running, then:

```powershell
python init_db.py
python -m uvicorn main:app --reload
```

Swagger: http://127.0.0.1:8000/docs

## Frontend setup

Open a second PowerShell terminal:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Vite: http://localhost:5173

## API reference

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| GET | `/` | API status | Public |
| GET | `/health` | Health check | Public |
| GET | `/model-info` | Model and threshold info | Public |
| POST | `/register` | Create a standard user | Public |
| POST | `/login` | Get a JWT token | Public |
| GET | `/me` | Current user profile | Authenticated |
| GET | `/admin/dashboard` | Global admin summary | Admin |
| POST | `/customers` | Create a customer | Authenticated |
| GET | `/customers` | List own customers | Authenticated |
| GET | `/customers/{id}` | Get own customer | Authenticated |
| PUT | `/customers/{id}` | Update own customer | Authenticated |
| DELETE | `/customers/{id}` | Delete own customer; retain prediction history | Authenticated |
| POST | `/predict` | Predict churn and save result | Authenticated |
| GET | `/predictions` | Own prediction history | Authenticated |
| GET | `/analytics/overview` | Own customer and prediction metrics | Authenticated |

For Swagger OAuth2 login, enter the email address in the **username** field.

## Model evaluation

Current saved-model evaluation on the project's held-out split:

| Metric | Result |
|---|---:|
| Accuracy | 75.73% |
| ROC-AUC | 0.8374 |
| Churn precision | 0.53 |
| Churn recall | 0.76 |
| Churn F1-score | 0.62 |

The current classification threshold is 0.40. The threshold was explored during the original evaluation and should be reselected on validation data before a final independent test or production use. Risk bands (Low <30%, Medium 30–<60%, High ≥60%) are separate display categories and are not the classification threshold.

## Important notes

- Each user can access only their own customers, predictions, and analytics. Admin dashboard counts are global.
- Deleting a customer detaches it from historical predictions instead of deleting those predictions.
- Retention recommendations are transparent attribute-based rules, not causal explanations or SHAP values.
- Prediction probabilities are model estimates, not guarantees. Use human review before taking customer-facing action.
- Use HTTPS, production secrets, database migrations, rate limiting, monitoring, and automated tests before production deployment.
- Do not commit `.env`, JWT tokens, database credentials, virtual environments, or local data exports.

## Author

**Mehuli Khanra** · B.Tech CSE · Aspiring AI/ML Engineer  
GitHub: https://github.com/mehulikhanra904-prog
