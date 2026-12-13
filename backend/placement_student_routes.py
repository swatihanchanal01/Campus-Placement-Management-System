import os
import sqlite3

from flask import (
    Blueprint,
    jsonify,
    request,
    session,
    send_from_directory
)


placement_student_bp = Blueprint("placement_student", __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "placement.db")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    return connection


# ==========================================
# PLACEMENT ADMIN AUTHENTICATION
# ==========================================

def admin_required():

    return "placement_admin_id" in session


# ==========================================
# CHECK STUDENT ELIGIBILITY
# ==========================================

def get_eligible_drives(student, drives):

    eligible_count = 0

    for drive in drives:

        # CGPA requirement
        min_cgpa = drive["min_cgpa"] or 0

        if (student["cgpa"] or 0) < min_cgpa:
            continue

        # Department requirement
        allowed_departments = (
            drive["eligible_departments"] or "ALL"
        )

        allowed_departments = [
            item.strip().upper()
            for item in allowed_departments.split(",")
        ]

        student_department = (
            student["department_code"] or ""
        ).upper()

        if (
            "ALL" not in allowed_departments
            and student_department not in allowed_departments
        ):
            continue

        # Semester requirement
        min_semester = drive["min_semester"] or 0

        student_semester = (
            student["semester_number"] or 0
        )

        if student_semester < min_semester:
            continue

        eligible_count += 1

    return eligible_count


# ==========================================
# STUDENT PAGE
# ==========================================

@placement_student_bp.route("/placement/students")
def placement_students_page():

    if not admin_required():
        return send_from_directory(
            FRONTEND_DIR,
            "placement-login.html"
        )

    return send_from_directory(
        FRONTEND_DIR,
        "placement-students.html"
    )


# ==========================================
# STUDENT MANAGEMENT API
# ==========================================

@placement_student_bp.route("/api/placement/students")
def get_placement_students():

    if not admin_required():

        return jsonify({
            "success": False,
            "message": "Unauthorized access"
        }), 401

    connection = get_connection()

    try:

        cursor = connection.cursor()

        search = request.args.get("search", "").strip()
        department = request.args.get("department", "").strip()
        semester = request.args.get("semester", "").strip()
        eligibility = request.args.get("eligibility", "").strip()

        # Get placement drives
        cursor.execute("""
            SELECT
                min_cgpa,
                eligible_departments,
                min_semester
            FROM placement_drives
        """)

        drives = cursor.fetchall()

        # Get students
        query = """
            SELECT
                s.id,
                s.name,
                s.email,
                s.usn,
                s.phone,
                s.cgpa,

                d.name AS department_name,
                d.code AS department_code,

                sem.semester_number,
                sem.semester_name

            FROM students s

            LEFT JOIN departments d
                ON s.department_id = d.id

            LEFT JOIN semesters sem
                ON s.semester_id = sem.id

            WHERE 1 = 1
        """

        parameters = []

        if search:

            query += """
                AND (
                    s.name LIKE ?
                    OR s.usn LIKE ?
                    OR s.email LIKE ?
                )
            """

            search_value = f"%{search}%"

            parameters.extend([
                search_value,
                search_value,
                search_value
            ])

        if department:

            query += """
                AND d.code = ?
            """

            parameters.append(department)

        if semester:

            query += """
                AND sem.semester_number = ?
            """

            parameters.append(semester)

        query += " ORDER BY s.name COLLATE NOCASE ASC"

        cursor.execute(query, parameters)

        student_rows = cursor.fetchall()

        students = []

        for row in student_rows:

            student = dict(row)

            eligible_drives = get_eligible_drives(
                student,
                drives
            )

            student["eligible_drives"] = eligible_drives

            student["eligibility"] = (
                "Eligible" if eligible_drives > 0
                else "Not Eligible"
            )

            if (
                eligibility
                and eligibility != student["eligibility"]
            ):
                continue

            students.append(student)

        # Department statistics
        cursor.execute("""
            SELECT
                d.name AS department,
                d.code AS code,
                COUNT(s.id) AS total

            FROM departments d

            LEFT JOIN students s
                ON d.id = s.department_id

            GROUP BY d.id, d.name, d.code

            ORDER BY total DESC
        """)

        department_stats = [
            dict(row)
            for row in cursor.fetchall()
        ]

        # Semester statistics
        cursor.execute("""
            SELECT
                sem.semester_number,
                sem.semester_name,
                COUNT(s.id) AS total

            FROM semesters sem

            LEFT JOIN students s
                ON sem.id = s.semester_id

            GROUP BY
                sem.id,
                sem.semester_number,
                sem.semester_name

            ORDER BY sem.semester_number
        """)

        semester_stats = [
            dict(row)
            for row in cursor.fetchall()
        ]

        # Overall statistics
        total_students = len(
            [
                student for student in students
                if True
            ]
        )

        # Get unfiltered student records for overall statistics
        cursor.execute("""
            SELECT
                s.id,
                s.cgpa,
                d.code AS department_code,
                sem.semester_number

            FROM students s

            LEFT JOIN departments d
                ON s.department_id = d.id

            LEFT JOIN semesters sem
                ON s.semester_id = sem.id
        """)

        all_students = cursor.fetchall()

        eligible_count = 0
        total_cgpa = 0
        cgpa_count = 0

        for student in all_students:

            student_data = dict(student)

            if get_eligible_drives(
                student_data,
                drives
            ) > 0:

                eligible_count += 1

            if student["cgpa"] is not None:

                total_cgpa += student["cgpa"]
                cgpa_count += 1

        total_registered = len(all_students)

        average_cgpa = (
            round(total_cgpa / cgpa_count, 2)
            if cgpa_count > 0 else 0
        )

        return jsonify({

            "success": True,

            "stats": {
                "total_students": total_registered,
                "eligible_students": eligible_count,
                "not_eligible_students": (
                    total_registered - eligible_count
                ),
                "average_cgpa": average_cgpa
            },

            "students": students,

            "departments": department_stats,

            "semesters": semester_stats

        })

    except sqlite3.Error as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500

    finally:

        connection.close()


# ==========================================
# INDIVIDUAL STUDENT DETAILS
# ==========================================

@placement_student_bp.route(
    "/api/placement/students/<int:student_id>"
)
def get_placement_student_details(student_id):

    if not admin_required():

        return jsonify({
            "success": False,
            "message": "Unauthorized access"
        }), 401

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                s.id,
                s.name,
                s.email,
                s.usn,
                s.phone,
                s.cgpa,

                d.name AS department_name,
                d.code AS department_code,

                sem.semester_number,
                sem.semester_name

            FROM students s

            LEFT JOIN departments d
                ON s.department_id = d.id

            LEFT JOIN semesters sem
                ON s.semester_id = sem.id

            WHERE s.id = ?
        """, (student_id,))

        student = cursor.fetchone()

        if not student:

            return jsonify({
                "success": False,
                "message": "Student not found"
            }), 404

        student_data = dict(student)

        cursor.execute("""
            SELECT
                pd.company_name,
                pd.job_role,
                pa.status,
                pa.applied_at

            FROM placement_applications pa

            LEFT JOIN placement_drives pd
                ON pa.drive_id = pd.id

            WHERE pa.student_id = ?

            ORDER BY pa.applied_at DESC
        """, (student_id,))

        applications = [
            dict(row)
            for row in cursor.fetchall()
        ]

        return jsonify({

            "success": True,

            "student": student_data,

            "applications": applications

        })

    except sqlite3.Error as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500

    finally:

        connection.close()