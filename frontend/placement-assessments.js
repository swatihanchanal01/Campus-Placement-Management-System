const testsTable = document.getElementById("testsTable");


function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}


// ==========================================
// LOAD MOCK TESTS
// ==========================================

async function loadTests() {

    testsTable.innerHTML = `
        <tr>
            <td colspan="6">Loading tests...</td>
        </tr>
    `;

    try {

        const response = await fetch(
            "/api/placement/assessments/tests"
        );

        if (response.status === 401) {
            location.href = "/placement/login";
            return;
        }

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Unable to load tests.");
        }

        const tests = data.tests || [];

        if (!tests.length) {

            testsTable.innerHTML = `
                <tr>
                    <td colspan="6">No mock tests created yet.</td>
                </tr>
            `;

            return;
        }

        testsTable.innerHTML = tests.map(test => `
            <tr>

                <td>${escapeHTML(test.title)}</td>

                <td>${escapeHTML(test.duration)} minutes</td>

                <td>${escapeHTML(test.total_marks)}</td>

                <td>${escapeHTML(test.status)}</td>

                <td>${escapeHTML(test.created_at)}</td>

                <td>

                    <button class="action-btn"
                        onclick="editTest(${Number(test.id)})">
                        Edit
                    </button>

                    <button class="action-btn"
                        onclick="deleteTest(${Number(test.id)})">
                        Delete
                    </button>

                </td>

            </tr>
        `).join("");

    } catch (error) {

        testsTable.innerHTML = `
            <tr>
                <td colspan="6">${escapeHTML(error.message)}</td>
            </tr>
        `;

    }
}


// ==========================================
// CREATE / UPDATE MOCK TEST
// ==========================================

document.getElementById("testForm").addEventListener(
    "submit",
    async event => {

        event.preventDefault();

        const id = document.getElementById("testId").value;

        const payload = {

            title: document.getElementById("testTitle").value.trim(),

            description: document.getElementById("testDescription").value.trim(),

            duration: document.getElementById("testDuration").value,

            total_marks: document.getElementById("testMarks").value,

            status: document.getElementById("testStatus").value

        };

        try {

            const response = await fetch(

                id
                    ? `/api/placement/assessments/tests/${id}`
                    : "/api/placement/assessments/tests",

                {
                    method: id ? "PUT" : "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify(payload)
                }

            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.message || "Unable to save mock test.");
            }

            alert(data.message);

            clearTestForm();

            loadTests();

        } catch (error) {

            alert(error.message);

        }

    }
);


// ==========================================
// EDIT MOCK TEST
// ==========================================

async function editTest(id) {

    try {

        const response = await fetch(
            "/api/placement/assessments/tests"
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Unable to fetch test.");
        }

        const test = (data.tests || []).find(
            item => Number(item.id) === Number(id)
        );

        if (!test) {
            alert("Mock test not found.");
            return;
        }

        document.getElementById("testId").value = test.id;

        document.getElementById("testTitle").value = test.title;

        document.getElementById("testDescription").value =
            test.description || "";

        document.getElementById("testDuration").value = test.duration;

        document.getElementById("testMarks").value = test.total_marks;

        document.getElementById("testStatus").value = test.status;

        document.getElementById("testForm").scrollIntoView({
            behavior: "smooth"
        });

    } catch (error) {

        alert(error.message);

    }

}


// ==========================================
// DELETE MOCK TEST
// ==========================================

async function deleteTest(id) {

    if (!confirm("Are you sure you want to delete this mock test?")) {
        return;
    }

    try {

        const response = await fetch(
            `/api/placement/assessments/tests/${id}`,
            {
                method: "DELETE"
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Unable to delete test.");
        }

        alert(data.message);

        loadTests();

    } catch (error) {

        alert(error.message);

    }

}


// ==========================================
// CLEAR FORM
// ==========================================

function clearTestForm() {

    document.getElementById("testForm").reset();

    document.getElementById("testId").value = "";

}


document.getElementById("cancelTestEdit").addEventListener(
    "click",
    clearTestForm
);


// ==========================================
// LOGOUT
// ==========================================

document.getElementById("logoutBtn").addEventListener(
    "click",
    async () => {

        await fetch("/api/placement/logout", {
            method: "POST"
        });

        location.href = "/placement/login";

    }
);


// ==========================================
// INITIAL LOAD
// ==========================================

loadTests();