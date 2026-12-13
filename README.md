# Campus Placement Management System

## Project Overview

The **Campus Placement Management System** is a web-based application developed to simplify and manage campus placement activities within a college.

The system provides separate interfaces for students and the Placement Cell. Students can manage their profiles, explore placement opportunities, apply for drives and track their placement progress. The Placement Cell can manage students, companies, placement drives, applications, assessments, interviews and reports.

## Technologies Used

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python, Flask
- **Database:** SQLite
- **Security:** Password hashing and session management
- **Libraries:** Flask-CORS, Werkzeug

## Main Features

### 1. Student Portal

- Student registration and login
- Student dashboard
- Profile management
- Resume upload
- Technical and soft skills management
- Placement drive viewing
- Placement application tracking
- Notifications
- Placement eligibility checking
- Career roadmap
- Analytics dashboard
- Account settings

### 2. Placement Cell Portal

- Secure Placement Cell login
- Placement dashboard
- Student management
- Company management
- Placement drive management
- Application management
- Mock assessments
- Interview and recruitment round management
- Reports and analytics

### 3. Database Management

- Student information management
- Department management
- Semester management
- Company and placement drive records
- Application records
- Student profile and resume records

## Project Structure

```text
Campus-Placement-Management-System/
│
├── backend/
│   ├── app.py
│   ├── database.py
│   ├── placement_routes.py
│   ├── analytics_routes.py
│   ├── notification_routes.py
│   ├── placement_auth.py
│   ├── placement_dashboard_routes.py
│   ├── placement_student_routes.py
│   ├── placement_company_routes.py
│   ├── placement_drive_management.py
│   ├── placement_application_management.py
│   ├── placement_assessment_routes.py
│   ├── placement_interview_routes.py
│   └── placement_reports_routes.py
│
├── frontend/
│   ├── static/
│   ├── templates/
│   └── HTML, CSS and JS files
│
├── uploads/
├── run.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.10 or above
- Visual Studio Code
- Web browser

### Step 1: Clone the repository

```bash
git clone https://github.com/swathihanchanal01/Campus-Placement-Management-System.git
```

### Step 2: Open the project folder

```bash
cd Campus-Placement-Management-System
```

### Step 3: Create a virtual environment

```bash
python -m venv .venv
```

### Step 4: Activate the virtual environment

**Windows:**

```bash
.venv\Scripts\activate
```

### Step 5: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Run the application

```bash
python run.py
```

### Step 7: Open the application

Open your browser and visit:

```text
http://127.0.0.1:5000/
```

## Future Enhancements

- Email notifications and automated alerts
- Improved placement analytics
- Advanced student performance tracking
- Enhanced account activation and password management
- Online deployment and accessibility

## Project Team

Developed as a college academic project by:

- Swati
- Sneha
- Sobiya
- Shivani

**Academic Year:** 2024–2028

## Note

This project is developed for academic purposes. Use fictional or authorized sample data when testing. Do not upload confidential student information, passwords, database files or actual resumes to the public repository.

---

**Campus Placement Management System**  
*Simplifying Campus Recruitment Through Technology.*
