/* /static/js/chatbot/maestro.js 
   Maestro Chat — production JS with modern chat bubble UI
   - Works with templates/chatbot/maestro.html (extending base/main.html)
   - Persona-aware requests
   - File attach (button + drag & drop), preview, remove
   - Enter to send; Shift+Enter for newline
   - Dynamic send button styling based on textarea content
   - CSP safe (no inline JS)
   - Modern chat bubble design with animations
*/

(function () {
  'use strict';

  // --------- DOM: Safe getters ---------
  const $ = (sel, root = document) => root.querySelector(sel);

  // Container: allows template to specify endpoint/persona via data-attrs
  const appRoot =
    $('#maestro-app') ||
    $('#chat-app') || // legacy id from original file
    document.body;

  // Dynamic endpoint with robust default + legacy failover
  const DEFAULT_PRIMARY = '/api/v1/maestro/respond';
  const DEFAULT_LEGACY  = '/api/v1/chatbot/maestro/respond';

  const configuredAttr = appRoot?.getAttribute('data-send-url');
  const configured = configuredAttr && configuredAttr.trim() ? configuredAttr.trim() : '';

  // Primary send URL (template-provided or default modern path)
  let SEND_URL = configured || DEFAULT_PRIMARY;

  // Build a small candidate list for automatic failover on 404
  const FALLBACK_URL = SEND_URL.includes('/chatbot/') ? DEFAULT_PRIMARY : DEFAULT_LEGACY;
  const URL_CANDIDATES = [SEND_URL];
  if (!URL_CANDIDATES.includes(FALLBACK_URL)) URL_CANDIDATES.push(FALLBACK_URL);

  // CSRF (from base/main.html meta)
  const CSRF_TOKEN = $('meta[name="csrf-token"]')?.getAttribute('content') || '';

  // Elements (legacy IDs preserved for BC)
  const els = {
    clearBtn:        $('#clear-chat'),
    messageDisplay:  $('#message-display'),
    chatContainer:   $('#chat-container'),
    emptyState:      $('#chat-empty-state'),
    dropZone:        $('#drop-zone'),
    preview:         $('#file-preview'),
    previewName:     $('#file-name'),
    previewSize:     $('#file-size'),
    removeFileBtn:   $('#remove-file'),
    fileInput:       $('#file-input'),
    fileUploadBtn:   $('#file-upload-btn'),
    composerForm:    $('#composer'),
    input:           $('#user-input'),
    sendBtn:         $('#send-btn'),
    personaSelect:   $('#persona-select'),
    personaForm:     $('#persona-form'),
    modelSelect:     $('#model-select'),
    statusRegion:    $('#maestro-status'),
    providerSelect:  $('#provider-select'),
  };

  // Validate required UI
  if (!els.messageDisplay || !els.input || !els.sendBtn) {
    console.error('Maestro: required chat elements not found.');
    return;
  }

  // --------- State ---------
  let selectedFile = null;
  let isSending = false;
  let typingIndicatorElement = null;

  // Allowed attachments
  const ALLOWED_TYPES = new Set([
    'application/pdf',
    'text/plain',
    'image/jpeg',
    'image/png',
  ]);
  const MAX_SIZE_BYTES = 5 * 1024 * 1024; // 5MB

  // --------- Utilities ---------
  function setBusy(busy) {
    isSending = !!busy;
    if (els.chatContainer) {
      els.chatContainer.setAttribute('aria-busy', String(busy));
    }
    if (els.sendBtn) {
      els.sendBtn.disabled = !!busy;
      els.sendBtn.setAttribute('aria-disabled', String(busy));
    }
    if (els.input) {
      els.input.disabled = !!busy;
    }
  }

  function announce(msg) {
    if (els.statusRegion) {
      els.statusRegion.textContent = msg;
    }
  }

  function readableSize(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  function scrollToBottom(smooth = true) {
    if (!els.chatContainer) return;
    const scrollOptions = smooth ? { behavior: 'smooth', block: 'end' } : { block: 'end' };
    
    // Scroll the container itself
    els.chatContainer.scrollTop = els.chatContainer.scrollHeight;
    
    // Also try to scroll the last message into view
    const lastMessage = els.messageDisplay?.lastElementChild;
    if (lastMessage && lastMessage.scrollIntoView) {
      try {
        lastMessage.scrollIntoView(scrollOptions);
      } catch (e) {
        // Fallback if scrollIntoView fails
        els.chatContainer.scrollTop = els.chatContainer.scrollHeight;
      }
    }
  }

  function nowClock() {
    try {
      return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: true });
    } catch {
      return '';
    }
  }

  function currentPersona() {
    if (!els.personaSelect) return '';
    const v = els.personaSelect.value || '';
    return v.trim();
  }

  function currentProvider() {
    if (!els.providerSelect) return '';
    const v = els.providerSelect.value || '';
    return v.trim();
  }

  function currentModel() {
    if (!els.modelSelect) return '';
    const v = els.modelSelect.value || '';
    return v.trim();
  }

  function fileAllowed(file) {
    if (!file) return false;
    if (!ALLOWED_TYPES.has(file.type)) {
      alert('Unsupported file type. Please use PDF, TXT, JPG, or PNG.');
      return false;
    }
    if (file.size > MAX_SIZE_BYTES) {
      alert('File size exceeds 5MB limit.');
      return false;
    }
    return true;
  }

  function hideEmptyState() {
    if (els.emptyState) {
      els.emptyState.style.display = 'none';
    }
  }

  function showEmptyState() {
    if (els.emptyState && els.messageDisplay) {
      // Only show if there are no messages
      const hasMessages = els.messageDisplay.querySelector('.message-container');
      if (!hasMessages) {
        els.emptyState.style.display = 'flex';
      }
    }
  }

  // --------- Auto-Expanding Textarea ---------
  function autoExpandTextarea() {
    if (!els.input) return;

    // Reset height to auto to get the correct scrollHeight
    els.input.style.height = 'auto';

    // Set new height based on scrollHeight
    const newHeight = Math.min(els.input.scrollHeight, 200); // Max 200px
    els.input.style.height = newHeight + 'px';
  }

  // --------- Send Button Styling Logic ---------
  function updateSendButtonStyle() {
    if (!els.sendBtn || !els.input) return;

    const hasText = (els.input.value || '').trim().length > 0;

    if (hasText) {
      // Active state: blue button with white text
      els.sendBtn.className = 'shrink-0 inline-flex items-center justify-center rounded-md border bg-blue-600 border-blue-600 text-white font-medium px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 hover:bg-blue-700 transition-all';
      els.sendBtn.disabled = false;
    } else {
      // Disabled state: gray button
      els.sendBtn.className = 'shrink-0 inline-flex items-center justify-center rounded-md border bg-slate-200 border-slate-200 text-slate-400 px-4 py-2 text-sm focus:outline-none opacity-50 cursor-not-allowed';
      els.sendBtn.disabled = true;
    }
  }

  // --------- File attach / preview ---------
  function handleFileSelect(ev) {
    const file = ev?.target?.files?.[0];
    if (!file) return;

    if (!fileAllowed(file)) return;

    selectedFile = file;
    if (els.previewName) {
      els.previewName.textContent = file.name;
    }
    if (els.previewSize) {
      els.previewSize.textContent = `${file.type || 'unknown'} • ${readableSize(file.size)}`;
    }
    if (els.preview) {
      els.preview.classList.remove('hidden');
    }
    announce('File attached: ' + file.name);
  }

  function removeFile() {
    selectedFile = null;
    if (els.fileInput) els.fileInput.value = '';
    if (els.preview) {
      els.preview.classList.add('hidden');
    }
    announce('File removed.');
  }

  // Drag & drop
  function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
  }
  
  function highlight() {
    if (els.dropZone) {
      els.dropZone.classList.remove('hidden');
      els.dropZone.classList.add('is-dragover');
    }
  }
  
  function unhighlight() {
    if (els.dropZone) {
      els.dropZone.classList.add('hidden');
      els.dropZone.classList.remove('is-dragover');
    }
  }
  
  function handleDrop(e) {
    const dt = e.dataTransfer;
    const file = dt?.files?.[0];
    if (!file) return;
    if (!fileAllowed(file)) return;
    
    selectedFile = file;
    if (els.previewName) {
      els.previewName.textContent = file.name;
    }
    if (els.previewSize) {
      els.previewSize.textContent = `${file.type || 'unknown'} • ${readableSize(file.size)}`;
    }
    if (els.preview) {
      els.preview.classList.remove('hidden');
    }
    announce('File attached via drag-and-drop: ' + file.name);
  }

  // --------- Messages UI ---------
  
  /**
   * Create a typing indicator for bot messages
   */
  function showTypingIndicator() {
    if (typingIndicatorElement) return; // Already showing
    
    hideEmptyState();
    
    const container = document.createElement('div');
    container.className = 'message-container bot-container';
    container.setAttribute('data-typing-indicator', 'true');
    
    // Optional: Add avatar
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar bot-avatar';
    avatar.textContent = 'M';
    avatar.setAttribute('aria-hidden', 'true');
    
    const wrapper = document.createElement('div');
    wrapper.className = 'message-bubble-wrapper';
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble bot-message';
    
    const typing = document.createElement('div');
    typing.className = 'bot-typing';
    typing.setAttribute('aria-label', 'Maestro is typing');
    
    // Create three dots
    for (let i = 0; i < 3; i++) {
      const dot = document.createElement('span');
      typing.appendChild(dot);
    }
    
    bubble.appendChild(typing);
    wrapper.appendChild(bubble);
    container.appendChild(avatar);
    container.appendChild(wrapper);
    
    els.messageDisplay.appendChild(container);
    typingIndicatorElement = container;
    
    scrollToBottom();
  }

  /**
   * Remove the typing indicator
   */
  function hideTypingIndicator() {
    if (typingIndicatorElement) {
      typingIndicatorElement.remove();
      typingIndicatorElement = null;
    }
  }

  /**
   * Render a message bubble
   * @param {Object} options - Message options
   * @param {string} options.text - Message text
   * @param {string} options.role - 'user' | 'bot' | 'system'
   * @param {string} [options.attachmentName] - Optional file name if message has attachment
   */
  function renderMessage({ text, role, attachmentName, providerLabel }) {
    hideEmptyState();
    hideTypingIndicator();

    // Main container
    const container = document.createElement('div');
    container.className = `message-container ${role}-container`;

    // Message wrapper
    const wrapper = document.createElement('div');
    wrapper.className = 'message-bubble-wrapper';

    // For user and bot messages, add avatar
    if (role === 'user' || role === 'bot') {
      const avatar = document.createElement('div');
      avatar.className = `message-avatar ${role}-avatar`;
      avatar.textContent = role === 'user' ? 'U' : 'M';
      avatar.setAttribute('aria-hidden', 'true');
      container.appendChild(avatar);
    }

    // Timestamp tag (not for system messages)
    if (role !== 'system') {
      const tag = document.createElement('div');
      tag.className = 'message-tag';
      const ts = nowClock();
      const senderLabel = role === 'user' ? 'You' : 'Maestro';
      const providerSuffix = (role === 'bot' && providerLabel) ? ` via ${providerLabel}` : '';
      tag.textContent = `${senderLabel}${providerSuffix} • ${ts}`;
      wrapper.appendChild(tag);
    }
    
    // Message bubble
    const bubble = document.createElement('div');
    bubble.className = role === 'user' ? 'message-bubble user-message' 
                     : role === 'system' ? 'message-bubble system-message'
                     : 'message-bubble bot-message';
    
    // Text content with proper formatting
    const textNode = document.createElement('div');
    textNode.style.whiteSpace = 'pre-wrap';
    textNode.style.wordBreak = 'break-word';
    textNode.textContent = text;
    bubble.appendChild(textNode);
    
    // Add attachment indicator if present
    if (attachmentName && role === 'user') {
      const attachment = document.createElement('div');
      attachment.className = 'message-attachment';
      attachment.innerHTML = `📎 <span>${escapeHtml(attachmentName)}</span>`;
      bubble.appendChild(attachment);
    }
    
    wrapper.appendChild(bubble);
    container.appendChild(wrapper);
    
    // Add to display
    els.messageDisplay.appendChild(container);
    
    // Scroll to bottom with smooth animation
    scrollToBottom(true);
    
    // Focus management for accessibility
    if (role === 'bot') {
      bubble.setAttribute('tabindex', '-1');
      try {
        bubble.focus({ preventScroll: true });
      } catch (e) {
        // Ignore focus errors
      }
    }
  }

  /**
   * Escape HTML to prevent XSS
   */
  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  /**
   * Clear all messages
   */
  function clearMessages() {
    if (!els.messageDisplay) return;
    
    // Remove all message containers
    const messages = els.messageDisplay.querySelectorAll('.message-container');
    messages.forEach(msg => msg.remove());
    
    // Hide typing indicator if present
    hideTypingIndicator();
    
    // Show empty state
    showEmptyState();
    
    announce('Conversation cleared.');
  }

  // --------- Compose / Send ---------
  async function sendMessage(ev) {
    if (ev) ev.preventDefault();
    if (isSending) return;

    const text = (els.input?.value || '').trim();
    const persona = currentPersona();
    const model = currentModel();

    if (!text && !selectedFile) {
      // No content to send
      els.input?.focus();
      return;
    }

    const provider = currentProvider();

    const form = new FormData();
    if (text) form.append('message', text);
    if (persona) form.append('persona', persona);
    if (provider) form.append('provider', provider);
    if (model) form.append('model', model);

    const attachmentName = selectedFile ? selectedFile.name : null;
    if (selectedFile) form.append('file', selectedFile);

    // Client-echo user message immediately
    if (text) {
      renderMessage({ 
        text, 
        role: 'user',
        attachmentName 
      });
    }

    // Reset input + preview
    if (els.input) els.input.value = '';
    if (selectedFile) removeFile();
    
    // Update send button style after clearing input
    updateSendButtonStyle();

    setBusy(true);
    announce('Sending message…');
    
    // Show typing indicator
    showTypingIndicator();

    try {
      const data = await postWithFailover(form);
      hideTypingIndicator();
      
      const botText = (data && (data.reply || data.response || data.message)) || '(no response)';
      const providerLabel = (data && data.provider) ? data.provider : '';
      renderMessage({ text: botText, role: 'bot', providerLabel: providerLabel });
      announce('Response received from Maestro.');
    } catch (e) {
      console.error('Maestro send error:', e);
      hideTypingIndicator();
      
      renderMessage({
        text: 'Sorry, something went wrong while processing your message. Please try again.',
        role: 'system',
      });
      announce('Error sending message.');
    } finally {
      setBusy(false);
      els.input?.focus();
    }
  }

  async function safeText(resp) {
    try {
      return await resp.text();
    } catch {
      return '';
    }
  }

  // POST helper with automatic 404 failover between URL candidates
  async function postWithFailover(form) {
    let lastError = null;

    for (let i = 0; i < URL_CANDIDATES.length; i++) {
      const url = URL_CANDIDATES[i];
      try {
        const resp = await fetch(url, {
          method: 'POST',
          body: form,
          headers: CSRF_TOKEN ? { 'X-CSRFToken': CSRF_TOKEN } : undefined,
          credentials: 'same-origin',
        });

        if (resp.status === 404 && i + 1 < URL_CANDIDATES.length) {
          // Try the next candidate silently
          continue;
        }

        if (!resp.ok) {
          const errText = await safeText(resp);
          throw new Error(`HTTP ${resp.status} — ${errText || 'Request failed'}`);
        }

        // Lock onto the working URL for subsequent sends in this session
        SEND_URL = url;
        return await resp.json();
      } catch (err) {
        lastError = err;
      }
    }

    throw lastError || new Error('Failed to send message');
  }

  // --------- Keyboard behavior ---------
  function onComposerKeydown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      // Enter to send; Shift+Enter for newline
      e.preventDefault();
      sendMessage(e);
    }
  }

  // Global keyboard shortcuts
  function onGlobalKeydown(e) {
    // Ctrl+K or Cmd+K to clear chat
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
      e.preventDefault();
      clearMessages();
    }
    
    // Ctrl+U or Cmd+U to attach file
    if ((e.ctrlKey || e.metaKey) && e.key === 'u') {
      e.preventDefault();
      els.fileInput?.click();
    }
  }

  // --------- Persona Card Interactions ---------
  function initPersonaCards() {
    const cardsContainer = document.getElementById('persona-cards-grid');
    if (!cardsContainer) return;

    const cards = cardsContainer.querySelectorAll('.persona-card');

    cards.forEach(card => {
      // Click handler
      card.addEventListener('click', () => {
        const personaId = card.getAttribute('data-persona-id');
        selectPersona(personaId, cards);
      });

      // Keyboard navigation
      card.addEventListener('keydown', (e) => {
        const currentIndex = Array.from(cards).indexOf(card);

        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          const personaId = card.getAttribute('data-persona-id');
          selectPersona(personaId, cards);
        } else if (e.key === 'ArrowDown' || e.key === 'ArrowRight') {
          e.preventDefault();
          const nextIndex = (currentIndex + 1) % cards.length;
          cards[nextIndex].focus();
        } else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') {
          e.preventDefault();
          const prevIndex = (currentIndex - 1 + cards.length) % cards.length;
          cards[prevIndex].focus();
        }
      });
    });
  }

  function selectPersona(personaId, cards) {
    // Update visual state
    cards.forEach(c => {
      const isActive = c.getAttribute('data-persona-id') === personaId;
      c.classList.toggle('active', isActive);
      c.setAttribute('aria-checked', String(isActive));
      c.setAttribute('tabindex', isActive ? '0' : '-1');
    });

    // Update hidden select for backend compatibility
    if (els.personaSelect) {
      els.personaSelect.value = personaId;

      // Also update the visible select if it exists
      const visibleSelect = document.getElementById('persona');
      if (visibleSelect) {
        // Add option if it doesn't exist
        let option = Array.from(visibleSelect.options).find(opt => opt.value === personaId);
        if (!option) {
          option = document.createElement('option');
          option.value = personaId;
          option.textContent = personaId;
          visibleSelect.appendChild(option);
        }
        visibleSelect.value = personaId;
      }
    }

    // Update active persona label in header
    const labelEl = document.getElementById('active-persona-label');
    if (labelEl) {
      const personaNames = {
        'default': 'Default Assistant',
        'executive_chef': 'Executive Chef',
        'business_manager': 'Business Manager',
        'accountant': 'Accountant',
        'hr_manager': 'HR Manager'
      };
      labelEl.textContent = personaNames[personaId] || personaId;
    }

    // Announce change
    announce(`Switched to ${personaId.replace('_', ' ')} persona`);

    // Store in localStorage
    try {
      localStorage.setItem('maestro_persona', personaId);
    } catch (e) {
      // Ignore localStorage errors
    }

    // Dispatch event for potential listeners
    document.dispatchEvent(new CustomEvent('maestro:persona-changed', {
      detail: { id: personaId }
    }));
  }

  // --------- Event wiring ---------
  function wireEvents() {
    // Send
    if (els.composerForm) els.composerForm.addEventListener('submit', sendMessage);
    if (els.input) els.input.addEventListener('keydown', onComposerKeydown);

    // Send button styling updates + auto-expand textarea
    if (els.input) {
      els.input.addEventListener('input', () => {
        updateSendButtonStyle();
        autoExpandTextarea();
      });
      els.input.addEventListener('change', updateSendButtonStyle);
      els.input.addEventListener('keyup', updateSendButtonStyle);
    }

    // Clear
    if (els.clearBtn) {
      els.clearBtn.addEventListener('click', (e) => {
        e.preventDefault();
        clearMessages();
      });
    }

    // File attach
    if (els.fileUploadBtn && els.fileInput) {
      els.fileUploadBtn.addEventListener('click', () => els.fileInput.click());
    }
    if (els.fileInput) els.fileInput.addEventListener('change', handleFileSelect);
    if (els.removeFileBtn) els.removeFileBtn.addEventListener('click', removeFile);

    // Drag & drop
    if (els.chatContainer) {
      ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(ev =>
        els.chatContainer.addEventListener(ev, preventDefaults, false)
      );
      ['dragenter', 'dragover'].forEach(ev =>
        els.chatContainer.addEventListener(ev, highlight, false)
      );
      ['dragleave', 'drop'].forEach(ev =>
        els.chatContainer.addEventListener(ev, unhighlight, false)
      );
      els.chatContainer.addEventListener('drop', handleDrop, false);
    }

    // Global keyboard shortcuts
    document.addEventListener('keydown', onGlobalKeydown);

    // Persona change (optional enhancement: announce on change)
    if (els.personaSelect) {
      els.personaSelect.addEventListener('change', () => {
        const p = currentPersona();
        if (p) {
          announce(`Persona changed to ${p}.`);
        }
      });
    }
    
    // Listen for persona changes from the left panel
    document.addEventListener('maestro:persona-changed', (e) => {
      const personaId = e.detail?.id;
      if (personaId) {
        announce(`Switched to ${personaId} persona`);
      }
    });

    // Listen for provider changes from the left panel
    document.addEventListener('maestro:provider-changed', (e) => {
      const providerId = e.detail?.id;
      if (providerId) {
        announce(`Switched to ${providerId} provider`);
      }
    });

    // Listen for model changes from the left panel
    document.addEventListener('maestro:model-changed', (e) => {
      const modelId = e.detail?.id;
      const modelLabel = e.detail?.label || modelId;
      if (modelId && els.modelSelect) {
        els.modelSelect.value = modelId;
        announce(`Switched to ${modelLabel} model`);
      }
    });
  }

  // --------- Init ---------
  function init() {
    wireEvents();

    // Initialize persona cards
    initPersonaCards();

    // Load saved persona from localStorage
    try {
      const savedPersona = localStorage.getItem('maestro_persona');
      if (savedPersona) {
        const cardsContainer = document.getElementById('persona-cards-grid');
        if (cardsContainer) {
          const cards = cardsContainer.querySelectorAll('.persona-card');
          const savedCard = Array.from(cards).find(c => c.getAttribute('data-persona-id') === savedPersona);
          if (savedCard) {
            selectPersona(savedPersona, cards);
          }
        }
      }
    } catch (e) {
      // Ignore localStorage errors
    }

    // Ensure ARIA attributes
    if (els.chatContainer && !els.chatContainer.hasAttribute('role')) {
      els.chatContainer.setAttribute('role', 'region');
      els.chatContainer.setAttribute('aria-live', 'polite');
      els.chatContainer.setAttribute('aria-busy', 'false');
    }

    // Initialize send button style
    updateSendButtonStyle();

    // Initialize textarea height
    autoExpandTextarea();

    // Show empty state initially
    showEmptyState();

    // Focus composer on load for quick typing
    try {
      els.input?.focus({ preventScroll: true });
    } catch {
      // Ignore focus errors
    }

    console.log('Maestro chat initialized with modern UI');
  }

  // Kickoff after DOM ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init, { once: true });
  } else {
    init();
  }
})();