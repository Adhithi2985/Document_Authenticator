import pytesseract
from pytesseract import Output
from PIL import Image
import cv2
import numpy as np
import os

# Lazy-load professional grammar tool to save startup time
_lt_tool = None

def get_lt_tool():
    global _lt_tool
    if _lt_tool is None:
        try:
            import language_tool_python
            _lt_tool = language_tool_python.LanguageTool('en-US')
        except:
            return None
    return _lt_tool

# Try to find Tesseract on Windows
if os.name == 'nt':
    tesseract_paths = [
        r'C:\Program Files\Tesseract-OCR\tesseract.exe',
        r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        r'~\AppData\Local\Tesseract-OCR\tesseract.exe'
    ]
    for path in tesseract_paths:
        expanded_path = os.path.expanduser(path)
        if os.path.exists(expanded_path):
            pytesseract.pytesseract.tesseract_cmd = expanded_path
            break

def extract_text_and_check_spelling(image_path: str, fast_mode: bool = False):
    """
    Revised Professional OCR:
    Uses Tesseract for OCR and LanguageTool for Contextual Grammar/Typo detection.
    NO HARDCODED WHITELISTS.
    """
    try:
        image = cv2.imread(image_path)
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # 1. Extract raw data (includes text, confidence, and bounding boxes)
        # SPEED: Using --oem 1 (Neural nets) and --psm 3 (Automatic) is standard
        config = '--oem 1 --psm 3'
        results = pytesseract.image_to_data(rgb_image, output_type=Output.DICT, config=config)
        
        # 2. Reconstruct full text from results
        full_text = " ".join([t for t in results['text'] if t.strip()])
        
        typo_detections = []
        corrections = {}

        if fast_mode:
            return full_text, [], {}

        # 3. Analyze context with LanguageTool
        # This understands proper nouns (names), acronyms, and sentence flow.
        lt = get_lt_tool()
        if lt:
            matches = lt.check(full_text)
        else:
            matches = []
        
        typo_detections = []
        corrections = {}
        
        # 4. Filter for actionable typos/grammar issues
        # LanguageTool returns 'offset' and 'length'. We map these back to Tesseract boxes.
        for match in matches:
            # We only care about spelling rules, or specific grammar red flags for fraud
            if match.rule_id in ["MORFOLOGIK_RULE_EN_US", "EN_QUOTES"]:
                # Use safer access for length and offset
                match_length = getattr(match, 'errorLength', getattr(match, 'length', 0))
                if match_length == 0: continue
                
                mistake = full_text[match.offset : match.offset + match_length]
                
                # Double check: does this word exist in Tesseract's boxes?
                # This helps us get the [x,y,w,h]
                found_box = False
                for i in range(len(results['text'])):
                    if results['text'][i].strip().lower() == mistake.lower():
                        (x, y, w, h) = (results['left'][i], results['top'][i], results['width'][i], results['height'][i])
                        
                        typo_detections.append({
                            "name": f"Check: {match.message}",
                            "confidence": 0.9,
                            "bbox": [x, y, x + w, y + h],
                            "cls": "typo" 
                        })
                        corrections[mistake] = match.replacements[0] if match.replacements else "unknown"
                        found_box = True
                        break

        return full_text, typo_detections, corrections

    except Exception as e:
        print(f"Professional OCR Error: {e}")
        return "", [], {}
