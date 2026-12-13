// ==================================================
// PLACEMENT DRIVE MANAGEMENT
// ==================================================

const drivesContainer = document.getElementById("drivesContainer");
const driveModal = document.getElementById("driveModal");
const applicationsModal = document.getElementById("applicationsModal");
const driveForm = document.getElementById("driveForm");

let searchTimer;


// ==================================================
// HELPER FUNCTIONS
// ==================================================

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}


async function apiRequest(url, options = {}) {

    const response = await fetch(url, {
        credentials: "same-origin",
        ...options,
        headers: {
            ...(options.body ? { "Content-Type": "application/json" } : {}),
            ...(options.headers || {})
        }
    });

    let data = {};

    try {
        data = await response.json();
    } catch {
        throw new Error("Invalid server response.");
    }

    if (response.status === 401) {
        window.location.href = "/placement/login";
        throw new Error("Please log in again.");
    }

    if (!response.ok) {
        throw new Error(data.message || "Something went wrong.");
    }

    return data;
}


// ==================================================
// LOAD STATISTICS
// ==================================================

async function loadStats() {

    try {

        const data = await apiRequest("/api/placement/drive-stats");

        document.getElementById("totalDrives").textContent =
            data.total_drives ?? 0;

        document.getElementById("openDrives").textContent =
            data.open_drives ?? 0;

        document.getElementById("upcomingDrives").textContent =
            data.upcoming_drives ?? 0;

        document.getElementById("expiredDrives").textContent =
            data.expired_drives ?? 0;

        document.getElementById("totalApplications").textContent =
            data.total_applications ?? 0;

    } catch (error) {
        console.error(error);
    }
}


// ==================================================
// LOAD COMPANIES
// ==================================================

async function loadCompanies(selectedCompany = "") {

    const select = document.getElementById("companyName");

    try {

        const data = await apiRequest(
            "/api/placement/drive-company-options"
        );

        select.innerHTML =
            '<option value="">Select Company</option>';

        (data.companies || []).forEach(company => {

            const option = document.createElement("option");

            option.value = company;
            option.textContent = company;

            if (company === selectedCompany) {
                option.selected = true;
            }

            select.appendChild(option);

        });

        if (!data.companies || data.companies.length === 0) {

            select.innerHTML =
                '<option value="">No active companies available</option>';

        }

    } catch (error) {

        alert(error.message);
    }
}


// ==================================================
// LOAD DRIVES
// ==================================================

async function loadDrives() {

    drivesContainer.innerHTML =
        '<div class="loading">Loading placement drives...</div>';

    const search = document.getElementById("searchInput").value.trim();
    const status = document.getElementById("statusFilter").value;

    const params = new URLSearchParams({
        search,
        status
    });

    try {

        const data = await apiRequest(
            `/api/placement/drives?${params.toString()}`
        );

        renderDrives(data.drives || []);

    } catch (error) {

        drivesContainer.innerHTML =
            `<div class="empty-state">${escapeHTML(error.message)}</div>`;

    }
}


// ==================================================
// RENDER DRIVES
// ==================================================

function renderDrives(drives) {

    if (!drives.length) {

        drivesContainer.innerHTML =
            '<div class="empty-state">No placement drives found.</div>';

        return;
    }

    const today = new Date();
    today.setHours(0, 0, 0, 0);

    drivesContainer.innerHTML = drives.map(drive => {

        const deadline = new Date(
            drive.application_deadline + "T00:00:00"
        );

        const driveDate = drive.drive_date
            ? new Date(drive.drive_date + "T00:00:00")
            : null;

        let status = "Open";
        let statusClass = "status-open";

        if (deadline < today) {

            status = "Expired";
            statusClass = "status-expired";

        } else if (driveDate && driveDate > today) {

            status = "Upcoming";
            statusClass = "status-upcoming";

        }

        return `

            <div class="drive-card">

                <div class="drive-top">

                    <div>
                        <h3>${escapeHTML(drive.company_name)}</h3>

                        <p class="drive-role">
                            ${escapeHTML(drive.job_role)}
                        </p>
                    </div>

                    <span class="status-badge ${statusClass}">
                        ${status}
                    </span>

                </div>

                <div class="drive-details">

                    <div class="detail-item">
                        <span>Package</span>
                        <strong>${escapeHTML(drive.package)}</strong>
                    </div>

                    <div class="detail-item">
                        <span>Location</span>
                        <strong>${escapeHTML(drive.location)}</strong>
                    </div>

                    <div class="detail-item">
                        <span>Minimum CGPA</span>
                        <strong>${escapeHTML(drive.min_cgpa)}</strong>
                    </div>

                    <div class="detail-item">
                        <span>Minimum Semester</span>
                        <strong>${escapeHTML(drive.min_semester)}</strong>
                    </div>

                    <div class="detail-item">
                        <span>Drive Date</span>
                        <strong>${escapeHTML(drive.drive_date || "Not specified")}</strong>
                    </div>

                    <div class="detail-item">
                        <span>Application Deadline</span>
                        <strong>${escapeHTML(drive.application_deadline)}</strong>
                    </div>

                    <div class="detail-item">
                        <span>Applications Received</span>
                        <strong>${escapeHTML(drive.application_count ?? 0)}</strong>
                    </div>

                    <div class="detail-item">
                        <span>Eligible Departments</span>
                        <strong>${escapeHTML(drive.eligible_departments)}</strong>
                    </div>

                </div>

                <p class="drive-description">
                    ${escapeHTML(drive.job_description)}
                </p>

                <div class="drive-actions">

                    <button
                        class="action-btn view-btn"
                        onclick="viewApplications(${Number(drive.id)})">
                        View Applications
                    </button>

                    <button
                        class="action-btn edit-btn"
                        onclick="editDrive(${Number(drive.id)})">
                        Edit
                    </button>

                    <button
                        class="action-btn delete-btn"
                        onclick="deleteDrive(${Number(drive.id)})">
                        Delete
                    </button>

                </div>

            </div>

        `;

    }).join("");

}


