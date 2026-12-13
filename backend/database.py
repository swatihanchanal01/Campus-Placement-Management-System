
import sqlite3
import os

# Find the main project folder
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "placement.db")


def create_database():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create student table if it does not exist
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    # Create departments table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS departments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL
        )
    """)

    # Create semesters table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS semesters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            semester_number INTEGER UNIQUE NOT NULL,
            semester_name TEXT NOT NULL
        )
    """)

    # Add new columns to existing student table
    cursor.execute("PRAGMA table_info(students)")
    existing_columns = [row[1] for row in cursor.fetchall()]

    new_columns = {
        "usn": "TEXT",
        "phone": "TEXT",
        "department_id": "INTEGER",
        "semester_id": "INTEGER",
        "cgpa": "REAL"
    }

    for column, data_type in new_columns.items():
        if column not in existing_columns:
            cursor.execute(
                f"ALTER TABLE students ADD COLUMN {column} {data_type}"
            )

    # Prevent duplicate USNs
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS
        unique_student_usn ON students(usn)
    """)

    # Insert college departments
    departments = [
        ("CSE", "Computer Science Engineering"),
        ("ISE", "Information Science Engineering"),
        ("ECE", "Electronics and Communication Engineering"),
        ("EEE", "Electrical and Electronics Engineering"),
        ("ME", "Mechanical Engineering"),
        ("CE", "Civil Engineering"),
        ("AIML", "Artificial Intelligence and Machine Learning")
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO departments (code, name)
        VALUES (?, ?)
    """, departments)

    # Insert semesters
    semesters = [
        (1, "1st Semester"),
        (2, "2nd Semester"),
        (3, "3rd Semester"),
        (4, "4th Semester"),
        (5, "5th Semester"),
        (6, "6th Semester"),
        (7, "7th Semester"),
        (8, "8th Semester")
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO semesters
        (semester_number, semester_name)
        VALUES (?, ?)
    """, semesters)

    conn.commit()
    conn.close()

    print("Database upgraded successfully!")
    print("7 Departments added.")
    print("8 Semesters added.")
    print("Student table updated.")


if __name__ == "__main__":
    create_database()
