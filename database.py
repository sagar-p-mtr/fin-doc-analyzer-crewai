"""Database models and configuration for storing analysis results."""

import os
from datetime import datetime
from typing import Optional
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import enum

# Database configuration - using SQLite for simplicity, can be changed to PostgreSQL
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./financial_analyzer.db")

engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class AnalysisStatus(enum.Enum):
    """Status enum for analysis jobs."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class AnalysisResult(Base):
    """Model for storing financial document analysis results."""
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(36), unique=True, index=True, nullable=False)
    filename = Column(String(255), nullable=False)
    query = Column(Text, nullable=False)
    status = Column(String(20), default=AnalysisStatus.PENDING.value)
    analysis_result = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    processing_time_seconds = Column(Integer, nullable=True)


class User(Base):
    """Model for storing user information."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    api_key = Column(String(64), unique=True, index=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(String(10), default="true")


def init_db():
    """Initialize the database tables."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Dependency to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Database operations
def create_analysis_job(db, job_id: str, filename: str, query: str) -> AnalysisResult:
    """Create a new analysis job in the database."""
    db_job = AnalysisResult(
        job_id=job_id,
        filename=filename,
        query=query,
        status=AnalysisStatus.PENDING.value
    )
    db.add(db_job)
    db.commit()
    db.refresh(db_job)
    return db_job


def update_analysis_job(
    db, 
    job_id: str, 
    status: AnalysisStatus,
    result: Optional[str] = None,
    error: Optional[str] = None,
    processing_time: Optional[int] = None
) -> Optional[AnalysisResult]:
    """Update an existing analysis job."""
    db_job = db.query(AnalysisResult).filter(AnalysisResult.job_id == job_id).first()
    if db_job:
        db_job.status = status.value
        if result:
            db_job.analysis_result = result
        if error:
            db_job.error_message = error
        if status in [AnalysisStatus.COMPLETED, AnalysisStatus.FAILED]:
            db_job.completed_at = datetime.utcnow()
        if processing_time:
            db_job.processing_time_seconds = processing_time
        db.commit()
        db.refresh(db_job)
    return db_job


def get_analysis_job(db, job_id: str) -> Optional[AnalysisResult]:
    """Get an analysis job by ID."""
    return db.query(AnalysisResult).filter(AnalysisResult.job_id == job_id).first()


def get_all_analysis_jobs(db, limit: int = 100, offset: int = 0) -> list:
    """Get all analysis jobs with pagination."""
    return db.query(AnalysisResult).order_by(
        AnalysisResult.created_at.desc()
    ).offset(offset).limit(limit).all()
