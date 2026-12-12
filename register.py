"""
register.py - Student Registration Module
==========================================
This module handles the student registration process:
1. Opens the webcam and captures 15 face images
2. Saves images in dataset/<student_id>_<name>/
3. Inserts student info into the database
4. Calls embedding_manager to generate and save embeddings

No face model training here — we only collect images and generate
mathematical face vectors (embeddings).
"""

import cv2
import os
import time
from datetime import date
from modules.database import insert_student, create_tables
from modules.embedding_manager import generate_and_save_all_embeddings
from modules.utils import get_dataset_path, get_today, log


def capture_images(student_id, name, num_images=15):
    """
    Opens the webcam and captures face images for registration.

    The student should:
    - Look straight
    - Turn slightly left and right
    - Smile, blink etc.

    Images are saved to: dataset/<student_id>_<name>/

    Args:
        student_id  (str): Student ID
        name        (str): Student name
        num_images  (int): Number of images to capture (default: 15)

    Returns:
        str: Path to the folder where images were saved, or None on failure
    """
    # Create folder for this student
    folder_name = f"{student_id}_{name.replace(' ', '_')}"
    save_path = get_dataset_path(folder_name)
    os.makedirs(save_path, exist_ok=True)

    log(f"Opening webcam for student: {name} ({student_id})")

    # Load OpenCV face detector
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    cap = cv2.VideoCapture(0)  # 0 = default webcam

    if not cap.isOpened():
        log("Webcam could not be opened!", "ERROR")
        return None

    count = 0
    last_capture_time = 0

    print(f"\n[REGISTRATION] Look at the camera. Capturing {num_images} images...")
    print("Instructions: Look straight, then slightly left, right, smile, blink.\n")

    while count < num_images:
        ret, frame = cap.read()

        if not ret:
            log("Failed to read frame from webcam.", "ERROR")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Detect faces in the frame
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(100, 100)
        )

        current_time = time.time()

        for (x, y, w, h) in faces:
            # Draw rectangle around detected face
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

            # Capture one image every 0.5 seconds
            if current_time - last_capture_time >= 0.5 and count < num_images:
                count += 1
                img_filename = os.path.join(save_path, f"{student_id}_{count:03d}.jpg")
                # Save just the face region (slightly padded)
                padding = 20
                y1 = max(0, y - padding)
                x1 = max(0, x - padding)
                y2 = min(frame.shape[0], y + h + padding)
                x2 = min(frame.shape[1], x + w + padding)
                face_img = frame[y1:y2, x1:x2]
                cv2.imwrite(img_filename, face_img)
                last_capture_time = current_time
                print(f"  Captured image {count}/{num_images}")

        # Display progress on screen
        cv2.putText(frame, f"Captured: {count}/{num_images}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 200, 0), 2)
        cv2.putText(frame, "Press Q to quit", (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        cv2.imshow("Registration - Face Capture", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            log("Registration cancelled by user.", "WARNING")
            break

    cap.release()
    cv2.destroyAllWindows()

    if count < num_images:
        log(f"Only {count} images captured. Minimum needed: {num_images}", "WARNING")

    log(f"Images saved in: {save_path}")
    return save_path


def register_student(student_id, name, department):
    """
    Complete student registration flow:
    1. Ensures database tables exist
    2. Captures webcam images
    3. Inserts student record into DB
    4. Generates and saves facial embeddings

    Args:
        student_id  (str): Unique student ID (e.g., '101')
        name        (str): Full name of student
        department  (str): Department name (e.g., 'Computer Science')

    Returns:
        dict: {success: bool, message: str, embeddings_count: int}
    """
    # Make sure DB tables exist
    create_tables()

    log(f"Starting registration for: {name} (ID: {student_id})")

    # Step 1: Capture images
    image_folder = capture_images(student_id, name)

    if image_folder is None:
        return {
            "success": False,
            "message": "Webcam capture failed. Please check your camera.",
            "embeddings_count": 0
        }

    # Step 2: Insert student into database
    today = get_today()
    inserted = insert_student(student_id, name, department, today)

    if not inserted:
        return {
            "success": False,
            "message": f"Student ID {student_id} already exists in database.",
            "embeddings_count": 0
        }

    # Step 3: Generate embeddings from captured images
    log("Generating face embeddings...")
    count = generate_and_save_all_embeddings(student_id, image_folder)

    if count == 0:
        return {
            "success": False,
            "message": "No valid face found in captured images. Please try again.",
            "embeddings_count": 0
        }

    log(f"Registration complete! {count} embeddings saved for {name}.")
    return {
        "success": True,
        "message": f"Student {name} registered successfully with {count} face embeddings.",
        "embeddings_count": count
    }
