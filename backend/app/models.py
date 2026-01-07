from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, ForeignKey, Enum, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
import enum


Base = declarative_base()

class UserRole(str, enum.Enum):
    USER = "user"
    ADMIN = "admin"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    role = Column(Enum(UserRole), default=UserRole.USER)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class VerificationStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

# FIX: Updated ClaimTruthLevel enum
class ClaimTruthLevel(str, enum.Enum):
    TRUE = "true"
    PROBABLY_TRUE = "probably_true"  # Changed from probablytrue
    MIXED = "mixed"
    PARTLY_TRUE = "partly_true"      # Changed from partlytrue
    FALSE = "false"
    PROBABLY_FALSE = "probably_false"  # Changed from probablyfalse
    LIKELY_FALSE = "likely_false"    # Changed from likelyfalse
    UNVERIFIED = "unverified"

class FactCheck(Base):
    __tablename__ = "factchecks"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    title = Column(String(500), nullable=True)
    input_text = Column(Text, nullable=False)
    input_url = Column(String(1000), nullable=True)
    source_type = Column(String(50), nullable=True)
    
    # Processing status
    status = Column(Enum(VerificationStatus), default=VerificationStatus.PENDING)
    error_message = Column(Text, nullable=True)
    
    # Results
    overall_confidence = Column(Float, nullable=True)
    processing_time = Column(Float, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User")
    extracted_claims = relationship("ExtractedClaim", back_populates="factcheck", cascade="all, delete-orphan")

class ExtractedClaim(Base):
    __tablename__ = "extracted_claims"
    
    id = Column(Integer, primary_key=True, index=True)
    factcheck_id = Column(Integer, ForeignKey("factchecks.id", ondelete="CASCADE"))
    
    # Claim information
    claim_text = Column(Text, nullable=False)
    confidence_score = Column(Float, nullable=True)
    claim_context = Column(Text, nullable=True)
    claim_metadata = Column(JSON, nullable=True)  # FIXED: Renamed from metadata
    
    # Verification results
    truth_level = Column(Enum(ClaimTruthLevel), default=ClaimTruthLevel.UNVERIFIED)
    truth_score = Column(Float, nullable=True)
    supporting_evidence = Column(JSON, nullable=True)
    contradicting_evidence = Column(JSON, nullable=True)
    
    # Source matching
    matched_sources = Column(JSON, nullable=True)
    source_links = Column(JSON, nullable=True)
    
    # Analysis metadata
    verification_method = Column(String(100), nullable=True)
    processed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    factcheck = relationship("FactCheck", back_populates="extracted_claims")