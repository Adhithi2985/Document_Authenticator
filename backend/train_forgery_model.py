from ultralytics import YOLO
import os

def train_model():
    print("Initiating YOLOv8 Forgery Detection Training...")
    
    # 1. Load a pretrained model (YOLOv8 nano is fastest for CPU training)
    model = YOLO('yolov8n.pt') 
    
    # 2. Start Training
    # Hyper-Turbo: 5 epochs @ 416px for ~45 min completion on CPU
    results = model.train(
        data='backend/data_refined.yaml',
        epochs=5,
        imgsz=416,
        batch=8, 
        name='pan_forgery_detection',
        patience=2, 
        augment=True 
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
