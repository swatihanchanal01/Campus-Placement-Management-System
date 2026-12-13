// ==========================================
// COMPANY MANAGEMENT
// ==========================================

let companies = [];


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
// LOAD DASHBOARD
// ==========================================

async function loadCompanies() {

    try {

        const [statsResponse, companiesResponse] = await Promise.all([

            fetch("/api/placement/company-stats", {
                credentials: "same-origin"
            }),

            fetch("/api/placement/companies", {
                credentials: "same-origin"
            })

        ]);

        if (
            statsResponse.status === 401 ||
            companiesResponse.status === 401
        ) {

            window.location.href = "/placement/login";
            return;

        }

        const statsResult = await statsResponse.json();
        const companiesResult = await companiesResponse.json();

        if (!statsResponse.ok || !statsResult.success) {
            throw new Error(statsResult.message || "Unable to load statistics.");
        }

        if (!companiesResponse.ok || !companiesResult.success) {
            throw new Error(companiesResult.message || "Unable to load companies.");
        }

        updateStatistics(statsResult.stats);

        companies = companiesResult.companies || [];

        renderCompanies(companies);

    } catch (error) {

        console.error(error);

        document.getElementById("companyTable").innerHTML = `
            <tr>
                <td colspan="8" class="empty-state">
                    Unable to load company information.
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

    document.getElementById("totalCompanies").textContent =
        stats.total_companies;

    document.getElementById("activeCompanies").textContent =
        stats.active_companies;

    document.getElementById("inactiveCompanies").textContent =
        stats.inactive_companies;

    document.getElementById("companiesWithDrives").textContent =
        stats.companies_with_drives;

}


// ==========================================
// RENDER COMPANIES
// ==========================================

function renderCompanies(data) {

    const table = document.getElementById("companyTable");

    document.getElementById("recordCount").textContent =
        `${data.length} Companies`;

    if (data.length === 0) {

        table.innerHTML = `
            <tr>
                <td colspan="8" class="empty-state">
                    No companies found.
                </td>
            </tr>
        `;

        return;

    }

    table.innerHTML = data.map(company => {

        const statusClass =
            company.status === "Active"
                ? "status-active"
                : "status-inactive";

        return `

            <tr>

                <td>
                    <span class="company-name">
                        ${escapeHTML(company.company_name)}
                    </span>
                </td>

                <td>
                    ${escapeHTML(company.industry || "—")}
                </td>

                <td>
                    ${escapeHTML(company.location || "—")}
                </td>

                <td>
                    ${escapeHTML(company.contact_person || "—")}
                </td>

                <td>
                    ${escapeHTML(company.email || "—")}
                </td>

                <td>
                    ${company.total_drives}
                </td>

                <td>
                    <span class="status-badge ${statusClass}">
                        ${escapeHTML(company.status)}
                    </span>
                </td>

                <td>

                    <div class="action-buttons">

                        <button
                            class="action-btn view-btn"
                            onclick="viewCompany(${company.id})">
                            View
                        </button>

                        <button
                            class="action-btn edit-btn"
                            onclick="editCompany(${company.id})">
                            Edit
                        </button>

                        <button
                            class="action-btn delete-btn"
                            onclick="deleteCompany(${company.id})">
                            Delete
                        </button>

                    </div>

                </td>

            </tr>

        `;

    }).join("");

}


// ==========================================
// SEARCH AND FILTER
// ==========================================

function applyFilters() {

    const search = document
        .getElementById("searchInput")
        .value
        .toLowerCase()
        .trim();

    const status =
        document.getElementById("statusFilter").value;

    const filtered = companies.filter(company => {

        const matchesSearch =
            !search ||
            String(company.company_name || "").toLowerCase().includes(search) ||
            String(company.industry || "").toLowerCase().includes(search) ||
            String(company.location || "").toLowerCase().includes(search) ||
            String(company.contact_person || "").toLowerCase().includes(search);

        const matchesStatus =
            !status || company.status === status;

        return matchesSearch && matchesStatus;

    });

    renderCompanies(filtered);

}


function resetFilters() {

    document.getElementById("searchInput").value = "";

    document.getElementById("statusFilter").value = "";

    renderCompanies(companies);

}


// ==========================================
// OPEN ADD MODAL
// ==========================================

function openAddModal() {

    document.getElementById("companyForm").reset();

    document.getElementById("companyId").value = "";

    document.getElementById("modalTitle").textContent =
        "Add New Company";

    document.getElementById("saveButton").textContent =
        "Save Company";

    document.getElementById("companyModal").classList.add("show");

}


// ==========================================
// CLOSE MODAL
// ==========================================

function closeModal() {

    document.getElementById("companyModal").classList.remove("show");

}


function closeDetails() {

    document.getElementById("detailsModal").classList.remove("show");

}


// ==========================================
// GET FORM DATA
// ==========================================

function getCompanyFormData() {

    return {

        company_name: document.getElementById("companyName").value.trim(),

        industry: document.getElementById("industry").value.trim(),

        website: document.getElementById("website").value.trim(),

        contact_person: document.getElementById("contactPerson").value.trim(),

        email: document.getElementById("email").value.trim(),

        phone: document.getElementById("phone").value.trim(),

        location: document.getElementById("location").value.trim(),

        description: document.getElementById("description").value.trim(),

        status: document.getElementById("companyStatus").value

    };

}


// ==========================================
// SAVE COMPANY
// ==========================================

document.getElementById("companyForm").addEventListener(
    "submit",
    async function(event) {

        event.preventDefault();

        const companyId =
            document.getElementById("companyId").value;

        const data = getCompanyFormData();

        const url = companyId
            ? `/api/placement/companies/${companyId}`
            : "/api/placement/companies";

        const method = companyId ? "PUT" : "POST";

        const saveButton = document.getElementById("saveButton");

        saveButton.disabled = true;
        saveButton.textContent = "Saving...";

        try {

            const response = await fetch(url, {

                method,

                headers: {
                    "Content-Type": "application/json"
                },

                credentials: "same-origin",

                body: JSON.stringify(data)

            });

            if (response.status === 401) {

                window.location.href = "/placement/login";
                return;

            }

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.message || "Unable to save company.");
            }

            alert(result.message);

            closeModal();

            await loadCompanies();

        } catch (error) {

            alert(error.message);

        } finally {

            saveButton.disabled = false;

            saveButton.textContent =
                companyId ? "Update Company" : "Save Company";

        }

    }
);


// ==========================================
// EDIT COMPANY
// ==========================================

function editCompany(companyId) {

    const company = companies.find(
        item => item.id === companyId
    );

    if (!company) {
        return;
    }

    document.getElementById("companyId").value =
        company.id;

    document.getElementById("companyName").value =
        company.company_name || "";

    document.getElementById("industry").value =
        company.industry || "";

    document.getElementById("website").value =
        company.website || "";

    document.getElementById("contactPerson").value =
        company.contact_person || "";

    document.getElementById("email").value =
        company.email || "";

    document.getElementById("phone").value =
        company.phone || "";

    document.getElementById("location").value =
        company.location || "";

    document.getElementById("description").value =
        company.description || "";

    document.getElementById("companyStatus").value =
        company.status || "Active";

    document.getElementById("modalTitle").textContent =
        "Edit Company";

    document.getElementById("saveButton").textContent =
        "Update Company";

    document.getElementById("companyModal").classList.add("show");

}


// ==========================================
// DELETE COMPANY
// ==========================================

async function deleteCompany(companyId) {

    const company = companies.find(
        item => item.id === companyId
    );

    if (!company) {
        return;
    }

    const confirmed = confirm(
        `Are you sure you want to delete ${company.company_name}?`
    );

    if (!confirmed) {
        return;
    }

    try {

        const response = await fetch(
            `/api/placement/companies/${companyId}`,
            {
                method: "DELETE",
                credentials: "same-origin"
            }
        );

        if (response.status === 401) {

            window.location.href = "/placement/login";
            return;

        }

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Unable to delete company.");
        }

        alert(result.message);

        await loadCompanies();

    } catch (error) {

        alert(error.message);

    }

}


// ==========================================
// VIEW COMPANY DETAILS
// ==========================================

async function viewCompany(companyId) {

    const modal = document.getElementById("detailsModal");

    const details = document.getElementById("companyDetails");

    modal.classList.add("show");

    details.innerHTML = "Loading company information...";

    try {

        const response = await fetch(
            `/api/placement/companies/${companyId}`,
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
            throw new Error(result.message || "Unable to load company.");
        }

        const company = result.company;

        const drives = result.drives || [];

        let drivesHTML = "";

        if (drives.length === 0) {

            drivesHTML = `
                <p class="empty-state">
                    No placement drives associated with this company.
                </p>
            `;

        } else {

            drivesHTML = drives.map(drive => `

                <div class="drive-item">

                    <strong>
                        ${escapeHTML(drive.job_role)}
                    </strong>

                    <small>
                        Location: ${escapeHTML(drive.location || "—")}
                        |
                        Package: ${escapeHTML(drive.package || "—")}
                        |
                        Minimum CGPA: ${escapeHTML(drive.min_cgpa ?? "—")}
                        |
                        Minimum Semester: ${escapeHTML(drive.min_semester ?? "—")}
                        |
                        Deadline: ${escapeHTML(drive.application_deadline || "—")}
                    </small>

                </div>

            `).join("");

        }

        details.innerHTML = `

            <div class="company-detail-grid">

                <div class="detail-item">
                    <span>Company Name</span>
                    <strong>${escapeHTML(company.company_name)}</strong>
                </div>

                <div class="detail-item">
                    <span>Industry</span>
                    <strong>${escapeHTML(company.industry || "—")}</strong>
                </div>

                <div class="detail-item">
                    <span>Website</span>
                    <strong>${escapeHTML(company.website || "—")}</strong>
                </div>

                <div class="detail-item">
                    <span>Contact Person</span>
                    <strong>${escapeHTML(company.contact_person || "—")}</strong>
                </div>

                <div class="detail-item">
                    <span>Email</span>
                    <strong>${escapeHTML(company.email || "—")}</strong>
                </div>

                <div class="detail-item">
                    <span>Phone</span>
                    <strong>${escapeHTML(company.phone || "—")}</strong>
                </div>

                <div class="detail-item">
                    <span>Location</span>
                    <strong>${escapeHTML(company.location || "—")}</strong>
                </div>

                <div class="detail-item">
                    <span>Status</span>
                    <strong>${escapeHTML(company.status)}</strong>
                </div>

                <div class="detail-item" style="grid-column:1/-1">
                    <span>Description</span>
                    <strong>${escapeHTML(company.description || "—")}</strong>
                </div>

            </div>

            <div class="details-section">

                <h3>Associated Placement Drives</h3>

                ${drivesHTML}

            </div>

        `;

    } catch (error) {

        console.error(error);

        details.innerHTML = `
            <p class="empty-state">
                Unable to load company information.
            </p>
        `;

    }

}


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

    loadCompanies();

    document.getElementById("searchInput")
        .addEventListener("input", applyFilters);

    document.getElementById("statusFilter")
        .addEventListener("change", applyFilters);

});


document.getElementById("companyModal").addEventListener(
    "click",
    function(event) {

        if (event.target === this) {
            closeModal();
        }

    }
);


document.getElementById("detailsModal").addEventListener(
    "click",
    function(event) {

        if (event.target === this) {
            closeDetails();
        }

    }
);