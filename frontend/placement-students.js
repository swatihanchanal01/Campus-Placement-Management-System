let allStudents = [];

let departmentChart = null;
let semesterChart = null;


// ==========================================
// SAFE HTML
// ==========================================

function escapeHTML(value) {

    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);

}


// ==========================================
// LOAD STUDENTS
// ==========================================

async function loadStudents() {

    const table = document.getElementById("studentTable");

    table.innerHTML = `
        <tr>
            <td colspan="8" class="loading">
                Loading student records...
            </td>
        </tr>
    `;

    try {

        const response = await fetch(
            "/api/placement/students",
            {
                credentials: "same-origin"
            }
        );

        if (response.status === 401) {

            window.location.href = "/placement/login";
            return;

        }

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Unable to load students.");
        }

        allStudents = result.students || [];

        updateStatistics(result.stats);

        populateFilters(
            result.departments,
            result.semesters
        );

        renderDepartmentChart(result.departments);

        renderSemesterChart(result.semesters);

        renderStudents(allStudents);

    } catch (error) {

        console.error(error);

        table.innerHTML = `
            <tr>
                <td colspan="8" class="empty-state">
                    Unable to load student records.
                    Please refresh the page.
                </td>
            </tr>
        `;

    }

}


// ==========================================
// UPDATE STATISTICS
// ==========================================

function updateStatistics(stats) {

    document.getElementById("totalStudents").textContent =
        stats.total_students;

    document.getElementById("eligibleStudents").textContent =
        stats.eligible_students;

    document.getElementById("notEligibleStudents").textContent =
        stats.not_eligible_students;

    document.getElementById("averageCGPA").textContent =
        Number(stats.average_cgpa).toFixed(2);

}


// ==========================================
// FILTER DROPDOWNS
// ==========================================

function populateFilters(departments, semesters) {

    const departmentFilter =
        document.getElementById("departmentFilter");

    const semesterFilter =
        document.getElementById("semesterFilter");

    const selectedDepartment = departmentFilter.value;

    const selectedSemester = semesterFilter.value;

    departmentFilter.innerHTML =
        `<option value="">All Departments</option>`;

    departments.forEach(department => {

        departmentFilter.innerHTML += `
            <option value="${escapeHTML(department.code)}">
                ${escapeHTML(department.department)}
            </option>
        `;

    });

    semesterFilter.innerHTML =
        `<option value="">All Semesters</option>`;

    semesters.forEach(semester => {

        semesterFilter.innerHTML += `
            <option value="${semester.semester_number}">
                ${escapeHTML(semester.semester_name)}
            </option>
        `;

    });

    departmentFilter.value = selectedDepartment;

    semesterFilter.value = selectedSemester;

}


// ==========================================
// RENDER STUDENTS
// ==========================================

function renderStudents(students) {

    const table = document.getElementById("studentTable");

    document.getElementById("recordCount").textContent =
        `${students.length} Students`;

    if (students.length === 0) {

        table.innerHTML = `
            <tr>
                <td colspan="8" class="empty-state">
                    No matching student records found.
                </td>
            </tr>
        `;

        return;

    }

    table.innerHTML = students.map(student => {

        const eligible =
            student.eligibility === "Eligible";

        return `

            <tr>

                <td>
                    <span class="student-name">
                        ${escapeHTML(student.name)}
                    </span>
                </td>

                <td>
                    ${escapeHTML(student.usn || "—")}
                </td>

                <td>
                    ${escapeHTML(student.department_name || "—")}
                </td>

                <td>
                    ${escapeHTML(student.semester_name || "—")}
                </td>

                <td>
                    ${student.cgpa ?? "—"}
                </td>

                <td>
                    ${student.eligible_drives}
                </td>

                <td>
                    <span class="eligibility-badge ${
                        eligible ? "eligible" : "not-eligible"
                    }">
                        ${escapeHTML(student.eligibility)}
                    </span>
                </td>

                <td>
                    <button
                        class="view-btn"
                        onclick="viewStudent(${student.id})">
                        View
                    </button>
                </td>

            </tr>

        `;

    }).join("");

}


// ==========================================
// SEARCH AND FILTERS
// ==========================================

function applyFilters() {

    const search = document
        .getElementById("searchInput")
        .value
        .toLowerCase()
        .trim();

    const department =
        document.getElementById("departmentFilter").value;

    const semester =
        document.getElementById("semesterFilter").value;

    const eligibility =
        document.getElementById("eligibilityFilter").value;

    const filtered = allStudents.filter(student => {

        const matchesSearch =
            !search ||
            String(student.name || "").toLowerCase().includes(search) ||
            String(student.usn || "").toLowerCase().includes(search) ||
            String(student.email || "").toLowerCase().includes(search);

        const matchesDepartment =
            !department || student.department_code === department;

        const matchesSemester =
            !semester ||
            String(student.semester_number) === semester;

        const matchesEligibility =
            !eligibility || student.eligibility === eligibility;

        return (
            matchesSearch &&
            matchesDepartment &&
            matchesSemester &&
            matchesEligibility
        );

    });

    renderStudents(filtered);

}


function resetFilters() {

    document.getElementById("searchInput").value = "";

    document.getElementById("departmentFilter").value = "";

    document.getElementById("semesterFilter").value = "";

    document.getElementById("eligibilityFilter").value = "";

    renderStudents(allStudents);

}


