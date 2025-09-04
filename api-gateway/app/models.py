from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class UserCreate(BaseModel):
    tenant_name: str
    username: str
    password: str


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str


class TradeCreate(BaseModel):
    symbol: str
    quantity: int
    price: float


class Trade(TradeCreate):
    id: int
    user_id: int
    timestamp: datetime


class Alert(BaseModel):
    id: int
    alert_type: str
    details: Optional[str]
    status: str
    timestamp: datetime
