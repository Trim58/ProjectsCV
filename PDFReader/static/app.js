const thread = document.querySelector("#thread");
const docs = document.querySelector("#docs");
const statusEl = document.querySelector("#status");
const form = document.querySelector("#form");
const q = document.querySelector("#q");

async function refresh() {
  const h = await fetch("/api/health").then((r) => r.json());
  statusEl.className = "status " + (h.llm ? "ok" : "bad");
  statusEl.textContent = h.llm
    ? `${h.chunks} chunks indexed`
    : "Add GEMINI_API_KEY to .env";
  const data = await fetch("/api/documents").then((r) => r.json());
  docs.innerHTML = data.documents
    .map((d) => `<li>${d.filename} · ${d.chunks}</li>`)
    .join("");
}

function add(role, html) {
  const el = document.createElement("article");
  el.className = `msg ${role}`;
  el.innerHTML = html;
  thread.appendChild(el);
  thread.scrollTop = thread.scrollHeight;
  return el;
}

function sources(list, retrieved) {
  const cards = (list || [])
    .map(
      (s) =>
        `<div class="source"><strong>${s.filename} · p.${s.page} · ${s.distance}</strong>${s.snippet}</div>`
    )
    .join("");
  const extra = (retrieved || [])
    .map((h) => `<div class="source"><strong>retrieved p.${h.page}</strong>${h.text}</div>`)
    .join("");
  return `${cards}<details><summary>Retrieved chunks</summary><div class="sources">${extra}</div></details>`;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = q.value.trim();
  if (!question) return;
  q.value = "";
  add("user", question);
  const bot = add("bot", "Retrieving…");
  const res = await fetch("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  const data = await res.json();
  if (!res.ok) {
    bot.textContent = data.detail || "Request failed";
    return;
  }
  bot.innerHTML = `${data.answer}<div class="sources">${sources(data.sources, data.retrieved)}</div>`;
});

document.querySelector("#file").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  const body = new FormData();
  body.append("file", file);
  const res = await fetch("/api/upload", { method: "POST", body });
  const data = await res.json();
  add("bot", res.ok ? `Indexed ${data.filename} · ${data.pages} pages · ${data.chunks} chunks.` : data.detail);
  event.target.value = "";
  refresh();
});

document.querySelector("#sample").addEventListener("click", async () => {
  const res = await fetch("/api/sample", { method: "POST" });
  const data = await res.json();
  add("bot", res.ok ? `Loaded ${data.filename} · ${data.chunks} chunks.` : data.detail);
  refresh();
});

document.querySelector("#reset").addEventListener("click", async () => {
  await fetch("/api/reset", { method: "POST" });
  thread.innerHTML = "";
  refresh();
});

document.querySelectorAll("[data-q]").forEach((btn) => {
  btn.addEventListener("click", () => {
    q.value = btn.dataset.q;
    form.requestSubmit();
  });
});

refresh();
