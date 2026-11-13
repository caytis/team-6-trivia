// My Quizzes: the signed-in user's quizzes (public and unlisted) with their share links.
const grid = document.getElementById("my-quizzes");

function renderMyQuiz(quiz, index) {
    const unlisted = quiz.visibility === "UNLISTED";
    const badge = unlisted
        ? "border-[var(--color-accent)] text-[var(--color-accent)]"
        : "border-[var(--color-success)] text-[var(--color-success)]";
    const link = quizShareUrl(quiz);
    return `
        <article class="flex flex-col bg-[var(--color-surface)] border border-[var(--color-border)] rounded-2xl p-6">
            <div class="flex justify-between items-start gap-3 mb-3">
                <span class="text-xs font-semibold uppercase tracking-widest text-[var(--color-accent)]">
                    ${escapeHtml(quiz.category_name || "No category")}
                </span>
                <span class="shrink-0 text-xs font-semibold px-2 py-0.5 rounded-full border ${badge}">
                    ${unlisted ? "Unlisted" : "Public"}
                </span>
            </div>
            <h2 class="text-xl font-bold mb-2">${escapeHtml(quiz.title)}</h2>
            <p class="text-sm text-[var(--color-text-muted)] mb-4 flex-1">
                ${pluralize(quiz.question_count, "question")}${quiz.time_limit_seconds ? ` · ⏱ ${formatTimeLimit(quiz.time_limit_seconds)}` : ""}
            </p>
            <label for="link-${index}" class="sr-only">Share link for ${escapeHtml(quiz.title)}</label>
            <div class="flex gap-2 mb-2">
                <input id="link-${index}" type="text" readonly value="${escapeHtml(link)}"
                       class="flex-1 min-w-0 bg-[var(--color-background)] border border-[var(--color-border)] rounded-xl px-3 py-2 text-xs">
                <button type="button" data-copy="link-${index}"
                        class="shrink-0 border border-[var(--color-border)] hover:bg-[var(--color-surface-hover)] font-semibold px-3 py-2 rounded-xl text-xs transition">
                    Copy link
                </button>
            </div>
            <p class="text-xs text-[var(--color-text-muted)] min-h-[1rem]" role="status" data-status="link-${index}"></p>
            <a href="${escapeHtml(link)}" class="mt-3 font-semibold text-[var(--color-accent)] hover:text-[var(--color-text)] transition">
                Open and manage sharing →
            </a>
        </article>
    `;
}

grid.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-copy]");
    if (!button) return;
    const input = document.getElementById(button.dataset.copy);
    const copied = await copyText(input.value, input);
    grid.querySelector(`[data-status="${button.dataset.copy}"]`).textContent =
        copied ? "Link copied." : "Press Ctrl+C to copy the selected link.";
});

async function init() {
    try {
        const quizzes = await api.getMyQuizzes();
        if (quizzes.length === 0) {
            renderMessage(grid, "You haven't published any quizzes yet.");
            return;
        }
        grid.innerHTML = quizzes.map(renderMyQuiz).join("");
    } catch (error) {
        if (error.status === 401 || error.status === 403) {
            grid.innerHTML = `
                <p class="col-span-full text-center py-12 text-[var(--color-text-muted)]">
                    <a href="login.html" class="text-[var(--color-accent)] underline">Sign in</a> to see the quizzes you published.
                </p>`;
            return;
        }
        console.error(error);
        renderMessage(grid, "Couldn't load your quizzes. Is the backend running?", { isError: true });
    }
}

init();
