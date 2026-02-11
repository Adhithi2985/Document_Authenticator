import os
import json
import re
from .reference_learning_service import get_learned_boilerplate
from .text_comparison_service import fuzzy_match_text

def verify_document_content(ocr_text: str, detections: list, image_path: str = None, doc_type: str = None, reference_data: dict = None, ocr_metadata: dict = None, logo_results: list = None):
    """
    LOCAL AUTHENTICATOR: Performs verification using heuristics, regex, and template matching.
    Includes OCR quality checking and visual feature integration.
    """
    if ocr_metadata is None:
        ocr_metadata = {"confidence": 50, "text_length": len(ocr_text or ""), "quality": "unknown"}
    
    if logo_results is None:
        logo_results = []
    
    # Identifiers
    identified_type = doc_type if doc_type else "other"
    entity = "Unknown"
    findings = ["Verified via Local Heuristic Engine."]
    suspicious_elements = []
    confidence = 100 # Start with perfect score
    status = "REAL"

    # Add OCR preview to findings for transparency
    findings.append(f"Technical: OCR captured {len(ocr_text or '')} characters (Confidence: {ocr_metadata.get('confidence', 0):.1f}%)")
    if ocr_text.strip():
        findings.append(f"OCR Preview: {ocr_text[:100]}...")

    # Identify type if not already provided
    ocr_lower = (ocr_text or "").lower()
    has_photo = any(d['label'] == 'photo' or 'photo' in d['name'].lower() for d in detections)
    has_signature = any(d['label'] == 'signature' or 'signature' in d['name'].lower() for d in detections)
    has_boundary = any(d['label'] == 'document_boundary' for d in detections)

    if identified_type == "other":
        # Strategy A: OCR Keywords
        if "income tax" in ocr_lower or "pan card" in ocr_lower or re.search(r"[A-Z]{5}\d{4}[A-Z]", ocr_text):
            identified_type = "pan"
            entity = "Income Tax Department"
        # Strategy B: Visual Signature (Photo + Signature = Likely PAN in this context)
        elif has_photo and has_signature:
            identified_type = "pan"
            entity = "Income Tax Department (Visual Identification)"
            findings.append("[INFO] Document visually matches PAN card layout (Photo + Signature detected).")
        # Strategy C: Shape Fallback (If we see a card shape and nothing else, assume PAN for this sandbox)
        elif has_boundary and not ocr_text.strip():
            identified_type = "pan"
            entity = "Income Tax Department (Assumed via Shape)"
            findings.append("[INFO] Detected document-like boundary. Attempting PAN-specific analysis on blurred regions.")
        # Strategy D: Bank keywords
        elif "statement" in ocr_lower or "bank" in ocr_lower or "icici" in ocr_lower:
            identified_type = "bank_statement"
            entity = "Financial Institution"

    # Handle Empty Text
    if not ocr_text.strip():
        # If we have a document type (e.g. from YOLO), we proceed to specific validators
        if identified_type == "other":
            return {
                "document_type": "Unknown",
                "primary_entity": "N/A",
                "findings": findings + ["No text detected and no document type identified via visual features."],
                "status": "FAKE",
                "confidence_score": 0,
                "suspicious_elements": [{
                    "field": "Intelligence",
                    "found": "No readable text",
                    "expected": "Valid Document",
                    "reason": "Neither OCR nor Visual Detection found a recognizable document.",
                    "severity": "critical"
                }]
            }
        else:
            findings.append("[WARN] OCR provided no text, relying solely on visual detection/layout.")
            confidence = 30 # Baseline for visual only (increased from 15)

    # 2. Heuristic-Based Verification (Adaptive Learning Disabled)
    # The system uses static reference rules and dynamic extraction.
    # No training or learning occurs from user uploads.

    # 3. Structural & Forensic Checks (Refined PAN Logic)
    if identified_type == "pan":
        # Use the new realistic PAN validator
        from .pan_validator import validate_pan_card
        from .content_tracker import check_document_uniqueness
        
        # Pass visual detections and logo results for holistic verification
        pan_result = validate_pan_card(
            ocr_text, 
            ocr_metadata=ocr_metadata,
            visual_detections=detections,
            logo_results=logo_results
        )
        
        # Check for duplicate documents based on extracted content
        uniqueness = check_document_uniqueness(pan_result['extracted_data'])
        
        # Merge results
        findings.extend(pan_result['findings'])
        suspicious_elements.extend(pan_result['suspicious_elements'])
        confidence = pan_result['confidence_score']
        status = pan_result['status']
        
        # Add uniqueness tracking
        if not uniqueness['is_unique']:
            findings.insert(0, uniqueness['warning'])
            findings.insert(1, f"Info: Hash: {uniqueness['hash']} (uploaded {uniqueness['occurrence_count']} times)")
            # Penalize duplicates but don't force SUSPICIOUS status alone
            confidence = max(0, confidence - 15)
        else:
            findings.insert(1, f"Info: Hash: {uniqueness['hash']} (unique document)")
        
        # Add extracted data to entity
        if pan_result['extracted_data']['name']:
            entity = pan_result['extracted_data']['name']
        
        # Note: We skip the old fuzzy matching logic entirely
        # The new validator extracts actual content from each document

    elif identified_type == "bank_statement":
        # IFSC Code Check
        ifsc_match = re.search(r"[A-Z]{4}0[A-Z0-9]{6}", ocr_text)
        if ifsc_match:
            findings.append(f"[PASS] Valid IFSC format detected: {ifsc_match.group(0)}")
        else:
            findings.append("[FAIL] Bank Statement: Standard 11-character IFSC code not found.")
            confidence -= 20

    # 4. Final adjustments
    # (Cleaned up legacy quality warnings)
        
    confidence = max(0, min(100, confidence))
    
    if confidence > 80:
        status = "REAL"
    elif confidence >= 40:
        status = "SUSPICIOUS"
    else:
        status = "FAKE"

    return {
        "document_type": identified_type,
        "primary_entity": entity,
        "findings": findings,
        "status": status,
        "confidence_score": confidence,
        "suspicious_elements": suspicious_elements
    }

def get_reference_data(document_type):
    if not document_type:
        return None
    
    # Use absolute path for reliability
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    reference_path = os.path.join(base_dir, "references", f"{document_type.lower()}.json")
    
    if os.path.exists(reference_path):
        try:
            with open(reference_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading reference data: {e}")
            return None
    return None
