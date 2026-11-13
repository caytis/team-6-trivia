// Create page: build a quiz and its questions, then POST it to /api/quizzes/build/.
const NEW_CATEGORY = "__new__";
const MIN_OPTIONS = 2;
const MAX_OPTIONS = 6;
const MAX_ACCEPTED_ANSWERS = 5;
// Matches FillInTheBlankQuestion.BLANK_PATTERN on the backend.
const BLANK = "___";
const BLANK_PATTERN = /_{3,}/g;

const TYPE_LABELS = {
    MULTIPLE_CHOICE: "Multiple Choice",
    TRUE_FALSE: "True / False",
    FILL_IN_THE_BLANK: "Fill in the Blank",
};
const TEXT_LABELS = {
    MULTIPLE_CHOICE: "Question",
    TRUE_FALSE: "Statement",
    FILL_IN_THE_BLANK: "Sentence",
};
const TEXT_PLACEHOLDERS = {
    MULTIPLE_CHOICE: "e.g. What is the capital of Australia?",
    TRUE_FALSE: "e.g. The Great Wall of China is visible from space.",
    FILL_IN_THE_BLANK: "e.g. The capital of France is ___.",
};

const els = {
    form: document.getElementById("create-form"),
    title: document.getElementById("title"),
    description: document.getElementById("description"),
    category: document.getElementById("category"),
    newCategoryFields: document.getElementById("new-category-fields"),
    newCategoryName: document.getElementById("new-category-name"),
    newCategoryDescription: document.getElementById("new-category-description"),
    timerEnabled: document.getElementById("timer-enabled"),
    timerFields: document.getElementById("timer-fields"),
    timerMinutes: document.getElementById("timer-minutes"),
    timerSeconds: document.getElementById("timer-seconds"),
    questions: document.getElementById("questions"),
    questionSummary: document.getElementById("question-summary"),
    errors: document.getElementById("form-errors"),
    publishBtn: document.getElementById("publish-btn"),
};

// The question list lives here; the DOM is re-rendered from it whenever its shape
// changes (add/remove question or option). Typing only updates state, so inputs keep focus.
let questions = [];
let nextKey = 1;

function newQuestion(type) {
    return {
        key: nextKey++,
        question_type: type,
        text: "",
        difficulty: "EASY",
        points: 10,
        media_url: "",
        options: type === "MULTIPLE_CHOICE" ? ["", "", "", ""] : [],
        correct_index: null,
        correct_answer: null,
        accepted_answers: [""],
    };
}

function countBlanks(text) {
    return (text.match(BLANK_PATTERN) || []).length;
}

// ---------- Rendering ----------

const INPUT_CLASSES =
    "w-full bg-[var(--color-background)] border border-[var(--color-border)] rounded-xl px-4 py-3 placeholder:text-[var(--color-text-muted)] focus:outline-none focus:border-[var(--color-primary)]";

function renderAcceptedAnswers(question, qIndex) {
    const canRemove = question.accepted_answers.length > 1;
    const rows = question.accepted_answers
        .map(
            (answer, aIndex) => `
                <div class="flex items-center gap-3 p-2 pl-4 border border-[var(--color-border)] rounded-xl">
                    <span class="shrink-0 text-[var(--color-success)]" aria-hidden="true">✓</span>
                    <input type="text" maxlength="255" value="${escapeHtml(answer)}"
                           placeholder="${aIndex === 0 ? "e.g. Paris" : "Another accepted answer"}"
                           data-q="${qIndex}" data-a="${aIndex}" data-field="accepted_answer"
                           class="flex-1 min-w-0 bg-transparent px-2 py-2 placeholder:text-[var(--color-text-muted)] focus:outline-none">
                    ${
                        canRemove
                            ? `<button type="button" data-action="remove-answer" data-q="${qIndex}" data-a="${aIndex}"
                                       class="shrink-0 px-3 py-2 text-[var(--color-text-muted)] hover:text-[var(--color-error)] transition" aria-label="Remove answer">✕</button>`
                            : ""
                    }
                </div>
            `
        )
        .join("");

    return `
        <p class="block text-sm font-medium mb-1">Accepted answers</p>
        <p class="text-xs text-[var(--color-text-muted)] mb-3">
            Any of these counts as correct. Capitalization and extra spaces are ignored.
        </p>
        <div class="space-y-3">${rows}</div>
        ${
            question.accepted_answers.length < MAX_ACCEPTED_ANSWERS
                ? `<button type="button" data-action="add-answer" data-q="${qIndex}"
                           class="mt-3 text-sm font-semibold text-[var(--color-accent)] hover:text-[var(--color-text)] transition">+ Add another accepted answer</button>`
                : ""
        }
    `;
}

