// History: the signed-in user's completed quizzes (20 per page) and each saved summary. Read-only.
const listView = document.getElementById("history-list-view");
const detailView = document.getElementById("history-detail-view");
const statusEl = document.getElementById("history-status");
const errorBox = document.getElementById("history-error");
const listEl = document.getElementById("history-list");
const pager = document.getElementById("history-pager");

const params = new URLSearchParams(window.location.search);
const attemptId = params.get("attempt");
const pageNumber = Math.max(1, parseInt(params.get("page"), 10) || 1);

function formatWhen(iso) {
    return iso ? new Date(iso).toLocaleString() : "Unknown date";
}

function scoreText(item) {
    const base = `${item.score} / ${item.total} points`;
    return item.percent === null ? base : `${base} · ${item.percent}%`;
}

function signInPrompt(container) {
    container.innerHTML = `
        <p class="text-center py-12 text-[var(--color-text-muted)]">
            <a href="login.html" class="text-[var(--color-accent)] underline">Sign in</a> to see your quiz history.
        </p>`;
}

function showError(box, textEl, message) {
    textEl.textContent = message;
    box.classList.remove("hidden");
}

// ---- list ------------------------------------------------------------------

const UNAVAILABLE_LABEL = {
    deleted: "Quiz deleted",
    not_public: "No longer published",
    empty: "No questions right now",
};

// A past result is a link to its saved summary; "Play again" starts a fresh attempt of the same quiz.
function renderItem(item, page) {
    const href = `history.html?attempt=${encodeURIComponent(item.id)}&page=${page}`;
    const action = item.playable
        ? `<button type="button" data-play-again="${escapeHtml(item.id)}" aria-label="Play again: ${escapeHtml(item.quiz_title)}"
                   class="shrink-0 bg-[var(--color-primary)] hover:bg-[var(--color-primary-hover)] disabled:opacity-50 disabled:cursor-not-allowed text-[var(--color-button-text)] font-semibold px-4 py-2 rounded-xl transition">Play again</button>`
        : `<span class="shrink-0 text-sm text-[var(--color-text-muted)]" data-unavailable>${escapeHtml(UNAVAILABLE_LABEL[item.unavailable_reason] || "Unavailable")}</span>`;
    return `
        <li class="bg-[var(--color-surface)] border border-[var(--color-border)] rounded-2xl">
            <div class="flex flex-wrap items-center gap-3 px-5 py-4">
                <a href="${href}" class="flex flex-1 flex-wrap justify-between gap-2 min-w-0 hover:text-[var(--color-primary)] transition">
                    <span>
                        <span class="block font-semibold">${escapeHtml(item.quiz_title)}${item.quiz_available ? "" : ' <span class="text-xs text-[var(--color-text-muted)]">(quiz deleted)</span>'}</span>
                        <span class="block text-sm text-[var(--color-text-muted)]">${escapeHtml(formatWhen(item.completed_at))}</span>
                    </span>
                    <span class="font-semibold text-[var(--color-accent)]">${escapeHtml(scoreText(item))}</span>
                </a>
                ${action}
            </div>
            <p data-play-msg class="hidden px-5 pb-4 text-sm" role="alert"></p>
        </li>`;
}

// ---- Play again ------------------------------------------------------------

// Checks the quiz is still playable, then opens it. Nothing is created here: the attempt is made by
// the normal start button, so the saved result is never reopened or changed. While the check runs the
// button stays disabled, so repeated clicks send one request.
async function playAgain(button, resultId, messageEl) {
    if (button.dataset.busy) return;
    button.dataset.busy = "1";
    button.disabled = true;
    messageEl.classList.add("hidden");
    try {
        const info = await api.getPlayAgain(resultId);
        window.location.assign(`quiz.html?id=${encodeURIComponent(info.quiz_id)}&retake=${encodeURIComponent(resultId)}`);
    } catch (error) {
        if (error.status === 409) {
            messageEl.textContent = (error.data && error.data.detail) || "This quiz can't be played again.";
            messageEl.className = `${messageEl.dataset.base || "px-5 pb-4 text-sm"} text-[var(--color-text-muted)]`;
            button.textContent = "Unavailable";
            return; // stays disabled: the quiz is gone
        }
        if (error.status === 401 || error.status === 403) {
            messageEl.textContent = "Please sign in again to play this quiz.";
        } else if (error.status === 404) {
            messageEl.textContent = "That result was not found.";
        } else {
            messageEl.textContent = "Couldn't start the quiz. Your history is unchanged. Please try again.";
        }
        messageEl.className = `${messageEl.dataset.base || "px-5 pb-4 text-sm"} text-[var(--color-error)]`;
        delete button.dataset.busy;
        button.disabled = false;
    }
}

listEl.addEventListener("click", (event) => {
    const button = event.target.closest("[data-play-again]");
    if (!button) return;
    playAgain(button, button.dataset.playAgain, button.closest("li").querySelector("[data-play-msg]"));
});

