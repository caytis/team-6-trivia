// Thin wrapper around the Django REST API (src/backend/trivia/urls.py).
// The pages are served by Django, so the API lives on the same origin.
const API_BASE = "/api";

function readCookie(name) {
    const match = document.cookie.split("; ").find((row) => row.startsWith(`${name}=`));
    return match ? decodeURIComponent(match.slice(name.length + 1)) : "";
}

// Django requires its CSRF token on state-changing requests from a signed-in browser.
async function csrfToken() {
    let token = readCookie("csrftoken");
    if (!token) {
        const response = await fetch(`${API_BASE}/auth/csrf/`, { credentials: "same-origin" });
        token = (await response.json()).csrfToken;
    }
    return token;
}

async function apiRequest(path, options = {}) {
    const method = (options.method || "GET").toUpperCase();
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
        headers["X-CSRFToken"] = await csrfToken();
    }
    const response = await fetch(`${API_BASE}${path}`, {
        credentials: "same-origin",
        ...options,
        headers,
    });

    if (!response.ok) {
        const error = new Error(`Request to ${path} failed (${response.status})`);
        error.status = response.status;
        // DRF validation errors come back as JSON, e.g. {"title": ["This field is required."]}
        error.data = await response.json().catch(() => null);
        throw error;
    }

    return response.json();
}

const api = {
    getQuizzes: () => apiRequest("/quizzes/"),
    getQuizCatalog: (filters) => apiRequest(`/quizzes/catalog/?${new URLSearchParams(filters)}`),
    getCategories: () => apiRequest("/categories/"),
    // Quiz details + its questions/options (answers are not included).
    getQuizForPlay: (quizId) => apiRequest(`/quizzes/${quizId}/play/`),
    // Anonymous attempts and submitted answers are persisted by the backend.
    // Unlisted quizzes need the token from their share link.
    createAttempt: (quizId, playerName = "Guest", shareToken = "") =>
        apiRequest("/quiz-attempts/", {
            method: "POST",
            body: JSON.stringify({ quiz: quizId, player_name: playerName, share_token: shareToken }),
        }),
    submitAnswer: (attemptId, questionId, answer) =>
        apiRequest("/quiz-responses/", {
            method: "POST",
            body: JSON.stringify({ attempt: attemptId, question: questionId, answer_text: String(answer) }),
        }),
    completeAttempt: (attemptId) =>
        apiRequest(`/quiz-attempts/${attemptId}/complete/`, { method: "POST", body: JSON.stringify({}) }),
    // Kept for callers that only need a non-persistent answer check.
    checkAnswer: (questionId, answer) =>
        apiRequest(`/questions/${questionId}/check/`, {
            method: "POST",
            body: JSON.stringify({ answer }),
        }),
    // Sharing: play by link, the signed-in user's quizzes, and owner-only controls.
    getSharedQuiz: (token) => apiRequest(`/quizzes/shared/${encodeURIComponent(token)}/`),
    // Signed-in history: completed attempts (20 per page) and one saved summary.
    getHistory: (page = 1) => apiRequest(`/history/?page=${encodeURIComponent(page)}`),
    getHistoryDetail: (attemptId) => apiRequest(`/history/${encodeURIComponent(attemptId)}/`),
    // Check whether a past result's quiz can be played again, and how it changed. Creates nothing.
    getPlayAgain: (attemptId) => apiRequest(`/history/${encodeURIComponent(attemptId)}/play-again/`),
    // Best score per player for one quiz (20 per page). Unlisted quizzes need their share token.
    getLeaderboard: (quizId, { page = 1, shareToken = "", version = "" } = {}) => {
        const query = new URLSearchParams({ page });
        if (shareToken) query.set("share_token", shareToken);
        if (version) query.set("version", version);
        return apiRequest(`/quizzes/${encodeURIComponent(quizId)}/leaderboard/?${query}`);
    },
    getMyQuizzes: () => apiRequest("/quizzes/mine/"),
    updateSharing: (quizId, visibility) =>
        apiRequest(`/quizzes/${quizId}/sharing/`, { method: "PATCH", body: JSON.stringify({ visibility }) }),
    resetShareLink: (quizId) =>
        apiRequest(`/quizzes/${quizId}/share-link/`, { method: "POST", body: JSON.stringify({}) }),
    // Creates a quiz with all of its questions at once. Returns the new quiz.
    createQuiz: (quiz) =>
        apiRequest("/quizzes/build/", {
            method: "POST",
            body: JSON.stringify(quiz),
        }),
};