function renderOptions(question, qIndex) {
    if (question.question_type === "FILL_IN_THE_BLANK") {
        return renderAcceptedAnswers(question, qIndex);
    }

    if (question.question_type === "TRUE_FALSE") {
        return `
            <p class="block text-sm font-medium mb-2">Correct answer</p>
            <div class="grid grid-cols-2 gap-3">
                ${[true, false]
                    .map(
                        (value) => `
                            <label class="flex items-center gap-3 p-4 border border-[var(--color-border)] rounded-xl cursor-pointer hover:bg-[var(--color-surface-hover)] transition has-[:checked]:border-[var(--color-success)] has-[:checked]:bg-[var(--color-success-soft)]">
                                <input type="radio" name="tf-${question.key}" value="${value}" data-q="${qIndex}" data-field="correct_answer"
                                       ${question.correct_answer === value ? "checked" : ""} class="h-4 w-4 accent-[var(--color-success)]">
                                <span>${value ? "True" : "False"}</span>
                            </label>
                        `
                    )
                    .join("")}
            </div>
        `;
    }

    const canRemove = question.options.length > MIN_OPTIONS;
    const rows = question.options
        .map(
            (option, oIndex) => `
                <div class="flex items-center gap-3 p-2 pl-4 border border-[var(--color-border)] rounded-xl has-[:checked]:border-[var(--color-success)] has-[:checked]:bg-[var(--color-success-soft)] transition">
                    <input type="radio" name="mc-${question.key}" value="${oIndex}" data-q="${qIndex}" data-field="correct_index"
                           ${question.correct_index === oIndex ? "checked" : ""} title="Mark as correct answer"
                           class="h-4 w-4 shrink-0 accent-[var(--color-success)] cursor-pointer">
                    <input type="text" maxlength="255" value="${escapeHtml(option)}" placeholder="Option ${oIndex + 1}"
                           data-q="${qIndex}" data-o="${oIndex}" data-field="option"
                           class="flex-1 min-w-0 bg-transparent px-2 py-2 placeholder:text-[var(--color-text-muted)] focus:outline-none">
                    ${
                        canRemove
                            ? `<button type="button" data-action="remove-option" data-q="${qIndex}" data-o="${oIndex}"
                                       class="shrink-0 px-3 py-2 text-[var(--color-text-muted)] hover:text-[var(--color-error)] transition" aria-label="Remove option">✕</button>`
                            : ""
                    }
                </div>
            `
        )
        .join("");

    return `
        <p class="block text-sm font-medium mb-2">
            Options <span class="text-[var(--color-text-muted)] font-normal">(select the correct one)</span>
        </p>
        <div class="space-y-3">${rows}</div>
        ${
            question.options.length < MAX_OPTIONS
                ? `<button type="button" data-action="add-option" data-q="${qIndex}"
                           class="mt-3 text-sm font-semibold text-[var(--color-accent)] hover:text-[var(--color-text)] transition">+ Add option</button>`
                : ""
        }
    `;
}

