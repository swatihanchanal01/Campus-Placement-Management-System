import os
import sqlite3
import csv
import io

from flask import (
    Blueprint,
    jsonify,
    session,
    send_from_directory,
    Response
)

placement_reports_bp = Blueprint(
    "placement_reports",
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


@placement_reports_bp.route("/placement/reports")
def reports_page():

    if not admin_required():
        return send_from_directory(
            FRONTEND_DIR,
            "placement-login.html"
        )

    return send_from_directory(
        FRONTEND_DIR,
        "placement-reports.html"
    )


# ==========================================
# OVERALL REPORTS
# ==========================================

@placement_reports_bp.route(
    "/api/placement/reports/overview"
)
def reports_overview():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        students = connection.execute("""
            SELECT COUNT(*) AS total
            FROM students
        """).fetchone()["total"]

        applications = connection.execute("""
            SELECT
                COUNT(*) AS total,

                COUNT(DISTINCT student_id) AS students_applied,

                SUM(CASE
                    WHEN LOWER(status) = 'selected'
                    THEN 1 ELSE 0 END) AS selected,

                SUM(CASE
                    WHEN LOWER(status) = 'rejected'
                    THEN 1 ELSE 0 END) AS rejected,

                SUM(CASE
                    WHEN LOWER(status) = 'shortlisted'
                    THEN 1 ELSE 0 END) AS shortlisted

            FROM placement_applications
        """).fetchone()

        selected_students = connection.execute("""
            SELECT COUNT(DISTINCT student_id) AS total
            FROM placement_applications
            WHERE LOWER(status) = 'selected'
        """).fetchone()["total"]

        placement_percentage = (
            (selected_students / students) * 100
            if students else 0
        )

        package_stats = connection.execute("""
            SELECT
                MAX(CAST(package AS REAL)) AS highest_package,
                AVG(CAST(package AS REAL)) AS average_package
            FROM placement_drives
            WHERE package IS NOT NULL
              AND TRIM(package) != ''
        """).fetchone()

        return jsonify({
            "total_students": students,
            "total_applications": applications["total"] or 0,
            "students_applied": applications["students_applied"] or 0,
            "selected": applications["selected"] or 0,
            "rejected": applications["rejected"] or 0,
            "shortlisted": applications["shortlisted"] or 0,
            "placed_students": selected_students,
            "placement_percentage": round(placement_percentage, 2),
            "highest_package": package_stats["highest_package"] or 0,
            "average_package": round(
                package_stats["average_package"] or 0,
                2
            )
        })

    except sqlite3.Error as error:
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()


# ==========================================
# DEPARTMENT-WISE REPORT
# ==========================================

@placement_reports_bp.route(
    "/api/placement/reports/departments"
)
def department_reports():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT
                dep.name AS department,

                COUNT(DISTINCT s.id) AS total_students,

                COUNT(DISTINCT CASE
                    WHEN a.id IS NOT NULL
                    THEN s.id END) AS students_applied,

                COUNT(DISTINCT CASE
                    WHEN LOWER(a.status) = 'selected'
                    THEN s.id END) AS placed_students

            FROM departments dep

            LEFT JOIN students s
                ON s.department_id = dep.id

            LEFT JOIN placement_applications a
                ON a.student_id = s.id

            GROUP BY dep.id, dep.name

            ORDER BY dep.name
        """).fetchall()

        result = []

        for row in rows:
            item = dict(row)

            total = item["total_students"] or 0
            placed = item["placed_students"] or 0

            item["placement_percentage"] = round(
                (placed / total) * 100 if total else 0,
                2
            )

            result.append(item)

        return jsonify({"departments": result})

    except sqlite3.Error as error:
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()


# ==========================================
# COMPANY-WISE REPORT
# ==========================================

@placement_reports_bp.route(
    "/api/placement/reports/companies"
)
def company_reports():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT
                d.company_name,

                COUNT(a.id) AS total_applications,

                SUM(CASE
                    WHEN LOWER(a.status) = 'selected'
                    THEN 1 ELSE 0 END) AS selected,

                SUM(CASE
                    WHEN LOWER(a.status) = 'rejected'
                    THEN 1 ELSE 0 END) AS rejected,

                SUM(CASE
                    WHEN LOWER(a.status) = 'shortlisted'
                    THEN 1 ELSE 0 END) AS shortlisted

            FROM placement_drives d

            LEFT JOIN placement_applications a
                ON a.drive_id = d.id

            GROUP BY d.id, d.company_name

            ORDER BY total_applications DESC
        """).fetchall()

        return jsonify({
            "companies": [dict(row) for row in rows]
        })

    except sqlite3.Error as error:
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()


# ==========================================
# RECRUITMENT ROUND REPORT
# ==========================================

@placement_reports_bp.route(
    "/api/placement/reports/rounds"
)
def round_reports():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        exists = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'placement_interview_rounds'
        """).fetchone()

        if not exists:
            return jsonify({"rounds": []})

        rows = connection.execute("""
            SELECT
                round_type,

                COUNT(*) AS total,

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

            GROUP BY round_type

            ORDER BY total DESC
        """).fetchall()

        return jsonify({
            "rounds": [dict(row) for row in rows]
        })

    except sqlite3.Error as error:
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()


# ==========================================
# DOWNLOAD APPLICATION REPORT CSV
# ==========================================

@placement_reports_bp.route(
    "/api/placement/reports/download"
)
def download_report():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT
                s.name AS student_name,
                s.usn,
                s.email,
                dep.name AS department,
                d.company_name,
                d.job_role,
                d.package,
                a.status,
                a.applied_at

            FROM placement_applications a

            JOIN students s
                ON a.student_id = s.id

            JOIN placement_drives d
                ON a.drive_id = d.id

            LEFT JOIN departments dep
                ON s.department_id = dep.id

            ORDER BY a.applied_at DESC
        """).fetchall()

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "Student Name",
            "USN",
            "Email",
            "Department",
            "Company",
            "Job Role",
            "Package",
            "Application Status",
            "Applied At"
        ])

        for row in rows:
            writer.writerow([
                row["student_name"],
                row["usn"],
                row["email"],
                row["department"],
                row["company_name"],
                row["job_role"],
                row["package"],
                row["status"],
                row["applied_at"]
            ])

        return Response(
            "\ufeff" + output.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-Disposition":
                    "attachment; filename=placement_report.csv"
            }
        )

    except sqlite3.Error as error:
        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()