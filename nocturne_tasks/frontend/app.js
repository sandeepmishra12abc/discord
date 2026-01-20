// Main Application Logic
let currentUser = null;
let allUsers = [];
let allTasks = [];

// ===== SESSION MANAGEMENT =====
const SESSION = {
    getToken: () => localStorage.getItem("token"),
    setToken: (token) => localStorage.setItem("token", token),
    clearToken: () => localStorage.removeItem("token"),
    isLoggedIn: () => !!localStorage.getItem("token")
};

// ===== INITIALIZATION =====
document.addEventListener("DOMContentLoaded", async () => {
    // Check if user is logged in - restore session
    const savedToken = api.token;
    console.log("Page loaded. Saved token:", savedToken ? "exists" : "none");
    
    if (savedToken) {
        try {
            console.log("Fetching user profile...");
            currentUser = await api.auth.getMe();
            console.log("User profile loaded:", currentUser);
            showMainApp();
        } catch (err) {
            // Token expired or invalid
            console.log("Session expired or invalid:", err.message);
            logout();
        }
    } else {
        console.log("No saved token, showing login form");
    }
    
    // Auth form handlers
    document.querySelectorAll(".auth-tab").forEach(tab => {
        tab.addEventListener("click", (e) => switchAuthTab(e.target.dataset.tab));
    });
    
    document.getElementById("loginForm").addEventListener("submit", handleLogin);
    document.getElementById("signupForm").addEventListener("submit", handleSignup);
    
    // OAuth button handlers
    document.querySelectorAll(".btn-oauth.google").forEach(btn => {
        btn.addEventListener("click", handleGoogleLogin);
    });
    
    document.querySelectorAll(".btn-oauth.discord").forEach(btn => {
        btn.addEventListener("click", handleDiscordLogin);
    });
    
    document.getElementById("logoutBtn")?.addEventListener("click", logout);
    
    // Check for OAuth callback
    handleOAuthCallback();
});

// ===== AUTH HANDLERS =====
function switchAuthTab(tab) {
    document.querySelectorAll(".auth-tab").forEach(t => t.classList.remove("active"));
    document.querySelectorAll(".auth-form").forEach(f => f.classList.remove("active"));
    
    event.target.classList.add("active");
    document.getElementById(`${tab}Form`).classList.add("active");
}

async function handleLogin(e) {
    e.preventDefault();
    const email = document.getElementById("loginEmail").value;
    const password = document.getElementById("loginPassword").value;
    
    try {
        console.log("Attempting login...");
        const response = await api.auth.login(email, password);
        console.log("Login response:", response);
        api.token = response.access_token;  // This now uses the setter
        console.log("Token set. New token:", api.token ? "exists" : "none");
        currentUser = response.user;
        console.log("User set:", currentUser);
        showMainApp();
    } catch (err) {
        console.error("Login error:", err);
        alert("Login failed: " + err.message);
    }
}

async function handleSignup(e) {
    e.preventDefault();
    const email = document.getElementById("signupEmail").value;
    const username = document.getElementById("signupUsername").value;
    const password = document.getElementById("signupPassword").value;
    
    try {
        console.log("Attempting signup...");
        const response = await api.auth.signup(email, username, password);
        console.log("Signup response:", response);
        api.token = response.access_token;  // This now uses the setter
        console.log("Token set. New token:", api.token ? "exists" : "none");
        currentUser = response.user;
        console.log("User set:", currentUser);
        showMainApp();
    } catch (err) {
        console.error("Signup error:", err);
        alert("Signup failed: " + err.message);
    }
}

// ===== OAUTH HANDLERS =====
async function handleGoogleLogin() {
    try {
        const response = await fetch('/api/auth/google/login');
        const data = await response.json();
        
        if (!data.params.client_id) {
            alert("Google OAuth not configured. Please add GOOGLE_CLIENT_ID to .env");
            return;
        }
        
        const params = new URLSearchParams(data.params);
        window.location.href = `${data.auth_url}?${params}`;
    } catch (err) {
        alert("Google login failed: " + err.message);
    }
}

async function handleDiscordLogin() {
    try {
        const response = await fetch('/api/auth/discord/login');
        const data = await response.json();
        
        if (!data.params.client_id) {
            alert("Discord OAuth not configured. Please add DISCORD_CLIENT_ID to .env");
            return;
        }
        
        const params = new URLSearchParams(data.params);
        window.location.href = `${data.auth_url}?${params}`;
    } catch (err) {
        alert("Discord login failed: " + err.message);
    }
}

