/* ── State ───────────────────────────────────────────── */
let pdfReady = false;

/* ── DOM refs ────────────────────────────────────────── */
const uploadArea     = document.getElementById('uploadArea');
const uploadContent  = document.getElementById('uploadContent');
const uploadProgress = document.getElementById('uploadProgress');
const uploadStatus   = document.getElementById('uploadStatusText');
const progressBar    = document.getElementById('progressBar');
const docInfo        = document.getElementById('docInfo');
const docName        = document.getElementById('docName');
const docMeta        = document.getElementById('docMeta');
const fileInput      = document.getElementById('fileInput');
const messages       = document.getElementById('messages');
const emptyState     = document.getElementById('emptyState');
const questionInput  = document.getElementById('questionInput');
const sendBtn        = document.getElementById('sendBtn');
const statusDot      = document.getElementById('statusDot');
const chatTitle      = document.getElementById('chatTitle');

/* ── Drag-and-drop on upload area ────────────────────── */
uploadArea.addEventListener('dragover', e => {
  e.preventDefault();
  uploadArea.classList.add('drag-over');
});
uploadArea.addEventListener('dragleave', () => uploadArea.classList.remove('drag-over'));
uploadArea.addEventListener('drop', e => {
  e.preventDefault();
  uploadArea.classList.remove('drag-over');
  const file = e.dataTransfer.files[0];
  if (file) handleFile(file);
});
fileInput.addEventListener('change', () => {
  if (fileInput.files[0]) handleFile(fileInput.files[0]);
});

/* ── Upload ──────────────────────────────────────────── */
async function handleFile(file) {
  if (!file.name.toLowerCase().endsWith('.pdf')) {
    showToast('Only PDF files are accepted.');
    return;
  }

  // Show progress
  uploadContent.style.display  = 'none';
  uploadProgress.style.display = 'block';
  docInfo.style.display        = 'none';
  uploadStatus.textContent     = 'Extracting text & building embeddings…';

  // Reset progress bar animation
  progressBar.style.animation = 'none';
  progressBar.getBoundingClientRect();  // force reflow
  progressBar.style.width     = '0';
  progressBar.style.animation = 'progressFill 8s ease-in-out forwards';

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res  = await fetch('/upload', { method: 'POST', body: formData });
    const data = await res.json();

    if (!res.ok) throw new Error(data.error || 'Upload failed.');

    // Success
    setReady(true, file.name, data);
  } catch (err) {
    showToast(err.message);
    resetUploadUI();
  }
}

function setReady(ready, filename, data) {
  pdfReady = ready;

  if (ready) {
    uploadProgress.style.display = 'none';
    uploadContent.style.display  = 'none';
    docInfo.style.display        = 'flex';
    docName.textContent          = filename;
    docMeta.textContent          = `✅ ${data.vectors} vectors stored`;
    statusDot.classList.add('ready');
    chatTitle.textContent        = `Chatting with: ${filename}`;
    questionInput.disabled       = false;
    sendBtn.disabled             = false;
    questionInput.focus();
    if (emptyState) emptyState.style.display = 'none';
  } else {
    statusDot.classList.remove('ready');
    chatTitle.textContent        = 'Ask anything about your PDF';
    questionInput.disabled       = true;
    sendBtn.disabled             = true;
  }
}

function resetUploadUI() {
  uploadContent.style.display  = 'block';
  uploadProgress.style.display = 'none';
  fileInput.value              = '';
}

/* ── Clear session ───────────────────────────────────── */
async function clearSession() {
  try {
    await fetch('/clear', { method: 'POST' });
  } catch (_) {}

  setReady(false, null, null);
  docInfo.style.display  = 'none';
  uploadContent.style.display = 'block';
  messages.innerHTML = `
    <div class="empty-state" id="emptyState">
      <div class="empty-icon">💬</div>
      <p>Upload a PDF on the left to get started.</p>
      <p class="empty-sub">I'll answer questions based on its content.</p>
    </div>`;
  fileInput.value = '';
}

/* ── Chat ────────────────────────────────────────────── */
function handleKey(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendQuestion();
  }
}

async function sendQuestion() {
  const question = questionInput.value.trim();
  if (!question || !pdfReady) return;

  // Clear input
  questionInput.value  = '';
  autoResize(questionInput);

  // Remove empty state
  const es = document.getElementById('emptyState');
  if (es) es.remove();

  // Append user message
  appendMessage('user', question);

  // Typing indicator
  const typingId = appendTyping();

  sendBtn.disabled    = true;
  questionInput.disabled = true;

  try {
    const res  = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    });
    const data = await res.json();

    removeTyping(typingId);

    if (!res.ok) throw new Error(data.error || 'Something went wrong.');
    appendMessage('bot', data.answer);
  } catch (err) {
    removeTyping(typingId);
    appendMessage('bot', `⚠️ ${err.message}`);
  } finally {
    sendBtn.disabled       = false;
    questionInput.disabled = false;
    questionInput.focus();
  }
}

/* ── Message helpers ─────────────────────────────────── */
function appendMessage(role, text) {
  const wrap  = document.createElement('div');
  wrap.className = `message ${role}`;

  const avatar = document.createElement('div');
  avatar.className = 'avatar';
  avatar.textContent = role === 'user' ? '👤' : '🤖';

  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.innerHTML = formatText(text);

  wrap.appendChild(avatar);
  wrap.appendChild(bubble);
  messages.appendChild(wrap);
  scrollBottom();
  return wrap;
}

function appendTyping() {
  const id   = 'typing-' + Date.now();
  const wrap = document.createElement('div');
  wrap.className = 'message bot';
  wrap.id = id;
  wrap.innerHTML = `
    <div class="avatar">🤖</div>
    <div class="bubble">
      <div class="typing-dots">
        <span></span><span></span><span></span>
      </div>
    </div>`;
  messages.appendChild(wrap);
  scrollBottom();
  return id;
}

function removeTyping(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

/* ── Utilities ───────────────────────────────────────── */
function formatText(text) {
  // Basic markdown-ish formatting
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`(.+?)`/g, '<code>$1</code>')
    .replace(/\n/g, '<br>');
}

function scrollBottom() {
  messages.scrollTop = messages.scrollHeight;
}

function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 140) + 'px';
}
questionInput.addEventListener('input', () => autoResize(questionInput));

function showToast(msg) {
  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.textContent = '⚠️ ' + msg;
  document.body.appendChild(toast);
  setTimeout(() => toast.remove(), 4000);
}

/* ── Clear Pinecone on page unload ───────────────────── */
window.addEventListener('beforeunload', () => {
  // sendBeacon fires even when the tab is closing
  navigator.sendBeacon('/clear');
});
