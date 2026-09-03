const fileInput = document.getElementById("file-input");
const dropZone = document.getElementById("drop-zone");
const viewport = document.getElementById("viewport");
const ranks = document.getElementById("ranks");
const statusEl = document.getElementById("status");
const latencyEl = document.getElementById("latency");
const camToggle = document.getElementById("cam-toggle");
const samplesEl = document.getElementById("samples");

let lastFile = null;
let lastCamUrl = null;
let lastPreviewUrl = null;

function setStatus(text) {
  statusEl.textContent = text;
}

function showPreview(url) {
  viewport.innerHTML = "";
  const img = document.createElement("img");
  img.alt = "Selected dog";
  img.src = camToggle.checked && lastCamUrl ? lastCamUrl : url;
  viewport.appendChild(img);
}

function renderRanks(topk) {
  ranks.innerHTML = "";
  topk.forEach((item, i) => {
    const li = document.createElement("li");
    li.innerHTML = `
      <span class="n">${String(i + 1).padStart(2, "0")}</span>
      <div>
        <strong>${item.display_name}</strong>
        <div class="bar"><span style="width:${Math.max(4, item.confidence)}%"></span></div>
      </div>
      <span class="pct">${item.confidence.toFixed(1)}%</span>
    `;
    ranks.appendChild(li);
  });
}

async function predictFile(file) {
  lastFile = file;
  lastCamUrl = null;
  if (lastPreviewUrl) URL.revokeObjectURL(lastPreviewUrl);
  lastPreviewUrl = URL.createObjectURL(file);
  showPreview(lastPreviewUrl);
  setStatus("Running the network…");
  ranks.innerHTML = "";
  latencyEl.textContent = "";

  const body = new FormData();
  body.append("file", file);
  const res = await fetch(`/api/predict?topk=5&explain=true`, { method: "POST", body });
  const data = await res.json();
  if (!res.ok) {
    const detail = data.detail;
    const message = typeof detail === "string"
      ? detail
      : Array.isArray(detail)
        ? detail.map((d) => d.msg || d).join("; ")
        : data.error || "Prediction failed";
    throw new Error(message);
  }

  if (data.cam_png_base64) {
    lastCamUrl = `data:image/png;base64,${data.cam_png_base64}`;
  }
  showPreview(lastPreviewUrl);
  renderRanks(data.topk || []);
  setStatus(`Top guess: ${data.top1.display_name}`);
  latencyEl.textContent = `${data.latency_ms} ms`;
}

async function loadMeta() {
  const health = await fetch("/api/health").then((r) => r.json());
  if (health.status !== "ok") {
    setStatus("No trained checkpoint yet. Run python -m dogbreed.train");
    document.getElementById("meta-model").textContent = "missing";
    return;
  }
  const meta = await fetch("/api/meta").then((r) => r.json());
  document.getElementById("meta-model").textContent = meta.model_name;
  document.getElementById("meta-classes").textContent = String(meta.num_classes);
  document.getElementById("meta-device").textContent = meta.device;
  const f1 = meta.metrics && meta.metrics.val_macro_f1;
  document.getElementById("meta-f1").textContent = f1 == null ? "—" : Number(f1).toFixed(3);
}

async function loadSamples() {
  const items = await fetch("/api/samples?limit=12").then((r) => r.json());
  samplesEl.innerHTML = "";
  items.forEach((item) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.title = item.display_name || item.label;
    const img = document.createElement("img");
    img.alt = item.label;
    img.src = item.url;
    btn.appendChild(img);
    btn.addEventListener("click", async () => {
      const blob = await fetch(item.url).then((r) => r.blob());
      const file = new File([blob], `${item.label}.jpg`, { type: blob.type || "image/jpeg" });
      try {
        await predictFile(file);
      } catch (err) {
        setStatus(err.message);
      }
    });
    samplesEl.appendChild(btn);
  });
}

fileInput.addEventListener("change", async () => {
  const file = fileInput.files[0];
  if (!file) return;
  try {
    await predictFile(file);
  } catch (err) {
    viewport.innerHTML = `<p class="error">${err.message}</p>`;
    setStatus(err.message);
  }
});

["dragenter", "dragover"].forEach((evt) => {
  dropZone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropZone.classList.add("drag");
  });
});
["dragleave", "drop"].forEach((evt) => {
  dropZone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropZone.classList.remove("drag");
  });
});
dropZone.addEventListener("drop", async (e) => {
  const file = e.dataTransfer.files[0];
  if (!file) return;
  try {
    await predictFile(file);
  } catch (err) {
    setStatus(err.message);
  }
});

camToggle.addEventListener("change", () => {
  if (lastPreviewUrl) showPreview(lastPreviewUrl);
});

loadMeta().catch((err) => setStatus(err.message));
loadSamples().catch(() => {});
