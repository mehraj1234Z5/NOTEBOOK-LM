/**
 * NotebookLM AI Studio - Frontend Application Logic
 */

// Application State
const state = {
  activeNotebook: null,
  notebooks: [],
  sources: [],
  outputs: [],
  activeSourceType: 'url',
  isGenerating: false,
};

// DOM Elements
const elements = {
  // Connection
  connStatus: document.getElementById('conn-status'),
  connText: document.getElementById('conn-text'),
  currentLlmName: document.getElementById('current-llm-name'),
  activeParserIndicator: document.getElementById('active-parser-indicator'),

  // Notebooks
  notebooksList: document.getElementById('notebooks-list'),
  nbSearchInput: document.getElementById('nb-search-input'),
  btnCreateNbModal: document.getElementById('btn-create-nb-modal'),
  btnRefreshNotebooks: document.getElementById('btn-refresh-notebooks'),
  activeNbTitle: document.getElementById('active-nb-title'),
  activeNbSubtitle: document.getElementById('active-nb-subtitle'),

  // Chat
  chatMessages: document.getElementById('chat-messages'),
  chatForm: document.getElementById('chat-form'),
  chatInput: document.getElementById('chat-input'),
  welcomeCard: document.getElementById('welcome-card'),
  btnSend: document.getElementById('btn-send'),

  // Inspector & Tabs
  inspectorPanel: document.getElementById('inspector-panel'),
  btnToggleInspector: document.getElementById('btn-toggle-inspector'),
  tabBtns: document.querySelectorAll('.tab-btn'),
  tabContents: document.querySelectorAll('.tab-content'),
  sourcesCounter: document.getElementById('sources-counter'),
  sourcesList: document.getElementById('sources-list'),
  btnRefreshSources: document.getElementById('btn-refresh-sources'),

  // Add Source
  typeBtns: document.querySelectorAll('.type-btn'),
  addSourceForm: document.getElementById('add-source-form'),
  sourceUrlInput: document.getElementById('source-url-input'),
  sourceTextInput: document.getElementById('source-text-input'),
  sourceFileInput: document.getElementById('source-file-input'),
  urlGroup: document.getElementById('url-group'),
  textGroup: document.getElementById('text-group'),
  fileGroup: document.getElementById('file-group'),

  // Artifact Studio
  artifactsGrid: document.querySelector('.artifacts-grid'),
  outputsList: document.getElementById('outputs-list'),
  btnRefreshOutputs: document.getElementById('btn-refresh-outputs'),

  // Quick Action Buttons
  btnQuickSummarize: document.getElementById('btn-quick-summarize'),
  btnQuickAddSource: document.getElementById('btn-quick-add-source'),
  btnQuickGenerate: document.getElementById('btn-quick-generate'),
  btnToggleDemo: document.getElementById('btn-toggle-demo'),

  // Modals
  modalCreateNb: document.getElementById('modal-create-nb'),
  formCreateNb: document.getElementById('form-create-nb'),
  newNbTitle: document.getElementById('new-nb-title'),
  modalRenameNb: document.getElementById('modal-rename-nb'),
  formRenameNb: document.getElementById('form-rename-nb'),
  renameCurrentName: document.getElementById('rename-current-name'),
  renameNewTitle: document.getElementById('rename-new-title'),

  // WhatsApp QR Modal
  btnOpenWaModal: document.getElementById('btn-open-wa-modal'),
  modalWhatsappQr: document.getElementById('modal-whatsapp-qr'),
  waQrBox: document.getElementById('wa-qr-box'),
  btnWaDirectLink: document.getElementById('btn-wa-direct-link'),
  waPhoneInput: document.getElementById('wa-phone-input'),
  waPrefillSelect: document.getElementById('wa-prefill-select'),
  btnRefreshWaQr: document.getElementById('btn-refresh-wa-qr'),

  // Toasts
  toastContainer: document.getElementById('toast-container'),
};

// --- Initialization ---
document.addEventListener('DOMContentLoaded', async () => {
  setupEventListeners();
  await checkHealth();
  await loadNotebooks();
  await loadOutputs();
});

