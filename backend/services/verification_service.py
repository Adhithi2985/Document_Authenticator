import os
import json
import re
from .reference_learning_service import get_learned_boilerplate
from .text_comparison_service import fuzzy_match_text

def verify_document_content(ocr_text: str, detections: list, image_path: str = None, doc_type: str = None, reference_data: dict = None):
    """
    LOCAL AUTHENTICATOR: Performs verification using heuristics, regex, and template matching.
    NO EXTERNAL API DEPENDENCY.
    """
    if not ocr_text.strip():
        return {
            "document_type": "Unknown",
            "primary_entity": "N/A",
            "findings": ["No text detected for verification."],
            "status": "SUSPICIOUS",
            "confidence_score": 0,
            "suspicious_elements": []
        }

    ocr_lower = ocr_text.lower()
    findings = ["Verified via Local Heuristic Engine."]
    suspicious_elements = []
    confidence = 80 # Base confidence for local detection
    status = "REAL"

    # 1. Improved Document Type Identification
    identified_type = doc_type if doc_type else "other"
    entity = "Unknown"

    if identified_type == "other":
        if "income tax" in ocr_lower or "pan card" in ocr_lower or re.search(r"[A-Z]{5}\d{4}[A-Z]", ocr_text):
            identified_type = "pan"
            entity = "Income Tax Department"
        elif "statement" in ocr_lower or "bank" in ocr_lower or "icici" in ocr_lower:
            identified_type = "bank_statement"
            entity = "Financial Institution"

    # 2. Adaptive Learning for other document types
    learned_boilerplate = get_learned_boilerplate(identified_type)
    if learned_boilerplate:
        findings.append(f"✓ Using {identified_type} dynamic boilerplate learned from reference images.")
        for required in learned_boilerplate:
            match = fuzzy_match_text(ocr_text, required, threshold=75)
            if not match["is_match"]:
                # Penalize less for learned boilerplate unless it's a critical phrase
                if any(term in required.lower() for term in ["pan", "bank", "statement", "income", "tax"]):
                    suspicious_elements.append({
                        "field": "Required Boilerplate",
                        "found": "Missing or modified",
                        "expected": required,
                        "reason": f"Expected standard text '{required}' not found.",
                        "confidence_score": 70
                    })
                    confidence -= 10

    # 3. Structural & Forensic Checks (Refined PAN Logic)
    if identified_type == "pan":
        # A. Alphanumeric Format Check (10 characters: 5L, 4D, 1L)
        # Note: PAN letters follow specific logic (e.g. 4th char is status), but we focus on format
        pan_match = re.search(r"([A-Z]{5}\d{4}[A-Z])", ocr_text)
        if not pan_match:
            findings.append("✗ PAN: Standard 10-char alphanumeric format not detected.")
            status = "FAKE"
            confidence -= 30
        else:
            findings.append(f"✓ Valid Alphanumeric PAN structure: {pan_match.group(1)}")

        # B. Header Check: INCOME TAX DEPARTMENT
        if "income tax department" not in ocr_lower:
            findings.append("✗ Header: 'INCOME TAX DEPARTMENT' missing or unreadable.")
            suspicious_elements.append({"field": "Header", "reason": "Mandatory organization label missing.", "severity": "critical"})
            status = "FAKE"
            confidence -= 20
        else:
            findings.append("✓ Mandatory header 'INCOME TAX DEPARTMENT' verified.")

        # C. Govt Check: GOVT. OF INDIA
        if "govt. of india" not in ocr_lower and "govt of india" not in ocr_lower:
            findings.append("✗ Header: 'GOVT. OF INDIA' missing or unreadable.")
            status = "FAKE"
            confidence -= 15
        else:
            findings.append("✓ Mandatory header 'GOVT. OF INDIA' verified.")

        # D. Mid-Card Check: Permanent Account Number Card
        if "permanent account number card" not in ocr_lower:
            findings.append("✗ Label: 'Permanent Account Number Card' missing or unreadable.")
            status = "SUSPICIOUS" # Less critical than organization headers
            confidence -= 10
        else:
            findings.append("✓ Middle title 'Permanent Account Number Card' verified.")

        # E. DOB Format: DD/MM/YYYY
        dob_match = re.search(r"\b\d{2}/\d{2}/\d{4}\b", ocr_text)
        if not dob_match:
            findings.append("✗ DOB: Strict DD/MM/YYYY format not found.")
            status = "SUSPICIOUS"
            confidence -= 15
        else:
            findings.append(f"✓ Valid DOB format detected: {dob_match.group(0)}")

        # F. Element Checks (Emblem & Signature)
        has_emblem = any("emblem" in d['name'].lower() for d in detections)
        has_signature = any("signature" in d['name'].lower() for d in detections)
        has_mistake = any("mistake" in d['name'].lower() for d in detections)

        if not has_emblem:
            findings.append("✗ Visual: National Emblem not detected.")
            confidence -= 10
        if not has_signature:
            findings.append("✗ Visual: Signature not detected in expected area.")
            confidence -= 15
        if has_mistake:
            findings.append("⚠ FORGERY ALERT: Model detected structural layout mistakes.")
            status = "FAKE"
            confidence = min(confidence, 40)

    elif identified_type == "bank_statement":
        # IFSC Code Check (4 letters, 0, 6 alphanumeric)
        ifsc_match = re.search(r"[A-Z]{4}0[A-Z0-9]{6}", ocr_text)
        if ifsc_match:
            findings.append(f"✓ Valid IFSC format detected: {ifsc_match.group(0)}")
        else:
            findings.append("✗ Bank Statement: Standard 11-character IFSC code not found.")
            confidence -= 10

        # Date format check (common in statements)
        date_match = re.search(r"\d{2}[-/][A-Za-z0-9]{2,3}[-/]\d{2,4}", ocr_text)
        if date_match:
            findings.append(f"✓ Document contains valid transaction dates (e.g., {date_match.group(0)}).")
        else:
            findings.append("✗ WARNING: No clear transaction dates found in the statement.")
            confidence -= 10

    # 4. Fallback Template-Based Comparison
    # We only do this if we DON'T have learned data or it's specifically required
    if reference_data and not learned_boilerplate:
        ref_data = reference_data.get("data", {})
        for field, expected_value in ref_data.items():
            if field in ["full_text", "suspicious_indicators", "document_type", "official_domain"]: 
                continue
            
            normalized_expected = " ".join(str(expected_value).lower().split())
            if normalized_expected in ocr_lower:
                findings.append(f"✓ Valid {field.replace('_', ' ').title()} matched: {expected_value}")
            else:
                status = "FAKE"
                confidence = max(0, confidence - 20)
                suspicious_elements.append({
                    "field": field.replace('_', ' ').title(),
                    "found": "Mismatched",
                    "expected": str(expected_value),
                    "reason": f"Incorrect {field.replace('_', ' ')} for this template.",
                    "confidence_score": 80
                })

    return {
        "document_type": identified_type,
        "primary_entity": entity,
        "findings": findings,
        "status": status if confidence > 40 else "FAKE",
        "confidence_score": max(0, confidence),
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
