import pytesseract
from pytesseract import Output
from PIL import Image
import cv2
import numpy as np
import os
import sys

def safe_log_text(text: str) -> str:
    """Sanitize text for safe printing to terminal (prevents UnicodeEncodeError)."""
    if not text:
        return ""
    try:
        # Try to encode with terminal's encoding, replacing problematic chars
        encoding = sys.stdout.encoding or 'ascii'
        return text.encode(encoding, errors='replace').decode(encoding)
    except:
        # Fallback: remove non-ASCII
        return "".join(c if ord(c) < 128 else '?' for c in text)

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
            print(f"[OCR] Tesseract identified at: {expanded_path}")
            break

def preprocess_extreme(image, strategy="standard"):
    """
    Extreme preprocessing strategies for blurred/low-quality documents.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    if strategy == "standard":
        # Strategy A: Sharpening + CLAHE + Adaptive Threshold
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
        sharpened = cv2.filter2D(enhanced, -1, kernel)
        denoised = cv2.fastNlMeansDenoising(sharpened, None, 10, 7, 21)
        return cv2.adaptiveThreshold(denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 15, 5)
    
    elif strategy == "binarized":
        # Strategy B: Otsu's Binarization for high contrast
        blur = cv2.GaussianBlur(gray, (3,3), 0)
        _, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return thresh
        
    elif strategy == "thickened":
        # Strategy C: Binarization + Dilation to thicken faint characters
        blur = cv2.GaussianBlur(gray, (5,5), 0)
        _, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        kernel = np.ones((2,2), np.uint8)
        dilated = cv2.dilate(thresh, kernel, iterations=1)
        return dilated
    
    elif strategy == "high_contrast":
        # Strategy D: Simple Contrast Stretching
        min_val = np.percentile(gray, 2)
        max_val = np.percentile(gray, 98)
        contrast = np.clip((gray - min_val) * (255.0 / (max_val - min_val + 1e-6)), 0, 255).astype(np.uint8)
        return contrast
        
    elif strategy == "inverted":
        # Strategy E: Inversion (for white text on dark backgrounds)
        return cv2.bitwise_not(gray)
    
    return gray

def extract_text_and_check_spelling(image_path: str, fast_mode: bool = False):
    """
    Extreme Multi-Pass OCR: Tries multiple strategies and engine modes.
    """
    try:
        # Diagnostic: check Tesseract visibility
        try:
            ver = pytesseract.get_tesseract_version()
            print(f"[OCR] Tesseract Engine v{ver} confirmed.")
        except:
            print("[OCR ERROR] Tesseract Engine not found or failed to respond!")

        print(f"\n[OCR] Extreme Scan: {image_path}")
        image = cv2.imread(image_path)
        if image is None: 
            return "", [], {}, {"confidence": 0, "text_length": 0, "quality": "failed"}

        strategies = [
            ("Standard", lambda img: preprocess_extreme(img, "standard")),
            ("Binarized", lambda img: preprocess_extreme(img, "binarized")),
            ("Thickened", lambda img: preprocess_extreme(img, "thickened")),
            ("HighContrast", lambda img: preprocess_extreme(img, "high_contrast")),
            ("Inverted", lambda img: preprocess_extreme(img, "inverted")),
            ("Original", lambda img: cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        ]
        
        best_text = ""
        best_confidence = 0
        best_results = None
        
        # Multi-PSM loop for each strategy (PSM 6: Block, PSM 3: Auto, PSM 11: Sparse)
        all_text_segments = set()
        
        for name, prep_func in strategies:
            processed = prep_func(image)
            for psm in [6, 3, 11]:
                try:
                    config = f'--oem 1 --psm {psm} -l eng'
                    results = pytesseract.image_to_data(processed, output_type=Output.DICT, config=config)
                    
                    full_text = " ".join([t for t in results['text'] if t.strip()])
                    confidences = [c for c in results['conf'] if c != -1]
                    avg_conf = sum(confidences) / len(confidences) if confidences else 0
                    
                    if full_text.strip():
                        print(f"[OCR] Pass: {name} (PSM {psm}) -> Found {len(full_text)} chars, {avg_conf:.1f}% confidence")
                        # Add unique lines/words to our greedy pool
                        for word in results['text']:
                            if word.strip():
                                all_text_segments.add(word.strip())
                    
                    # Selection logic for best_results (metadata/bounding boxes)
                    if not best_text or avg_conf > best_confidence or (abs(avg_conf - best_confidence) < 10 and len(full_text) > len(best_text)):
                        best_confidence = avg_conf
                        best_text = full_text
                        best_results = results
                except Exception as e:
                    print(f"[OCR DEBUG] strategy {name} psm {psm} error: {e}")
                    continue
        
        if not best_text:
            print("[OCR WARNING] No text extracted from any strategy")
            return "", [], {}, {"confidence": 0, "text_length": 0, "quality": "failed"}
        
        # FINAL GREEDY MERGE: Combine the structure of the 'best' pass 
        # with any unique words found in other passes that might be missing.
        greedy_text = " ".join(sorted(list(all_text_segments), key=len, reverse=True))
        # Mix the structured best_text with the greedy pool for maximum regex hits
        final_text = f"{best_text} | Greedy Pool: {greedy_text}"
        
        print(f"[OCR SUCCESS] Aggregated {len(all_text_segments)} unique words. Final Confidence: {best_confidence:.1f}%")
        
        # Return OCR metadata for quality checking
        ocr_metadata = {
            "confidence": best_confidence,
            "text_length": len(final_text),
            "quality": "high" if best_confidence > 70 else "medium" if best_confidence > 35 else "low"
        }

        if fast_mode:
            return final_text, [], {}, ocr_metadata

        # 3. Analyze context with LanguageTool (optional)
        lt = get_lt_tool()
        if lt:
            try:
                matches = lt.check(final_text)
            except:
                matches = []
        else:
            matches = []
        
        # 4. Filter for actionable typos/grammar issues
        for match in matches:
            if match.rule_id in ["MORFOLOGIK_RULE_EN_US", "EN_QUOTES"]:
                match_length = getattr(match, 'errorLength', getattr(match, 'length', 0))
                if match_length == 0: continue
                
                mistake = full_text[match.offset : match.offset + match_length]
                
                # Find bounding box
                for i in range(len(results['text'])):
                    if results['text'][i].strip().lower() == mistake.lower():
                        (x, y, w, h) = (results['left'][i], results['top'][i], results['width'][i], results['height'][i])
                        
                        typo_detections.append({
                            "name": f"Check: '{mistake}' (Potential typo)",
                            "confidence": 0.9,
                            "bbox": [x, y, x + w, y + h],
                            "cls": "typo" 
                        })
                        corrections[mistake] = match.replacements[0] if match.replacements else "unknown"
                        break

        return final_text, typo_detections, corrections, ocr_metadata

    except Exception as e:
        print(f"[OCR CRITICAL ERROR] {e}")
        import traceback
        traceback.print_exc()
        return "", [], {}, {"confidence": 0, "text_length": 0, "quality": "failed"}