// --- Event Listeners Setup ---
function setupEventListeners() {
  // Search filter
  elements.nbSearchInput.addEventListener('input', (e) => {
    filterNotebooks(e.target.value);
  });

  // Keyboard shortcut Ctrl+K
  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
      e.preventDefault();
      elements.nbSearchInput.focus();
    }
  });

  // Refresh buttons
  elements.btnRefreshNotebooks.addEventListener('click', loadNotebooks);
  elements.btnRefreshSources.addEventListener('click', () => {
    if (state.activeNotebook) loadSources(state.activeNotebook.title);
  });
  elements.btnRefreshOutputs.addEventListener('click', loadOutputs);

  // Chat input auto-expand & submit
  elements.chatInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      elements.chatForm.dispatchEvent(new Event('submit'));
    }
  });

  elements.chatInput.addEventListener('input', () => {
    elements.chatInput.style.height = 'auto';
    elements.chatInput.style.height = Math.min(elements.chatInput.scrollHeight, 140) + 'px';
  });

  // Chat form submit
  elements.chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const message = elements.chatInput.value.trim();
    if (!message) return;
    sendChatMessage(message);
    elements.chatInput.value = '';
    elements.chatInput.style.height = 'auto';
  });

  // Suggested prompt chips click
  document.querySelectorAll('.prompt-chip').forEach((chip) => {
    chip.addEventListener('click', () => {
      const prompt = chip.getAttribute('data-prompt');
      sendChatMessage(prompt);
    });
  });

  // Quick Action Pills
  document.querySelectorAll('.pill-btn').forEach((pill) => {
    pill.addEventListener('click', () => {
      const action = pill.getAttribute('data-action');
      handleQuickPill(action);
    });
  });

  // Quick Header Buttons
  elements.btnQuickSummarize.addEventListener('click', () => {
    if (state.activeNotebook) {
      sendChatMessage(`Summarize ${state.activeNotebook.title}`);
    } else {
      sendChatMessage("Show my notebooks");
    }
  });

  elements.btnQuickAddSource.addEventListener('click', () => {
    switchTab('tab-sources');
    elements.sourceUrlInput.focus();
  });

  elements.btnQuickGenerate.addEventListener('click', () => {
    switchTab('tab-artifacts');
  });

  elements.btnToggleDemo.addEventListener('click', runDemoSequence);

  // Inspector toggle
  elements.btnToggleInspector.addEventListener('click', () => {
    elements.inspectorPanel.classList.toggle('collapsed');
  });

  // Tabs switching
  elements.tabBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      switchTab(btn.getAttribute('data-tab'));
    });
  });

  // Add source type switching
  elements.typeBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      elements.typeBtns.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      const type = btn.getAttribute('data-type');
      state.activeSourceType = type;

      elements.urlGroup.classList.toggle('hidden', type !== 'url' && type !== 'youtube');
      elements.textGroup.classList.toggle('hidden', type !== 'text');
      elements.fileGroup.classList.toggle('hidden', type !== 'file');

      if (type === 'youtube') {
        elements.sourceUrlInput.placeholder = 'https://www.youtube.com/watch?v=...';
      } else if (type === 'url') {
        elements.sourceUrlInput.placeholder = 'https://en.wikipedia.org/wiki/...';
      }
    });
  });

  // Add Source Form Submit
  elements.addSourceForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!state.activeNotebook) {
      showToast('Please select or create a notebook first.', 'error');
      return;
    }

    const type = state.activeSourceType;
    if (type === 'url' || type === 'youtube') {
      const url = elements.sourceUrlInput.value.trim();
      if (!url) return;
      await handleAddSource(state.activeNotebook.title, type, url);
      elements.sourceUrlInput.value = '';
    } else if (type === 'text') {
      const text = elements.sourceTextInput.value.trim();
      if (!text) return;
      await handleAddSource(state.activeNotebook.title, 'text', text);
      elements.sourceTextInput.value = '';
    } else if (type === 'file') {
      const file = elements.sourceFileInput.files[0];
      if (!file) return;
      await handleUploadFile(state.activeNotebook.title, file);
      elements.sourceFileInput.value = '';
    }
  });

  // Artifact Studio Buttons
  document.querySelectorAll('.btn-gen').forEach((btn) => {
    btn.addEventListener('click', () => {
      const type = btn.getAttribute('data-type');
      if (!state.activeNotebook) {
        showToast('Please select a notebook first.', 'error');
        return;
      }
      handleGenerateArtifact(state.activeNotebook.title, type, btn);
    });
  });

  document.querySelectorAll('.btn-dl').forEach((btn) => {
    btn.addEventListener('click', () => {
      const type = btn.getAttribute('data-type');
      if (!state.activeNotebook) {
        showToast('Please select a notebook first.', 'error');
        return;
      }
      handleDownloadArtifact(state.activeNotebook.title, type, btn);
    });
  });

  // Modals Setup
  elements.btnCreateNbModal.addEventListener('click', () => {
    openModal('modal-create-nb');
    elements.newNbTitle.focus();
  });

  elements.formCreateNb.addEventListener('submit', async (e) => {
    e.preventDefault();
    const title = elements.newNbTitle.value.trim();
    if (!title) return;
    await handleCreateNotebook(title);
    elements.newNbTitle.value = '';
    closeModal('modal-create-nb');
  });

  elements.formRenameNb.addEventListener('submit', async (e) => {
    e.preventDefault();
    const oldTitle = elements.renameCurrentName.value;
    const newTitle = elements.renameNewTitle.value.trim();
    if (!oldTitle || !newTitle) return;
    await handleRenameNotebook(oldTitle, newTitle);
    closeModal('modal-rename-nb');
  });

  document.querySelectorAll('.modal-close').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.getAttribute('data-close');
      closeModal(target);
    });
  });

  document.querySelectorAll('.modal-backdrop').forEach((backdrop) => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) backdrop.classList.remove('open');
    });
  });

  // WhatsApp QR Code Modal Listeners
  if (elements.btnOpenWaModal) {
    elements.btnOpenWaModal.addEventListener('click', () => {
      openModal('modal-whatsapp-qr');
      loadWhatsAppQr();
    });
  }

  if (elements.btnRefreshWaQr) {
    elements.btnRefreshWaQr.addEventListener('click', loadWhatsAppQr);
  }

  if (elements.waPrefillSelect) {
    elements.waPrefillSelect.addEventListener('change', loadWhatsAppQr);
  }

  if (elements.waPhoneInput) {
    elements.waPhoneInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        loadWhatsAppQr();
      }
    });
  }
}

