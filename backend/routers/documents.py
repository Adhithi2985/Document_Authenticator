from fastapi import APIRouter, File, UploadFile, HTTPException, Depends, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
import shutil
import os
import uuid
import time
import asyncio
from ..database import get_db
from .. import models
from ..services.yolo_service import detect_objects
from ..services.forensics_service import perform_ela, detect_compression_artifacts
from ..services.ocr_service import extract_text_and_check_spelling
from ..services.metadata_service import analyze_metadata
from ..services.logo_service import verify_document_logos
from ..services.verification_service import verify_document_content

router = APIRouter(
    prefix="/api",
    tags=["documents"]
)

def log_timing(message):
    with open("analysis_perf.log", "a") as f:
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        f.write(f"[{timestamp}] {message}\n")
    print(message)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/analyze")
async def analyze_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    log_timing(f"--- START ANALYSIS: {file.filename} ---")
    file_path = None
    try:
        # 1. Save & Pre-process File (Temporarily for analysis)
        file_extension = file.filename.split(".")[-1]
        unique_filename = f"{uuid.uuid4()}.{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        # Read content for DB storage
        raw_content = await file.read()
        
        with open(file_path, "wb") as buffer:
            buffer.write(raw_content)
            
        # LIGHTNING OPTIMIZATION: Resize image if it's too large
        from PIL import Image
        with Image.open(file_path) as img:
            max_size = 800
            if max(img.size) > max_size:
                ratio = max_size / max(img.size)
                new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
                img = img.resize(new_size, Image.LANCZOS)
                img.save(file_path, quality=80, optimize=True)
                # Re-read the optimized content for DB storage
                with open(file_path, "rb") as f:
                    db_content = f.read()
            else:
                db_content = raw_content

        start_time = time.time()
        # 2. Run Analyses in Parallel
        # Separating tasks to handle individual failures gracefully
        async def run_task(name, func):
            log_timing(f"Starting task: {name}")
            try:
                task_start = time.time()
                res = await asyncio.to_thread(func)
                log_timing(f"Finished task: {name} in {time.time() - task_start:.2f}s")
                return res
            except Exception as e:
                log_timing(f"TASK FAILED: {name} - {str(e)}")
                # Return empty/default results based on task name
                if name == "metadata": return []
                if name == "logos": return []
                if name == "yolo": return []
                if name == "ela": return ""
                if name == "ocr": return "", [], {}
                return None

        tasks = [
            run_task("metadata", lambda: analyze_metadata(file_path)),
            run_task("logos", lambda: verify_document_logos(file_path)),
            run_task("yolo", lambda: detect_objects(file_path)),
            run_task("ela", lambda: perform_ela(file_path)),
            run_task("ocr", lambda: extract_text_and_check_spelling(file_path, fast_mode=True))
        ]
        
        results = await asyncio.gather(*tasks)
        
        metadata_flags = results[0] or []
        logo_results = results[1] or []
        detections = results[2] or []
        ela_path_full = results[3] or ""
        ocr_text, typo_detections, corrections = results[4] if results[4] else ("", [], {})
        
        logo_flags = [f"Verified logo: {l['logo']} ({l['confidence']*100:.0f}% match)" for l in logo_results]
        ela_relative_path = ""
        if ela_path_full:
            ela_filename = os.path.basename(ela_path_full)
            ela_relative_path = f"uploads/{ela_filename}"

        # 3. Guess Document Type
        guessed_type = "other"
        ocr_lower = (ocr_text or "").lower()
        if "pan card" in ocr_lower or "income tax" in ocr_lower: guessed_type = "pan"
        elif "statement" in ocr_lower or "bank" in ocr_lower: guessed_type = "bank_statement"
        
        from ..services.verification_service import get_reference_data
        ref_data = get_reference_data(guessed_type)

        # 4. Local Verification
        try:
            verification_result = verify_document_content(ocr_text, detections, file_path, doc_type=guessed_type, reference_data=ref_data)
        except Exception as e:
            log_timing(f"Verification Failed: {e}")
            verification_result = {"status": "SUSPICIOUS", "confidence_score": 50.0, "findings": [f"Verification Error: {str(e)}"]}
        
        # 5. UNIFY MISTAKES AND CORRECTIONS
        unified_mistakes = []
        for element in verification_result.get("suspicious_elements", []):
            unified_mistakes.append({
                "field": element.get("field", "Logic Check"),
                "found": element.get("found", "Incorrect value"),
                "expected": element.get("expected", "N/A"),
                "reason": element.get("reason", "Field mismatch detected"),
                "severity": "critical" if element.get("confidence_score", 50) > 80 else "medium",
                "type": "logical"
            })
            
        if corrections:
            for mistake, correction in corrections.items():
                bbox = []
                for d in typo_detections:
                    if mistake.lower() in d['name'].lower():
                        bbox = d['bbox']
                        break
                
                unified_mistakes.append({
                    "field": "Spelling/Grammar",
                    "found": mistake,
                    "expected": correction,
                    "reason": "Spelling error detected",
                    "severity": "low",
                    "type": "typo",
                    "bbox": bbox
                })
            

        filtered_detections = [d for d in detections if "mistake" not in d.get("name", "").lower()]
        total_duration = time.time() - start_time

        # 6. Save to Database
        try:
            db_doc = models.Document(
                filename=unique_filename,
                mime_type=file.content_type,
                content=db_content
            )
            db.add(db_doc)
            db.commit()
            db.refresh(db_doc)

            db_result = models.AnalysisResult(
                document_id=db_doc.id,
                is_forged=verification_result.get("status") != "REAL",
                confidence_score=verification_result.get("confidence_score", 100.0),
                yolo_detections=filtered_detections,
                forensics_data={"ela_path": ela_relative_path, "metadata_flags": metadata_flags},
                ocr_text=ocr_text,
                semantic_errors=unified_mistakes
            )
            db.add(db_result)
            db.commit()
            doc_id = db_doc.id
        except Exception as e:
            log_timing(f"Database Save Failed: {e}")
            doc_id = 0 # Fallback for local testing if DB fails

        response_data = {
            "document_id": doc_id,
            "filename": unique_filename,
            "document_type": verification_result.get("document_type", "Unknown"),
            "status": verification_result.get("status", "REAL"),
            "detections": filtered_detections,
            "mistakes": unified_mistakes,
            "ela_path": ela_relative_path,
            "ocr_text": ocr_text,
            "confidence_score": verification_result.get("confidence_score", 100.0),
            "analysis_time": f"{total_duration:.2f}s",
            "semantic_report": {
                "flags": metadata_flags + logo_flags + verification_result.get("findings", []),
                "primary_entity": verification_result.get("primary_entity", "N/A")
            }
        }
        
        # Cleanup temporary upload
        if os.path.exists(file_path):
            os.remove(file_path)

        log_timing(f"--- SUCCESS: {file.filename} in {total_duration:.2f}s ---")
        return response_data

    except Exception as e:
        if file_path and os.path.exists(file_path):
            try: os.remove(file_path)
            except: pass
        import traceback
        error_trace = traceback.format_exc()
        log_timing(f"--- CRITICAL FAILURE: {str(e)} ---\n{error_trace}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/documents/{document_id}/image")
async def get_document_image(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc or not doc.content:
        raise HTTPException(status_code=404, detail="Document image not found")
    return Response(content=doc.content, media_type=doc.mime_type)
