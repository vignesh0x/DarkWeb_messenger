const THEME_KEY = "messenger-theme";

function currentTheme() {
    return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem(THEME_KEY, theme);
    const label = document.getElementById("theme-label");
    if (label) {
        label.textContent = theme === "dark" ? "Switch to light mode" : "Switch to dark mode";
    }
}

function initTheme() {
    const saved = localStorage.getItem(THEME_KEY);
    const systemDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    applyTheme(saved || (systemDark ? "dark" : "light"));
}

function initSettingsMenu() {
    const btn = document.getElementById("settings-btn");
    const menu = document.getElementById("settings-menu");
    if (!btn || !menu) return;

    btn.addEventListener("click", () => {
        const willOpen = menu.hidden;
        menu.hidden = !willOpen;
        btn.setAttribute("aria-expanded", String(willOpen));
    });

    document.addEventListener("click", (event) => {
        if (!btn.contains(event.target) && !menu.contains(event.target)) {
            menu.hidden = true;
            btn.setAttribute("aria-expanded", "false");
        }
    });

    const toggle = document.getElementById("theme-toggle");
    toggle.addEventListener("click", () => {
        applyTheme(currentTheme() === "dark" ? "light" : "dark");
    });
}

initTheme();
initSettingsMenu();