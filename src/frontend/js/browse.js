// Filters apply to the full server catalog before pagination.
const grid = document.getElementById("quiz-grid");
const resultCount = document.getElementById("result-count");
const searchInput = document.getElementById("search");
const categorySelect = document.getElementById("category");
const difficultySelect = document.getElementById("difficulty");
const previousButton = document.getElementById("previous-page");
const nextButton = document.getElementById("next-page");
const pageNumber = document.getElementById("page-number");
let page = 1;
let requestVersion = 0;

async function loadQuizzes() {
    const version = ++requestVersion;
    previousButton.disabled = true;
    nextButton.disabled = true;
    resultCount.textContent = "Loading quizzes...";
    pageNumber.textContent = "";
    grid.setAttribute("aria-busy", "true");
    renderMessage(grid, "Loading quizzes...");
    try {
        const data = await api.getQuizCatalog({ search: searchInput.value.trim(), category: categorySelect.value,
            difficulty: difficultySelect.value, page });
        if (version !== requestVersion) return;
        resultCount.textContent = `Showing ${data.count} ${data.count === 1 ? "quiz" : "quizzes"}`;
        pageNumber.textContent = `Page ${page} of ${Math.max(1, Math.ceil(data.count / 24))}`;
        previousButton.disabled = !data.previous;
        nextButton.disabled = !data.next;
        if (data.results.length) {
            grid.innerHTML = data.results.map(renderQuizCard).join("");
        } else {
            const filtered = searchInput.value.trim() || categorySelect.value || difficultySelect.value;
            renderMessage(grid, filtered ? "No quizzes match your search and filters. Use Clear all filters to reset." : "No quizzes yet.");
        }
    } catch (error) {
        if (version !== requestVersion) return;
        resultCount.textContent = "";
        renderMessage(grid, "Couldn't load quizzes. Check your connection and retry.", { isError: true });
        const retry = document.createElement("button");
        retry.type = "button";
        retry.textContent = "Retry";
        retry.className = "border rounded-xl px-4 py-2";
        retry.addEventListener("click", loadQuizzes);
        grid.append(retry);
    } finally {
        if (version === requestVersion) grid.setAttribute("aria-busy", "false");
    }
}

function filtersChanged() {
    page = 1;
    loadQuizzes();
}

searchInput.addEventListener("input", filtersChanged);
categorySelect.addEventListener("change", filtersChanged);
difficultySelect.addEventListener("change", filtersChanged);
document.getElementById("clear-filters").addEventListener("click", () => {
    searchInput.value = "";
    categorySelect.value = "";
    difficultySelect.value = "";
    filtersChanged();
});
previousButton.addEventListener("click", () => { page--; loadQuizzes(); });
nextButton.addEventListener("click", () => { page++; loadQuizzes(); });

async function init() {
    try {
        const categories = await api.getCategories();
        categorySelect.innerHTML = '<option value="">All categories</option>' + categories
            .map(category => `<option value="${category.id}">${escapeHtml(category.name)}</option>`).join("");
        const category = new URLSearchParams(window.location.search).get("category");
        if (category && Array.from(categorySelect.options).some(option => option.value === category)) {
            categorySelect.value = category;
        }
    } catch {
        renderMessage(grid, "Couldn't load categories. Check your connection and retry.", { isError: true });
        const retry = document.createElement("button");
        retry.type = "button";
        retry.textContent = "Retry";
        retry.className = "border rounded-xl px-4 py-2";
        retry.addEventListener("click", () => {
            retry.disabled = true;
            renderMessage(grid, "Loading quizzes...");
            init();
        });
        grid.append(retry);
        return;
    }
    // Resolve category links before accepting user changes, including Clear all.
    for (const control of [searchInput, categorySelect, difficultySelect, document.getElementById("clear-filters")]) {
        control.disabled = false;
    }
    loadQuizzes();
}

init();
