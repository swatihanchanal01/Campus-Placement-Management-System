const roundsTable = document.getElementById("roundsTable");

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}

async function api(url, options = {}) {
    const response = await fetch(url, {
        credentials: "same-origin",
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.message || "Something went wrong.");
    }

    return data;
}

async function loadApplications() {
    const select = document.getElementById("applicationId");

    try {
        const data = await api(
            "/api/placement/interviews/applications"
        );

        select.innerHTML =
            '<option value="">Select application</option>';

        data.applications.forEach(application => {
            const option = document.createElement("option");

            option.value = application.application_id;

            option.textContent =
                `${application.student_name} (${application.usn}) - ` +
                `${application.company_name} - ${application.job_role}`;

            select.appendChild(option);
        });

    } catch (error) {
        alert(error.message);
    }
}

async function loadStats() {
    try {
        const data = await api(
            "/api/placement/interviews/stats"
        );

        document.getElementById("totalRounds").textContent =
            data.total_rounds || 0;

        document.getElementById("scheduledRounds").textContent =
            data.scheduled || 0;

        document.getElementById("completedRounds").textContent =
            data.completed || 0;

        document.getElementById("selectedRounds").textContent =
            data.selected || 0;

        document.getElementById("rejectedRounds").textContent =
            data.rejected || 0;

    } catch (error) {
        console.error(error);
    }
}

async function loadRounds() {
    roundsTable.innerHTML =
        '<tr><td colspan="8">Loading rounds...</td></tr>';

    const search = document.getElementById("searchInput").value;
    const status = document.getElementById("statusFilter").value;

    const params = new URLSearchParams({
        search,
        status
    });

    try {
        const data = await api(
            `/api/placement/interviews?${params}`
        );

        if (!data.rounds.length) {
            roundsTable.innerHTML =
                '<tr><td colspan="8">No recruitment rounds found.</td></tr>';
            return;
        }

        roundsTable.innerHTML = data.rounds.map(round => `
            <tr>
                <td>
                    <strong>${escapeHTML(round.student_name)}</strong><br>
                    ${escapeHTML(round.usn)}
                </td>

                <td>
                    ${escapeHTML(round.company_name)}<br>
                    ${escapeHTML(round.job_role)}
                </td>

                <td>
                    ${escapeHTML(round.round_name)}<br>
                    ${escapeHTML(round.round_type)}
                </td>

                <td>${escapeHTML(round.scheduled_at || "Not scheduled")}</td>

                <td>${escapeHTML(round.mode)}</td>

                <td>${escapeHTML(round.status)}</td>

                <td>${escapeHTML(round.result)}</td>

                <td>
                    <button class="action-btn edit-btn"
                        onclick="editRound(${round.id})">
                        Edit
                    </button>

                    <button class="action-btn delete-btn"
                        onclick="deleteRound(${round.id})">
                        Delete
                    </button>
                </td>
            </tr>
        `).join("");

    } catch (error) {
        roundsTable.innerHTML =
            `<tr><td colspan="8">${escapeHTML(error.message)}</td></tr>`;
    }
}

document.getElementById("roundForm").addEventListener(
    "submit",
    async event => {
        event.preventDefault();

        const payload = {
            application_id: document.getElementById("applicationId").value,
            round_name: document.getElementById("roundName").value,
            round_type: document.getElementById("roundType").value,
            scheduled_at: document.getElementById("scheduledAt").value,
            mode: document.getElementById("mode").value,
            interviewer: document.getElementById("interviewer").value
        };

        try {
            const data = await api(
                "/api/placement/interviews",
                {
                    method: "POST",
                    body: JSON.stringify(payload)
                }
            );

            alert(data.message);

            event.target.reset();

            await Promise.all([
                loadRounds(),
                loadStats()
            ]);

        } catch (error) {
            alert(error.message);
        }
    }
);

async function editRound(id) {
    try {
        const data = await api(
            "/api/placement/interviews"
        );

        const round = data.rounds.find(item => item.id === id);

        if (!round) {
            alert("Round not found.");
            return;
        }

        document.getElementById("editRoundId").value = round.id;
        document.getElementById("editStatus").value = round.status;
        document.getElementById("editResult").value = round.result;
        document.getElementById("editSchedule").value =
            round.scheduled_at || "";
        document.getElementById("editInterviewer").value =
            round.interviewer || "";
        document.getElementById("editFeedback").value =
            round.feedback || "";

        document.getElementById("editModal").style.display = "flex";

    } catch (error) {
        alert(error.message);
    }
}

document.getElementById("editForm").addEventListener(
    "submit",
    async event => {
        event.preventDefault();

        const id = document.getElementById("editRoundId").value;

        const payload = {
            status: document.getElementById("editStatus").value,
            result: document.getElementById("editResult").value,
            scheduled_at: document.getElementById("editSchedule").value,
            interviewer: document.getElementById("editInterviewer").value,
            feedback: document.getElementById("editFeedback").value
        };

        try {
            const data = await api(
                `/api/placement/interviews/${id}`,
                {
                    method: "PUT",
                    body: JSON.stringify(payload)
                }
            );

            alert(data.message);

            closeModal();

            await Promise.all([
                loadRounds(),
                loadStats()
            ]);

        } catch (error) {
            alert(error.message);
        }
    }
);

async function deleteRound(id) {
    if (!confirm("Delete this recruitment round?")) {
        return;
    }

    try {
        const data = await api(
            `/api/placement/interviews/${id}`,
            { method: "DELETE" }
        );

        alert(data.message);

        await Promise.all([
            loadRounds(),
            loadStats()
        ]);

    } catch (error) {
        alert(error.message);
    }
}

function closeModal() {
    document.getElementById("editModal").style.display = "none";
}

document.getElementById("logoutBtn").addEventListener(
    "click",
    async () => {
        try {
            await api("/api/placement/logout", {
                method: "POST"
            });

            window.location.href = "/placement/login";

        } catch (error) {
            alert(error.message);
        }
    }
);

loadApplications();
loadRounds();
loadStats();