async function loadWhatsAppQr() {
  try {
    if (!elements.waQrBox) return;
    elements.waQrBox.innerHTML = '<div class="loading-placeholder">Generating QR code...</div>';
    
    const phone = elements.waPhoneInput ? elements.waPhoneInput.value.trim() : '';
    let text = elements.waPrefillSelect ? elements.waPrefillSelect.value : 'Hi';
    if (text === 'Summarize active notebook' && state.activeNotebook) {
      text = `Summarize ${state.activeNotebook.title}`;
    }

    const params = new URLSearchParams();
    if (phone) params.append('phone', phone);
    if (text) params.append('text', text);

    const res = await fetch(`/api/whatsapp/qr?${params.toString()}`);
    const data = await res.json();

    if (data.bridge_status === 'connected') {
      elements.waQrBox.innerHTML = `
        <div style="text-align: center; padding: 1.5rem; background: rgba(37, 211, 102, 0.12); border: 1px solid var(--accent-wa); border-radius: 12px;">
          <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">📱✅</div>
          <strong style="color: var(--accent-wa); font-size: 1.1rem;">Personal WhatsApp Connected!</strong>
          <p style="margin: 0.5rem 0 0; font-size: 0.85rem; color: var(--text-secondary);">
            Account: <strong>${escapeHtml(data.bridge_user?.name || 'Your Account')}</strong><br>
            Your assistant is actively listening and auto-answering messages on WhatsApp!
          </p>
        </div>
      `;
      if (elements.btnWaDirectLink) {
        elements.btnWaDirectLink.textContent = '🟢 Connected & Auto-Replying';
        elements.btnWaDirectLink.href = 'https://web.whatsapp.com';
      }
    } else if (data.bridge_qr) {
      // Live Personal Account Linked Device QR Code
      elements.waQrBox.innerHTML = `<img src="${data.bridge_qr}" alt="WhatsApp Web Linked Device QR Code" />`;
      if (elements.btnWaDirectLink) {
        elements.btnWaDirectLink.textContent = '📱 Open WhatsApp & Scan Linked Device';
        elements.btnWaDirectLink.href = 'https://web.whatsapp.com';
      }
    } else if (data.qr_data_url) {
      elements.waQrBox.innerHTML = `<img src="${data.qr_data_url}" alt="WhatsApp QR Code" />`;
      if (elements.btnWaDirectLink) {
        elements.btnWaDirectLink.textContent = '💬 Open in WhatsApp';
        elements.btnWaDirectLink.href = data.whatsapp_url;
      }
      if (data.phone_number && data.phone_number !== 'Not configured' && elements.waPhoneInput && !elements.waPhoneInput.value) {
        elements.waPhoneInput.placeholder = `Configured: ${data.phone_number}`;
      }
    } else {
      elements.waQrBox.innerHTML = '<div class="empty-state-card error">Failed to generate QR code</div>';
    }
  } catch (err) {
    if (elements.waQrBox) {
      elements.waQrBox.innerHTML = '<div class="empty-state-card error">Failed to connect to QR service</div>';
    }
  }
}

