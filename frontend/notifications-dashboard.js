document.addEventListener("DOMContentLoaded", function () {

    const notificationPage = "/student/notifications";

    // Connect sidebar Notifications button.

    document.querySelectorAll(".nav-link").forEach(button => {

        if (button.textContent.trim().includes("Notifications")) {

            button.removeAttribute("onclick");

            button.addEventListener("click", function () {
                window.location.href = notificationPage;
            });

        }

    });


    // Connect top notification icon.

    const notificationButton = document.querySelector(
        ".topbar-right .notification"
    );

    if (notificationButton) {

        notificationButton.removeAttribute("onclick");

        notificationButton.addEventListener("click", function () {
            window.location.href = notificationPage;
        });

    }


    // Add unread count badge.

    if (notificationButton) {

        const badge = document.createElement("span");

        badge.id = "dashboardNotificationBadge";

        badge.style.cssText = `
            position:absolute;
            top:-5px;
            right:-5px;
            min-width:17px;
            height:17px;
            padding:0 4px;
            background:#e34848;
            color:white;
            border-radius:20px;
            font-size:10px;
            display:none;
            place-items:center;
        `;

        notificationButton.style.position = "relative";

        notificationButton.appendChild(badge);


        async function updateNotificationBadge() {

            try {

                const response = await fetch(
                    "/api/notifications/count",
                    { credentials: "same-origin" }
                );

                if (response.status === 401) return;

                if (!response.ok) return;

                const data = await response.json();

                const count = Number(data.unread_count || 0);

                badge.textContent = count > 99 ? "99+" : count;

                badge.style.display = count > 0 ? "grid" : "none";

            } catch (error) {

                console.error(
                    "Notification badge error:",
                    error
                );

            }

        }

        updateNotificationBadge();

        setInterval(updateNotificationBadge, 30000);

    }

});