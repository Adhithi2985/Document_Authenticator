from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any
from datetime import datetime

# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: int
    is_active: bool
    
    class Config:
        orm_mode = True

# Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

# Analysis Schemas
class DetectionBox(BaseModel):
    cls: str
    conf: float
    bbox: List[float] # [x1, y1, x2, y2]

class AnalysisResponse(BaseModel):
    id: int
    document_id: int
    is_forged: bool
    confidence_score: float
    yolo_detections: List[DetectionBox]
    forensics_data: Any
    ocr_text: Optional[str] = None
    semantic_errors: List[str]

    class Config:
        orm_mode = True

class DocumentResponse(BaseModel):
    id: int
    filename: str
    upload_date: datetime
    analysis: Optional[AnalysisResponse] = None

    class Config:
        orm_mode = True
