const rankingParams = new URLSearchParams(location.search);
const rankingQuiz = rankingParams.get("id");
let rankingPage = 1;
let rankingVersion = rankingParams.get("version");
document.getElementById("back-to-quiz").href = `/quiz.html?id=${encodeURIComponent(rankingQuiz)}`;
async function loadRanking() {
    const status = document.getElementById("ranking-status");
    document.getElementById("ranking-retry").hidden = true;
    document.getElementById("ranking-rows").replaceChildren();
    try {
        const data = await apiRequest(`/quizzes/${encodeURIComponent(rankingQuiz)}/leaderboard/?page=${rankingPage}${rankingVersion ? `&version=${encodeURIComponent(rankingVersion)}` : ""}`);
        rankingVersion = data.version;
        status.textContent = !data.results.length ? "No completed scores for this quiz version yet." : data.viewer_has_score ? "Your best score is included in this leaderboard." : "You have no completed score for this quiz version. Sign in and finish the quiz to join.";
        for (const entry of data.results) {
            const row = document.createElement("tr");
            for (const value of [entry.rank, entry.display_name + (entry.is_you ? " (you)" : ""), `${entry.score} / ${entry.possible_points}`]) {
                const cell = document.createElement("td"); cell.textContent = value; row.append(cell);
            }
            document.getElementById("ranking-rows").append(row);
        }
        document.getElementById("ranking-previous").hidden = rankingPage === 1;
        document.getElementById("ranking-next").hidden = !data.has_next;
    } catch (error) {
        status.textContent = error.status === 404 ? "This quiz leaderboard is unavailable." : "Couldn't load rankings. Please retry.";
        document.getElementById("ranking-retry").hidden = false;
    }
}
document.getElementById("ranking-previous").onclick = () => { rankingPage--; loadRanking(); };
document.getElementById("ranking-next").onclick = () => { rankingPage++; loadRanking(); };
document.getElementById("ranking-retry").onclick = loadRanking;
loadRanking();
