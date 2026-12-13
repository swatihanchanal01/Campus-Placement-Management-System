async function api(url) {
    const response = await fetch(url, {
        credentials: "same-origin"
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.message || "Unable to load report.");
    }

    return data;
}

let applicationChart;
let departmentChart;
let companyChart;
let roundChart;


async function loadOverview() {

    const data = await api(
        "/api/placement/reports/overview"
    );

    document.getElementById("totalStudents").textContent =
        data.total_students;

    document.getElementById("totalApplications").textContent =
        data.total_applications;

    document.getElementById("placedStudents").textContent =
        data.placed_students;

    document.getElementById("placementPercentage").textContent =
        data.placement_percentage + "%";

    document.getElementById("shortlisted").textContent =
        data.shortlisted;

    document.getElementById("rejected").textContent =
        data.rejected;

    document.getElementById("highestPackage").textContent =
        data.highest_package;

    document.getElementById("averagePackage").textContent =
        data.average_package;

    if (applicationChart) {
        applicationChart.destroy();
    }

    applicationChart = new Chart(
        document.getElementById("applicationChart"),
        {
            type: "doughnut",

            data: {
                labels: [
                    "Selected",
                    "Rejected",
                    "Shortlisted"
                ],

                datasets: [{
                    data: [
                        data.selected,
                        data.rejected,
                        data.shortlisted
                    ],
                    backgroundColor: [
                        "#5bba91",
                        "#ed7181",
                        "#8b70d6"
                    ]
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: true
            }
        }
    );
}


async function loadDepartments() {

    const data = await api(
        "/api/placement/reports/departments"
    );

    const departments = data.departments;

    const table = document.getElementById("departmentTable");

    if (!departments.length) {
        table.innerHTML =
            '<tr><td colspan="5">No department data found.</td></tr>';
    } else {
        table.innerHTML = departments.map(item => `
            <tr>
                <td>${escapeHTML(item.department)}</td>
                <td>${item.total_students}</td>
                <td>${item.students_applied}</td>
                <td>${item.placed_students}</td>
                <td>${item.placement_percentage}%</td>
            </tr>
        `).join("");
    }

    if (departmentChart) {
        departmentChart.destroy();
    }

    departmentChart = new Chart(
        document.getElementById("departmentChart"),
        {
            type: "bar",

            data: {
                labels: departments.map(item => item.department),

                datasets: [{
                    label: "Placed Students",
                    data: departments.map(item => item.placed_students),
                    backgroundColor: "#8062ce"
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
}


async function loadCompanies() {

    const data = await api(
        "/api/placement/reports/companies"
    );

    const companies = data.companies;

    const table = document.getElementById("companyTable");

    if (!companies.length) {
        table.innerHTML =
            '<tr><td colspan="5">No company data found.</td></tr>';
    } else {
        table.innerHTML = companies.map(item => `
            <tr>
                <td>${escapeHTML(item.company_name)}</td>
                <td>${item.total_applications || 0}</td>
                <td>${item.selected || 0}</td>
                <td>${item.shortlisted || 0}</td>
                <td>${item.rejected || 0}</td>
            </tr>
        `).join("");
    }

    if (companyChart) {
        companyChart.destroy();
    }

    companyChart = new Chart(
        document.getElementById("companyChart"),
        {
            type: "bar",

            data: {
                labels: companies.map(item => item.company_name),

                datasets: [{
                    label: "Applications",
                    data: companies.map(item => item.total_applications || 0),
                    backgroundColor: "#6c9bd2"
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: true,
                indexAxis: "y",
                scales: {
                    x: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0
                        }
                    }
                }
            }
        }
    );
}


async function loadRoundReports() {

    const data = await api(
        "/api/placement/reports/rounds"
    );

    const rounds = data.rounds;

    if (roundChart) {
        roundChart.destroy();
    }

    roundChart = new Chart(
        document.getElementById("roundChart"),
        {
            type: "bar",

            data: {
                labels: rounds.map(item => item.round_type),

                datasets: [
                    {
                        label: "Selected",
                        data: rounds.map(item => item.selected || 0),
                        backgroundColor: "#5bba91"
                    },
                    {
                        label: "Rejected",
                        data: rounds.map(item => item.rejected || 0),
                        backgroundColor: "#ed7181"
                    }
                ]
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


document.getElementById("downloadBtn").addEventListener(
    "click",
    () => {
        window.location.href =
            "/api/placement/reports/download";
    }
);


document.getElementById("logoutBtn").addEventListener(
    "click",
    async () => {
        try {
            const response = await fetch(
                "/api/placement/logout",
                {
                    method: "POST",
                    credentials: "same-origin"
                }
            );

            if (!response.ok) {
                throw new Error("Logout failed.");
            }

            window.location.href = "/placement/login";

        } catch (error) {
            alert(error.message);
        }
    }
);


async function loadAllReports() {

    try {
        await Promise.all([
            loadOverview(),
            loadDepartments(),
            loadCompanies(),
            loadRoundReports()
        ]);

    } catch (error) {
        alert(error.message);
        console.error(error);
    }
}

loadAllReports();