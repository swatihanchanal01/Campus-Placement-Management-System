import os
import sqlite3
import json

from flask import Blueprint, request, jsonify, session, send_from_directory


placement_assessment_bp = Blueprint(
    "placement_assessment",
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


def initialize_assessment_tables():

    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS placement_mock_tests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                duration INTEGER NOT NULL,
                total_marks INTEGER NOT NULL,
                status TEXT DEFAULT 'Draft',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS placement_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                option_a TEXT NOT NULL,
                option_b TEXT NOT NULL,
                option_c TEXT NOT NULL,
                option_d TEXT NOT NULL,
                correct_answer TEXT NOT NULL,
                explanation TEXT DEFAULT '',
                topic TEXT DEFAULT '',
                difficulty TEXT DEFAULT 'Medium',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.commit()

    finally:
        connection.close()


@placement_assessment_bp.route("/placement/mock-tests")
@placement_assessment_bp.route("/placement/question-bank")
def assessment_page():

    if not admin_required():
        return send_from_directory(
            FRONTEND_DIR,
            "placement-login.html"
        )

    return send_from_directory(
        FRONTEND_DIR,
        "placement-assessments.html"
    )


# ==========================================
# MOCK TEST APIs
# ==========================================

@placement_assessment_bp.route(
    "/api/placement/assessments/tests"
)
def get_mock_tests():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT *
            FROM placement_mock_tests
            ORDER BY created_at DESC
        """).fetchall()

        return jsonify({
            "tests": [dict(row) for row in rows]
        })

    finally:
        connection.close()


@placement_assessment_bp.route(
    "/api/placement/assessments/tests",
    methods=["POST"]
)
def create_mock_test():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}

    title = str(data.get("title", "")).strip()
    description = str(data.get("description", "")).strip()
    status = str(data.get("status", "Draft")).strip()

    try:
        duration = int(data.get("duration"))
        total_marks = int(data.get("total_marks"))

        if duration <= 0 or total_marks <= 0:
            raise ValueError()

    except (TypeError, ValueError):
        return jsonify({
            "message": "Enter valid duration and total marks."
        }), 400

    if not title:
        return jsonify({"message": "Test title is required."}), 400

    if status not in ["Draft", "Published", "Inactive"]:
        return jsonify({"message": "Invalid test status."}), 400

    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO placement_mock_tests
            (title, description, duration, total_marks, status)
            VALUES (?, ?, ?, ?, ?)
        """, (
            title,
            description,
            duration,
            total_marks,
            status
        ))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Mock test created successfully.",
            "test_id": cursor.lastrowid
        }), 201

    finally:
        connection.close()


