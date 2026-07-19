const pdfInput = document.querySelector("#pdfInput");
const uploadBtn = document.querySelector("#uploadBtn");
const clearBtn = document.querySelector("#clearBtn");
const refreshBtn = document.querySelector("#refreshBtn");
const askBtn = document.querySelector("#askBtn");
const questionInput = document.querySelector("#questionInput");
const uploadStatus = document.querySelector("#uploadStatus");
const documentList = document.querySelector("#documentList");
const answerState = document.querySelector("#answerState");
const answerContent = document.querySelector("#answerContent");
const sourcesContent = document.querySelector("#sourcesContent");
const dropzone = document.querySelector(".dropzone");

function setStatus(message, type = "") {
  uploadStatus.textContent = message;
  uploadStatus.className = `status ${type}`.trim();
}

function formatBytes(bytes) {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / 1024 ** index).toFixed(index === 0 ? 0 : 1)} ${units[index]}`;
}

async function fetchJson(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || data.message || "请求失败");
  }
  return data;
}

async function loadDocuments() {
  const data = await fetchJson("/api/documents");
  documentList.innerHTML = "";

  if (!data.documents.length) {
    const empty = document.createElement("li");
    empty.innerHTML = '<span class="document-name">暂无论文</span><span class="document-size">请先上传 PDF 文件</span>';
    documentList.appendChild(empty);
    return;
  }

  data.documents.forEach((doc) => {
    const item = document.createElement("li");
    item.innerHTML = `
      <span class="document-name">${doc.name}</span>
      <span class="document-size">${formatBytes(doc.size)}</span>
    `;
    documentList.appendChild(item);
  });
}

async function uploadFiles() {
  const files = Array.from(pdfInput.files || []);
  if (!files.length) {
    setStatus("请先选择一个或多个 PDF 论文。", "error");
    return;
  }

  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));

  uploadBtn.disabled = true;
  setStatus("正在解析 PDF 并写入本地向量库，请稍等...");

  try {
    const data = await fetchJson("/api/upload", {
      method: "POST",
      body: formData,
    });
    setStatus(`${data.message} 已处理 ${data.pages} 页，生成 ${data.chunks} 个文本块。`, "success");
    pdfInput.value = "";
    await loadDocuments();
  } catch (error) {
    setStatus(error.message, "error");
  } finally {
    uploadBtn.disabled = false;
  }
}

async function askQuestion() {
  const question = questionInput.value.trim();
  if (!question) {
    answerState.textContent = "请输入问题";
    return;
  }

  askBtn.disabled = true;
  answerState.textContent = "检索与生成中...";
  answerContent.textContent = "正在从上传论文中查找依据。";
  sourcesContent.textContent = "等待检索结果。";

  try {
    const data = await fetchJson("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    answerState.textContent = "已完成";
    answerContent.textContent = data.answer;
    renderSources(data.sources || []);
  } catch (error) {
    answerState.textContent = "生成失败";
    answerContent.textContent = error.message;
    sourcesContent.textContent = "暂无来源。";
  } finally {
    askBtn.disabled = false;
  }
}

function renderSources(sources) {
  sourcesContent.innerHTML = "";
  if (!sources.length) {
    sourcesContent.textContent = "暂无来源。";
    return;
  }

  sources.forEach((source) => {
    const item = document.createElement("div");
    item.className = "source-item";
    item.innerHTML = `
      <div class="source-title">${source.source} · 第 ${source.page} 页</div>
      <div class="source-preview">${source.preview}</div>
    `;
    sourcesContent.appendChild(item);
  });
}

async function clearDocuments() {
  if (!confirm("确定清空所有上传论文和本地向量库吗？")) return;

  setStatus("正在清空文档...");
  try {
    const data = await fetchJson("/api/documents", { method: "DELETE" });
    setStatus(data.message, "success");
    answerState.textContent = "尚未提问";
    answerContent.textContent = "上传论文后，在上方输入问题开始检索问答。";
    sourcesContent.textContent = "暂无来源。";
    await loadDocuments();
  } catch (error) {
    setStatus(error.message, "error");
  }
}

dropzone.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropzone.classList.add("dragging");
});

dropzone.addEventListener("dragleave", () => {
  dropzone.classList.remove("dragging");
});

dropzone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropzone.classList.remove("dragging");
  pdfInput.files = event.dataTransfer.files;
});

document.querySelectorAll(".quick-question").forEach((button) => {
  button.addEventListener("click", () => {
    questionInput.value = button.dataset.question;
    questionInput.focus();
  });
});

uploadBtn.addEventListener("click", uploadFiles);
askBtn.addEventListener("click", askQuestion);
clearBtn.addEventListener("click", clearDocuments);
refreshBtn.addEventListener("click", loadDocuments);

loadDocuments().catch((error) => setStatus(error.message, "error"));