// ==========================================
// DEPARTMENT CHART
// ==========================================

function renderDepartmentChart(departments) {

    const context = document
        .getElementById("departmentChart")
        .getContext("2d");

    if (departmentChart) {
        departmentChart.destroy();
    }

    departmentChart = new Chart(context, {

        type: "bar",

        data: {

            labels: departments.map(item => item.department),

            datasets: [{

                label: "Students",

                data: departments.map(item => item.total),

                backgroundColor: "#8b5cf6",

                borderRadius: 6

            }]

        },

        options: {

            responsive: true,

            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                }
            },

            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0
                    }
                }
            }

        }

    });

}


// ==========================================
// SEMESTER CHART
// ==========================================

function renderSemesterChart(semesters) {

    const context = document
        .getElementById("semesterChart")
        .getContext("2d");

    if (semesterChart) {
        semesterChart.destroy();
    }

    semesterChart = new Chart(context, {

        type: "doughnut",

        data: {

            labels: semesters.map(item => item.semester_name),

            datasets: [{

                data: semesters.map(item => item.total),

                backgroundColor: [
                    "#8b5cf6",
                    "#3b82f6",
                    "#22c55e",
                    "#f59e0b",
                    "#ec4899",
                    "#14b8a6",
                    "#6366f1",
                    "#f97316"
                ],

                borderWidth: 0

            }]

        },

        options: {

            responsive: true,

            maintainAspectRatio: false,

            plugins: {
                legend: {
                    position: "bottom"
                }
            }

        }

    });

}


// ==========================================
// VIEW STUDENT DETAILS
// ==========================================

async function viewStudent(studentId) {

    const modal = document.getElementById("studentModal");

    const details = document.getElementById("studentDetails");

    modal.classList.add("show");

    details.innerHTML = "Loading student details...";

    try {

        const response = await fetch(
            `/api/placement/students/${studentId}`,
            {
                credentials: "same-origin"
            }
        );

        if (response.status === 401) {

            window.location.href = "/placement/login";
            return;

        }

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Unable to load student.");
        }

        const student = result.student;

        const applications = result.applications || [];

        let applicationHTML = "";

        if (applications.length === 0) {

            applicationHTML = `
                <p class="empty-state">
                    No placement applications found.
                </p>
            `;

        } else {

            applicationHTML = applications.map(application => `

                <div class="application-item">

                    <strong>
                        ${escapeHTML(application.company_name || "Unknown Company")}
                    </strong>

                    <div>
                        ${escapeHTML(application.job_role || "—")}
                    </div>

                    <small>
                        Status:
                        ${escapeHTML(application.status || "Pending")}
                        |
                        Applied:
                        ${escapeHTML(application.applied_at || "—")}
                    </small>

                </div>

            `).join("");

        }

        details.innerHTML = `

            <div class="details-grid">

                <div class="detail-item">
                    <span>Full Name</span>
                    <strong>${escapeHTML(student.name)}</strong>
                </div>

                <div class="detail-item">
                    <span>USN</span>
                    <strong>${escapeHTML(student.usn || "—")}</strong>
                </div>

                <div class="detail-item">
                    <span>Email</span>
                    <strong>${escapeHTML(student.email)}</strong>
                </div>

                <div class="detail-item">
                    <span>Phone</span>
                    <strong>${escapeHTML(student.phone || "—")}</strong>
                </div>

                <div class="detail-item">
                    <span>Department</span>
                    <strong>${escapeHTML(student.department_name || "—")}</strong>
                </div>

                <div class="detail-item">
                    <span>Semester</span>
                    <strong>${escapeHTML(student.semester_name || "—")}</strong>
                </div>

                <div class="detail-item">
                    <span>CGPA</span>
                    <strong>${escapeHTML(student.cgpa ?? "Not provided")}</strong>
                </div>

                <div class="detail-item">
                    <span>USN</span>
                    <strong>${escapeHTML(student.usn || "—")}</strong>
                </div>

            </div>

            <div class="modal-section">

                <h3>Placement Applications</h3>

                ${applicationHTML}

            </div>

        `;

    } catch (error) {

        console.error(error);

        details.innerHTML = `
            <p class="empty-state">
                Unable to load student details.
            </p>
        `;

    }

}


// ==========================================
// CLOSE MODAL
// ==========================================

function closeModal() {

    document
        .getElementById("studentModal")
        .classList.remove("show");

}


// Close modal when clicking outside

document.getElementById("studentModal").addEventListener(
    "click",
    function(event) {

        if (event.target === this) {
            closeModal();
        }

    }
);


// ==========================================
// LOGOUT
// ==========================================

async function logout() {

    try {

        const response = await fetch(
            "/api/placement/logout",
            {
                method: "POST",
                credentials: "same-origin"
            }
        );

        if (response.ok) {

            window.location.href = "/placement/login";

        } else {

            alert("Unable to logout.");

        }

    } catch (error) {

        alert("Unable to logout.");

    }

}


// ==========================================
// EVENT LISTENERS
// ==========================================

document.addEventListener("DOMContentLoaded", () => {

    loadStudents();

    document.getElementById("searchInput")
        .addEventListener("input", applyFilters);

    document.getElementById("departmentFilter")
        .addEventListener("change", applyFilters);

    document.getElementById("semesterFilter")
        .addEventListener("change", applyFilters);

    document.getElementById("eligibilityFilter")
        .addEventListener("change", applyFilters);

});