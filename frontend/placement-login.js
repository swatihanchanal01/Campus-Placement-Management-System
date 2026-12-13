const loginForm = document.getElementById("loginForm");

const emailInput = document.getElementById("email");

const passwordInput = document.getElementById("password");

const togglePassword = document.getElementById("togglePassword");

const errorMessage = document.getElementById("errorMessage");

const loginButton = document.getElementById("loginButton");


// ==========================================
// SHOW / HIDE PASSWORD
// ==========================================

togglePassword.addEventListener("click", function () {

    if (passwordInput.type === "password") {

        passwordInput.type = "text";

        togglePassword.textContent = "Hide";

    } else {

        passwordInput.type = "password";

        togglePassword.textContent = "Show";

    }

});


// ==========================================
// LOGIN FORM
// ==========================================

loginForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    errorMessage.textContent = "";

    const email = emailInput.value.trim();

    const password = passwordInput.value;

    if (!email || !password) {

        errorMessage.textContent =
            "Please enter email and password.";

        return;

    }

    loginButton.disabled = true;

    loginButton.textContent = "Signing In...";

    try {

        const response = await fetch(
            "/api/placement/login",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                credentials: "same-origin",

                body: JSON.stringify({
                    email: email,
                    password: password
                })
            }
        );

        const result = await response.json();

        if (!response.ok) {

            throw new Error(
                result.message || "Login failed."
            );

        }

        window.location.href = result.redirect;

    } catch (error) {

        errorMessage.textContent = error.message;

        loginButton.disabled = false;

        loginButton.textContent = "Sign In";

    }

});