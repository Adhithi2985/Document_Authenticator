import os
import random
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from faker import Faker
from multiprocessing import Pool, cpu_count
import functools

# Configuration
WIDTH, HEIGHT = 1011, 638
OUTPUT_DIR = "backend/dataset"
YAML_PATH = "backend/data_refined.yaml"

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
    # Re-initialize for multiprocessing safety
    fake = Faker('en_IN')
    
    is_fake = random.random() < 0.6 
    mistake_type = random.choice([1, 2, 3, 4]) if is_fake else 0
    
    # Background color from Golden Reference (light blue/cyan)
    img = Image.new('RGB', (WIDTH, HEIGHT), (225, 245, 255))
    draw = ImageDraw.Draw(img)
    
    # Subtle background pattern
    for i in range(0, HEIGHT, 15):
        draw.line([(0, i), (WIDTH, i)], fill=(210, 235, 250), width=1)

    labels = []
    
    # A. INCOME TAX DEPARTMENT (Top Left)
    h_hindi = "आयकर विभाग"
    h_eng = "INCOME TAX DEPARTMENT"
    if mistake_type == 1 and random.random() < 0.5:
        h_eng = "INCOME TX DEPT"
        labels.append(f"1 0.2 0.1 0.4 0.1") 
    draw.text((50, 20), h_hindi, fill=(30, 30, 30), font=get_font(34, bold=True))
    draw.text((50, 65), h_eng, fill=(30, 30, 30), font=get_font(28, bold=True))

    # B. National Emblem (Top Center)
    if mistake_type == 2:
        labels.append(f"2 0.5 0.1 0.1 0.1") 
    else:
        emblem_box = (WIDTH // 2 - 35, 20, WIDTH // 2 + 35, 110)
        draw.rectangle(emblem_box, outline=(10, 50, 10), width=1)
        draw.text((WIDTH // 2 - 20, 45), "EMB", fill=(10, 50, 10), font=get_font(18))

    # C. GOVT. OF INDIA (Top Right)
    g_hindi = "भारत सरकार"
    g_eng = "GOVT. OF INDIA"
    if mistake_type == 1 and random.random() >= 0.5:
        g_eng = "GOVT. OF INDA"
        labels.append(f"1 0.8 0.1 0.3 0.1")
    draw.text((WIDTH - 320, 20), g_hindi, fill=(30, 30, 30), font=get_font(34, bold=True))
    draw.text((WIDTH - 320, 65), g_eng, fill=(30, 30, 30), font=get_font(28, bold=True))

    # D. Card Title (Middle Center)
    t_hindi = "स्थायी लेखा संख्या कार्ड"
    t_eng = "Permanent Account Number Card"
    draw.text((WIDTH // 2 - 140, 140), t_hindi, fill=(10, 30, 90), font=get_font(24, bold=True))
    draw.text((WIDTH // 2 - 180, 175), t_eng, fill=(10, 30, 90), font=get_font(22, bold=True))

    # E. PAN Number
    pan = fake.bothify(text='?????####?')
    if mistake_type == 4 and random.random() < 0.3:
        pan = fake.bothify(text='????#####') 
        labels.append(f"4 0.5 0.45 0.3 0.1") 
    draw.text((WIDTH // 2 - 110, 230), pan, fill=(0, 0, 0), font=get_font(42, bold=True))

    # F. Details
    name = fake.name().upper()
    father = fake.name().upper()
    dob = fake.date(pattern='%d/%m/%Y')
    if mistake_type == 4 and random.random() >= 0.7:
        dob = fake.date(pattern='%Y-%m-%d')
        labels.append(f"4 0.15 0.9 0.2 0.1")
        
    draw.text((50, 350), "Name", fill=(10, 30, 90), font=get_font(20))
    draw.text((50, 375), name, fill=(0, 0, 0), font=get_font(26, bold=True))
    draw.text((50, 430), "Father's Name", fill=(10, 30, 90), font=get_font(20))
    draw.text((50, 455), father, fill=(0, 0, 0), font=get_font(26, bold=True))
    draw.text((50, 560), "Date of Birth", fill=(10, 30, 90), font=get_font(20))
    draw.text((50, 585), dob, fill=(0, 0, 0), font=get_font(26, bold=True))

    # G. Photo
    p_box = (50, 140, 230, 340)
    try:
        f_name = random.choice(["face1.png", "face2.png"])
        f_img = Image.open(f"backend/reference_assets/{f_name}").resize((180, 200))
        img.paste(f_img, (p_box[0], p_box[1]))
        labels.append(f"6 {(p_box[0]+p_box[2])/2/WIDTH} {(p_box[1]+p_box[3])/2/HEIGHT} {(p_box[2]-p_box[0])/WIDTH} {(p_box[3]-p_box[1])/HEIGHT}")
    except:
        draw.rectangle(p_box, fill=(200, 200, 200), outline=(0,0,0))

    # H. Signature
    s_pos = (550, 530)
    s_w, s_h = 220, 80
    if mistake_type == 3:
        # Relocate signature to a "mistake" position
        s_pos = (WIDTH - 300, 150)
        labels.append(f"3 {(s_pos[0]+s_w/2)/WIDTH} {(s_pos[1]+s_h/2)/HEIGHT} {s_w/WIDTH} {s_h/HEIGHT}")
    else:
        # Standard signature detection
        labels.append(f"5 {(s_pos[0]+s_w/2)/WIDTH} {(s_pos[1]+s_h/2)/HEIGHT} {s_w/WIDTH} {s_h/HEIGHT}")
        
    try:
        s_name = random.choice(["sig1.png", "sig2.png"])
        s_img = Image.open(f"backend/reference_assets/{s_name}").resize((s_w, s_h))
        img.paste(s_img, s_pos)
    except:
        draw.text(s_pos, "SIGNATURE", fill=(100, 100, 100), font=get_font(24))

    # I. QR Code
    qr_box = (WIDTH - 280, 200, WIDTH - 50, 430)
    draw.rectangle(qr_box, fill=(255, 255, 255), outline=(0,0,0))
    q_data = np.random.randint(0, 2, (180, 180), dtype=np.uint8) * 255
    q_pil = Image.fromarray(q_data).convert('RGB')
    img.paste(q_pil, (WIDTH - 265, 215))
    labels.append(f"7 {(qr_box[0]+qr_box[2])/2/WIDTH} {(qr_box[1]+qr_box[3])/2/HEIGHT} {(qr_box[2]-qr_box[0])/WIDTH} {(qr_box[3]-qr_box[1])/HEIGHT}")

    labels.insert(0, f"0 0.5 0.5 1.0 1.0") 

    # Heavy Augmentations
    if random.random() < 0.7:
        angle = random.uniform(-5, 5)
        img = img.rotate(angle, resample=Image.BICUBIC, expand=False, fillcolor=(255, 255, 255))
    
    cv_img = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    
    # Noise and Blur
    if random.random() < 0.4:
        cv_img = cv2.GaussianBlur(cv_img, (3, 3), 0)
    if random.random() < 0.3:
        noise = np.random.randint(0, 50, (HEIGHT, WIDTH, 3), dtype='uint8')
        cv_img = cv2.add(cv_img, noise)

    base = f"pan_aug_{index}_{mistake_type}"
    img_p = f"backend/dataset/images/{split}/{base}.jpg"
    lbl_p = f"backend/dataset/labels/{split}/{base}.txt"
    cv2.imwrite(img_p, cv_img)
    with open(lbl_p, "w") as f: f.write("\n".join(labels))

def worker(args):
    index, split = args
    generate_spec(index, split)

def main():
    ensure_dirs()
    print("Generating Hyper-Turbo PAN Dataset (300 Images)...")
    
    count = 300
    tasks = []
    for i in range(count):
        split = "train" if i < (count * 0.8) else "val"
        tasks.append((i, split))
        
    with Pool(cpu_count()) as p:
        p.map(worker, tasks)
        
    yaml_content = f"""
train: dataset/images/train
val: dataset/images/val
nc: 8
names: ['pan_card', 'mistake_header', 'mistake_emblem', 'mistake_signature', 'mistake_format', 'signature', 'photo', 'qr_code']
"""
    with open(YAML_PATH, "w") as f: f.write(yaml_content)
    print("Generation complete!")

if __name__ == "__main__":
    main()
