"""
Reference Learning Service
Processes "Golden Images" to extract static text (boilerplate) for verification.
"""
import os
import json
import re
from typing import Dict, List, Set
from .ocr_service import extract_text_and_check_spelling

LEARNED_DIR = "backend/references/learned"
os.makedirs(LEARNED_DIR, exist_ok=True)

def learn_from_image(image_path: str, doc_type: str) -> Dict:
    """
    Extracts text from a reference image and saves it as learned boilerplate.
    """
    print(f"Learning from {image_path} for type: {doc_type}...")
    
    # 1. Extract Full Text
    # We use spelling check but we mostly care about the raw extracted strings
    full_text, typo_detections, corrections = extract_text_and_check_spelling(image_path, fast_mode=False)
    
    # 2. Tokenize and identify potential boilerplate
    # We look for lines or phrases that are likely static
    lines = [line.strip() for line in full_text.split('\n') if len(line.strip()) > 3]
    
    # Filter out things that look like personal data (dates, names, long numbers)
    boilerplate_lines = []
    for line in lines:
        # If it's a date or a 4-4-4 number, it's likely personal
        if re.search(r'\b\d{2}/\d{2}/\d{4}\b', line): continue
        if re.search(r'\b\d{4}\s\d{4}\s\d{4}\b', line): continue
        if re.search(r'\b\d{12}\b', line): continue
        
        # Add to boilerplate if it has letters
        if any(c.isalpha() for c in line):
            boilerplate_lines.append(line)
            
    learned_data = {
        "doc_type": doc_type,
        "boilerplate": boilerplate_lines,
        "full_ocr_sample": full_text[:1000] # For debugging
    }
    
    # 3. Save to learned directory
    output_path = os.path.join(LEARNED_DIR, f"{doc_type}.json")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(learned_data, f, indent=4, ensure_ascii=False)
        
    print(f"Saved learned data to {output_path}")
    return learned_data

def get_learned_boilerplate(doc_type: str) -> List[str]:
    """
    Retrieves learned boilerplate for a document type.
    """
    path = os.path.join(LEARNED_DIR, f"{doc_type.lower()}.json")
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("boilerplate", [])
        except Exception as e:
            print(f"Error loading learned data for {doc_type}: {e}")
    return []
