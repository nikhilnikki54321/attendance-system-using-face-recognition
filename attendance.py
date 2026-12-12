"""
attendance.py - Attendance Marking and Retrieval Module
========================================================
This module handles:
1. Marking attendance (after face recognition + liveness check)
2. Duplicate prevention (one record per student per day)
3. Fetching attendance data for display/reports
4. Exporting attendance to CSV using Pandas

Attendance is only marked if:
  - Face is recognized
  - Blink (liveness) is verified
  - Attendance not already marked today
"""

import os
import pandas as pd
from datetime import date
from modules.database import (
    insert_attendance,
    check_attendance_exists,
    get_all_attendance,
    get_attendance_by_date,
    get_student_attendance
)
from modules.utils import get_today, get_current_time, get_attendance_log_path, log


def check_duplicate(student_id, check_date=None):
    """
    Checks if attendance for a student has already been marked today.

    Args:
        student_id  (str): Student ID to check
        check_date  (str): Date to check. Defaults to today if None.

    Returns:
        bool: True if already marked, False if not yet marked
    """
    if check_date is None:
        check_date = get_today()

    return check_attendance_exists(student_id, check_date)


def mark_attendance(student_id, name, department):
    """
    Marks attendance for a student after successful recognition + liveness.

    Flow:
    1. Check if attendance already marked today
    2. If yes → return duplicate warning
    3. If no  → insert record into database

    Args:
        student_id  (str): Student ID
        name        (str): Student full name
        department  (str): Department name

    Returns:
        dict: {
            'success'  : True/False,
            'message'  : Status message,
            'date'     : Date string,
            'time'     : Time string
        }
    """
    today = get_today()
    current_time = get_current_time()

    # Check for duplicate
    if check_duplicate(student_id, today):
        log(f"Duplicate attendance attempt: {name} ({student_id}) on {today}", "WARNING")
        return {
            "success": False,
            "message": f"Attendance already marked for {name} today ({today}).",
            "date": today,
            "time": current_time
        }

    # Insert attendance record
    insert_attendance(student_id, name, department, today, current_time)

    log(f"Attendance marked: {name} ({student_id}) on {today} at {current_time}")
    return {
        "success": True,
        "message": f"Attendance marked successfully for {name} at {current_time}.",
        "date": today,
        "time": current_time
    }


def get_attendance(date_filter=None, student_id=None):
    """
    Retrieves attendance records, optionally filtered.

    Args:
        date_filter (str) : Optional date to filter by (YYYY-MM-DD)
        student_id  (str) : Optional student ID to filter by

    Returns:
        list: List of attendance record dicts
    """
    if student_id:
        rows = get_student_attendance(student_id)
    elif date_filter:
        rows = get_attendance_by_date(date_filter)
    else:
        rows = get_all_attendance()

    # Convert Row objects to plain dicts
    return [dict(row) for row in rows]


def export_to_csv(date_str=None):
    """
    Exports attendance records to a CSV file using Pandas.

    File is saved at: attendance_logs/attendance_YYYY_MM_DD.csv

    Args:
        date_str (str): Optional date to export. Defaults to today.

    Returns:
        str: Full path to the saved CSV file, or None on failure
    """
    if date_str is None:
        date_str = get_today()

    records = get_attendance(date_filter=date_str)

    if not records:
        log(f"No attendance records found for {date_str}.", "WARNING")
        return None

    # Create DataFrame
    df = pd.DataFrame(records)

    # Save CSV
    os.makedirs(get_attendance_log_path(), exist_ok=True)
    filename = f"attendance_{date_str.replace('-', '_')}.csv"
    filepath = get_attendance_log_path(filename)

    df.to_csv(filepath, index=False)
    log(f"Attendance exported to: {filepath}")
    return filepath


def get_student_report():
    """
    Returns a per-student attendance summary.

    Returns:
        list of dicts: Each dict has:
            {student_id, name, department, total_present, attendance_percentage}
    """
    from modules.database import get_all_students
    from modules.database import get_connection

    conn = get_connection()
    cursor = conn.cursor()

    # Count total working days (distinct dates in attendance)
    cursor.execute("SELECT COUNT(DISTINCT date) as total_days FROM attendance")
    total_days = cursor.fetchone()["total_days"] or 1

    students = get_all_students()
    report = []

    for student in students:
        sid = student["student_id"]
        cursor.execute(
            "SELECT COUNT(*) as cnt FROM attendance WHERE student_id = ?", (sid,)
        )
        present_count = cursor.fetchone()["cnt"]
        percentage = round((present_count / total_days) * 100, 1)

        report.append({
            "student_id": sid,
            "name": student["name"],
            "department": student["department"],
            "total_present": present_count,
            "attendance_percentage": percentage
        })

    conn.close()
    return report
