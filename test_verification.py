import requests
from PIL import Image, ImageDraw, ImageFont
import io

def create_test_image(text="INCOME TAX DEPARTMENT\nGOVT. OF INDIA\nABCDE1234F\n10/10/1990"):
    img = Image.new('RGB', (600, 400), color='white')
    d = ImageDraw.Draw(img)
    # default font
    try:
        font = ImageFont.truetype("arial.ttf", 20)
    except:
        font = ImageFont.load_default()
    
    d.text((50, 50), text, fill=(0, 0, 0), font=font)
    
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)
    return img_byte_arr

def test_upload():
    url = "http://localhost:8000/api/analyze"
    print(f"Testing upload to {url}...")
    
    # 1. Test Valid Layout (Simulated)
    print("\n--- Test 1: Simulating Valid PAN Text ---")
    img_data = create_test_image()
    files = {'file': ('test_pan.png', img_data, 'image/png')}
    
    try:
        response = requests.post(url, files=files)
        if response.status_code == 200:
            data = response.json()
            print("Response:", data)
            print(f"Status: {data.get('status')}")
            print(f"Confidence: {data.get('confidence_score')}")
            print(f"OCR Text: {data.get('ocr_text')}")
            print("Mistakes:", data.get('mistakes'))
        else:
            print(f"Error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"Connection failed: {e}")

    # 2. Test Invalid/Gibberish
    print("\n--- Test 2: Simulating Random Text ---")
    img_data_bad = create_test_image(text="JUST SOME RANDOM TEXT\nNO PAN NUMBER HERE")
    files_bad = {'file': ('test_bad.png', img_data_bad, 'image/png')}
    
    try:
        response = requests.post(url, files=files_bad)
        if response.status_code == 200:
            data = response.json()
            print(f"Status: {data.get('status')}") # Should be FAKE or SUSPICIOUS
        else:
             print(f"Error: {response.status_code}")
    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    test_upload()
