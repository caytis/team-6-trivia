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
};

const game = {
    quiz: null,
    questions: [],
    index: 0,
    score: 0,
    correctCount: 0,
    // One entry per answered question, shown on the results screen:
    // { question, yourAnswer, correctAnswer, correct, pointsAwarded }
    history: [],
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

function totalPoints() {
    return game.questions.reduce((sum, question) => sum + question.points, 0);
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
    els.stats.textContent = `${pluralize(questions.length, "question")} · ${pluralize(totalPoints(), "point")} possible`;

    if (questions.length === 0) {
        els.startBtn.disabled = true;
        els.startBtn.textContent = "This quiz has no questions yet";
    }

    showView("intro");
}

// ---------- Questions ----------

function startQuiz() {
    game.index = 0;
    game.score = 0;
    game.correctCount = 0;
    game.history = [];
    renderQuestion();
    showView("question");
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
    els.submitBtn.disabled = true;
    els.submitBtn.textContent = "Checking...";
    els.options.querySelectorAll("input").forEach((input) => (input.disabled = true));

    try {
        const result = await api.checkAnswer(question.id, answer);
        if (result.correct) {
            game.score += result.points_awarded;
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
        renderResults();
    }
}

// ---------- Results ----------

function renderResults() {
    const possible = totalPoints();
    const total = game.questions.length;
    const percent = total ? Math.round((game.correctCount / total) * 100) : 0;

    els.resultsScore.textContent = `${game.score} / ${possible}`;
    els.resultsSummary.textContent = `You answered ${game.correctCount} of ${total} correctly (${percent}%).`;
    renderReview();

    if (percent === 100) {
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

function renderReview() {
    const wrongCount = game.history.length - game.correctCount;
    els.reviewTally.textContent = `${game.correctCount} right · ${wrongCount} wrong`;

    els.resultsReview.innerHTML = game.history
        .map((entry, index) => {
            const { question, correct } = entry;
            const color = correct ? "var(--color-success)" : "var(--color-error)";
            // Fill in the blank: show the sentence with the blank drawn as a line.
            const questionHtml = isFillInTheBlank(question)
                ? escapeHtml(question.text).replace(BLANK_PATTERN, '<span class="inline-block w-16 border-b-2 border-[var(--color-text-muted)] mx-1"></span>')
                : escapeHtml(question.text);

            return `
                <li class="p-4 md:p-5 rounded-xl border border-[${color}] bg-[var(${correct ? "--color-success-soft" : "--color-error-soft"})]">
                    <div class="flex justify-between items-start gap-4 mb-3">
                        <p class="font-semibold">
                            <span class="text-[var(--color-text-muted)] mr-1">${index + 1}.</span>${questionHtml}
                        </p>
                        <span class="shrink-0 text-sm font-bold text-[${color}]">
                            ${correct ? `✓ +${entry.pointsAwarded}` : "✕ 0"} pts
                        </span>
                    </div>
                    <dl class="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
                        <dt class="text-[var(--color-text-muted)]">Your answer</dt>
                        <dd class="font-medium text-[${color}]">${escapeHtml(entry.yourAnswer)}</dd>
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

async function init() {
    const quizId = new URLSearchParams(window.location.search).get("id");
    if (!quizId) {
        showError("No quiz was selected.");
        return;
    }

    try {
        const data = await api.getQuizForPlay(quizId);
        game.quiz = data.quiz;
        game.questions = data.questions;
        renderIntro();
    } catch (error) {
        console.error(error);
        showError(error.status === 404 ? "That quiz doesn't exist." : "Couldn't load this quiz. Is the backend running?");
    }
}

els.startBtn.addEventListener("click", startQuiz);
els.playAgainBtn.addEventListener("click", startQuiz);
els.answerForm.addEventListener("submit", submitAnswer);
els.answerForm.addEventListener("input", handleAnswerInput);
els.answerForm.addEventListener("change", handleAnswerInput);
els.nextBtn.addEventListener("click", nextQuestion);

init();
