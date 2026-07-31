import os
from ultralytics import YOLO

DATA_YAML      = r"C:\Users\shaur\MajorProject\MajorProject\Object_Detection\data.yaml"
BASE_MODEL     = r"C:\Users\shaur\MajorProject\MajorProject\yolov8n.pt"
OUTPUT_PROJECT = r"C:\Users\shaur\MajorProject\MajorProject\gokart_runs"

model = YOLO(BASE_MODEL)

results = model.train(
    data     = DATA_YAML,
    epochs   = 100,
    imgsz    = 640,
    patience = 20,
    batch    = 16,
    project  = OUTPUT_PROJECT,
    name     = "kart_detector",
    exist_ok = True,
)

best = os.path.join(OUTPUT_PROJECT, "kart_detector", "weights", "best.pt")
print("\n[DONE] Training complete!")
print("[best.pt saved at]", best)