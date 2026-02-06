import cv2
import numpy as np
from PIL import Image, ImageChops, ImageEnhance
import os

def perform_ela(image_path: str, quality: int = 90) -> str:
    """
    Performs Error Level Analysis (ELA) on the image.
    Saves the ELA result alongside the original and returns the path.
    """
    with Image.open(image_path) as img:
        original = img.convert('RGB')
    
    # Save as temp JPG
    temp_path = image_path + ".temp.jpg"
    original.save(temp_path, 'JPEG', quality=quality)
    
    # Open temp and compare
    with Image.open(temp_path) as t_img:
        temp_img = t_img.convert('RGB')
        ela_image = ImageChops.difference(original, temp_img)
    
    # Enhance brightness of differences
    extrema = ela_image.getextrema()
    max_diff = max([ex[1] for ex in extrema])
    if max_diff == 0:
        max_diff = 1
    scale = 255.0 / max_diff
    
    ela_image = ImageEnhance.Brightness(ela_image).enhance(scale)
    
    # Clean up temp
    os.remove(temp_path)
    
    # Save ELA result
    ela_path = image_path + ".ela.png"
    ela_image.save(ela_path)
    
    return ela_path

def detect_compression_artifacts(image_path: str):
    """
    Simple heuristic to detect double compression or inconsistency.
    Returns a score (0-100) where higher means more likely forged/re-compressed.
    """
    # This is a simplified placeholder for advanced quantization table analysis
    # For now, we rely on ELA visual output, but this could return a metric.
    return 0.0
