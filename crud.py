from sqlalchemy.orm import Session
from sqlalchemy import func, extract
import models, schemas
from datetime import date
from typing import Optional

# -- User Logic --
def create_user(db: Session, user: schemas.UserCreate):
    from auth import get_password_hash
    hashed_pw = get_password_hash(user.password)
    db_user = models.User(username=user.username, hashed_password=hashed_pw, role=user.role)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# -- Transaction CRUD --
def create_transaction(db: Session, tx: schemas.TransactionCreate):
    db_tx = models.Transaction(**tx.model_dump())
    db.add(db_tx)
    db.commit()
    db.refresh(db_tx)
    return db_tx

def get_transactions(db: Session, skip: int = 0, limit: int = 100, 
                     tx_type: Optional[models.TransactionType] = None,
                     category: Optional[str] = None,
                     start_date: Optional[date] = None,
                     end_date: Optional[date] = None):
    query = db.query(models.Transaction)
    if tx_type:
        query = query.filter(models.Transaction.type == tx_type)
    if category:
        query = query.filter(models.Transaction.category == category)
    if start_date:
        query = query.filter(models.Transaction.date >= start_date)
    if end_date:
        query = query.filter(models.Transaction.date <= end_date)
    
    return query.order_by(models.Transaction.date.desc()).offset(skip).limit(limit).all()

def delete_transaction(db: Session, tx_id: int):
    tx = db.query(models.Transaction).filter(models.Transaction.id == tx_id).first()
    if tx:
        db.delete(tx)
        db.commit()
    return tx

# -- Analytics Logic --
def get_financial_summary(db: Session):
    income = db.query(func.sum(models.Transaction.amount)).filter(models.Transaction.type == "income").scalar() or 0.0
    expense = db.query(func.sum(models.Transaction.amount)).filter(models.Transaction.type == "expense").scalar() or 0.0
    return {
        "total_income": income,
        "total_expenses": expense,
        "current_balance": income - expense
    }

def get_category_breakdown(db: Session):
    breakdown = db.query(
        models.Transaction.category, 
        func.sum(models.Transaction.amount)
    ).filter(models.Transaction.type == "expense").group_by(models.Transaction.category).all()
    
    return [{"category": b[0], "total": b[1]} for b in breakdown]