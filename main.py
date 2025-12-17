"""
FastAPI Backend for PDF Diff Platform
"""
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os
import uuid
import shutil
from pathlib import Path
from typing import Optional

from pdf_parser import PDFParser
from diff_engine import DiffEngine
from pdf_generator import PDFGenerator
from config import UPLOAD_DIR, OUTPUT_DIR, STATIC_DIR, MAX_FILE_SIZE, ALLOWED_EXTENSIONS

app = FastAPI(title="PDF Diff Platform", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# In-memory storage for job status (use database in production)
jobs = {}


@app.get("/")
async def root():
    """Serve the main HTML page"""
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/compare")
async def compare_pdfs(
    old_pdf: UploadFile = File(..., description="Original PDF file"),
    new_pdf: UploadFile = File(..., description="New PDF file with changes"),
    chapter_name: str = Form(..., description="Chapter name to compare")
):
    """
    Compare two PDF files for a specific chapter
    
    Returns: Job ID for tracking the comparison
    """
    # Validate file extensions
    if not old_pdf.filename.endswith('.pdf') or not new_pdf.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Generate unique job ID
    job_id = str(uuid.uuid4())
    
    try:
        # Save uploaded files
        old_pdf_path = UPLOAD_DIR / f"{job_id}_old.pdf"
        new_pdf_path = UPLOAD_DIR / f"{job_id}_new.pdf"
        
        # Save files
        with open(old_pdf_path, "wb") as f:
            shutil.copyfileobj(old_pdf.file, f)
        
        with open(new_pdf_path, "wb") as f:
            shutil.copyfileobj(new_pdf.file, f)
        
        # Check file sizes
        if old_pdf_path.stat().st_size > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="Old PDF file too large")
        if new_pdf_path.stat().st_size > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="New PDF file too large")
        
        # Initialize parsers
        old_parser = PDFParser(str(old_pdf_path))
        new_parser = PDFParser(str(new_pdf_path))
        
        # Get chapter page ranges
        if chapter_name.upper() in ["ALL", "FULL", "ENTIRE DOCUMENT", "WHOLE DOCUMENT"]:
            # Compare entire document
            old_chapter_pages = (0, old_parser.get_total_pages() - 1)
            new_chapter_pages = (0, new_parser.get_total_pages() - 1)
            print(f"DEBUG: Comparing entire documents ({old_parser.get_total_pages()} vs {new_parser.get_total_pages()} pages)")
        else:
            # Find specific chapter
            old_chapter_pages = old_parser.get_chapter_pages(chapter_name)
            new_chapter_pages = new_parser.get_chapter_pages(chapter_name)
        
        if old_chapter_pages is None:
            # Try to get all available chapters for helpful error message
            available_chapters = old_parser.get_all_chapters()
            chapter_list = list(available_chapters.keys())
            
            # Log for server-side debugging
            print(f"DEBUG: Chapter '{chapter_name}' not found in Old PDF.")
            print(f"DEBUG: Available chapters detected: {chapter_list}")
            
            raise HTTPException(
                status_code=404,
                detail=f"Chapter '{chapter_name}' not found in old PDF. Available chapters: {chapter_list}"
            )
        
        if new_chapter_pages is None:
            available_chapters = new_parser.get_all_chapters()
            chapter_list = list(available_chapters.keys())
            
            print(f"DEBUG: Chapter '{chapter_name}' not found in New PDF.")
            
            raise HTTPException(
                status_code=404,
                detail=f"Chapter '{chapter_name}' not found in new PDF. Available chapters: {chapter_list}"
            )
        
        # Extract text lines
        old_lines = old_parser.extract_text_with_lines(*old_chapter_pages)
        new_lines = new_parser.extract_text_with_lines(*new_chapter_pages)
        
        # Extract tables
        old_tables = old_parser.extract_tables(*old_chapter_pages)
        new_tables = new_parser.extract_tables(*new_chapter_pages)
        
        # Perform diff
        diff_engine = DiffEngine()
        changes = diff_engine.compare_text_lines(old_lines, new_lines)
        table_diffs = diff_engine.compare_tables(old_tables, new_tables)
        summary = diff_engine.generate_summary(table_diffs)  # Pass table_diffs to include in summary
        
        # Generate output PDF
        output_path = OUTPUT_DIR / f"{job_id}_diff.pdf"
        pdf_gen = PDFGenerator(str(output_path))
        pdf_gen.generate_diff_pdf(
            chapter_name=chapter_name,
            changes=changes,
            table_diffs=table_diffs,
            summary=summary,
            old_pdf_name=old_pdf.filename,
            new_pdf_name=new_pdf.filename
        )
        
        # Store job info
        jobs[job_id] = {
            "status": "completed",
            "chapter_name": chapter_name,
            "old_pdf": old_pdf.filename,
            "new_pdf": new_pdf.filename,
            "output_path": str(output_path),
            "summary": summary
        }
        
        # Clean up parsers
        del old_parser
        del new_parser
        
        return JSONResponse({
            "job_id": job_id,
            "status": "completed",
            "summary": summary,
            "download_url": f"/api/download/{job_id}"
        })
    
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    
    except Exception as e:
        # Log error and return
        jobs[job_id] = {
            "status": "failed",
            "error": str(e)
        }
        raise HTTPException(status_code=500, detail=f"Comparison failed: {str(e)}")


