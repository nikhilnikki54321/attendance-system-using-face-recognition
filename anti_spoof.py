"""
anti_spoof.py - Anti-Spoofing via Blink Detection
===================================================
This module prevents fake attendance using:
- MediaPipe Face Mesh (468 facial landmarks)
- Eye Aspect Ratio (EAR) calculation
- Blink detection to confirm a real human is present

Why blink detection?
  A printed photo or screen image can fool a basic face recognizer.
  But it can't blink! We require at least 1–2 blinks before
  allowing attendance to be marked.

Eye Aspect Ratio (EAR):
  When eyes are open → EAR is ~0.25 or higher
  When eyes close (blink) → EAR drops below 0.20
  This drop and rise is how we detect a blink.
"""

import cv2
import mediapipe as mp
import numpy as np
from modules.utils import log


# MediaPipe Face Mesh setup
mp_face_mesh = mp.solutions.face_mesh

# ──────────────────────────────────────────────
# MediaPipe landmark indices for left and right eyes
# These are standard indices from the Face Mesh model
# ──────────────────────────────────────────────

# Left eye landmarks (6 points to compute EAR)
LEFT_EYE_INDICES = [362, 385, 387, 263, 373, 380]

# Right eye landmarks (6 points to compute EAR)
RIGHT_EYE_INDICES = [33, 160, 158, 133, 153, 144]

# EAR threshold: below this value = eyes closed (blink)
EAR_THRESHOLD = 0.22

# Minimum number of blinks required to verify liveness
REQUIRED_BLINKS = 2


def calculate_ear(landmarks, eye_indices, image_width, image_height):
    """
    Calculates the Eye Aspect Ratio (EAR) for one eye.

    EAR formula:
      EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)

    Where p1–p6 are 6 eye landmark points.
    When eye is open: EAR ≈ 0.25+
    When eye is closed (blink): EAR < 0.20

    Args:
        landmarks    : MediaPipe face mesh landmarks
        eye_indices  : List of 6 landmark index values for one eye
        image_width  : Width of the video frame (to convert normalized coords)
        image_height : Height of the video frame

    Returns:
        float: EAR value for this eye
    """
    # Extract the 6 eye landmark points (convert normalized → pixel coords)
    points = []
    for idx in eye_indices:
        lm = landmarks[idx]
        x = int(lm.x * image_width)
        y = int(lm.y * image_height)
        points.append((x, y))

    # p1 = points[0], p4 = points[3] (horizontal)
    # p2 = points[1], p6 = points[5] (vertical pair 1)
    # p3 = points[2], p5 = points[4] (vertical pair 2)

    def dist(a, b):
        return np.linalg.norm(np.array(a) - np.array(b))

    vertical1 = dist(points[1], points[5])
    vertical2 = dist(points[2], points[4])
    horizontal = dist(points[0], points[3])

    if horizontal == 0:
        return 0.0

    ear = (vertical1 + vertical2) / (2.0 * horizontal)
    return ear


def detect_blink(ear, blink_state):
    """
    Detects if a blink occurred based on EAR transitions.

    Logic:
    - If EAR < threshold AND eye was previously open → eyes just closed
    - If EAR >= threshold AND eye was previously closed → blink complete!

    Args:
        ear         (float): Current EAR value
        blink_state (dict) : Tracks {'eye_closed': bool, 'blink_count': int}

    Returns:
        dict: Updated blink_state
    """
    if ear < EAR_THRESHOLD:
        # Eyes are currently closed
        blink_state["eye_closed"] = True
    else:
        # Eyes are currently open
        if blink_state["eye_closed"]:
            # Eyes were closed and are now open → 1 blink completed
            blink_state["blink_count"] += 1
            blink_state["eye_closed"] = False
            log(f"Blink detected! Total blinks: {blink_state['blink_count']}")

    return blink_state


def verify_liveness(timeout_seconds=10):
    """
    Opens the webcam and waits for the user to blink at least REQUIRED_BLINKS times.
    This confirms the person is real (not a photo or screen).

    The webcam window will show:
    - Live video feed
    - Blink count
    - Instructions

    Args:
        timeout_seconds (int): Max seconds to wait for blinks (default: 10)

    Returns:
        bool: True if liveness verified (enough blinks), False otherwise
    """
    log("Starting liveness verification (blink detection)...")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        log("Webcam could not be opened for liveness check!", "ERROR")
        return False

    blink_state = {"eye_closed": False, "blink_count": 0}
    start_time = cv2.getTickCount()
    fps = cv2.getTickFrequency()
    liveness_confirmed = False

    # Initialize MediaPipe Face Mesh
    with mp_face_mesh.FaceMesh(
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    ) as face_mesh:

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Check timeout
            elapsed = (cv2.getTickCount() - start_time) / fps
            if elapsed > timeout_seconds:
                log("Liveness timeout — not enough blinks detected.", "WARNING")
                break

            h, w = frame.shape[:2]

            # Convert BGR to RGB for MediaPipe
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = face_mesh.process(rgb_frame)

            if result.multi_face_landmarks:
                face_landmarks = result.multi_face_landmarks[0].landmark

                # Calculate EAR for both eyes and average them
                left_ear = calculate_ear(face_landmarks, LEFT_EYE_INDICES, w, h)
                right_ear = calculate_ear(face_landmarks, RIGHT_EYE_INDICES, w, h)
                avg_ear = (left_ear + right_ear) / 2.0

                # Detect blink from average EAR
                blink_state = detect_blink(avg_ear, blink_state)

                # Check if enough blinks done
                if blink_state["blink_count"] >= REQUIRED_BLINKS:
                    liveness_confirmed = True
                    log("Liveness verified successfully!")
                    break

                # Display EAR and blink count on screen
                cv2.putText(frame, f"EAR: {avg_ear:.2f}", (20, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 200, 0), 2)
                cv2.putText(frame, f"Blinks: {blink_state['blink_count']}/{REQUIRED_BLINKS}",
                            (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
                cv2.putText(frame, "Please BLINK naturally", (20, 120),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)
            else:
                cv2.putText(frame, "No face detected", (20, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

            # Time remaining
            remaining = int(timeout_seconds - elapsed)
            cv2.putText(frame, f"Time left: {remaining}s", (20, h - 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

            cv2.imshow("Liveness Check - Blink Detection", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()
    return liveness_confirmed