// --- API Calls & Handlers ---

async function checkHealth() {
  try {
    const res = await fetch('/api/status');
    const data = await res.json();
    elements.connStatus.classList.remove('offline', 'sandbox');
    if (data.status === 'online') {
      elements.connText.textContent = 'Live Sync';
      elements.connStatus.title = 'Connected to Live Google NotebookLM';
    } else if (data.status === 'sandbox') {
      elements.connStatus.classList.add('sandbox');
      elements.connText.textContent = 'Sandbox UI';
      elements.connStatus.title = 'Interactive Studio Mode';
    } else {
      elements.connStatus.classList.add('offline');
      elements.connText.textContent = 'Offline';
    }
    if (data.llm_model) {
      elements.currentLlmName.textContent = data.llm_model.split('/')[1] || data.llm_model;
    }
  } catch (err) {
    elements.connStatus.classList.add('offline');
    elements.connText.textContent = 'Offline';
  }
}

async function loadNotebooks() {
  try {
    elements.notebooksList.innerHTML = '<div class="loading-placeholder">Loading notebooks...</div>';
    const res = await fetch('/api/notebooks');
    const data = await res.json();
    state.notebooks = data.notebooks || [];
    renderNotebooksList(state.notebooks);

    // If active notebook not set, select the first one
    if (state.notebooks.length > 0 && !state.activeNotebook) {
      selectNotebook(state.notebooks[0]);
    }
  } catch (err) {
    elements.notebooksList.innerHTML = '<div class="loading-placeholder error">Failed to load notebooks.</div>';
    showToast('Failed to load notebooks from NotebookLM.', 'error');
  }
}

function renderNotebooksList(notebooks) {
  if (notebooks.length === 0) {
    elements.notebooksList.innerHTML = '<div class="empty-state-card">No notebooks found. Click "+ New Notebook" to create one.</div>';
    return;
  }

  elements.notebooksList.innerHTML = '';
  notebooks.forEach((nb) => {
    const item = document.createElement('div');
    item.className = 'notebook-item' + (state.activeNotebook && state.activeNotebook.id === nb.id ? ' active' : '');
    item.setAttribute('data-id', nb.id);
    
    item.innerHTML = `
      <div class="nb-item-content">
        <span class="nb-item-icon">📓</span>
        <span class="nb-item-title" title="${escapeHtml(nb.title)}">${escapeHtml(nb.title)}</span>
      </div>
      <div class="nb-item-meta">
        <span class="nb-source-badge">${nb.sources_count || 0}</span>
        <div class="nb-item-actions">
          <button class="btn-icon btn-rename-nb" title="Rename Notebook">✏️</button>
          <button class="btn-icon btn-del-nb" title="Delete Notebook">🗑️</button>
        </div>
      </div>
    `;

    item.addEventListener('click', (e) => {
      if (e.target.closest('.btn-rename-nb') || e.target.closest('.btn-del-nb')) return;
      selectNotebook(nb);
    });

    item.querySelector('.btn-rename-nb').addEventListener('click', (e) => {
      e.stopPropagation();
      elements.renameCurrentName.value = nb.title;
      elements.renameNewTitle.value = nb.title;
      openModal('modal-rename-nb');
      elements.renameNewTitle.focus();
    });

    item.querySelector('.btn-del-nb').addEventListener('click', async (e) => {
      e.stopPropagation();
      if (confirm(`Are you sure you want to delete notebook "${nb.title}"?`)) {
        await handleDeleteNotebook(nb.title);
      }
    });

    elements.notebooksList.appendChild(item);
  });
}

function filterNotebooks(query) {
  const q = query.toLowerCase().trim();
  const filtered = state.notebooks.filter((nb) => nb.title.toLowerCase().includes(q));
  renderNotebooksList(filtered);
}

