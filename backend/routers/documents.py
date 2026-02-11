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
    with open("analysis_perf.log", "a", encoding='utf-8') as f:
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        f.write(f"[{timestamp}] {message}\n")
    print(message)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/analyze")
async def analyze_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    log_timing(f"--- START ANALYSIS v1.3: {file.filename} ---")
    file_path = None
    try:
        # 1. Save & Pre-process File (PURE EXTRACTION FLOW - No training occurred)
        # Uploads are analyzed for verification and then discarded from memory.
        file_extension = file.filename.split(".")[-1]
        unique_filename = f"{uuid.uuid4()}.{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        # Read content for DB storage
        raw_content = await file.read()
        
        with open(file_path, "wb") as buffer:
            buffer.write(raw_content)
            
        # IMPROVED: Ensure optimal size for OCR (not too small, not too large)
        from PIL import Image
        with Image.open(file_path) as img:
            original_size = img.size
            log_timing(f"Original image size: {original_size}")
            
            # Minimum size for good OCR (upscale if too small)
            min_size = 800
            # Maximum size to prevent memory issues (downscale if too large)
            max_size = 2400
            
            width, height = img.size
            
            # Upscale small images for better OCR
            if max(width, height) < min_size:
                ratio = min_size / max(width, height)
                new_size = (int(width * ratio), int(height * ratio))
                img = img.resize(new_size, Image.LANCZOS)
                img.save(file_path, quality=95, optimize=False)
                log_timing(f"[UP] UPSCALED small image from {original_size} to {new_size} for better OCR")
                with open(file_path, "rb") as f:
                    db_content = f.read()
            # Downscale very large images
            elif max(width, height) > max_size:
                ratio = max_size / max(width, height)
                new_size = (int(width * ratio), int(height * ratio))
                img = img.resize(new_size, Image.LANCZOS)
                img.save(file_path, quality=95, optimize=False)
                log_timing(f"[DOWN] DOWNSCALED large image from {original_size} to {new_size}")
                with open(file_path, "rb") as f:
                    db_content = f.read()
            else:
                db_content = raw_content
                log_timing(f"[OK] Image size {original_size} is optimal for OCR, no resize needed")

        # 2. STEP 1: Run YOLO to find the document area (Detection Pass)
        start_time = time.time()
        log_timing("Starting Pass 1: YOLO Detection for cropping")
        detections = await asyncio.to_thread(lambda: detect_objects(file_path))
        
        # 3. INTERMEDIATE STEP: Intelligent Cropping
        # Check if we found a major document (e.g., pan_card, aadhaar, or just a large detected area)
        doc_bbox = None
        for d in detections:
            if "card" in d['label'].lower() or d['label'] in ["pan_card", "aadhaar_card"]:
                doc_bbox = d['bbox']
                break
        
        # Fallback 1: Find the largest detection if no explicit card label found
        if not doc_bbox and detections:
            detections_sorted = sorted(detections, key=lambda x: (x['bbox'][2]-x['bbox'][0])*(x['bbox'][3]-x['bbox'][1]), reverse=True)
            if detections_sorted:
                doc_bbox = detections_sorted[0]['bbox']

        # Fallback 2: OpenCV Contour Detection (Document Boundary)
        # This triggers if YOLO finds nothing (often happens on blurred images)
        if not doc_bbox:
            log_timing("YOLO found no documents. Attempting CV2 contour detection fallback...")
            try:
                import cv2
                img_cv = cv2.imread(file_path)
                gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
                blur = cv2.GaussianBlur(gray, (5,5), 0)
                edged = cv2.Canny(blur, 75, 200)
                
                cnts, _ = cv2.findContours(edged.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                if cnts:
                    c = max(cnts, key=cv2.contourArea)
                    if cv2.contourArea(c) > (img_cv.shape[0] * img_cv.shape[1] * 0.1): # At least 10% of image
                        x, y, w, h = cv2.boundingRect(c)
                        doc_bbox = [x, y, x + w, y + h]
                        log_timing(f"CV2 found potential document boundary: {doc_bbox}")
                        
                        # Add a pseudo-detection for the verification service
                        detections.append({
                            "name": "Physical Card Boundary",
                            "displayName": "Detected Document Shape",
                            "label": "document_boundary",
                            "confidence": 0.5, # OpenCV heuristic confidence
                            "bbox": doc_bbox
                        })
            except Exception as e:
                log_timing(f"CV2 boundary detection failed: {e}")

        analysis_path = file_path
        cropped_filename = None
        
        if doc_bbox:
            log_timing(f"Finalizing crop area: {doc_bbox}")
            try:
                from PIL import Image
                with Image.open(file_path) as img:
                    w, h = img.size
                    x1, y1, x2, y2 = doc_bbox
                    
                    # SELECTIVE CROPPING: Only crop if the document is < 60% of the area
                    # This prevents clipping on full-frame documents.
                    doc_area = (x2 - x1) * (y2 - y1)
                    total_area = w * h
                    if doc_area > (total_area * 0.6):
                        log_timing(f"Document takes up {doc_area/total_area*100:.1f}% of image. Skipping crop to avoid clipping.")
                        analysis_path = file_path
                    else:
                        # Add 15% padding for safe boundaries
                        pad_w = (x2 - x1) * 0.15
                        pad_h = (y2 - y1) * 0.15
                        
                        crop_x1 = max(0, x1 - pad_w)
                        crop_y1 = max(0, y1 - pad_h)
                        crop_x2 = min(w, x2 + pad_w)
                        crop_y2 = min(h, y2 + pad_h)
                        
                        if (crop_x2 - crop_x1) > 100 and (crop_y2 - crop_y1) > 100:
                            img_cropped = img.crop((crop_x1, crop_y1, crop_x2, crop_y2))
                            cropped_filename = f"crop_{unique_filename}"
                            analysis_path = os.path.join(UPLOAD_DIR, cropped_filename)
                            img_cropped.save(analysis_path, quality=95)
                            log_timing(f"Saved cropped image for analysis: {analysis_path}")
                        else:
                            log_timing("Detection area too insignificant, using original image.")
            except Exception as e:
                log_timing(f"Cropping operation failed: {e}")
                analysis_path = file_path

        # 4. STEP 2: Run Detailed Analyses (Analysis Pass)
        async def run_task(name, func):
            log_timing(f"Starting task: {name}")
            try:
                task_start = time.time()
                res = await asyncio.to_thread(func)
                log_timing(f"Finished task: {name} in {time.time() - task_start:.2f}s")
                return res
            except Exception as e:
                log_timing(f"TASK FAILED: {name} - {str(e)}")
                if name == "metadata": return []
                if name == "logos": return []
                if name == "yolo": return detections # Return first pass detections
                if name == "ela": return ""
                if name == "ocr": return "", [], {}, {"confidence": 0, "text_length": 0, "quality": "failed"}
                return None

        # Run remaining tasks on the BEST available image (cropped or original)
        tasks = [
            run_task("metadata", lambda: analyze_metadata(file_path)), # Metadata check on ORIGINAL
            run_task("logos", lambda: verify_document_logos(analysis_path)), # Logos on CROPPED image
            run_task("ela", lambda: perform_ela(file_path)), # ELA on ORIGINAL
            run_task("ocr", lambda: extract_text_and_check_spelling(analysis_path, fast_mode=True)) # OCR on CROPPED image
        ]
        
        results = await asyncio.gather(*tasks)
        
        metadata_flags = results[0] or []
        logo_results = results[1] or []
        ela_path_full = results[2] or ""
        
        # Handle new OCR metadata return format
        ocr_result = results[3] if results[3] else ("", [], {}, {"confidence": 0, "text_length": 0, "quality": "failed"})
        if len(ocr_result) == 4:
            ocr_text, typo_detections, corrections, ocr_metadata = ocr_result
        else:
            ocr_text, typo_detections, corrections = ocr_result
            ocr_metadata = {"confidence": 50, "text_length": len(ocr_text or ""), "quality": "unknown"}
        
        # DEBUG: Log OCR results
        from ..services.ocr_service import safe_log_text
        log_timing(f"OCR extracted {len(ocr_text)} characters with {ocr_metadata['confidence']:.1f}% confidence ({ocr_metadata['quality']} quality)")
        log_timing(f"OCR text preview: {safe_log_text(ocr_text[:200])}...")
        
        logo_flags = [f"Verified logo: {l['logo']} ({l['confidence']*100:.0f}% match)" for l in logo_results]
        ela_relative_path = ""
        if ela_path_full:
            ela_filename = os.path.basename(ela_path_full)
            ela_relative_path = f"uploads/{ela_filename}"

        # 5. Smarter Document Type Identification (YOLO + OCR)
        guessed_type = "other"
        ocr_lower = (ocr_text or "").lower()
        
        # Pass 1: Check YOLO detections first (Very robust for blurred images)
        for d in detections:
            if "pan" in d['label'].lower() or "pan_card" in d['label']:
                guessed_type = "pan"
                log_timing("[TYPE] Document identified as PAN via YOLO detection.")
                break
        
        # Pass 2: Check OCR keywords if YOLO was unsure
        if guessed_type == "other":
            if any(k in ocr_lower for k in ["pan card", "income tax", "permanent account", "goverment of india"]):
                guessed_type = "pan"
                log_timing("[TYPE] Document identified as PAN via OCR keywords.")
            elif "statement" in ocr_lower or "bank" in ocr_lower:
                guessed_type = "bank_statement"
                log_timing("[TYPE] Document identified as Bank Statement via OCR keywords.")
        
        from ..services.verification_service import get_reference_data
        ref_data = get_reference_data(guessed_type)

        # 4. Local Verification (pass OCR metadata and logo results for holistic checking)
        try:
            verification_result = verify_document_content(
                ocr_text, detections, file_path, 
                doc_type=guessed_type, 
                reference_data=ref_data,
                ocr_metadata=ocr_metadata,
                logo_results=logo_results
            )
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
                "severity": element.get("severity", "medium"),
                "type": "logical",
                "bbox": element.get("bbox", [])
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
        
        # Cleanup temporary upload and cropped version
        for p in [file_path, analysis_path]:
            if p and os.path.exists(p):
                try:
                    os.remove(p)
                except Exception as e:
                    print(f"Error removing file {p}: {e}")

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