@placement_assessment_bp.route(
    "/api/placement/assessments/tests/<int:test_id>",
    methods=["PUT"]
)
def update_mock_test(test_id):

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}

    title = str(data.get("title", "")).strip()
    description = str(data.get("description", "")).strip()
    status = str(data.get("status", "Draft")).strip()

    try:
        duration = int(data.get("duration"))
        total_marks = int(data.get("total_marks"))

        if duration <= 0 or total_marks <= 0:
            raise ValueError()

    except (TypeError, ValueError):
        return jsonify({"message": "Invalid test details."}), 400

    if not title or status not in ["Draft", "Published", "Inactive"]:
        return jsonify({"message": "Invalid title or status."}), 400

    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE placement_mock_tests
            SET title = ?,
                description = ?,
                duration = ?,
                total_marks = ?,
                status = ?
            WHERE id = ?
        """, (
            title,
            description,
            duration,
            total_marks,
            status,
            test_id
        ))

        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({"message": "Test not found."}), 404

        return jsonify({
            "status": "success",
            "message": "Mock test updated successfully."
        })

    finally:
        connection.close()


@placement_assessment_bp.route(
    "/api/placement/assessments/tests/<int:test_id>",
    methods=["DELETE"]
)
def delete_mock_test(test_id):

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        cursor = connection.execute("""
            DELETE FROM placement_mock_tests
            WHERE id = ?
        """, (test_id,))

        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({"message": "Test not found."}), 404

        return jsonify({
            "status": "success",
            "message": "Mock test deleted."
        })

    finally:
        connection.close()


# ==========================================
# QUESTION BANK APIs
# ==========================================

@placement_assessment_bp.route(
    "/api/placement/assessments/questions"
)
def get_questions():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    search = request.args.get("search", "").strip()
    topic = request.args.get("topic", "").strip()
    difficulty = request.args.get("difficulty", "").strip()

    connection = get_connection()

    try:
        query = """
            SELECT *
            FROM placement_questions
            WHERE 1=1
        """

        parameters = []

        if search:
            query += " AND question LIKE ?"
            parameters.append(f"%{search}%")

        if topic:
            query += " AND topic = ?"
            parameters.append(topic)

        if difficulty:
            query += " AND difficulty = ?"
            parameters.append(difficulty)

        query += " ORDER BY created_at DESC"

        rows = connection.execute(
            query,
            parameters
        ).fetchall()

        return jsonify({
            "questions": [dict(row) for row in rows]
        })

    finally:
        connection.close()


@placement_assessment_bp.route(
    "/api/placement/assessments/questions",
    methods=["POST"]
)
def create_question():

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}

    question = str(data.get("question", "")).strip()
    options = data.get("options", {})
    correct = str(data.get("correct_answer", "")).upper()
    explanation = str(data.get("explanation", "")).strip()
    topic = str(data.get("topic", "")).strip()
    difficulty = str(data.get("difficulty", "Medium")).strip()

    if not question:
        return jsonify({"message": "Question is required."}), 400

    if not isinstance(options, dict):
        return jsonify({"message": "Invalid options."}), 400

    option_values = [
        str(options.get(key, "")).strip()
        for key in ["A", "B", "C", "D"]
    ]

    if not all(option_values):
        return jsonify({
            "message": "All four options are required."
        }), 400

    if correct not in ["A", "B", "C", "D"]:
        return jsonify({"message": "Select the correct answer."}), 400

    if difficulty not in ["Easy", "Medium", "Hard"]:
        return jsonify({"message": "Invalid difficulty."}), 400

    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO placement_questions (
                question,
                option_a,
                option_b,
                option_c,
                option_d,
                correct_answer,
                explanation,
                topic,
                difficulty
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            question,
            option_values[0],
            option_values[1],
            option_values[2],
            option_values[3],
            correct,
            explanation,
            topic,
            difficulty
        ))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Question added successfully.",
            "question_id": cursor.lastrowid
        }), 201

    finally:
        connection.close()


@placement_assessment_bp.route(
    "/api/placement/assessments/questions/<int:question_id>",
    methods=["PUT"]
)
def update_question(question_id):

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    options = data.get("options", {})

    question = str(data.get("question", "")).strip()
    correct = str(data.get("correct_answer", "")).upper()
    difficulty = str(data.get("difficulty", "Medium")).strip()

    if not isinstance(options, dict):
        return jsonify({"message": "Invalid options."}), 400

    option_values = [
        str(options.get(key, "")).strip()
        for key in ["A", "B", "C", "D"]
    ]

    if (
        not question
        or not all(option_values)
        or correct not in ["A", "B", "C", "D"]
        or difficulty not in ["Easy", "Medium", "Hard"]
    ):
        return jsonify({"message": "Invalid question details."}), 400

    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE placement_questions
            SET question = ?,
                option_a = ?,
                option_b = ?,
                option_c = ?,
                option_d = ?,
                correct_answer = ?,
                explanation = ?,
                topic = ?,
                difficulty = ?
            WHERE id = ?
        """, (
            question,
            option_values[0],
            option_values[1],
            option_values[2],
            option_values[3],
            correct,
            str(data.get("explanation", "")).strip(),
            str(data.get("topic", "")).strip(),
            difficulty,
            question_id
        ))

        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({"message": "Question not found."}), 404

        return jsonify({
            "status": "success",
            "message": "Question updated successfully."
        })

    finally:
        connection.close()


@placement_assessment_bp.route(
    "/api/placement/assessments/questions/<int:question_id>",
    methods=["DELETE"]
)
def delete_question(question_id):

    if not admin_required():
        return jsonify({"message": "Unauthorized"}), 401

    connection = get_connection()

    try:
        cursor = connection.execute("""
            DELETE FROM placement_questions
            WHERE id = ?
        """, (question_id,))

        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({"message": "Question not found."}), 404

        return jsonify({
            "status": "success",
            "message": "Question deleted successfully."
        })

    finally:
        connection.close()