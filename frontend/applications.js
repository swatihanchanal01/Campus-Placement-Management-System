document.addEventListener("DOMContentLoaded", function () {

    const container = document.getElementById("applicationsContainer");
    const applicationCount = document.getElementById("applicationCount");
    const refreshButton = document.getElementById("refreshButton");

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[character]);
    }

    async function loadApplications() {

        if (!container || !applicationCount) {
            console.error("Applications page elements not found.");
            return;
        }

        container.innerHTML =
            '<div class="empty-state">Loading applications...</div>';

        try {

            const response = await fetch("/api/my-applications", {
                method: "GET",
                credentials: "same-origin",
                cache: "no-store"
            });

            if (response.status === 401) {
                window.location.href = "/student/login";
                return;
            }

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.message || "Unable to load applications."
                );
            }

            const applications = data.applications || [];

            applicationCount.textContent = applications.length;

            if (applications.length === 0) {

                container.innerHTML = `
                    <div class="empty-state">
                        You have not applied for any placement drives yet.
                        <br><br>
                        <a href="/student/placements">
                            Explore available placement drives
                        </a>
                    </div>
                `;

                return;
            }

            container.innerHTML = `
                <div class="application-table-wrapper">

                    <table class="application-table">

                        <thead>
                            <tr>
                                <th>Company</th>
                                <th>Job Role</th>
                                <th>Package</th>
                                <th>Location</th>
                                <th>Applied On</th>
                                <th>Status</th>
                            </tr>
                        </thead>

                        <tbody>

                            ${applications.map(application => `
                                <tr>
                                    <td>${escapeHTML(application.company_name)}</td>

                                    <td>${escapeHTML(application.job_role)}</td>

                                    <td>${escapeHTML(application.package)}</td>

                                    <td>${escapeHTML(application.location)}</td>

                                    <td>${escapeHTML(application.applied_at)}</td>

                                    <td>
                                        <span class="status">
                                            ${escapeHTML(application.status)}
                                        </span>
                                    </td>
                                </tr>
                            `).join("")}

                        </tbody>

                    </table>

                </div>
            `;

        } catch (error) {

            console.error("Applications loading error:", error);

            container.innerHTML = `
                <div class="empty-state">
                    Unable to load applications.
                    <br><br>
                    ${escapeHTML(error.message)}
                </div>
            `;

            applicationCount.textContent = "0";
        }
    }

    if (refreshButton) {
        refreshButton.addEventListener("click", loadApplications);
    }

    loadApplications();

});