// Profile: shows the signed-in user's own account and lets them edit one field, the display name.
const els = {
    status: document.getElementById("profile-status"),
    guest: document.getElementById("profile-guest"),
    loadError: document.getElementById("profile-load-error"),
    card: document.getElementById("profile-card"),
    form: document.getElementById("profile-form"),
    input: document.getElementById("display_name"),
    saved: document.getElementById("profile-saved"),
};

function showProfile(user) {
    document.getElementById("profile-username").textContent = user.username;
    document.getElementById("profile-email").textContent = user.email;
    els.input.value = user.display_name;
}

function showStatistics(stats) {
    document.getElementById("stats-attempts").textContent = String(stats.attempt_count);
    document.getElementById("stats-average").textContent = stats.average_percent === null
        ? "Not available yet" : `${stats.average_percent}% (${stats.scored_attempt_count} scored ${stats.scored_attempt_count === 1 ? "attempt" : "attempts"})`;
    document.getElementById("stats-best").textContent = stats.best_categories.length
        ? stats.best_categories.map(category => `${category.name}: ${category.average_percent}% (${category.attempt_count} ${category.attempt_count === 1 ? "attempt" : "attempts"})`).join("; ")
        : "Not available yet";
}

async function loadProfile() {
    for (const el of [els.guest, els.loadError, els.card]) el.classList.add("hidden");
    els.status.classList.remove("hidden");
    try {
        const { user, statistics } = await authApi.profile();
        els.status.classList.add("hidden");
        showProfile(user);
        showStatistics(statistics);
        els.card.classList.remove("hidden");
    } catch (error) {
        els.status.classList.add("hidden");
        if (error.status === 401 || error.status === 403) els.guest.classList.remove("hidden");
        else {
            els.loadError.classList.remove("hidden");
            document.getElementById("profile-retry").focus();
        }
    }
}

let inFlight = false; // a retry or double-click never sends a second save
els.form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (inFlight) return;
    inFlight = true;
    els.saved.textContent = "";
    setBusy(els.form, true, "Save", "Saving...");
    showFieldErrors(els.form, {});
    try {
        const { user } = await authApi.saveProfile({ display_name: els.input.value });
        showProfile(user);
        els.saved.textContent = "Saved. Your display name is now " + user.display_name + ".";
        loadAuthNav(); // update "Signed in as ..." without a reload
    } catch (error) {
        let errors;
        if (error.data && error.data.errors) errors = error.data.errors;
        else if (error.status === 401 || error.status === 403) errors = { _form: ["Your session ended. Please sign in again."] };
        else errors = { _form: ["Something went wrong on our side. Please try again."] };
        showFieldErrors(els.form, errors); // keeps what the person typed
    } finally {
        inFlight = false;
        setBusy(els.form, false, "Save", "Saving...");
    }
});

document.getElementById("profile-retry").addEventListener("click", loadProfile);
loadProfile();
