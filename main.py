"""Financial Document Analyzer API with CrewAI."""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Depends
from fastapi.responses import JSONResponse
from typing import Optional
import os
import uuid
import shutil
import time

from crewai import Crew, Process
from agents import financial_analyst
from task import analyze_document_task
from database import (
    init_db, get_db, create_analysis_job, update_analysis_job, 
    get_analysis_job, get_all_analysis_jobs, AnalysisStatus
)
from sqlalchemy.orm import Session

# Initialize FastAPI app
app = FastAPI(
    title="Financial Document Analyzer",
    description="AI-powered financial document analysis using CrewAI agents",
    version="1.0.0"
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database tables on startup."""
    os.makedirs("data", exist_ok=True)
    os.makedirs("outputs", exist_ok=True)
    init_db()


def run_crew(query: str, file_path: str = "data/sample.pdf") -> str:
    """Run the financial analysis crew on the specified document."""
    # Copy uploaded file to sample.pdf location for tool access
    if file_path != "data/sample.pdf" and os.path.exists(file_path):
        shutil.copy(file_path, "data/sample.pdf")
    
    financial_crew = Crew(
        agents=[financial_analyst],
        tasks=[analyze_document_task],
        process=Process.sequential,
        verbose=True,
    )
    
    result = financial_crew.kickoff(inputs={'query': query})
    return str(result)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "message": "Financial Document Analyzer API is running",
        "version": "1.0.0",
        "status": "healthy"
    }


@app.post("/analyze")
async def analyze_document(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
    db: Session = Depends(get_db)
):
    """
    Synchronously analyze a financial document.
    
    - **file**: PDF financial document to analyze
    - **query**: Specific analysis question or "Analyze this financial document for investment insights"
    
    Returns the analysis result immediately (may take a few minutes for complex documents).
    """
    job_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{job_id}.pdf"
    
    try:
        # Save uploaded file
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Validate query
        if not query or query.strip() == "":
            query = "Analyze this financial document for investment insights"
        
        # Create database record
        create_analysis_job(db, job_id, file.filename, query)
        update_analysis_job(db, job_id, AnalysisStatus.PROCESSING)
        
        start_time = time.time()
        
        # Process the financial document
        response = run_crew(query=query.strip(), file_path=file_path)
        
        processing_time = int(time.time() - start_time)
        
        # Update database with result
        update_analysis_job(
            db, job_id, AnalysisStatus.COMPLETED,
            result=response,
            processing_time=processing_time
        )
        
        return {
            "status": "success",
            "job_id": job_id,
            "query": query,
            "analysis": response,
            "file_processed": file.filename,
            "processing_time_seconds": processing_time
        }
        
    except Exception as e:
        update_analysis_job(db, job_id, AnalysisStatus.FAILED, error=str(e))
        raise HTTPException(
            status_code=500, 
            detail=f"Error processing financial document: {str(e)}"
        )
    
    finally:
        # Clean up uploaded file
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass


@app.post("/analyze/async")
async def analyze_document_async(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
    db: Session = Depends(get_db)
):
    """
    Asynchronously analyze a financial document using Celery queue.
    
    - **file**: PDF financial document to analyze
    - **query**: Specific analysis question
    
    Returns a job ID immediately. Use /jobs/{job_id} to check status and get results.
    
    Note: Requires Redis and Celery worker to be running.
    """
    job_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{job_id}.pdf"
    
    try:
        # Save uploaded file
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Validate query
        if not query or query.strip() == "":
            query = "Analyze this financial document for investment insights"
        
        # Create database record
        create_analysis_job(db, job_id, file.filename, query)
        
        # Try to queue the task with Celery
        try:
            from celery_worker import analyze_document_async as celery_task
            celery_task.delay(job_id, file_path, query.strip())
            
            return {
                "status": "queued",
                "job_id": job_id,
                "message": "Analysis job has been queued. Check /jobs/{job_id} for status.",
                "file": file.filename
            }
        except Exception as celery_error:
            # Fallback to synchronous if Celery is not available
            return JSONResponse(
                status_code=503,
                content={
                    "status": "error",
                    "message": f"Queue service unavailable: {str(celery_error)}. Use /analyze for synchronous processing.",
                    "job_id": job_id
                }
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error queuing analysis job: {str(e)}"
        )


@app.get("/jobs/{job_id}")
async def get_job_status(job_id: str, db: Session = Depends(get_db)):
    """
    Get the status and result of an analysis job.
    
    - **job_id**: The unique job identifier returned from /analyze or /analyze/async
    """
    job = get_analysis_job(db, job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    response = {
        "job_id": job.job_id,
        "status": job.status,
        "filename": job.filename,
        "query": job.query,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
        "processing_time_seconds": job.processing_time_seconds
    }
    
    if job.status == AnalysisStatus.COMPLETED.value:
        response["analysis"] = job.analysis_result
    elif job.status == AnalysisStatus.FAILED.value:
        response["error"] = job.error_message
    
    return response


@app.get("/jobs")
async def list_jobs(
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """
    List all analysis jobs with pagination.
    
    - **limit**: Maximum number of jobs to return (default: 20)
    - **offset**: Number of jobs to skip (default: 0)
    """
    jobs = get_all_analysis_jobs(db, limit=limit, offset=offset)
    
    return {
        "jobs": [
            {
                "job_id": job.job_id,
                "status": job.status,
                "filename": job.filename,
                "created_at": job.created_at.isoformat() if job.created_at else None,
                "completed_at": job.completed_at.isoformat() if job.completed_at else None
            }
            for job in jobs
        ],
        "limit": limit,
        "offset": offset
    }


@app.get("/health")
async def health_check():
    """Detailed health check endpoint."""
    health_status = {
        "api": "healthy",
        "database": "unknown",
        "queue": "unknown"
    }
    
    # Check database
    try:
        db = next(get_db())
        db.execute("SELECT 1")
        health_status["database"] = "healthy"
    except Exception as e:
        health_status["database"] = f"unhealthy: {str(e)}"
    
    # Check Redis/Celery
    try:
        from celery_worker import health_check as celery_health
        celery_health.delay()
        health_status["queue"] = "healthy"
    except Exception as e:
        health_status["queue"] = f"unavailable: {str(e)}"
    
    return health_status


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)