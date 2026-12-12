"""
app.py - Main Flask Application
================================
This is the entry point of the entire web application.

It handles:
- Flask app initialization
- All URL routes (pages)
- Calling module functions
- Rendering HTML templates
- Returning JSON responses for AJAX calls

Routes:
  /                → Home page
  /register        → Student registration page
  /do_register     → POST: handles form submission for registration
  /take_attendance → Starts webcam recognition + liveness + marks attendance
  /attendance      → View attendance records
  /dashboard       → Analytics dashboard
  /export_csv      → Download CSV export
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, send_file
import os
import threading

from modules.database import create_tables, get_dashboard_stats, get_all_students
from modules.register import register_student
from modules.recognize import run_recognition_session
from modules.anti_spoof import verify_liveness
from modules.attendance import mark_attendance, get_attendance, export_to_csv, get_student_report
from modules.utils import get_today, log

# ─────────────────────────────────────────
# Flask App Initialization
# ─────────────────────────────────────────
app = Flask(__name__)
app.secret_key = "attendance_system_secret_2024"

# Create database tables on startup
create_tables()

# ─────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────

@app.route("/")
def index():
    """
    Home page — shows navigation options.
    """
    return render_template("index.html")


@app.route("/register", methods=["GET"])
def register_page():
    """
    Renders the student registration form.
    Admin enters: Student ID, Name, Department
    """
    return render_template("register.html")


@app.route("/do_register", methods=["POST"])
def do_register():
    """
    Handles the registration form submission.

    POST body:
        student_id  : Student ID (e.g. '101')
        name        : Full name
        department  : Department name

    After form submission, opens webcam (in background-friendly way)
    and performs registration.
    """
    student_id = request.form.get("student_id", "").strip()
    name = request.form.get("name", "").strip()
    department = request.form.get("department", "").strip()

    # Basic validation
    if not student_id or not name or not department:
        return render_template("register.html",
                               error="All fields are required.")

    log(f"Registration request: {name} ({student_id}) - {department}")

    # Perform registration (this opens webcam — must be run locally)
    result = register_student(student_id, name, department)

    if result["success"]:
        return render_template("register.html",
                               success=result["message"])
    else:
        return render_template("register.html",
                               error=result["message"])


@app.route("/take_attendance")
def take_attendance():
    """
    Starts the full attendance pipeline:
    1. Face recognition via webcam
    2. Liveness verification (blink detection)
    3. Mark attendance in database

    Returns JSON with result status.
    """
    log("Attendance session started.")

    # Step 1: Recognize the face
    recognition_result = run_recognition_session(duration_seconds=30)

    if recognition_result is None or not recognition_result.get("recognized"):
        return jsonify({
            "success": False,
            "message": "Face not recognized. Please ensure you are registered and try again."
        })

    student_id = recognition_result["student_id"]
    name = recognition_result["name"]
    department = recognition_result["department"]

    log(f"Face recognized: {name} ({student_id}). Starting liveness check...")

    # Step 2: Liveness check — must blink to prove it's a real person
    is_live = verify_liveness(timeout_seconds=10)

    if not is_live:
        return jsonify({
            "success": False,
            "message": "Liveness check failed. Please blink naturally in front of the camera."
        })

    # Step 3: Mark attendance
    result = mark_attendance(student_id, name, department)

    return jsonify(result)


@app.route("/attendance")
def attendance_page():
    """
    Shows the attendance records page.
    Supports optional ?date= query parameter to filter by date.
    """
    date_filter = request.args.get("date", get_today())
    records = get_attendance(date_filter=date_filter)
    return render_template("attendance.html",
                           records=records,
                           selected_date=date_filter)


@app.route("/dashboard")
def dashboard():
    """
    Shows the analytics dashboard with:
    - Total students
    - Today's attendance count
    - Attendance percentage
    - Per-student report
    """
    stats = get_dashboard_stats()
    student_report = get_student_report()
    all_students = get_all_students()

    return render_template("dashboard.html",
                           stats=stats,
                           student_report=student_report,
                           all_students=all_students)


@app.route("/export_csv")
def export_csv():
    """
    Exports today's attendance as a CSV file and triggers download.
    Optional: ?date=YYYY-MM-DD to export a specific date.
    """
    date_str = request.args.get("date", get_today())
    filepath = export_to_csv(date_str)

    if filepath is None:
        return jsonify({"success": False,
                        "message": f"No attendance records found for {date_str}."})

    return send_file(filepath, as_attachment=True,
                     download_name=os.path.basename(filepath))


@app.route("/api/attendance_json")
def attendance_json():
    """
    API endpoint that returns attendance records as JSON.
    Used by dashboard charts.
    Optional: ?date=YYYY-MM-DD
    """
    date_filter = request.args.get("date", get_today())
    records = get_attendance(date_filter=date_filter)
    return jsonify(records)


# ─────────────────────────────────────────
# Run the Flask App
# ─────────────────────────────────────────
if __name__ == "__main__":
    print("\n" + "="*50)
    print("  Attendance System Starting...")
    print("  Open your browser: http://127.0.0.1:5000")
    print("="*50 + "\n")
    app.run(debug=True, use_reloader=False)
