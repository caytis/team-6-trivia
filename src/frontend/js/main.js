// Helpers shared by every page.

function escapeHtml(value) {
    return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
}

function pluralize(count, word) {
    return `${count} ${word}${count === 1 ? "" : "s"}`;
}

// 90 -> "1:30", 3725 -> "1:02:05"
function formatClock(totalSeconds) {
    const seconds = Math.max(0, Math.ceil(totalSeconds));
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = String(seconds % 60).padStart(2, "0");
    return h ? `${h}:${String(m).padStart(2, "0")}:${s}` : `${m}:${s}`;
}

// 90 -> "1 min 30 sec", 300 -> "5 min"
function formatTimeLimit(totalSeconds) {
    const m = Math.floor(totalSeconds / 60);
    const s = totalSeconds % 60;
    return [m && `${m} min`, s && `${s} sec`].filter(Boolean).join(" ");
}

// Link other people can open: public quizzes by ID, unlisted quizzes by their share token.
function quizShareUrl(quiz, shareToken = quiz.share_token) {
    const page = new URL("quiz.html", window.location.href);
    if (quiz.visibility === "UNLISTED") page.searchParams.set("share", shareToken);
    else page.searchParams.set("id", quiz.id);
    return page.href;
}

// Copies text, falling back to selecting it when the Clipboard API is unavailable (e.g. plain http).
async function copyText(text, input) {
    try {
        await navigator.clipboard.writeText(text);
        return true;
    } catch {
        if (input) {
            input.focus();
            input.select();
        }
        return false;
    }
}

const VISIBILITY_LABELS = {
    PUBLIC: "Public: listed in Browse",
    UNLISTED: "Unlisted: only people with the link",
};

// Card linking to a quiz's own page (quiz.html?id=...).
function renderQuizCard(quiz) {
    const description = quiz.description || "No description yet.";
    const levels = (quiz.difficulties || []).map(value => ({ EASY: "Easy", MEDIUM: "Medium", HARD: "Hard" })[value]).filter(Boolean);
    const difficulty = levels.length > 1 ? `Mixed difficulty: ${levels.join(", ")}` : levels[0] || "No difficulty set";

    return `
        <a href="quiz.html?id=${encodeURIComponent(quiz.id)}"
           class="group flex flex-col bg-[var(--color-surface)] border border-[var(--color-border)] rounded-2xl p-6 hover:border-[var(--color-primary)] hover:bg-[var(--color-surface-hover)] transition">
            <span class="text-xs font-semibold uppercase tracking-widest text-[var(--color-accent)] mb-3">
                ${escapeHtml(quiz.category_name)}
            </span>
            <h3 class="text-xl font-bold mb-2">${escapeHtml(quiz.title)}</h3>
            <p class="text-sm text-[var(--color-text-muted)] mb-2">${escapeHtml(difficulty)}</p>
            <p class="text-[var(--color-text-muted)] mb-6 flex-1">${escapeHtml(description)}</p>
            <div class="flex justify-between items-center text-sm">
                <span class="text-[var(--color-text-muted)]">
                    ${pluralize(quiz.question_count, "question")}${quiz.time_limit_seconds ? ` · ⏱ ${formatTimeLimit(quiz.time_limit_seconds)}` : ""}
                </span>
                <span class="font-semibold text-[var(--color-accent)] group-hover:translate-x-1 transition">Play →</span>
            </div>
        </a>
    `;
}

// Replaces the contents of `container` with a centered status message.
function renderMessage(container, message, { isError = false } = {}) {
    container.innerHTML = `
        <p class="col-span-full text-center py-12 ${isError ? "text-[var(--color-error)]" : "text-[var(--color-text-muted)]"}">
            ${escapeHtml(message)}
        </p>
    `;
}
