document.addEventListener("DOMContentLoaded", function () {

    const message = document.getElementById("settingsMessage");

    const settingIds = [
        "driveAlerts",
        "applicationAlerts",
        "deadlineAlerts",
        "profileVisibility",
        "resumeSharing"
    ];

    // Load student information
    async function loadStudentDetails() {

        try {

            const response = await fetch("/api/me", {
                credentials: "same-origin"
            });

            if (response.status === 401) {
                window.location.href = "/student/login";
                return;
            }

            const data = await response.json();

            if (!response.ok || !data.student) {
                throw new Error("Unable to load account information.");
            }

            const student = data.student;

            document.getElementById("studentName").textContent =
                student.name || "Not available";

            document.getElementById("studentUSN").textContent =
                student.usn || "Not available";

            document.getElementById("studentEmail").textContent =
                student.email || "Not available";

        } catch (error) {
            console.error(error);
            message.textContent = "Unable to load account information.";
        }
    }


    // Load saved preferences
    function loadSettings() {

        settingIds.forEach(id => {

            const savedValue = localStorage.getItem("settings_" + id);

            const checkbox = document.getElementById(id);

            checkbox.checked =
                savedValue === null
                    ? true
                    : savedValue === "true";

        });

    }


    // Save preferences
    document.getElementById("saveSettings")
        .addEventListener("click", function () {

            settingIds.forEach(id => {

                const checkbox = document.getElementById(id);

                localStorage.setItem(
                    "settings_" + id,
                    checkbox.checked
                );

            });

            message.style.color = "green";
            message.textContent = "Preferences saved successfully!";

        });


    // Logout
    document.getElementById("logoutButton")
        .addEventListener("click", async function () {

            if (!confirm("Are you sure you want to logout?")) {
                return;
            }

            try {

                const response = await fetch("/api/logout", {
                    method: "POST",
                    credentials: "same-origin"
                });

                if (response.ok) {
                    window.location.href = "/student/login";
                } else {
                    message.textContent = "Unable to logout. Please try again.";
                }

            } catch (error) {
                console.error(error);
                message.textContent = "Logout failed.";
            }

        });


    loadStudentDetails();
    loadSettings();

});