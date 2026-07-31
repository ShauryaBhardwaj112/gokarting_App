
from flask import Flask, jsonify, request
from flask_cors import CORS
import json, os, threading, time

app = Flask(__name__)
CORS(app)   # Allow GitHub Pages frontend to call this API

DATA_FILE = "data/lap_data.json"
STATUS    = {"running": False, "message": "idle", "frame": 0, "total_frames": 0}

os.makedirs("data", exist_ok=True)


# ─── Helpers ──────────────────────────────────────────────────────────
def read_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def write_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


# ─── Routes ───────────────────────────────────────────────────────────

@app.route("/api/laps", methods=["GET"])
def get_all_laps():
    """Return lap data for every kart."""
    data = read_data()
    return jsonify({"karts": data, "timestamp": time.time()})


@app.route("/api/laps/<int:tid>", methods=["GET"])
def get_kart_laps(tid):
    """Return lap data for a single kart ID."""
    data = read_data()
    kart = data.get(str(tid))
    if kart is None:
        return jsonify({"error": f"Kart #{tid} not found"}), 404
    return jsonify(kart)


@app.route("/api/status", methods=["GET"])
def get_status():
    """Is video processing currently running?"""
    return jsonify(STATUS)


@app.route("/api/reset", methods=["GET"])
def reset_data():
    """Clear all lap data (use before new race)."""
    write_data({})
    STATUS.update({"running": False, "message": "idle", "frame": 0})
    return jsonify({"message": "Data cleared"})


@app.route("/api/start", methods=["POST"])
def start_processing():
    """
    Start kal.py processing in a background thread.
    Body (JSON): { "video_path": "path/to/video.mp4" }
    For uploaded files, use /api/upload instead.
    """
    if STATUS["running"]:
        return jsonify({"error": "Already processing"}), 400

    body       = request.get_json() or {}
    video_path = body.get("video_path", "")

    if not os.path.exists(video_path):
        return jsonify({"error": f"File not found: {video_path}"}), 400

    thread = threading.Thread(target=_run_kal, args=(video_path,), daemon=True)
    thread.start()
    return jsonify({"message": "Processing started", "video": video_path})


@app.route("/api/upload", methods=["POST"])
def upload_and_process():
    """
    Upload a video file, then start processing.
    Frontend sends a multipart/form-data request.
    """
    if STATUS["running"]:
        return jsonify({"error": "Already processing"}), 400

    if "video" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    video_file = request.files["video"]
    save_path  = os.path.join("data", video_file.filename)
    video_file.save(save_path)

    thread = threading.Thread(target=_run_kal, args=(save_path,), daemon=True)
    thread.start()
    return jsonify({"message": "Upload successful, processing started", "file": save_path})


# ─── Background processing ────────────────────────────────────────────
def _run_kal(video_path: str):
    """
    Runs kal.py logic in a background thread.
    Writes results to DATA_FILE after every lap so the frontend
    can poll /api/laps and see live updates.
    """
    import cv2
    from ultralytics import YOLO

    # Import tracker components from kal.py
    from kal import (
        MultiKartTracker, crossed_gate,
        CONF_THRESHOLD, GATE_Y, GATE_DIRECTION,
        FRAME_W, FRAME_H, MIN_HIT_STREAK,
        CUSTOM_MODEL, FALLBACK_MODEL
    )

    STATUS.update({"running": True, "message": "Loading model...", "frame": 0})

    model_path = CUSTOM_MODEL if os.path.exists(CUSTOM_MODEL) else FALLBACK_MODEL
    model      = YOLO(model_path)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        STATUS.update({"running": False, "message": f"Cannot open video: {video_path}"})
        return

    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    STATUS.update({"message": "Processing...", "total_frames": total})

    tracker   = MultiKartTracker()
    frame_num = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame     = cv2.resize(frame, (FRAME_W, FRAME_H))
        frame_num += 1
        STATUS["frame"] = frame_num

        results    = model(frame, conf=CONF_THRESHOLD, verbose=False)
        detections = []
        for r in results:
            for box in r.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                detections.append({
                    "cx": (x1+x2)//2, "cy": (y1+y2)//2,
                    "box": [x1, y1, x2, y2],
                })

        tracks = tracker.update(detections, frame)

        # Gate crossing
        for tid, td in tracks.items():
            kf            = td["kalman"]
            saved_prev_cy = kf.prev_cy
            px, py        = kf.predict()

            if (td["cooldown"] == 0 and td["active"]
                    and td["hit_streak"] >= MIN_HIT_STREAK
                    and crossed_gate(saved_prev_cy, py, GATE_Y, GATE_DIRECTION)):
                tracker.count_lap(tid)
                _flush_to_json(tracker.tracks)   # write immediately after each lap

            kf.prev_cy = py
            if td["cooldown"] > 0:
                td["cooldown"] -= 1

    cap.release()
    _flush_to_json(tracker.tracks)
    STATUS.update({"running": False, "message": "Done", "frame": frame_num})
    print("[API] Processing complete.")


def _flush_to_json(tracks: dict):
    """Serialise current track state to DATA_FILE."""
    out = {}
    for tid, td in tracks.items():
        out[str(tid)] = {
            "kart_id"   : tid,
            "laps"      : td["laps"],
            "lap_times" : td["lap_times"],
            "best_lap"  : round(min(td["lap_times"]), 3) if td["lap_times"] else None,
            "avg_lap"   : round(sum(td["lap_times"]) / len(td["lap_times"]), 3)
                          if td["lap_times"] else None,
            "active"    : td["active"],
        }
    write_data(out)


# ─── Run ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True, port=5000)