function renderQuestion(question, qIndex) {
    const typeLabel = TYPE_LABELS[question.question_type];
    const blankHelp =
        question.question_type === "FILL_IN_THE_BLANK"
            ? `
                <div class="flex flex-wrap justify-between items-center gap-2 mt-2">
                    <p class="text-xs text-[var(--color-text-muted)]">Type ${BLANK} (three underscores) where the blank goes.</p>
                    <button type="button" data-action="insert-blank" data-q="${qIndex}"
                            class="text-sm font-semibold text-[var(--color-accent)] hover:text-[var(--color-text)] transition">+ Insert blank</button>
                </div>
            `
            : "";

    return `
        <section class="bg-[var(--color-surface)] border border-[var(--color-border)] rounded-2xl p-6 md:p-8 space-y-5">
            <div class="flex justify-between items-center gap-3">
                <div class="flex items-center gap-3">
                    <h3 class="text-lg font-bold">Question ${qIndex + 1}</h3>
                    <span class="text-xs font-semibold uppercase tracking-widest text-[var(--color-accent)]">${typeLabel}</span>
                </div>
                <div class="flex items-center gap-1">
                    <button type="button" data-action="move-up" data-q="${qIndex}" ${qIndex === 0 ? "disabled" : ""}
                            class="px-2 py-1 text-[var(--color-text-muted)] hover:text-[var(--color-text)] disabled:opacity-30 transition" aria-label="Move up">↑</button>
                    <button type="button" data-action="move-down" data-q="${qIndex}" ${qIndex === questions.length - 1 ? "disabled" : ""}
                            class="px-2 py-1 text-[var(--color-text-muted)] hover:text-[var(--color-text)] disabled:opacity-30 transition" aria-label="Move down">↓</button>
                    <button type="button" data-action="remove-question" data-q="${qIndex}"
                            class="ml-2 text-sm text-[var(--color-text-muted)] hover:text-[var(--color-error)] transition">Remove</button>
                </div>
            </div>

            <div>
                <label class="block text-sm font-medium mb-2" for="q-text-${question.key}">
                    ${TEXT_LABELS[question.question_type]}
                </label>
                <textarea id="q-text-${question.key}" rows="2" data-q="${qIndex}" data-field="text"
                          placeholder="${TEXT_PLACEHOLDERS[question.question_type]}"
                          class="${INPUT_CLASSES}">${escapeHtml(question.text)}</textarea>
                ${blankHelp}
            </div>

            <div class="grid grid-cols-2 gap-4">
                <div>
                    <label class="block text-sm font-medium mb-2" for="q-difficulty-${question.key}">Difficulty</label>
                    <select id="q-difficulty-${question.key}" data-q="${qIndex}" data-field="difficulty" class="${INPUT_CLASSES}">
                        ${["EASY", "MEDIUM", "HARD"]
                            .map((level) => `<option value="${level}" ${question.difficulty === level ? "selected" : ""}>${level.charAt(0) + level.slice(1).toLowerCase()}</option>`)
                            .join("")}
                    </select>
                </div>
                <div>
                    <label class="block text-sm font-medium mb-2" for="q-points-${question.key}">Points</label>
                    <input id="q-points-${question.key}" type="number" min="1" step="1" value="${question.points}"
                           data-q="${qIndex}" data-field="points" class="${INPUT_CLASSES}">
                </div>
            </div>

            <div>${renderOptions(question, qIndex)}</div>

            <div>
                <label class="block text-sm font-medium mb-2" for="q-media-${question.key}">
                    Image URL <span class="text-[var(--color-text-muted)] font-normal">(optional)</span>
                </label>
                <input id="q-media-${question.key}" type="url" value="${escapeHtml(question.media_url)}" placeholder="https://..."
                       data-q="${qIndex}" data-field="media_url" class="${INPUT_CLASSES}">
            </div>
        </section>
    `;
}

