import os
import sqlite3
from datetime import date, datetime

from flask import Blueprint, request, jsonify, session, send_from_directory


placement_drive_admin_bp = Blueprint("placement_drive_admin", __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "placement.db")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


# ==================================================
# DATABASE CONNECTION
# ==================================================

def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# ==================================================
# PLACEMENT ADMIN AUTHENTICATION
# ==================================================

def admin_required():
    return "placement_admin_id" in session


# ==================================================
# DATABASE INITIALIZATION
# ==================================================

def initialize_drive_management():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL UNIQUE,
            industry TEXT,
            website TEXT,
            contact_person TEXT,
            email TEXT,
            phone TEXT,
            location TEXT,
            description TEXT,
            status TEXT DEFAULT 'Active',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS placement_drives (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            job_role TEXT NOT NULL,
            job_description TEXT NOT NULL,
            location TEXT NOT NULL,
            package TEXT NOT NULL,
            min_cgpa REAL NOT NULL DEFAULT 0,
            eligible_departments TEXT NOT NULL DEFAULT 'ALL',
            min_semester INTEGER NOT NULL DEFAULT 1,
            application_deadline TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("PRAGMA table_info(placement_drives)")
    columns = [row["name"] for row in cursor.fetchall()]

    if "drive_date" not in columns:
        cursor.execute("""
            ALTER TABLE placement_drives
            ADD COLUMN drive_date TEXT
        """)

    connection.commit()
    connection.close()


# ==================================================
# VALIDATION HELPERS
# ==================================================

ALLOWED_DEPARTMENTS = {
    "CSE", "ISE", "ECE", "EEE", "ME", "CE", "AIML", "ALL"
}


def valid_date(value):

    if not value:
        return False

    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def calculate_drive_status(drive):

    today = date.today().isoformat()

    if drive["application_deadline"] < today:
        return "Expired"

    if drive["drive_date"] and drive["drive_date"] > today:
        return "Upcoming"

    return "Open"


def validate_drive(data):

    required_fields = [
        "company_name",
        "job_role",
        "job_description",
        "location",
        "package",
        "application_deadline"
    ]

    for field in required_fields:
        if not str(data.get(field, "")).strip():
            return False, f"{field.replace('_', ' ').title()} is required."

    try:
        min_cgpa = float(data.get("min_cgpa", 0))

        if not 0 <= min_cgpa <= 10:
            return False, "Minimum CGPA must be between 0 and 10."

    except (ValueError, TypeError):
        return False, "Invalid minimum CGPA."

    try:
        min_semester = int(data.get("min_semester", 1))

        if not 1 <= min_semester <= 8:
            return False, "Minimum semester must be between 1 and 8."

    except (ValueError, TypeError):
        return False, "Invalid semester."

    if not valid_date(data.get("application_deadline")):
        return False, "Invalid application deadline."

    drive_date = data.get("drive_date", "")

    if drive_date and not valid_date(drive_date):
        return False, "Invalid drive date."

    departments = data.get("eligible_departments", [])

    if isinstance(departments, str):
        departments = [
            item.strip().upper()
            for item in departments.split(",")
            if item.strip()
        ]

    departments = [str(item).strip().upper() for item in departments]

    if not departments:
        return False, "Select at least one eligible department."

    if any(item not in ALLOWED_DEPARTMENTS for item in departments):
        return False, "Invalid department selected."

    if "ALL" in departments:
        departments = ["ALL"]

    data["eligible_departments"] = ",".join(departments)
    data["min_cgpa"] = min_cgpa
    data["min_semester"] = min_semester
    data["drive_date"] = drive_date

    return True, "Valid"


# ==================================================
# CHECK COMPANY
# ==================================================

def company_exists(connection, company_name):

    cursor = connection.cursor()

    cursor.execute("""
        SELECT company_name
        FROM companies
        WHERE company_name = ?
        AND status = 'Active'
    """, (company_name,))

    return cursor.fetchone() is not None


# ==================================================
# PLACEMENT DRIVE PAGE
# ==================================================

@placement_drive_admin_bp.route("/placement/drives")
def placement_drive_management_page():

    if not admin_required():
        return send_from_directory(FRONTEND_DIR, "placement-login.html")

    return send_from_directory(
        FRONTEND_DIR,
        "placement-drives-admin.html"
    )


# ==================================================
# COMPANY OPTIONS
# ==================================================

@placement_drive_admin_bp.route(
    "/api/placement/drive-company-options",
    methods=["GET"]
)
def drive_company_options():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT company_name
        FROM companies
        WHERE status = 'Active'
        ORDER BY company_name
    """)

    companies = [row["company_name"] for row in cursor.fetchall()]

    connection.close()

    return jsonify({"companies": companies})


# ==================================================
# DRIVE STATISTICS
# ==================================================

@placement_drive_admin_bp.route(
    "/api/placement/drive-stats",
    methods=["GET"]
)
def placement_drive_stats():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM placement_drives")
    drives = cursor.fetchall()

    total_drives = len(drives)
    open_drives = 0
    upcoming_drives = 0
    expired_drives = 0

    for drive in drives:

        status = calculate_drive_status(drive)

        if status == "Open":
            open_drives += 1
        elif status == "Upcoming":
            upcoming_drives += 1
        else:
            expired_drives += 1

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM placement_applications
    """)

    row = cursor.fetchone()
    total_applications = row["total"] if row else 0

    connection.close()

    return jsonify({
        "total_drives": total_drives,
        "open_drives": open_drives,
        "upcoming_drives": upcoming_drives,
        "expired_drives": expired_drives,
        "total_applications": total_applications
    })


