const taskList = document.getElementById("taskList");

const eligibilityList =
    document.getElementById("eligibilityList");

const progressText =
    document.getElementById("progressText");

const progressPercent =
    document.getElementById("progressPercent");

const progressBar =
    document.getElementById("progressBar");

const progressCount =
    document.getElementById("progressCount");

const pageMessage =
    document.getElementById("pageMessage");


function escapeHTML(value) {

    return String(value ?? "").replace(/[&<>"']/g, character => ({

        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"

    })[character]);

}


// ========================================
// LOAD ROADMAP
// ========================================

async function loadRoadmap() {

    pageMessage.textContent = "";

    taskList.innerHTML =
        '<div class="loading">Preparing your tasks...</div>';

    eligibilityList.innerHTML =
        '<div class="loading">Checking your placement eligibility...</div>';

    try {

        const response = await fetch(
            "/api/roadmap",
            {
                credentials: "same-origin"
            }
        );

        const data = await response.json();

        if (response.status === 401) {

            window.location.href = "/student/login";
            return;

        }

        if (!response.ok || !data.roadmap) {

            throw new Error(
                data.message || "Unable to load your roadmap."
            );

        }

        renderRoadmap(data.roadmap);

    }

    catch (error) {

        taskList.innerHTML =
            '<div class="empty">Unable to load roadmap tasks.</div>';

        eligibilityList.innerHTML =
            '<div class="empty">Eligibility information is unavailable.</div>';

        pageMessage.textContent = error.message;

        pageMessage.className = "message error";

    }

}


// ========================================
// DISPLAY ROADMAP
// ========================================

function renderRoadmap(roadmap) {

    const {
        tasks,
        ineligible_drives,
        completed_count,
        total_count,
        percentage
    } = roadmap;


    // PROGRESS

    progressPercent.textContent = `${percentage}%`;

    progressBar.style.width = `${percentage}%`;

    progressCount.textContent =
        `${completed_count} of ${total_count} tasks completed`;

    progressText.textContent =
        percentage === 100
            ? "Excellent work! You completed every task in this roadmap."
            : "Complete the tasks below at your own pace.";


    // ELIGIBILITY

    if (!ineligible_drives.length) {

        eligibilityList.innerHTML = `

            <div class="eligibility-card">

                <h3>No current eligibility gaps found</h3>

                <p class="eligible-note">

                    Your profile meets the listed academic
                    eligibility conditions for the current drives.

                    Keep preparing and check each drive's deadline.

                </p>

            </div>

        `;

    }

    else {

        eligibilityList.innerHTML =
            ineligible_drives.map(drive => `

                <article class="eligibility-card">

                    <h3>
                        ${escapeHTML(drive.company_name)}
                    </h3>

                    <p class="role">
                        ${escapeHTML(drive.job_role)}
                    </p>

                    ${drive.reasons.map(reason => `

                        <p class="reason">
                            • ${escapeHTML(reason)}
                        </p>

                    `).join("")}

                </article>

            `).join("");

    }


    // TASKS

    if (!tasks.length) {

        taskList.innerHTML =
            '<div class="empty">No tasks are available right now.</div>';

        return;

    }


    taskList.innerHTML = tasks.map(task => `

        <article class="task-card ${task.completed ? "done" : ""}">

            <div class="task-top">

                <div>

                    <div class="category">
                        ${escapeHTML(task.category)}
                    </div>

                    <h3>
                        ${escapeHTML(task.title)}
                    </h3>

                </div>

                <span class="priority">
                    ${escapeHTML(task.priority)}
                </span>

            </div>

            <p>
                ${escapeHTML(task.description)}
            </p>

            <label class="task-action">

                <input
                    type="checkbox"
                    data-task-key="${escapeHTML(task.task_key)}"
                    ${task.completed ? "checked" : ""}
                >

                Mark as completed

            </label>

        </article>

    `).join("");


    // CHECKBOX EVENTS

    taskList.querySelectorAll(
        'input[type="checkbox"]'
    ).forEach(input => {

        input.addEventListener(
            "change",
            () => updateTask(input)
        );

    });

}


// ========================================
// UPDATE TASK PROGRESS
// ========================================

async function updateTask(input) {

    input.disabled = true;

    pageMessage.textContent = "";

    try {

        const response = await fetch(

            `/api/roadmap/tasks/${encodeURIComponent(input.dataset.taskKey)}`,

            {
                method: "POST",

                credentials: "same-origin",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    completed: input.checked
                })
            }

        );

        const data = await response.json();

        if (response.status === 401) {

            window.location.href = "/student/login";
            return;

        }

        if (!response.ok) {

            throw new Error(
                data.message || "Could not save progress."
            );

        }

        await loadRoadmap();

    }

    catch (error) {

        input.checked = !input.checked;

        pageMessage.textContent = error.message;

        pageMessage.className = "message error";

        input.disabled = false;

    }

}


// ========================================
// RECHECK ELIGIBILITY
// ========================================

document.getElementById("refreshButton")
    .addEventListener("click", loadRoadmap);


// ========================================
// INITIAL LOAD
// ========================================

loadRoadmap();