// Quiz page (quiz.html?id=<quizId>): intro -> one question at a time -> results.
const views = {
    loading: document.getElementById("loading-view"),
    error: document.getElementById("error-view"),
    intro: document.getElementById("intro-view"),
    question: document.getElementById("question-view"),
    results: document.getElementById("results-view"),
};

const els = {
    errorMessage: document.getElementById("error-message"),
    category: document.getElementById("quiz-category"),
    title: document.getElementById("quiz-title"),
    description: document.getElementById("quiz-description"),
    stats: document.getElementById("quiz-stats"),
    startBtn: document.getElementById("start-btn"),
    progressLabel: document.getElementById("progress-label"),
    progressPercent: document.getElementById("progress-percent"),
    progressBar: document.getElementById("progress-bar"),
    questionMeta: document.getElementById("question-meta"),
    questionText: document.getElementById("question-text"),
    questionMedia: document.getElementById("question-media"),
    answerForm: document.getElementById("answer-form"),
    options: document.getElementById("options"),
    feedback: document.getElementById("feedback"),
    submitBtn: document.getElementById("submit-btn"),
    nextBtn: document.getElementById("next-btn"),
    resultsScore: document.getElementById("results-score"),
    resultsSummary: document.getElementById("results-summary"),
    resultsMessage: document.getElementById("results-message"),
    playAgainBtn: document.getElementById("play-again-btn"),
    resultsReview: document.getElementById("results-review"),
    reviewTally: document.getElementById("review-tally"),
    timer: document.getElementById("timer"),
    timerText: document.getElementById("timer-text"),
    resultsTime: document.getElementById("results-time"),
    resultsAverage: document.getElementById("results-average"),
    resultsAverageLine: document.getElementById("results-average-line"),
    resultsAverageCompare: document.getElementById("results-average-compare"),
};

const game = {
    quiz: null,
    questions: [],
    index: 0,
    score: 0,
    correctCount: 0,
    // One entry per question, shown on the results screen:
    // { question, yourAnswer, correctAnswer, correct, pointsAwarded, unanswered }
    history: [],
    // Bumped on every (re)start so answer checks from an earlier attempt are ignored.
    attempt: 0,
    attemptId: null,
    finished: false,
    // Timer (only for quizzes with time_limit_seconds)
    startedAt: 0,
    deadline: null,
    timerId: null,
    timedOut: false,
};

const TIMER_TICK_MS = 250;
const TIMER_BASE_CLASSES =
    "inline-flex items-center gap-2 px-3 py-1 rounded-full border text-sm font-semibold tabular-nums transition";
const TIMER_STATE_CLASSES = {
    normal: "border-[var(--color-border)] text-[var(--color-text)]",
    low: "border-[var(--color-error)] text-[var(--color-error)] bg-[var(--color-error-soft)] animate-pulse",
};

const OPTION_BASE_CLASSES =
    "flex items-center gap-3 p-4 border rounded-xl transition";
const OPTION_STATE_CLASSES = {
    idle: "border-[var(--color-border)] cursor-pointer hover:bg-[var(--color-surface-hover)] has-[:checked]:border-[var(--color-primary)] has-[:checked]:bg-[var(--color-surface-hover)]",
    correct: "border-[var(--color-success)] bg-[var(--color-success-soft)]",
    wrong: "border-[var(--color-error)] bg-[var(--color-error-soft)]",
    locked: "border-[var(--color-border)] opacity-60",
};

// Fill in the blank: matches FillInTheBlankQuestion.BLANK_PATTERN on the backend.
const BLANK_PATTERN = /_{3,}/;
const BLANK_PREVIEW_CLASSES =
    "inline-block min-w-[6rem] mx-1 px-2 border-b-2 border-[var(--color-primary)] text-[var(--color-accent)] text-center";
const BLANK_INPUT_BASE_CLASSES =
    "w-full bg-[var(--color-background)] border rounded-xl px-4 py-4 text-lg placeholder:text-[var(--color-text-muted)] focus:outline-none transition";