function selectNotebook(nb) {
  state.activeNotebook = nb;
  elements.activeNbTitle.textContent = nb.title;
  elements.activeNbSubtitle.textContent = `ID: ${nb.id} | Sources: ${nb.sources_count || 0}`;

  document.querySelectorAll('.notebook-item').forEach((el) => {
    el.classList.toggle('active', el.getAttribute('data-id') === nb.id);
  });

  loadSources(nb.title);
}

async function handleCreateNotebook(title) {
  try {
    showToast(`Creating notebook "${title}"...`, 'info');
    const res = await fetch('/api/notebooks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    });
    const data = await res.json();
    if (res.ok) {
      showToast(`Created notebook "${title}" successfully!`, 'success');
      await loadNotebooks();
      const created = state.notebooks.find((n) => n.title === title) || data.notebook;
      if (created) selectNotebook(created);
    } else {
      showToast(data.detail || 'Failed to create notebook.', 'error');
    }
  } catch (err) {
    showToast(`Error creating notebook: ${err.message}`, 'error');
  }
}

async function handleRenameNotebook(oldTitle, newTitle) {
  try {
    showToast(`Renaming "${oldTitle}"...`, 'info');
    const res = await fetch('/api/notebooks/rename', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ notebook_name: oldTitle, new_name: newTitle }),
    });
    const data = await res.json();
    if (res.ok) {
      showToast(`Renamed to "${newTitle}"!`, 'success');
      await loadNotebooks();
    } else {
      showToast(data.detail || 'Failed to rename notebook.', 'error');
    }
  } catch (err) {
    showToast(`Error renaming: ${err.message}`, 'error');
  }
}

async function handleDeleteNotebook(title) {
  try {
    showToast(`Deleting notebook "${title}"...`, 'info');
    const res = await fetch(`/api/notebooks/${encodeURIComponent(title)}`, {
      method: 'DELETE',
    });
    if (res.ok) {
      showToast(`Deleted "${title}".`, 'success');
      if (state.activeNotebook && state.activeNotebook.title === title) {
        state.activeNotebook = null;
        elements.activeNbTitle.textContent = 'Global Assistant';
        elements.activeNbSubtitle.textContent = 'Type commands or ask questions across sources';
      }
      await loadNotebooks();
    } else {
      const data = await res.json();
      showToast(data.detail || 'Failed to delete notebook.', 'error');
    }
  } catch (err) {
    showToast(`Error deleting notebook: ${err.message}`, 'error');
  }
}

async function loadSources(nbTitle) {
  try {
    elements.sourcesList.innerHTML = '<div class="loading-placeholder">Loading sources...</div>';
    const res = await fetch(`/api/notebooks/${encodeURIComponent(nbTitle)}/sources`);
    const data = await res.json();
    state.sources = data.sources || [];
    elements.sourcesCounter.textContent = state.sources.length;

    if (state.sources.length === 0) {
      elements.sourcesList.innerHTML = '<div class="empty-state-card">No sources added yet. Paste a URL or upload a file above.</div>';
      return;
    }

    elements.sourcesList.innerHTML = '';
    state.sources.forEach((s) => {
      const item = document.createElement('div');
      item.className = 'source-item';
      item.innerHTML = `
        <div class="source-info">
          <div class="source-title" title="${escapeHtml(s.title)}">${escapeHtml(s.title)}</div>
          <div class="source-meta">
            <span class="source-status ${s.status.toLowerCase().includes('ready') ? 'ready' : 'processing'}">${escapeHtml(s.status)}</span>
            ${s.word_count ? `<span>${s.word_count} words</span>` : ''}
          </div>
        </div>
        <button class="btn-icon btn-del-source" title="Delete Source">🗑️</button>
      `;

      item.querySelector('.btn-del-source').addEventListener('click', async () => {
        if (confirm(`Remove source "${s.title}"?`)) {
          await handleDeleteSource(nbTitle, s.id || s.title);
        }
      });

      elements.sourcesList.appendChild(item);
    });
  } catch (err) {
    elements.sourcesList.innerHTML = '<div class="empty-state-card error">Failed to load sources.</div>';
  }
}

async function handleAddSource(nbTitle, type, input) {
  try {
    showToast(`Adding ${type} source to "${nbTitle}"...`, 'info');
    const res = await fetch(`/api/notebooks/${encodeURIComponent(nbTitle)}/sources`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ source_type: type, source_input: input }),
    });
    const data = await res.json();
    if (res.ok) {
      showToast(`Source added to "${nbTitle}"!`, 'success');
      await loadSources(nbTitle);
      await loadNotebooks();
    } else {
      showToast(data.detail || 'Failed to add source.', 'error');
    }
  } catch (err) {
    showToast(`Error adding source: ${err.message}`, 'error');
  }
}

