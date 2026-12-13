let departmentChart = null;
let placementChart = null;


function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}


function formatDate(value) {

    if (!value) {
        return "—";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return value;
    }

    return date.toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric"
    });
}


async function loadDashboard() {

    try {

        const response = await fetch(
            "/api/placement/dashboard-stats",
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
            throw new Error(result.message || "Unable to load dashboard.");
        }

        updateStatistics(result.stats);
        renderDepartmentChart(result.departments);
        renderPlacementChart(result.stats);
        renderRecentActivity(result.recent_activity);

    } catch (error) {

        console.error("Dashboard error:", error);

        document.getElementById("activityTable").innerHTML = `
            <tr>
                <td colspan="6" class="empty-state">
                    Unable to load dashboard data. Please refresh.
                </td>
            </tr>
        `;

    }

}


function updateStatistics(stats) {

    document.getElementById("totalStudents").textContent =
        stats.total_students;

    document.getElementById("totalCompanies").textContent =
        stats.total_companies;

    document.getElementById("totalDrives").textContent =
        stats.total_drives;

    document.getElementById("totalApplications").textContent =
        stats.total_applications;

    document.getElementById("shortlistedStudents").textContent =
        stats.shortlisted;

    document.getElementById("selectedStudents").textContent =
        stats.selected;

}


function renderDepartmentChart(departments) {

    const labels = departments.map(item => item.department);
    const values = departments.map(item => item.total);

    const context = document
        .getElementById("departmentChart")
        .getContext("2d");

    if (departmentChart) {
        departmentChart.destroy();
    }

    departmentChart = new Chart(context, {

        type: "bar",

        data: {
            labels: labels,
            datasets: [{
                label: "Students",
                data: values,
                backgroundColor: "#8b5cf6",
                borderRadius: 6,
                maxBarThickness: 45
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


    const legend = document.getElementById("departmentLegend");

    if (departments.length === 0) {

        legend.innerHTML = `
            <span class="department-item">
                No department data available.
            </span>
        `;

    } else {

        legend.innerHTML = departments.map(item => `
            <span class="department-item">
                ${escapeHTML(item.department)}:
                <strong>${item.total}</strong>
            </span>
        `).join("");

    }

}


function renderPlacementChart(stats) {

    const context = document
        .getElementById("placementChart")
        .getContext("2d");

    if (placementChart) {
        placementChart.destroy();
    }

    placementChart = new Chart(context, {

        type: "doughnut",

        data: {
            labels: [
                "Selected",
                "Shortlisted",
                "Other Applications"
            ],

            datasets: [{
                data: [
                    stats.selected,
                    stats.shortlisted,
                    Math.max(
                        0,
                        stats.total_applications -
                        stats.selected -
                        stats.shortlisted
                    )
                ],

                backgroundColor: [
                    "#22c55e",
                    "#8b5cf6",
                    "#cbd5e1"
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


function renderRecentActivity(activities) {

    const container = document.getElementById("activityTable");

    if (!activities || activities.length === 0) {

        container.innerHTML = `
            <tr>
                <td colspan="6" class="empty-state">
                    No placement activity available yet.
                </td>
            </tr>
        `;

        return;
    }


    container.innerHTML = activities.map(activity => {

        const status = String(activity.status || "pending").toLowerCase();

        let statusClass = "";

        if (status === "selected") {
            statusClass = "status-selected";
        } else if (status === "shortlisted") {
            statusClass = "status-shortlisted";
        } else if (status === "rejected") {
            statusClass = "status-rejected";
        }

        return `
            <tr>

                <td>
                    ${escapeHTML(activity.student_name || "Unknown")}
                </td>

                <td>
                    ${escapeHTML(activity.usn || "—")}
                </td>

                <td>
                    ${escapeHTML(activity.company_name || "—")}
                </td>

                <td>
                    ${escapeHTML(activity.job_role || "—")}
                </td>

                <td>
                    <span class="status-badge ${statusClass}">
                        ${escapeHTML(activity.status || "Pending")}
                    </span>
                </td>

                <td>
                    ${escapeHTML(formatDate(activity.applied_at))}
                </td>

            </tr>
        `;

    }).join("");

}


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
            alert("Unable to logout. Please try again.");
        }

    } catch (error) {

        alert("Unable to logout. Please try again.");

    }

}


document.addEventListener("DOMContentLoaded", loadDashboard);