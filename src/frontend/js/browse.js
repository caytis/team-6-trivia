// Browse page: list every quiz with search + category filtering.
const state = {
    quizzes: [],
    search: "",
    categoryId: "",
};

const grid = document.getElementById("quiz-grid");
const resultCount = document.getElementById("result-count");
const searchInput = document.getElementById("search");
const categorySelect = document.getElementById("category");

function filteredQuizzes() {
    const search = state.search.trim().toLowerCase();

    return state.quizzes.filter((quiz) => {
        const matchesCategory = !state.categoryId || String(quiz.category) === state.categoryId;
        const matchesSearch =
            !search ||
            quiz.title.toLowerCase().includes(search) ||
            (quiz.description || "").toLowerCase().includes(search);
        return matchesCategory && matchesSearch;
    });
}

function render() {
    const quizzes = filteredQuizzes();
    resultCount.textContent = `Showing ${quizzes.length} ${quizzes.length === 1 ? "quiz" : "quizzes"}`;

    if (quizzes.length === 0) {
        renderMessage(grid, state.quizzes.length ? "No quizzes match your search." : "No quizzes yet.");
        return;
    }

    grid.innerHTML = quizzes.map(renderQuizCard).join("");
}

function populateCategories(categories) {
    // Only list categories that actually have quizzes.
    const used = new Set(state.quizzes.map((quiz) => quiz.category));

    categorySelect.innerHTML += categories
        .filter((category) => used.has(category.id))
        .map((category) => `<option value="${category.id}">${escapeHtml(category.name)}</option>`)
        .join("");

    // Allow links like browse.html?category=4
    const fromUrl = new URLSearchParams(window.location.search).get("category");
    if (fromUrl && categorySelect.querySelector(`option[value="${CSS.escape(fromUrl)}"]`)) {
        categorySelect.value = fromUrl;
        state.categoryId = fromUrl;
    }
}

async function init() {
    try {
        const [quizzes, categories] = await Promise.all([api.getQuizzes(), api.getCategories()]);
        state.quizzes = quizzes;
        populateCategories(categories);
        render();
    } catch (error) {
        console.error(error);
        resultCount.textContent = "";
        renderMessage(grid, "Couldn't load quizzes. Is the backend running?", { isError: true });
    }
}

searchInput.addEventListener("input", (event) => {
    state.search = event.target.value;
    render();
});

categorySelect.addEventListener("change", (event) => {
    state.categoryId = event.target.value;
    render();
});

init();