const BLANK_INPUT_STATE_CLASSES = {
    idle: "border-[var(--color-border)] focus:border-[var(--color-primary)]",
    correct: "border-[var(--color-success)] bg-[var(--color-success-soft)]",
    wrong: "border-[var(--color-error)] bg-[var(--color-error-soft)]",
};

function showView(name) {
    Object.entries(views).forEach(([key, el]) => el.classList.toggle("hidden", key !== name));
}

function showError(message) {
    els.errorMessage.textContent = message;
    showView("error");
}

function maximumScore() {
    // New saved attempts use their snapshotted question point values.
    return game.questions.reduce((total, question) => total + question.points, 0);
}

function formatDifficulty(difficulty) {
    return difficulty ? difficulty.charAt(0) + difficulty.slice(1).toLowerCase() : "";
}

// ---------- Intro ----------

function renderIntro() {
    const { quiz, questions } = game;
    document.title = `${quiz.title} | Team 6 Trivia`;

    els.category.textContent = quiz.category_name;
    els.title.textContent = quiz.title;
    els.description.textContent = quiz.description || "No description yet.";
    els.stats.textContent = [
        pluralize(questions.length, "question"),
        `${pluralize(maximumScore(), "point")} possible`,
        quiz.time_limit_seconds
            ? `⏱ ${formatTimeLimit(quiz.time_limit_seconds)} time limit (the quiz ends when time runs out)`
            : "No time limit",
    ].join(" · ");

    if (questions.length === 0) {
        els.startBtn.disabled = true;
        els.startBtn.textContent = "This quiz has no questions yet";
    }

    showView("intro");
}

// ---------- Questions ----------

async function startQuiz() {
    game.index = 0;
    game.score = 0;
    game.correctCount = 0;
    game.history = [];
    game.attempt += 1;
    const localAttempt = game.attempt;
    game.attemptId = null;
    game.finished = false;
    els.startBtn.disabled = true;
    try {
        const savedAttempt = await api.createAttempt(game.quiz.id, "Guest", game.quiz.share_token || game.shareToken);
        if (localAttempt !== game.attempt) return;
        game.attemptId = savedAttempt.id;
        const url = new URL(location.href);
        url.searchParams.set("attempt", savedAttempt.id);
        history.replaceState(null, "", url);
        game.serverDeadline = savedAttempt.attempt_deadline;
        const review = await api.getAttemptResult(savedAttempt.id);
        if (review.questions.length) game.questions = review.questions;
        startTimer();
        renderQuestion();
        showView("question");
    } catch (error) {
        console.error(error);
        if (localAttempt === game.attempt) {
            showError("Couldn't start this quiz attempt. Please go back and try again.");
        }
    } finally {
        els.startBtn.disabled = false;
    }
}

// ---------- Timer (whole quiz) ----------

function startTimer() {
    stopTimer();
    game.startedAt = game.serverDeadline ? Date.parse(game.serverDeadline) - game.quiz.time_limit_seconds * 1000 : Date.now();
    game.timedOut = false;

    const limit = game.quiz.time_limit_seconds;
    if (!limit) {
        game.deadline = null;
        els.timer.classList.add("hidden");
        return;
    }

    // Track a deadline (not a countdown of ticks) so the timer stays accurate
    // even if the browser throttles intervals in a background tab.
    game.deadline = game.serverDeadline ? Date.parse(game.serverDeadline) : game.startedAt + limit * 1000;
    els.timer.classList.remove("hidden");
    tickTimer();
    game.timerId = setInterval(tickTimer, TIMER_TICK_MS);
}

function stopTimer() {
    clearInterval(game.timerId);
    game.timerId = null;
}

