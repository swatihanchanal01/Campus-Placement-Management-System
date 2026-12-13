
const API_BASE_URL = "http://127.0.0.1:5000";

const loginForm = document.getElementById("loginForm");
const loginMessage = document.getElementById("loginMessage");
const loginButton = document.getElementById("loginButton");

loginForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const loginId = document.getElementById("loginId").value.trim();
    const password = document.getElementById("password").value;

    loginMessage.textContent = "";
    loginMessage.style.color = "red";

    if (!loginId || !password) {
        loginMessage.textContent =
            "Please enter your USN/email and password.";
        return;
    }

    loginButton.disabled = true;
    loginButton.textContent = "Logging in...";

    try {
        const response = await fetch(`${API_BASE_URL}/api/login`, {
            method: "POST",
            credentials: "include",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                loginId: loginId,
                password: password
            })
        });

        const result = await response.json();

        if (!response.ok) {
            loginMessage.textContent =
                result.message || "Invalid login details.";
            return;
        }

        loginMessage.style.color = "green";
        loginMessage.textContent =
            "Login successful! Opening your dashboard...";

        // Open dashboard through Flask, not Live Server.
        window.location.href =
            `${API_BASE_URL}/student/dashboard`;

    } catch (error) {
        console.error("Login error:", error);

        loginMessage.textContent =
            "Unable to connect to the server. Check whether Flask is running.";
    } finally {
        loginButton.disabled = false;
        loginButton.textContent = "Login";
    }
});
