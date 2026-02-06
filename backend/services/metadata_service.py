import piexif
from PIL import Image
import os
import re

def analyze_metadata(image_path: str):
    """
    Analyzes image metadata to find traces of editing software.
    Returns a list of forensic flags.
    """
    flags = []
    try:
        with Image.open(image_path) as img:
            # 1. Check for standard Software tag
            exif_dict = {}
            if "exif" in img.info:
                try:
                    exif_dict = piexif.load(img.info["exif"])
                except:
                    flags.append("Warning: Corrupt or manipulated EXIF header detected.")
            
            # Check Zeroth (Image) tags
            if exif_dict and piexif.ImageIFD.Software in exif_dict["0th"]:
                software = str(exif_dict["0th"][piexif.ImageIFD.Software], 'utf-8')
                if any(term in software.lower() for term in ["photoshop", "gimp", "canva", "adobe", "pixelmator", "affinity", "imagemagick", "paint.net", "corel", "figma", "photoroom", "snapseed", "picsart"]):
                    flags.append(f"Forensic Alert: Document processed with {software}")

        # 2. Check for ICC profile (Often added by design software)
        if "icc_profile" in img.info:
            # Check for non-standard profiles that hint at design software
            # pass for now, just a hint
            pass 

        # 3. Deep Analysis of the Raw File
        with open(image_path, "rb") as f:
            content = f.read()
            
            # A. Adobe Photoshop XMP and IRB markers
            if b"Adobe Photoshop" in content:
                flags.append("Forensic Alert: Hidden Photoshop XMP metadata found.")
            if b"adobe:docid:photoshop" in content:
                flags.append("Forensic Alert: Digital document signature matches Adobe Photoshop.")
            if b"8BIM" in content:
                # 8BIM is the signature for Photoshop Image Resource Blocks
                flags.append("Forensic Alert: Photoshop Image Resource Blocks (IRB) detected.")
            
            # B. XMP History (Reveals if the file was "saved", "derived", or "converted")
            # Look for <xmpMM:History> or <stEvt:action>
            history_matches = re.findall(b'<stEvt:action>([^<]+)</stEvt:action>', content)
            if history_matches:
                actions = [a.decode('utf-8', errors='ignore') for a in history_matches]
                if any(a.lower() in ["converted", "derived", "edited", "saved"] for a in actions):
                    flags.append(f"Forensic Alert: Digital history trace found ({', '.join(set(actions))}).")
            
            # C. CreatorTool and other software markers
            creator_tool = re.search(b'<xmp:CreatorTool>([^<]+)</xmp:CreatorTool>', content)
            if creator_tool:
                tool = creator_tool.group(1).decode('utf-8', errors='ignore')
                if not any(tool in f for f in flags):
                    flags.append(f"Forensic Alert: Created with {tool}")
            
            # D. Additional Software Markers
            if b"ImageMagick" in content:
                flags.append("Forensic Alert: Hidden ImageMagick processing trace detected.")
            if b"GIMP-compliant" in content or b"gimp" in content.lower():
                if not any("GIMP" in f for f in flags):
                    flags.append("Forensic Alert: Internal markers match GIMP (GNU Image Manipulation Program).")
            if b"Canvas" in content or b"Canva" in content:
                if not any("Canva" in f for f in flags):
                    flags.append("Forensic Alert: Potential Canva processing markers found.")

        # 4. Check for lack of Camera metadata (Suspicious for scans)
        if not exif_dict or not exif_dict.get("Exif"):
             # For production, we'd distinguish between "scanned" and "photographed" 
             pass

    except Exception as e:
        print(f"Metadata Analysis Error: {e}")
        
    return flags
