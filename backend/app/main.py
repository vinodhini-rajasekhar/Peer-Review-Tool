from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os
import uuid
import traceback
from pathlib import Path
from dotenv import load_dotenv

from app.services.pdf_processor import PDFProcessor
from app.services.review_generator import ReviewGenerator
from app.services.evidence_retriever import EvidenceRetriever
from app.services.validator import ReviewValidator

load_dotenv()

# Production: serve frontend from same origin (one link to share)
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
PRODUCTION = os.getenv("PRODUCTION", "").lower() in ("1", "true", "yes")

app = FastAPI(title="PRS Peer Review System", version="1.0.0")

# CORS: in production we serve same origin; in dev allow frontend origins
origins = ["http://localhost:5173", "http://localhost:3000"]
if PRODUCTION:
    origins = ["*"]  # Allow any origin when shared link is used
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
pdf_processor = PDFProcessor()
evidence_retriever = EvidenceRetriever()
review_generator = ReviewGenerator()
validator = ReviewValidator()


class ReviewRequest(BaseModel):
    manuscript_id: str
    api_key: Optional[str] = None


class ReviewResponse(BaseModel):
    review: Dict[str, Any]
    validation_results: Dict[str, Any]
    score: Optional[Dict[str, float]] = None


@app.get("/")
async def root():
    # Production: serve the React app
    if PRODUCTION and STATIC_DIR.exists():
        index_path = STATIC_DIR / "index.html"
        if index_path.exists():
            return FileResponse(index_path)
    return {"message": "PRS Peer Review API", "status": "running"}

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "PRS Peer Review API",
        "version": "1.0.0"
    }


@app.get("/api/test-openai")
async def test_openai():
    """
    Call OpenAI API once to verify the key works and the LLM is reachable.
    Use this to confirm the API is being hit: GET /api/test-openai
    """
    import os
    from dotenv import load_dotenv
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {
            "ok": False,
            "message": "OPENAI_API_KEY not set in .env",
            "api_hit": False,
        }
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        # Minimal call: one completion to prove we hit the API
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "Reply with exactly: OK"}],
            max_tokens=10,
        )
        content = (resp.choices[0].message.content or "").strip()
        return {
            "ok": True,
            "message": "OpenAI API responded successfully",
            "api_hit": True,
            "model_used": getattr(resp, "model", "gpt-4o-mini"),
            "reply_preview": content[:50],
        }
    except Exception as e:
        return {
            "ok": False,
            "message": str(e),
            "api_hit": True,
            "error_type": type(e).__name__,
        }


@app.post("/api/upload", response_model=Dict[str, str])
async def upload_manuscript(file: UploadFile = File(...)):
    """Upload and process a PDF manuscript"""
    file_path = None
    try:
        # Validate filename
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported. Please upload a .pdf file.")
        
        # Check file size (max 50MB)
        MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
        
        # Save uploaded file (same base as PDFProcessor)
        upload_dir = Path(__file__).resolve().parent.parent / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Use a unique filename and manuscript_id to avoid conflicts
        unique_id = str(uuid.uuid4())[:8]
        unique_filename = f"{unique_id}_{file.filename}"
        file_path = str(upload_dir / unique_filename)
        
        # Read and save file with size check
        content = await file.read()
        
        if len(content) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty. Please check your file and try again.")
        
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail=f"File is too large. Maximum size is 50MB. Your file is {len(content) / (1024*1024):.2f}MB.")
        
        # Save file
        with open(file_path, "wb") as buffer:
            buffer.write(content)
        
        # Validate it's actually a PDF by trying to open it
        try:
            import pdfplumber
            with pdfplumber.open(file_path) as test_pdf:
                if len(test_pdf.pages) == 0:
                    raise HTTPException(status_code=400, detail="PDF file appears to be empty or corrupted.")
        except Exception as pdf_error:
            if isinstance(pdf_error, HTTPException):
                raise
            raise HTTPException(status_code=400, detail=f"Invalid PDF file. Please ensure the file is a valid PDF. Error: {str(pdf_error)}")
        
        # Process PDF (pass unique_id so each upload gets unique manuscript_id)
        try:
            manuscript_id = await pdf_processor.process_pdf(file_path, file.filename, manuscript_id=unique_id)
        except Exception as process_error:
            raise HTTPException(status_code=500, detail=f"Failed to process PDF: {str(process_error)}. Please try again or contact support.")
        
        return {
            "manuscript_id": manuscript_id,
            "filename": file.filename,
            "status": "processed",
            "message": "File uploaded and processed successfully"
        }
    except HTTPException:
        # Clean up file if it was created
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass
        raise
    except Exception as e:
        # Clean up file if it was created
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass
        print(f"Upload error: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}. Please try again or contact support if the problem persists.")


@app.post("/api/review", response_model=ReviewResponse)
async def generate_review(request: ReviewRequest):
    """Generate a peer review for a manuscript"""
    try:
        # Get manuscript chunks
        chunks = pdf_processor.get_chunks(request.manuscript_id)
        if not chunks:
            raise HTTPException(status_code=404, detail="Manuscript not found")
        
        # Build evidence index
        evidence_retriever.build_index(request.manuscript_id, chunks)
        
        # Generate review
        review = await review_generator.generate_review(
            manuscript_id=request.manuscript_id,
            chunks=chunks,
            api_key=request.api_key
        )
        
        # Validate review
        validation_results = validator.validate_review(review)
        
        # Calculate score
        score = validator.calculate_score(review, validation_results)
        
        return ReviewResponse(
            review=review,
            validation_results=validation_results,
            score=score
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        print(f"[REVIEW] Review generation failed: {type(e).__name__}: {e}")
        print(f"Review generation error: {traceback.format_exc()}")
        detail = str(e)
        # Parse-like errors (JSON/decoding): return 400 with friendly message so UI shows retry
        if any(x in detail.lower() for x in ("expecting", "line ", "column ", "char ", "newline", "unescaped", "summary", '"summary"')):
            raise HTTPException(status_code=400, detail="Review could not be parsed. Please try generating again.")
        raise HTTPException(status_code=500, detail=f"Review generation failed: {detail}")


@app.get("/api/manuscripts")
async def list_manuscripts():
    """List all processed manuscripts"""
    manuscripts = pdf_processor.list_manuscripts()
    return {"manuscripts": manuscripts}


@app.get("/api/manuscript/{manuscript_id}")
async def get_manuscript(manuscript_id: str):
    """Get manuscript details"""
    chunks = pdf_processor.get_chunks(manuscript_id)
    if not chunks:
        raise HTTPException(status_code=404, detail="Manuscript not found")
    
    return {
        "manuscript_id": manuscript_id,
        "chunk_count": len(chunks),
        "chunks": chunks[:5]  # Return first 5 chunks as preview
    }


# Production: mount static files and SPA fallback (only when static build exists)
_assets_dir = STATIC_DIR / "assets"
if PRODUCTION and STATIC_DIR.exists() and (STATIC_DIR / "index.html").exists():
    if _assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=_assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        """Serve index.html for all non-API routes (SPA)."""
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        file_path = STATIC_DIR / full_path
        if file_path.is_file():
            return FileResponse(file_path)
        index_path = STATIC_DIR / "index.html"
        if index_path.exists():
            return FileResponse(index_path)
        raise HTTPException(status_code=404, detail="Not found")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
