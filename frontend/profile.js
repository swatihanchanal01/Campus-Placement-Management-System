const API_BASE_URL = "http://127.0.0.1:5000";

const profileData = {
    technical_skills: [],
    soft_skills: [],
    projects: [],
    certifications: []
};

const fieldIds = {
    technical: "technicalSkillInput",
    soft: "softSkillInput",
    projects: "projectInput",
    certifications: "certificationInput"
};

const containerIds = {
    technical: "technicalSkills",
    soft: "softSkills",
    projects: "projects",
    certifications: "certifications"
};

const dataKeys = {
    technical: "technical_skills",
    soft: "soft_skills",
    projects: "projects",
    certifications: "certifications"
};

function showMessage(message, success = false) {
    const element = document.getElementById("profileMessage");
    element.textContent = message;
    element.style.color = success ? "green" : "#c0392b";
}

async function loadProfile() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/profile`, {
            method: "GET",
            credentials: "include"
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.message || "Unable to load profile.");
        }

        const student = result.student;
        const profile = student.profile;

        document.getElementById("studentName").textContent = student.name || "";
        document.getElementById("studentUSN").textContent = student.usn || "";
        document.getElementById("avatar").textContent =
            (student.name || "S").charAt(0).toUpperCase();

        document.getElementById("name").value = student.name || "";
        document.getElementById("usn").value = student.usn || "";
        document.getElementById("email").value = student.email || "";
        document.getElementById("phone").value = student.phone || "";
        document.getElementById("department").value = student.department_name || "";
        document.getElementById("semester").value =
            student.semester_name || student.semester_number || "";
        document.getElementById("cgpa").value = student.cgpa ?? "";

        document.getElementById("about").value = profile.about || "";
        
        document.getElementById("internship").value =
        profile.internship || "";

        document.getElementById("careerInterest").value =
        profile.career_interest || "";

        profileData.technical_skills = profile.technical_skills || [];
        profileData.soft_skills = profile.soft_skills || [];
        profileData.projects = profile.projects || [];
        profileData.certifications = profile.certifications || [];
        

        renderAllTags();

    } catch (error) {
        console.error("Profile loading error:", error);
        showMessage(error.message);
    }
}

function addItem(type) {
    const input = document.getElementById(fieldIds[type]);
    const value = input.value.trim();

    if (!value) {
        showMessage("Please enter a value first.");
        return;
    }

    const key = dataKeys[type];

    if (profileData[key].some(
        item => item.toLowerCase() === value.toLowerCase()
    )) {
        showMessage("This entry already exists.");
        return;
    }

    profileData[key].push(value);
    input.value = "";

    renderTags(type);
    showMessage("");
}

function removeItem(type, index) {
    profileData[dataKeys[type]].splice(index, 1);
    renderTags(type);
}

function renderTags(type) {
    const container = document.getElementById(containerIds[type]);
    const key = dataKeys[type];

    container.replaceChildren();

    profileData[key].forEach((item, index) => {
        const tag = document.createElement("div");
        tag.className = "tag";

        const label = document.createElement("span");
        label.textContent = item;

        const remove = document.createElement("span");
        remove.className = "remove-tag";
        remove.textContent = "×";
        remove.title = "Remove";
        remove.addEventListener("click", () => removeItem(type, index));

        tag.append(label, remove);
        container.appendChild(tag);
    });
}

function renderAllTags() {
    Object.keys(containerIds).forEach(renderTags);
}

document.getElementById("profileForm").addEventListener("submit", async function(event) {
    event.preventDefault();

    const saveButton = document.getElementById("saveButton");
    saveButton.disabled = true;
    saveButton.textContent = "Saving...";

    const payload = {
        about: document.getElementById("about").value.trim(),
        technical_skills: profileData.technical_skills,
        soft_skills: profileData.soft_skills,
        projects: profileData.projects,
        certifications: profileData.certifications,
        internship: document.getElementById("internship").value.trim(),
        career_interest: document.getElementById("careerInterest").value.trim()
    };

    try {
        const response = await fetch(`${API_BASE_URL}/api/profile`, {
            method: "PUT",
            credentials: "include",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.message || "Unable to save profile.");
        }

        showMessage("Profile saved successfully!", true);

    } catch (error) {
        console.error("Profile saving error:", error);
        showMessage(error.message);
    } finally {
        saveButton.disabled = false;
        saveButton.textContent = "Save Profile";
    }
});

loadProfile();

// ==========================================
// RESUME UPLOAD FUNCTIONALITY
// ==========================================

const resumeInput = document.getElementById("resumeFile");
const uploadResumeButton = document.getElementById("uploadResumeButton");
const resumeMessage = document.getElementById("resumeMessage");
const resumeDetails = document.getElementById("resumeDetails");

async function loadResume() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/resume`, {
            credentials: "include"
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.message || "Unable to load resume.");
        }

        if (result.uploaded) {
            displayResume(result.filename);
        } else {
            resumeDetails.textContent = "No resume uploaded yet.";
        }

    } catch (error) {
        console.error("Resume loading error:", error);
        resumeMessage.textContent = error.message;
    }
}

function displayResume(filename) {
    resumeDetails.replaceChildren();

    const name = document.createElement("p");
    name.textContent = `Uploaded Resume: ${filename}`;

    const viewButton = document.createElement("button");
    viewButton.type = "button";
    viewButton.textContent = "View / Download Resume";

    viewButton.addEventListener("click", () => {
        window.open(`${API_BASE_URL}/api/resume/view`, "_blank");
    });

    resumeDetails.append(name, viewButton);
}

uploadResumeButton.addEventListener("click", async () => {

    const file = resumeInput.files[0];

    if (!file) {
        resumeMessage.textContent = "Please select a resume first.";
        return;
    }

    const allowedTypes = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ];

    const extension = file.name.split(".").pop().toLowerCase();

    if (!["pdf", "docx"].includes(extension) ||
        !allowedTypes.includes(file.type)) {
        resumeMessage.textContent = "Only PDF and DOCX files are allowed.";
        return;
    }

    if (file.size > 5 * 1024 * 1024) {
        resumeMessage.textContent = "Resume size must be below 5 MB.";
        return;
    }

    const formData = new FormData();
    formData.append("resume", file);

    uploadResumeButton.disabled = true;
    uploadResumeButton.textContent = "Uploading...";

    try {
        const response = await fetch(`${API_BASE_URL}/api/resume`, {
            method: "POST",
            credentials: "include",
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.message || "Resume upload failed.");
        }

        resumeMessage.textContent = result.message;
        resumeMessage.style.color = "green";

        displayResume(result.filename);
        resumeInput.value = "";

    } catch (error) {
        console.error("Resume upload error:", error);
        resumeMessage.textContent = error.message;
        resumeMessage.style.color = "#c0392b";

    } finally {
        uploadResumeButton.disabled = false;
        uploadResumeButton.textContent = "Upload Resume";
    }
});

loadResume();