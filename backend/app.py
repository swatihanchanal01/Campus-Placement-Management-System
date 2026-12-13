import os
import re
import json
import sqlite3
import uuid
import io
import zipfile

from werkzeug.utils import secure_filename
from flask import send_file

from flask import (
    Flask, request, jsonify, session,
    render_template, send_from_directory
)

from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

app = Flask(
    __name__,
    template_folder=os.path.join(FRONTEND_DIR, "templates"),
    static_folder=FRONTEND_DIR,
    static_url_path="/frontend"
)


# ==========================================
# 2. SECURITY CONFIGURATION
# ==========================================

SECRET_KEY = os.environ.get("FLASK_SECRET_KEY")

if not SECRET_KEY:
    SECRET_KEY = "local-development-only-secret"

app.secret_key = SECRET_KEY

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get(
        "COOKIE_SECURE", "false"
    ).lower() == "true"
)


# ==========================================
# 3. BLUEPRINT IMPORTS
# ==========================================

from backend.placement_routes import (
    placement_bp,
    initialize_placement_tables
)

from backend.analytics_routes import analytics_bp

from backend.notification_routes import (
    notification_bp,
    initialize_notification_tables
)

from backend.placement_auth import (
    placement_auth_bp,
    initialize_placement_auth
)

from backend.placement_dashboard_routes import placement_dashboard_bp
from backend.placement_student_routes import placement_student_bp

from backend.placement_company_routes import (
    placement_company_bp,
    initialize_company_tables
)

from backend.placement_drive_management import (
    placement_drive_admin_bp,
    initialize_drive_management
)

from backend.placement_application_management import (
    placement_application_admin_bp
)

from backend.placement_assessment_routes import (
    placement_assessment_bp,
    initialize_assessment_tables
)

from backend.placement_interview_routes import (
    placement_interview_bp,
    initialize_interview_tables
)

from backend.placement_reports_routes import (
    placement_reports_bp
)


# ==========================================
# 4. REGISTER BLUEPRINTS
# ==========================================

app.register_blueprint(placement_bp)
app.register_blueprint(notification_bp)
app.register_blueprint(analytics_bp)
app.register_blueprint(placement_auth_bp)
app.register_blueprint(placement_dashboard_bp)
app.register_blueprint(placement_student_bp)
app.register_blueprint(placement_company_bp)

app.register_blueprint(placement_drive_admin_bp)
app.register_blueprint(placement_application_admin_bp)
app.register_blueprint(placement_assessment_bp)
app.register_blueprint(placement_interview_bp)
app.register_blueprint(placement_reports_bp)


# ==========================================
# 5. CORS CONFIGURATION
# ==========================================

CORS(app, supports_credentials=True)


# ==========================================
# 6. DATABASE CONFIGURATION
# ==========================================

DB_PATH = os.path.join(BASE_DIR, "placement.db")


# ==========================================
# 7. RESUME UPLOAD CONFIGURATION
# ==========================================

RESUME_FOLDER = os.path.join(
    BASE_DIR,
    "uploads",
    "resumes"
)

os.makedirs(RESUME_FOLDER, exist_ok=True)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_RESUME_EXTENSIONS = {"pdf", "docx"}


# ==========================================
# 8. DATABASE CONNECTION
# ==========================================

def get_db_connection():

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    return connection


# ==========================================
# 9. CREATE STUDENT PROFILE TABLE
# ==========================================

def initialize_profile_database():

    initialize_notification_tables()
    initialize_placement_tables()
    initialize_company_tables()
    initialize_placement_auth()
    initialize_drive_management()
    initialize_assessment_tables()
    initialize_interview_tables()

    connection = get_db_connection()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS student_profiles (
                student_id INTEGER PRIMARY KEY,
                about TEXT DEFAULT '',
                technical_skills TEXT DEFAULT '[]',
                soft_skills TEXT DEFAULT '[]',
                projects TEXT DEFAULT '[]',
                certifications TEXT DEFAULT '[]',
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students(id)
            )
        """)

        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(student_profiles)"
            ).fetchall()
        ]

        if "internship" not in columns:

            connection.execute("""
                ALTER TABLE student_profiles
                ADD COLUMN internship TEXT DEFAULT ''
            """)

        if "career_interest" not in columns:

            connection.execute("""
                ALTER TABLE student_profiles
                ADD COLUMN career_interest TEXT DEFAULT ''
            """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS student_resumes (
                student_id INTEGER PRIMARY KEY,
                original_filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL,
                uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students(id)
            )
        """)

        connection.commit()

    finally:
        connection.close()


