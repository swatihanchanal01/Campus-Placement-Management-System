document.addEventListener("DOMContentLoaded", function () {

    let statusChart = null;
    let overviewChart = null;

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[character]);
    }


    async function loadAnalytics() {

        const message = document.getElementById("analyticsMessage");

        try {

            const response = await fetch("/api/placement-analytics", {
                credentials: "same-origin",
                cache: "no-store"
            });

            if (response.status === 401) {
                window.location.href = "/student/login";
                return;
            }

            const data = await response.json();

            if (!response.ok || data.status !== "success") {
                throw new Error(data.message || "Unable to load analytics");
            }

            const overview = data.overview;
            const status = data.application_status;

            document.getElementById("totalDrives").textContent =
                overview.total_drives;

            document.getElementById("eligibleDrives").textContent =
                overview.eligible_drives;

            document.getElementById("totalApplications").textContent =
                overview.total_applications;

            document.getElementById("successRate").textContent =
                overview.success_rate + "%";

            document.getElementById("averagePackage").textContent =
                overview.average_package + " LPA";

            document.getElementById("highestPackage").textContent =
                overview.highest_package + " LPA";


            // Application status chart

            if (statusChart) {
                statusChart.destroy();
            }

            statusChart = new Chart(
                document.getElementById("statusChart"),
                {
                    type: "doughnut",

                    data: {
                        labels: Object.keys(status),

                        datasets: [{
                            data: Object.values(status)
                        }]
                    },

                    options: {
                        responsive: true,
                        maintainAspectRatio: true
                    }
                }
            );


            // Application overview chart

            if (overviewChart) {
                overviewChart.destroy();
            }

            overviewChart = new Chart(
                document.getElementById("overviewChart"),
                {
                    type: "bar",

                    data: {
                        labels: [
                            "Total Drives",
                            "Eligible Drives",
                            "Applications"
                        ],

                        datasets: [{
                            label: "Placement Statistics",

                            data: [
                                overview.total_drives,
                                overview.eligible_drives,
                                overview.total_applications
                            ]
                        }]
                    },

                    options: {
                        responsive: true,
                        maintainAspectRatio: true,

                        scales: {
                            y: {
                                beginAtZero: true,
                                ticks: {
                                    precision: 0
                                }
                            }
                        }
                    }
                }
            );


            // Recent application history

            const historyBody =
                document.getElementById("historyBody");

            const applications =
                data.recent_applications || [];

            if (applications.length === 0) {

                historyBody.innerHTML = `
                    <tr>
                        <td colspan="5">
                            No applications submitted yet.
                        </td>
                    </tr>
                `;

            } else {

                historyBody.innerHTML = applications.map(app => `

                    <tr>

                        <td>${escapeHTML(app.company_name)}</td>

                        <td>${escapeHTML(app.job_role)}</td>

                        <td>${escapeHTML(app.package)}</td>

                        <td>${escapeHTML(app.applied_at)}</td>

                        <td>
                            <span class="status">
                                ${escapeHTML(app.status)}
                            </span>
                        </td>

                    </tr>

                `).join("");

            }

            message.textContent = "";

        } catch (error) {

            console.error("Analytics error:", error);

            message.textContent = error.message;

        }

    }

    loadAnalytics();

});