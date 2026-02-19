from pydantic import BaseModel, Field, validator
from typing import Optional
from enum import Enum

class OrderStatus(str, Enum):
    PLACED = "placed"
    PREPARING = "preparing"
    READY = "ready"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class MenuCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    price: int = Field(..., gt=0, le=1000)
    description: Optional[str] = Field(None, max_length=200)
    category: Optional[str] = Field("chai")
    available: Optional[bool] = Field(True)
    
    @validator('name')
    def name_must_be_title_case(cls, v):
        return v.title()

class OrderCreate(BaseModel):
    chai_name: str = Field(..., min_length=2)
    quantity: int = Field(..., gt=0, le=20)
    special_instructions: Optional[str] = Field(None, max_length=100)
    
    @validator('chai_name')
    def normalize_chai_name(cls, v):
        return v.strip().lower().title()

class OrderUpdate(BaseModel):
    status: str = Field(...)
    
    @validator('status')
    def validate_status(cls, v):
        v = v.lower()
        if v not in [s.value for s in OrderStatus]:
            raise ValueError(f"Status must be one of: {', '.join([s.value for s in OrderStatus])}")
        return v