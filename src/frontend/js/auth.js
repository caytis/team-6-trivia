// Account UI shared by every page: nav identity + Sign out, and the register/login forms.
// Guests keep full browsing and gameplay; nothing here blocks a page from working.
const authApi = {
    me: () => apiRequest("/auth/me/"),
    register: (body) => apiRequest("/auth/register/", { method: "POST", body: JSON.stringify(body) }),
    login: (body) => apiRequest("/auth/login/", { method: "POST", body: JSON.stringify(body) }),
    logout: () => apiRequest("/auth/logout/", { method: "POST", body: JSON.stringify({}) }),
    profile: () => apiRequest("/auth/profile/"),
    saveProfile: (body) => apiRequest("/auth/profile/", { method: "PATCH", body: JSON.stringify(body) }),
};

const NAV_LINK = "text-[var(--color-text-muted)] hover:text-[var(--color-text)] transition";

function renderAuthNav(state) {
    const slot = document.getElementById("auth-nav");
    if (!slot) return;
    slot.replaceChildren();
    if (state && state.authenticated) {
        const who = document.createElement("span");
        who.id = "nav-username";
        who.className = "text-[var(--color-accent)] font-semibold";
        who.textContent = `Signed in as ${state.user.display_name || state.user.username}`;
        const out = document.createElement("button");
        out.type = "button";
        out.id = "logout-button";
        out.className = NAV_LINK + " underline";
        out.textContent = "Log out";
        out.addEventListener("click", async () => {
            out.disabled = true;
            try {
                await authApi.logout();
                window.location.assign("index.html");
            } catch (err) {
                out.disabled = false;
                who.textContent = "Could not log out. Please try again.";
            }
        });
        const links = [["my-quizzes.html", "My quizzes"], ["history.html", "History"], ["profile.html", "Profile"]].map(
            ([href, label]) => {
                const a = document.createElement("a");
                a.href = href;
                a.className = NAV_LINK;
                a.textContent = label;
                if (window.location.pathname.endsWith(`/${href}`)) a.setAttribute("aria-current", "page");
                return a;
            }
        );
        slot.append(...links, who, out);
    } else {
        for (const [href, label] of [["login.html", "Sign in"], ["register.html", "Create account"]]) {
            const a = document.createElement("a");
            a.href = href;
            a.className = NAV_LINK;
            a.textContent = label;
            slot.append(a);
        }
    }
}

async function loadAuthNav() {
    if (!document.getElementById("auth-nav")) return;
    try {
        renderAuthNav(await authApi.me());
    } catch (err) {
        renderAuthNav(null); // Server unreachable: behave as a guest.
    }
}

// ---- forms -----------------------------------------------------------------

function showFieldErrors(form, errors) {
    const summary = form.querySelector("[data-error-summary]");
    const messages = [];
    form.querySelectorAll("[data-field]").forEach((input) => {
        const name = input.dataset.field;
        const holder = document.getElementById(`${input.id}-error`);
        const list = errors[name] || [];
        holder.textContent = list.join(" ");
        if (list.length) {
            input.setAttribute("aria-invalid", "true");
            messages.push(`${form.querySelector(`label[for="${input.id}"]`).textContent.trim()}: ${list.join(" ")}`);
        } else {
            input.removeAttribute("aria-invalid");
        }
    });
    const general = errors._form || [];
    summary.textContent = [...general, ...messages].join(" ");
    summary.classList.toggle("hidden", !(general.length || messages.length));
    if (general.length || messages.length) {
        const firstBad = form.querySelector('[aria-invalid="true"]');
        (firstBad || summary).focus();
    }
}

function setBusy(form, busy, idleLabel, busyLabel) {
    const button = form.querySelector('button[type="submit"]');
    form.setAttribute("aria-busy", String(busy));
    button.disabled = busy;
    button.textContent = busy ? busyLabel : idleLabel;
}

function wireAuthForm(formId, { idle, busy, submit, secretFields }) {
    const form = document.getElementById(formId);
    if (!form) return;
    let inFlight = false; // retries/double-clicks never send a second request
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (inFlight) return;
        inFlight = true;
        setBusy(form, true, idle, busy);
        showFieldErrors(form, {});
        const values = {};
        form.querySelectorAll("[data-field]").forEach((input) => (values[input.dataset.field] = input.value));
        try {
            await submit(values);
            window.location.assign("index.html");
        } catch (err) {
            let errors;
            if (err.data && err.data.errors) errors = err.data.errors;
            else if (err.data && err.data.detail) errors = { _form: [err.data.detail] };
            else errors = { _form: ["Something went wrong on our side. Please try again."] };
            showFieldErrors(form, errors);
            // Keep what the person typed, except secrets.
            for (const name of secretFields) form.querySelector(`[data-field="${name}"]`).value = "";
            inFlight = false;
            setBusy(form, false, idle, busy);
        }
    });
}

document.addEventListener("DOMContentLoaded", () => {
    loadAuthNav();
    wireAuthForm("register-form", {
        idle: "Create account",
        busy: "Creating account...",
        submit: authApi.register,
        secretFields: ["password", "password_confirm"],
    });
    wireAuthForm("login-form", {
        idle: "Sign in",
        busy: "Signing in...",
        submit: authApi.login,
        secretFields: ["password"],
    });
});
