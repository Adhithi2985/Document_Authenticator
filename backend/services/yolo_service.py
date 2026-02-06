from ultralytics import YOLO
import cv2
import numpy as np

# Load model (using standard yolov8n for demo, but code supports custom trained model)
# In production, use "best.pt" from trained runs.
import os
# Load model - path to custom trained weights
# Global model placeholder for lazy loading
_yolo_model = None

def get_yolo_model():
    global _yolo_model
    if _yolo_model is None:
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        # Priority 1: New best model from recently completed training
        model_path = os.path.join(BASE_DIR, "forgery_model_best.pt")
        
        # Priority 2: Old artifacts path
        if not os.path.exists(model_path):
            model_path = os.path.join(BASE_DIR, "runs", "forgery_detection", "weights", "best.pt")
            
        # Priority 3: Base pre-trained model
        if not os.path.exists(model_path):
            model_path = os.path.join(BASE_DIR, "yolov8n.pt")
            
        _yolo_model = YOLO(model_path)
    return _yolo_model

def detect_objects(image_path: str):
    """
    Runs YOLO object detection on the image.
    Returns list of detections with bounding boxes and classes.
    """
    model = get_yolo_model()
    results = model(image_path, imgsz=480, task='detect', verbose=False)
    detections = []
    
    for result in results:
        boxes = result.boxes
        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = box.conf[0].item()
            cls = int(box.cls[0].item())
            label = model.names[cls]
            
            # Human-readable labels for our specific Indian ID classes
            display_map = {
                "face_photo": "Face Photo",
                "signature": "Signature",
                "pan_card": "PAN Card",
                "voter_id": "Voter ID",
                "passport": "Passport",
                "ration_card": "Ration Card",
                "national_emblem": "Government Emblem",
                "real_pan": "Authentic PAN Card",
                "forgery": "FORGERY DETECTED",
                "mistake_header": "Header Error Detected",
                "mistake_emblem": "Missing/Incorrect Emblem",
                "mistake_signature": "Misplaced Signature",
                "mistake_format": "Alphanumeric/DOB Format Error"
            }
            display_name = display_map.get(label, f"Detected: {label}")
            
            detections.append({
                "name": display_name, 
                "confidence": conf,
                "bbox": [x1, y1, x2, y2]
            })
            
    return detections
 