async function handleUploadFile(nbTitle, file) {
  try {
    showToast(`Uploading ${file.name} to "${nbTitle}"...`, 'info');
    const formData = new FormData();
    formData.append('file', file);

    const res = await fetch(`/api/notebooks/${encodeURIComponent(nbTitle)}/upload-file`, {
      method: 'POST',
      body: formData,
    });
    const data = await res.json();
    if (res.ok) {
      showToast(`File "${file.name}" uploaded and ingested!`, 'success');
      await loadSources(nbTitle);
      await loadNotebooks();
    } else {
      showToast(data.detail || 'Failed to upload file.', 'error');
    }
  } catch (err) {
    showToast(`Error uploading file: ${err.message}`, 'error');
  }
}

async function handleDeleteSource(nbTitle, sourceId) {
  try {
    const res = await fetch(`/api/notebooks/${encodeURIComponent(nbTitle)}/sources/${encodeURIComponent(sourceId)}`, {
      method: 'DELETE',
    });
    if (res.ok) {
      showToast('Source removed.', 'success');
      await loadSources(nbTitle);
      await loadNotebooks();
    } else {
      const data = await res.json();
      showToast(data.detail || 'Failed to remove source.', 'error');
    }
  } catch (err) {
    showToast(`Error deleting source: ${err.message}`, 'error');
  }
}

// --- Chat Handling ---

async function sendChatMessage(message) {
  if (elements.welcomeCard) elements.welcomeCard.style.display = 'none';

  // 1. Render User message bubble
  appendMessage('user', message);

  // 2. Render Loading placeholder for Bot
  const botMsgElement = appendMessage('bot', '<span class="loading-dots">NotebookLM is thinking...</span>', 'loading');

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message,
        active_notebook: state.activeNotebook ? state.activeNotebook.title : null,
      }),
    });

    const data = await res.json();
    if (res.ok) {
      updateMessage(botMsgElement, data.response, data.parser_used || 'AI');
      // If action modified notebooks or sources, auto-refresh
      if (['create_notebook', 'delete_notebook', 'rename_notebook'].includes(data.action)) {
        await loadNotebooks();
      } else if (['add_source', 'delete_source'].includes(data.action) && state.activeNotebook) {
        await loadSources(state.activeNotebook.title);
        await loadNotebooks();
      }
    } else {
      updateMessage(botMsgElement, `Error: ${data.detail || 'Failed to process request.'}`, 'Error');
    }
  } catch (err) {
    updateMessage(botMsgElement, `Connection error: ${err.message}`, 'Error');
  }
}

function appendMessage(sender, text, parserBadge = null) {
  const row = document.createElement('div');
  row.className = `message-row ${sender === 'user' ? 'user-msg' : 'bot-msg'}`;

  const avatar = document.createElement('div');
  avatar.className = `msg-avatar ${sender === 'user' ? 'user-avatar' : 'bot-avatar'}`;
  avatar.textContent = sender === 'user' ? 'U' : 'AI';

  const bubble = document.createElement('div');
  bubble.className = 'msg-bubble';
  bubble.innerHTML = sender === 'user' ? escapeHtml(text) : formatMarkdown(text);

  if (sender === 'bot') {
    const meta = document.createElement('div');
    meta.className = 'msg-meta';
    meta.innerHTML = `
      <span>${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
      ${parserBadge ? `<span class="parser-badge">${escapeHtml(parserBadge)}</span>` : ''}
    `;
    bubble.appendChild(meta);
  }

  row.appendChild(avatar);
  row.appendChild(bubble);
  elements.chatMessages.appendChild(row);
  elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;

  return row;
}

function updateMessage(rowElement, text, parserBadge = 'AI') {
  const bubble = rowElement.querySelector('.msg-bubble');
  bubble.innerHTML = formatMarkdown(text);

  const meta = document.createElement('div');
  meta.className = 'msg-meta';
  meta.innerHTML = `
    <span>${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
    <span class="parser-badge">${escapeHtml(parserBadge)}</span>
  `;
  bubble.appendChild(meta);
  elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
}

// --- Artifact Generation & Downloads ---

