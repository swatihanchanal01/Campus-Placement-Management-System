import os
import sqlite3
import json
import re
from datetime import date

from flask import (
    Blueprint,
    jsonify,
    session,
    send_from_directory,
    request
)

placement_bp = Blueprint("placement", __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "placement.db")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


# ==================================================
# DATABASE INITIALIZATION
# ==================================================

def initialize_placement_tables():

    connection = get_connection()

    try:

        connection.execute("""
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

        connection.execute("""
            CREATE TABLE IF NOT EXISTS placement_applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                drive_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'Applied',
                applied_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(student_id, drive_id),
                FOREIGN KEY(student_id) REFERENCES students(id),
                FOREIGN KEY(drive_id) REFERENCES placement_drives(id)
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS roadmap_task_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                task_key TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(student_id, task_key),
                FOREIGN KEY(student_id) REFERENCES students(id)
            )
        """)

        sample_drives = [
            (
                "TechNova Solutions",
                "Software Developer",
                "Work on software development, testing and web application projects.",
                "Bengaluru", "6 LPA", 6.0,
                "CSE,ISE,AIML,ECE", 5, "2027-01-20"
            ),
            (
                "DataSphere Technologies",
                "Data Analyst",
                "Assist with data analysis, reporting and business intelligence projects.",
                "Hyderabad", "5 LPA", 6.0,
                "CSE,ISE,AIML,ECE,EEE", 6, "2027-01-25"
            ),
            (
                "CloudBridge Systems",
                "Junior Cloud Engineer",
                "Work with cloud infrastructure and software deployment teams.",
                "Pune", "7 LPA", 7.0,
                "CSE,ISE,AIML", 7, "2027-02-05"
            ),
            (
                "Innovatech Labs",
                "Graduate Engineer Trainee",
                "Participate in engineering projects, testing and technical documentation.",
                "Chennai", "4.5 LPA", 5.0,
                "ALL", 6, "2027-02-15"
            ),
            (
                "Infosys",
                "Systems Engineer",
                "Entry-level software development and IT services role.",
                "Bengaluru", "3.6 LPA", 6.0,
                "CSE,ISE,ECE,EEE,AIML", 5, "2027-02-20"
            ),
            (
                "Wipro",
                "Project Engineer",
                "Graduate engineering and software development role.",
                "Pune", "4 LPA", 6.0,
                "CSE,ISE,ECE,EEE,AIML", 6, "2027-02-25"
            ),
            (
                "Tech Mahindra",
                "Associate Software Engineer",
                "Software engineering and application development role.",
                "Hyderabad", "4.5 LPA", 6.5,
                "CSE,ISE,AIML,ECE", 6, "2027-03-05"
            ),
            (
                "IBM",
                "Associate Developer",
                "Entry-level application development and technology role.",
                "Bengaluru", "6 LPA", 7.0,
                "CSE,ISE,AIML", 7, "2027-03-10"
            ),
            (
                "Capgemini",
                "Analyst",
                "Graduate role in software development and IT consulting.",
                "Mumbai", "4.2 LPA", 6.0,
                "CSE,ISE,ECE,EEE,AIML", 6, "2027-03-15"
            ),
            (
                "Accenture",
                "Application Development Associate",
                "Entry-level application development and technology role.",
                "Bengaluru", "4.5 LPA", 6.0,
                "CSE,ISE,ECE,EEE,AIML", 6, "2027-03-20"
            )
        ]

        for drive in sample_drives:

            connection.execute("""
                INSERT INTO placement_drives (
                    company_name,
                    job_role,
                    job_description,
                    location,
                    package,
                    min_cgpa,
                    eligible_departments,
                    min_semester,
                    application_deadline
                )

                SELECT ?, ?, ?, ?, ?, ?, ?, ?, ?

                WHERE NOT EXISTS (
                    SELECT 1
                    FROM placement_drives
                    WHERE company_name = ?
                    AND job_role = ?
                )
            """, drive + (drive[0], drive[1]))

        connection.commit()

        print("Placement tables initialized successfully!")

    finally:
        connection.close()


# ==================================================
# STUDENT DETAILS
# ==================================================

def get_student_details(connection, student_id):

    return connection.execute("""
        SELECT
            s.id,
            s.name,
            s.usn,
            s.cgpa,
            d.code AS department_code,
            sem.semester_number

        FROM students s

        LEFT JOIN departments d
            ON s.department_id = d.id

        LEFT JOIN semesters sem
            ON s.semester_id = sem.id

        WHERE s.id = ?

    """, (student_id,)).fetchone()


# ==================================================
# ELIGIBILITY CHECK
# ==================================================

def check_eligibility(student, drive):

    reasons = []

    if student is None:
        return False, ["Student profile not found."]

    if student["cgpa"] is None:

        reasons.append(
            "Your CGPA is not available in your profile."
        )

    elif float(student["cgpa"]) < float(drive["min_cgpa"]):

        reasons.append(
            f"Required CGPA: {drive['min_cgpa']}; "
            f"your CGPA: {student['cgpa']}."
        )

    departments = [
        item.strip().upper()
        for item in drive["eligible_departments"].split(",")
    ]

    student_department = (
        student["department_code"] or ""
    ).upper()

    if "ALL" not in departments:

        if student_department not in departments:

            reasons.append(
                "Your department is not eligible for this drive."
            )

    if student["semester_number"] is None:

        reasons.append(
            "Your semester is not available in your profile."
        )

    elif int(student["semester_number"]) < int(drive["min_semester"]):

        reasons.append(
            f"Minimum semester required: {drive['min_semester']}."
        )

    return len(reasons) == 0, reasons


# ==================================================
# ROADMAP GENERATION
# ==================================================

def build_student_roadmap(connection, student_id):

    student = get_student_details(connection, student_id)

    if student is None:
        return None, "Student profile not found."

    drives = connection.execute("""
        SELECT *
        FROM placement_drives
        ORDER BY application_deadline ASC
    """).fetchall()

    profile = connection.execute("""
        SELECT
            technical_skills,
            projects,
            certifications,
            internship,
            career_interest

        FROM student_profiles

        WHERE student_id = ?
    """, (student_id,)).fetchone()

    technical_skills = []
    projects = []
    certifications = []
    internship = ""
    career_interest = ""

    if profile:

        try:
            technical_skills = json.loads(
                profile["technical_skills"] or "[]"
            )
        except (ValueError, TypeError):
            technical_skills = []

        try:
            projects = json.loads(
                profile["projects"] or "[]"
            )
        except (ValueError, TypeError):
            projects = []

        try:
            certifications = json.loads(
                profile["certifications"] or "[]"
            )
        except (ValueError, TypeError):
            certifications = []

        internship = profile["internship"] or ""
        career_interest = profile["career_interest"] or ""

    gaps = set()
    ineligible_drives = []

    for drive in drives:

        drive_data = dict(drive)

        eligible, reasons = check_eligibility(
            student,
            drive_data
        )

        if not eligible:

            ineligible_drives.append({
                "company_name": drive_data["company_name"],
                "job_role": drive_data["job_role"],
                "reasons": reasons
            })

            for reason in reasons:

                lower = reason.lower()

                if "cgpa" in lower:
                    gaps.add("cgpa")

                elif "department" in lower:
                    gaps.add("department")

                elif "semester" in lower:
                    gaps.add("semester")

                elif "profile" in lower or "not available" in lower:
                    gaps.add("profile")

    tasks = []

    def add_task(
        key,
        category,
        title,
        description,
        priority="Medium"
    ):

        tasks.append({
            "task_key": key,
            "category": category,
            "title": title,
            "description": description,
            "priority": priority
        })

    # CGPA GAP

    if "cgpa" in gaps:

        add_task(
            "cgpa-study-plan",
            "Academic Improvement",
            "Create a weekly academic study plan",
            "Identify subjects that need more attention. "
            "Set weekly study targets and seek academic guidance.",
            "High"
        )

        add_task(
            "cgpa-track-results",
            "Academic Improvement",
            "Track your semester performance",
            "Review internal marks and assignment performance "
            "regularly. Focus on improving upcoming assessments.",
            "High"
        )

    # DEPARTMENT GAP

    if "department" in gaps:

        add_task(
            "department-match-drives",
            "Placement Opportunities",
            "Find drives matching your department",
            "Check the eligible department list before preparing "
            "for a drive. Prioritise opportunities that accept your branch.",
            "High"
        )

        add_task(
            "department-alternatives",
            "Career Planning",
            "Explore roles open to your department",
            "Explore software, testing, data, support and other roles "
            "where your department is accepted."
        )

    # SEMESTER GAP

    if "semester" in gaps:

        add_task(
            "semester-foundations",
            "Preparation",
            "Build your placement foundations now",
            "Practise programming, aptitude, communication "
            "and core computer science concepts.",
            "High"
        )

        add_task(
            "semester-project",
            "Projects",
            "Complete one practical project",
            "Build and document a project related to your preferred role."
        )

    # PROFILE GAP

    if "profile" in gaps:

        add_task(
            "profile-update",
            "Profile Improvement",
            "Complete your student profile",
            "Check that your academic details and profile sections "
            "are filled in and accurate.",
            "High"
        )

    # PROJECTS

    if not projects:

        add_task(
            "build-first-project",
            "Projects",
            "Build your first practical project",
            "Choose a manageable problem and create a working solution. "
            "Add its title, tools and your contribution to your profile.",
            "High"
        )

    elif len(projects) < 2:

        add_task(
            "build-second-project",
            "Projects",
            "Add another practical project",
            "Build a second project demonstrating a different skill. "
            "Document its purpose, features and technologies."
        )

    # TECHNICAL SKILLS

    if not technical_skills:

        add_task(
            "add-technical-skills",
            "Technical Skills",
            "Add your technical skills",
            "Update your profile with programming languages, tools, "
            "databases and technologies you can explain confidently.",
            "High"
        )

    else:

        add_task(
            "revise-technical-skills",
            "Technical Skills",
            "Practise explaining your technical skills",
            "Choose two skills from your profile. Revise their "
            "fundamentals and practise explaining where you used them."
        )

    # INTERVIEW PREPARATION

    add_task(
        "aptitude-practice",
        "Interview Preparation",
        "Practise aptitude regularly",
        "Work on quantitative aptitude, logical reasoning "
        "and verbal ability. Review your mistakes."
    )

    add_task(
        "coding-practice",
        "Interview Preparation",
        "Practise coding problems",
        "Solve beginner-level problems on arrays, strings, "
        "searching, sorting and basic data structures."
    )

    add_task(
        "communication-practice",
        "Interview Preparation",
        "Prepare your self-introduction",
        "Prepare a short introduction covering your education, "
        "skills, projects and career interests."
    )

    # CERTIFICATIONS

    if not certifications:

        add_task(
            "learn-certification",
            "Learning",
            "Complete a relevant learning module",
            "Choose a course related to your career interest. "
            "Add the certificate to your profile after completion."
        )

    # INTERNSHIP

    if not internship:

        add_task(
            "internship-readiness",
            "Career Preparation",
            "Prepare for internship opportunities",
            "Prepare a resume and maintain a record of your "
            "projects, skills and learning experiences."
        )

    # SAVE TASK PROGRESS

    for task in tasks:

        connection.execute("""
            INSERT OR IGNORE INTO roadmap_task_progress (
                student_id,
                task_key,
                completed
            )

            VALUES (?, ?, 0)

        """, (
            student_id,
            task["task_key"]
        ))

    progress_rows = connection.execute("""
        SELECT task_key, completed
        FROM roadmap_task_progress
        WHERE student_id = ?
    """, (student_id,)).fetchall()

    progress = {
        row["task_key"]: bool(row["completed"])
        for row in progress_rows
    }

    for task in tasks:

        task["completed"] = progress.get(
            task["task_key"],
            False
        )

    completed_count = sum(
        1 for task in tasks
        if task["completed"]
    )

    total_count = len(tasks)

    percentage = (
        round((completed_count / total_count) * 100)
        if total_count else 0
    )

    return {
        "student": {
            "name": student["name"],
            "cgpa": student["cgpa"],
            "department": student["department_code"],
            "semester": student["semester_number"],
            "career_interest": career_interest
        },

        "ineligible_drives": ineligible_drives,

        "tasks": tasks,

        "completed_count": completed_count,

        "total_count": total_count,

        "percentage": percentage

    }, None


# ==================================================
# STUDENT PAGE ROUTES
# ==================================================

@placement_bp.route("/student/placements")
def student_placements_page():

    if not session.get("student_id"):
        return send_from_directory(
            FRONTEND_DIR,
            "login.html"
        )

    return send_from_directory(
        FRONTEND_DIR,
        "placement-drives.html"
    )


@placement_bp.route("/student/applications")
def student_applications_page():

    if not session.get("student_id"):
        return send_from_directory(
            FRONTEND_DIR,
            "login.html"
        )

    return send_from_directory(
        FRONTEND_DIR,
        "applications.html"
    )


@placement_bp.route("/student/roadmap")
def student_roadmap_page():

    if not session.get("student_id"):
        return send_from_directory(
            FRONTEND_DIR,
            "login.html"
        )

    return send_from_directory(
        FRONTEND_DIR,
        "roadmap.html"
    )


# ==================================================
# ROADMAP API
# ==================================================

@placement_bp.route("/api/roadmap", methods=["GET"])
def get_student_roadmap():

    student_id = session.get("student_id")

    if not student_id:
        return jsonify({
            "message": "Please log in first."
        }), 401

    connection = get_connection()

    try:

        roadmap, error = build_student_roadmap(
            connection,
            student_id
        )

        if error:
            return jsonify({
                "message": error
            }), 404

        connection.commit()

        return jsonify({
            "status": "success",
            "roadmap": roadmap
        })

    except sqlite3.Error as error:

        connection.rollback()

        return jsonify({
            "message": str(error)
        }), 500

    finally:
        connection.close()


@placement_bp.route(
    "/api/roadmap/tasks/<string:task_key>",
    methods=["POST"]
)
def update_roadmap_task(task_key):

    student_id = session.get("student_id")

    if not student_id:
        return jsonify({
            "message": "Please log in first."
        }), 401

    if not re.fullmatch(r"[a-z0-9-]{1,80}", task_key):

        return jsonify({
            "message": "Invalid task."
        }), 400

    data = request.get_json(silent=True) or {}

    completed = data.get("completed")

    if not isinstance(completed, bool):

        return jsonify({
            "message": "A valid completion status is required."
        }), 400

    connection = get_connection()

    try:

        exists = connection.execute("""
            SELECT id
            FROM roadmap_task_progress
            WHERE student_id = ?
            AND task_key = ?
        """, (
            student_id,
            task_key
        )).fetchone()

        if not exists:

            return jsonify({
                "message": "Roadmap task not found. Refresh the page."
            }), 404

        connection.execute("""
            UPDATE roadmap_task_progress

            SET completed = ?,
                updated_at = CURRENT_TIMESTAMP

            WHERE student_id = ?
            AND task_key = ?

        """, (
            1 if completed else 0,
            student_id,
            task_key
        ))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Roadmap progress updated."
        })

    except sqlite3.Error as error:

        connection.rollback()

        return jsonify({
            "message": str(error)
        }), 500

    finally:
        connection.close()


# ==================================================
# PLACEMENT DRIVE API
# ==================================================

@placement_bp.route("/api/placement-drives", methods=["GET"])
def get_placement_drives():

    student_id = session.get("student_id")

    if not student_id:
        return jsonify({
            "message": "Please log in first."
        }), 401

    connection = get_connection()

    try:

        student = get_student_details(
            connection,
            student_id
        )

        drives = connection.execute("""
            SELECT *
            FROM placement_drives
            ORDER BY application_deadline ASC
        """).fetchall()

        applications = connection.execute("""
            SELECT drive_id
            FROM placement_applications
            WHERE student_id = ?
        """, (student_id,)).fetchall()

        applied_ids = {
            row["drive_id"]
            for row in applications
        }

        result = []

        for drive in drives:

            drive_data = dict(drive)

            eligible, reasons = check_eligibility(
                student,
                drive_data
            )

            deadline_passed = (
                drive_data["application_deadline"]
                < date.today().isoformat()
            )

            result.append({

                **drive_data,

                "eligible": eligible and not deadline_passed,

                "eligibility_reasons": reasons,

                "deadline_passed": deadline_passed,

                "already_applied": drive_data["id"] in applied_ids

            })

        return jsonify({
            "status": "success",
            "drives": result
        })

    except sqlite3.Error as error:

        return jsonify({
            "message": str(error)
        }), 500

    finally:
        connection.close()


# ==================================================
# APPLY FOR PLACEMENT DRIVE
# ==================================================

@placement_bp.route(
    "/api/placement-drives/<int:drive_id>/apply",
    methods=["POST"]
)
def apply_for_drive(drive_id):

    student_id = session.get("student_id")

    if not student_id:
        return jsonify({
            "message": "Please log in first."
        }), 401

    connection = get_connection()

    try:

        student = get_student_details(
            connection,
            student_id
        )

        drive = connection.execute("""
            SELECT *
            FROM placement_drives
            WHERE id = ?
        """, (drive_id,)).fetchone()

        if drive is None:

            return jsonify({
                "message": "Placement drive not found."
            }), 404

        drive_data = dict(drive)

        if (
            drive_data["application_deadline"]
            < date.today().isoformat()
        ):

            return jsonify({
                "message": "The application deadline has passed."
            }), 400

        eligible, reasons = check_eligibility(
            student,
            drive_data
        )

        if not eligible:

            return jsonify({
                "message": "You are not eligible for this placement drive.",
                "reasons": reasons
            }), 403

        existing = connection.execute("""
            SELECT id
            FROM placement_applications
            WHERE student_id = ?
            AND drive_id = ?
        """, (
            student_id,
            drive_id
        )).fetchone()

        if existing:

            return jsonify({
                "message": "You have already applied for this drive."
            }), 409

        connection.execute("""
            INSERT INTO placement_applications (
                student_id,
                drive_id,
                status
            )

            VALUES (?, ?, 'Applied')

        """, (
            student_id,
            drive_id
        ))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Application submitted successfully!"
        }), 201

    except sqlite3.Error as error:

        connection.rollback()

        return jsonify({
            "message": str(error)
        }), 500

    finally:
        connection.close()


# ==================================================
# MY APPLICATIONS API
# ==================================================

@placement_bp.route(
    "/api/my-applications",
    methods=["GET"]
)
def get_my_applications():

    student_id = session.get("student_id")

    if not student_id:
        return jsonify({
            "message": "Please log in first."
        }), 401

    connection = get_connection()

    try:

        applications = connection.execute("""
            SELECT
                a.id AS application_id,
                a.status,
                a.applied_at,
                d.company_name,
                d.job_role,
                d.package,
                d.location,
                d.application_deadline

            FROM placement_applications a

            JOIN placement_drives d
                ON a.drive_id = d.id

            WHERE a.student_id = ?

            ORDER BY a.applied_at DESC

        """, (student_id,)).fetchall()

        return jsonify({
            "status": "success",
            "applications": [
                dict(row)
                for row in applications
            ]
        })

    except sqlite3.Error as error:

        return jsonify({
            "message": str(error)
        }), 500

    finally:
        connection.close()