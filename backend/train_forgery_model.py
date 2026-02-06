from ultralytics import YOLO
import os

def train_model():
    print("Initiating YOLOv8 Forgery Detection Training...")
    
    # 1. Load a pretrained model (YOLOv8 nano is fastest for this)
    model = YOLO('yolov8n.pt') 
    
    # 2. Start Training
    # Data is defined in data.yaml
    # We use 30 epochs as a base for good learning without taking hours
    results = model.train(
        data='backend/data_refined.yaml',
        epochs=30,
        imgsz=640,
        batch=8, # Small batch for desktop stability
        name='pan_forgery_detection',
        patience=5, # Early stopping if no improvement
        augment=True # Enable built-in ultralytics augmentations too
    )
    
    print("Training complete!")
    print(f"Weights saved to: {results.save_dir}")
    
    # Move the best weights to a predictable location
    best_weights = os.path.join(results.save_dir, 'weights', 'best.pt')
    if os.path.exists(best_weights):
        import shutil
        shutil.copy(best_weights, 'backend/forgery_model_best.pt')
        print("Final model exported to: backend/forgery_model_best.pt")

if __name__ == "__main__":
    train_model()