@app.get("/api/download/{job_id}")
async def download_diff(job_id: str):
    """
    Download the generated diff PDF
    
    Args:
        job_id: Job ID from compare endpoint
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail=f"Job status: {job['status']}")
    
    output_path = Path(job["output_path"])
    
    if not output_path.exists():
        raise HTTPException(status_code=404, detail="Output file not found")
    
    return FileResponse(
        output_path,
        media_type="application/pdf",
        filename=f"diff_{job['chapter_name'].replace(' ', '_')}.pdf"
    )


@app.get("/api/chapters/{pdf_type}")
async def get_chapters(
    pdf_type: str,
    pdf_file: UploadFile = File(...)
):
    """
    Get available chapters from a PDF
    
    Args:
        pdf_type: 'old' or 'new'
        pdf_file: PDF file to analyze
    """
    try:
        # Save temporarily
        temp_id = str(uuid.uuid4())
        temp_path = UPLOAD_DIR / f"{temp_id}_temp.pdf"
        
        with open(temp_path, "wb") as f:
            shutil.copyfileobj(pdf_file.file, f)
        
        # Parse chapters
        parser = PDFParser(str(temp_path))
        chapters = parser.get_all_chapters()
        
        # Clean up
        del parser
        temp_path.unlink()
        
        return JSONResponse({
            "chapters": list(chapters.keys()),
            "chapter_details": {
                name: {"start_page": start, "end_page": end}
                for name, (start, end) in chapters.items()
            }
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to extract chapters: {str(e)}")


@app.get("/api/status/{job_id}")
async def get_job_status(job_id: str):
    """Get status of a comparison job"""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JSONResponse(jobs[job_id])


@app.delete("/api/cleanup/{job_id}")
async def cleanup_job(job_id: str):
    """Clean up files for a completed job"""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    try:
        # Delete uploaded files
        old_pdf = UPLOAD_DIR / f"{job_id}_old.pdf"
        new_pdf = UPLOAD_DIR / f"{job_id}_new.pdf"
        output_pdf = OUTPUT_DIR / f"{job_id}_diff.pdf"
        
        old_pdf.unlink(missing_ok=True)
        new_pdf.unlink(missing_ok=True)
        output_pdf.unlink(missing_ok=True)
        
        # Remove from jobs
        del jobs[job_id]
        
        return JSONResponse({"status": "cleaned up"})
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cleanup failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
