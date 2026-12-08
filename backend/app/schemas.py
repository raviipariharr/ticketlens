from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field

Category = Literal["Billing", "Technical", "Account", "Shipping", "Feature Request", "General"]
Priority = Literal["Low", "Medium", "High", "Critical"]
Status = Literal["open", "in_progress", "resolved", "closed"]


class TicketIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10, max_length=10000)
    customer_email: EmailStr


class TicketPatch(BaseModel):
    status: Optional[Status] = None
    category: Optional[Category] = None
    priority: Optional[Priority] = None


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    customer_email: str
    category: str
    priority: str
    sentiment: str
    sentiment_score: float
    suggestion: str
    analysis_source: str
    status: str
    created_at: datetime
    updated_at: datetime


class TicketPage(BaseModel):
    total: int
    items: list[TicketOut]
