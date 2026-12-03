(() => {
    const form = document.getElementById("password-form");
    const status = document.getElementById("password-status");
    const pageError = document.getElementById("password-page-error");
    const action = form.dataset.action;
    const post = (endpoint, payload) => apiRequest(`/auth/password/${endpoint}/`, {
        method: "POST",
        body: JSON.stringify(payload),
    });
    const networkError = "Could not reach the server. Please try again.";
    let resetCredentials = {};

    function displayPageError(message) {
        status.textContent = "";
        pageError.hidden = false;
        pageError.textContent = message;
        pageError.focus();
    }

    async function initialize() {
        let checkedCredentials;
        try {
            form.reset();
            form.hidden = true;
            pageError.textContent = "";
            pageError.hidden = true;
            status.textContent = "Checking reset link…";
            const [uid, token] = location.hash.slice(1).split("/");
            checkedCredentials = { uid, token };
            resetCredentials = checkedCredentials;
            // Remove the emailed fragment from the browser's visible history before any request.
            history.replaceState(null, "", location.pathname);
            await post("check", checkedCredentials);
            if (resetCredentials !== checkedCredentials) return;
            status.textContent = "";
            form.hidden = false;
        } catch (error) {
            if (checkedCredentials && resetCredentials !== checkedCredentials) return;
            displayPageError(error.data?.detail ||
                "Could not check the reset link. Reopen the link from your email to try again.");
        }
    }

    const button = form.querySelector('button[type="submit"]');
    const idle = button.textContent;
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (button.disabled || form.hidden) return;
        status.textContent = "";
        pageError.textContent = "";
        pageError.hidden = true;
        showFieldErrors(form, {});
        setBusy(form, true, idle, "Submitting…");
        const values = Object.fromEntries(
            Array.from(form.querySelectorAll("[data-field]"), input => [input.dataset.field, input.value]),
        );
        try {
            const response = await post(action, { ...values, ...resetCredentials });
            status.textContent = response.detail;
            form.reset();
            if (action === "reset") {
                resetCredentials = {};
                form.hidden = true;
            }
        } catch (error) {
            if ((action === "reset" && error.status === 400 && error.data?.detail) || error.status === 401) {
                form.hidden = true;
                form.reset();
                resetCredentials = {};
                displayPageError(error.data.detail);
            } else {
                showFieldErrors(form, error.data?.errors || { _form: [error.data?.detail || networkError] });
            }
        } finally {
            form.querySelectorAll('input[type="password"]').forEach(input => { input.value = ""; });
            setBusy(form, false, idle, "Submitting…");
        }
    });

    if (action === "reset") {
        window.addEventListener("hashchange", initialize);
        initialize();
    } else {
        form.hidden = false;
    }
})();