// ==================================================
// ADD DRIVE
// ==================================================

document.getElementById("addDriveBtn").addEventListener(
    "click",
    async () => {

        driveForm.reset();

        document.getElementById("driveId").value = "";

        document.getElementById("modalTitle").textContent =
            "Add Placement Drive";

        document.getElementById("saveBtn").textContent =
            "Save Drive";

        document.querySelectorAll(
            'input[name="department"]'
        ).forEach(input => {
            input.checked = false;
        });

        await loadCompanies();

        driveModal.classList.add("show");

    }
);


// ==================================================
// CLOSE MODALS
// ==================================================

function closeDriveModal() {
    driveModal.classList.remove("show");
}

document.getElementById("closeModalBtn").addEventListener(
    "click",
    closeDriveModal
);

document.getElementById("cancelBtn").addEventListener(
    "click",
    closeDriveModal
);

document.getElementById("closeApplicationsBtn").addEventListener(
    "click",
    () => applicationsModal.classList.remove("show")
);


// ==================================================
// DEPARTMENT SELECTION
// ==================================================

document.querySelectorAll(
    'input[name="department"]'
).forEach(input => {

    input.addEventListener("change", () => {

        const allCheckbox = document.querySelector(
            'input[name="department"][value="ALL"]'
        );

        const departmentCheckboxes = document.querySelectorAll(
            'input[name="department"]:not([value="ALL"])'
        );

        if (input.value === "ALL" && input.checked) {

            departmentCheckboxes.forEach(item => {
                item.checked = false;
            });

        } else if (input.value !== "ALL" && input.checked) {

            allCheckbox.checked = false;

        }

    });

});


// ==================================================
// GET FORM DATA
// ==================================================

function getDriveFormData() {

    const departments = Array.from(
        document.querySelectorAll(
            'input[name="department"]:checked'
        )
    ).map(input => input.value);

    return {

        company_name:
            document.getElementById("companyName").value,

        job_role:
            document.getElementById("jobRole").value.trim(),

        package:
            document.getElementById("package").value.trim(),

        location:
            document.getElementById("location").value.trim(),

        min_cgpa:
            document.getElementById("minCgpa").value,

        min_semester:
            document.getElementById("minSemester").value,

        drive_date:
            document.getElementById("driveDate").value,

        application_deadline:
            document.getElementById("deadline").value,

        eligible_departments: departments,

        job_description:
            document.getElementById("jobDescription").value.trim()

    };

}


// ==================================================
// SAVE DRIVE
// ==================================================

driveForm.addEventListener("submit", async event => {

    event.preventDefault();

    const driveId = document.getElementById("driveId").value;
    const data = getDriveFormData();

    if (!data.eligible_departments.length) {

        alert("Please select at least one eligible department.");
        return;

    }

    const saveButton = document.getElementById("saveBtn");

    saveButton.disabled = true;
    saveButton.textContent = "Saving...";

    try {

        const url = driveId
            ? `/api/placement/drives/${driveId}`
            : "/api/placement/drives";

        const method = driveId ? "PUT" : "POST";

        const result = await apiRequest(url, {
            method,
            body: JSON.stringify(data)
        });

        alert(result.message);

        closeDriveModal();

        await loadStats();
        await loadDrives();

    } catch (error) {

        alert(error.message);

    } finally {

        saveButton.disabled = false;

        saveButton.textContent = driveId
            ? "Update Drive"
            : "Save Drive";

    }

});