function tickTimer() {
    const remaining = (game.deadline - Date.now()) / 1000;
    const limit = game.quiz.time_limit_seconds;
    // Warn for the last 25% of the time, capped at 30 seconds.
    const isLow = remaining <= Math.min(30, limit * 0.25);

    els.timerText.textContent = formatClock(remaining);
    els.timer.className = `${TIMER_BASE_CLASSES} ${TIMER_STATE_CLASSES[isLow ? "low" : "normal"]}`;

    if (remaining <= 0) {
        game.timedOut = true;
        finishQuiz();
    }
}

function renderQuestion() {
    const question = game.questions[game.index];
    const number = game.index + 1;
    const total = game.questions.length;
    const percent = Math.round((number / total) * 100);

    els.progressLabel.textContent = `Question ${number} of ${total}`;
    els.progressPercent.textContent = `${percent}%`;
    els.progressBar.style.width = `${percent}%`;

    els.questionMeta.textContent = `${formatDifficulty(question.difficulty)} · ${pluralize(question.points, "point")}`;

    if (isFillInTheBlank(question)) {
        // Show the blank inline; it mirrors whatever the player types below.
        const [before, ...after] = question.text.split(BLANK_PATTERN);
        els.questionText.innerHTML = `${escapeHtml(before)}<span id="blank-preview" class="${BLANK_PREVIEW_CLASSES}">&nbsp;</span>${escapeHtml(after.join("___"))}`;
    } else {
        els.questionText.textContent = question.text;
    }

    if (question.media_url) {
        els.questionMedia.src = question.media_url;
        els.questionMedia.classList.remove("hidden");
    } else {
        els.questionMedia.removeAttribute("src");
        els.questionMedia.classList.add("hidden");
    }

    els.options.innerHTML = isFillInTheBlank(question)
        ? `<input id="blank-answer" type="text" autocomplete="off" maxlength="255" placeholder="Type your answer..."
                  aria-label="Your answer" class="${BLANK_INPUT_BASE_CLASSES} ${BLANK_INPUT_STATE_CLASSES.idle}">`
        : question.options
        .map(
            (option) => `
                <label data-option-id="${escapeHtml(option.id)}" class="${OPTION_BASE_CLASSES} ${OPTION_STATE_CLASSES.idle}">
                    <input type="radio" name="answer" value="${escapeHtml(option.id)}" class="h-4 w-4 accent-[var(--color-primary)]">
                    <span>${escapeHtml(option.text)}</span>
                </label>
            `
        )
        .join("");

    els.feedback.className = "hidden";
    els.feedback.textContent = "";
    els.submitBtn.disabled = true;
    els.submitBtn.textContent = "Submit Answer";
    els.submitBtn.classList.remove("hidden");
    els.nextBtn.classList.add("hidden");
    els.nextBtn.textContent = number === total ? "See Results" : "Next Question";

    document.getElementById("blank-answer")?.focus();
}

function isFillInTheBlank(question) {
    return question.question_type === "FILL_IN_THE_BLANK";
}

// The player's current answer: typed text for fill in the blank, else the chosen option id.
function currentAnswer() {
    const blank = document.getElementById("blank-answer");
    if (blank) return blank.value.trim();
    return els.answerForm.querySelector('input[name="answer"]:checked')?.value ?? "";
}

function handleAnswerInput() {
    els.submitBtn.disabled = currentAnswer() === "";

    const preview = document.getElementById("blank-preview");
    if (preview) preview.textContent = currentAnswer() || " ";
}

function setOptionState(label, stateName) {
    label.className = `${OPTION_BASE_CLASSES} ${OPTION_STATE_CLASSES[stateName]}`;
}

