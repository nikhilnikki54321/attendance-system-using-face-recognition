# 🎓 Intelligent Real-Time Attendance Monitoring System
### Using Face Recognition + Anti-Spoofing (Blink Detection)

---

## 📌 What This System Does

- Registers students using webcam images
- Generates face embeddings using **DeepFace + FaceNet**
- Recognizes students in real time via webcam
- Verifies liveness using **blink detection** (prevents photo spoofing)
- Marks attendance in **SQLite database** (one per student per day)
- Shows analytics dashboard with Flask web interface
- Exports attendance to **CSV**

---

## 🗂️ Project Folder Structure

```
attendance-system/
├── app.py                     ← Flask web app (main entry point)
├── requirements.txt           ← Python dependencies
├── README.md                  ← This file
│
├── dataset/                   ← Captured webcam images per student
│   └── 101_Ramu/              ← Example: student ID + name
│
├── embeddings/                ← .npy face embedding files
│   └── 101_0.npy
│
├── database/
│   └── attendance.db          ← SQLite database (auto-created)
│
├── attendance_logs/           ← Exported CSV files
│   └── attendance_2024_01_15.csv
│
├── templates/                 ← HTML pages
│   ├── index.html
│   ├── register.html
│   ├── attendance.html
│   └── dashboard.html
│
└── modules/                   ← Python logic modules
    ├── database.py            ← DB connection, CRUD operations
    ├── register.py            ← Student registration + image capture
    ├── embedding_manager.py   ← FaceNet embedding generation/storage
    ├── recognize.py           ← Real-time face recognition
    ├── anti_spoof.py          ← Blink detection (liveness check)
    ├── attendance.py          ← Mark/retrieve/export attendance
    └── utils.py               ← Helper functions
```

---

## 💻 System Requirements

| Requirement | Details |
|---|---|
| **OS** | Windows 10/11, Ubuntu 20.04+, macOS 12+ |
| **Python** | 3.9, 3.10, or 3.11 (recommended: 3.10) |
| **RAM** | Minimum 4 GB (8 GB recommended) |
| **Webcam** | Required (built-in or USB) |
| **Internet** | Needed first time (to download FaceNet model ~90 MB) |

---

## ⚙️ Step-by-Step Setup Instructions

### STEP 1 — Install Python

Make sure Python 3.10 is installed.

Check your version:
```bash
python --version
```

Download Python from: https://www.python.org/downloads/

> ✅ During installation on Windows, check **"Add Python to PATH"**

---

### STEP 2 — Download / Clone the Project

If you downloaded a ZIP:
- Extract it to a folder, e.g. `C:\Projects\attendance-system`

If using Git:
```bash
git clone <your-repo-url>
cd attendance-system
```

---

### STEP 3 — Create a Virtual Environment

A virtual environment keeps all packages isolated from your system Python.

**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**On Mac/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

> ✅ After activation you will see `(venv)` at the start of your terminal line.

---

### STEP 4 — Install All Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- Flask (web framework)
- OpenCV (webcam + image processing)
- DeepFace + FaceNet (face recognition)
- MediaPipe (blink detection)
- Pandas, NumPy (data handling)

> ⚠️ This may take **5–10 minutes** depending on your internet speed.
> The FaceNet model (~90 MB) downloads automatically the first time you run the app.

---

### STEP 5 — Run the Application

```bash
python app.py
```

You will see output like:
```
==================================================
  Attendance System Starting...
  Open your browser: http://127.0.0.1:5000
==================================================
```

Open your browser and go to: **http://127.0.0.1:5000**

---

## 🚀 How to Use the System

### 1. Register a Student

1. Click **"Register Student"** on the home page
2. Fill in: Student ID, Full Name, Department
3. Click **"Start Registration"**
4. A **webcam window** will open
5. Look at the camera — it captures **15 images** automatically
6. **Move your face**: straight → left → right → expressions
7. Window closes automatically after 15 captures
8. System generates face embeddings and saves them