# ==========================================
# 10. FRONTEND PAGE ROUTES
# ==========================================

@app.route("/")
def home():

    return render_template("index.html")


@app.route("/student/login")
def student_login():

    return send_from_directory(FRONTEND_DIR, "login.html")


@app.route("/student/register")
def student_register():

    return send_from_directory(FRONTEND_DIR, "register.html")


# ==========================================
# 11. STUDENT DASHBOARD ROUTE
# ==========================================

@app.route("/student/dashboard")
def student_dashboard():

    if not session.get("student_id"):

        return send_from_directory(FRONTEND_DIR, "login.html")

    return send_from_directory(FRONTEND_DIR, "dashboard.html")


@app.route("/student/profile")
def student_profile():

    if not session.get("student_id"):

        return send_from_directory(FRONTEND_DIR, "login.html")

    return send_from_directory(FRONTEND_DIR, "profile.html")


@app.route("/student/settings")
def student_settings():

    if "student_id" not in session:

        return send_from_directory(FRONTEND_DIR, "login.html")

    return send_from_directory(FRONTEND_DIR, "settings.html")


# ==========================================
# 12. HEALTH CHECK API
# ==========================================

@app.route("/health")
def health():

    return jsonify({
        "status": "success",
        "message": "Backend is running!"
    })


# ==========================================
# 13. DEPARTMENTS API
# ==========================================

@app.route("/api/departments", methods=["GET"])
def get_departments():

    connection = get_db_connection()

    try:

        departments = connection.execute("""
            SELECT id, code, name
            FROM departments
            ORDER BY code
        """).fetchall()

        return jsonify([dict(row) for row in departments])

    except sqlite3.Error as error:

        return jsonify({"message": str(error)}), 500

    finally:

        connection.close()


# ==========================================
# 14. SEMESTERS API
# ==========================================

@app.route("/api/semesters", methods=["GET"])
def get_semesters():

    connection = get_db_connection()

    try:

        semesters = connection.execute("""
            SELECT id, semester_number, semester_name
            FROM semesters
            ORDER BY semester_number
        """).fetchall()

        return jsonify([dict(row) for row in semesters])

    except sqlite3.Error as error:

        return jsonify({"message": str(error)}), 500

    finally:

        connection.close()


# ==========================================
# 15. STUDENT REGISTRATION API
# ==========================================