function showFeedback(result, selectedId) {
    const blank = document.getElementById("blank-answer");
    if (blank) {
        const stateName = result.correct ? "correct" : "wrong";
        blank.className = `${BLANK_INPUT_BASE_CLASSES} ${BLANK_INPUT_STATE_CLASSES[stateName]}`;
        document.getElementById("blank-preview").className =
            `${BLANK_PREVIEW_CLASSES} ${result.correct ? "!border-[var(--color-success)] !text-[var(--color-success)]" : "!border-[var(--color-error)] !text-[var(--color-error)]"}`;
    }

    els.options.querySelectorAll("label").forEach((label) => {
        const optionId = label.dataset.optionId;
        if (result.correct_answer && optionId === String(result.correct_answer.id)) {
            setOptionState(label, "correct");
        } else if (optionId === selectedId) {
            setOptionState(label, "wrong");
        } else {
            setOptionState(label, "locked");
        }
    });

    if (result.correct) {
        els.feedback.className = "mt-6 p-4 rounded-xl border border-[var(--color-success)] text-[var(--color-success)]";
        els.feedback.textContent = `Correct! +${pluralize(result.points_awarded, "point")}`;
    } else {
        const answerText = result.correct_answer ? ` The correct answer was "${result.correct_answer.text}".` : "";
        els.feedback.className = "mt-6 p-4 rounded-xl border border-[var(--color-error)] text-[var(--color-error)]";
        els.feedback.textContent = `Incorrect.${answerText}`;
    }
}

async function submitAnswer(event) {
    event.preventDefault();

    const answer = currentAnswer();
    if (!answer || !els.nextBtn.classList.contains("hidden")) return;

    const question = game.questions[game.index];
    const attempt = game.attempt;
    els.submitBtn.disabled = true;
    els.submitBtn.textContent = "Checking...";
    els.options.querySelectorAll("input").forEach((input) => (input.disabled = true));

    try {
        const result = await api.submitAnswer(game.attemptId, question.id, answer);
        // Time ran out (or the player restarted) while this answer was being checked.
        if (game.finished || attempt !== game.attempt) return;
        game.score += result.points_awarded;
        if (result.correct) {
            game.correctCount += 1;
        }
        game.history.push({
            question,
            // Show option text (not ids) for multiple choice / true-false.
            yourAnswer: question.options.find((option) => String(option.id) === answer)?.text ?? answer,
            correctAnswer: result.correct_answer?.text ?? null,
            correct: result.correct,
            pointsAwarded: result.points_awarded,
        });
        showFeedback(result, answer);
        els.submitBtn.classList.add("hidden");
        els.nextBtn.classList.remove("hidden");
        els.nextBtn.focus();
    } catch (error) {
        console.error(error);
        if (game.finished || attempt !== game.attempt) return;
        els.options.querySelectorAll("input").forEach((input) => (input.disabled = false));
        els.submitBtn.disabled = false;
        els.submitBtn.textContent = "Submit Answer";
        els.feedback.className = "mt-6 p-4 rounded-xl border border-[var(--color-error)] text-[var(--color-error)]";
        els.feedback.textContent = "Couldn't check your answer. Please try again.";
    }
}

function nextQuestion() {
    game.index += 1;
    if (game.index < game.questions.length) {
        renderQuestion();
    } else {
        finishQuiz();
    }
}

// Ends the quiz (last question done, or time ran out) and shows the results.
function finishQuiz() {
    if (game.finished) return;
    game.finished = true;
    stopTimer();

    // Anything not answered before time ran out counts as wrong.
    game.questions.slice(game.history.length).forEach((question) => {
        game.history.push({
            question,
            yourAnswer: null,
            correctAnswer: null,
            correct: false,
            pointsAwarded: 0,
            unanswered: true,
        });
    });

    renderResults();
    renderAverage(null);
    saveResult();
}

const saveStatus = document.createElement("p");
saveStatus.setAttribute("role", "status");
const saveRetry = document.createElement("button");
saveRetry.textContent = "Retry saving result";
saveRetry.className = "btn-primary";
saveRetry.hidden = true;
els.resultsAverage.before(saveStatus, saveRetry);
saveRetry.addEventListener("click", saveResult);