// Handle OAuth callback
async function handleOAuthCallback() {
    const params = new URLSearchParams(window.location.search);
    const code = params.get('code');
    
    if (code) {
        try {
            // Show loading message
            const authModal = document.getElementById("authModal");
            if (authModal) {
                authModal.innerHTML = '<div class="modal-content"><h2>Authenticating with Google...</h2><p>Please wait...</p></div>';
            }
            
            // Exchange code for token on backend
            const response = await fetch(`/api/auth/google/callback`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ code })
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'OAuth callback failed');
            }
            
            const data = await response.json();
            api.token = data.access_token;  // This now uses the setter
            currentUser = data.user;
            
            // Clear URL
            window.history.replaceState({}, document.title, window.location.pathname);
            
            // Show main app
            showMainApp();
        } catch (err) {
            alert("Google OAuth failed: " + err.message);
            // Clear code from URL
            window.history.replaceState({}, document.title, window.location.pathname);
            // Reload to show login form
            location.reload();
        }
    }
}

function logout() {
    api.token = null;  // This now uses the setter
    currentUser = null;
    document.getElementById("authModal").classList.add("active");
    document.getElementById("mainApp").classList.add("hidden");
    document.getElementById("loginEmail").value = "";
    document.getElementById("loginPassword").value = "";
    document.getElementById("signupEmail").value = "";
    document.getElementById("signupUsername").value = "";
    document.getElementById("signupPassword").value = "";
}

// ===== MAIN APP =====
function showMainApp() {
    document.getElementById("authModal").classList.remove("active");
    document.getElementById("mainApp").classList.remove("hidden");
    
    document.getElementById("userDisplay").textContent = currentUser.username;
    document.getElementById("roleDisplay").textContent = currentUser.role.toUpperCase();
    
    loadPanel();
}

function loadPanel() {
    document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
    
    if (currentUser.role === "owner") {
        document.getElementById("ownerPanel").classList.add("active");
        loadOwnerPanel();
    } else if (currentUser.role === "admin") {
        document.getElementById("adminPanel").classList.add("active");
        loadAdminPanel();
    } else {
        document.getElementById("memberPanel").classList.add("active");
        loadMemberPanel();
    }
}

// ===== MEMBER PANEL =====
async function loadMemberPanel() {
    try {
        allTasks = await api.tasks.getAll();
        displayMemberTasks();
    } catch (err) {
        console.error("Failed to load tasks:", err);
    }
}

function displayMemberTasks() {
    const container = document.getElementById("memberTaskList");
    container.innerHTML = "";
    
    allTasks.forEach(task => {
        container.appendChild(createTaskCard(task, "member"));
    });
}

// ===== ADMIN PANEL =====
async function loadAdminPanel() {
    setupAdminTabs();
    await loadAdminSectionDistribute();
}

function setupAdminTabs() {
    document.querySelectorAll(".admin-tab").forEach(tab => {
        tab.removeEventListener("click", tabHandler);
        tab.addEventListener("click", tabHandler);
    });
    
    function tabHandler(e) {
        const section = e.target.dataset.section;
        document.querySelectorAll(".admin-tab").forEach(t => t.classList.remove("active"));
        document.querySelectorAll(".admin-section").forEach(s => s.classList.remove("active"));
        
        e.target.classList.add("active");
        document.getElementById(section).classList.add("active");
        
        if (section === "view-all-tasks") {
            loadAdminSectionViewAll();
        }
    }
}

async function loadAdminSectionDistribute() {
    try {
        allUsers = await api.users.getAll();
        const members = allUsers.filter(u => u.role === "member");
        
        const memberSelect = document.getElementById("assignMember");
        memberSelect.innerHTML = '<option value="">-- Select Member --</option>';
        members.forEach(member => {
            const option = document.createElement("option");
            option.value = member.id;
            option.textContent = member.username;
            memberSelect.appendChild(option);
        });
    } catch (err) {
        console.error("Failed to load members:", err);
    }
    
    const form = document.getElementById("createTaskForm");
    form.removeEventListener("submit", submitTask);
    form.addEventListener("submit", submitTask);
}

async function submitTask(e) {
    e.preventDefault();
    
    const title = document.getElementById("taskTitle").value;
    const description = document.getElementById("taskDescription").value;
    const urgency = document.getElementById("taskUrgency").value;
    const assigned_to = parseInt(document.getElementById("assignMember").value) || null;
    const due_date = document.getElementById("taskDueDate").value || null;
    
    try {
        await api.tasks.create(title, description, urgency, assigned_to, due_date);
        alert("Task created successfully!");
        form.reset();
        allTasks = await api.tasks.getAll();
    } catch (err) {
        alert("Failed to create task: " + err.message);
    }
}

async function loadAdminSectionViewAll() {
    try {
        allTasks = await api.tasks.getAll();
        displayAdminTasks();
    } catch (err) {
        console.error("Failed to load tasks:", err);
    }
}

