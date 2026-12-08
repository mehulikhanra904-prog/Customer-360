# Customer360 — AI-Powered Customer Churn Prediction

Customer360 is a machine-learning project that predicts whether a telecom customer is likely to churn and returns a churn probability, risk category, and retention recommendations through a FastAPI backend.

> **Project status:** ML training, model persistence, prediction API, PostgreSQL integration, user registration/login, JWT authentication, and role-based admin access have been implemented. Customer CRUD, prediction-history persistence, analytics, and the frontend are planned development tasks.

## Key Features

- Telecom customer churn prediction using a trained Random Forest classifier.
- Scikit-learn preprocessing pipeline for numerical and categorical features.
- Churn probability and configurable classification threshold.
- Low, medium, and high probability-based risk bands.
- Rule-based customer retention recommendations.
- FastAPI endpoints with interactive Swagger documentation.
- PostgreSQL database with SQLAlchemy models.
- Password hashing and JWT-based authentication.
- Role-based access control for user and admin endpoints.

## Technology Stack

- **Language:** Python
- **ML/Data:** Pandas, NumPy, Scikit-learn, Joblib, Jupyter
- **API:** FastAPI, Pydantic, Uvicorn
- **Database:** PostgreSQL, SQLAlchemy, Psycopg
- **Authentication:** Passlib (bcrypt), python-jose (JWT)

## Repository Structure

```text
Customer360/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── auth.py
│   ├── dependencies.py
│   ├── init_db.py
│   ├── requirements.txt
│   └── .env                 # local only; never commit
├── dataset/
│   └── WA_Fn-UseC_-Telco-Customer-Churn.csv
├── models/
│   └── customer360_churn_model.joblib
├── notebooks/
└── customer-360.ipynb
```

The structure above describes the intended project layout. Some files and folders may still be under active development.

## Dataset

The project uses the IBM Telco Customer Churn dataset, containing 7,043 customer records and 21 columns. The target column is `Churn` (`Yes` or `No`).

The dataset contains customer demographics, subscribed services, contract details, tenure, and billing information. It is used for model training and exploratory data analysis.

## Model

The current saved model is a Random Forest classification pipeline that combines preprocessing and classification.

Reported evaluation on the current held-out test split:

| Metric | Result |
|---|---:|
| Accuracy | 75.73% |
| ROC-AUC | 0.8374 |
| Churn precision | 0.53 |
| Churn recall | 0.76 |
| Churn F1-score | 0.62 |

The selected classification threshold is currently 0.40. These are project evaluation results, not a guarantee of performance on new data. The threshold should be selected using validation data before final independent testing in a production workflow.

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/mehulikhanra904-prog/Customer-360.git
cd Customer-360
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
cd backend
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

When `backend/requirements.txt` is present:

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create `backend/.env` locally. Do not commit this file.

Example template (replace the placeholders with your own local values):

```env
DATABASE_URL=postgresql+psycopg://USERNAME:PASSWORD@localhost:5432/customer360_db
SECRET_KEY=replace-with-a-long-random-secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Use a URL-encoded database password if it contains reserved URL characters.

### 5. Initialize the database

Make sure PostgreSQL is running and the database named in `DATABASE_URL` exists.

```powershell
python init_db.py
```

### 6. Run the API

```powershell
python -m uvicorn main:app --reload
```

Open the interactive API documentation at:

- http://127.0.0.1:8000/docs

## Current API Endpoints

| Method | Endpoint | Description | Authentication |
|---|---|---|---|
| GET | `/` | API welcome message | No |
| GET | `/health` | Health check | No |
| GET | `/model-info` | Model status and threshold | No |
| POST | `/predict` | Predict customer churn | No (current implementation) |
| POST | `/register` | Register a standard user | No |
| POST | `/login` | Obtain a JWT access token | No |
| GET | `/me` | Get current user's profile | Bearer token |
| GET | `/admin/dashboard` | Get admin summary statistics | Admin bearer token |

For Swagger's OAuth2 login form, enter the account email in the **username** field and the account password in the **password** field.

Public registration creates a standard user account. Admin privileges must be assigned through a trusted administrative process; do not expose admin-role selection in public registration.

## Security Notes

- Keep `.env`, database credentials, JWT secrets, virtual environments, and local caches out of version control.
- Use a unique, strong `SECRET_KEY` in each environment.
- Do not share JWT access tokens.
- The current prediction endpoint is not yet linked to authenticated user ownership or prediction-history storage.
- Before production deployment, add rate limiting, stricter input/business validation, token revocation or short-lived token rotation, HTTPS, database migrations, and comprehensive tests.

## Roadmap

- [x] Telco churn dataset exploration and preprocessing
- [x] Train and evaluate a Random Forest model
- [x] Save the preprocessing + model pipeline
- [x] Build FastAPI prediction endpoint
- [x] Connect PostgreSQL using SQLAlchemy
- [x] Create user, customer, prediction, and activity-log models
- [x] Implement user registration and password hashing
- [x] Implement JWT login and protected profile endpoint
- [x] Implement role-based admin dashboard endpoint
- [ ] Build customer create/read/update/delete APIs with ownership checks
- [ ] Save prediction history to PostgreSQL
- [ ] Build analytics endpoints
- [ ] Build React dashboard and authentication UI
- [ ] Add automated tests and deployment configuration

## Disclaimer

Customer churn predictions are probabilistic estimates based on the training data and selected model. They should support—not replace—human review and business judgment.

## Author

**Mehuli Khanra**  
B.Tech CSE Student | Aspiring AI/ML Engineer

GitHub: [@mehulikhanra904-prog](https://github.com/mehulikhanra904-prog)
