"""
PAN Card Validator Service - DYNAMIC VERSION
Validates PAN cards with content-driven scoring (no fixed deductions).
Every document gets a unique output based on its actual extracted content.
"""
import re
from datetime import datetime
from typing import Dict, List, Tuple, Optional

# Real PAN card entity type mapping (4th character)
PAN_ENTITY_TYPES = {
    'P': 'Individual',
    'C': 'Company',
    'H': 'Hindu Undivided Family',
    'F': 'Firm/Partnership',
    'A': 'Association of Persons',
    'T': 'Trust',
    'B': 'Body of Individuals',
    'L': 'Local Authority',
    'J': 'Artificial Juridical Person',
    'G': 'Government'
}

def extract_pan_number(text: str) -> Optional[str]:
    """Extract PAN number from OCR text with OCR-error tolerance."""
    # Clean text: common OCR mistakes
    cleaned = text.upper()
    # Normalize common substitutions in PAN regions
    # (Simplified approach: find potential PAN-like blocks and fix them)
    # Pattern for PAN: 5 letters, 4 digits, 1 letter
    import re
    
    # 1. Primary Regex: tolerant of lowercase or minor artifacts
    pan_pattern = r'\b([A-Z0-9]{5}[0-9]{4}[A-Z0-9])\b'
    matches = re.findall(pan_pattern, cleaned)
    for m in matches:
        if re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]$', m):
            return m

    # 2. Robust Regex: tolerant of common OCR errors in digits/letters
    # e.g. ABCDP1234O -> ABCDP12340
    robust_pattern = r'\b([A-Z0-9]{5}[0-9O]{4}[A-Z0-9])\b'
    matches = re.findall(robust_pattern, cleaned)
    for m in matches:
        if len(m) == 10:
            # Fix common digit mistakes in the 4-digit block
            prefix = re.sub(r'0', 'O', m[:5])
            middle = re.sub(r'O', '0', m[5:9])
            suffix = re.sub(r'0', 'O', m[9])
            fixed = prefix + middle + suffix
            if re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]$', fixed):
                return fixed
    return None

def validate_pan_format(pan: str) -> Dict:
    """Validate PAN number format and structure."""
    if not pan or len(pan) != 10:
        return {"valid": False, "reason": f"PAN length is {len(pan or '')}, expected 10", "severity": "critical"}
    
    if not re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]$', pan):
        return {"valid": False, "reason": f"PAN '{pan}' doesn't match pattern LLLLLNNNNL", "severity": "critical"}
    
    entity_char = pan[3]
    if entity_char not in PAN_ENTITY_TYPES:
        return {"valid": False, "reason": f"Character '{entity_char}' at position 4 is not a valid entity type", "severity": "critical"}
    
    fake_pans = ['ABCDE1234F', 'AAAAA0000A', 'ZZZZZ9999Z', 'XXXXX0000X']
    if pan in fake_pans:
        return {"valid": False, "reason": f"'{pan}' is a known template/sample PAN", "severity": "critical"}
    
    return {"valid": True, "entity_type": PAN_ENTITY_TYPES[entity_char], "entity_code": entity_char}

def extract_name(text: str) -> Optional[str]:
    """Extract cardholder name from OCR text with extreme robustness."""
    # Strategy 1: Look for "Name" label (most common)
    name_patterns = [
        r'(?:Name|\u0928\u093e\u092e)[:\s/]*([A-Z][A-Z\s]{2,40}?)(?=\s*(?:Father|\u092a\u093f\u0924\u093e|Date|DOB|\d{2}/|$))',
        r'(?:Name|\u0928\u093e\u092e)[:\s/]*([A-Z][A-Z\s]{2,40})',
    ]
    
    for pattern in name_patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            name = re.sub(r'\s+', ' ', match.group(1).strip())
            name = re.sub(r'[^A-Z\s]', '', name.upper())
            if name not in ["NAME", "FATHER", "DATE", "DOB", "SIGNATURE", "TAX", "PERMANENT", "ACCOUNT", "NUMBER"] and 3 < len(name) < 50:
                return name
    
    # Strategy 2: Heuristic - find the largest block of capital words that isn't a label
    # (Often on PAN cards, Name is the first/second major text block)
    potential_names = re.findall(r'\b[A-Z]{3,}\s+[A-Z]{2,}(?:\s+[A-Z]{2,})?\b', text)
    for p in potential_names:
        if any(label in p.upper() for label in ["GOVT", "INDIA", "INCOME", "TAX", "DEPARTMENT", "PERMANENT", "ACCOUNT", "NUMBER"]):
            continue
        return p.strip().upper()
    
    return None

