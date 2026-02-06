import os
import random
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from faker import Faker

fake = Faker('en_IN')

# Configuration
WIDTH, HEIGHT = 1011, 638
OUTPUT_DIR = "backend/dataset"
YAML_PATH = "backend/data_refined.yaml"

# Class Mapping
# 0: authentic_pan
# 1: mistake_header
# 2: mistake_emblem
# 3: mistake_signature
# 4: mistake_format (DOB/PAN)

def ensure_dirs():
    dirs = [
        "backend/dataset/images/train", 
        "backend/dataset/labels/train",
        "backend/dataset/images/val",
        "backend/dataset/labels/val",
        "backend/reference_assets"
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)

def get_font(size, bold=False):
    fonts = ["arial.ttf", "segoeui.ttf", "verdana.ttf", "arialbd.ttf", "seguib.ttf"]
    for f in fonts:
        try:
            return ImageFont.truetype(f, size)
        except:
            continue
    return ImageFont.load_default()

def generate_spec(index, split="train"):
    is_fake = random.random() < 0.6 # High ratio for learning mistakes
    mistake_type = random.choice([1, 2, 3, 4]) if is_fake else 0
    
    img = Image.new('RGB', (WIDTH, HEIGHT), (210, 240, 255))
    draw = ImageDraw.Draw(img)
    
    # 1. Background (Subtle scanlines/pattern)
    for i in range(0, HEIGHT, 12):
        draw.line([(0, i), (WIDTH, i)], fill=(190, 220, 245), width=1)

    labels = []
    
    # --- Elements ---
    
    # A. INCOME TAX DEPARTMENT (Top Left-ish)
    header_text = "आयकर विभाग INCOME TAX DEPARTMENT"
    header_pos = (50, 40)
    if mistake_type == 1 and random.random() < 0.5: # Mistake in header
        header_text = "आयकर विभाग INCOME TX DEPT"
        labels.append(f"1 0.25 0.1 0.4 0.1") # Label: mistake_header
    draw.text(header_pos, header_text, fill=(30, 30, 30), font=get_font(32, bold=True))

    # B. National Emblem (Top Center)
    emblem_pos = (WIDTH // 2 - 40, 30, WIDTH // 2 + 40, 120)
    if mistake_type == 2: # Mistake: Missing emblem
        labels.append(f"2 0.5 0.1 0.1 0.1") # Label: mistake_emblem
    else:
        draw.rectangle(emblem_pos, outline=(10, 50, 10), width=2)
        draw.text((WIDTH // 2 - 20, 50), "EMB", fill=(10, 50, 10), font=get_font(20))

    # C. GOVT. OF INDIA (Top Right)
    govt_text = "भारत सरकार GOVT. OF INDIA"
    govt_pos = (WIDTH - 400, 40)
    if mistake_type == 1 and random.random() >= 0.5: # Mistake in right header
        govt_text = "भारत सरकार GOVT. OF INDA"
        labels.append(f"1 0.8 0.1 0.3 0.1")
    draw.text(govt_pos, govt_text, fill=(30, 30, 30), font=get_font(32, bold=True))

    # D. "Permanent Account Number Card" (Middle)
    mid_text_hindi = "स्थायी लेखा संख्या कार्ड"
    mid_text_eng = "Permanent Account Number Card"
    draw.text((WIDTH // 2 - 150, 160), mid_text_hindi, fill=(0, 60, 160), font=get_font(26, bold=True))
    draw.text((WIDTH // 2 - 180, 195), mid_text_eng, fill=(0, 60, 160), font=get_font(24, bold=True))

    # E. PAN Number (Alphanumeric Check)
    # Correct format: 5 letters, 4 digits, 1 letter
    pan = fake.bothify(text='?????####?')
    if mistake_type == 4 and random.random() < 0.5: # Mistake in PAN format
        pan = fake.bothify(text='????#####') 
        labels.append(f"4 0.5 0.45 0.3 0.1") # Label: mistake_format
    draw.text((WIDTH // 2 - 100, 260), pan, fill=(0, 0, 0), font=get_font(48, bold=True))

    # F. Personal Details
    name = fake.name().upper()
    father = fake.name().upper()
    dob = fake.date(pattern='%d/%m/%Y')
    
    if mistake_type == 4 and random.random() >= 0.5: # Incorrect DOB format
        dob = fake.date(pattern='%Y-%m-%d')
        labels.append(f"4 0.15 0.9 0.2 0.1")
        
    draw.text((50, 350), "نام / Name", fill=(0, 60, 160), font=get_font(20)) # Small Arabic/Urdu hint for realism
    draw.text((50, 375), name, fill=(0, 0, 0), font=get_font(26, bold=True))
    
    draw.text((50, 430), "पिता का नाम / Father's Name", fill=(0, 60, 160), font=get_font(20))
    draw.text((50, 455), father, fill=(0, 0, 0), font=get_font(26, bold=True))
    
    draw.text((50, 560), "জন্ম তারিখ / Date of Birth", fill=(0, 60, 160), font=get_font(20))
    draw.text((50, 585), dob, fill=(0, 0, 0), font=get_font(26, bold=True))

    # G. Photo (Left Middle)
    photo_box = [50, 140, 230, 340]
    draw.rectangle(photo_box, fill=(200, 200, 200), outline=(0,0,0))
    try:
        face = Image.open("backend/reference_assets/face1.png").resize((180, 200))
        img.paste(face, (50, 140))
    except: pass

    # H. Signature (Bottom Right)
    sig_pos = (550, 530)
    if mistake_type == 3: # Misplaced Signature
        sig_pos = (WIDTH - 300, 150) # Place it near the top right instead
        labels.append(f"3 {sig_pos[0]/WIDTH + 0.1} {sig_pos[1]/HEIGHT + 0.05} 0.2 0.1")
    
    try:
        sig = Image.open("backend/reference_assets/sig1.png").resize((220, 80))
        img.paste(sig, sig_pos)
    except:
        draw.text(sig_pos, "SIGN HERE", fill=(100, 100, 100), font=get_font(24))

    # Final label for the card itself
    labels.insert(0, f"0 0.5 0.5 1.0 1.0") # Class 0: authentic_pan (the whole card)

    # Augmentations
    angle = random.uniform(-2.5, 2.5)
    img = img.rotate(angle, resample=Image.BICUBIC, expand=False, fillcolor=(255, 255, 255))
    
    cv_img = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    # Brightness adjustment
    brightness = random.randint(-40, 40)
    cv_img = np.int16(cv_img) + brightness
    cv_img = np.clip(cv_img, 0, 255).astype(np.uint8)

    # Save
    base_name = f"pan_ref_{index}_{mistake_type}"
    img_path = f"backend/dataset/images/{split}/{base_name}.jpg"
    label_path = f"backend/dataset/labels/{split}/{base_name}.txt"
    
    cv2.imwrite(img_path, cv_img)
    with open(label_path, "w") as f:
        f.write("\n".join(labels))

def main():
    ensure_dirs()
    print("Generating Refined PAN Dataset (Concept Training)...")
    count = 150
    for i in range(count):
        split = "train" if i < (count * 0.8) else "val"
        generate_spec(i, split)
        if i % 25 == 0: print(f"Generated {i}/{count} images...")
    
    yaml_content = f"""
train: dataset/images/train
val: dataset/images/val
nc: 5
names: ['pan_card', 'mistake_header', 'mistake_emblem', 'mistake_signature', 'mistake_format']
"""
    with open(YAML_PATH, "w") as f: f.write(yaml_content)
    print("Done! Dataset ready at backend/dataset")

if __name__ == "__main__":
    main()
