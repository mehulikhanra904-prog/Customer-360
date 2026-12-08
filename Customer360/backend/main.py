from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from typing import Literal
from pathlib import Path
from sqlalchemy.orm import Session
import pandas as pd
import joblib

from database import get_db
from models import User, Customer, Prediction
from schemas import UserCreate, UserResponse, TokenResponse
from auth import hash_password, verify_password, create_access_token
from dependencies import get_current_user, get_current_admin


# Initialize FastAPI
app = FastAPI(
    title="Customer360 API",
    description="AI-Powered Customer Churn Prediction Platform",
    version="1.0.0"
)


# Load trained ML model
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR.parent / "models" / "customer360_churn_model.joblib"

model_bundle = joblib.load(MODEL_PATH)

loaded_model = model_bundle["model"]
threshold = model_bundle["threshold"]


# Customer input validation
class CustomerData(BaseModel):

    gender: Literal["Male", "Female"]

    SeniorCitizen: int = Field(ge=0, le=1)

    Partner: Literal["Yes", "No"]

    Dependents: Literal["Yes", "No"]

    tenure: int = Field(ge=0, le=72)

    PhoneService: Literal["Yes", "No"]

    MultipleLines: Literal[
        "Yes", "No", "No phone service"
    ]

    InternetService: Literal[
        "DSL", "Fiber optic", "No"
    ]

    OnlineSecurity: Literal[
        "Yes", "No", "No internet service"
    ]

    OnlineBackup: Literal[
        "Yes", "No", "No internet service"
    ]

    DeviceProtection: Literal[
        "Yes", "No", "No internet service"
    ]

    TechSupport: Literal[
        "Yes", "No", "No internet service"
    ]

    StreamingTV: Literal[
        "Yes", "No", "No internet service"
    ]

    StreamingMovies: Literal[
        "Yes", "No", "No internet service"
    ]

    Contract: Literal[
        "Month-to-month", "One year", "Two year"
    ]

    PaperlessBilling: Literal["Yes", "No"]

    PaymentMethod: Literal[
        "Electronic check",
        "Mailed check",
        "Bank transfer (automatic)",
        "Credit card (automatic)"
    ]

    MonthlyCharges: float = Field(ge=0)

    TotalCharges: float = Field(ge=0)


# Homepage
@app.get("/")
def home():
    return {
        "message": "Welcome to Customer360 API!",
        "status": "Running"
    }


# Health check
@app.get("/health")
def health_check():
    return {
        "status": "Healthy",
        "application": "Customer360",
        "model_loaded": True
    }


# Model information
@app.get("/model-info")
def model_info():
    return {
        "model": "Random Forest Classifier",
        "threshold": threshold,
        "status": "Loaded Successfully"
    }


# -----------------------------------
# USER REGISTRATION
# -----------------------------------

@app.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):

    # Check whether email already exists
    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists."
        )

    # Hash the password
    hashed_password = hash_password(user_data.password)

    # Create new user
    new_user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        password_hash=hashed_password,
        role="user"
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


# -----------------------------------
# USER LOGIN
# -----------------------------------

@app.post("/login", response_model=TokenResponse)
def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):

    # OAuth2 uses the username field.
    # Here, the user should enter their email address.
    user = db.query(User).filter(
        User.email == form_data.username
    ).first()

    # Verify user and password
    if not user or not verify_password(
        form_data.password,
        str(user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if user.is_active is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive."
        )

    # Generate JWT access token
    access_token = create_access_token(
        data={"sub": str(user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# -----------------------------------
# CURRENT USER PROFILE
# -----------------------------------

@app.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user


# -----------------------------------
# ADMIN DASHBOARD
# -----------------------------------

@app.get("/admin/dashboard")
def admin_dashboard(
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):

    total_users = db.query(User).count()
    total_customers = db.query(Customer).count()
    total_predictions = db.query(Prediction).count()

    return {
        "message": "Welcome to the Customer360 Admin Dashboard",
        "admin": current_admin.full_name,
        "statistics": {
            "total_users": total_users,
            "total_customers": total_customers,
            "total_predictions": total_predictions
        }
    }


# -----------------------------------
# CUSTOMER CHURN PREDICTION
# -----------------------------------

@app.post("/predict")
def predict_churn(customer: CustomerData):

    # Convert customer information into DataFrame
    customer_df = pd.DataFrame([customer.model_dump()])

    # Calculate churn probability
    probability = loaded_model.predict_proba(customer_df)[0][1]

    # Apply selected classification threshold
    prediction = int(probability >= threshold)

    # Determine risk category
    if probability < 0.30:
        risk_level = "Low"

    elif probability < 0.60:
        risk_level = "Medium"

    else:
        risk_level = "High"

    # Generate retention recommendations
    recommendations = []

    if customer.tenure <= 12:
        recommendations.append(
            "Provide onboarding support to the new customer."
        )

    if customer.Contract == "Month-to-month":
        recommendations.append(
            "Offer attractive long-term contract options."
        )

    if customer.TechSupport == "No":
        recommendations.append(
            "Consider offering a technical support package."
        )

    if customer.OnlineSecurity == "No":
        recommendations.append(
            "Consider offering an online security package."
        )

    if customer.PaymentMethod == "Electronic check":
        recommendations.append(
            "Explore convenient automatic payment options."
        )

    if not recommendations:
        recommendations.append(
            "Continue monitoring customer satisfaction."
        )

    return {
        "customer_churn_prediction": (
            "Churn" if prediction == 1 else "Not Churn"
        ),
        "churn_probability": round(float(probability) * 100, 2),
        "risk_level": risk_level,
        "classification_threshold": threshold,
        "recommendations": recommendations
    }