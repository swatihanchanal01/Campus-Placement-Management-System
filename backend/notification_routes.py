import os
import sqlite3

from flask import Blueprint, jsonify, session, send_from_directory


notification_bp = Blueprint("notifications", __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "placement.db")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize_notification_tables():

    connection = get_connection()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                notification_type TEXT NOT NULL,
                related_id INTEGER NOT NULL DEFAULT 0,
                is_read INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(student_id, notification_type, related_id),
                FOREIGN KEY(student_id) REFERENCES students(id)
            )
        """)

        # New placement drive notification.
        # Only students meeting the eligibility criteria receive it.

        connection.execute("""
            CREATE TRIGGER IF NOT EXISTS notify_new_placement_drive
            AFTER INSERT ON placement_drives
            BEGIN

                INSERT OR IGNORE INTO notifications (
                    student_id,
                    title,
                    message,
                    notification_type,
                    related_id
                )

                SELECT
                    s.id,
                    'New Placement Drive',
                    'A new opportunity is available at '
                    || NEW.company_name
                    || ' for '
                    || NEW.job_role
                    || '.',
                    'new_drive',
                    NEW.id

                FROM students s

                LEFT JOIN departments d
                    ON s.department_id = d.id

                LEFT JOIN semesters sem
                    ON s.semester_id = sem.id

                WHERE
                    s.cgpa >= NEW.min_cgpa

                    AND (
                        UPPER(NEW.eligible_departments) = 'ALL'
                        OR INSTR(
                            ',' || UPPER(NEW.eligible_departments) || ',',
                            ',' || UPPER(COALESCE(d.code, '')) || ','
                        ) > 0
                    )

                    AND sem.semester_number >= NEW.min_semester;

            END
        """)

        # Application submitted notification.

        connection.execute("""
            CREATE TRIGGER IF NOT EXISTS notify_application_submitted
            AFTER INSERT ON placement_applications
            BEGIN

                INSERT OR IGNORE INTO notifications (
                    student_id,
                    title,
                    message,
                    notification_type,
                    related_id
                )

                SELECT
                    NEW.student_id,
                    'Application Submitted',
                    'Your application for '
                    || d.job_role
                    || ' at '
                    || d.company_name
                    || ' was submitted successfully.',
                    'application_submitted',
                    NEW.id

                FROM placement_drives d

                WHERE d.id = NEW.drive_id;

            END
        """)

        # Application status updated notification.

        connection.execute("""
            CREATE TRIGGER IF NOT EXISTS notify_application_status
            AFTER UPDATE OF status ON placement_applications

            WHEN OLD.status != NEW.status

            BEGIN

                INSERT INTO notifications (
                    student_id,
                    title,
                    message,
                    notification_type,
                    related_id
                )

                SELECT
                    NEW.student_id,
                    'Application Status Updated',
                    'Your application for '
                    || d.job_role
                    || ' at '
                    || d.company_name
                    || ' is now '
                    || NEW.status
                    || '.',
                    'status_updated',
                    NEW.id

                FROM placement_drives d

                WHERE d.id = NEW.drive_id

                ON CONFLICT(student_id, notification_type, related_id)
                DO UPDATE SET
                    title = excluded.title,
                    message = excluded.message,
                    is_read = 0,
                    created_at = CURRENT_TIMESTAMP;

            END
        """)

        connection.commit()

        print("Notification tables and triggers initialized!")

    finally:
        connection.close()


# ==========================================
# STUDENT PAGE
# ==========================================

@notification_bp.route("/student/notifications")
def notifications_page():

    if not session.get("student_id"):
        return send_from_directory(FRONTEND_DIR, "login.html")

    return send_from_directory(
        FRONTEND_DIR,
        "notifications.html"
    )


# ==========================================
# GENERATE DEADLINE REMINDERS
# ==========================================

def generate_deadline_reminders(connection, student_id):

    connection.execute("""

        INSERT OR IGNORE INTO notifications (
            student_id,
            title,
            message,
            notification_type,
            related_id
        )

        SELECT
            ?,
            'Placement Deadline Approaching',
            'The application deadline for '
            || d.company_name
            || ' - '
            || d.job_role
            || ' is approaching.',
            'deadline_reminder',
            d.id

        FROM placement_drives d

        JOIN students s
            ON s.id = ?

        LEFT JOIN departments dep
            ON s.department_id = dep.id

        LEFT JOIN semesters sem
            ON s.semester_id = sem.id

        WHERE
            date(d.application_deadline)
            BETWEEN date('now') AND date('now', '+3 days')

            AND s.cgpa >= d.min_cgpa

            AND (
                UPPER(d.eligible_departments) = 'ALL'
                OR INSTR(
                    ',' || UPPER(d.eligible_departments) || ',',
                    ',' || UPPER(COALESCE(dep.code, '')) || ','
                ) > 0
            )

            AND sem.semester_number >= d.min_semester

            AND NOT EXISTS (
                SELECT 1
                FROM placement_applications a
                WHERE a.student_id = ?
                AND a.drive_id = d.id
            )

    """, (student_id, student_id, student_id))


# ==========================================
# GET STUDENT NOTIFICATIONS
# ==========================================

@notification_bp.route("/api/notifications", methods=["GET"])
def get_notifications():

    student_id = session.get("student_id")

    if not student_id:
        return jsonify({"message": "Please log in first."}), 401

    connection = get_connection()

    try:

        generate_deadline_reminders(connection, student_id)

        connection.commit()

        notifications = connection.execute("""

            SELECT *
            FROM notifications

            WHERE student_id = ?

            ORDER BY created_at DESC, id DESC

        """, (student_id,)).fetchall()

        return jsonify({
            "status": "success",
            "notifications": [
                dict(row) for row in notifications
            ]
        })

    except sqlite3.Error as error:

        return jsonify({"message": str(error)}), 500

    finally:
        connection.close()


# ==========================================
# UNREAD COUNT
# ==========================================

@notification_bp.route(
    "/api/notifications/count",
    methods=["GET"]
)
def notification_count():

    student_id = session.get("student_id")

    if not student_id:
        return jsonify({"message": "Please log in first."}), 401

    connection = get_connection()

    try:

        generate_deadline_reminders(connection, student_id)
        connection.commit()

        row = connection.execute("""

            SELECT COUNT(*) AS unread_count

            FROM notifications

            WHERE student_id = ?
            AND is_read = 0

        """, (student_id,)).fetchone()

        return jsonify({
            "status": "success",
            "unread_count": row["unread_count"]
        })

    finally:
        connection.close()


# ==========================================
# MARK ONE NOTIFICATION AS READ
# ==========================================

@notification_bp.route(
    "/api/notifications/<int:notification_id>/read",
    methods=["PUT"]
)
def mark_notification_read(notification_id):

    student_id = session.get("student_id")

    if not student_id:
        return jsonify({"message": "Please log in first."}), 401

    connection = get_connection()

    try:

        cursor = connection.execute("""

            UPDATE notifications

            SET is_read = 1

            WHERE id = ?
            AND student_id = ?

        """, (notification_id, student_id))

        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({
                "message": "Notification not found."
            }), 404

        return jsonify({
            "status": "success",
            "message": "Notification marked as read."
        })

    finally:
        connection.close()


# ==========================================
# MARK ALL AS READ
# ==========================================

@notification_bp.route(
    "/api/notifications/read-all",
    methods=["PUT"]
)
def mark_all_notifications_read():

    student_id = session.get("student_id")

    if not student_id:
        return jsonify({"message": "Please log in first."}), 401

    connection = get_connection()

    try:

        connection.execute("""

            UPDATE notifications

            SET is_read = 1

            WHERE student_id = ?

        """, (student_id,))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "All notifications marked as read."
        })

    finally:
        connection.close()


# ==========================================
# DELETE ONE NOTIFICATION
# ==========================================

@notification_bp.route(
    "/api/notifications/<int:notification_id>",
    methods=["DELETE"]
)
def delete_notification(notification_id):

    student_id = session.get("student_id")

    if not student_id:
        return jsonify({"message": "Please log in first."}), 401

    connection = get_connection()

    try:

        cursor = connection.execute("""

            DELETE FROM notifications

            WHERE id = ?
            AND student_id = ?

        """, (notification_id, student_id))

        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({
                "message": "Notification not found."
            }), 404

        return jsonify({
            "status": "success",
            "message": "Notification deleted."
        })

    finally:
        connection.close()


# ==========================================
# CLEAR ALL READ NOTIFICATIONS
# ==========================================

@notification_bp.route(
    "/api/notifications/clear-read",
    methods=["DELETE"]
)
def clear_read_notifications():

    student_id = session.get("student_id")

    if not student_id:
        return jsonify({"message": "Please log in first."}), 401

    connection = get_connection()

    try:

        connection.execute("""

            DELETE FROM notifications

            WHERE student_id = ?
            AND is_read = 1

        """, (student_id,))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Read notifications cleared."
        })

    finally:
        connection.close()