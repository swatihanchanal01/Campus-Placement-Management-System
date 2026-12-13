
function selectRole(role) {
    const message = document.getElementById("message");

    if (role === "student") {
        message.textContent = "Welcome to the Student Portal!";
    } else {
        message.textContent = "Welcome to the Placement Cell Portal!";
    }
}