async function saveResult() {
    const id = game.attemptId;
    saveRetry.hidden = true;
    saveStatus.textContent = "Saving result…";
    try {
        const saved = await api.completeAttempt(id);
        const result = await api.getAttemptResult(id);
        if (id !== game.attemptId) return;
        applySavedReview(result);
        renderResults();
        renderAverage(saved);
        saveStatus.textContent = "Result saved. You can reopen this result from this page.";
    } catch (error) {
        if (id !== game.attemptId) return;
        saveStatus.textContent = "Couldn't confirm your result was saved. Retry saving with the same attempt.";
        saveRetry.hidden = false;
        renderAverage({ error: true });
    }
}

function applySavedReview(result) {
    game.score = result.score;
    game.correctCount = result.responses.filter(row => row.is_correct).length;
    game.history = result.responses.sort((a, b) => a.question_position - b.question_position).map(row => ({
        question: game.questions.find(q => q.id === row.question_id),
        yourAnswer: row.answer_text, correctAnswer: row.correct_answer?.text,
        correct: row.is_correct, pointsAwarded: row.points_awarded,
        unanswered: row.status !== "SUBMITTED",
    }));
}

async function restoreAttempt(id) {
    const saved = await api.getAttempt(id);
    const result = await api.getAttemptResult(id);
    if (saved.quiz !== game.quiz.id) throw new Error("Attempt belongs to another quiz");
    game.attemptId = saved.id;
    if (result.questions.length) game.questions = result.questions;
    game.serverDeadline = saved.attempt_deadline;
    game.startedAt = Date.parse(saved.started_at);
    applySavedReview(result);
    game.index = saved.current_position;
    if (saved.is_complete) {
        game.finished = true;
        renderResults();
        saveStatus.textContent = "Saved result loaded.";
    } else if (game.index >= game.questions.length || (saved.attempt_deadline && Date.now() >= Date.parse(saved.attempt_deadline))) {
        finishQuiz();
    } else {
        startTimer();
        renderQuestion();
        showView("question");
    }
}

// "How do I compare?": the average final score of everyone who completed this quiz, including this attempt.
function renderAverage(saved) {
    const line = els.resultsAverageLine;
    const compare = els.resultsAverageCompare;
    if (!saved) {
        line.textContent = "Comparing with other players...";
        compare.textContent = "";
        return;
    }
    const stats = saved.quiz_stats;
    if (saved.error || !stats || stats.average_score === null) {
        line.textContent = "The average score isn't available right now.";
        compare.textContent = "";
        return;
    }
    const players = stats.completed_attempts;
    if (players === 1) {
        line.textContent = `Average score: ${stats.average_score.toFixed(1)} (you're the first to finish this quiz)`;
        compare.textContent = "Your score sets the average for now.";
        return;
    }
    line.textContent = `Average score: ${stats.average_score.toFixed(1)} across ${players} completed attempts`;
    const diff = Math.round((saved.score - stats.average_score) * 10) / 10;
    compare.textContent = diff === 0
        ? "You scored exactly the average."
        : `You scored ${Math.abs(diff).toFixed(1)} ${diff > 0 ? "above" : "below"} the average.`;
}

// ---------- Results ----------

function renderResults() {
    const possible = maximumScore();
    const total = game.questions.length;
    const percent = total ? Math.round((game.correctCount / total) * 100) : 0;

    els.resultsScore.textContent = `${game.score} / ${possible}`;
    els.resultsSummary.textContent = `You answered ${game.correctCount} of ${total} correctly (${percent}%).`;
    renderResultsTime();
    renderReview();

    if (game.timedOut) {
        els.resultsMessage.textContent = "Time's up! ⏰";
    } else if (percent === 100) {
        els.resultsMessage.textContent = "Perfect score! 🏆";
    } else if (percent >= 70) {
        els.resultsMessage.textContent = "Great job! 🎉";
    } else if (percent >= 40) {
        els.resultsMessage.textContent = "Not bad, keep practicing! 🧠";
    } else {
        els.resultsMessage.textContent = "Better luck next time! 💪";
    }

    showView("results");
}

