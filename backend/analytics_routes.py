import os
import sqlite3

from flask import Blueprint, jsonify, session, send_from_directory


analytics_bp = Blueprint("analytics", __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "placement.db")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def get_eligibility(student, drive):

    reasons = []

    if float(student["cgpa"] or 0) < float(drive["min_cgpa"] or 0):
        reasons.append("CGPA requirement not satisfied")

    departments = [
        item.strip().upper()
        for item in (drive["eligible_departments"] or "").split(",")
    ]

    if (
        "ALL" not in departments
        and student["department_code"].upper() not in departments
    ):
        reasons.append("Department not eligible")

    if int(student["semester_id"]) < int(drive["min_semester"]):
        reasons.append("Semester requirement not satisfied")

    return len(reasons) == 0


@analytics_bp.route("/student/analytics")
def analytics_page():

    if "student_id" not in session:
        return send_from_directory(FRONTEND_DIR, "login.html")

    return send_from_directory(FRONTEND_DIR, "analytics.html")


@analytics_bp.route("/api/placement-analytics")
def placement_analytics():

    if "student_id" not in session:
        return jsonify({
            "status": "error",
            "message": "Please login first"
        }), 401

    student_id = session["student_id"]

    connection = get_connection()

    try:

        student = connection.execute("""
            SELECT
                s.id,
                s.cgpa,
                s.semester_id,
                d.code AS department_code
            FROM students s
            JOIN departments d
                ON s.department_id = d.id
            WHERE s.id = ?
        """, (student_id,)).fetchone()

        if not student:
            return jsonify({
                "status": "error",
                "message": "Student not found"
            }), 404

        drives = connection.execute("""
            SELECT *
            FROM placement_drives
        """).fetchall()

        applications = connection.execute("""
            SELECT
                pa.id,
                pa.status,
                pa.applied_at,
                pd.company_name,
                pd.job_role,
                pd.package
            FROM placement_applications pa
            JOIN placement_drives pd
                ON pa.drive_id = pd.id
            WHERE pa.student_id = ?
            ORDER BY pa.applied_at DESC
        """, (student_id,)).fetchall()

        total_drives = len(drives)

        eligible_drives = sum(
            1 for drive in drives
            if get_eligibility(student, drive)
        )

        total_applications = len(applications)

        status_counts = {
            "Applied": 0,
            "Shortlisted": 0,
            "Selected": 0,
            "Rejected": 0
        }

        for application in applications:

            status = (application["status"] or "").strip().lower()

            if status == "applied":
                status_counts["Applied"] += 1

            elif status == "shortlisted":
                status_counts["Shortlisted"] += 1

            elif status == "selected":
                status_counts["Selected"] += 1

            elif status == "rejected":
                status_counts["Rejected"] += 1

        successful_applications = (
            status_counts["Shortlisted"] +
            status_counts["Selected"]
        )

        success_rate = (
            round((successful_applications / total_applications) * 100, 2)
            if total_applications else 0
        )

        package_values = []

        for drive in drives:

            package = str(drive["package"] or "")
            digits = "".join(
                character for character in package
                if character.isdigit() or character == "."
            )

            try:
                package_values.append(float(digits))
            except ValueError:
                continue

        average_package = (
            round(sum(package_values) / len(package_values), 2)
            if package_values else 0
        )

        highest_package = (
            max(package_values)
            if package_values else 0
        )

        recent_applications = [
            {
                "company_name": application["company_name"],
                "job_role": application["job_role"],
                "package": application["package"],
                "status": application["status"],
                "applied_at": application["applied_at"]
            }
            for application in applications[:5]
        ]

        return jsonify({
            "status": "success",

            "overview": {
                "total_drives": total_drives,
                "eligible_drives": eligible_drives,
                "total_applications": total_applications,
                "success_rate": success_rate,
                "average_package": average_package,
                "highest_package": highest_package
            },

            "application_status": status_counts,

            "recent_applications": recent_applications
        })

    except Exception as error:

        print("Analytics error:", error)

        return jsonify({
            "status": "error",
            "message": "Unable to load analytics"
        }), 500

    finally:
        connection.close()