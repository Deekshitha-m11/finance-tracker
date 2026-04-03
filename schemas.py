from pydantic import BaseModel, Field
from datetime import date
from typing import Optional
from models import RoleEnum, TransactionType

# Transaction Schemas
class TransactionBase(BaseModel):
    amount: float = Field(..., gt=0, description="Amount must be greater than zero")
    type: TransactionType
    category: str
    date: date
    notes: Optional[str] = None

class TransactionCreate(TransactionBase):
    pass

class TransactionOut(TransactionBase):
    id: int
    class Config:
        from_attributes = True

# User Schemas
class UserCreate(BaseModel):
    username: str
    password: str
    role: RoleEnum = RoleEnum.viewer

class UserOut(BaseModel):
    id: int
    username: str
    role: RoleEnum
    class Config:
        from_attributes = True

# Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str