function renderResultsTime() {
    const limit = game.quiz.time_limit_seconds;
    if (!limit) {
        els.resultsTime.classList.add("hidden");
        return;
    }

    const used = Math.min(limit, (Date.now() - game.startedAt) / 1000);
    const unanswered = game.history.filter((entry) => entry.unanswered).length;
    els.resultsTime.textContent = game.timedOut
        ? `You ran out of time with ${pluralize(unanswered, "question")} left.`
        : `Finished in ${formatClock(used)} of ${formatClock(limit)}.`;
    els.resultsTime.classList.remove("hidden");
}

function renderReview() {
    const unansweredCount = game.history.filter((entry) => entry.unanswered).length;
    const wrongCount = game.history.length - game.correctCount - unansweredCount;
    els.reviewTally.textContent = [
        `${game.correctCount} right`,
        `${wrongCount} wrong`,
        unansweredCount && `${unansweredCount} unanswered`,
    ].filter(Boolean).join(" · ");

    els.resultsReview.innerHTML = game.history
        .map((entry, index) => {
            const { question, correct } = entry;
            const color = correct
                ? "var(--color-success)"
                : entry.unanswered
                  ? "var(--color-text-muted)"
                  : "var(--color-error)";
            const background = correct
                ? "var(--color-success-soft)"
                : entry.unanswered
                  ? "transparent"
                  : "var(--color-error-soft)";
            // Fill in the blank: show the sentence with the blank drawn as a line.
            const questionHtml = isFillInTheBlank(question)
                ? escapeHtml(question.text).replace(BLANK_PATTERN, '<span class="inline-block w-16 border-b-2 border-[var(--color-text-muted)] mx-1"></span>')
                : escapeHtml(question.text);

            return `
                <li class="p-4 md:p-5 rounded-xl border border-[${color}] ${entry.unanswered ? "border-dashed" : ""} bg-[${background}]">
                    <div class="flex justify-between items-start gap-4 mb-3">
                        <p class="font-semibold">
                            <span class="text-[var(--color-text-muted)] mr-1">${index + 1}.</span>${questionHtml}
                        </p>
                        <span class="shrink-0 text-sm font-bold text-[${color}]">
                            ${correct ? `✓ +${entry.pointsAwarded}` : entry.unanswered ? "– 0" : `✕ ${entry.pointsAwarded}`} pts
                        </span>
                    </div>
                    <dl class="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
                        <dt class="text-[var(--color-text-muted)]">Your answer</dt>
                        <dd class="font-medium text-[${color}]">${entry.unanswered ? "Not answered (time ran out)" : escapeHtml(entry.yourAnswer)}</dd>
                        ${
                            correct || !entry.correctAnswer
                                ? ""
                                : `<dt class="text-[var(--color-text-muted)]">Correct answer</dt>
                                   <dd class="font-medium text-[var(--color-success)]">${escapeHtml(entry.correctAnswer)}</dd>`
                        }
                    </dl>
                </li>
            `;
        })
        .join("");
}

// ---------- Setup ----------

// ---------- Sharing ----------

const share = {
    panel: document.getElementById("share-panel"),
    banner: document.getElementById("publish-banner"),
    link: document.getElementById("share-link"),
    copyBtn: document.getElementById("copy-link-btn"),
    status: document.getElementById("share-status"),
    ownerControls: document.getElementById("owner-controls"),
    visibility: document.getElementById("visibility-select"),
    resetBtn: document.getElementById("reset-link-btn"),
};