// ==================================================
// EDIT DRIVE
// ==================================================

async function editDrive(id) {

    try {

        const data = await apiRequest(
            `/api/placement/drives/${id}`
        );

        const drive = data.drive;

        if (!drive) {
            throw new Error("Placement drive not found.");
        }

        document.getElementById("driveId").value = drive.id;

        document.getElementById("modalTitle").textContent =
            "Edit Placement Drive";

        document.getElementById("saveBtn").textContent =
            "Update Drive";

        await loadCompanies(drive.company_name);

        document.getElementById("jobRole").value =
            drive.job_role || "";

        document.getElementById("package").value =
            drive.package || "";

        document.getElementById("location").value =
            drive.location || "";

        document.getElementById("minCgpa").value =
            drive.min_cgpa ?? "";

        document.getElementById("minSemester").value =
            drive.min_semester ?? "";

        document.getElementById("driveDate").value =
            drive.drive_date || "";

        document.getElementById("deadline").value =
            drive.application_deadline || "";

        document.getElementById("jobDescription").value =
            drive.job_description || "";

        const departments = (
            drive.eligible_departments || "ALL"
        ).split(",").map(item => item.trim().toUpperCase());

        document.querySelectorAll(
            'input[name="department"]'
        ).forEach(input => {

            input.checked = departments.includes(input.value);

        });

        driveModal.classList.add("show");

    } catch (error) {

        alert(error.message);

    }

}


// ==================================================
// DELETE DRIVE
// ==================================================

async function deleteDrive(id) {

    const confirmed = confirm(
        "Are you sure you want to delete this placement drive?"
    );

    if (!confirmed) return;

    try {

        const result = await apiRequest(
            `/api/placement/drives/${id}`,
            { method: "DELETE" }
        );

        alert(result.message);

        await loadStats();
        await loadDrives();

    } catch (error) {

        alert(error.message);

    }

}


// ==================================================
// VIEW APPLICATIONS
// ==================================================

async function viewApplications(id) {

    const container = document.getElementById(
        "applicationsContainer"
    );

    container.innerHTML = "Loading applications...";

    applicationsModal.classList.add("show");

    try {

        const data = await apiRequest(
            `/api/placement/drives/${id}`
        );

        const drive = data.drive;
        const applications = data.applications || [];

        document.getElementById("applicationsTitle").textContent =
            `${drive.company_name} – ${drive.job_role}`;

        if (!applications.length) {

            container.innerHTML =
                '<div class="empty-state">No students have applied for this drive yet.</div>';

            return;

        }

        container.innerHTML = `

            <div class="table-wrapper">

                <table class="application-table">

                    <thead>

                        <tr>
                            <th>Student Name</th>
                            <th>USN</th>
                            <th>Department</th>
                            <th>CGPA</th>
                            <th>Status</th>
                            <th>Applied At</th>
                        </tr>

                    </thead>

                    <tbody>

                        ${applications.map(student => `

                            <tr>
                                <td>${escapeHTML(student.name)}</td>
                                <td>${escapeHTML(student.usn)}</td>
                                <td>${escapeHTML(student.department || "-")}</td>
                                <td>${escapeHTML(student.cgpa ?? "-")}</td>
                                <td>${escapeHTML(student.status)}</td>
                                <td>${escapeHTML(student.applied_at)}</td>
                            </tr>

                        `).join("")}

                    </tbody>

                </table>

            </div>

        `;

    } catch (error) {

        container.innerHTML =
            `<div class="empty-state">${escapeHTML(error.message)}</div>`;

    }

}


// ==================================================
// SEARCH AND FILTER
// ==================================================

document.getElementById("searchInput").addEventListener(
    "input",
    () => {

        clearTimeout(searchTimer);
        searchTimer = setTimeout(loadDrives, 350);

    }
);


document.getElementById("statusFilter").addEventListener(
    "change",
    loadDrives
);


document.getElementById("refreshBtn").addEventListener(
    "click",
    async () => {

        await loadStats();
        await loadDrives();

    }
);


// ==================================================
// LOGOUT
// ==================================================

document.getElementById("logoutBtn").addEventListener(
    "click",
    async () => {

        if (!confirm("Are you sure you want to logout?")) {
            return;
        }

        try {

            await apiRequest(
                "/api/placement/logout",
                { method: "POST" }
            );

            window.location.href = "/placement/login";

        } catch (error) {

            alert(error.message);

        }

    }
);


// ==================================================
// INITIAL LOAD
// ==================================================

async function initializePage() {

    await loadCompanies();

    await loadStats();

    await loadDrives();

}

initializePage();