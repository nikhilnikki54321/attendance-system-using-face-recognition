"""
utils.py - Utility / Helper Functions
======================================
This module provides shared helper functions used across
multiple modules in the project. Keeps other modules clean.

Includes:
- Cosine similarity calculation
- File path helpers
- Image validation
- Logging helpers
"""

import os
import numpy as np
from datetime import datetime


# ──────────────────────────────────────────────
# SIMILARITY FUNCTIONS
# ──────────────────────────────────────────────

def cosine_similarity(vec1, vec2):
    """
    Calculates the cosine similarity between two embedding vectors.
    Result is between -1 and 1. Higher = more similar.
    We use 1 - cosine_distance for similarity.

    Args:
        vec1 (np.array): First embedding vector
        vec2 (np.array): Second embedding vector

    Returns:
        float: Similarity score (0 to 1, higher = more similar)
    """
    vec1 = np.array(vec1).flatten()
    vec2 = np.array(vec2).flatten()

    dot_product = np.dot(vec1, vec2)
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)

    if norm1 == 0 or norm2 == 0:
        return 0.0

    similarity = dot_product / (norm1 * norm2)
    return float(similarity)


def euclidean_distance(vec1, vec2):
    """
    Calculates Euclidean distance between two embedding vectors.
    Lower value = more similar faces.

    Args:
        vec1 (np.array): First embedding vector
        vec2 (np.array): Second embedding vector

    Returns:
        float: Distance value (lower = more similar)
    """
    vec1 = np.array(vec1).flatten()
    vec2 = np.array(vec2).flatten()
    return float(np.linalg.norm(vec1 - vec2))


# ──────────────────────────────────────────────
# PATH HELPERS
# ──────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_dataset_path(student_folder=""):
    """Returns the path to dataset/ or a specific student's folder."""
    return os.path.join(BASE_DIR, "dataset", student_folder)


def get_embedding_path(filename=""):
    """Returns the path to embeddings/ folder or a specific file."""
    return os.path.join(BASE_DIR, "embeddings", filename)


def get_attendance_log_path(filename=""):
    """Returns the path to attendance_logs/ folder or a specific CSV file."""
    return os.path.join(BASE_DIR, "attendance_logs", filename)


# ──────────────────────────────────────────────
# DATE / TIME HELPERS
# ──────────────────────────────────────────────

def get_today():
    """Returns today's date as a string in YYYY-MM-DD format."""
    return datetime.now().strftime("%Y-%m-%d")


def get_current_time():
    """Returns the current time as a string in HH:MM:SS format."""
    return datetime.now().strftime("%H:%M:%S")


def get_timestamp():
    """Returns full timestamp: YYYY-MM-DD HH:MM:SS"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ──────────────────────────────────────────────
# IMAGE HELPERS
# ──────────────────────────────────────────────

def is_valid_image(filepath):
    """
    Checks if a file is a valid image by extension.

    Args:
        filepath (str): Path to the file

    Returns:
        bool: True if file is a supported image format
    """
    valid_extensions = {".jpg", ".jpeg", ".png", ".bmp"}
    _, ext = os.path.splitext(filepath.lower())
    return ext in valid_extensions


def get_images_from_folder(folder_path):
    """
    Returns a list of valid image file paths from a folder.

    Args:
        folder_path (str): Path to the folder

    Returns:
        list: List of full image file paths
    """
    if not os.path.exists(folder_path):
        return []

    images = []
    for filename in os.listdir(folder_path):
        full_path = os.path.join(folder_path, filename)
        if os.path.isfile(full_path) and is_valid_image(full_path):
            images.append(full_path)
    return images


# ──────────────────────────────────────────────
# LOGGING HELPER
# ──────────────────────────────────────────────

def log(message, level="INFO"):
    """
    Simple console logger with timestamp.

    Args:
        message (str): The message to log
        level   (str): Log level (INFO, WARNING, ERROR)
    """
    timestamp = get_timestamp()
    print(f"[{timestamp}] [{level}] {message}")