async function loadList() {
    errorBox.classList.add("hidden");
    listEl.replaceChildren();
    pager.classList.add("hidden");
    statusEl.textContent = "Loading your history...";
    statusEl.classList.remove("hidden");
    try {
        const data = await api.getHistory(pageNumber);
        statusEl.classList.add("hidden");
        if (data.count === 0) {
            statusEl.classList.remove("hidden");
            statusEl.innerHTML = `You haven't finished any quizzes while signed in yet.
                <a href="browse.html" class="text-[var(--color-accent)] underline">Browse quizzes</a> and play one.`;
            return;
        }
        listEl.innerHTML = data.results.map((item) => renderItem(item, data.page)).join("");
        document.getElementById("history-page-label").textContent = `Page ${data.page} of ${data.total_pages}`;
        const prev = document.getElementById("history-prev");
        const next = document.getElementById("history-next");
        prev.disabled = data.previous_page === null;
        next.disabled = data.next_page === null;
        prev.onclick = () => goToPage(data.previous_page);
        next.onclick = () => goToPage(data.next_page);
        pager.classList.toggle("hidden", data.total_pages <= 1);
    } catch (error) {
        statusEl.classList.add("hidden");
        if (error.status === 401 || error.status === 403) return signInPrompt(listEl);
        if (error.status === 404 && pageNumber > 1) return goToPage(1);
        showError(errorBox, document.getElementById("history-error-text"), "Couldn't load your history. Please try again.");
        document.getElementById("history-retry").focus();
    }
}

function goToPage(page) {
    window.location.assign(`history.html?page=${page}`);
}

// ---- detail ----------------------------------------------------------------

const STATUS_LABEL = { SUBMITTED: null, TIMED_OUT: "Timed out", UNANSWERED: "Not answered" };

function renderRow(row) {
    let verdict;
    if (row.status === "TIMED_OUT" || row.status === "UNANSWERED") verdict = STATUS_LABEL[row.status];
    else verdict = row.is_correct ? "Correct" : "Incorrect";
    const good = row.is_correct;
    const tone = good ? "border-[var(--color-success)]" : "border-[var(--color-border)]";
    const answer = row.answer_text ? escapeHtml(row.answer_text) : "<em>No answer</em>";
    return `
        <li class="bg-[var(--color-surface)] border ${tone} rounded-2xl px-5 py-4">
            <div class="flex justify-between gap-3 mb-2">
                <span class="text-sm text-[var(--color-text-muted)]">Question ${row.position}</span>
                <span class="text-sm font-semibold ${good ? "text-[var(--color-success)]" : "text-[var(--color-text-muted)]"}">${escapeHtml(verdict)} · ${row.points_awarded} ${row.points_awarded === 1 ? "point" : "points"}</span>
            </div>
            <p class="font-semibold mb-2">${escapeHtml(row.question_text)}</p>
            <p class="text-sm">Your answer: ${answer}</p>
            <p class="text-sm text-[var(--color-text-muted)]">${row.correct_answer ? `Correct answer: ${escapeHtml(row.correct_answer)}` : "Correct answer is no longer available."}</p>
        </li>`;
}

async function loadDetail() {
    listView.classList.add("hidden");
    detailView.classList.remove("hidden");
    document.getElementById("history-back").href = `history.html?page=${pageNumber}`;
    document.getElementById("detail-error").classList.add("hidden");
    const title = document.getElementById("detail-title");
    title.textContent = "Loading...";
    try {
        const data = await api.getHistoryDetail(attemptId);
        title.textContent = data.quiz_title;
        document.title = `${data.quiz_title} | History | Team 6 Trivia`;
        document.getElementById("detail-meta").textContent = `Finished ${formatWhen(data.completed_at)}`;
        document.getElementById("detail-score").textContent = `Final score: ${scoreText(data)}`;
        const note = document.getElementById("detail-note");
        note.classList.toggle("hidden", data.quiz_available);
        if (!data.quiz_available) note.textContent = "This quiz has since been deleted. Your saved answers are shown as they were when you played.";
        document.getElementById("detail-rows").innerHTML = data.responses.map(renderRow).join("");
        const again = document.getElementById("detail-play-again");
        const againMsg = document.getElementById("detail-play-msg");
        delete again.dataset.busy;
        againMsg.classList.add("hidden");
        again.disabled = !data.playable;
        again.textContent = data.playable ? "Play again" : "Unavailable";
        again.classList.remove("hidden");
        if (!data.playable) {
            againMsg.textContent = UNAVAILABLE_LABEL[data.unavailable_reason] ? `${UNAVAILABLE_LABEL[data.unavailable_reason]}, so it can't be played again.` : "This quiz can't be played again.";
            againMsg.className = "mt-3 text-sm text-[var(--color-text-muted)]";
        }
        title.focus();
    } catch (error) {
        title.textContent = "History";
        document.getElementById("detail-rows").replaceChildren();
        document.getElementById("detail-play-again").classList.add("hidden");
        document.getElementById("detail-play-msg").classList.add("hidden");
        if (error.status === 401 || error.status === 403) {
            document.getElementById("detail-meta").innerHTML = '<a href="login.html" class="text-[var(--color-accent)] underline">Sign in</a> to see this result.';
        } else if (error.status === 404) {
            document.getElementById("detail-meta").textContent = "That result was not found.";
        } else {
            showError(document.getElementById("detail-error"), document.getElementById("detail-error-text"), "Couldn't load this result. Please try again.");
        }
    }
}

document.getElementById("detail-play-again").addEventListener("click", (event) =>
    playAgain(event.currentTarget, attemptId, document.getElementById("detail-play-msg")));
document.getElementById("history-retry").addEventListener("click", loadList);
document.getElementById("detail-retry").addEventListener("click", loadDetail);

if (attemptId) loadDetail();
else loadList();
