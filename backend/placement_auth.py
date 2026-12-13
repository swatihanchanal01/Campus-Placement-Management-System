import os
import sqlite3

from flask import (
    Blueprint,
    request,
    jsonify,
    session,
    send_from_directory
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


placement_auth_bp = Blueprint("placement_auth", __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

DB_PATH = os.path.join(BASE_DIR, "placement.db")


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


# ==========================================
# INITIALIZE PLACEMENT CELL ACCOUNT
# ==========================================

def initialize_placement_auth():

    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS placement_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'placement',
                active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        email = "placement@college.edu"

        existing = connection.execute("""
            SELECT id
            FROM placement_users
            WHERE email = ?
        """, (email,)).fetchone()

        if not existing:

            password_hash = generate_password_hash(
                "Placement@123"
            )

            connection.execute("""
                INSERT INTO placement_users
                (email, password_hash, role, active)
                VALUES (?, ?, 'placement', 1)
            """, (email, password_hash))

        connection.commit()

        print("Placement Cell authentication initialized.")

    finally:
        connection.close()


# ==========================================
# PLACEMENT CELL LOGIN PAGE
# ==========================================

@placement_auth_bp.route("/placement/login")
def placement_login_page():

    if session.get("placement_admin_id"):
        return send_from_directory(
            FRONTEND_DIR,
            "placement-dashboard.html"
        )

    return send_from_directory(
        FRONTEND_DIR,
        "placement-login.html"
    )


# ==========================================
# PLACEMENT CELL LOGIN API
# ==========================================

@placement_auth_bp.route(
    "/api/placement/login",
    methods=["POST"]
)
def placement_login():

    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({
            "message": "Please enter email and password."
        }), 400

    connection = get_connection()

    try:

        user = connection.execute("""
            SELECT id, email, password_hash, role, active
            FROM placement_users
            WHERE email = ?
        """, (email,)).fetchone()

        if (
            user is None
            or not user["active"]
            or not check_password_hash(
                user["password_hash"],
                password
            )
        ):
            return jsonify({
                "message": "Invalid email or password."
            }), 401

        session.clear()

        session["placement_admin_id"] = user["id"]
        session["placement_role"] = user["role"]

        return jsonify({
            "status": "success",
            "message": "Login successful!",
            "redirect": "/placement/dashboard"
        })

    finally:
        connection.close()


# ==========================================
# PLACEMENT DASHBOARD
# ==========================================

@placement_auth_bp.route("/placement/dashboard")
def placement_dashboard():

    if not session.get("placement_admin_id"):
        return send_from_directory(
            FRONTEND_DIR,
            "placement-login.html"
        )

    return send_from_directory(
        FRONTEND_DIR,
        "placement-dashboard.html"
    )


# ==========================================
# CHECK PLACEMENT LOGIN
# ==========================================

@placement_auth_bp.route("/api/placement/me")
def placement_me():

    admin_id = session.get("placement_admin_id")

    if not admin_id:
        return jsonify({
            "message": "Please log in first."
        }), 401

    connection = get_connection()

    try:

        user = connection.execute("""
            SELECT id, email, role
            FROM placement_users
            WHERE id = ? AND active = 1
        """, (admin_id,)).fetchone()

        if not user:
            session.clear()

            return jsonify({
                "message": "Account not found."
            }), 401

        return jsonify({
            "status": "success",
            "user": dict(user)
        })

    finally:
        connection.close()


# ==========================================
# PLACEMENT CELL LOGOUT
# ==========================================

@placement_auth_bp.route(
    "/api/placement/logout",
    methods=["POST"]
)
def placement_logout():

    session.clear()

    return jsonify({
        "status": "success",
        "message": "Logged out successfully."
    })