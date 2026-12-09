import os
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from auth import create_access_token, hash_password, verify_password
from database import get_db
from dependencies import get_current_admin, get_current_user
from models import ActivityLog, Customer, Prediction, User
from schemas import TokenResponse, UserCreate, UserResponse

app = FastAPI(
    title="Customer360 API",
    description="AI-powered customer churn prediction and customer analytics platform",
    version="2.0.0",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR.parent / "models" / "customer360_churn_model.joblib"
if not MODEL_PATH.exists():
    raise RuntimeError(f"Trained model bundle was not found at: {MODEL_PATH}")

model_bundle = joblib.load(MODEL_PATH)
loaded_model = model_bundle["model"]
threshold = float(model_bundle["threshold"])


class CustomerPayload(BaseModel):
    gender: Literal["Male", "Female"]
    SeniorCitizen: int = Field(ge=0, le=1)
    Partner: Literal["Yes", "No"]
    Dependents: Literal["Yes", "No"]
    tenure: int = Field(ge=0, le=72)
    PhoneService: Literal["Yes", "No"]
    MultipleLines: Literal["Yes", "No", "No phone service"]
    InternetService: Literal["DSL", "Fiber optic", "No"]
    OnlineSecurity: Literal["Yes", "No", "No internet service"]
    OnlineBackup: Literal["Yes", "No", "No internet service"]
    DeviceProtection: Literal["Yes", "No", "No internet service"]
    TechSupport: Literal["Yes", "No", "No internet service"]
    StreamingTV: Literal["Yes", "No", "No internet service"]
    StreamingMovies: Literal["Yes", "No", "No internet service"]
    Contract: Literal["Month-to-month", "One year", "Two year"]
    PaperlessBilling: Literal["Yes", "No"]
    PaymentMethod: Literal[
        "Electronic check", "Mailed check",
        "Bank transfer (automatic)", "Credit card (automatic)"
    ]
    MonthlyCharges: float = Field(ge=0, le=10000)
    TotalCharges: float = Field(ge=0, le=1000000)


class CustomerCreate(CustomerPayload):
    external_customer_id: str | None = Field(default=None, max_length=50)


class PredictionRequest(CustomerPayload):
    customer_id: int | None = Field(default=None, gt=0)


CUSTOMER_FIELD_MAP = {
    "gender": "gender",
    "SeniorCitizen": "senior_citizen",
    "Partner": "partner",
    "Dependents": "dependents",
    "tenure": "tenure",
    "PhoneService": "phone_service",
    "MultipleLines": "multiple_lines",
    "InternetService": "internet_service",
    "OnlineSecurity": "online_security",
    "OnlineBackup": "online_backup",
    "DeviceProtection": "device_protection",
    "TechSupport": "tech_support",
    "StreamingTV": "streaming_tv",
    "StreamingMovies": "streaming_movies",
    "Contract": "contract",
    "PaperlessBilling": "paperless_billing",
    "PaymentMethod": "payment_method",
    "MonthlyCharges": "monthly_charges",
    "TotalCharges": "total_charges",
}


def customer_values(payload: CustomerPayload) -> dict:
    values = payload.model_dump()
    return {db_field: values[api_field] for api_field, db_field in CUSTOMER_FIELD_MAP.items()}


def customer_to_dict(customer: Customer) -> dict:
    result = {
        "id": customer.id,
        "external_customer_id": customer.external_customer_id,
        "created_at": customer.created_at,
    }
    for api_field, db_field in CUSTOMER_FIELD_MAP.items():
        result[api_field] = getattr(customer, db_field)
    return result


def log_activity(db: Session, user_id: int, action: str, details: dict | None = None) -> None:
    db.add(ActivityLog(user_id=user_id, action=action, details=details or {}))


def get_owned_customer(db: Session, customer_id: int, user_id: int) -> Customer:
    customer = (
        db.query(Customer)
        .filter(Customer.id == customer_id, Customer.owner_id == user_id)
        .first()
    )
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found.")
    return customer


def make_recommendations(customer: CustomerPayload) -> list[str]:
    recommendations = []
    if customer.tenure <= 12:
        recommendations.append("Provide onboarding support to the new customer.")
    if customer.Contract == "Month-to-month":
        recommendations.append("Offer attractive long-term contract options.")
    if customer.TechSupport == "No":
        recommendations.append("Consider offering a technical support package.")
    if customer.OnlineSecurity == "No":
        recommendations.append("Consider offering an online security package.")
    if customer.PaymentMethod == "Electronic check":
        recommendations.append("Explore convenient automatic payment options.")
    if not recommendations:
        recommendations.append("Continue monitoring customer satisfaction.")
    return recommendations


def risk_band(probability: float) -> str:
    if probability < 0.30:
        return "Low"
    if probability < 0.60:
        return "Medium"
    return "High"


@app.get("/")
def home():
    return {"message": "Welcome to Customer360 API", "status": "Running", "version": "2.0.0"}


@app.get("/health")
def health_check():
    return {"status": "Healthy", "application": "Customer360", "model_loaded": True}


@app.get("/model-info")
def model_info():
    return {
        "model": "Random Forest Classifier",
        "threshold": threshold,
        "risk_bands": {"low": "< 30%", "medium": "30% to < 60%", "high": ">= 60%"},
        "status": "Loaded Successfully",
    }


@app.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/login", response_model=TokenResponse)
def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, str(user.password_hash)):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Your account is inactive.")
    token = create_access_token(data={"sub": str(user.id)})
    return {"access_token": token, "token_type": "bearer"}


