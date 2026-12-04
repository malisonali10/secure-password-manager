const csrfToken = document.querySelector('meta[name="csrf-token"]').content;
const list = document.getElementById("credential-list");
const form = document.getElementById("credential-form");
const message = document.getElementById("form-message");
const search = document.getElementById("search");
let credentials = [];

async function loadCredentials() {
  const response = await fetch("/api/credentials");
  if (!response.ok) {
    list.textContent = "Could not load credentials. Please log in again.";
    return;
  }
  credentials = await response.json();
  document.getElementById("credential-count").textContent = credentials.length;
  renderCredentials();
}

function renderCredentials() {
  const query = search.value.toLowerCase();
  const filtered = credentials.filter(item =>
    item.website.toLowerCase().includes(query) || item.username.toLowerCase().includes(query)
  );
  list.replaceChildren();
  if (!filtered.length) {
    const empty = document.createElement("p");
    empty.className = "muted";
    empty.textContent = "No saved credentials found.";
    list.append(empty);
    return;
  }
  filtered.forEach(item => {
    const card = document.createElement("article");
    card.className = "credential-card";
    const title = document.createElement("h3");
    title.textContent = item.website;
    const username = document.createElement("p");
    username.textContent = item.username;
    const actions = document.createElement("div");
    actions.className = "card-actions";
    const copy = document.createElement("button");
    copy.className = "btn btn-outline-primary";
    copy.textContent = "Copy password";
    copy.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(item.password);
        copy.textContent = "Copied!";
        copy.disabled = true;
        setTimeout(async () => {
          // Clear clipboard only if it still contains this credential's password.
          try {
            const current = await navigator.clipboard.readText();
            if (current === item.password) await navigator.clipboard.writeText("");
          } catch (_) { /* Browser may deny clipboard read permission. */ }
          copy.textContent = "Copy password";
          copy.disabled = false;
        }, 10000);
      } catch (_) {
        alert("Clipboard access was blocked by your browser.");
      }
    });
    const remove = document.createElement("button");
    remove.className = "btn btn-outline-danger";
    remove.textContent = "Delete";
    remove.addEventListener("click", async () => {
      if (!confirm(`Delete the credential for ${item.website}?`)) return;
      const response = await fetch(`/api/credentials/${item.id}`, {
        method: "DELETE",
        headers: {"X-CSRFToken": csrfToken}
      });
      if (response.ok) loadCredentials();
      else alert("Could not delete this credential.");
    });
    actions.append(copy, remove);
    card.append(title, username, actions);
    list.append(card);
  });
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  message.textContent = "";
  const payload = {
    website: document.getElementById("website").value,
    username: document.getElementById("username").value,
    password: document.getElementById("password").value
  };
  const response = await fetch("/api/credentials", {
    method: "POST",
    headers: {"Content-Type": "application/json", "X-CSRFToken": csrfToken},
    body: JSON.stringify(payload)
  });
  const result = await response.json();
  if (!response.ok) {
    message.textContent = result.error || "Could not save credential.";
    message.className = "text-danger mt-2";
    return;
  }
  form.reset();
  message.textContent = "Credential saved successfully.";
  message.className = "text-success mt-2";
  loadCredentials();
});

search.addEventListener("input", renderCredentials);
loadCredentials();
