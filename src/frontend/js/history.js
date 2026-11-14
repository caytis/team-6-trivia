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

function renderItem(item, page) {
    const href = `history.html?attempt=${encodeURIComponent(item.id)}&page=${page}`;
    return `
        <li>
            <a href="${href}"
               class="flex flex-wrap justify-between gap-2 bg-[var(--color-surface)] border border-[var(--color-border)] hover:border-[var(--color-primary)] rounded-2xl px-5 py-4 transition">
                <span>
                    <span class="block font-semibold">${escapeHtml(item.quiz_title)}${item.quiz_available ? "" : ' <span class="text-xs text-[var(--color-text-muted)]">(quiz deleted)</span>'}</span>
                    <span class="block text-sm text-[var(--color-text-muted)]">${escapeHtml(formatWhen(item.completed_at))}</span>
                </span>
                <span class="font-semibold text-[var(--color-accent)]">${escapeHtml(scoreText(item))}</span>
            </a>
        </li>`;
}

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
        title.focus();
    } catch (error) {
        title.textContent = "History";
        document.getElementById("detail-rows").replaceChildren();
        if (error.status === 401 || error.status === 403) {
            document.getElementById("detail-meta").innerHTML = '<a href="login.html" class="text-[var(--color-accent)] underline">Sign in</a> to see this result.';
        } else if (error.status === 404) {
            document.getElementById("detail-meta").textContent = "That result was not found.";
        } else {
            showError(document.getElementById("detail-error"), document.getElementById("detail-error-text"), "Couldn't load this result. Please try again.");
        }
    }
}

document.getElementById("history-retry").addEventListener("click", loadList);
document.getElementById("detail-retry").addEventListener("click", loadDetail);

if (attemptId) loadDetail();
else loadList();
