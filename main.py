from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date

import models, schemas, crud, auth
from database import engine, get_db

# Create tables automatically on startup
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Finance Tracking System API", version="1.0.0")

# --- Startup script to inject a default Admin ---
@app.on_event("startup")
def create_default_admin():
    db = next(get_db())
    if not db.query(models.User).first():
        crud.create_user(db, schemas.UserCreate(username="admin", password="password", role=models.RoleEnum.admin))
        crud.create_user(db, schemas.UserCreate(username="analyst", password="password", role=models.RoleEnum.analyst))
        crud.create_user(db, schemas.UserCreate(username="viewer", password="password", role=models.RoleEnum.viewer))

# --- Authentication Endpoints ---
@app.post("/token", response_model=schemas.Token, tags=["Auth"])
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    access_token = auth.create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

# --- Transaction Endpoints ---
@app.post("/transactions/", response_model=schemas.TransactionOut, tags=["Transactions"])
def create_transaction(tx: schemas.TransactionCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.require_admin)):
    """Admin only: Create a new financial record"""
    return crud.create_transaction(db, tx)

@app.get("/transactions/", response_model=List[schemas.TransactionOut], tags=["Transactions"])
def read_transactions(
    skip: int = 0, limit: int = 100,
    tx_type: Optional[models.TransactionType] = None,
    category: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """All authenticated users: View transactions (Analysts/Admins can use filters)"""
    # Enforce basic role limit: Viewers cannot use advanced filters
    if current_user.role == models.RoleEnum.viewer and (tx_type or category or start_date or end_date):
        raise HTTPException(status_code=403, detail="Viewers cannot use filters. Contact an Analyst.")
    
    return crud.get_transactions(db, skip=skip, limit=limit, tx_type=tx_type, category=category, start_date=start_date, end_date=end_date)

@app.delete("/transactions/{tx_id}", tags=["Transactions"])
def delete_transaction(tx_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.require_admin)):
    """Admin only: Delete a financial record"""
    deleted = crud.delete_transaction(db, tx_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"message": "Transaction deleted successfully"}

# --- Analytics Endpoints ---
@app.get("/analytics/summary", tags=["Analytics"])
def get_summary(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """All users: Get basic total income, total expense, and balance"""
    return crud.get_financial_summary(db)

@app.get("/analytics/category-breakdown", tags=["Analytics"])
def get_category_breakdown(db: Session = Depends(get_db), current_user: models.User = Depends(auth.require_analyst)):
    """Analysts & Admins only: Get detailed expense breakdown by category"""
    return crud.get_category_breakdown(db)