function render() {
    if (questions.length === 0) {
        els.questions.innerHTML = `
            <p class="text-center py-10 border border-dashed border-[var(--color-border)] rounded-2xl text-[var(--color-text-muted)]">
                No questions yet. Add one below.
            </p>
        `;
    } else {
        els.questions.innerHTML = questions.map(renderQuestion).join("");
    }
    updateSummary();
}

function updateSummary() {
    const points = questions.reduce((sum, question) => sum + (Number(question.points) || 0), 0);
    els.questionSummary.textContent = questions.length
        ? `${pluralize(questions.length, "question")} · ${pluralize(points, "point")}`
        : "";
}

// ---------- Editing ----------

function addQuestion(type) {
    questions.push(newQuestion(type));
    render();
    document.getElementById(`q-text-${questions[questions.length - 1].key}`).focus();
}

function handleClick(event) {
    const addButton = event.target.closest("[data-add-question]");
    if (addButton) {
        addQuestion(addButton.dataset.addQuestion);
        return;
    }

    const button = event.target.closest("[data-action]");
    if (!button) return;

    const qIndex = Number(button.dataset.q);
    const question = questions[qIndex];

    switch (button.dataset.action) {
        case "remove-question":
            questions.splice(qIndex, 1);
            break;
        case "move-up":
            [questions[qIndex - 1], questions[qIndex]] = [questions[qIndex], questions[qIndex - 1]];
            break;
        case "move-down":
            [questions[qIndex + 1], questions[qIndex]] = [questions[qIndex], questions[qIndex + 1]];
            break;
        case "add-option":
            question.options.push("");
            break;
        case "remove-option": {
            const oIndex = Number(button.dataset.o);
            question.options.splice(oIndex, 1);
            // Keep the correct-answer marker on the same option after removal.
            if (question.correct_index === oIndex) question.correct_index = null;
            else if (question.correct_index > oIndex) question.correct_index -= 1;
            break;
        }
        case "add-answer":
            question.accepted_answers.push("");
            render();
            document.querySelector(`[data-q="${qIndex}"][data-a="${question.accepted_answers.length - 1}"]`).focus();
            return;
        case "remove-answer":
            question.accepted_answers.splice(Number(button.dataset.a), 1);
            break;
        case "insert-blank": {
            // Insert the blank at the cursor (or replace the selected word).
            const textarea = document.getElementById(`q-text-${question.key}`);
            const start = textarea.selectionStart ?? question.text.length;
            const end = textarea.selectionEnd ?? start;
            question.text = question.text.slice(0, start) + BLANK + question.text.slice(end);
            textarea.value = question.text;
            textarea.focus();
            textarea.setSelectionRange(start + BLANK.length, start + BLANK.length);
            return;
        }
    }
    render();
}

function handleFieldChange(event) {
    const { field, q, o, a } = event.target.dataset;
    if (!field) return;

    const question = questions[Number(q)];
    const value = event.target.value;

    switch (field) {
        case "option":
            question.options[Number(o)] = value;
            break;
        case "accepted_answer":
            question.accepted_answers[Number(a)] = value;
            break;
        case "correct_index":
            question.correct_index = Number(value);
            break;
        case "correct_answer":
            question.correct_answer = value === "true";
            break;
        case "points":
            question.points = value === "" ? "" : Number(value);
            updateSummary();
            break;
        default:
            question[field] = value;
    }
}

function handleCategoryChange() {
    const isNew = els.category.value === NEW_CATEGORY;
    els.newCategoryFields.classList.toggle("hidden", !isNew);
    if (isNew) els.newCategoryName.focus();
}

// ---------- Validation + submit ----------

// Mirrors the checks in QuizBuilderSerializer so most mistakes are caught before the request.
// Matches Quiz.MIN_TIME_LIMIT_SECONDS / MAX_TIME_LIMIT_SECONDS on the backend.
const MIN_TIME_LIMIT_SECONDS = 10;
const MAX_TIME_LIMIT_SECONDS = 3 * 60 * 60;