---

### 2. Take Attendance

1. Click **"Take Attendance"** on the home page
2. A **webcam window** opens for face recognition
3. Look at the camera — system will try to recognize you
4. Once recognized, a **second window** opens for blink detection
5. **Blink 2 times** naturally
6. Attendance is marked automatically
7. If already marked today → shows "Already Marked" message

---

### 3. View Attendance

1. Click **"View Attendance"**
2. See today's records by default
3. Use the **date filter** to view other dates
4. Click **"Export CSV"** to download the records

---

### 4. Dashboard

1. Click **"Dashboard"**
2. See total students, today's count, attendance percentage
3. View per-student report with attendance %
4. Search by name, ID, or department

---

## 🔧 Troubleshooting

### ❌ "Webcam could not be opened"
- Make sure no other application is using the camera
- Try changing `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)` in:
  - `modules/register.py` (line with `cap = cv2.VideoCapture(0)`)
  - `modules/recognize.py`
  - `modules/anti_spoof.py`

### ❌ "No module named 'cv2'"
```bash
pip install opencv-python
```

### ❌ DeepFace model download fails
- Check your internet connection
- The FaceNet model downloads automatically on first use to `~/.deepface/weights/`

### ❌ "Face not detected" during registration
- Ensure good lighting
- Make sure your face is clearly visible (not too close or far)
- Remove glasses if possible for initial registration

### ❌ Flask app not opening in browser
- Make sure the terminal shows "Running on http://127.0.0.1:5000"
- Try http://localhost:5000 instead
- Check if port 5000 is blocked by firewall

### ❌ Recognition accuracy is low
- Re-register the student with better lighting
- Increase `num_images` in `register.py` from 15 to 25
- Lower the `SIMILARITY_THRESHOLD` in `recognize.py` from 0.65 to 0.60

---

## 📁 Key Files to Know

| File | What it does |
|---|---|
| `app.py` | Main Flask server — run this to start |
| `modules/register.py` | Opens webcam, captures images, saves to DB |
| `modules/embedding_manager.py` | Converts images → FaceNet vectors (.npy files) |
| `modules/recognize.py` | Compares live face with stored vectors |
| `modules/anti_spoof.py` | Detects blinks using MediaPipe |
| `modules/attendance.py` | Marks attendance, prevents duplicates |
| `modules/database.py` | All SQLite database operations |
| `modules/utils.py` | Helper functions (similarity, paths, dates) |

---

## 🎛️ Configuration / Tuning

Open the relevant file to adjust these values:

| Setting | File | Variable | Default |
|---|---|---|---|
| Images to capture | `register.py` | `num_images` | 15 |
| Recognition threshold | `recognize.py` | `SIMILARITY_THRESHOLD` | 0.65 |
| Blinks required | `anti_spoof.py` | `REQUIRED_BLINKS` | 2 |
| EAR blink threshold | `anti_spoof.py` | `EAR_THRESHOLD` | 0.22 |
| Recognition timeout | `recognize.py` | `duration_seconds` | 30 |
| Liveness timeout | `anti_spoof.py` | `timeout_seconds` | 10 |

---

## 📦 Dependencies Summary

```
flask==3.0.0           ← Web framework
opencv-python==4.9.0   ← Webcam + image processing
deepface==0.0.93       ← Face recognition framework
mediapipe==0.10.11     ← Face mesh + blink detection
numpy==1.26.4          ← Numerical arrays
pandas==2.2.1          ← CSV export
scipy==1.12.0          ← Used internally by DeepFace
Pillow==10.2.0         ← Image handling
tf-keras==2.16.0       ← Required by DeepFace
```

---

## ✅ Quick Reference Commands

```bash
# Activate virtual environment (always do this first)
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the application
python app.py

# Open in browser
http://127.0.0.1:5000
```
