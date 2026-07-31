# 🏎️ AI-Powered Real-Time Go-Kart Tracking & Lap Timing System

An end-to-end Computer Vision and Deep Learning framework designed for automated Go-Kart detection, multi-object tracking, gate-crossing detection, and real-time lap telemetry. Built with **YOLOv8**, **Kalman Filtering**, and a **Flask REST API**, this system transforms raw race footage into live analytics for racing dashboards.

---

## 📌 Features

- **Custom Dataset & Object Detection**: Fine-tuned **YOLOv8** model trained on a custom-annotated dataset extracted frame-by-frame from high-speed Go-Kart race footage.
- **Kart & Number ID Association**: Detects Go-Karts and maps unique tracking IDs for multi-vehicle telemetry.
- **Robust Multi-Object Tracking**: Integrates a **Kalman Filter** based tracker (`kal.py`) to smooth spatial coordinates, handle occlusions, and maintain track consistency across consecutive frames.
- **Virtual Gate & Lap Counting Logic**: Precise virtual gate crossing detection (`GATE_Y`, directional thresholding) with hit-streak validation and cooldown windows to prevent false double counts.
- **Real-Time Asynchronous Processing**: Background multi-threaded processing worker integrated into a Flask backend for non-blocking API interactions and live JSON telemetry updates (`data/lap_data.json`).
- **RESTful API Backend**: Full REST endpoints supporting video file uploads, live status polling, individual kart stats query, and telemetry reset.

---

## 🏗️ System Architecture

```
                       +-----------------------------------+
                       |    Raw Race Video / Stream        |
                       +-----------------------------------+
                                         |
                                         v
                       +-----------------------------------+
                       | Frame Preprocessing & Resizing   |
                       +-----------------------------------+
                                         |
                                         v
                       +-----------------------------------+
                       | YOLOv8 Custom Detector            |
                       | (Go-Kart / ID Bounding Boxes)     |
                       +-----------------------------------+
                                         |
                                         v
                       +-----------------------------------+
                       | Kalman Filter MultiKart Tracker   |
                       | (Trajectory Smoothing & State)    |
                       +-----------------------------------+
                                         |
                                         v
                       +-----------------------------------+
                       | Virtual Gate Crossing Check       |
                       | (Direction & Cooldown Logic)      |
                       +-----------------------------------+
                                         |
                                         v
                       +-----------------------------------+
                       | Flask API & Live JSON Telemetry  |
                       +-----------------------------------+
                                         |
                                         v
                       +-----------------------------------+
                       | Frontend Dashboard / Live UI      |
                       +-----------------------------------+
```

---

## 📁 Repository Structure

```
├── app.py                   # Flask REST API backend server with background worker
├── kal.py                   # Kalman Filter Multi-Kart Tracking core logic & gate checking
├── data/                    # Storage directory for uploaded videos & output json
│   └── lap_data.json        # Live serialized telemetry (lap counts, best time, avg time)
├── gokart_runs/             # Model training artifacts and weights directory
│   └── kart_detector/      # Trained YOLOv8 checkpoints (best.pt)
├── requirements.txt         # Project dependencies
└── README.md                # Project documentation
```

---

## 📊 Dataset & Model Training

1. **Frame Extraction**: Raw video feeds were processed into individual high-resolution image frames.
2. **Annotation & Labeling**: Custom manual annotation was performed to identify Go-Karts, Driver Helmets, and Kart ID labels.
3. **Model Architecture**: **YOLOv8 (You Only Look Once)** fine-tuned for real-time bounding box detection and class confidence thresholding.
4. **Metrics**: Trained over custom epochs optimizing box loss, class loss, and DFL loss with high mAP scores across variable lighting and high-velocity motion blur conditions.

---

## ⚙️ Installation & Setup

### Prerequisites

- Python 3.8+
- OpenCV (`opencv-python`)
- PyTorch & CUDA (recommended for GPU acceleration)
- Ultralytics YOLOv8 package

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/gokart-tracking-system.git
   cd gokart-tracking-system
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Linux/macOS:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## 🚀 Running the Application

1. **Start the Flask Server:**
   ```bash
   python app.py
   ```
   *The server runs locally at `http://127.0.0.1:5000` with CORS enabled for frontend integration.*

2. **Process a Video via API:**
   - Upload a race video via `POST /api/upload` or trigger a local file via `POST /api/start`.
   - Poll `GET /api/laps` or `GET /api/status` for real-time telemetry updates.

---

## 📡 API Reference

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/api/status` | `GET` | Returns processing status (`running`, `frame`, `total_frames`, `message`). |
| `/api/laps` | `GET` | Returns complete lap data and metrics for all active karts. |
| `/api/laps/<tid>` | `GET` | Returns detailed telemetry for a specific Kart ID (`tid`). |
| `/api/start` | `POST` | Starts processing a local video file (JSON payload: `{"video_path": "path/to/video.mp4"}`). |
| `/api/upload` | `POST` | Uploads a video file via `multipart/form-data` and begins tracking. |
| `/api/reset` | `GET` | Resets current race session and clears `lap_data.json`. |

---

## 📈 Telemetry Data Format (`lap_data.json`)

```json
{
  "1": {
    "kart_id": 1,
    "laps": 3,
    "lap_times": [14.231, 13.892, 13.950],
    "best_lap": 13.892,
    "avg_lap": 14.024,
    "active": true
  }
}
```

---

## 🛠️ Tech Stack

- **Deep Learning**: Ultralytics YOLOv8, PyTorch
- **Computer Vision**: OpenCV, Tracking Algorithms (Kalman Filter)
- **Backend**: Flask, Flask-CORS, Python Threading
- **Frontend Compatibility**: Dynamic polling ready for React, Vue, or GitHub Pages hosted dashboards

---

## 📝 License

This project is open-source and available under the [MIT License](LICENSE).