// Total seconds from the minutes/seconds inputs, or null when the timer is off.
function timeLimitSeconds() {
    if (!els.timerEnabled.checked) return null;
    const minutes = Number(els.timerMinutes.value) || 0;
    const seconds = Number(els.timerSeconds.value) || 0;
    return Math.round(minutes * 60 + seconds);
}

function handleTimerToggle() {
    els.timerFields.classList.toggle("hidden", !els.timerEnabled.checked);
    if (els.timerEnabled.checked) els.timerMinutes.focus();
}

function handleTimerPreset(event) {
    const button = event.target.closest("[data-timer-preset]");
    if (!button) return;
    const total = Number(button.dataset.timerPreset);
    els.timerMinutes.value = Math.floor(total / 60);
    els.timerSeconds.value = total % 60;
}

function validate() {
    const errors = [];

    if (!els.title.value.trim()) errors.push("Give your quiz a title.");
    if (!els.category.value) errors.push("Choose a category.");
    if (els.category.value === NEW_CATEGORY && !els.newCategoryName.value.trim()) {
        errors.push("Enter a name for the new category.");
    }
    const limit = timeLimitSeconds();
    if (limit !== null && (limit < MIN_TIME_LIMIT_SECONDS || limit > MAX_TIME_LIMIT_SECONDS)) {
        errors.push(`The time limit must be between ${MIN_TIME_LIMIT_SECONDS} seconds and ${MAX_TIME_LIMIT_SECONDS / 3600} hours.`);
    }
    if (questions.length === 0) errors.push("Add at least one question.");

    questions.forEach((question, index) => {
        const label = `Question ${index + 1}`;
        if (!question.text.trim()) errors.push(`${label}: enter the question text.`);
        if (!(Number(question.points) >= 1)) errors.push(`${label}: points must be at least 1.`);

        if (question.question_type === "MULTIPLE_CHOICE") {
            const filled = question.options.filter((option) => option.trim());
            if (filled.length < MIN_OPTIONS) errors.push(`${label}: add at least ${MIN_OPTIONS} options.`);
            if (question.correct_index === null) {
                errors.push(`${label}: select the correct option.`);
            } else if (!question.options[question.correct_index]?.trim()) {
                errors.push(`${label}: the correct option can't be blank.`);
            }
        } else if (question.question_type === "TRUE_FALSE") {
            if (question.correct_answer === null) errors.push(`${label}: choose True or False as the correct answer.`);
        } else if (question.question_type === "FILL_IN_THE_BLANK") {
            const blanks = countBlanks(question.text);
            if (blanks === 0) errors.push(`${label}: add a blank (${BLANK}) to the sentence.`);
            if (blanks > 1) errors.push(`${label}: use only one blank (${BLANK}) per sentence.`);
            if (!question.accepted_answers.some((answer) => answer.trim())) {
                errors.push(`${label}: add at least one accepted answer.`);
            }
        }
    });

    return errors;
}

function buildPayload() {
    const payload = {
        title: els.title.value.trim(),
        description: els.description.value.trim(),
        time_limit_seconds: timeLimitSeconds(),
        visibility: els.form.querySelector('input[name="visibility"]:checked').value,
        questions: questions.map((question) => {
            const data = {
                text: question.text.trim(),
                question_type: question.question_type,
                difficulty: question.difficulty,
                points: Number(question.points),
                media_url: question.media_url.trim() || null,
            };
            if (question.question_type === "MULTIPLE_CHOICE") {
                data.options = question.options;
                data.correct_index = question.correct_index;
            } else if (question.question_type === "TRUE_FALSE") {
                data.correct_answer = question.correct_answer;
            } else {
                data.accepted_answers = question.accepted_answers;
            }
            return data;
        }),
    };

    if (els.category.value === NEW_CATEGORY) {
        payload.new_category_name = els.newCategoryName.value.trim();
        payload.new_category_description = els.newCategoryDescription.value.trim();
    } else {
        payload.category = Number(els.category.value);
    }

    return payload;
}

