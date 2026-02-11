from backend.services.verification_service import verify_document_content
from backend.services.ocr_service import extract_text_and_check_spelling
from backend.services.yolo_service import detect_objects
import sys
import os

def debug_document(file_path):
    print(f"--- Debugging: {file_path} ---")
    
    if not os.path.exists(file_path):
        print("File not found.")
        return

    # 1. Run OCR
    print("Running OCR...")
    ocr_text, _, _ = extract_text_and_check_spelling(file_path, fast_mode=True)
    print(f"OCR Text Length: {len(ocr_text)}")
    print(f"OCR Preview: {ocr_text[:200].replace('\n', ' ')}...")
    
    # 2. Run YOLO
    print("Running YOLO...")
    detections = detect_objects(file_path)
    print(f"Detections: {[d['name'] for d in detections]}")
    
    # 3. Verify
    print("Verifying...")
    result = verify_document_content(ocr_text, detections, file_path)
    
    print("\n--- RESULTS ---")
    print(f"Status: {result['status']}")
    print(f"Confidence: {result['confidence_score']}")
    print("Findings:")
    for f in result['findings']:
        print(f"  {f}")
        
    print("\nSuspicious Elements:")
    for s in result['suspicious_elements']:
        print(f"  - {s['field']}: {s['reason']} (Found: {s['found']})")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python debug_verification.py <image_path>")
    else:
        debug_document(sys.argv[1])
