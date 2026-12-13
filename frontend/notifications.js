document.addEventListener("DOMContentLoaded", function () {

    const container = document.getElementById("notificationsContainer");

    const totalCount = document.getElementById("totalCount");

    const unreadCount = document.getElementById("unreadCount");

    const refreshButton = document.getElementById("refreshButton");

    const markAllButton = document.getElementById("markAllButton");

    const clearReadButton = document.getElementById("clearReadButton");

    let allNotifications = [];

    let currentFilter = "all";


    function escapeHTML(value) {

        return String(value ?? "").replace(/[&<>"']/g, character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[character]);

    }


    async function apiRequest(url, options = {}) {

        const response = await fetch(url, {
            credentials: "same-origin",
            ...options,
            headers: {
                ...(options.headers || {})
            }
        });

        if (response.status === 401) {
            window.location.href = "/student/login";
            throw new Error("Please log in again.");
        }

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Request failed.");
        }

        return data;
    }


    function formatDate(value) {

        if (!value) return "Date unavailable";

        const normalized = value.includes("T")
            ? value
            : value.replace(" ", "T") + "Z";

        const date = new Date(normalized);

        if (Number.isNaN(date.getTime())) {
            return escapeHTML(value);
        }

        return date.toLocaleString("en-IN", {
            dateStyle: "medium",
            timeStyle: "short"
        });

    }


    function getNotificationLink(notification) {

        switch (notification.notification_type) {

            case "new_drive":
            case "deadline_reminder":
                return "/student/placements";

            case "application_submitted":
            case "status_updated":
                return "/student/applications";

            default:
                return "/student/notifications";
        }

    }


    function renderNotifications() {

        const filtered = allNotifications.filter(notification => {

            if (currentFilter === "unread") {
                return notification.is_read === 0;
            }

            if (currentFilter === "read") {
                return notification.is_read === 1;
            }

            return true;

        });

        totalCount.textContent = allNotifications.length;

        unreadCount.textContent = allNotifications.filter(
            notification => notification.is_read === 0
        ).length;

        if (filtered.length === 0) {

            container.innerHTML = `
                <div class="empty-state">
                    No ${currentFilter === "all" ? "" : currentFilter + " "}
                    notifications found.
                </div>
            `;

            return;
        }


        container.innerHTML = filtered.map(notification => `

            <article class="notification-card
                ${notification.is_read === 0 ? "unread" : ""}">

                <div class="notification-content">

                    <div class="notification-title">

                        ${notification.is_read === 0
                            ? '<span class="unread-dot"></span>'
                            : ''}

                        ${escapeHTML(notification.title)}

                    </div>

                    <p class="notification-message">
                        ${escapeHTML(notification.message)}
                    </p>

                    <span class="notification-type">
                        ${escapeHTML(
                            notification.notification_type.replaceAll("_", " ")
                        )}
                    </span>

                    <p class="notification-meta">
                        ${formatDate(notification.created_at)}
                    </p>

                </div>

                <div class="notification-actions">

                    <button
                        class="view-button"
                        data-action="view"
                        data-id="${notification.id}">
                        View
                    </button>

                    ${notification.is_read === 0 ? `

                        <button
                            class="read-button"
                            data-action="read"
                            data-id="${notification.id}">
                            Mark Read
                        </button>

                    ` : ""}

                    <button
                        class="delete-button"
                        data-action="delete"
                        data-id="${notification.id}">
                        Delete
                    </button>

                </div>

            </article>

        `).join("");

    }


    async function loadNotifications() {

        container.innerHTML = `
            <div class="empty-state">
                Loading notifications...
            </div>
        `;

        try {

            const data = await apiRequest("/api/notifications");

            allNotifications = data.notifications || [];

            renderNotifications();

        } catch (error) {

            console.error(error);

            container.innerHTML = `
                <div class="empty-state">
                    ${escapeHTML(error.message)}
                </div>
            `;

        }

    }


    async function markAsRead(id) {

        try {

            await apiRequest(`/api/notifications/${id}/read`, {
                method: "PUT"
            });

            await loadNotifications();

        } catch (error) {
            alert(error.message);
        }

    }


    async function deleteNotification(id) {

        if (!confirm("Delete this notification?")) {
            return;
        }

        try {

            await apiRequest(`/api/notifications/${id}`, {
                method: "DELETE"
            });

            await loadNotifications();

        } catch (error) {
            alert(error.message);
        }

    }


    async function markAllAsRead() {

        try {

            await apiRequest("/api/notifications/read-all", {
                method: "PUT"
            });

            await loadNotifications();

        } catch (error) {
            alert(error.message);
        }

    }


    async function clearReadNotifications() {

        if (!confirm("Clear all read notifications?")) {
            return;
        }

        try {

            await apiRequest("/api/notifications/clear-read", {
                method: "DELETE"
            });

            await loadNotifications();

        } catch (error) {
            alert(error.message);
        }

    }


    container.addEventListener("click", async function (event) {

        const button = event.target.closest("button[data-action]");

        if (!button) return;

        const id = Number(button.dataset.id);

        const action = button.dataset.action;

        const notification = allNotifications.find(
            item => item.id === id
        );

        if (!notification) return;

        if (action === "read") {
            await markAsRead(id);
        }

        else if (action === "delete") {
            await deleteNotification(id);
        }

        else if (action === "view") {

            if (notification.is_read === 0) {
                await markAsRead(id);
            }

            window.location.href = getNotificationLink(notification);

        }

    });


    document.querySelectorAll(".filter-button").forEach(button => {

        button.addEventListener("click", function () {

            document.querySelectorAll(".filter-button").forEach(item => {
                item.classList.remove("active");
            });

            this.classList.add("active");

            currentFilter = this.dataset.filter;

            renderNotifications();

        });

    });


    refreshButton.addEventListener("click", loadNotifications);

    markAllButton.addEventListener("click", markAllAsRead);

    clearReadButton.addEventListener("click", clearReadNotifications);


    loadNotifications();

});