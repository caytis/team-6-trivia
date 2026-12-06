// Leaderboard: each signed-in player's best finished score for one quiz (20 players per page).
const params = new URLSearchParams(window.location.search);
const quizId = params.get("id");
const shareToken = params.get("share") || "";
const requestedVersion = params.get("version") || "";
const pageNumber = Math.max(1, parseInt(params.get("page"), 10) || 1);

const el = (id) => document.getElementById(id);
const sections = ["lb-unavailable", "lb-error", "lb-empty", "lb-content"];

function show(which) {
    el("lb-status").classList.toggle("hidden", which !== "loading");
    sections.forEach((id) => el(id).classList.toggle("hidden", id !== which));
}

// Links back to the quiz (and its play button), keeping the share token for unlisted quizzes.
function quizPageUrl() {
    const page = new URL("quiz.html", window.location.href);
    if (shareToken) page.searchParams.set("share", shareToken);
    else page.searchParams.set("id", quizId);
    return page.href;
}

function pageUrl(page) {
    const url = new URL(window.location.href);
    url.searchParams.set("page", page);
    return url.href;
}

// Names are set with textContent, so a name containing markup is shown as plain text.
function renderRow(row) {
    const tr = document.createElement("tr");
    tr.className = row.is_you
        ? "border-b border-[var(--color-border)] last:border-0 bg-[var(--color-surface-hover)] font-bold"
        : "border-b border-[var(--color-border)] last:border-0";
    if (row.is_you) tr.setAttribute("aria-current", "true");
    const rank = document.createElement("td");
    rank.className = "px-5 py-3";
    rank.textContent = row.rank;
    const name = document.createElement("td");
    name.className = "px-5 py-3";
    name.textContent = row.display_name;
    if (row.is_you) {
        const badge = document.createElement("span");
        badge.className = "ml-2 text-xs font-semibold uppercase tracking-wide text-[var(--color-accent)]";
        badge.textContent = "(you)";
        name.append(badge);
    }
    const score = document.createElement("td");
    score.className = "px-5 py-3 text-right tabular-nums";
    score.textContent = `${row.score} / ${row.possible}`;
    tr.append(rank, name, score);
    return tr;
}

function render(data) {
    el("lb-quiz").textContent = data.quiz.title;
    document.title = `${data.quiz.title} leaderboard | Team 6 Trivia`;
    if (data.count === 0) {
        show("lb-empty");
        return;
    }
    el("lb-rows").replaceChildren(...data.results.map(renderRow));
    const note = el("lb-version-note");
    note.classList.toggle("hidden", data.is_current_version);
    if (!data.is_current_version) {
        note.textContent = "This is the leaderboard for an older version of the quiz. Its questions have changed since, so these scores can't be compared with the current version.";
    }
    const you = el("lb-you");
    const shown = data.results.some((row) => row.is_you);
    you.classList.toggle("hidden", !data.you || shown);
    if (data.you && !shown) you.textContent = `Your best: rank ${data.you.rank}, ${data.you.score} / ${data.you.possible}.`;
    el("lb-page-label").textContent = `Page ${data.page} of ${data.total_pages}`;
    el("lb-prev").disabled = data.previous_page === null;
    el("lb-next").disabled = data.next_page === null;
    el("lb-prev").onclick = () => window.location.assign(pageUrl(data.previous_page));
    el("lb-next").onclick = () => window.location.assign(pageUrl(data.next_page));
    el("lb-pager").classList.toggle("hidden", data.total_pages <= 1);
    show("lb-content");
}

async function load() {
    el("lb-back").href = quizId ? quizPageUrl() : "browse.html";
    el("lb-play").href = el("lb-play-empty").href = quizId ? quizPageUrl() : "browse.html";
    if (!quizId) {
        show("lb-unavailable");
        return;
    }
    show("loading");
    try {
        render(await api.getLeaderboard(quizId, { page: pageNumber, shareToken, version: requestedVersion }));
    } catch (error) {
        if (error.status === 404 && pageNumber > 1) {
            window.location.assign(pageUrl(1));
        } else if (error.status === 404 || error.status === 400) {
            show("lb-unavailable");
        } else {
            show("lb-error");
            el("lb-retry").focus();
        }
    }
}

el("lb-retry").addEventListener("click", load);
load();
