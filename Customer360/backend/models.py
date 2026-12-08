from __future__ import annotations

from sqlalchemy import (
    Column, Integer, String, Boolean, Float,
    DateTime, ForeignKey, JSON, func
)
from sqlalchemy.orm import relationship

from database import Base


# ==================================
# 1. USER MODEL
# ==================================

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)

    role = Column(String(20), default="user", nullable=False)
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    customers = relationship("Customer", back_populates="owner")
    predictions = relationship("Prediction", back_populates="user")
    activity_logs = relationship("ActivityLog", back_populates="user")


# ==================================
# 2. CUSTOMER MODEL
# ==================================

class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)

    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    external_customer_id = Column(String(50), nullable=True)

    gender = Column(String(10))
    senior_citizen = Column(Integer)

    partner = Column(String(5))
    dependents = Column(String(5))

    tenure = Column(Integer)

    phone_service = Column(String(10))
    multiple_lines = Column(String(30))

    internet_service = Column(String(30))
    online_security = Column(String(30))
    online_backup = Column(String(30))
    device_protection = Column(String(30))
    tech_support = Column(String(30))

    streaming_tv = Column(String(30))
    streaming_movies = Column(String(30))

    contract = Column(String(30))
    paperless_billing = Column(String(5))
    payment_method = Column(String(50))

    monthly_charges = Column(Float)
    total_charges = Column(Float)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="customers")
    predictions = relationship("Prediction", back_populates="customer")


# ==================================
# 3. PREDICTION MODEL
# ==================================

class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)

    prediction = Column(String(30), nullable=False)
    churn_probability = Column(Float, nullable=False)
    risk_level = Column(String(20), nullable=False)

    classification_threshold = Column(Float)
    recommendations = Column(JSON)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="predictions")
    customer = relationship("Customer", back_populates="predictions")


# ==================================
# 4. ACTIVITY LOG MODEL
# ==================================

class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    action = Column(String(100), nullable=False)
    details = Column(JSON)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="activity_logs")