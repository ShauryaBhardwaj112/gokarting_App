import cv2
import numpy as np
import time
import datetime
import os
from ultralytics import YOLO
 
try:
    from scipy.optimize import linear_sum_assignment
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False
    print("[WARN] scipy not found — falling back to greedy matching. "
          "Run: pip install scipy  for best accuracy.")
 
# ─────────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────────
VIDEO_PATH      = r"C:\Users\shaur\MajorProject\MajorProject\Gokart1.mp4"
CUSTOM_MODEL    = "best.pt"
FALLBACK_MODEL  = "yolov8n.pt"
CONF_THRESHOLD  = 0.40
 
GATE_Y          = 510
GATE_DIRECTION  = "top_to_bottom"
GATE_COOLDOWN   = 45           # frames of cooldown after a lap is counted
 
MAX_KARTS       = 5
IOU_THRESHOLD   = 0.15         # minimum IoU to consider a match
APPEAR_THRESHOLD= 0.60         # minimum appearance similarity to match
APPEAR_WEIGHT   = 0.40         # blend weight (0 = pure IoU, 1 = pure appearance)
APPEAR_EMA      = 0.80         # EMA factor for appearance update (higher = more stable)
 
MAX_LOST_FRAMES = 60           # frames before a lost track is deleted
MIN_HIT_STREAK  = 2            # consecutive detections before a track is "confirmed"
 
FRAME_W, FRAME_H = 1080, 720
# ─────────────────────────────────────────────
 
KART_COLOURS = [
    (0,   255,   0),    # K1 — green
    (0,   165, 255),    # K2 — orange
    (255,   0, 255),    # K3 — magenta
    (0,   255, 255),    # K4 — cyan
    (255, 255,   0),    # K5 — yellow
]
 
 
# ─────────────────────────────────────────────
#  APPEARANCE FINGERPRINT
# ─────────────────────────────────────────────
def get_appearance(frame, box):
    """
    HSV histogram over the top-40% (helmet zone) of the bounding box.
    Returns a unit-normalised 1-D feature vector, or None if the crop is empty.
    """
    x1, y1, x2, y2 = box
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(frame.shape[1] - 1, x2), min(frame.shape[0] - 1, y2)
    if x2 <= x1 or y2 <= y1:
        return None
    roi    = frame[y1:y2, x1:x2]
    helmet = roi[:max(1, int(roi.shape[0] * 0.4)), :]
    hsv    = cv2.cvtColor(helmet, cv2.COLOR_BGR2HSV)
    h_hist = cv2.calcHist([hsv], [0], None, [16], [0, 180]).flatten()
    s_hist = cv2.calcHist([hsv], [1], None, [8],  [0, 256]).flatten()
    feat   = np.concatenate([h_hist, s_hist])
    norm   = np.linalg.norm(feat)
    return feat / norm if norm > 0 else feat
 
 
def appearance_sim(a, b):
    """Cosine similarity ∈ [0, 1].  Returns 0 if either descriptor is None."""
    if a is None or b is None:
        return 0.0
    return float(np.clip(np.dot(a, b), 0.0, 1.0))
 
 
# ─────────────────────────────────────────────
#  KALMAN TRACKER  (constant-velocity model)
# ─────────────────────────────────────────────
class KalmanTracker:
    def __init__(self, cx, cy):
        self.kf = cv2.KalmanFilter(4, 2)
        self.kf.measurementMatrix   = np.array([[1, 0, 0, 0],
                                                 [0, 1, 0, 0]], np.float32)
        self.kf.transitionMatrix    = np.array([[1, 0, 1, 0],
                                                 [0, 1, 0, 1],
                                                 [0, 0, 1, 0],
                                                 [0, 0, 0, 1]], np.float32)
        self.kf.processNoiseCov     = np.eye(4, dtype=np.float32) * 0.05
        self.kf.measurementNoiseCov = np.eye(2, dtype=np.float32) * 1.0
        self.kf.errorCovPost        = np.eye(4, dtype=np.float32) * 1.0
        self.kf.statePost = np.array([[cx], [cy], [0.], [0.]], dtype=np.float32)
 
        # prev_cy: the cy used for gate-crossing comparison.
        # Updated only when we receive an actual measurement (not during predict).
        self.prev_cy = cy
 
    def predict(self):
        """Return (px, py) predicted position WITHOUT updating prev_cy."""
        p = self.kf.predict()
        return int(p[0, 0]), int(p[1, 0])
 
    def update(self, cx, cy):
        """
        Correct the filter with a real measurement.
        prev_cy is captured BEFORE correction so gate logic sees
        where the kart physically was last frame.
        """
        # prev_cy stays as-is; only update AFTER gate check (done in main loop)
        self.kf.correct(np.array([[np.float32(cx)], [np.float32(cy)]]))
 
 