@app.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user


@app.get("/admin/dashboard")
def admin_dashboard(
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    total_users = db.query(User).count()
    total_customers = db.query(Customer).count()
    total_predictions = db.query(Prediction).count()
    churn_predictions = db.query(Prediction).filter(Prediction.prediction == "Churn").count()
    return {
        "message": "Welcome to the Customer360 Admin Dashboard",
        "admin": current_admin.full_name,
        "statistics": {
            "total_users": total_users,
            "total_customers": total_customers,
            "total_predictions": total_predictions,
            "churn_predictions": churn_predictions,
        },
    }


# Customer CRUD: every query is scoped to the authenticated owner.
@app.post("/customers", status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.external_customer_id:
        duplicate = (
            db.query(Customer)
            .filter(
                Customer.owner_id == current_user.id,
                Customer.external_customer_id == payload.external_customer_id,
            )
            .first()
        )
        if duplicate:
            raise HTTPException(status_code=409, detail="That customer ID already exists in your account.")
    customer = Customer(
        owner_id=current_user.id,
        external_customer_id=payload.external_customer_id,
        **customer_values(payload),
    )
    db.add(customer)
    log_activity(db, current_user.id, "customer.created", {"external_customer_id": payload.external_customer_id})
    db.commit()
    db.refresh(customer)
    return customer_to_dict(customer)


@app.get("/customers")
def list_customers(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Customer).filter(Customer.owner_id == current_user.id)
    total = query.count()
    items = query.order_by(Customer.created_at.desc()).offset(skip).limit(limit).all()
    return {"total": total, "items": [customer_to_dict(item) for item in items]}


@app.get("/customers/{customer_id}")
def read_customer(
    customer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return customer_to_dict(get_owned_customer(db, customer_id, current_user.id))


@app.put("/customers/{customer_id}")
def update_customer(
    customer_id: int,
    payload: CustomerCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    customer = get_owned_customer(db, customer_id, current_user.id)
    if payload.external_customer_id:
        duplicate = (
            db.query(Customer)
            .filter(
                Customer.owner_id == current_user.id,
                Customer.external_customer_id == payload.external_customer_id,
                Customer.id != customer_id,
            )
            .first()
        )
        if duplicate:
            raise HTTPException(status_code=409, detail="That customer ID already exists in your account.")
    customer.external_customer_id = payload.external_customer_id
    for field, value in customer_values(payload).items():
        setattr(customer, field, value)
    log_activity(db, current_user.id, "customer.updated", {"customer_id": customer_id})
    db.commit()
    db.refresh(customer)
    return customer_to_dict(customer)


@app.delete("/customers/{customer_id}")
def delete_customer(
    customer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    customer = get_owned_customer(db, customer_id, current_user.id)
    # Preserve historical predictions while removing the customer record.
    db.query(Prediction).filter(Prediction.customer_id == customer_id).update(
        {Prediction.customer_id: None}, synchronize_session=False
    )
    db.delete(customer)
    log_activity(db, current_user.id, "customer.deleted", {"customer_id": customer_id})
    db.commit()
    return {"message": "Customer deleted. Previous predictions remain in your history."}


# Predictions are authenticated and persisted for the signed-in user.
@app.post("/predict", status_code=status.HTTP_201_CREATED)
def predict_churn(
    request: PredictionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    customer_id = request.customer_id
    if customer_id is not None:
        get_owned_customer(db, customer_id, current_user.id)

    customer_payload = CustomerPayload(**request.model_dump(exclude={"customer_id"}))
    customer_df = pd.DataFrame([customer_payload.model_dump()])
    probability = float(loaded_model.predict_proba(customer_df)[0][1])
    prediction = "Churn" if probability >= threshold else "Not Churn"
    risk_level = risk_band(probability)
    recommendations = make_recommendations(customer_payload)

    record = Prediction(
        user_id=current_user.id,
        customer_id=customer_id,
        prediction=prediction,
        churn_probability=round(probability * 100, 2),
        risk_level=risk_level,
        classification_threshold=threshold,
        recommendations=recommendations,
    )
    db.add(record)
    log_activity(db, current_user.id, "prediction.created", {
        "prediction": prediction,
        "risk_level": risk_level,
        "customer_id": customer_id,
    })
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "customer_id": customer_id,
        "customer_churn_prediction": prediction,
        "churn_probability": record.churn_probability,
        "risk_level": risk_level,
        "classification_threshold": threshold,
        "recommendations": recommendations,
        "created_at": record.created_at,
    }


@app.get("/predictions")
def prediction_history(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    customer_id: int | None = Query(default=None, gt=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Prediction).filter(Prediction.user_id == current_user.id)
    if customer_id is not None:
        get_owned_customer(db, customer_id, current_user.id)
        query = query.filter(Prediction.customer_id == customer_id)
    total = query.count()
    records = query.order_by(Prediction.created_at.desc()).offset(skip).limit(limit).all()
    return {
        "total": total,
        "items": [
            {
                "id": item.id,
                "customer_id": item.customer_id,
                "prediction": item.prediction,
                "churn_probability": item.churn_probability,
                "risk_level": item.risk_level,
                "classification_threshold": item.classification_threshold,
                "recommendations": item.recommendations or [],
                "created_at": item.created_at,
            }
            for item in records
        ],
    }


@app.get("/analytics/overview")
def analytics_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    customers_count = db.query(Customer).filter(Customer.owner_id == current_user.id).count()
    records = (
        db.query(Prediction)
        .filter(Prediction.user_id == current_user.id)
        .order_by(Prediction.created_at.desc())
        .all()
    )
    total_predictions = len(records)
    churn_count = sum(item.prediction == "Churn" for item in records)
    risk_counts = {"Low": 0, "Medium": 0, "High": 0}
    for item in records:
        if item.risk_level in risk_counts:
            risk_counts[item.risk_level] += 1
    average_probability = (
        round(sum(item.churn_probability for item in records) / total_predictions, 2)
        if total_predictions else 0
    )
    return {
        "total_customers": customers_count,
        "total_predictions": total_predictions,
        "churn_predictions": churn_count,
        "non_churn_predictions": total_predictions - churn_count,
        "churn_prediction_rate": round(churn_count / total_predictions * 100, 2) if total_predictions else 0,
        "average_churn_probability": average_probability,
        "risk_distribution": risk_counts,
        "recent_predictions": [
            {
                "id": item.id,
                "prediction": item.prediction,
                "churn_probability": item.churn_probability,
                "risk_level": item.risk_level,
                "created_at": item.created_at,
            }
            for item in records[:5]
        ],
    }
