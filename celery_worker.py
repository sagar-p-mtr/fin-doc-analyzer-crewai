"""Celery worker configuration for handling concurrent analysis requests."""

import os
import time
import shutil
from celery import Celery
from dotenv import load_dotenv

load_dotenv()

# Redis configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Initialize Celery app
celery_app = Celery(
    "financial_analyzer",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=600,  # 10 minutes max per task
    worker_prefetch_multiplier=1,  # Process one task at a time per worker
    worker_concurrency=4,  # Number of concurrent workers
)


@celery_app.task(bind=True, name="analyze_document_task")
def analyze_document_async(self, job_id: str, file_path: str, query: str):
    """
    Async task to analyze a financial document.
    
    Args:
        job_id: Unique identifier for this analysis job
        file_path: Path to the uploaded PDF file
        query: User's analysis query
        
    Returns:
        dict: Analysis result with status and data
    """
    from database import (
        SessionLocal, update_analysis_job, AnalysisStatus
    )
    from crewai import Crew, Process
    from agents import financial_analyst
    from task import analyze_document_task as crew_task
    
    db = SessionLocal()
    start_time = time.time()
    
    try:
        # Update status to processing
        update_analysis_job(db, job_id, AnalysisStatus.PROCESSING)
        
        # Copy uploaded file to sample.pdf location for tool access
        if os.path.exists(file_path):
            shutil.copy(file_path, "data/sample.pdf")
        
        # Run the crew
        financial_crew = Crew(
            agents=[financial_analyst],
            tasks=[crew_task],
            process=Process.sequential,
            verbose=True,
        )
        
        result = financial_crew.kickoff(inputs={'query': query})
        
        # Calculate processing time
        processing_time = int(time.time() - start_time)
        
        # Update database with result
        update_analysis_job(
            db, 
            job_id, 
            AnalysisStatus.COMPLETED,
            result=str(result),
            processing_time=processing_time
        )
        
        # Cleanup uploaded file
        if os.path.exists(file_path) and file_path != "data/sample.pdf":
            try:
                os.remove(file_path)
            except:
                pass
        
        return {
            "status": "success",
            "job_id": job_id,
            "result": str(result),
            "processing_time_seconds": processing_time
        }
        
    except Exception as e:
        processing_time = int(time.time() - start_time)
        update_analysis_job(
            db, 
            job_id, 
            AnalysisStatus.FAILED,
            error=str(e),
            processing_time=processing_time
        )
        
        return {
            "status": "failed",
            "job_id": job_id,
            "error": str(e),
            "processing_time_seconds": processing_time
        }
    
    finally:
        db.close()


@celery_app.task(name="health_check")
def health_check():
    """Simple health check task for the worker."""
    return {"status": "healthy", "timestamp": time.time()}


# Task to get queue statistics
@celery_app.task(name="get_queue_stats")
def get_queue_stats():
    """Get current queue statistics."""
    inspector = celery_app.control.inspect()
    
    stats = {
        "active_tasks": len(inspector.active() or {}),
        "scheduled_tasks": len(inspector.scheduled() or {}),
        "reserved_tasks": len(inspector.reserved() or {}),
    }
    
    return stats
