// API Module - handles all HTTP requests
const API_BASE = "http://localhost:8000/api";

const api = {
    get token() {
        return localStorage.getItem("token");
    },
    
    set token(value) {
        if (value) {
            localStorage.setItem("token", value);
        } else {
            localStorage.removeItem("token");
        }
    },
    
    async request(method, endpoint, body = null) {
        const url = `${API_BASE}${endpoint}`;
        const options = {
            method,
            headers: {
                "Content-Type": "application/json",
            }
        };
        
        if (this.token) {
            options.headers["Authorization"] = `Bearer ${this.token}`;
        }
        
        if (body) {
            options.body = JSON.stringify(body);
        }
        
        try {
            const response = await fetch(url, options);
            const text = await response.text();
            
            if (!response.ok) {
                let errorMsg = "Request failed";
                try {
                    const error = JSON.parse(text);
                    errorMsg = error.detail || errorMsg;
                } catch (e) {
                    errorMsg = text || errorMsg;
                }
                throw new Error(errorMsg);
            }
            
            if (!text) {
                return null;
            }
            
            try {
                return JSON.parse(text);
            } catch (e) {
                console.error("Failed to parse response:", text);
                throw new Error("Invalid response from server");
            }
        } catch (err) {
            console.error("API Error:", err);
            throw err;
        }
    },
    
    // AUTH
    auth: {
        signup: (email, username, password) =>
            api.request("POST", "/auth/signup", { email, username, password }),
        
        login: (email, password) =>
            api.request("POST", "/auth/login", { email, password }),
        
        getMe: () =>
            api.request("GET", "/auth/me"),
    },
    
    // TASKS
    tasks: {
        create: (title, description, urgency, assigned_to, due_date) =>
            api.request("POST", "/tasks", { title, description, urgency, assigned_to, due_date }),
        
        getAll: () =>
            api.request("GET", "/tasks"),
        
        getOne: (taskId) =>
            api.request("GET", `/tasks/${taskId}`),
        
        update: (taskId, updates) =>
            api.request("PUT", `/tasks/${taskId}`, updates),
        
        delete: (taskId) =>
            api.request("DELETE", `/tasks/${taskId}`),
    },
    
    // USERS
    users: {
        getAll: () =>
            api.request("GET", "/users"),
        
        suspend: (userId) =>
            api.request("PUT", `/users/${userId}/suspend`),
        
        activate: (userId) =>
            api.request("PUT", `/users/${userId}/activate`),
        
        changeRole: (userId, role) =>
            api.request("PUT", `/users/${userId}/role`, { role }),
        
        delete: (userId) =>
            api.request("DELETE", `/users/${userId}`),
    },
    
    // AUDIT
    audit: {
        getLogs: () =>
            api.request("GET", "/audit-logs"),
    }
};
