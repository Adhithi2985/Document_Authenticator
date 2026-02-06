import os
import asyncio
from backend.services.yolo_service import detect_objects
from backend.services.ocr_service import extract_text_and_check_spelling
from backend.services.verification_service import verify_document_content

async def test_verification():
    # Use the image the user said had mistakes
    image_path = "db_image_1.jpg"
    if not os.path.exists(image_path):
        print(f"Error: {image_path} not found.")
        return

    print(f"--- Running Refined Analysis on {image_path} ---")
    
    # 1. YOLO
    detections = detect_objects(image_path)
    print(f"Detections: {[d['name'] for d in detections]}")
    
    # 2. OCR
    text, typos, corrections = extract_text_and_check_spelling(image_path, fast_mode=True)
    print(f"OCR Sample: {text[:100]}...")
    
    # 3. Verification
    result = verify_document_content(text, detections, image_path, doc_type="pan")
    
    print("\n--- FINAL VERIFICATION RESULT ---")
    print(f"Status: {result['status']}")
    print(f"Confidence: {result['confidence_score']}%")
    print("Findings:")
    for f in result['findings']:
        print(f" - {f}")
    
    if result['suspicious_elements']:
        print("\nSuspicious Elements:")
        for se in result['suspicious_elements']:
            print(f" - [{se.get('field')}] {se.get('reason')} (Expected: {se.get('expected', 'N/A')})")

if __name__ == "__main__":
    asyncio.run(test_verification())
