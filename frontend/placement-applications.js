const table = document.getElementById("applicationsTable");
const searchInput = document.getElementById("searchInput");
const statusFilter = document.getElementById("statusFilter");

let searchTimer;

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

async function loadStats() {
    try {
        const response = await fetch("/api/placement/application-stats");

        if (response.status === 401) {
            location.href = "/placement/login";
            return;
        }

        const data = await response.json();

        document.getElementById("totalApplications").textContent = data.total || 0;
        document.getElementById("appliedCount").textContent = data.applied || 0;
        document.getElementById("shortlistedCount").textContent = data.shortlisted || 0;
        document.getElementById("selectedCount").textContent = data.selected || 0;
        document.getElementById("rejectedCount").textContent = data.rejected || 0;

    } catch (error) {
        console.error(error);
    }
}

async function loadApplications() {
    table.innerHTML = `
        <tr><td colspan="8">Loading applications...</td></tr>
    `;

    const params = new URLSearchParams({
        search: searchInput.value.trim(),
        status: statusFilter.value
    });

    try {
        const response = await fetch(
            "/api/placement/applications?" + params
        );

        if (response.status === 401) {
            location.href = "/placement/login";
            return;
        }

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Unable to load applications.");
        }

        const applications = data.applications || [];

        if (!applications.length) {
            table.innerHTML = `
                <tr><td colspan="8">No applications found.</td></tr>
            `;
            return;
        }

        table.innerHTML = applications.map(app => {
            const status = String(app.status || "Applied").toLowerCase();

            return `
                <tr>
                    <td>${escapeHTML(app.student_name)}</td>
                    <td>${escapeHTML(app.usn)}</td>
                    <td>${escapeHTML(app.company_name)}</td>
                    <td>${escapeHTML(app.job_role)}</td>
                    <td>${escapeHTML(app.package)}</td>
                    <td>${escapeHTML(app.applied_at)}</td>

                    <td>
                        <span class="status ${escapeHTML(status)}">
                            ${escapeHTML(app.status)}
                        </span>
                    </td>

                    <td>
                        <button class="action-btn"
                            onclick="viewDetails(${Number(app.application_id)})">
                            View
                        </button>

                        <select class="action-btn"
                            onchange="updateStatus(${Number(app.application_id)}, this.value)">

                            <option value="">Update</option>
                            <option value="Applied">Applied</option>
                            <option value="Shortlisted">Shortlisted</option>
                            <option value="Selected">Selected</option>
                            <option value="Rejected">Rejected</option>
                        </select>
                    </td>
                </tr>
            `;
        }).join("");

    } catch (error) {
        table.innerHTML = `
            <tr><td colspan="8">${escapeHTML(error.message)}</td></tr>
        `;
    }
}

async function updateStatus(id, status) {
    if (!status) return;

    if (!confirm("Update this application's status to " + status + "?")) {
        loadApplications();
        return;
    }

    try {
        const response = await fetch(
            `/api/placement/applications/${id}/status`,
            {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ status })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message);
        }

        alert(data.message);

        await loadApplications();
        await loadStats();

    } catch (error) {
        alert(error.message);
    }
}

async function viewDetails(id) {
    const modal = document.getElementById("detailsModal");
    const content = document.getElementById("detailsContent");

    content.innerHTML = "Loading details...";
    modal.style.display = "flex";

    try {
        const response = await fetch(
            `/api/placement/applications/${id}`
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message);
        }

        const app = data.application;

        const fields = [
            ["Student", app.student_name],
            ["USN", app.usn],
            ["Email", app.email],
            ["Phone", app.phone],
            ["Department", app.department],
            ["Semester", app.semester_name],
            ["CGPA", app.cgpa],
            ["Company", app.company_name],
            ["Job Role", app.job_role],
            ["Package", app.package],
            ["Location", app.location],
            ["Application Status", app.status],
            ["Applied On", app.applied_at],
            ["Job Description", app.job_description]
        ];

        content.innerHTML = fields.map(([label, value]) => `
            <div class="detail-row">
                <strong>${escapeHTML(label)}</strong>
                ${escapeHTML(value || "Not available")}
            </div>
        `).join("");

    } catch (error) {
        content.textContent = error.message;
    }
}

document.getElementById("closeModalBtn").addEventListener("click", () => {
    document.getElementById("detailsModal").style.display = "none";
});

document.getElementById("detailsModal").addEventListener("click", event => {
    if (event.target.id === "detailsModal") {
        event.currentTarget.style.display = "none";
    }
});

document.getElementById("refreshBtn").addEventListener("click", refresh);

function refresh() {
    loadStats();
    loadApplications();
}

searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadApplications, 300);
});

statusFilter.addEventListener("change", loadApplications);

document.getElementById("logoutBtn").addEventListener("click", async () => {
    await fetch("/api/placement/logout", { method: "POST" });
    location.href = "/placement/login";
});

refresh();