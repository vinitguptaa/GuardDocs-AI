const layout = document.querySelector(".editor-layout");
const docId = Number(layout?.dataset.documentId);
const canEdit = layout?.dataset.canEdit === "true";
const titleInput = document.getElementById("docTitle");
const contentInput = document.getElementById("docContent");
const syncStatus = document.getElementById("syncStatus");
const aiOutput = document.getElementById("aiOutput");
let saveTimer;
let remotePatch = false;

function setStatus(text) {
  if (syncStatus) syncStatus.textContent = text;
}

const socket = io();
socket.emit("join_document", { document_id: docId });

socket.on("document_state", (payload) => {
  remotePatch = true;
  titleInput.value = payload.title || titleInput.value;
  contentInput.value = payload.content || "";
  remotePatch = false;
});

socket.on("document_patch", (payload) => {
  remotePatch = true;
  titleInput.value = payload.title || titleInput.value;
  contentInput.value = payload.content || "";
  setStatus(`Updated by ${payload.updated_by}`);
  remotePatch = false;
});

socket.on("typing", (payload) => setStatus(`${payload.user} is typing...`));
socket.on("access_denied", (payload) => setStatus(payload.message));

function scheduleSave() {
  if (!canEdit || remotePatch) return;
  setStatus("Saving...");
  socket.emit("typing", { document_id: docId });
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    socket.emit("document_change", {
      document_id: docId,
      title: titleInput.value,
      content: contentInput.value,
    });
    setStatus("Synced");
  }, 1200);
}

titleInput?.addEventListener("input", scheduleSave);
contentInput?.addEventListener("input", scheduleSave);

document.querySelectorAll("[data-summary]").forEach((button) => {
  button.addEventListener("click", async () => {
    aiOutput.textContent = "Generating...";
    const response = await secureFetch(`/ai/documents/${docId}/summary`, {
      method: "POST",
      body: JSON.stringify({ mode: button.dataset.summary }),
    });
    const data = await response.json();
    aiOutput.textContent = data.summary || data.error || "No summary returned.";
  });
});

document.getElementById("askAi")?.addEventListener("click", async () => {
  const question = document.getElementById("aiQuestion").value;
  aiOutput.textContent = "Thinking...";
  const response = await secureFetch(`/ai/documents/${docId}/assistant`, {
    method: "POST",
    body: JSON.stringify({ question }),
  });
  const data = await response.json();
  aiOutput.textContent = data.answer || data.error || "No answer returned.";
});

document.getElementById("verifyBtn")?.addEventListener("click", async () => {
  setStatus("Verifying...");
  const response = await secureFetch(`/documents/${docId}/verify`, { method: "POST" });
  const data = await response.json();
  setStatus(`${data.status}${data.flags?.length ? ": " + data.flags.join(" ") : ""}`);
});
