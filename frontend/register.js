
const API_URL = "http://127.0.0.1:5000";

// Get form elements
const registrationForm = document.getElementById("registrationForm");
const departmentSelect = document.getElementById("department");
const semesterSelect = document.getElementById("semester");
const usnInput = document.getElementById("usn");
const formMessage = document.getElementById("formMessage");


// ----------------------------------
// LOAD DEPARTMENTS
// ----------------------------------

async function loadDepartments() {

    try {
        const response = await fetch(`${API_URL}/api/departments`);

        if (!response.ok) {
            throw new Error("Department loading failed");
        }

        const departments = await response.json();

        departmentSelect.innerHTML =
            '<option value="">Select Department</option>';

        departments.forEach(department => {

            const option = document.createElement("option");

            option.value = department.id;
            option.textContent =
                department.code + " - " + department.name;

            departmentSelect.appendChild(option);
        });

    } catch (error) {

        departmentSelect.innerHTML =
            '<option value="">Unable to load departments</option>';

        console.error(error);
    }
}


// ----------------------------------
// LOAD SEMESTERS
// ----------------------------------

async function loadSemesters() {

    try {
        const response = await fetch(`${API_URL}/api/semesters`);

        if (!response.ok) {
            throw new Error("Semester loading failed");
        }

        const semesters = await response.json();

        semesterSelect.innerHTML =
            '<option value="">Select Semester</option>';

        semesters.forEach(semester => {

            const option = document.createElement("option");

            option.value = semester.id;
            option.textContent = semester.semester_name;

            semesterSelect.appendChild(option);
        });

    } catch (error) {

        semesterSelect.innerHTML =
            '<option value="">Unable to load semesters</option>';

        console.error(error);
    }
}


// ----------------------------------
// AUTOMATIC USN UPPERCASE
// ----------------------------------

usnInput.addEventListener("input", function () {

    this.value = this.value.toUpperCase();

});


// ----------------------------------
// STUDENT REGISTRATION
// ----------------------------------

registrationForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    formMessage.textContent = "";
    formMessage.style.color = "red";

    // Collect values

    const name = document.getElementById("name").value.trim();
    const usn = usnInput.value.trim().toUpperCase();
    const email = document.getElementById("email").value.trim();
    const phone = document.getElementById("phone").value.trim();
    const department_id = departmentSelect.value;
    const semester_id = semesterSelect.value;
    const cgpa = document.getElementById("cgpa").value;
    const password = document.getElementById("password").value;
    const confirmPassword =
        document.getElementById("confirmPassword").value;

    // USN validation

    const usnPattern =
        /^[1-9]BL\d{2}(CS|IS|EC|EE|ME|CV|AI)\d{3}$/;

    if (!usnPattern.test(usn)) {
        formMessage.textContent =
            "Invalid USN! Example: 2BL24CS156";
        return;
    }

    // Password validation

    if (password.length < 8) {
        formMessage.textContent =
            "Password must contain at least 8 characters.";
        return;
    }

    if (password !== confirmPassword) {
        formMessage.textContent =
            "Passwords do not match.";
        return;
    }

    // Department and semester validation

    if (!department_id || !semester_id) {
        formMessage.textContent =
            "Please select your department and semester.";
        return;
    }

    // Prepare registration data

    const studentData = {
        name: name,
        usn: usn,
        email: email,
        phone: phone,
        department_id: department_id,
        semester_id: semester_id,
        cgpa: cgpa,
        password: password
    };

    // Disable button while submitting

    const submitButton =
        registrationForm.querySelector('button[type="submit"]');

    submitButton.disabled = true;
    submitButton.textContent = "Creating Account...";

    try {

        const response = await fetch(`${API_URL}/api/register`, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(studentData)

        });

        const result = await response.json();

        if (response.ok) {

            formMessage.style.color = "green";
            formMessage.textContent =
                "Registration successful! Your account has been created.";

            registrationForm.reset();

        } else {

            formMessage.style.color = "red";
            formMessage.textContent =
                result.message || "Registration failed.";

        }

    } catch (error) {

        formMessage.style.color = "red";
        formMessage.textContent =
            "Cannot connect to the backend. Please check your server.";

        console.error("Registration error:", error);

    } finally {

        submitButton.disabled = false;
        submitButton.textContent = "Create Account";

    }

});


// ----------------------------------
// LOAD DATA WHEN PAGE OPENS
// ----------------------------------

document.addEventListener("DOMContentLoaded", function () {

    loadDepartments();
    loadSemesters();

});
