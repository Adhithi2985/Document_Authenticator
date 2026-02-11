"""
Test script to verify name extraction works correctly
"""
from backend.services.pan_validator import extract_name, extract_fathers_name, extract_pan_number, extract_dob

# Sample OCR text from actual PAN card
test_text = """
Saal Tet Ger ae | Permanent Account Number Card 
GDOPA0873G 
ADHITHI A 
ftar at ATT / Father's Name 
ANAND: 
i at attr / ato 7 we ih | | 
MS 25984 
29/08/2005 
NYSP ea / Signature
"""

print("=" * 80)
print("TESTING NAME EXTRACTION")
print("=" * 80)

print(f"\nOCR Text:\n{test_text}\n")

# Test PAN extraction
pan = extract_pan_number(test_text)
print(f"✓ PAN Number: {pan}")

# Test name extraction
name = extract_name(test_text)
print(f"✓ Cardholder Name: {name if name else 'NOT DETECTED'}")

# Test father's name extraction
fathers_name = extract_fathers_name(test_text)
print(f"✓ Father's Name: {fathers_name if fathers_name else 'NOT DETECTED'}")

# Test DOB extraction
dob = extract_dob(test_text)
print(f"✓ Date of Birth: {dob if dob else 'NOT DETECTED'}")

print("\n" + "=" * 80)

# Test with another format
test_text2 = """
INCOME TAX DEPARTMENT
GOVT. OF INDIA
Permanent Account Number
ABCDP1234E
Name RAJESH KUMAR
Father's Name SURESH KUMAR
Date of Birth 15/08/1985
"""

print("\nTEST 2 - Different Format")
print("=" * 80)
print(f"\nOCR Text:\n{test_text2}\n")

pan2 = extract_pan_number(test_text2)
name2 = extract_name(test_text2)
fathers_name2 = extract_fathers_name(test_text2)
dob2 = extract_dob(test_text2)

print(f"✓ PAN Number: {pan2}")
print(f"✓ Cardholder Name: {name2 if name2 else 'NOT DETECTED'}")
print(f"✓ Father's Name: {fathers_name2 if fathers_name2 else 'NOT DETECTED'}")
print(f"✓ Date of Birth: {dob2 if dob2 else 'NOT DETECTED'}")

print("\n" + "=" * 80)