function displayAdminTasks() {
    const container = document.getElementById("adminTaskList");
    container.innerHTML = "";
    
    const sortBy = document.getElementById("sortBy")?.value || "urgency";
    const sorted = sortTasks(allTasks, sortBy);
    
    sorted.forEach(task => {
        container.appendChild(createTaskCard(task, "admin"));
    });
}

function sortTasks(tasks, sortBy) {
    const urgencyOrder = { critical: 0, high: 1, medium: 2, low: 3 };
    
    switch (sortBy) {
        case "urgency":
            return [...tasks].sort((a, b) => urgencyOrder[a.urgency] - urgencyOrder[b.urgency]);
        case "created":
            return [...tasks].sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
        case "due":
            return [...tasks].sort((a, b) => {
                if (!a.due_date) return 1;
                if (!b.due_date) return -1;
                return new Date(a.due_date) - new Date(b.due_date);
            });
        case "status":
            const statusOrder = { pending: 0, in_progress: 1, completed: 2 };
            return [...tasks].sort((a, b) => statusOrder[a.status] - statusOrder[b.status]);
        default:
            return tasks;
    }
}

// ===== OWNER PANEL =====
async function loadOwnerPanel() {
    setupOwnerTabs();
    await loadOwnerSectionAccounts();
}

function setupOwnerTabs() {
    document.querySelectorAll(".owner-tab").forEach(tab => {
        tab.removeEventListener("click", tabHandler);
        tab.addEventListener("click", tabHandler);
    });
    
    function tabHandler(e) {
        const section = e.target.dataset.section;
        document.querySelectorAll(".owner-tab").forEach(t => t.classList.remove("active"));
        document.querySelectorAll(".owner-section").forEach(s => s.classList.remove("active"));
        
        e.target.classList.add("active");
        document.getElementById(section).classList.add("active");
        
        if (section === "audit-logs") {
            loadOwnerSectionAudit();
        } else if (section === "task-overview") {
            loadOwnerSectionTasks();
        }
    }
}

async function loadOwnerSectionAccounts() {
    try {
        allUsers = await api.users.getAll();
        displayUsers();
    } catch (err) {
        console.error("Failed to load users:", err);
    }
}

function displayUsers() {
    const container = document.getElementById("usersList");
    container.innerHTML = "";
    
    allUsers.forEach(user => {
        container.appendChild(createUserCard(user));
    });
}

function createUserCard(user) {
    const card = document.createElement("div");
    card.className = "user-card";
    
    const info = document.createElement("div");
    info.className = "user-info";
    info.innerHTML = `
        <h3>${user.username}</h3>
        <p>${user.email}</p>
        <div class="user-role-badge ${user.role}">${user.role.toUpperCase()}</div>
        ${user.is_suspended ? '<div class="user-suspended">SUSPENDED</div>' : ''}
    `;
    
    const actions = document.createElement("div");
    actions.className = "user-actions";
    
    if (!user.is_suspended) {
        const suspendBtn = document.createElement("button");
        suspendBtn.className = "btn btn-secondary";
        suspendBtn.textContent = "Suspend";
        suspendBtn.onclick = () => suspendUser(user.id);
        actions.appendChild(suspendBtn);
    } else {
        const activateBtn = document.createElement("button");
        activateBtn.className = "btn btn-primary";
        activateBtn.textContent = "Activate";
        activateBtn.onclick = () => activateUser(user.id);
        actions.appendChild(activateBtn);
    }
    
    const roleSelect = document.createElement("select");
    roleSelect.innerHTML = `
        <option value="member" ${user.role === "member" ? "selected" : ""}>Member</option>
        <option value="admin" ${user.role === "admin" ? "selected" : ""}>Admin</option>
        <option value="owner" ${user.role === "owner" ? "selected" : ""}>Owner</option>
    `;
    roleSelect.onchange = (e) => changeUserRole(user.id, e.target.value);
    actions.appendChild(roleSelect);
    
    const deleteBtn = document.createElement("button");
    deleteBtn.className = "btn btn-secondary";
    deleteBtn.textContent = "Delete";
    deleteBtn.onclick = () => {
        if (confirm("Are you sure?")) deleteUser(user.id);
    };
    actions.appendChild(deleteBtn);
    
    card.appendChild(info);
    card.appendChild(actions);
    return card;
}

async function suspendUser(userId) {
    try {
        await api.users.suspend(userId);
        allUsers = await api.users.getAll();
        displayUsers();
    } catch (err) {
        alert("Failed: " + err.message);
    }
}

async function activateUser(userId) {
    try {
        await api.users.activate(userId);
        allUsers = await api.users.getAll();
        displayUsers();
    } catch (err) {
        alert("Failed: " + err.message);
    }
}

async function changeUserRole(userId, role) {
    try {
        await api.users.changeRole(userId, role);
        allUsers = await api.users.getAll();
        displayUsers();
    } catch (err) {
        alert("Failed: " + err.message);
    }
}

