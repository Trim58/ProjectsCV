const statusEl = document.querySelector("#status");
const errorEl = document.querySelector("#error");
const resultEl = document.querySelector("#result");
const memoryEl = document.querySelector("#memory");
const fileInput = document.querySelector("#file");
const fileLabel = document.querySelector("#file-label");
const directionEl = document.querySelector("#direction");
const glossaryInput = document.querySelector("#glossary");

let busy = false;

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  fileLabel.textContent = file ? file.name : "Choose PDF";
});

document.querySelector("#go").addEventListener("click", () => {
  const file = fileInput.files[0];
  if (!file) {
    showError("Choose a PDF, or use Translate sample.");
    return;
  }
  const body = new FormData();
  body.append("file", file);
  body.append("direction", directionEl.value);
  run(() => post("/api/translate", body));
});

document.querySelector("#sample").addEventListener("click", () => {
  const body = new FormData();
  body.append("direction", directionEl.value);
  run(() => post("/api/translate/sample", body));
});

document.querySelector("#clear").addEventListener("click", () => {
  if (!confirm("Delete saved translations? Glossary terms stay.")) return;
  run(async () => {
    const response = await fetch("/api/memory/reset", { method: "POST" });
    const data = await readJson(response);
    if (!response.ok) throw new Error(errorText(data));
    renderMemory(data);
  });
});

glossaryInput.addEventListener("change", () => {
  const file = glossaryInput.files[0];
  if (!file) return;
  const body = new FormData();
  body.append("file", file);
  run(async () => {
    const response = await fetch("/api/glossary", { method: "POST", body });
    const data = await readJson(response);
    if (!response.ok) throw new Error(errorText(data));
    renderMemory(data);
    glossaryInput.value = "";
  });
});

async function post(url, body) {
  const response = await fetch(url, { method: "POST", body });
  const data = await readJson(response);
  if (!response.ok) throw new Error(errorText(data));
  renderResult(data);
  await refreshMemory();
}

async function run(task) {
  if (busy) return;
  busy = true;
  document.body.classList.add("busy");
  hideError();
  statusEl.textContent = "Translating…";
  try {
    await task();
  } catch (error) {
    showError(error.message || "Request failed");
  } finally {
    busy = false;
    document.body.classList.remove("busy");
    refreshStatus();
  }
}

async function refreshStatus() {
  try {
    const health = await fetch("/api/health").then((response) => response.json());
    if (health.error) {
      statusEl.textContent = health.error;
      statusEl.className = "status bad";
      document.body.classList.add("loading");
      return;
    }
    if (!health.ready) {
      statusEl.textContent = "Preparing the embedding model. The first run downloads it once.";
      statusEl.className = "status";
      document.body.classList.add("loading");
      setTimeout(refreshStatus, 1000);
      return;
    }
    const gemini = health.llm ? `Gemini connected (${health.model})` : "Add GEMINI_API_KEY to .env";
    statusEl.textContent = `${gemini} · ${health.glossary} glossary terms · ${health.segments} saved segments`;
    statusEl.className = health.llm ? "status" : "status warn";
    document.body.classList.remove("loading");
    refreshMemory();
  } catch (error) {
    statusEl.textContent = "The server is not responding.";
    statusEl.className = "status bad";
  }
}

async function refreshMemory() {
  const view = await fetch("/api/memory").then((response) => response.json());
  renderMemory(view);
}

function renderMemory(view) {
  if (!view.ready) {
    memoryEl.innerHTML = "<h2>Memory</h2><p class='muted'>Loading glossary…</p>";
    return;
  }
  const terms = view.glossary
    .map(
      (row) =>
        `<li><span>${esc(row.source)}</span><span class="arrow">→</span><span>${esc(row.target)}</span></li>`,
    )
    .join("");
  const recent = view.recent.length
    ? view.recent
        .map(
          (row) =>
            `<li><p class="muted">${esc(pairLabel(row.pair))}</p><p>${esc(row.source)}</p><p><span class="arrow">→</span> ${esc(row.target)}</p></li>`,
        )
        .join("")
    : "<li class='muted'>Translated segments will appear here and will be reused next time.</li>";
  memoryEl.innerHTML = `
    <h2>Memory</h2>
    <p class="muted">${view.glossary_count} glossary terms, stored both ways. ${view.segment_count} saved segments.</p>
    <h3>Glossary</h3>
    <ul>${terms}</ul>
    <h3>Saved segments</h3>
    <ul>${recent}</ul>
  `;
}

function renderResult(data) {
  const stats = data.stats;
  const warning = data.warning ? `<p class="banner warn">${esc(data.warning)}</p>` : "";
  const hintTitle = stats.model_calls === 0
    ? "No Gemini call. Every segment was already saved."
    : "Terms sent with the new segments";
  const hints = data.hints.length
    ? `<div class="used"><h2>${esc(hintTitle)}</h2><ul>${data.hints
        .map((hint) => {
          const extra = hint.via === "memory" && hint.distance != null ? ` <span class="muted">(${hint.distance})</span>` : "";
          const kind = hint.via === "glossary" ? "Glossary" : "Similar segment";
          return `<li><span class="muted">${kind}</span><br /><span>${esc(hint.source)}</span><span class="arrow">→</span><span>${esc(hint.target)}</span>${extra}</li>`;
        })
        .join("")}</ul></div>`
    : `<p class="muted">${esc(hintTitle)}</p>`;
  const pages = data.pages
    .map(
      (page) => `
      <div class="page">
        <article class="source"><div class="kicker">Original · page ${page.page}</div><p>${esc(page.source)}</p></article>
        <article class="target"><div class="kicker">${esc(data.direction_label)} · page ${page.page}</div><p>${esc(page.target)}</p></article>
      </div>`,
    )
    .join("");
  const segments = data.segments
    .map(
      (segment) => `
      <li>
        <span class="tag ${segment.reused ? "reused" : "fresh"}">${segment.reused ? "Reused" : "Translated"}</span>
        <span class="muted">page ${segment.page}</span>
        <p>${esc(segment.text)}</p>
      </li>`,
    )
    .join("");

  resultEl.innerHTML = `
    <section class="sheet">
      <h2>${esc(data.filename)}</h2>
      <p class="muted">${esc(data.direction_label)}</p>
      ${warning}
      <div class="stats">
        <span>${stats.pages} pages</span>
        <span>${stats.segments} segments</span>
        <span>${stats.reused} reused</span>
        <span>${stats.translated} translated</span>
        <span>${stats.model_calls} Gemini calls</span>
      </div>
      <a class="download" href="${esc(data.download)}">Download PDF</a>
      ${pages}
      ${hints}
      <details>
        <summary>${stats.segments} segments</summary>
        <ol>${segments}</ol>
      </details>
    </section>
  `;
}

function showError(message) {
  errorEl.hidden = false;
  errorEl.textContent = message;
}

function hideError() {
  errorEl.hidden = true;
  errorEl.textContent = "";
}

async function readJson(response) {
  try {
    return await response.json();
  } catch {
    return {};
  }
}

function errorText(data) {
  if (!data || data.detail == null) return "Request failed";
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail)) {
    return data.detail.map((item) => item.msg || "Request failed").join(" ");
  }
  return "Request failed";
}

function pairLabel(pair) {
  const names = { fr: "FR", nl: "NL" };
  const [source, target] = pair.split("-");
  return `${names[source] || source} → ${names[target] || target}`;
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]
  ));
}

refreshStatus();