// Turns DRF's nested error JSON into readable lines, e.g. "Question 3: media url: Enter a valid URL."
// Question errors arrive keyed by index: {"questions": {"2": {"media_url": ["..."]}}}
function flattenServerErrors(data, prefix = "") {
    if (!data) return ["Something went wrong. Please try again."];
    if (typeof data === "string") return [prefix + data];
    if (Array.isArray(data)) return data.flatMap((item) => flattenServerErrors(item, prefix));

    return Object.entries(data).flatMap(([field, value]) => {
        if (field === "questions" && !Array.isArray(value)) {
            return Object.entries(value).flatMap(([index, questionErrors]) =>
                flattenServerErrors(questionErrors, `Question ${Number(index) + 1}: `)
            );
        }
        const label = ["non_field_errors", "questions"].includes(field) ? prefix : `${prefix}${field.replaceAll("_", " ")}: `;
        return flattenServerErrors(value, label);
    });
}

function showErrors(messages) {
    els.errors.innerHTML = `
        <p class="font-semibold mb-2">Please fix the following:</p>
        <ul class="list-disc pl-5 space-y-1">${messages.map((message) => `<li>${escapeHtml(message)}</li>`).join("")}</ul>
    `;
    els.errors.classList.remove("hidden");
    els.errors.scrollIntoView({ behavior: "smooth", block: "center" });
}

async function handleSubmit(event) {
    event.preventDefault();
    els.errors.classList.add("hidden");

    const errors = validate();
    if (errors.length) {
        showErrors(errors);
        return;
    }

    els.publishBtn.disabled = true;
    els.publishBtn.textContent = "Publishing...";

    try {
        const quiz = await api.createQuiz(buildPayload());
        // Unlisted quizzes open through their share link; ?published shows the share panel's confirmation.
        const target = new URL(quizShareUrl(quiz));
        target.searchParams.set("published", "1");
        window.location.href = target.href;
    } catch (error) {
        console.error(error);
        showErrors(error.status === 400 ? flattenServerErrors(error.data) : ["Couldn't save the quiz. Is the backend running?"]);
        els.publishBtn.disabled = false;
        els.publishBtn.textContent = "Publish Quiz";
    }
}

// ---------- Setup ----------

async function loadCategories() {
    try {
        const categories = await api.getCategories();
        els.category.innerHTML = `
            <option value="">Select a category</option>
            ${categories.map((category) => `<option value="${category.id}">${escapeHtml(category.name)}</option>`).join("")}
            <option value="${NEW_CATEGORY}">+ New category</option>
        `;
    } catch (error) {
        console.error(error);
        // Still allow creating a quiz under a brand-new category.
        els.category.innerHTML = `
            <option value="">Couldn't load categories</option>
            <option value="${NEW_CATEGORY}">+ New category</option>
        `;
    }
}

els.form.addEventListener("click", handleClick);
els.form.addEventListener("input", handleFieldChange);
els.form.addEventListener("change", handleFieldChange);
els.form.addEventListener("submit", handleSubmit);
els.category.addEventListener("change", handleCategoryChange);
els.timerEnabled.addEventListener("change", handleTimerToggle);

// Unlisted quizzes need an account (the owner manages the link), so guests can only publish publicly.
async function loadVisibilityOptions() {
    let signedIn = false;
    try {
        signedIn = Boolean((await authApi.me()).authenticated);
    } catch {
        signedIn = false;
    }
    const unlisted = els.form.querySelector('input[name="visibility"][value="UNLISTED"]');
    unlisted.disabled = !signedIn;
    document.getElementById("visibility-hint").classList.toggle("hidden", signedIn);
}
loadVisibilityOptions();
els.timerFields.addEventListener("click", handleTimerPreset);

questions.push(newQuestion("MULTIPLE_CHOICE"));
render();
loadCategories();
