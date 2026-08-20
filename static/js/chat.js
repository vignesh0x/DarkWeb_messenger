const state = {
    activeUser: null,
    lastMessageId: 0,
    pollTimer: null,
    loading: false,
};

const userEntries = document.querySelectorAll(".user-entry");
const searchInput = document.getElementById("user-search");
const noUsersMsg = document.getElementById("no-users");
const header = document.getElementById("chat-header");
const messagesEl = document.getElementById("messages");
const form = document.getElementById("message-form");
const input = document.getElementById("message-input");

userEntries.forEach((entry) => {
    entry.addEventListener("click", () => selectUser(entry.dataset.username));
});

if (searchInput) {
    searchInput.addEventListener("input", filterUsers);
}

form.addEventListener("submit", onSend);

function filterUsers() {
    const query = searchInput.value.trim().toLowerCase();
    let visible = 0;

    userEntries.forEach((entry) => {
        const matches = entry.dataset.username.toLowerCase().includes(query);
        entry.closest("li").hidden = !matches;
        if (matches) visible += 1;
    });

    if (noUsersMsg) noUsersMsg.hidden = visible !== 0;
}

function selectUser(username) {
    state.activeUser = username;
    state.lastMessageId = 0;

    userEntries.forEach((entry) => {
        entry.classList.toggle("active", entry.dataset.username === username);
    });

    header.textContent = `Chatting with ${username}`;
    messagesEl.innerHTML = "";
    form.hidden = false;
    input.focus();

    loadMessages();
    startPolling();
}

async function loadMessages() {
    if (!state.activeUser || state.loading) return;
    state.loading = true;
    try {
        const url = `/api/conversation?user=${encodeURIComponent(state.activeUser)}&after=${state.lastMessageId}`;
        const data = await fetchJson(url);
        if (data.length) {
            state.lastMessageId = data[data.length - 1].id;
            appendMessages(data);
        }
    } catch (err) {
        console.error("Failed to load messages:", err);
    } finally {
        state.loading = false;
    }
}

async function onSend(event) {
    event.preventDefault();
    const body = input.value.trim();
    if (!body || !state.activeUser) return;

    input.value = "";

    try {
        const response = await fetchJson("/api/send", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ to: state.activeUser, body }),
        });

        if (response.error) {
            alert(response.error);
            return;
        }

        // Fetch from the previous marker so the message we just sent is included.
        await loadMessages();
    } catch (err) {
        alert(err.message);
    }
}

function startPolling() {
    stopPolling();
    state.pollTimer = setInterval(loadMessages, 1500);
}

function stopPolling() {
    if (state.pollTimer) {
        clearInterval(state.pollTimer);
        state.pollTimer = null;
    }
}

function appendMessages(messages) {
    messages.forEach((message) => {
        const node = buildMessage(message);
        messagesEl.appendChild(node);
    });
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

function buildMessage(message) {
    const node = document.createElement("div");
    node.className = `message ${message.mine ? "mine" : "theirs"}`;

    const meta = document.createElement("span");
    meta.className = "meta";
    meta.textContent = `${message.sender} · ${message.created_at}`;

    const text = document.createElement("div");
    text.textContent = message.body;

    node.appendChild(meta);
    node.appendChild(text);
    return node;
}

async function fetchJson(url, options) {
    const response = await fetch(url, options);
    if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.error || `Request failed (${response.status})`);
    }
    return response.json();
}