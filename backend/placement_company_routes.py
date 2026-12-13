import os
import sqlite3

from flask import (
    Blueprint,
    jsonify,
    request,
    session,
    send_from_directory
)


placement_company_bp = Blueprint(
    "placement_company",
    __name__
)

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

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
# ADMIN AUTHENTICATION
# ==========================================

def admin_required():

    return "placement_admin_id" in session


# ==========================================
# INITIALIZE COMPANY TABLE
# ==========================================

def initialize_company_tables():

    connection = get_connection()

    try:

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

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)

        # Import companies from existing placement drives.
        # Existing company records are not overwritten.

        cursor.execute("""
            SELECT DISTINCT TRIM(company_name) AS company_name
            FROM placement_drives
            WHERE company_name IS NOT NULL
              AND TRIM(company_name) != ''
        """)

        existing_companies = cursor.fetchall()

        for company in existing_companies:

            cursor.execute("""
                INSERT OR IGNORE INTO companies (
                    company_name,
                    status
                )
                VALUES (?, 'Active')
            """, (company["company_name"],))

        connection.commit()

    finally:

        connection.close()


# ==========================================
# COMPANY MANAGEMENT PAGE
# ==========================================

@placement_company_bp.route("/placement/companies")
def placement_companies_page():

    if not admin_required():

        return send_from_directory(
            FRONTEND_DIR,
            "placement-login.html"
        )

    return send_from_directory(
        FRONTEND_DIR,
        "placement-companies.html"
    )


# ==========================================
# GET ALL COMPANIES
# ==========================================

@placement_company_bp.route(
    "/api/placement/companies",
    methods=["GET"]
)
def get_companies():

    if not admin_required():

        return jsonify({
            "success": False,
            "message": "Unauthorized access"
        }), 401

    connection = get_connection()

    try:

        cursor = connection.cursor()

        search = request.args.get("search", "").strip()
        status = request.args.get("status", "").strip()

        query = """
            SELECT
                c.id,
                c.company_name,
                c.industry,
                c.website,
                c.contact_person,
                c.email,
                c.phone,
                c.location,
                c.description,
                c.status,
                c.created_at,

                COUNT(DISTINCT pd.id) AS total_drives

            FROM companies c

            LEFT JOIN placement_drives pd
                ON LOWER(TRIM(pd.company_name))
                 = LOWER(TRIM(c.company_name))

            WHERE 1 = 1
        """

        parameters = []

        if search:

            query += """
                AND (
                    c.company_name LIKE ?
                    OR c.industry LIKE ?
                    OR c.location LIKE ?
                    OR c.contact_person LIKE ?
                    OR c.email LIKE ?
                )
            """

            value = f"%{search}%"

            parameters.extend([
                value,
                value,
                value,
                value,
                value
            ])

        if status:

            query += """
                AND c.status = ?
            """

            parameters.append(status)

        query += """
            GROUP BY c.id
            ORDER BY c.company_name COLLATE NOCASE ASC
        """

        cursor.execute(query, parameters)

        companies = [
            dict(row)
            for row in cursor.fetchall()
        ]

        return jsonify({
            "success": True,
            "companies": companies
        })

    except sqlite3.Error as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500

    finally:

        connection.close()


# ==========================================
# COMPANY STATISTICS
# ==========================================

@placement_company_bp.route(
    "/api/placement/company-stats",
    methods=["GET"]
)
def get_company_stats():

    if not admin_required():

        return jsonify({
            "success": False,
            "message": "Unauthorized access"
        }), 401

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM companies
        """)

        total_companies = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM companies
            WHERE status = 'Active'
        """)

        active_companies = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM companies
            WHERE status = 'Inactive'
        """)

        inactive_companies = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(DISTINCT c.id) AS total

            FROM companies c

            INNER JOIN placement_drives pd
                ON LOWER(TRIM(pd.company_name))
                 = LOWER(TRIM(c.company_name))
        """)

        companies_with_drives = cursor.fetchone()["total"]

        return jsonify({

            "success": True,

            "stats": {
                "total_companies": total_companies,
                "active_companies": active_companies,
                "inactive_companies": inactive_companies,
                "companies_with_drives": companies_with_drives
            }

        })

    except sqlite3.Error as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500

    finally:

        connection.close()


# ==========================================
# ADD OR UPDATE COMPANY
# ==========================================

