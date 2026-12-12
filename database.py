"""
database.py - Database Connection and CRUD Operations
======================================================
This module handles everything related to SQLite database:
- Creating tables (students, embeddings, attendance)
- Inserting new records
- Fetching records for display/reports

Database file is stored at: database/attendance.db
"""

import sqlite3
import os

# Path to the SQLite database file
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database", "attendance.db")


def get_connection():
    """
    Returns a connection object to the SQLite database.
    Creates the database file if it doesn't exist.
    """
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Allows accessing columns by name
    return conn


def create_tables():
    """
    Creates all required tables if they don't already exist.

    Tables:
    - students     : Stores student info (id, name, department)
    - embeddings   : Stores path to embedding file for each student
    - attendance   : Stores attendance records with date and time
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Table: students
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id   TEXT PRIMARY KEY,
            name         TEXT NOT NULL,
            department   TEXT NOT NULL,
            registered_on TEXT NOT NULL
        )
    """)

    # Table: embeddings (stores the file path of the .npy embedding)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS embeddings (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id   TEXT NOT NULL,
            embedding_path TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    # Table: attendance
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id   TEXT NOT NULL,
            name         TEXT NOT NULL,
            department   TEXT NOT NULL,
            date         TEXT NOT NULL,
            time         TEXT NOT NULL,
            status       TEXT DEFAULT 'Present',
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    conn.commit()
    conn.close()
    print("[DB] Tables created successfully.")


def insert_student(student_id, name, department, registered_on):
    """
    Inserts a new student into the students table.

    Args:
        student_id   (str): Unique student ID (e.g., '101')
        name         (str): Full name of the student
        department   (str): Department name
        registered_on(str): Date of registration (YYYY-MM-DD)

    Returns:
        bool: True if inserted successfully, False if already exists
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO students (student_id, name, department, registered_on)
            VALUES (?, ?, ?, ?)
        """, (student_id, name, department, registered_on))
        conn.commit()
        print(f"[DB] Student {name} ({student_id}) inserted.")
        return True
    except sqlite3.IntegrityError:
        print(f"[DB] Student {student_id} already exists.")
        return False
    finally:
        conn.close()


def insert_embedding(student_id, embedding_path):
    """
    Saves the path of a student's embedding file into the database.

    Args:
        student_id      (str): Student ID
        embedding_path  (str): Path to the .npy embedding file
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO embeddings (student_id, embedding_path)
        VALUES (?, ?)
    """, (student_id, embedding_path))
    conn.commit()
    conn.close()
    print(f"[DB] Embedding path saved for student {student_id}.")


def insert_attendance(student_id, name, department, date, time):
    """
    Inserts one attendance record into the attendance table.

    Args:
        student_id  (str): Student ID
        name        (str): Student name
        department  (str): Department
        date        (str): Date string (YYYY-MM-DD)
        time        (str): Time string (HH:MM:SS)
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO attendance (student_id, name, department, date, time, status)
        VALUES (?, ?, ?, ?, ?, 'Present')
    """, (student_id, name, department, date, time))
    conn.commit()
    conn.close()
    print(f"[DB] Attendance marked for {name} on {date}.")


def get_all_students():
    """
    Fetches all registered students from the database.

    Returns:
        list: List of student rows (dict-like)
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM students ORDER BY registered_on DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_attendance_by_date(date):
    """
    Fetches all attendance records for a specific date.

    Args:
        date (str): Date in YYYY-MM-DD format

    Returns:
        list: Attendance records for that date
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM attendance WHERE date = ? ORDER BY time DESC", (date,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_all_attendance():
    """Returns all attendance records ordered by date and time."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM attendance ORDER BY date DESC, time DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_student_attendance(student_id):
    """Returns all attendance records for a specific student."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM attendance WHERE student_id = ? ORDER BY date DESC", (student_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def check_attendance_exists(student_id, date):
    """
    Checks if attendance for a student on a specific date already exists.

    Args:
        student_id (str): Student ID
        date       (str): Date string (YYYY-MM-DD)

    Returns:
        bool: True if attendance already marked, False otherwise
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id FROM attendance WHERE student_id = ? AND date = ?
    """, (student_id, date))
    row = cursor.fetchone()
    conn.close()
    return row is not None


def get_embedding_paths(student_id):
    """
    Returns all embedding file paths for a given student.

    Args:
        student_id (str): Student ID

    Returns:
        list: List of embedding file paths
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT embedding_path FROM embeddings WHERE student_id = ?", (student_id,))
    rows = cursor.fetchall()
    conn.close()
    return [row["embedding_path"] for row in rows]


def get_dashboard_stats():
    """
    Returns summary stats for the dashboard.

    Returns:
        dict: {total_students, today_attendance, attendance_percentage}
    """
    from datetime import date
    today = date.today().strftime("%Y-%m-%d")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) as count FROM students")
    total_students = cursor.fetchone()["count"]

    cursor.execute("SELECT COUNT(*) as count FROM attendance WHERE date = ?", (today,))
    today_count = cursor.fetchone()["count"]

    percentage = round((today_count / total_students * 100), 1) if total_students > 0 else 0

    conn.close()
    return {
        "total_students": total_students,
        "today_attendance": today_count,
        "attendance_percentage": percentage,
        "today": today
    }
