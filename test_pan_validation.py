"""
Test script to verify the new PAN validation system works correctly
and produces different results for different documents.
"""
import requests
from PIL import Image, ImageDraw, ImageFont
import io

def create_pan_image(pan_number, name, fathers_name, dob, include_headers=True):
    """Create a test PAN card image with specified details."""
    img = Image.new('RGB', (800, 500), color='white')
    d = ImageDraw.Draw(img)
    
    try:
        font_large = ImageFont.truetype("arial.ttf", 24)
        font_medium = ImageFont.truetype("arial.ttf", 18)
        font_small = ImageFont.truetype("arial.ttf", 14)
    except:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    y = 30
    
    # Headers (if included)
    if include_headers:
        d.text((250, y), "INCOME TAX DEPARTMENT", fill=(0, 0, 128), font=font_medium)
        y += 30
        d.text((280, y), "GOVT. OF INDIA", fill=(0, 0, 128), font=font_small)
        y += 40
    
    # PAN Card content
    d.text((50, y), "Permanent Account Number", fill=(0, 0, 0), font=font_small)
    y += 40
    d.text((50, y), pan_number, fill=(0, 0, 0), font=font_large)
    y += 60
    
    d.text((50, y), f"Name: {name}", fill=(0, 0, 0), font=font_medium)
    y += 40
    d.text((50, y), f"Father's Name: {fathers_name}", fill=(0, 0, 0), font=font_medium)
    y += 40
    d.text((50, y), f"Date of Birth: {dob}", fill=(0, 0, 0), font=font_medium)
    
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)
    return img_byte_arr

def test_pan_validation():
    """Test the PAN validation with different documents."""
    url = "http://localhost:8000/api/analyze"
    
    test_cases = [
        {
            "name": "Valid PAN - Individual",
            "pan": "ABCDP1234E",
            "holder_name": "RAJESH KUMAR",
            "father": "SURESH KUMAR",
            "dob": "15/08/1985",
            "headers": True
        },
        {
            "name": "Valid PAN - Company",
            "pan": "XYZC5678M",
            "holder_name": "TECH SOLUTIONS PVT LTD",
            "father": "N/A",
            "dob": "01/01/2010",
            "headers": True
        },
        {
            "name": "Invalid PAN - Template",
            "pan": "ABCDE1234F",
            "holder_name": "SAMPLE NAME",
            "father": "SAMPLE FATHER",
            "dob": "01/01/1990",
            "headers": True
        },
        {
            "name": "Invalid - Missing Headers",
            "pan": "MNOPF9876K",
            "holder_name": "PRIYA SHARMA",
            "father": "VIJAY SHARMA",
            "dob": "20/03/1992",
            "headers": False
        },
        {
            "name": "Invalid - Wrong PAN Format",
            "pan": "ABC123DEFG",
            "holder_name": "FAKE USER",
            "father": "FAKE FATHER",
            "dob": "99/99/9999",
            "headers": True
        }
    ]
    
    print("=" * 80)
    print("TESTING PAN VALIDATION SYSTEM")
    print("=" * 80)
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n{'='*80}")
        print(f"TEST {i}: {test['name']}")
        print(f"{'='*80}")
        print(f"PAN: {test['pan']}")
        print(f"Name: {test['holder_name']}")
        print(f"DOB: {test['dob']}")
        
        img_data = create_pan_image(
            test['pan'],
            test['holder_name'],
            test['father'],
            test['dob'],
            test['headers']
        )
        
        files = {'file': (f'test_{i}.png', img_data, 'image/png')}
        
        try:
            response = requests.post(url, files=files, timeout=30)
            if response.status_code == 200:
                data = response.json()
                print(f"\n✓ Status: {data.get('status')}")
                print(f"✓ Confidence: {data.get('confidence_score')}%")
                print(f"✓ OCR Text (first 100 chars): {data.get('ocr_text', '')[:100]}...")
                
                mistakes = data.get('mistakes', [])
                if mistakes:
                    print(f"\n⚠ Mistakes Found ({len(mistakes)}):")
                    for mistake in mistakes[:3]:  # Show first 3
                        print(f"  - {mistake.get('field')}: {mistake.get('reason')}")
                else:
                    print("\n✓ No mistakes found")
                    
            else:
                print(f"\n✗ Error: {response.status_code}")
                print(response.text[:200])
        except Exception as e:
            print(f"\n✗ Request failed: {e}")
    
    print(f"\n{'='*80}")
    print("TESTING COMPLETE")
    print(f"{'='*80}")

if __name__ == "__main__":
    test_pan_validation()
