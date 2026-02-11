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
            
        # Priority 3: Base pre-trained model (fallback)
        if not os.path.exists(model_path):
            print(f"Custom model not found at {model_path}. Falling back to yolov8n.pt")
            model_path = "yolov8n.pt" # Let ultralytics handle download/path
            
        _yolo_model = YOLO(model_path)
    return _yolo_model

def detect_objects(image_path: str):
    """
    Runs YOLO object detection on the image.
    Returns list of detections with bounding boxes and classes.
    """
    model = get_yolo_model()
    results = model(image_path, imgsz=640, task='detect', verbose=False, conf=0.15)
    detections = []
    
    for result in results:
        boxes = result.boxes
        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            try:
                conf = box.conf[0].item()
                cls = int(box.cls[0].item())
                # Check if model has custom names or generic COCO names
                # If using generic yolov8n, classes will be 'person', 'car', etc.
                label = model.names[cls]
            except:
                label = "unknown"
                conf = 0.0

            # Human-readable labels for our specific Indian ID classes
            display_map = {
                "photo": "Identity Photograph",
                "signature": "Handwritten Signature",
                "qr_code": "QR Code",
                "pan_card": "PAN Card Layout",
                "mistake_header": "Header Anomaly Detected",
                "mistake_emblem": "Emblem Structural Error",
                "mistake_signature": "Signature Placement Error",
                "mistake_format": "Typography/Format Violation"
            }
            
            # If label is not in our custom map (e.g. 'person'), keep it or filter it
            # For now, let's keep all detections but label them clearly
            display_name = display_map.get(label, f"Detected Object: {label}")
            
            # Ensure name matches frontend expectations for structural elements
            # name: 'photo', 'signature', 'qr_code'
            # displayName: 'Identity Photograph', etc.
            detections.append({
                "name": label,
                "displayName": display_name,
                "label": label,
                "confidence": conf,
                "bbox": [x1, y1, x2, y2]
            })
            
    return detections
 