@placement_company_bp.route(
    "/api/placement/companies",
    methods=["POST"]
)
def add_company():

    if not admin_required():

        return jsonify({
            "success": False,
            "message": "Unauthorized access"
        }), 401

    data = request.get_json(silent=True) or {}

    company_name = str(
        data.get("company_name") or ""
    ).strip()

    if not company_name:

        return jsonify({
            "success": False,
            "message": "Company name is required."
        }), 400

    industry = str(data.get("industry") or "").strip()
    website = str(data.get("website") or "").strip()
    contact_person = str(data.get("contact_person") or "").strip()
    email = str(data.get("email") or "").strip()
    phone = str(data.get("phone") or "").strip()
    location = str(data.get("location") or "").strip()
    description = str(data.get("description") or "").strip()
    status = data.get("status", "Active")

    if status not in ["Active", "Inactive"]:

        return jsonify({
            "success": False,
            "message": "Invalid company status."
        }), 400

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT id
            FROM companies
            WHERE LOWER(TRIM(company_name)) =
                  LOWER(TRIM(?))
        """, (company_name,))

        existing = cursor.fetchone()

        if existing:

            # Update existing company.
            # Preserve old information if a field is left blank.

            cursor.execute("""
                UPDATE companies

                SET
                    industry = CASE
                        WHEN ? != '' THEN ?
                        ELSE industry
                    END,

                    website = CASE
                        WHEN ? != '' THEN ?
                        ELSE website
                    END,

                    contact_person = CASE
                        WHEN ? != '' THEN ?
                        ELSE contact_person
                    END,

                    email = CASE
                        WHEN ? != '' THEN ?
                        ELSE email
                    END,

                    phone = CASE
                        WHEN ? != '' THEN ?
                        ELSE phone
                    END,

                    location = CASE
                        WHEN ? != '' THEN ?
                        ELSE location
                    END,

                    description = CASE
                        WHEN ? != '' THEN ?
                        ELSE description
                    END,

                    status = ?

                WHERE id = ?

            """, (
                industry, industry,
                website, website,
                contact_person, contact_person,
                email, email,
                phone, phone,
                location, location,
                description, description,
                status,
                existing["id"]
            ))

            message = "Existing company information updated successfully."

        else:

            cursor.execute("""
                INSERT INTO companies (
                    company_name,
                    industry,
                    website,
                    contact_person,
                    email,
                    phone,
                    location,
                    description,
                    status
                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

            """, (
                company_name,
                industry,
                website,
                contact_person,
                email,
                phone,
                location,
                description,
                status
            ))

            message = "Company added successfully."

        connection.commit()

        return jsonify({
            "success": True,
            "message": message
        })

    except sqlite3.Error as error:

        connection.rollback()

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500

    finally:

        connection.close()


# ==========================================
# UPDATE COMPANY
# ==========================================

@placement_company_bp.route(
    "/api/placement/companies/<int:company_id>",
    methods=["PUT"]
)
def update_company(company_id):

    if not admin_required():

        return jsonify({
            "success": False,
            "message": "Unauthorized access"
        }), 401

    data = request.get_json(silent=True) or {}

    company_name = str(
        data.get("company_name") or ""
    ).strip()

    if not company_name:

        return jsonify({
            "success": False,
            "message": "Company name is required."
        }), 400

    status = data.get("status", "Active")

    if status not in ["Active", "Inactive"]:

        return jsonify({
            "success": False,
            "message": "Invalid company status."
        }), 400

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            UPDATE companies

            SET
                company_name = ?,
                industry = ?,
                website = ?,
                contact_person = ?,
                email = ?,
                phone = ?,
                location = ?,
                description = ?,
                status = ?

            WHERE id = ?

        """, (
            company_name,
            data.get("industry", ""),
            data.get("website", ""),
            data.get("contact_person", ""),
            data.get("email", ""),
            data.get("phone", ""),
            data.get("location", ""),
            data.get("description", ""),
            status,
            company_id
        ))

        if cursor.rowcount == 0:

            return jsonify({
                "success": False,
                "message": "Company not found."
            }), 404

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Company updated successfully."
        })

    except sqlite3.IntegrityError:

        connection.rollback()

        return jsonify({
            "success": False,
            "message": "Another company already uses this name."
        }), 409

    except sqlite3.Error as error:

        connection.rollback()

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500

    finally:

        connection.close()


# ==========================================
# DELETE COMPANY
# ==========================================

@placement_company_bp.route(
    "/api/placement/companies/<int:company_id>",
    methods=["DELETE"]
)
def delete_company(company_id):

    if not admin_required():

        return jsonify({
            "success": False,
            "message": "Unauthorized access"
        }), 401

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT company_name
            FROM companies
            WHERE id = ?
        """, (company_id,))

        company = cursor.fetchone()

        if not company:

            return jsonify({
                "success": False,
                "message": "Company not found."
            }), 404

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM placement_drives
            WHERE LOWER(TRIM(company_name))
                = LOWER(TRIM(?))
        """, (company["company_name"],))

        drive_count = cursor.fetchone()["total"]

        if drive_count > 0:

            return jsonify({
                "success": False,
                "message": (
                    "This company has placement drives. "
                    "It cannot be deleted. You can mark it inactive instead."
                )
            }), 400

        cursor.execute("""
            DELETE FROM companies
            WHERE id = ?
        """, (company_id,))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Company deleted successfully."
        })

    except sqlite3.Error as error:

        connection.rollback()

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500

    finally:

        connection.close()


# ==========================================
# VIEW COMPANY DETAILS
# ==========================================

@placement_company_bp.route(
    "/api/placement/companies/<int:company_id>",
    methods=["GET"]
)
def get_company_details(company_id):

    if not admin_required():

        return jsonify({
            "success": False,
            "message": "Unauthorized access"
        }), 401

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM companies
            WHERE id = ?
        """, (company_id,))

        company = cursor.fetchone()

        if not company:

            return jsonify({
                "success": False,
                "message": "Company not found."
            }), 404

        company_data = dict(company)

        cursor.execute("""
            SELECT
                id,
                job_role,
                location,
                package,
                min_cgpa,
                min_semester,
                application_deadline

            FROM placement_drives

            WHERE LOWER(TRIM(company_name))
                = LOWER(TRIM(?))

            ORDER BY created_at DESC

        """, (company["company_name"],))

        drives = [
            dict(row)
            for row in cursor.fetchall()
        ]

        return jsonify({

            "success": True,

            "company": company_data,

            "drives": drives

        })

    except sqlite3.Error as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500

    finally:

        connection.close()