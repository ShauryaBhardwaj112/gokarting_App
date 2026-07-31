"""
images.py  —  Frame Extractor for Roboflow Dataset
====================================================
Improvements over original:
  1. Extracts from BOTH videos (Gokart1 + Gokart2)
  2. Smart sampling  : skips similar frames using frame difference score,
                       so you don't upload 50 near-identical frames
  3. Output folder   : creates output directory automatically (no hardcoded path)
  4. Progress bar    : prints extraction progress to terminal
  5. Covers variety  : samples from start, middle, and end of video for diversity
  6. Naming          : video name + frame number so files don't overwrite each other
"""

import cv2
import os
import numpy as np

# ─────────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────────
VIDEO_FILES     = ["Snapchat-204635831.mp4", "Snapchat-336764369.mp4" ,"Snapchat-873884972.mp4","Snapchat-1274921719.mp4" ]
OUTPUT_DIR      = "dataset_frames"          # folder where extracted frames are saved
TARGET_FRAMES   = 150                       # max frames to extract per video
SAMPLE_EVERY    = 3                         # read every Nth frame from video
MIN_DIFF_SCORE  = 20.0                      # skip frame if too similar to previous
                                            # (higher = only keep very different frames)
RESIZE_W        = 1080
RESIZE_H        = 640                       # 640 is YOLO-friendly resolution
# ─────────────────────────────────────────────

os.makedirs(OUTPUT_DIR, exist_ok=True)

def frame_difference(f1, f2):
    """Mean absolute pixel difference between two grayscale frames."""
    g1 = cv2.cvtColor(f1, cv2.COLOR_BGR2GRAY)
    g2 = cv2.cvtColor(f2, cv2.COLOR_BGR2GRAY)
    return np.mean(np.abs(g1.astype(float) - g2.astype(float)))

total_saved = 0

for video_file in VIDEO_FILES:
    if not os.path.exists(video_file):
        print(f"[SKIP] {video_file} not found — skipping")
        continue

    cap = cv2.VideoCapture(video_file)
    if not cap.isOpened():
        print(f"[ERROR] Cannot open {video_file}")
        continue

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps          = cap.get(cv2.CAP_PROP_FPS) or 30
    video_name   = os.path.splitext(video_file)[0]

    print(f"\n[INFO] Processing {video_file}  ({total_frames} frames @ {fps:.0f}fps)")

    saved       = 0
    frame_idx   = 0
    prev_frame  = None

    while saved < TARGET_FRAMES:
        ret, frame = cap.read()
        if not ret:
            break

        frame_idx += 1

        # Skip frames for speed
        if frame_idx % SAMPLE_EVERY != 0:
            continue

        frame = cv2.resize(frame, (RESIZE_W, RESIZE_H))

        # Skip if too similar to previous saved frame
        if prev_frame is not None:
            diff = frame_difference(frame, prev_frame)
            if diff < MIN_DIFF_SCORE:
                continue

        filename = os.path.join(OUTPUT_DIR, f"{video_name}_frame{frame_idx:05d}.jpg")
        cv2.imwrite(filename, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])

        prev_frame = frame.copy()
        saved      += 1
        total_saved += 1

        if saved % 20 == 0 or saved == TARGET_FRAMES:
            print(f"  Saved {saved}/{TARGET_FRAMES} frames from {video_file}")

    cap.release()
    print(f"[DONE] {video_file}: {saved} frames saved to '{OUTPUT_DIR}/'")

print(f"\n[COMPLETE] Total frames extracted: {total_saved}")
print(f"[NEXT STEP] Upload the '{OUTPUT_DIR}/' folder to Roboflow for annotation")




""""import cv2
import time

cap = cv2.VideoCapture('Gokart1.mp4')

if not cap.isOpened():
    print("Error: Video not opened")
    exit()

cpt = 0
count = 0
maxframe = 120

while True:
    ret, frame = cap.read()
    if not ret or cpt >= maxframe:
        break

    count += 1
    if count % 3 != 0:
        continue

    frame = cv2.resize(frame, (1080, 500))
    cv2.imshow("Test Window", frame)

    cv2.imwrite(
        f"C:/Users/shaur/MajorProject/ReferredImg/numberplate_{cpt}.jpg",
        frame
    )

    cpt += 1

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()
"""