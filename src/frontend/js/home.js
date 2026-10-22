// Home page: show the newest quizzes as a teaser for the browse page.
const FEATURED_COUNT = 3;

async function loadFeaturedQuizzes() {
    const container = document.getElementById("featured-quizzes");

    try {
        const quizzes = await api.getQuizzes();

        if (quizzes.length === 0) {
            renderMessage(container, "No quizzes yet. Add one from the admin panel to get started.");
            return;
        }

        container.innerHTML = quizzes.slice(0, FEATURED_COUNT).map(renderQuizCard).join("");
    } catch (error) {
        console.error(error);
        renderMessage(container, "Couldn't load quizzes. Is the backend running?", { isError: true });
    }
}

loadFeaturedQuizzes();
