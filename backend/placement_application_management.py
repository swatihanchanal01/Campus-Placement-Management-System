import os
import sqlite3

from flask import Blueprint, request, jsonify, session, send_from_directory


placement_application_admin_bp = Blueprint(
    "placement_application_admin",
    __name__
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "placement.db")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def admin_required():
    return bool(session.get("placement_admin_id"))


def application_page():
    if not admin_required():
        return send_from_directory(FRONTEND_DIR, "placement-login.html")

    return send_from_directory(
        FRONTEND_DIR,
        "placement-applications.html"
    )


@placement_application_admin_bp.route("/placement/applications")
def placement_applications_page():
    return application_page()


@placement_application_admin_bp.route(
    "/api/placement/application-stats"
)
def application_stats():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        stats = connection.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN LOWER(status) = 'applied'
                    THEN 1 ELSE 0 END) AS applied,
                SUM(CASE WHEN LOWER(status) = 'shortlisted'
                    THEN 1 ELSE 0 END) AS shortlisted,
                SUM(CASE WHEN LOWER(status) = 'selected'
                    THEN 1 ELSE 0 END) AS selected,
                SUM(CASE WHEN LOWER(status) = 'rejected'
                    THEN 1 ELSE 0 END) AS rejected
            FROM placement_applications
        """).fetchone()

        return jsonify(dict(stats))

    except sqlite3.Error as error:
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()


@placement_application_admin_bp.route(
    "/api/placement/applications"
)
def get_all_applications():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()

    connection = get_connection()

    try:
        query = """
            SELECT
                a.id AS application_id,
                a.status,
                a.applied_at,

                s.id AS student_id,
                s.name AS student_name,
                s.usn,
                s.email,
                s.cgpa,

                d.company_name,
                d.job_role,
                d.package,
                d.location

            FROM placement_applications a

            JOIN students s
                ON a.student_id = s.id

            JOIN placement_drives d
                ON a.drive_id = d.id

            WHERE 1=1
        """

        parameters = []

        if search:
            query += """
                AND (
                    s.name LIKE ?
                    OR s.usn LIKE ?
                    OR d.company_name LIKE ?
                    OR d.job_role LIKE ?
                )
            """

            term = f"%{search}%"
            parameters.extend([term, term, term, term])

        if status:
            query += " AND LOWER(a.status) = LOWER(?)"
            parameters.append(status)

        query += " ORDER BY a.applied_at DESC"

        rows = connection.execute(
            query,
            parameters
        ).fetchall()

        return jsonify({
            "status": "success",
            "applications": [dict(row) for row in rows]
        })

    except sqlite3.Error as error:
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()


@placement_application_admin_bp.route(
    "/api/placement/applications/<int:application_id>"
)
def get_application_details(application_id):

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        row = connection.execute("""
            SELECT
                a.id AS application_id,
                a.status,
                a.applied_at,

                s.name AS student_name,
                s.usn,
                s.email,
                s.phone,
                s.cgpa,

                dep.name AS department,
                sem.semester_name,

                d.company_name,
                d.job_role,
                d.package,
                d.location,
                d.job_description

            FROM placement_applications a

            JOIN students s
                ON a.student_id = s.id

            LEFT JOIN departments dep
                ON s.department_id = dep.id

            LEFT JOIN semesters sem
                ON s.semester_id = sem.id

            JOIN placement_drives d
                ON a.drive_id = d.id

            WHERE a.id = ?
        """, (application_id,)).fetchone()

        if not row:
            return jsonify({"message": "Application not found."}), 404

        return jsonify({
            "status": "success",
            "application": dict(row)
        })

    except sqlite3.Error as error:
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()


@placement_application_admin_bp.route(
    "/api/placement/applications/<int:application_id>/status",
    methods=["PUT"]
)
def update_application_status(application_id):

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    new_status = str(data.get("status", "")).strip().title()

    allowed_statuses = [
        "Applied",
        "Shortlisted",
        "Selected",
        "Rejected"
    ]

    if new_status not in allowed_statuses:
        return jsonify({
            "message": "Invalid application status."
        }), 400

    connection = get_connection()

    try:
        existing = connection.execute("""
            SELECT id
            FROM placement_applications
            WHERE id = ?
        """, (application_id,)).fetchone()

        if not existing:
            return jsonify({
                "message": "Application not found."
            }), 404

        connection.execute("""
            UPDATE placement_applications
            SET status = ?
            WHERE id = ?
        """, (new_status, application_id))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Application status updated successfully.",
            "new_status": new_status
        })

    except sqlite3.Error as error:
        connection.rollback()
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()