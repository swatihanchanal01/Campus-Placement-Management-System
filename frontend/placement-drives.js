const drivesContainer = document.getElementById("drivesContainer");
const driveMessage = document.getElementById("driveMessage");

async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
        credentials: "same-origin",
        ...options,
        headers: {
            ...(options.headers || {})
        }
    });

    if (response.status === 401) {
        window.location.href = "/student/login";
        throw new Error("Please log in again.");
    }

    const data = await response.json();

    if (!response.ok) {
        const error = new Error(data.message || "Something went wrong.");
        error.data = data;
        throw error;
    }

    return data;
}

function showMessage(message, type = "error") {
    driveMessage.textContent = message;
    driveMessage.className = `message ${type}`;
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}

async function loadPlacementDrives() {
    drivesContainer.innerHTML = "<p>Loading placement drives...</p>";
    driveMessage.textContent = "";

    try {
        const data = await apiRequest("/api/placement-drives");
        const drives = data.drives || [];

        document.getElementById("totalDrives").textContent = drives.length;

        document.getElementById("eligibleDrives").textContent =
            drives.filter(drive => drive.eligible).length;

        renderDrives(drives);

        // Update the application count from the separate applications API.
        const applicationData = await apiRequest("/api/my-applications");

        document.getElementById("myApplicationCount").textContent =
            (applicationData.applications || []).length;

    } catch (error) {
        drivesContainer.innerHTML =
            `<div class="empty-state">${escapeHTML(error.message)}</div>`;
    }
}

function renderDrives(drives) {
    if (!drives.length) {
        drivesContainer.innerHTML =
            '<div class="empty-state">No placement drives available right now.</div>';
        return;
    }

    drivesContainer.innerHTML = drives.map(drive => {
        let eligibilityHTML = "";
        let buttonHTML = "";

        if (drive.already_applied) {
            eligibilityHTML = `
                <div class="eligibility-box applied-box">
                    You have already applied for this drive.
                </div>`;

            buttonHTML = `
                <button class="apply-button" disabled>
                    Already Applied
                </button>`;

        } else if (drive.deadline_passed) {
            eligibilityHTML = `
                <div class="eligibility-box not-eligible-box">
                    Application deadline has passed.
                </div>`;

            buttonHTML = `
                <button class="apply-button" disabled>
                    Applications Closed
                </button>`;

        } else if (drive.eligible) {
            eligibilityHTML = `
                <div class="eligibility-box eligible-box">
                    You are eligible to apply for this drive.
                </div>`;

            buttonHTML = `
                <button class="apply-button"
                    onclick="applyForDrive(${Number(drive.id)})">
                    Apply Now
                </button>`;

        } else {
            const reasons = (drive.eligibility_reasons || [])
                .map(reason => `<div>• ${escapeHTML(reason)}</div>`)
                .join("");

            eligibilityHTML = `
                <div class="eligibility-box not-eligible-box">
                    <strong>Not eligible</strong>
                    ${reasons}
                </div>`;

            buttonHTML = `
                <button class="apply-button" disabled>
                    Not Eligible
                </button>`;
        }

        return `
            <article class="drive-card">

                <div class="drive-top">
                    <div>
                        <div class="company-name">
                            ${escapeHTML(drive.company_name)}
                        </div>

                        <div class="job-role">
                            ${escapeHTML(drive.job_role)}
                        </div>
                    </div>

                    <div class="package">
                        ${escapeHTML(drive.package)}
                    </div>
                </div>

                <p class="description">
                    ${escapeHTML(drive.job_description)}
                </p>

                <div class="drive-info">

                    <div class="info-item">
                        <span>Location</span>
                        <strong>${escapeHTML(drive.location)}</strong>
                    </div>

                    <div class="info-item">
                        <span>Minimum CGPA</span>
                        <strong>${escapeHTML(drive.min_cgpa)}</strong>
                    </div>

                    <div class="info-item">
                        <span>Eligible Departments</span>
                        <strong>${escapeHTML(drive.eligible_departments)}</strong>
                    </div>

                    <div class="info-item">
                        <span>Minimum Semester</span>
                        <strong>${escapeHTML(drive.min_semester)}</strong>
                    </div>

                    <div class="info-item">
                        <span>Last Date to Apply</span>
                        <strong>${escapeHTML(drive.application_deadline)}</strong>
                    </div>

                </div>

                ${eligibilityHTML}
                ${buttonHTML}

            </article>
        `;
    }).join("");
}

async function applyForDrive(driveId) {
    const confirmed = confirm(
        "Are you sure you want to apply for this placement drive?"
    );

    if (!confirmed) return;

    try {
        const data = await apiRequest(
            `/api/placement-drives/${driveId}/apply`,
            { method: "POST" }
        );

        showMessage(data.message, "success");

        await loadPlacementDrives();

    } catch (error) {
        const reasons = error.data?.reasons || [];
        showMessage(
            error.message + (reasons.length ? " " + reasons.join(" ") : ""),
            "error"
        );
    }
}

document.getElementById("refreshButton").addEventListener(
    "click",
    loadPlacementDrives
);

loadPlacementDrives();