# ─────────────────────────────────────────────
#  IoU helper
# ─────────────────────────────────────────────
def iou(a, b):
    xA, yA = max(a[0], b[0]), max(a[1], b[1])
    xB, yB = min(a[2], b[2]), min(a[3], b[3])
    inter  = max(0, xB - xA) * max(0, yB - yA)
    union  = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter
    return inter / union if union > 0 else 0.0
 
 
# ─────────────────────────────────────────────
#  MULTI-KART TRACKER
# ─────────────────────────────────────────────
class MultiKartTracker:
    def __init__(self):
        self.tracks  = {}   # tid -> dict
        self.next_id = 1
 
    # ------------------------------------------------------------------
    #  Assignment  (Hungarian if scipy available, greedy fallback)
    # ------------------------------------------------------------------
    def _build_cost_matrix(self, track_ids, detections):
        """
        Returns an (N_tracks × M_dets) cost matrix where lower = better match.
        Cost = 1 - combined_score so we can use a min-cost solver.
        """
        n, m = len(track_ids), len(detections)
        C = np.ones((n, m), dtype=np.float64)  # default: worst possible cost
        for i, tid in enumerate(track_ids):
            td = self.tracks[tid]
            for j, det in enumerate(detections):
                iou_s    = iou(td["box"], det["box"])
                appear_s = appearance_sim(td["appearance"], det["appearance"])
                combined = (1 - APPEAR_WEIGHT) * iou_s + APPEAR_WEIGHT * appear_s
                # Hard gate: require at least some spatial overlap OR strong appearance
                if iou_s >= IOU_THRESHOLD or appear_s >= APPEAR_THRESHOLD:
                    C[i, j] = 1.0 - combined
        return C
 
    def _assign_hungarian(self, track_ids, detections):
        """Returns {tid: det_index} matched pairs using Hungarian algorithm."""
        if not track_ids or not detections:
            return {}
        C = self._build_cost_matrix(track_ids, detections)
        row_ind, col_ind = linear_sum_assignment(C)
        matched = {}
        for r, c in zip(row_ind, col_ind):
            if C[r, c] < 1.0:   # cost < 1.0 means the hard gate passed
                matched[track_ids[r]] = c
        return matched
 
    def _assign_greedy(self, track_ids, detections):
        """Greedy fallback when scipy is unavailable."""
        unmatched = list(range(len(detections)))
        matched   = {}
        for tid in track_ids:
            best_s, best_d = -1.0, -1
            td = self.tracks[tid]
            for di in unmatched:
                det      = detections[di]
                iou_s    = iou(td["box"], det["box"])
                appear_s = appearance_sim(td["appearance"], det["appearance"])
                combined = (1 - APPEAR_WEIGHT) * iou_s + APPEAR_WEIGHT * appear_s
                if combined > best_s:
                    best_s, best_d = combined, di
            if best_d >= 0:
                iou_ok    = iou(self.tracks[tid]["box"], detections[best_d]["box"]) >= IOU_THRESHOLD
                appear_ok = appearance_sim(self.tracks[tid]["appearance"],
                                           detections[best_d]["appearance"]) >= APPEAR_THRESHOLD
                if iou_ok or appear_ok:
                    matched[tid]    = best_d
                    unmatched.remove(best_d)
        return matched
 
    # ------------------------------------------------------------------
    #  Public update
    # ------------------------------------------------------------------
    def update(self, detections, frame):
        # Pre-compute appearance for each detection once
        for det in detections:
            det["appearance"] = get_appearance(frame, det["box"])
 
        track_ids = list(self.tracks.keys())
 
        # ── Match existing tracks to detections ──
        if HAS_SCIPY:
            matched = self._assign_hungarian(track_ids, detections)
        else:
            matched = self._assign_greedy(track_ids, detections)
 
        unmatched_dets = [j for j in range(len(detections))
                          if j not in matched.values()]
 
        # ── Update matched tracks ──
        for tid, di in matched.items():
            det = detections[di]
            td  = self.tracks[tid]
            td["kalman"].update(det["cx"], det["cy"])
            td["box"]        = det["box"]
            # EMA appearance update: blends new observation gradually
            # → prevents colour drift when karts are side-by-side
            if td["appearance"] is not None and det["appearance"] is not None:
                blended = APPEAR_EMA * td["appearance"] + (1 - APPEAR_EMA) * det["appearance"]
                norm    = np.linalg.norm(blended)
                td["appearance"] = blended / norm if norm > 0 else blended
            else:
                td["appearance"] = det["appearance"]
            td["lost"]       = 0
            td["hit_streak"] += 1
            td["active"]     = True
 
        # ── Mark unmatched tracks as lost ──
        for tid in track_ids:
            if tid not in matched:
                self.tracks[tid]["lost"]       += 1
                self.tracks[tid]["hit_streak"]  = 0
                self.tracks[tid]["active"]      = False
 
        # ── Spawn new tracks for unmatched detections ──
        for di in unmatched_dets:
            if len(self.tracks) >= MAX_KARTS:
                break   # hard cap — no silent drops or index bugs
            det = detections[di]
            tid = self.next_id
            self.next_id += 1
            self.tracks[tid] = {
                "kalman"    : KalmanTracker(det["cx"], det["cy"]),
                "box"       : det["box"],
                "appearance": det["appearance"],
                "lost"      : 0,
                "hit_streak": 1,        # must reach MIN_HIT_STREAK to be "confirmed"
                "laps"      : 0,
                "cooldown"  : 0,
                "lap_start" : time.time(),
                "lap_times" : [],
                "active"    : True,
            }
 
        # ── Prune dead tracks ──
        self.tracks = {tid: td for tid, td in self.tracks.items()
                       if td["lost"] <= MAX_LOST_FRAMES}
 
        return self.tracks
 
    # ------------------------------------------------------------------
    def count_lap(self, tid):
        td  = self.tracks[tid]
        now = time.time()
        dur = now - td["lap_start"]
        td["laps"]     += 1
        td["lap_times"].append(round(dur, 3))
        td["lap_start"] = now
        td["cooldown"]  = GATE_COOLDOWN
        ts = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{ts}] Kart #{tid}  →  LAP {td['laps']}  ({dur:.2f}s)")
 
 
