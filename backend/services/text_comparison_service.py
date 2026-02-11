"""
Text Comparison Service with Fuzzy Matching
Compare text from uploaded image with reference to detect mistakes
"""
from rapidfuzz import fuzz
from typing import Dict, List, Tuple


def fuzzy_match_text(text1: str, text2: str, threshold: float = 80.0) -> Dict:
    """
    Compare two texts using fuzzy matching
    
    Args:
        text1: First text (usually from uploaded image)
        text2: Second text (usually from reference)
        threshold: Similarity threshold (0-100)
    
    Returns:
        dict with similarity score and match status
    """
    # Clean texts
    t1 = text1.strip().lower()
    t2 = text2.strip().lower()
    
    # Calculate similarity
    ratio = fuzz.ratio(t1, t2)
    partial_ratio = fuzz.partial_ratio(t1, t2)
    token_sort_ratio = fuzz.token_sort_ratio(t1, t2)
    
    # Use the best score
    best_score = max(ratio, partial_ratio, token_sort_ratio)
    
    return {
        "similarity": best_score,
        "is_match": best_score >= threshold,
        "matched_text": text1 if best_score >= threshold else None,
        "ratio": ratio,
        "partial_ratio": partial_ratio,
        "token_sort_ratio": token_sort_ratio
    }


def find_tamil_text_in_ocr(ocr_text: str, required_tamil_texts: List[str]) -> Dict:
    """
    Check if required Tamil texts are present in OCR
    
    Returns:
        dict with found, missing, and fuzzy matches
    """
    results = {
        "found_exact": [],
        "found_fuzzy": [],
        "missing": [],
        "fuzzy_matches": {}
    }
    
    for tamil_text in required_tamil_texts:
        # Check exact match first
        if tamil_text in ocr_text:
            results["found_exact"].append(tamil_text)
        else:
            # Try fuzzy match
            best_match = None
            best_score = 0
            
            # Split OCR into lines and check each
            lines = ocr_text.split('\n')
            for line in lines:
                match_result = fuzzy_match_text(line, tamil_text, threshold=70)
                if match_result["similarity"] > best_score:
                    best_score = match_result["similarity"]
                    best_match = line.strip()
            
            if best_score >= 70:
                results["found_fuzzy"].append(tamil_text)
                results["fuzzy_matches"][tamil_text] = {
                    "expected": tamil_text,
                    "found": best_match,
                    "similarity": best_score
                }
            else:
                results["missing"].append(tamil_text)
    
    return results


def compare_regions_text(uploaded_text: str, reference_text: str, region_name: str, 
                        important_lines: List[str] = None) -> Dict:
    """
    Compare text from uploaded region with reference region
    
    Args:
        uploaded_text: OCR from uploaded image region
        reference_text: OCR from reference image region
        region_name: Name of region (footer, header, etc.)
        important_lines: List of important text lines that must be present
    
    Returns:
        dict with mistakes found
    """
    mistakes = []
    
    # Overall similarity
    overall_match = fuzzy_match_text(uploaded_text, reference_text, threshold=75)
    
    # If very different, report
    if not overall_match["is_match"]:
        # Check for important lines
        if important_lines:
            for important_line in important_lines:
                line_match = fuzzy_match_text(uploaded_text, important_line, threshold=70)
                
                if not line_match["is_match"]:
                    # Try to find what's actually there
                    found_text = "Text not found or unclear"
                    
                    # Split uploaded text into lines and find closest match
                    lines = uploaded_text.split('\n')
                    best_score = 0
                    best_line = ""
                    
                    for line in lines:
                        if line.strip():
                            score = fuzz.partial_ratio(line.lower(), important_line.lower())
                            if score > best_score:
                                best_score = score
                                best_line = line.strip()
                    
                    if best_score > 30:  # Some similarity
                        found_text = best_line
                    
                    mistakes.append({
                        "field": f"{region_name.title()} Text",
                        "found_text": found_text,
                        "expected_text": important_line,
                        "correction": important_line,
                        "similarity": best_score,
                        "severity": "high" if best_score < 50 else "medium"
                    })
    
    return {
        "region": region_name,
        "overall_similarity": overall_match["similarity"],
        "mistakes": mistakes,
        "is_match": overall_match["is_match"]
    }


def check_important_lines_present(ocr_text: str, important_lines: List[Dict]) -> List[Dict]:
    """
    Check if all important lines are present in the document
    
    Args:
        ocr_text: Full OCR text from document
        important_lines: List of dicts with {"text": "...", "name": "..."}
    
    Returns:
        list of mistakes for missing lines
    """
    mistakes = []
    
    for line_info in important_lines:
        text = line_info["text"]
        name = line_info["name"]
        
        # Check if line is present (fuzzy match)
        match_result = fuzzy_match_text(ocr_text, text, threshold=70)
        
        if not match_result["is_match"]:
            mistakes.append({
                "field": name,
                "found_text": "Line not found",
                "expected_text": text,
                "correction": f"Must contain: {text}",
                "similarity": 0,
                "severity": "critical"
            })
    
    return mistakes