def extract_fathers_name(text: str) -> Optional[str]:
    """Extract father's name from OCR text with flexible patterns."""
    # Try multiple strategies
    
    # Strategy 1: Look for "Father's Name" label
    patterns = [
        r"(?:Father['\"]?s?\s+Name|\u092a\u093f\u0924\u093e\u0020\u0915\u093e\u0020\u0928\u093e\u092e|ftar)[:\s/]*([A-Z][A-Z\s]{2,40}?)(?=\s*(?:Date|DOB|\d{2}/|$))",
        r"(?:Father|\u092a\u093f\u0924\u093e)[:\s/]*([A-Z][A-Z\s]{2,40}?)(?=\s*(?:Date|DOB|\d{2}/|$))",
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            name = re.sub(r'\s+', ' ', match.group(1).strip())
            name = re.sub(r'[^A-Z\s]', '', name.upper())
            if 3 < len(name) < 50:
                return name
    
    return None

def extract_dob(text: str) -> Optional[str]:
    """Extract date of birth from OCR text."""
    dob_pattern = r'\b(\d{2}/\d{2}/\d{4})\b'
    matches = re.findall(dob_pattern, text)
    return matches[0] if matches else None

def validate_dob(dob_str: str) -> Dict:
    """Validate date of birth for reasonableness."""
    try:
        dob = datetime.strptime(dob_str, '%d/%m/%Y')
        today = datetime.now()
        
        if dob > today:
            return {"valid": False, "reason": f"DOB {dob_str} is in the future", "severity": "critical"}
        
        if dob.year < 1900:
            return {"valid": False, "reason": f"DOB {dob_str} is before 1900", "severity": "critical"}
        
        age = (today - dob).days // 365
        return {"valid": True, "age": age, "formatted": dob_str}
    except ValueError:
        return {"valid": False, "reason": f"'{dob_str}' is not a valid date", "severity": "critical"}

def check_required_headers(text: str) -> Dict:
    """Check for required header text on PAN card."""
    results = {}
    
    income_tax_patterns = [r'INCOME\s+TAX\s+DEPARTMENT', r'\u0906\u092f\u0915\u0930\u0020\u0935\u093f\u092d\u093e\u0917']
    results['income_tax_header'] = {'found': any(re.search(p, text, re.IGNORECASE) for p in income_tax_patterns)}
    
    govt_patterns = [r'GOVT\.?\s+OF\s+INDIA', r'GOVERNMENT\s+OF\s+INDIA', r'\u092d\u093e\u0930\u0924\u0020\u0938\u0930\u0915\u093e\u0930']
    results['govt_label'] = {'found': any(re.search(p, text, re.IGNORECASE) for p in govt_patterns)}
    
    pan_label_patterns = [r'PERMANENT\s+ACCOUNT\s+NUMBER', r'\u0938\u094d\u0925\u093e\u092f\u0940\u0020\u0916\u093e\u0924\u093e\u0020\u0938\u0902\u0916\u094d\u092f\u093e']
    results['pan_label'] = {'found': any(re.search(p, text, re.IGNORECASE) for p in pan_label_patterns)}
    
    return results

def calculate_completeness_score(extracted_data: Dict) -> int:
    """
    DYNAMIC SCORING: Calculate confidence based on text, visual, and forensic data.
    Every feature contributes to the 100-point scale.
    """
    score = 0
    max_score = 100
    
    # 1. Text Data (70 points total)
    # PAN Number (35 points)
    if extracted_data.get('pan_number'):
        if extracted_data.get('pan_valid'):
            score += 35
        else:
            score += 10 # Patterns matched but invalid entity/format
            
    # Name (15 points)
    if extracted_data.get('name'):
        score += 15
        
    # Father's Name (5 points)
    if extracted_data.get('fathers_name'):
        score += 5
        
    # DOB (10 points)
    if extracted_data.get('dob'):
        if extracted_data.get('dob_valid'):
            score += 10
        else:
            score += 3
            
    # Textual Headers (5 points)
    if extracted_data.get('income_tax_header'):
        score += 3
    if extracted_data.get('govt_label'):
        score += 2
        
    # 2. Visual Features (30 points total - Boosted for blur robustness)
    # Photo (20 points - critical for visual validation)
    if extracted_data.get('has_photo'):
        score += 20
        
    # Signature (10 points)
    if extracted_data.get('has_signature'):
        score += 10
        
    # Visual-Only Baseline: If OCR failed but we saw the card layout
    if extracted_data.get('ocr_confidence', 0) < 10 and (extracted_data.get('has_photo') or extracted_data.get('has_signature')):
        score += 15 # Bonus for layout consistency
        
    # 3. Forensic Evidence (15 points total)
    # Logos (Emblem/IT Logo)
    if extracted_data.get('has_gov_emblem'):
        score += 8
    if extracted_data.get('has_it_logo'):
        score += 7
    
    # OCR Quality Scaling: Moderate the deduction for blurred images
    # Minimum factor is 0.6 (up from 0.5) so visual detections remain viable
    ocr_quality_factor = min(1.0, max(0.6, extracted_data.get('ocr_confidence', 50) / 75))
    score = int(score * ocr_quality_factor)
    
    return min(max_score, max(0, score))

def validate_pan_card(ocr_text: str, ocr_metadata: dict = None, visual_detections: list = None, logo_results: list = None) -> Dict:
    """
    DYNAMIC VALIDATION: Every document gets unique output based on actual content.
    Includes visual feature checking (photo, signature, logos).
    """
    if ocr_metadata is None:
        ocr_metadata = {"confidence": 50, "text_length": len(ocr_text or ""), "quality": "unknown"}
    
    if visual_detections is None:
        visual_detections = []
    
    if logo_results is None:
        logo_results = []
    
    findings = []
    suspicious_elements = []
    
    # 1. Analyze Visual Detections (Photo/Signature)
    has_photo = any(d['label'] == 'photo' or 'photo' in d['name'].lower() for d in visual_detections)
    has_signature = any(d['label'] == 'signature' or 'signature' in d['name'].lower() for d in visual_detections)
    
    # 2. Analyze Logo Verification
    verified_logos = [l['logo'] for l in logo_results if l['confidence'] > 0.6]
    has_gov_emblem = any('emblem' in l.lower() or 'india' in l.lower() for l in verified_logos)
    has_it_logo = any('income' in l.lower() or 'tax' in l.lower() or 'pan' in l.lower() for l in verified_logos)
    
    # 3. Extract all text data
    pan_number = extract_pan_number(ocr_text)
    name = extract_name(ocr_text)
    fathers_name = extract_fathers_name(ocr_text)
    dob = extract_dob(ocr_text)
    headers = check_required_headers(ocr_text)
    
    # Validate extracted data
    pan_validation = validate_pan_format(pan_number) if pan_number else {"valid": False}
    dob_validation = validate_dob(dob) if dob else {"valid": False}
    
    # Build extracted data dict for scoring
    extracted_data = {
        'pan_number': pan_number,
        'pan_valid': pan_validation.get('valid', False),
        'name': name,
        'fathers_name': fathers_name,
        'dob': dob,
        'dob_valid': dob_validation.get('valid', False),
        'income_tax_header': headers['income_tax_header']['found'],
        'govt_label': headers['govt_label']['found'],
        'has_photo': has_photo,
        'has_signature': has_signature,
        'has_gov_emblem': has_gov_emblem,
        'has_it_logo': has_it_logo,
        'ocr_confidence': ocr_metadata.get('confidence', 50)
    }
    
    # DYNAMIC CONFIDENCE CALCULATION
    confidence = calculate_completeness_score(extracted_data)
    
    # Generate CONTENT-SPECIFIC findings
    ocr_conf = ocr_metadata.get('confidence', 50)
    findings.append(f"Quality: OCR Quality: {ocr_conf:.1f}% confidence, {len(ocr_text)} characters extracted")
    
    if pan_number:
        if pan_validation['valid']:
            findings.append(f"[PASS] PAN Number: '{pan_number}' (Entity: {pan_validation['entity_type']})")
        else:
            findings.append(f"[FAIL] PAN Number: '{pan_number}' - {pan_validation['reason']}")
            suspicious_elements.append({
                "field": "PAN Number",
                "found": pan_number,
                "expected": "Valid 10-character PAN",
                "reason": pan_validation['reason'],
                "severity": pan_validation['severity']
            })
    else:
        # Check if we at least saw a PAN-like block visually
        is_pan_visual = any("pan" in d['label'].lower() or "pan_card" in d['label'] for d in visual_detections)
        if is_pan_visual:
            findings.append(f"[WARN] PAN Number: Card detected visually, but text is too blurred to extract alphanumeric pattern.")
            confidence = max(confidence, 15) # Give some credit for visual detection
        else:
            findings.append(f"[FAIL] PAN Number: Not detected in text or via visual features")
            
        suspicious_elements.append({
            "field": "PAN Number",
            "found": "None",
            "expected": "10-character PAN (e.g., ABCDP1234E)",
            "reason": "PAN card is too blurred for text extraction" if is_pan_visual else "No PAN pattern found",
            "severity": "critical"
        })
    
    if name:
        findings.append(f"[PASS] Cardholder Name: '{name}'")
    else:
        findings.append(f"[FAIL] Cardholder Name: Not detected")
    
    if fathers_name:
        findings.append(f"[PASS] Father's Name: '{fathers_name}'")
    else:
        findings.append(f"[WARN] Father's Name: Not detected")
    
    if dob:
        if dob_validation['valid']:
            findings.append(f"[PASS] Date of Birth: {dob} (Age: {dob_validation['age']} years)")
        else:
            findings.append(f"[FAIL] Date of Birth: {dob} - {dob_validation['reason']}")
            suspicious_elements.append({
                "field": "Date of Birth",
                "found": dob,
                "expected": "Valid date in DD/MM/YYYY",
                "reason": dob_validation['reason'],
                "severity": dob_validation['severity']
            })
    else:
        findings.append(f"[FAIL] Date of Birth: Not detected")
    
    if headers['income_tax_header']['found']:
        findings.append(f"[PASS] Official Header: 'INCOME TAX DEPARTMENT' verified")
    else:
        findings.append(f"[FAIL] Official Header: 'INCOME TAX DEPARTMENT' not found")
    
    if headers['govt_label']['found']:
        findings.append(f"[PASS] Government Label: 'GOVT. OF INDIA' verified")
    else:
        findings.append(f"[WARN] Government Label: 'GOVT. OF INDIA' not clearly visible in text")

    # 4. Visual Evidence Findings
    if has_photo:
        findings.append("[PASS] Visual: Identity Photograph detected")
    else:
        findings.append("[WARN] Visual: Identity Photograph not detected by generic model")

    if has_signature:
        findings.append("[PASS] Visual: Handwritten Signature detected")
    else:
        findings.append("[WARN] Visual: Handwritten Signature not detected")

    if has_gov_emblem:
        findings.append("[PASS] Forensic: Government Emblem verified")
    else:
        findings.append("[WARN] Forensic: Government Emblem not matching reference")

    if has_it_logo:
        findings.append("[PASS] Forensic: Income Tax Department Logo verified")
    else:
        findings.append("[WARN] Forensic: IT Department Logo not matching reference")
    
    # Determine status based on EXTREME BLUR thresholds
    if confidence >= 70: 
        status = "REAL"
    elif confidence >= 15: # Lowered to 15 to ensure blurred but detected cards are NOT FAKE
        status = "SUSPICIOUS"
    else:
        status = "FAKE"
    
    # Add holistic completeness summary
    visual_status = 'PASS' if (has_photo or has_signature) else 'WARN'
    forensic_status = 'PASS' if (has_gov_emblem or has_it_logo) else 'WARN'
    text_status = 'PASS' if (pan_number and name) else 'FAIL' if not (pan_number or name) else 'WARN'
    
    findings.insert(0, f"Summary: Document Integrity Score is {confidence}%. Analysis shows {text_status} on text fields, {visual_status} on biometric features, and {forensic_status} on security emblems.")
    
    return {
        "status": status,
        "confidence_score": confidence,
        "findings": findings,
        "suspicious_elements": suspicious_elements,
        "extracted_data": {
            "pan_number": pan_number,
            "name": name,
            "fathers_name": fathers_name,
            "dob": dob
        }
    }
