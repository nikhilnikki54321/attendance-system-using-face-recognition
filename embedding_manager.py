"""
embedding_manager.py - Face Embedding Generation and Management
===============================================================
This module generates facial embeddings using DeepFace + FaceNet.

What is an embedding?
  A facial embedding is a list of 128 numbers (a vector) that
  mathematically represents a person's face. Similar faces
  produce similar vectors. We compare these vectors — NOT raw images.

Workflow:
  1. Take a face image
  2. Pass it through FaceNet via DeepFace
  3. Get a 128-dimensional vector (embedding)
  4. Save the vector as a .npy file in embeddings/
  5. Also store the file path in the database
"""

import os
import numpy as np
from deepface import DeepFace
from modules.utils import get_images_from_folder, get_embedding_path, log
from modules.database import insert_embedding


def generate_embedding(image_path):
    """
    Generates a facial embedding vector from a single image.

    Uses DeepFace with FaceNet model. The result is a 128-dim vector.

    Args:
        image_path (str): Full path to the face image

    Returns:
        np.array or None: Embedding vector, or None if face not found
    """
    try:
        # DeepFace.represent() returns a list of dicts with 'embedding' key
        result = DeepFace.represent(
            img_path=image_path,
            model_name="Facenet",   # Using FaceNet model
            enforce_detection=True  # Raises error if no face found
        )
        embedding = np.array(result[0]["embedding"])
        log(f"Embedding generated for: {image_path}")
        return embedding

    except Exception as e:
        log(f"Could not generate embedding for {image_path}: {e}", "WARNING")
        return None


def save_embedding(embedding, student_id, index):
    """
    Saves a single embedding vector as a .npy file on disk.

    File is saved at: embeddings/<student_id>_<index>.npy

    Args:
        embedding  (np.array): The embedding vector to save
        student_id (str)     : Student ID (used in filename)
        index      (int)     : Image index number (to allow multiple embeddings)

    Returns:
        str: Full path to the saved file
    """
    os.makedirs(get_embedding_path(), exist_ok=True)

    filename = f"{student_id}_{index}.npy"
    filepath = get_embedding_path(filename)

    np.save(filepath, embedding)
    log(f"Embedding saved: {filepath}")
    return filepath


def load_embedding(filepath):
    """
    Loads a saved embedding from a .npy file.

    Args:
        filepath (str): Full path to the .npy file

    Returns:
        np.array or None: The embedding vector, or None on error
    """
    try:
        embedding = np.load(filepath)
        return embedding
    except Exception as e:
        log(f"Failed to load embedding from {filepath}: {e}", "ERROR")
        return None


def generate_and_save_all_embeddings(student_id, image_folder):
    """
    Processes all images in a student's folder:
    1. Generates embedding for each image
    2. Saves each embedding as a .npy file
    3. Stores the file path in the database

    Args:
        student_id   (str): Student ID
        image_folder (str): Path to the folder containing student images

    Returns:
        int: Number of embeddings successfully generated
    """
    images = get_images_from_folder(image_folder)

    if not images:
        log(f"No images found in folder: {image_folder}", "WARNING")
        return 0

    count = 0
    for idx, image_path in enumerate(images):
        embedding = generate_embedding(image_path)

        if embedding is not None:
            # Save the .npy file
            saved_path = save_embedding(embedding, student_id, idx)
            # Store file path in the database
            insert_embedding(student_id, saved_path)
            count += 1

    log(f"Total embeddings generated for {student_id}: {count}")
    return count


def load_all_embeddings():
    """
    Loads all embeddings from the database for real-time recognition.

    Queries the database for all students and their embedding paths,
    then loads the actual vectors into memory.

    Returns:
        dict: {
            student_id: {
                'name': ...,
                'department': ...,
                'embeddings': [np.array, np.array, ...]
            }
        }
    """
    from modules.database import get_all_students, get_embedding_paths

    all_data = {}
    students = get_all_students()

    for student in students:
        sid = student["student_id"]
        paths = get_embedding_paths(sid)

        embeddings = []
        for path in paths:
            emb = load_embedding(path)
            if emb is not None:
                embeddings.append(emb)

        if embeddings:
            all_data[sid] = {
                "name": student["name"],
                "department": student["department"],
                "embeddings": embeddings
            }

    log(f"Loaded embeddings for {len(all_data)} students.")
    return all_data
