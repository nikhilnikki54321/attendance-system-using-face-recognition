"""
recognize.py - Real-Time Face Recognition Module
=================================================
This module handles face recognition using stored embeddings.

Workflow:
1. Open webcam
2. Detect a face in each frame
3. Generate an embedding for the detected face
4. Compare with all stored embeddings using cosine similarity
5. Find the best match above a similarity threshold
6. Return the matched student's info (or "Unknown")

We do NOT compare raw images — only embeddings (vectors).
This makes the system fast and accurate.
"""

import cv2
import numpy as np
from deepface import DeepFace
from modules.embedding_manager import load_all_embeddings
from modules.utils import cosine_similarity, log


# Similarity threshold: if similarity >= this value → match found
# You can tune this: higher = stricter (fewer false positives)
SIMILARITY_THRESHOLD = 0.65


def generate_live_embedding(face_image):
    """
    Generates an embedding for a face image captured from the webcam.

    Args:
        face_image (np.array): A cropped face image (BGR format from OpenCV)

    Returns:
        np.array or None: Embedding vector, or None if face not detected
    """
    try:
        result = DeepFace.represent(
            img_path=face_image,
            model_name="Facenet",
            enforce_detection=False  # Don't raise error — return None instead
        )
        if result:
            return np.array(result[0]["embedding"])
        return None
    except Exception as e:
        log(f"Embedding generation failed: {e}", "WARNING")
        return None


def compare_embeddings(live_embedding, stored_embeddings):
    """
    Compares a live embedding against a list of stored embeddings
    and returns the highest similarity score found.

    Args:
        live_embedding    (np.array): Embedding from webcam
        stored_embeddings (list)    : List of np.arrays from database

    Returns:
        float: The best (highest) similarity score (0 to 1)
    """
    best_score = 0.0
    for stored in stored_embeddings:
        score = cosine_similarity(live_embedding, stored)
        if score > best_score:
            best_score = score
    return best_score


def find_best_match(live_embedding, all_embeddings_data):
    """
    Searches through all students' embeddings and finds the
    best matching student for the given live face embedding.

    Args:
        live_embedding      (np.array): Embedding from the live face
        all_embeddings_data (dict)    : {student_id: {name, department, embeddings}}

    Returns:
        dict or None:
            If match found:
                {'student_id': ..., 'name': ..., 'department': ..., 'score': ...}
            If no match:
                None
    """
    best_student = None
    best_score = 0.0

    for student_id, data in all_embeddings_data.items():
        score = compare_embeddings(live_embedding, data["embeddings"])

        if score > best_score:
            best_score = score
            best_student = {
                "student_id": student_id,
                "name": data["name"],
                "department": data["department"],
                "score": round(score, 4)
            }

    # Only return a match if score is above the threshold
    if best_student and best_score >= SIMILARITY_THRESHOLD:
        return best_student

    return None


def recognize_face(frame, all_embeddings_data):
    """
    Full pipeline: detect face in frame → generate embedding → find match.

    Args:
        frame               (np.array): A single webcam frame (BGR)
        all_embeddings_data (dict)    : Pre-loaded embeddings data

    Returns:
        dict:
            {
                'recognized': True/False,
                'student_id': ...,
                'name': ...,
                'department': ...,
                'score': ...,
                'face_coords': (x, y, w, h)  ← for drawing rectangle
            }
    """
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1,
                                          minNeighbors=5, minSize=(80, 80))

    if len(faces) == 0:
        return {"recognized": False, "name": "No Face", "face_coords": None}

    # Take the largest detected face (most likely the main subject)
    faces = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)
    x, y, w, h = faces[0]

    # Crop the face region
    face_crop = frame[y:y + h, x:x + w]

    # Generate live embedding for the cropped face
    live_embedding = generate_live_embedding(face_crop)

    if live_embedding is None:
        return {"recognized": False, "name": "Unknown", "face_coords": (x, y, w, h)}

    # Compare with stored embeddings
    match = find_best_match(live_embedding, all_embeddings_data)

    if match:
        return {
            "recognized": True,
            "student_id": match["student_id"],
            "name": match["name"],
            "department": match["department"],
            "score": match["score"],
            "face_coords": (x, y, w, h)
        }
    else:
        return {
            "recognized": False,
            "name": "Unknown Person",
            "face_coords": (x, y, w, h)
        }


def run_recognition_session(duration_seconds=30):
    """
    Runs a complete webcam recognition session.
    Tries to recognize the person in front of the camera.

    After a confident match is found (seen multiple times), it returns
    the matched student info to be used for attendance marking.

    Args:
        duration_seconds (int): Max seconds to try recognition

    Returns:
        dict or None: Recognized student info, or None if not identified
    """
    log("Loading stored embeddings...")
    all_embeddings_data = load_all_embeddings()

    if not all_embeddings_data:
        log("No registered students found in database!", "ERROR")
        return None

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        log("Webcam failed to open.", "ERROR")
        return None

    match_votes = {}   # Count how many times a student_id is matched
    start = cv2.getTickCount()
    fps_clock = cv2.getTickFrequency()
    final_result = None

    print("\n[RECOGNITION] Look at the camera for recognition...")

    while True:
        elapsed = (cv2.getTickCount() - start) / fps_clock
        if elapsed > duration_seconds:
            break

        ret, frame = cap.read()
        if not ret:
            break

        result = recognize_face(frame, all_embeddings_data)

        if result["face_coords"]:
            x, y, w, h = result["face_coords"]

            if result["recognized"]:
                sid = result["student_id"]
                match_votes[sid] = match_votes.get(sid, 0) + 1

                # If matched 5+ times → confident identification
                if match_votes[sid] >= 5:
                    final_result = result
                    cv2.putText(frame, f"IDENTIFIED: {result['name']}", (x, y - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 3)
                    cv2.imshow("Face Recognition", frame)
                    cv2.waitKey(1000)  # Show result for 1 second
                    break
                else:
                    cv2.putText(frame, f"Matching: {result['name']} ({result['score']:.2f})",
                                (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 200, 0), 2)
                    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 200, 0), 2)
            else:
                cv2.putText(frame, result["name"], (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 2)

        # Show remaining time
        remaining = int(duration_seconds - elapsed)
        cv2.putText(frame, f"Time: {remaining}s", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.imshow("Face Recognition", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    return final_result