function renderSharePanel() {
    const quiz = game.quiz;
    // The owner's token comes with the quiz; anyone else on an unlisted quiz arrived with it in the URL.
    const token = quiz.share_token || game.shareToken;
    if (quiz.visibility === "UNLISTED" && !token) {
        share.panel.classList.add("hidden");
        return;
    }
    share.link.value = quizShareUrl(quiz, token);
    share.ownerControls.classList.toggle("hidden", !quiz.is_owner);
    share.visibility.value = quiz.visibility;
    share.resetBtn.classList.toggle("hidden", quiz.visibility !== "UNLISTED");
    share.resetBtn.nextElementSibling.classList.toggle("hidden", quiz.visibility !== "UNLISTED");
    share.panel.classList.remove("hidden");
}

function updateQuiz(quiz, message) {
    game.quiz = { ...game.quiz, ...quiz };
    if (game.shareToken && quiz.share_token) {
        game.shareToken = quiz.share_token;
        const url = new URL(window.location.href);
        url.searchParams.set("share", quiz.share_token);
        window.history.replaceState(null, "", url);
    }
    renderSharePanel();
    share.status.textContent = message;
}

share.copyBtn.addEventListener("click", async () => {
    const copied = await copyText(share.link.value, share.link);
    share.status.textContent = copied ? "Link copied." : "Press Ctrl+C to copy the selected link.";
});

share.visibility.addEventListener("change", async () => {
    const wanted = share.visibility.value;
    share.visibility.disabled = true;
    try {
        const quiz = await api.updateSharing(game.quiz.id, wanted);
        updateQuiz(quiz, wanted === "UNLISTED"
            ? "Unlisted: removed from Browse. Only people with the link can play."
            : "Public: listed in Browse for everyone.");
    } catch (error) {
        console.error(error);
        share.visibility.value = game.quiz.visibility;
        share.status.textContent = "Couldn't change who can see this quiz. Please try again.";
    } finally {
        share.visibility.disabled = false;
    }
});

share.resetBtn.addEventListener("click", async () => {
    share.resetBtn.disabled = true;
    try {
        updateQuiz(await api.resetShareLink(game.quiz.id), "New link created. The old link no longer works.");
    } catch (error) {
        console.error(error);
        share.status.textContent = "Couldn't reset the link. Please try again.";
    } finally {
        share.resetBtn.disabled = false;
    }
});

// ---------- Setup ----------

async function init() {
    const params = new URLSearchParams(window.location.search);
    const quizId = params.get("id");
    game.shareToken = params.get("share") || "";
    if (!quizId && !game.shareToken) {
        showError("No quiz was selected.");
        return;
    }

    try {
        const stored = params.get("attempt") ? await api.getAttemptResult(params.get("attempt")) : null;
        const data = stored ? {quiz: stored.quiz_details, questions: stored.questions} : game.shareToken ? await api.getSharedQuiz(game.shareToken) : await api.getQuizForPlay(quizId);
        game.quiz = data.quiz;
        document.getElementById("leaderboard-link").href = `/leaderboard.html?id=${data.quiz.id}`;
        game.questions = data.questions;
        renderIntro();
        renderSharePanel();
        if (params.get("attempt")) await restoreAttempt(params.get("attempt"));
        if (params.get("published")) {
            share.banner.textContent = game.quiz.visibility === "UNLISTED"
                ? "Quiz published as unlisted. Share the link below; it is the only way to open it."
                : "Quiz published. It is listed in Browse, and you can share the link below.";
            share.banner.classList.remove("hidden");
        }
    } catch (error) {
        console.error(error);
        showError(error.status === 404
            ? (game.shareToken ? "This share link doesn't work. It may have been reset by the quiz owner."
                               : "That quiz doesn't exist, or it is only available through its share link.")
            : "Couldn't load this quiz. Is the backend running?");
    }
}

els.startBtn.addEventListener("click", startQuiz);
els.playAgainBtn.addEventListener("click", startQuiz);
els.answerForm.addEventListener("submit", submitAnswer);
els.answerForm.addEventListener("input", handleAnswerInput);
els.answerForm.addEventListener("change", handleAnswerInput);
els.nextBtn.addEventListener("click", nextQuestion);

init();