# ==================================================
# GET ALL DRIVES
# ==================================================

@placement_drive_admin_bp.route(
    "/api/placement/drives",
    methods=["GET"]
)
def get_admin_drives():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    search = request.args.get("search", "").strip().lower()
    status_filter = request.args.get("status", "").strip()

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            d.*,
            COUNT(a.id) AS application_count
        FROM placement_drives d
        LEFT JOIN placement_applications a
            ON d.id = a.drive_id
        GROUP BY d.id
        ORDER BY d.id DESC
    """)

    drives = []

    for row in cursor.fetchall():

        drive = dict(row)
        status = calculate_drive_status(drive)

        if search:
            searchable = (
                drive["company_name"] + " " +
                drive["job_role"] + " " +
                drive["location"]
            ).lower()

            if search not in searchable:
                continue

        if status_filter and status_filter != "All":
            if status != status_filter:
                continue

        drive["status"] = status

        drives.append(drive)

    connection.close()

    return jsonify({"drives": drives})


# ==================================================
# GET SINGLE DRIVE AND APPLICATIONS
# ==================================================

@placement_drive_admin_bp.route(
    "/api/placement/drives/<int:drive_id>",
    methods=["GET"]
)
def get_single_admin_drive(drive_id):

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            d.*,
            COUNT(a.id) AS application_count
        FROM placement_drives d
        LEFT JOIN placement_applications a
            ON d.id = a.drive_id
        WHERE d.id = ?
        GROUP BY d.id
    """, (drive_id,))

    drive = cursor.fetchone()

    if not drive:
        connection.close()
        return jsonify({"message": "Drive not found."}), 404

    cursor.execute("""
        SELECT
            a.id,
            a.status,
            a.applied_at,
            s.name,
            s.usn,
            s.cgpa,
            dep.name AS department
        FROM placement_applications a
        JOIN students s ON a.student_id = s.id
        LEFT JOIN departments dep
            ON s.department_id = dep.id
        WHERE a.drive_id = ?
        ORDER BY a.applied_at DESC
    """, (drive_id,))

    applications = [
        dict(row) for row in cursor.fetchall()
    ]

    connection.close()

    return jsonify({
        "drive": dict(drive),
        "applications": applications
    })


# ==================================================
# ADD PLACEMENT DRIVE
# ==================================================

@placement_drive_admin_bp.route(
    "/api/placement/drives",
    methods=["POST"]
)
def add_placement_drive():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}

    valid, message = validate_drive(data)

    if not valid:
        return jsonify({"message": message}), 400

    connection = get_connection()
    cursor = connection.cursor()

    if not company_exists(connection, data["company_name"]):
        connection.close()
        return jsonify({
            "message": "Select an active company from Company Management."
        }), 400

    cursor.execute("""
        INSERT INTO placement_drives (
            company_name,
            job_role,
            job_description,
            location,
            package,
            min_cgpa,
            eligible_departments,
            min_semester,
            application_deadline,
            drive_date
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["company_name"],
        data["job_role"],
        data["job_description"],
        data["location"],
        data["package"],
        data["min_cgpa"],
        data["eligible_departments"],
        data["min_semester"],
        data["application_deadline"],
        data["drive_date"]
    ))

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Placement drive added successfully."
    }), 201


# ==================================================
# UPDATE PLACEMENT DRIVE
# ==================================================

@placement_drive_admin_bp.route(
    "/api/placement/drives/<int:drive_id>",
    methods=["PUT"]
)
def update_placement_drive(drive_id):

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}

    valid, message = validate_drive(data)

    if not valid:
        return jsonify({"message": message}), 400

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id
        FROM placement_drives
        WHERE id = ?
    """, (drive_id,))

    if not cursor.fetchone():
        connection.close()
        return jsonify({"message": "Drive not found."}), 404

    if not company_exists(connection, data["company_name"]):
        connection.close()
        return jsonify({
            "message": "Select an active company from Company Management."
        }), 400

    cursor.execute("""
        UPDATE placement_drives
        SET
            company_name = ?,
            job_role = ?,
            job_description = ?,
            location = ?,
            package = ?,
            min_cgpa = ?,
            eligible_departments = ?,
            min_semester = ?,
            application_deadline = ?,
            drive_date = ?
        WHERE id = ?
    """, (
        data["company_name"],
        data["job_role"],
        data["job_description"],
        data["location"],
        data["package"],
        data["min_cgpa"],
        data["eligible_departments"],
        data["min_semester"],
        data["application_deadline"],
        data["drive_date"],
        drive_id
    ))

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Placement drive updated successfully."
    })


# ==================================================
# DELETE PLACEMENT DRIVE
# ==================================================

@placement_drive_admin_bp.route(
    "/api/placement/drives/<int:drive_id>",
    methods=["DELETE"]
)
def delete_placement_drive(drive_id):

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id
        FROM placement_drives
        WHERE id = ?
    """, (drive_id,))

    if not cursor.fetchone():
        connection.close()
        return jsonify({"message": "Drive not found."}), 404

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM placement_applications
        WHERE drive_id = ?
    """, (drive_id,))

    application_count = cursor.fetchone()["total"]

    if application_count > 0:
        connection.close()

        return jsonify({
            "message": (
                "This drive has student applications and cannot be deleted. "
                "Keep the drive record for application history."
            )
        }), 400

    cursor.execute("""
        DELETE FROM placement_drives
        WHERE id = ?
    """, (drive_id,))

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Placement drive deleted successfully."
    })