# ─────────────────────────────────────────────
#  GATE CROSSING
# ─────────────────────────────────────────────
def crossed_gate(prev_cy, curr_cy, gate_y, direction):
    if direction == "top_to_bottom": return prev_cy < gate_y <= curr_cy
    if direction == "bottom_to_top": return prev_cy > gate_y >= curr_cy
    return (prev_cy < gate_y <= curr_cy) or (prev_cy > gate_y >= curr_cy)
 
 
# ─────────────────────────────────────────────
#  HUD
# ─────────────────────────────────────────────
def draw_hud(frame, tracks):
    # Only show confirmed tracks (hit_streak >= MIN_HIT_STREAK)
    confirmed = {tid: td for tid, td in tracks.items()
                 if td["hit_streak"] >= MIN_HIT_STREAK or td["laps"] > 0}
    if not confirmed:
        return
 
    x0, y0  = frame.shape[1] - 310, 10
    row_h   = 32
    panel_h = 48 + len(confirmed) * row_h
 
    overlay = frame.copy()
    cv2.rectangle(overlay, (x0-10, y0-10), (x0+300, y0+panel_h), (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)
    cv2.rectangle(frame, (x0-10, y0-10), (x0+300, y0+panel_h), (180, 180, 180), 1)
 
    for col_x, label in [(x0, "Kart"), (x0+75, "Laps"), (x0+150, "Last Lap"), (x0+240, "Status")]:
        cv2.putText(frame, label, (col_x, y0+20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.52, (200, 200, 200), 1)
 
    for i, (tid, td) in enumerate(sorted(confirmed.items())):
        col = KART_COLOURS[(tid - 1) % len(KART_COLOURS)]
        ry  = y0 + 48 + i * row_h
        last_lap   = f"{td['lap_times'][-1]:.2f}s" if td["lap_times"] else "—"
        status     = "ON"   if td["active"] else "LOST"
        status_col = (0, 255, 0) if td["active"] else (0, 100, 255)
 
        cv2.putText(frame, f"#{tid}",       (x0,      ry), cv2.FONT_HERSHEY_SIMPLEX, 0.65, col,           2)
        cv2.putText(frame, str(td["laps"]), (x0+75,   ry), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255,255,255), 2)
        cv2.putText(frame, last_lap,        (x0+150,  ry), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (200,200,200), 1)
        cv2.putText(frame, status,          (x0+240,  ry), cv2.FONT_HERSHEY_SIMPLEX, 0.52, status_col,    1)
 
 
# ─────────────────────────────────────────────
#  MAIN LOOP
# ─────────────────────────────────────────────
def main():
    if os.path.exists(CUSTOM_MODEL):
        model = YOLO(CUSTOM_MODEL)
        print(f"[INFO] Model: {CUSTOM_MODEL}")
    else:
        model = YOLO(FALLBACK_MODEL)
        print(f"[WARN] best.pt not found — using {FALLBACK_MODEL}")
 
    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        raise FileNotFoundError(f"Cannot open: {VIDEO_PATH}")
 
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    print(f"[INFO] FPS={fps:.1f} | GATE_Y={GATE_Y} | Direction={GATE_DIRECTION} "
          f"| Assignment={'Hungarian' if HAS_SCIPY else 'Greedy'}")
 
    tracker = MultiKartTracker()
 
    while True:
        ret, frame = cap.read()
        if not ret:
            break
 
        frame = cv2.resize(frame, (FRAME_W, FRAME_H))
 
        # ── Detection ────────────────────────────────────────────────
        results    = model(frame, conf=CONF_THRESHOLD, verbose=False)
        detections = []
        for r in results:
            for box in r.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                detections.append({
                    "cx" : (x1 + x2) // 2,
                    "cy" : (y1 + y2) // 2,
                    "box": [x1, y1, x2, y2],
                })
 
        # ── Tracking ─────────────────────────────────────────────────
        tracks = tracker.update(detections, frame)
 
        # ── Gate + draw per kart ─────────────────────────────────────
        for tid, td in tracks.items():
            kf = td["kalman"]
 
            # Save prev_cy BEFORE predict() so gate logic uses the last
            # real measured position, not the Kalman-extrapolated one.
            saved_prev_cy = kf.prev_cy
            px, py = kf.predict()
 
            # Gate crossing: only for confirmed, active, cooled-down tracks
            if (td["cooldown"] == 0
                    and td["active"]
                    and td["hit_streak"] >= MIN_HIT_STREAK
                    and crossed_gate(saved_prev_cy, py, GATE_Y, GATE_DIRECTION)):
                tracker.count_lap(tid)
 
            # Update prev_cy to the current predicted position for next frame
            kf.prev_cy = py
 
            if td["cooldown"] > 0:
                td["cooldown"] -= 1
 
            # Draw only confirmed, active tracks
            if td["active"] and td["hit_streak"] >= MIN_HIT_STREAK:
                col = KART_COLOURS[(tid - 1) % len(KART_COLOURS)]
                bx  = td["box"]
                cv2.rectangle(frame, (bx[0], bx[1]), (bx[2], bx[3]), col, 2)
                label = f"K{tid} | Lap {td['laps']}"
                lw    = len(label) * 11
                cv2.rectangle(frame, (bx[0], bx[1]-24), (bx[0]+lw, bx[1]), col, -1)
                cv2.putText(frame, label, (bx[0]+2, bx[1]-6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1)
                cv2.circle(frame, (px, py), 5, (0, 0, 255), -1)
 
        # ── Gate line ────────────────────────────────────────────────
        cv2.line(frame, (0, GATE_Y), (FRAME_W, GATE_Y), (0, 0, 255), 3)
        cv2.rectangle(frame, (0, GATE_Y-12), (160, GATE_Y-1), (0, 0, 200), -1)
        
        cv2.putText(frame, "START/STOP LINE", (5, GATE_Y-2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
 
        # ── HUD ──────────────────────────────────────────────────────
        draw_hud(frame, tracks)
 
        cv2.imshow("Go-Kart Lap Counter v3", frame)
        if cv2.waitKey(1) & 0xFF == 27:
            break
 
    cap.release()
    cv2.destroyAllWindows()
 
    print("\n[DONE] ── Final Lap Summary ─────────────")
    for tid, td in sorted(tracker.tracks.items()):
        if td["lap_times"]:
            best = min(td["lap_times"])
            avg  = sum(td["lap_times"]) / len(td["lap_times"])
            print(f"  Kart #{tid}: {td['laps']} lap(s) | Best={best:.2f}s | Avg={avg:.2f}s")
        else:
            print(f"  Kart #{tid}: {td['laps']} lap(s)")
 
 
if __name__ == "__main__":
    main()
 