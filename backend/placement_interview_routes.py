import os
import sqlite3

from flask import Blueprint, request, jsonify, session, send_from_directory

placement_interview_bp = Blueprint(
    "placement_interview",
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


def initialize_interview_tables():
    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS placement_interview_rounds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL,
                round_name TEXT NOT NULL,
                round_type TEXT NOT NULL,
                scheduled_at TEXT DEFAULT '',
                mode TEXT DEFAULT 'Online',
                interviewer TEXT DEFAULT '',
                status TEXT DEFAULT 'Scheduled',
                result TEXT DEFAULT 'Pending',
                feedback TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(application_id)
                    REFERENCES placement_applications(id)
                    ON DELETE CASCADE
            )
        """)

        connection.commit()

    finally:
        connection.close()


@placement_interview_bp.route("/placement/interviews")
def interview_page():

    if not admin_required():
        return send_from_directory(
            FRONTEND_DIR,
            "placement-login.html"
        )

    return send_from_directory(
        FRONTEND_DIR,
        "placement-interviews.html"
    )


# ==========================================
# APPLICATIONS FOR ROUND ASSIGNMENT
# ==========================================

@placement_interview_bp.route(
    "/api/placement/interviews/applications"
)
def interview_applications():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT
                a.id AS application_id,
                a.status AS application_status,
                s.name AS student_name,
                s.usn,
                d.company_name,
                d.job_role

            FROM placement_applications a

            JOIN students s
                ON a.student_id = s.id

            JOIN placement_drives d
                ON a.drive_id = d.id

            WHERE LOWER(a.status) != 'rejected'

            ORDER BY a.applied_at DESC
        """).fetchall()

        return jsonify({
            "applications": [dict(row) for row in rows]
        })

    except sqlite3.Error as error:
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()


# ==========================================
# INTERVIEW STATISTICS
# ==========================================

@placement_interview_bp.route(
    "/api/placement/interviews/stats"
)
def interview_stats():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        stats = connection.execute("""
            SELECT
                COUNT(*) AS total_rounds,

                SUM(CASE
                    WHEN status = 'Scheduled'
                    THEN 1 ELSE 0 END) AS scheduled,

                SUM(CASE
                    WHEN status = 'Completed'
                    THEN 1 ELSE 0 END) AS completed,

                SUM(CASE
                    WHEN result = 'Selected'
                    THEN 1 ELSE 0 END) AS selected,

                SUM(CASE
                    WHEN result = 'Rejected'
                    THEN 1 ELSE 0 END) AS rejected

            FROM placement_interview_rounds
        """).fetchone()

        return jsonify(dict(stats))

    finally:
        connection.close()


# ==========================================
# GET ALL INTERVIEW ROUNDS
# ==========================================

@placement_interview_bp.route(
    "/api/placement/interviews"
)
def get_interview_rounds():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()

    connection = get_connection()

    try:
        query = """
            SELECT
                r.*,
                a.id AS application_id,
                s.name AS student_name,
                s.usn,
                s.email,
                d.company_name,
                d.job_role

            FROM placement_interview_rounds r

            JOIN placement_applications a
                ON r.application_id = a.id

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
                    OR r.round_name LIKE ?
                )
            """

            term = f"%{search}%"
            parameters.extend([term, term, term, term])

        if status:
            query += " AND r.status = ?"
            parameters.append(status)

        query += " ORDER BY r.created_at DESC"

        rows = connection.execute(
            query,
            parameters
        ).fetchall()

        return jsonify({
            "rounds": [dict(row) for row in rows]
        })

    except sqlite3.Error as error:
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()


# ==========================================
# CREATE INTERVIEW ROUND
# ==========================================

@placement_interview_bp.route(
    "/api/placement/interviews",
    methods=["POST"]
)
def create_interview_round():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}

    try:
        application_id = int(data.get("application_id"))
    except (TypeError, ValueError):
        return jsonify({"message": "Select a valid application."}), 400

    round_name = str(data.get("round_name", "")).strip()
    round_type = str(data.get("round_type", "")).strip()
    scheduled_at = str(data.get("scheduled_at", "")).strip()
    mode = str(data.get("mode", "Online")).strip()
    interviewer = str(data.get("interviewer", "")).strip()

    allowed_types = [
        "Aptitude",
        "Technical",
        "Coding",
        "Group Discussion",
        "HR",
        "Other"
    ]

    if not round_name:
        return jsonify({"message": "Round name is required."}), 400

    if round_type not in allowed_types:
        return jsonify({"message": "Invalid round type."}), 400

    if mode not in ["Online", "Offline", "Hybrid"]:
        return jsonify({"message": "Invalid interview mode."}), 400

    connection = get_connection()

    try:
        application = connection.execute("""
            SELECT id
            FROM placement_applications
            WHERE id = ?
        """, (application_id,)).fetchone()

        if not application:
            return jsonify({"message": "Application not found."}), 404

        cursor = connection.execute("""
            INSERT INTO placement_interview_rounds (
                application_id,
                round_name,
                round_type,
                scheduled_at,
                mode,
                interviewer
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            application_id,
            round_name,
            round_type,
            scheduled_at,
            mode,
            interviewer
        ))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Interview round created successfully.",
            "round_id": cursor.lastrowid
        }), 201

    except sqlite3.Error as error:
        connection.rollback()
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()


# ==========================================
# UPDATE INTERVIEW ROUND
# ==========================================

@placement_interview_bp.route(
    "/api/placement/interviews/<int:round_id>",
    methods=["PUT"]
)
def update_interview_round(round_id):

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}

    status = str(data.get("status", "Scheduled")).strip()
    result = str(data.get("result", "Pending")).strip()
    feedback = str(data.get("feedback", "")).strip()
    scheduled_at = str(data.get("scheduled_at", "")).strip()
    interviewer = str(data.get("interviewer", "")).strip()

    allowed_statuses = [
        "Scheduled",
        "Completed",
        "Rescheduled",
        "Cancelled"
    ]

    allowed_results = [
        "Pending",
        "Selected",
        "Rejected",
        "On Hold"
    ]

    if status not in allowed_statuses:
        return jsonify({"message": "Invalid round status."}), 400

    if result not in allowed_results:
        return jsonify({"message": "Invalid round result."}), 400

    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE placement_interview_rounds

            SET status = ?,
                result = ?,
                feedback = ?,
                scheduled_at = ?,
                interviewer = ?

            WHERE id = ?
        """, (
            status,
            result,
            feedback,
            scheduled_at,
            interviewer,
            round_id
        ))

        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({"message": "Round not found."}), 404

        return jsonify({
            "status": "success",
            "message": "Interview round updated successfully."
        })

    except sqlite3.Error as error:
        connection.rollback()
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()


# ==========================================
# DELETE INTERVIEW ROUND
# ==========================================

@placement_interview_bp.route(
    "/api/placement/interviews/<int:round_id>",
    methods=["DELETE"]
)
def delete_interview_round(round_id):

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        cursor = connection.execute("""
            DELETE FROM placement_interview_rounds
            WHERE id = ?
        """, (round_id,))

        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({"message": "Round not found."}), 404

        return jsonify({
            "status": "success",
            "message": "Interview round deleted successfully."
        })

    finally:
        connection.close()