async function deleteUser(userId) {
    try {
        await api.users.delete(userId);
        allUsers = await api.users.getAll();
        displayUsers();
    } catch (err) {
        alert("Failed: " + err.message);
    }
}

async function loadOwnerSectionAudit() {
    try {
        const logs = await api.audit.getLogs();
        displayAuditLogs(logs);
    } catch (err) {
        console.error("Failed to load audit logs:", err);
    }
}

function displayAuditLogs(logs) {
    const container = document.getElementById("auditLogsList");
    container.innerHTML = "";
    
    logs.forEach(log => {
        const item = document.createElement("div");
        item.className = "audit-log-item";
        item.innerHTML = `
            <div class="audit-log-action">${log.action}</div>
            <div class="audit-log-details">${log.details || ""}</div>
            <div class="audit-log-time">User #${log.user_id} - ${new Date(log.created_at).toLocaleString()}</div>
        `;
        container.appendChild(item);
    });
}

async function loadOwnerSectionTasks() {
    try {
        allTasks = await api.tasks.getAll();
        displayOwnerTasks();
        updateStats();
    } catch (err) {
        console.error("Failed to load tasks:", err);
    }
}

function displayOwnerTasks() {
    const container = document.getElementById("ownerTaskList");
    container.innerHTML = "";
    
    allTasks.forEach(task => {
        container.appendChild(createTaskCard(task, "owner"));
    });
}

function updateStats() {
    const stats = {
        total: allTasks.length,
        pending: allTasks.filter(t => t.status === "pending").length,
        inProgress: allTasks.filter(t => t.status === "in_progress").length,
        completed: allTasks.filter(t => t.status === "completed").length,
    };
    
    document.getElementById("statTotalTasks").textContent = stats.total;
    document.getElementById("statPending").textContent = stats.pending;
    document.getElementById("statInProgress").textContent = stats.inProgress;
    document.getElementById("statCompleted").textContent = stats.completed;
}

// ===== SHARED COMPONENTS =====
function createTaskCard(task, role) {
    const card = document.createElement("div");
    card.className = `task-card urgency-${task.urgency}`;
    
    const header = document.createElement("div");
    header.className = "task-header";
    header.innerHTML = `
        <div class="task-title">${task.title}</div>
        <span class="task-urgency ${task.urgency}">${task.urgency.toUpperCase()}</span>
    `;
    
    const description = document.createElement("div");
    description.className = "task-description";
    description.textContent = task.description || "No description";
    
    const footer = document.createElement("div");
    footer.className = "task-footer";
    
    const dueDate = task.due_date ? new Date(task.due_date).toLocaleDateString() : "No due date";
    footer.innerHTML = `
        <span>📅 ${dueDate}</span>
        <span class="task-status ${task.status}">${task.status.replace("_", " ").toUpperCase()}</span>
    `;
    
    if (role !== "member" || task.assigned_to === currentUser.id) {
        const actions = document.createElement("div");
        actions.className = "task-actions";
        
        if (task.status !== "completed") {
            const progressBtn = document.createElement("button");
            progressBtn.className = "btn btn-secondary";
            progressBtn.textContent = task.status === "pending" ? "Start" : "Complete";
            progressBtn.onclick = () => {
                const newStatus = task.status === "pending" ? "in_progress" : "completed";
                updateTaskStatus(task.id, newStatus);
            };
            actions.appendChild(progressBtn);
        }
        
        if (role === "admin" || role === "owner") {
            const deleteBtn = document.createElement("button");
            deleteBtn.className = "btn btn-secondary";
            deleteBtn.textContent = "Delete";
            deleteBtn.onclick = () => {
                if (confirm("Delete task?")) deleteTaskHandler(task.id);
            };
            actions.appendChild(deleteBtn);
        }
        
        footer.appendChild(actions);
    }
    
    card.appendChild(header);
    card.appendChild(description);
    card.appendChild(footer);
    
    return card;
}

async function updateTaskStatus(taskId, newStatus) {
    try {
        await api.tasks.update(taskId, { status: newStatus });
        allTasks = await api.tasks.getAll();
        
        if (currentUser.role === "member") {
            displayMemberTasks();
        } else if (currentUser.role === "admin") {
            displayAdminTasks();
        } else {
            displayOwnerTasks();
        }
    } catch (err) {
        alert("Failed: " + err.message);
    }
}

async function deleteTaskHandler(taskId) {
    try {
        await api.tasks.delete(taskId);
        allTasks = await api.tasks.getAll();
        
        if (currentUser.role === "admin") {
            displayAdminTasks();
        } else {
            displayOwnerTasks();
        }
    } catch (err) {
        alert("Failed: " + err.message);
    }
}

document.getElementById("sortBy")?.addEventListener("change", () => {
    if (currentUser.role === "admin") {
        displayAdminTasks();
    }
});
