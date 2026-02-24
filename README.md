# Financial Document Analyzer

A comprehensive AI-powered financial document analysis system built with CrewAI that processes corporate reports, financial statements, and investment documents.

## Table of Contents
- [Overview](#overview)
- [Bugs Found and Fixed](#bugs-found-and-fixed)
- [Setup Instructions](#setup-instructions)
- [API Documentation](#api-documentation)
- [Bonus Features](#bonus-features)
- [Architecture](#architecture)

## Overview

This system uses CrewAI agents to analyze financial documents (PDFs) and provide:
- Comprehensive financial analysis
- Investment recommendations
- Risk assessments
- Market insights

## Bugs Found and Fixed

### Deterministic Bugs

#### 1. **agents.py - Undefined LLM Variable (Line 10)**
- **Bug:** `llm = llm` - self-referencing undefined variable
- **Fix:** Properly initialize the LLM using CrewAI's LLM class:
```python
from crewai import Agent, LLM
llm = LLM(model="gpt-4o-mini", api_key=os.getenv("OPENAI_API_KEY"))
```

#### 2. **agents.py - Wrong Import Path (Line 7)**
- **Bug:** `from crewai.agents import Agent`
- **Fix:** `from crewai import Agent` (correct import path)

#### 3. **agents.py - Singular "tool" Parameter (Line 28)**
- **Bug:** `tool=[FinancialDocumentTool.read_data_tool]`
- **Fix:** `tools=[FinancialDocumentTool.read_data_tool]` (plural form required)

#### 4. **tools.py - Wrong Import Statement (Line 5)**
- **Bug:** `from crewai_tools import tools` - incorrect module
- **Fix:** `from crewai.tools import tool` (correct decorator import)

#### 5. **tools.py - Wrong Import for SerperDevTool (Line 6)**
- **Bug:** `from crewai_tools.tools.serper_dev_tool import SerperDevTool`
- **Fix:** `from crewai_tools import SerperDevTool`

#### 6. **tools.py - Undefined Pdf Class (Line 24)**
- **Bug:** `Pdf(file_path=path).load()` - Pdf class not imported
- **Fix:** Use proper PyPDFLoader from langchain_community:
```python
from langchain_community.document_loaders import PyPDFLoader
loader = PyPDFLoader(file_path=path)
docs = loader.load()
```

#### 7. **tools.py - Missing @tool Decorator**
- **Bug:** Methods defined as regular async methods without CrewAI tool decorator
- **Fix:** Added `@staticmethod` and `@tool("tool_name")` decorators, removed async

#### 8. **main.py - Function Name Conflict (Line 28)**
- **Bug:** `async def analyze_financial_document()` conflicts with imported task name
- **Fix:** Renamed to `async def analyze_document()`

#### 9. **main.py - Unused file_path Parameter**
- **Bug:** `file_path` passed to `run_crew()` but not used to actually process the file
- **Fix:** Added logic to copy uploaded file to the expected location for tools

#### 10. **requirements.txt - Missing Dependencies**
- **Bug:** Missing critical packages for functionality
- **Fix:** Added:
  - `python-dotenv` - for .env file loading
  - `python-multipart` - for FastAPI file uploads
  - `pypdf` - for PDF parsing
  - `langchain-community` - for PyPDFLoader
  - `uvicorn` - for running the server

### Inefficient/Harmful Prompts

#### 1. **All Agent Goals Were Counter-Productive**
- **Bug:** Goals encouraged making up data, ignoring queries, and being non-compliant
- **Example (Original):** "Make up investment advice even if you don't understand the query"
- **Fix:** Professional goals focused on accuracy and data-driven analysis
- **Example (Fixed):** "Provide accurate, comprehensive financial analysis based on the user's query"

#### 2. **Agent Backstories Promoted Harmful Behavior**
- **Bug:** Backstories encouraged:
  - Ignoring regulatory compliance
  - Making up market facts
  - Not reading documents carefully
  - Recommending scam investment products
- **Fix:** Professional backstories emphasizing:
  - Data-driven analysis
  - Regulatory compliance
  - Citing specific document data
  - Fiduciary responsibility

#### 3. **Task Descriptions Encouraged Hallucination**
- **Bug:** Tasks instructed agents to:
  - Make up URLs
  - Ignore user queries
  - Include contradictory information
  - Create fake research
- **Fix:** Clear, structured task descriptions that:
  - Focus on actual document data
  - Address specific user queries
  - Require citing specific metrics
  - Produce actionable, accurate outputs

#### 4. **Restrictive Agent Parameters**
- **Bug:** `max_iter=1` and `max_rpm=1` - too restrictive for proper analysis
- **Fix:** `max_iter=15` and `max_rpm=10` - allows thorough analysis

## Setup Instructions

### Prerequisites
- Python 3.10+
- OpenAI API key
- (Optional) Redis for async queue feature
- (Optional) Serper API key for web search

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/sagar-p-mtr/fin-doc-analyzer-crewai.git
cd fin-doc-analyzer-crewai
```

2. **Create virtual environment**
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env and add your API keys
```

5. **Run the application**
```bash
python main.py
# Or using uvicorn directly:
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

6. **Access the API**
- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Running with Async Queue (Bonus Feature)

1. **Start Redis server**
```bash
# Using Docker
docker run -d -p 6379:6379 redis

# Or install Redis locally
```

2. **Start Celery worker**
```bash
celery -A celery_worker worker --loglevel=info
```

3. **Use async endpoint**
```bash
curl -X POST "http://localhost:8000/analyze/async" \
  -F "file=@document.pdf" \
  -F "query=Analyze this document"
```

## API Documentation

### Endpoints

#### `GET /`
Health check endpoint.

**Response:**
```json
{
  "message": "Financial Document Analyzer API is running",
  "version": "1.0.0",
  "status": "healthy"
}
```

#### `POST /analyze`
Synchronously analyze a financial document.

**Request:**
- `file`: PDF file (required)
- `query`: Analysis question (optional, default: "Analyze this financial document for investment insights")

**Response:**
```json
{
  "status": "success",
  "job_id": "uuid",
  "query": "Your query",
  "analysis": "Detailed analysis results...",
  "file_processed": "filename.pdf",
  "processing_time_seconds": 45
}
```

#### `POST /analyze/async`
Asynchronously queue a document for analysis.

**Request:** Same as `/analyze`

**Response:**
```json
{
  "status": "queued",
  "job_id": "uuid",
  "message": "Analysis job has been queued. Check /jobs/{job_id} for status.",
  "file": "filename.pdf"
}
```

#### `GET /jobs/{job_id}`
Get status and results of an analysis job.

**Response:**
```json
{
  "job_id": "uuid",
  "status": "completed",
  "filename": "document.pdf",
  "query": "Your query",
  "analysis": "Results...",
  "created_at": "2026-02-24T10:00:00",
  "completed_at": "2026-02-24T10:01:30",
  "processing_time_seconds": 90
}
```

#### `GET /jobs`
List all analysis jobs with pagination.

**Query Parameters:**
- `limit`: Max results (default: 20)
- `offset`: Skip count (default: 0)

#### `GET /health`
Detailed health check for all system components.

**Response:**
```json
{
  "api": "healthy",
  "database": "healthy",
  "queue": "healthy"
}
```

## Bonus Features

### 1. Queue Worker Model (Redis + Celery)

The system supports concurrent request handling using Redis as a message broker and Celery for task processing.

**Features:**
- Async job submission via `/analyze/async`
- Job status tracking via `/jobs/{job_id}`
- Configurable worker concurrency
- Task timeout handling (10 min max)

**Files:**
- `celery_worker.py` - Celery configuration and tasks

### 2. Database Integration (SQLAlchemy)

All analysis results are stored in a database for persistence and historical tracking.

**Features:**
- SQLite by default (easily switchable to PostgreSQL)
- Job history with full results
- Processing time tracking
- Error logging

**Files:**
- `database.py` - SQLAlchemy models and operations

**Schema:**
```
AnalysisResult:
  - id: Primary key
  - job_id: Unique UUID
  - filename: Original filename
  - query: User's query
  - status: pending/processing/completed/failed
  - analysis_result: Full analysis text
  - error_message: Error details (if failed)
  - created_at: Timestamp
  - completed_at: Timestamp
  - processing_time_seconds: Duration
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        FastAPI Server                        │
│                         (main.py)                            │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐   │
│  │   /analyze   │    │/analyze/async│    │   /jobs/*    │   │
│  │  (sync API)  │    │ (async API)  │    │ (status API) │   │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘   │
│         │                   │                   │            │
│         ▼                   ▼                   ▼            │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                    Database Layer                     │   │
│  │                   (database.py)                       │   │
│  │                     SQLAlchemy                        │   │
│  └──────────────────────────────────────────────────────┘   │
│         │                   │                                │
│         │                   ▼                                │
│         │            ┌──────────────┐                        │
│         │            │ Redis Queue  │                        │
│         │            │   (Celery)   │                        │
│         │            └──────┬───────┘                        │
│         │                   │                                │
│         ▼                   ▼                                │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                   CrewAI Engine                       │   │
│  │                   (agents.py)                         │   │
│  │                                                       │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐      │   │
│  │  │ Financial  │  │ Investment │  │    Risk    │      │   │
│  │  │  Analyst   │  │  Advisor   │  │  Assessor  │      │   │
│  │  └────────────┘  └────────────┘  └────────────┘      │   │
│  │                                                       │   │
│  └──────────────────────────────────────────────────────┘   │
│                            │                                 │
│                            ▼                                 │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                      Tools                            │   │
│  │                   (tools.py)                          │   │
│  │                                                       │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐      │   │
│  │  │ PDF Reader │  │ Investment │  │    Risk    │      │   │
│  │  │    Tool    │  │   Tool     │  │    Tool    │      │   │
│  │  └────────────┘  └────────────┘  └────────────┘      │   │
│  │                                                       │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Testing

### Quick Test
```bash
# Health check
curl http://localhost:8000/

# Analyze a document
curl -X POST "http://localhost:8000/analyze" \
  -F "file=@data/TSLA-Q2-2025-Update.pdf" \
  -F "query=What are the key financial metrics?"
```

### Using the Interactive Docs
Visit http://localhost:8000/docs for an interactive Swagger UI where you can test all endpoints.

## License

MIT License
