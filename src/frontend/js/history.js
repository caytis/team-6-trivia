let historyPage = 1;
async function loadHistory() {
    const status = document.getElementById("history-status");
    const list = document.getElementById("history-list");
    const retry = document.getElementById("history-retry");
    retry.hidden = true;
    status.textContent = "Loading saved attempts…";
    list.replaceChildren();
    try {
        const data = await api.getHistory(historyPage);
        status.textContent = data.results.length ? "Completed results and unfinished attempts" : "No saved attempts yet. Play a quiz while signed in to save your history.";
        for (const row of data.results) {
            const item = document.createElement("li");
            const link = document.createElement("a");
            link.href = `/quiz.html?id=${row.quiz}&attempt=${row.id}`;
            link.textContent = `Quiz ${row.quiz} — ${row.is_complete ? `Completed: ${row.score} / ${row.possible_points}` : "Incomplete — resume"} — ${new Date(row.started_at).toLocaleString()}`;
            item.append(link); list.append(item);
        }
        document.getElementById("history-previous").hidden = historyPage === 1;
        document.getElementById("history-next").hidden = !data.has_next;
    } catch (error) {
        status.textContent = [401, 403].includes(error.status) ? "Sign in to see your private quiz history." : "Couldn't load history. Please retry.";
        retry.hidden = false;
    }
}
document.getElementById("history-previous").onclick = () => { historyPage--; loadHistory(); };
document.getElementById("history-next").onclick = () => { historyPage++; loadHistory(); };
document.getElementById("history-retry").onclick = loadHistory;
loadHistory();