async function handleGenerateArtifact(nbTitle, type, btnElement) {
  const origText = btnElement.textContent;
  btnElement.textContent = 'Generating...';
  btnElement.disabled = true;

  try {
    showToast(`Generating ${type} for "${nbTitle}"...`, 'info');
    const res = await fetch(`/api/notebooks/${encodeURIComponent(nbTitle)}/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ artifact_type: type }),
    });
    const data = await res.json();
    if (res.ok) {
      showToast(`Generated ${type} on NotebookLM! Click Download when ready.`, 'success');
      sendChatMessage(`Generate ${type} for ${nbTitle}`);
    } else {
      showToast(data.detail || `Failed to generate ${type}.`, 'error');
    }
  } catch (err) {
    showToast(`Error generating ${type}: ${err.message}`, 'error');
  } finally {
    btnElement.textContent = origText;
    btnElement.disabled = false;
  }
}

async function handleDownloadArtifact(nbTitle, type, btnElement) {
  const origText = btnElement.textContent;
  btnElement.textContent = '⏳';
  btnElement.disabled = true;

  try {
    showToast(`Downloading ${type} for "${nbTitle}"...`, 'info');
    const res = await fetch(`/api/notebooks/${encodeURIComponent(nbTitle)}/download`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ artifact_type: type }),
    });
    const data = await res.json();
    if (res.ok) {
      showToast(`Downloaded to: ${data.saved_path}`, 'success');
      await loadOutputs();
      switchTab('tab-downloads');
    } else {
      showToast(data.detail || `Artifact ${type} not ready yet. Please wait for NotebookLM.`, 'error');
    }
  } catch (err) {
    showToast(`Error downloading: ${err.message}`, 'error');
  } finally {
    btnElement.textContent = origText;
    btnElement.disabled = false;
  }
}

async function loadOutputs() {
  try {
    const res = await fetch('/api/outputs');
    const data = await res.json();
    state.outputs = data.outputs || [];

    if (state.outputs.length === 0) {
      elements.outputsList.innerHTML = '<div class="empty-state-card">No exported artifacts downloaded yet. Generate and click download.</div>';
      return;
    }

    elements.outputsList.innerHTML = '';
    state.outputs.forEach((file) => {
      const item = document.createElement('div');
      item.className = 'output-item';
      item.innerHTML = `
        <div>
          <div class="output-title">${escapeHtml(file.name)}</div>
          <div class="output-meta">${escapeHtml(file.type)} &bull; ${(file.size_bytes / 1024).toFixed(1)} KB</div>
        </div>
        <span class="source-status ready">Saved</span>
      `;
      elements.outputsList.appendChild(item);
    });
  } catch (err) {
    elements.outputsList.innerHTML = '<div class="empty-state-card error">Failed to scan outputs.</div>';
  }
}

// --- Quick Helpers ---

function handleQuickPill(action) {
  if (action === 'list_notebooks') {
    sendChatMessage('Show my notebooks');
  } else if (action === 'summarize') {
    if (state.activeNotebook) sendChatMessage(`Summarize ${state.activeNotebook.title}`);
    else sendChatMessage('Show my notebooks');
  } else if (action === 'list_sources') {
    if (state.activeNotebook) sendChatMessage(`List sources in ${state.activeNotebook.title}`);
    else sendChatMessage('Show my notebooks');
  } else if (action === 'generate_report') {
    if (state.activeNotebook) sendChatMessage(`Generate report for ${state.activeNotebook.title}`);
    else showToast('Select a notebook first', 'info');
  } else if (action === 'generate_quiz') {
    if (state.activeNotebook) sendChatMessage(`Generate quiz for ${state.activeNotebook.title}`);
    else showToast('Select a notebook first', 'info');
  } else if (action === 'help') {
    sendChatMessage('help');
  }
}

function runDemoSequence() {
  sendChatMessage("Show my notebooks");
}

function switchTab(tabId) {
  elements.tabBtns.forEach((b) => b.classList.toggle('active', b.getAttribute('data-tab') === tabId));
  elements.tabContents.forEach((c) => c.classList.toggle('active', c.id === tabId));
}

function openModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add('open');
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove('open');
}

window.openModal = openModal;
window.closeModal = closeModal;
window.openWhatsAppModal = function () {
  openModal('modal-whatsapp-qr');
  loadWhatsAppQr();
};
window.loadWhatsAppQr = loadWhatsAppQr;

function showToast(message, type = 'info') {
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.textContent = message;
  elements.toastContainer.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(30px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function formatMarkdown(text) {
  if (!text) return '';
  let html = escapeHtml(text);

  // Bold & Italic
  html = html.replace(/\*\*\*(.*?)\*\*\*/g, '<strong><em>$1</em></strong>');
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');

  // Headings
  html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
  html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
  html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');

  // Citations [1], [2], [1-3]
  html = html.replace(/\[(\d+(?:-\d+)?(?:,\s*\d+)*)\]/g, '<span class="citation-tag">[$1]</span>');

  // Code blocks & Inline code
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');

  // Bullet points
  html = html.replace(/^\s*[\*•-]\s+(.*)$/gim, '<li>$1</li>');
  html = html.replace(/(<li>.*<\/li>)/gims, '<ul>$1</ul>');

  // Paragraph line breaks
  html = html.replace(/\n\n+/g, '</p><p>');
  html = html.replace(/\n/g, '<br>');

  return `<p>${html}</p>`;
}

// --- WhatsApp Simulator Interactions ---

window.switchWaTab = function(tabName) {
  const paneQr = document.getElementById('pane-wa-qr');
  const paneSim = document.getElementById('pane-wa-sim');
  const btnQr = document.getElementById('btn-tab-wa-qr');
  const btnSim = document.getElementById('btn-tab-wa-sim');

  if (tabName === 'qr') {
    if (paneQr) paneQr.style.display = 'block';
    if (paneSim) paneSim.style.display = 'none';
    if (btnQr) btnQr.classList.add('active');
    if (btnSim) btnSim.classList.remove('active');
  } else if (tabName === 'sim') {
    if (paneQr) paneQr.style.display = 'none';
    if (paneSim) paneSim.style.display = 'block';
    if (btnQr) btnQr.classList.remove('active');
    if (btnSim) btnSim.classList.add('active');
    const input = document.getElementById('wa-sim-input');
    if (input) input.focus();
  }
};

window.sendSimWhatsApp = async function(text) {
  if (!text || !text.trim()) return;
  const simFeed = document.getElementById('wa-sim-messages');
  if (!simFeed) return;

  const userTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  // Append outgoing user bubble
  const userBubble = document.createElement('div');
  userBubble.className = 'wa-bubble wa-bubble-outgoing';
  userBubble.innerHTML = `
    <div class="wa-bubble-text">${escapeHtml(text)}</div>
    <span class="wa-msg-time">${userTime} ✓✓</span>
  `;
  simFeed.appendChild(userBubble);
  simFeed.scrollTop = simFeed.scrollHeight;

  // Append typing indicator bubble
  const typingBubble = document.createElement('div');
  typingBubble.className = 'wa-bubble wa-bubble-incoming';
  typingBubble.innerHTML = `<div class="wa-bubble-text"><em>typing...</em></div>`;
  simFeed.appendChild(typingBubble);
  simFeed.scrollTop = simFeed.scrollHeight;

  try {
    const res = await fetch('/api/whatsapp/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: text.trim(),
        phone: '+15551002001',
        name: 'Web Simulator User',
      }),
    });
    const data = await res.json();
    typingBubble.remove();

    const botTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    const botBubble = document.createElement('div');
    botBubble.className = 'wa-bubble wa-bubble-incoming';

    let formattedText = escapeHtml(data.reply_text || 'Message processed')
      .replace(/\*(.*?)\*/g, '<strong>$1</strong>')
      .replace(/_(.*?)_/g, '<em>$1</em>')
      .replace(/\n/g, '<br>');

    botBubble.innerHTML = `
      <div class="wa-bubble-text">${formattedText}</div>
      <span class="wa-msg-time">${botTime}</span>
    `;
    simFeed.appendChild(botBubble);
    simFeed.scrollTop = simFeed.scrollHeight;

    // Refresh notebooks & outputs in background if a notebook action occurred
    await loadNotebooks();
  } catch (err) {
    typingBubble.remove();
    const botTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    const errBubble = document.createElement('div');
    errBubble.className = 'wa-bubble wa-bubble-incoming';
    errBubble.innerHTML = `
      <div class="wa-bubble-text">❌ *Connection Error:* Unable to reach local assistant service.</div>
      <span class="wa-msg-time">${botTime}</span>
    `;
    simFeed.appendChild(errBubble);
    simFeed.scrollTop = simFeed.scrollHeight;
  }
};

window.submitSimWhatsApp = function() {
  const input = document.getElementById('wa-sim-input');
  if (!input) return;
  const val = input.value;
  if (!val.trim()) return;
  input.value = '';
  window.sendSimWhatsApp(val);
};

