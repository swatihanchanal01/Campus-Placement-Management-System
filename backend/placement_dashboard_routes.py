import os
import sqlite3

from flask import Blueprint, jsonify, session


placement_dashboard_bp = Blueprint("placement_dashboard", __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "placement.db")


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def placement_admin_required():
    return "placement_admin_id" in session


@placement_dashboard_bp.route("/api/placement/dashboard-stats")
def placement_dashboard_stats():

    if not placement_admin_required():
        return jsonify({
            "success": False,
            "message": "Unauthorized access"
        }), 401

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Total registered students
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM students
        """)
        total_students = cursor.fetchone()["total"]

        # Department-wise student count
        cursor.execute("""
            SELECT
                d.name AS department,
                COUNT(s.id) AS total
            FROM departments d
            LEFT JOIN students s
                ON s.department_id = d.id
            GROUP BY d.id, d.name
            ORDER BY total DESC
        """)

        department_stats = [
            {
                "department": row["department"],
                "total": row["total"]
            }
            for row in cursor.fetchall()
        ]

        # Total companies
        cursor.execute("""
            SELECT COUNT(DISTINCT company_name) AS total
            FROM placement_drives
        """)
        total_companies = cursor.fetchone()["total"]

        # Total placement drives
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM placement_drives
        """)
        total_drives = cursor.fetchone()["total"]

        # Total applications
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM placement_applications
        """)
        total_applications = cursor.fetchone()["total"]

        # Shortlisted applications
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM placement_applications
            WHERE LOWER(status) = 'shortlisted'
        """)
        shortlisted = cursor.fetchone()["total"]

        # Selected applications
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM placement_applications
            WHERE LOWER(status) = 'selected'
        """)
        selected = cursor.fetchone()["total"]

        # Recent application activity
        cursor.execute("""
            SELECT
                s.name AS student_name,
                s.usn AS usn,
                pd.company_name AS company_name,
                pd.job_role AS job_role,
                pa.status AS status,
                pa.applied_at AS applied_at
            FROM placement_applications pa
            LEFT JOIN students s
                ON s.id = pa.student_id
            LEFT JOIN placement_drives pd
                ON pd.id = pa.drive_id
            ORDER BY pa.applied_at DESC
            LIMIT 8
        """)

        recent_activity = [
            dict(row)
            for row in cursor.fetchall()
        ]

        return jsonify({
            "success": True,
            "stats": {
                "total_students": total_students,
                "total_companies": total_companies,
                "total_drives": total_drives,
                "total_applications": total_applications,
                "shortlisted": shortlisted,
                "selected": selected
            },
            "departments": department_stats,
            "recent_activity": recent_activity
        })

    except sqlite3.Error as error:

        return jsonify({
            "success": False,
            "message": "Database error",
            "error": str(error)
        }), 500

    finally:
        connection.close()