@app.route("/api/register", methods=["POST"])
def register_student():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    usn = str(data.get("usn", "")).strip().upper()
    email = str(data.get("email", "")).strip().lower()
    phone = str(data.get("phone", "")).strip()
    password = str(data.get("password", ""))

    cgpa_value = data.get("cgpa")
    department_id = data.get("department_id")
    semester_id = data.get("semester_id")

    if not all([
        name, usn, email, phone, password,
        cgpa_value, department_id, semester_id
    ]):

        return jsonify({
            "message": "Please fill in all required fields."
        }), 400

    if not re.fullmatch(
        r"[1-9]BL\d{2}(CS|IS|EC|EE|ME|CV|AI)\d{3}",
        usn
    ):

        return jsonify({
            "message": "Please enter a valid USN."
        }), 400

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):

        return jsonify({
            "message": "Please enter a valid email."
        }), 400

    if not re.fullmatch(r"[6-9]\d{9}", phone):

        return jsonify({
            "message": "Please enter a valid phone number."
        }), 400

    if len(password) < 8:

        return jsonify({
            "message": "Password must contain at least 8 characters."
        }), 400

    try:

        cgpa = float(cgpa_value)
        department_id = int(department_id)
        semester_id = int(semester_id)

        if not 0 <= cgpa <= 10:
            raise ValueError()

    except (ValueError, TypeError):

        return jsonify({
            "message": "Invalid academic details."
        }), 400

    connection = get_db_connection()

    try:

        existing = connection.execute("""
            SELECT id FROM students
            WHERE usn = ? OR email = ?
        """, (usn, email)).fetchone()

        if existing:

            return jsonify({
                "message": "This USN or email is already registered."
            }), 409

        hashed_password = generate_password_hash(password)

        connection.execute("""
            INSERT INTO students
            (name, email, password, usn, phone,
             department_id, semester_id, cgpa)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name, email, hashed_password, usn, phone,
            department_id, semester_id, cgpa
        ))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Registration completed successfully!"
        }), 201

    except sqlite3.Error as error:

        connection.rollback()

        return jsonify({
            "message": str(error)
        }), 500

    finally:

        connection.close()


# ==========================================
# 16. STUDENT LOGIN API
# ==========================================

@app.route("/api/login", methods=["POST"])
def login_student():

    data = request.get_json(silent=True) or {}

    login_id = str(data.get("loginId", "")).strip()
    password = str(data.get("password", ""))

    if not login_id or not password:

        return jsonify({
            "message": "Enter your USN/email and password."
        }), 400

    connection = get_db_connection()

    try:

        student = connection.execute("""
            SELECT id, name, usn, email, password
            FROM students
            WHERE usn = ? OR email = ?
        """, (
            login_id.upper(),
            login_id.lower()
        )).fetchone()

        if student is None or not check_password_hash(
            student["password"], password
        ):

            return jsonify({
                "message": "Invalid login details."
            }), 401

        session.clear()

        session["student_id"] = student["id"]

        return jsonify({
            "status": "success",
            "message": "Login successful!",
            "student": {
                "name": student["name"],
                "usn": student["usn"],
                "email": student["email"]
            }
        })

    except sqlite3.Error as error:

        return jsonify({
            "message": str(error)
        }), 500

    finally:

        connection.close()


# ==========================================
# 17. CURRENT STUDENT API
# ==========================================

@app.route("/api/me", methods=["GET"])
def current_student():

    student_id = session.get("student_id")

    if not student_id:

        return jsonify({
            "message": "Please log in first."
        }), 401

    connection = get_db_connection()

    try:

        student = connection.execute("""
            SELECT id, name, usn, email
            FROM students
            WHERE id = ?
        """, (student_id,)).fetchone()

        if student is None:

            session.clear()

            return jsonify({
                "message": "Student account not found."
            }), 404

        return jsonify({
            "status": "success",
            "student": dict(student)
        })

    except sqlite3.Error as error:

        return jsonify({
            "message": str(error)
        }), 500

    finally:

        connection.close()


# ==========================================
# 18. GET COMPLETE STUDENT PROFILE
# ==========================================

@app.route("/api/profile", methods=["GET"])
def get_student_profile():

    student_id = session.get("student_id")

    if not student_id:

        return jsonify({
            "message": "Please log in first."
        }), 401

    connection = get_db_connection()

    try:

        student = connection.execute("""
            SELECT
                s.id,
                s.name,
                s.usn,
                s.email,
                s.phone,
                s.cgpa,
                s.department_id,
                s.semester_id,
                d.name AS department_name,
                sem.semester_number,
                sem.semester_name
            FROM students s
            LEFT JOIN departments d
                ON s.department_id = d.id
            LEFT JOIN semesters sem
                ON s.semester_id = sem.id
            WHERE s.id = ?
        """, (student_id,)).fetchone()

        if student is None:

            return jsonify({
                "message": "Student not found."
            }), 404

        profile = connection.execute("""
            SELECT about, technical_skills, soft_skills,
                projects, certifications, internship,
                career_interest, updated_at
            FROM student_profiles
            WHERE student_id = ?
        """, (student_id,)).fetchone()

        result = dict(student)

        if profile:

            profile_data = dict(profile)

        else:

            profile_data = {
                "about": "",
                "technical_skills": "[]",
                "soft_skills": "[]",
                "projects": "[]",
                "certifications": "[]",
                "internship": "",
                "updated_at": " ",
                "career_interest": None
            }

        for field in [
            "technical_skills",
            "soft_skills",
            "projects",
            "certifications"
        ]:

            try:

                profile_data[field] = json.loads(
                    profile_data[field] or "[]"
                )

            except (ValueError, TypeError):

                profile_data[field] = []

        result["profile"] = profile_data

        return jsonify({
            "status": "success",
            "student": result
        })

    except sqlite3.Error as error:

        return jsonify({
            "message": str(error)
        }), 500

    finally:

        connection.close()


# ==========================================
# 19. SAVE OR UPDATE STUDENT PROFILE
# ==========================================

@app.route("/api/profile", methods=["PUT"])
def save_student_profile():

    student_id = session.get("student_id")

    if not student_id:

        return jsonify({
            "message": "Please log in first."
        }), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "message": "Invalid profile data."
        }), 400

    about = str(data.get("about", "")).strip()
    internship = str(data.get("internship", "")).strip()
    career_interest = str(data.get("career_interest", "")).strip()

    if len(internship) > 2000:

        return jsonify({
            "message": "Internship description is too long."
        }), 400

    if len(career_interest) > 200:

        return jsonify({
            "message": "Career interest is too long."
        }), 400

    if len(about) > 2000:

        return jsonify({
            "message": "About section is too long."
        }), 400

    fields = [
        "technical_skills",
        "soft_skills",
        "projects",
        "certifications"
    ]

    prepared = {}

    for field in fields:

        value = data.get(field, [])

        if not isinstance(value, list):

            return jsonify({
                "message": field + " must be a list."
            }), 400

        if len(value) > 50:

            return jsonify({
                "message": "Too many entries in " + field
            }), 400

        if not all(isinstance(item, str) for item in value):

            return jsonify({
                "message": "Invalid entry in " + field
            }), 400

        prepared[field] = json.dumps([
            item.strip()[:500]
            for item in value
            if item.strip()
        ])

    connection = get_db_connection()

    try:

        connection.execute("""
            INSERT INTO student_profiles (
                student_id, about, technical_skills,
                soft_skills, projects, certifications,
                internship, career_interest, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)

            ON CONFLICT(student_id) DO UPDATE SET
                about = excluded.about,
                technical_skills = excluded.technical_skills,
                soft_skills = excluded.soft_skills,
                projects = excluded.projects,
                certifications = excluded.certifications,
                internship = excluded.internship,
                career_interest = excluded.career_interest,
                updated_at = CURRENT_TIMESTAMP
        """, (
            student_id,
            about,
            prepared["technical_skills"],
            prepared["soft_skills"],
            prepared["projects"],
            prepared["certifications"],
            internship,
            career_interest
        ))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Student profile saved successfully!"
        })

    except sqlite3.Error as error:

        connection.rollback()

        return jsonify({
            "message": str(error)
        }), 500

    finally:

        connection.close()


# ==========================================
# 20. STUDENT RESUME API
# ==========================================

@app.route("/api/resume", methods=["GET"])
def get_resume():

    student_id = session.get("student_id")

    if not student_id:

        return jsonify({
            "message": "Please log in first."
        }), 401

    connection = get_db_connection()

    try:

        resume = connection.execute("""
            SELECT original_filename, uploaded_at
            FROM student_resumes
            WHERE student_id = ?
        """, (student_id,)).fetchone()

        if not resume:

            return jsonify({
                "status": "success",
                "uploaded": False
            })

        return jsonify({
            "status": "success",
            "uploaded": True,
            "filename": resume["original_filename"],
            "uploaded_at": resume["uploaded_at"]
        })

    finally:

        connection.close()


@app.route("/api/resume", methods=["POST"])
def upload_resume():

    student_id = session.get("student_id")

    if not student_id:

        return jsonify({
            "message": "Please log in first."
        }), 401

    if "resume" not in request.files:

        return jsonify({
            "message": "Please select a resume."
        }), 400

    file = request.files["resume"]

    if not file.filename:

        return jsonify({
            "message": "No file selected."
        }), 400

    original_filename = secure_filename(file.filename)

    if not original_filename:

        return jsonify({
            "message": "Invalid filename."
        }), 400

    extension = original_filename.rsplit(".", 1)[-1].lower()

    if extension not in ALLOWED_RESUME_EXTENSIONS:

        return jsonify({
            "message": "Only PDF and DOCX files are allowed."
        }), 400

    file_data = file.read()

    if not file_data:

        return jsonify({
            "message": "The selected file is empty."
        }), 400

    if len(file_data) > 5 * 1024 * 1024:

        return jsonify({
            "message": "Maximum resume size is 5 MB."
        }), 400

    # Validate actual file content

    if extension == "pdf":

        if not file_data.startswith(b"%PDF-"):

            return jsonify({
                "message": "Invalid PDF file."
            }), 400

    elif extension == "docx":

        try:

            with zipfile.ZipFile(io.BytesIO(file_data)) as docx:

                if "word/document.xml" not in docx.namelist():

                    raise ValueError("Invalid DOCX document.")

        except (zipfile.BadZipFile, ValueError):

            return jsonify({
                "message": "Invalid DOCX file."
            }), 400

    stored_filename = (
        f"student_{student_id}_{uuid.uuid4().hex}.{extension}"
    )

    file_path = os.path.join(
        RESUME_FOLDER,
        stored_filename
    )

    connection = get_db_connection()

    try:

        old_resume = connection.execute("""
            SELECT stored_filename
            FROM student_resumes
            WHERE student_id = ?
        """, (student_id,)).fetchone()

        with open(file_path, "wb") as resume_file:

            resume_file.write(file_data)

        connection.execute("""
            INSERT INTO student_resumes (
                student_id,
                original_filename,
                stored_filename,
                uploaded_at
            )
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)

            ON CONFLICT(student_id) DO UPDATE SET
                original_filename = excluded.original_filename,
                stored_filename = excluded.stored_filename,
                uploaded_at = CURRENT_TIMESTAMP
        """, (
            student_id,
            original_filename,
            stored_filename
        ))

        connection.commit()

        # Delete previous resume after successful replacement

        if old_resume:

            old_path = os.path.join(
                RESUME_FOLDER,
                old_resume["stored_filename"]
            )

            if os.path.exists(old_path):

                os.remove(old_path)

        return jsonify({
            "status": "success",
            "message": "Resume uploaded successfully!",
            "filename": original_filename
        })

    except Exception as error:

        connection.rollback()

        if os.path.exists(file_path):

            os.remove(file_path)

        print("Resume upload error:", error)

        return jsonify({
            "message": "Unable to upload resume."
        }), 500

    finally:

        connection.close()


@app.route("/api/resume/view", methods=["GET"])
def view_resume():

    student_id = session.get("student_id")

    if not student_id:

        return jsonify({
            "message": "Please log in first."
        }), 401

    connection = get_db_connection()

    try:

        resume = connection.execute("""
            SELECT original_filename, stored_filename
            FROM student_resumes
            WHERE student_id = ?
        """, (student_id,)).fetchone()

        if not resume:

            return jsonify({
                "message": "No resume uploaded yet."
            }), 404

        file_path = os.path.join(
            RESUME_FOLDER,
            resume["stored_filename"]
        )

        if not os.path.isfile(file_path):

            return jsonify({
                "message": "Resume file not found."
            }), 404

        extension = resume["stored_filename"].rsplit(".", 1)[-1].lower()

        if extension == "pdf":

            mimetype = "application/pdf"
            as_attachment = False

        else:

            mimetype = (
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            )

            as_attachment = True

        return send_file(
            file_path,
            mimetype=mimetype,
            as_attachment=as_attachment,
            download_name=resume["original_filename"]
        )

    finally:

        connection.close()


# ==========================================
# 21. STUDENT LOGOUT API
# ==========================================

@app.route("/api/logout", methods=["POST"])
def logout_student():

    session.clear()

    return jsonify({
        "status": "success",
        "message": "Logged out successfully."
    })


# ==========================================
# 22. INITIALIZE DATABASE
# ==========================================

initialize_profile_database()


# ==========================================
# 23. LOCAL DEVELOPMENT
# ==========================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
