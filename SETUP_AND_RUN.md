# SentinelAI: Complete Setup & Execution Guide

SentinelAI is a real-time violence and threat detection web application powered by **YOLOv12m** spatial object detection and **MoViNet-Stream** temporal video action analysis, featuring **Firebase Authentication**, **Live GPS Reverse-Geocoding**, and **Automated SMTP Threat Snapshot Alerts**.

---

## 1. Prerequisites & Environment Setup

### 1.1 Create and Activate a Python 3.10+ Virtual Environment
```bash
# Navigate to the project root
cd /Users/sagars/Documents/sentinel-ai

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate
```

### 1.2 Install Required Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 2. Configuration (`.env` and Firebase Service Account)

Ensure your `.env` file in the root directory contains your live credentials:

```ini
# Application Secret (used for cookie sessions)
SECRET_KEY=change-to-a-secure-random-32-char-string

# SQLite Database
DATABASE_URL=sentinel.db

# Firebase Authentication (Modular Web SDK)
FIREBASE_CREDENTIALS_PATH=firebase-service-account.json
FIREBASE_API_KEY=your-firebase-web-api-key
FIREBASE_AUTH_DOMAIN=your-project-id.firebaseapp.com
FIREBASE_PROJECT_ID=your-project-id

# SMTP Alerting (e.g. Gmail SMTP)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-sender-email@gmail.com
SMTP_PASS=your-16-char-google-app-password
ALERT_RECIPIENT=security-team@example.com
```

### 2.1 Add Firebase Service Account JSON
Place your Firebase Admin service account key JSON file in the project root named:
`firebase-service-account.json`

*(This file is pre-configured in `.gitignore` so your credentials are never accidentally committed.)*

---

## 3. MoViNet AI Model Checkpoint (Optional Fine-Tuning)

- By default, SentinelAI automatically falls back to `kfkas/movinet-a0-stream-pytorch` from HuggingFace Hub with a console notification so the entire system runs out-of-the-box immediately.
- To fine-tune MoViNet on your custom RLVS or RWF-2000 violence datasets:
  1. Populate video clips into:
     - `dataset/train/Violence/` and `dataset/train/NonViolence/`
     - `dataset/val/Violence/` and `dataset/val/NonViolence/`
  2. Run the fine-tuning pipeline:
     ```bash
     python train_movinet.py --epochs 10 --batch-size 4 --lr 3e-4
     ```
  3. The best checkpoint will automatically save to `./movinet_violence_model` and be prioritized on startup.

---

## 4. Initialize Database & Launch Server

### 4.1 Initialize Database Schema & Seed Default Admin
```bash
python database.py
```
*Expected output:* Confirms creation of `users` and `incidents` tables and seeds `admin@sentinel.ai`.

### 4.2 Start the SentinelAI Server
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

---

## 5. End-to-End Operational Workflow

1. **Cybersecurity Landing Page:**
   - Visit `http://localhost:8000`.
   - Click **"Launch Security Console →"** to access the operator portal.
2. **Firebase Authentication:**
   - Sign in using **Google Sign-In** or **Email/Password** (or switch to **Create Account** to register a new operator profile).
   - Upon authentication, Firebase issues an ID Token, which is verified by FastAPI and stored in a secure cookie session, automatically routing you to `/dashboard`.
3. **Live Camera Telemetry:**
   - Allow browser Geolocation permissions to enable live GPS telemetry and reverse-geocoding.
   - Click **"Start Camera"** on the dashboard. Bounding boxes (yellow for persons, magenta for weapons) and top threat banners will render in real time.
4. **Automated Threat Dispatch:**
   - When a weapon or aggressive physical violence is detected, SentinelAI logs the incident into SQLite, saves a snapshot to `static/snapshots/`, and dispatches an emergency SMTP email alert with the snapshot and Google Maps link.
5. **Video Forensics & Audit Reports:**
   - Switch to the **Video Forensics** tab to upload and scan `.mp4`, `.avi`, or `.mkv` surveillance clips.
   - The **Live Incident Audit Registry** auto-polls every 5 seconds. Click **"PDF"** next to any incident to download an official security incident report.
