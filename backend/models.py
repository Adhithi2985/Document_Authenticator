from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean, JSON, Float, LargeBinary
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    full_name = Column(String)
    is_active = Column(Boolean, default=True)

    documents = relationship("Document", back_populates="owner")

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)
    file_path = Column(String)
    mime_type = Column(String)
    content = Column(LargeBinary) # Store binary data directly
    upload_date = Column(DateTime, default=datetime.utcnow)
    owner_id = Column(Integer, ForeignKey("users.id"))
    
    owner = relationship("User", back_populates="documents")
    analysis_result = relationship("AnalysisResult", back_populates="document", uselist=False)

class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"))
    is_forged = Column(Boolean)
    confidence_score = Column(Float)
    
    # Store detected objects (bounding boxes, classes) as JSON
    yolo_detections = Column(JSON) 
    
    # Store forensics data (paths to ELA images, noise metrics) as JSON
    forensics_data = Column(JSON)
    
    # Store OCR text and semantic validation errors
    ocr_text = Column(String)
    semantic_errors = Column(JSON)
    
    document = relationship("Document", back_populates="analysis_result")
