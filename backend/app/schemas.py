from pydantic import BaseModel, Field, EmailStr, constr, validator
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
import re

# User schemas
class UserBase(BaseModel):
    email: EmailStr
    username: constr(min_length=3, max_length=50)
    full_name: Optional[str] = None

class UserCreate(UserBase):
    password: constr(min_length=6)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(UserBase):
    id: int
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        orm_mode = True

# Token schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class TokenData(BaseModel):
    email: Optional[str] = None

# Response schemas
class SuccessResponse(BaseModel):
    status: str = "success"
    message: str
    data: Optional[dict] = None

class ErrorResponse(BaseModel):
    status: str = "error"
    message: str
    errors: Optional[list] = None

# Add these enums
class VerificationStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

# UPDATE: Add pipeline truth levels
class ClaimTruthLevel(str, Enum):
    TRUE = "true"
    PROBABLY_TRUE = "probablytrue"
    MIXED = "mixed"
    PARTLY_TRUE = "partlytrue"
    FALSE = "false"
    PROBABLY_FALSE = "probablyfalse"
    LIKELY_FALSE = "likelyfalse"
    UNVERIFIED = "unverified"

class FactCheckBase(BaseModel):
    title: Optional[str] = Field(None, max_length=500)
    input_text: Optional[str] = Field(None, max_length=5000)  # Changed: Made truly optional
    input_url: Optional[str] = None
    source_type: Optional[str] = "article"
    
    @validator('input_url')
    def validate_url(cls, v):
        if v is None or v == "":
            return None
        return v

class FactCheckCreate(FactCheckBase):
    pass

class FactCheckUpdate(BaseModel):
    status: Optional[VerificationStatus] = None
    error_message: Optional[str] = None
    overall_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    processing_time: Optional[float] = None

# Extracted Claim Schemas
class ExtractedClaimBase(BaseModel):
    claim_text: str
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    claim_context: Optional[str] = None

class ExtractedClaimCreate(ExtractedClaimBase):
    pass

# UPDATE: ExtractedClaimResponse to handle pipeline truth levels
class ExtractedClaimResponse(ExtractedClaimBase):
    id: int
    factcheck_id: int
    truth_level: ClaimTruthLevel
    truth_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    supporting_evidence: Optional[List[str]] = None
    contradicting_evidence: Optional[List[str]] = None
    source_links: Optional[List[str]] = None
    verification_method: Optional[str] = None
    metadata: Optional[Dict] = None
    processed_at: Optional[datetime] = None
    # New fields from pipeline
    claim_type: Optional[str] = None
    evidence_count: Optional[int] = None
    evidence_samples: Optional[List[str]] = None
    services_used: Optional[List[str]] = None
    suspicion_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    
    class Config:
        orm_mode = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

# UPDATE: FactCheckResponse schema
class FactCheckResponse(FactCheckBase):
    id: int
    user_id: int
    status: VerificationStatus
    error_message: Optional[str] = None
    overall_confidence: Optional[float] = None
    processing_time: Optional[float] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    extracted_claims: List[ExtractedClaimResponse] = []
    
    class Config:
        orm_mode = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

# API Response Schemas
class FactCheckSubmitResponse(SuccessResponse):
    data: dict = Field(..., example={"factcheck_id": 1, "message": "Processing started"})

class FactCheckListResponse(SuccessResponse):
    data: dict = Field(..., example={"factchecks": [], "total": 0, "page": 1, "per_page": 10})

class FactCheckDetailResponse(SuccessResponse):
    data: FactCheckResponse