/* /static/js/chatbot/maestro/chatkit_client.js
   ChatKit Integration Client for Maestro
   - Handles ChatKit session management and initialization
   - Persona-aware session creation
   - Theme switching (light/dark mode)
   - File uploads through ChatKit
   - Error handling and retry logic
   - CSP-compliant (no inline JS)
   - LocalStorage for persona persistence
   - Event-driven architecture
*/

(function () {
  'use strict';

  // --------- Configuration ---------
  const SESSION_ENDPOINT = '/api/v1/chatbot/chatkit/create-session';
  const WORKFLOW_ID = null; // Set via backend configuration
  const SESSION_REFRESH_THRESHOLD = 60 * 5; // Refresh 5 minutes before expiry
  const MAX_RETRY_ATTEMPTS = 3;
  const RETRY_DELAY_MS = 1000;

  // --------- DOM Helpers ---------
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  // CSRF Token from meta tag
  const CSRF_TOKEN = $('meta[name="csrf-token"]')?.getAttribute('content') || '';

  // --------- State Management ---------
  const state = {
    clientSecret: null,
    expiresAfter: null,
    sessionStartTime: null,
    currentPersona: null,
    currentTheme: 'light',
    isInitializing: false,
    retryCount: 0,
    chatkitControl: null,
    chatkitInstance: null,
  };

  // --------- Error Overlay Management ---------
  function createErrorOverlay() {
    const existing = $('#chatkit-error-overlay');
    if (existing) return existing;

    const overlay = document.createElement('div');
    overlay.id = 'chatkit-error-overlay';
    overlay.className = 'chatkit-error-overlay hidden';
    overlay.setAttribute('role', 'alert');
    overlay.setAttribute('aria-live', 'assertive');

    overlay.innerHTML = `
      <div class="chatkit-error-content">
        <div class="chatkit-error-icon">⚠️</div>
        <div class="chatkit-error-message" id="chatkit-error-message"></div>
        <button id="chatkit-error-retry" class="chatkit-error-retry-btn hidden" type="button">
          Retry Connection
        </button>
      </div>
    `;

    return overlay;
  }

  function showError(message, retryable = false) {
    const overlay = createErrorOverlay();
    const container = $('#maestro-app') || document.body;

    if (!overlay.parentElement) {
      container.appendChild(overlay);
    }

    const messageEl = $('#chatkit-error-message', overlay);
    const retryBtn = $('#chatkit-error-retry', overlay);

    if (messageEl) messageEl.textContent = message;

    if (retryBtn) {
      if (retryable) {
        retryBtn.classList.remove('hidden');
        retryBtn.onclick = () => {
          hideError();
          initializeChatKit();
        };
      } else {
        retryBtn.classList.add('hidden');
      }
    }

    overlay.classList.remove('hidden');
    console.error('[ChatKit]', message);
  }

  function hideError() {
    const overlay = $('#chatkit-error-overlay');
    if (overlay) {
      overlay.classList.add('hidden');
    }
  }

  function showLoading(message = 'Initializing ChatKit session...') {
    const overlay = createErrorOverlay();
    const container = $('#maestro-app') || document.body;

    if (!overlay.parentElement) {
      container.appendChild(overlay);
    }

    const messageEl = $('#chatkit-error-message', overlay);
    const retryBtn = $('#chatkit-error-retry', overlay);

    if (messageEl) messageEl.textContent = message;
    if (retryBtn) retryBtn.classList.add('hidden');

    overlay.classList.remove('hidden');
  }

  // --------- Session Management ---------

  /**
   * Fetch a new ChatKit session token from the backend
   * @param {boolean} isRefresh - Whether this is a session refresh
   * @returns {Promise<string>} Client secret
   */
  async function fetchSessionToken(isRefresh = false) {
    const retryWithBackoff = async (attempt = 1) => {
      try {
        const requestBody = {
          workflow: WORKFLOW_ID ? { id: WORKFLOW_ID } : undefined,
          chatkit_configuration: {
            file_upload: {
              enabled: true,
            },
          },
        };

        // Include persona context if available
        if (state.currentPersona) {
          requestBody.persona = state.currentPersona;
        }

        const response = await fetch(SESSION_ENDPOINT, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            ...(CSRF_TOKEN && { 'X-CSRFToken': CSRF_TOKEN }),
          },
          credentials: 'same-origin',
          body: JSON.stringify(requestBody),
        });

        if (!response.ok) {
          const errorData = await response.json().catch(() => ({}));
          const errorMessage = extractErrorMessage(errorData, response.statusText);
          throw new Error(`Session creation failed: ${errorMessage}`);
        }

        const data = await response.json();

        if (!data.client_secret) {
          throw new Error('Server response missing client_secret');
        }

        // Update state
        state.clientSecret = data.client_secret;
        state.expiresAfter = data.expires_after || null;
        state.sessionStartTime = Date.now();
        state.retryCount = 0;

        console.log('[ChatKit] Session token obtained successfully', {
          isRefresh,
          expiresAfter: state.expiresAfter,
        });

        return data.client_secret;

      } catch (error) {
        console.error(`[ChatKit] Session fetch attempt ${attempt} failed:`, error);

        if (attempt < MAX_RETRY_ATTEMPTS) {
          const delay = RETRY_DELAY_MS * Math.pow(2, attempt - 1);
          console.log(`[ChatKit] Retrying in ${delay}ms...`);
          await sleep(delay);
          return retryWithBackoff(attempt + 1);
        }

        throw error;
      }
    };

    return retryWithBackoff();
  }

  /**
   * Get client secret with refresh logic
   * @param {string|null} currentSecret - Existing client secret
   * @returns {Promise<string>} Client secret
   */
  async function getClientSecret(currentSecret) {
    // If no current secret, create new session
    if (!currentSecret) {
      console.log('[ChatKit] Creating new session (no existing secret)');
      return await fetchSessionToken(false);
    }

    // Check if session needs refresh
    if (shouldRefreshSession()) {
      console.log('[ChatKit] Refreshing session (approaching expiry)');
      return await fetchSessionToken(true);
    }

    // Return existing secret
    console.log('[ChatKit] Using existing session');
    return currentSecret;
  }

  /**
   * Determine if session should be refreshed
   * @returns {boolean}
   */
  function shouldRefreshSession() {
    if (!state.expiresAfter || !state.sessionStartTime) {
      return false;
    }

    const now = Date.now();
    const elapsed = (now - state.sessionStartTime) / 1000; // seconds
    const remaining = state.expiresAfter - elapsed;

    return remaining <= SESSION_REFRESH_THRESHOLD;
  }

  /**
   * Extract error message from various error response formats
   * @param {Object} errorData - Error response data
   * @param {string} fallback - Fallback message
   * @returns {string} Error message
   */
  function extractErrorMessage(errorData, fallback) {
    if (!errorData) return fallback;

    if (typeof errorData.error === 'string') {
      return errorData.error;
    }

    if (errorData.error && typeof errorData.error === 'object') {
      if (errorData.error.message) return errorData.error.message;
    }

    if (errorData.details) {
      if (typeof errorData.details === 'string') return errorData.details;
      if (errorData.details.error) return String(errorData.details.error);
    }

    if (errorData.message) return errorData.message;

    return fallback;
  }

  // --------- Theme Management ---------

  /**
   * Get current theme from DOM or localStorage
   * @returns {string} 'light' or 'dark'
   */
  function getCurrentTheme() {
    const root = document.documentElement;
    const isDark = root.classList.contains('dark');
    const theme = isDark ? 'dark' : 'light';
    state.currentTheme = theme;
    return theme;
  }

  /**
   * Apply theme to ChatKit
   * @param {string} theme - 'light' or 'dark'
   */
  function applyTheme(theme) {
    if (state.chatkitControl && state.chatkitControl.setTheme) {
      state.chatkitControl.setTheme({ colorScheme: theme });
      console.log('[ChatKit] Theme applied:', theme);
    }
    state.currentTheme = theme;
  }

  /**
   * Watch for theme changes in the DOM
   */
  function watchThemeChanges() {
    const root = document.documentElement;

    // Watch for class changes on root element
    const observer = new MutationObserver((mutations) => {
      mutations.forEach((mutation) => {
        if (mutation.attributeName === 'class') {
          const newTheme = getCurrentTheme();
          if (newTheme !== state.currentTheme) {
            applyTheme(newTheme);
          }
        }
      });
    });

    observer.observe(root, {
      attributes: true,
      attributeFilter: ['class'],
    });

    // Also listen for storage changes (cross-tab sync)
    window.addEventListener('storage', (e) => {
      if (e.key === 'theme') {
        const newTheme = getCurrentTheme();
        applyTheme(newTheme);
      }
    });
  }

  // --------- Persona Management ---------

  /**
   * Get current persona from localStorage or DOM
   * @returns {string|null} Persona ID
   */
  function getCurrentPersona() {
    try {
      const stored = localStorage.getItem('maestro_persona');
      if (stored) {
        state.currentPersona = stored;
        return stored;
      }
    } catch (e) {
      console.warn('[ChatKit] localStorage access failed:', e);
    }

    const personaSelect = $('#persona-select') || $('#persona-dropdown');
    if (personaSelect) {
      state.currentPersona = personaSelect.value || null;
      return state.currentPersona;
    }

    return null;
  }

  /**
   * Handle persona change events
   * @param {CustomEvent} event - Persona change event
   */
  function handlePersonaChange(event) {
    const personaId = event.detail?.id;
    if (!personaId) return;

    console.log('[ChatKit] Persona changed to:', personaId);
    state.currentPersona = personaId;

    // Store in localStorage
    try {
      localStorage.setItem('maestro_persona', personaId);
    } catch (e) {
      console.warn('[ChatKit] Failed to store persona:', e);
    }

    // Potentially refresh session with new persona context
    // (This would require backend support for persona-specific sessions)
    // For now, just update state - new messages will include persona context
  }

  // --------- ChatKit Initialization ---------

  /**
   * Initialize ChatKit web component
   */
  async function initializeChatKit() {
    if (state.isInitializing) {
      console.log('[ChatKit] Already initializing, skipping...');
      return;
    }

    state.isInitializing = true;
    showLoading('Connecting to ChatKit...');

    try {
      // Check if ChatKit script is loaded
      if (!window.customElements || !window.customElements.get('openai-chatkit')) {
        throw new Error('ChatKit web component not loaded. Please refresh the page.');
      }

      // Get current persona
      getCurrentPersona();

      // Get current theme
      const theme = getCurrentTheme();

      // Initialize ChatKit configuration
      const chatkitConfig = {
        api: {
          getClientSecret: async (currentSecret) => {
            try {
              return await getClientSecret(currentSecret);
            } catch (error) {
              console.error('[ChatKit] Failed to get client secret:', error);
              showError(
                'Failed to connect to ChatKit. Please check your connection and try again.',
                true
              );
              throw error;
            }
          },
        },
        theme: {
          colorScheme: theme,
        },
        startScreen: {
          greeting: `Hello! I'm Maestro, your AI assistant. How can I help you today?`,
          prompts: [
            'Help me with recipe costing',
            'Show me inventory management tips',
            'Explain HR compliance requirements',
            'Assist with menu planning',
          ],
        },
        composer: {
          placeholder: 'Type your message...',
          attachments: {
            enabled: true,
          },
        },
        threadItemActions: {
          feedback: true,
        },
        onClientTool: handleClientTool,
        onResponseStart: handleResponseStart,
        onResponseEnd: handleResponseEnd,
        onThreadChange: handleThreadChange,
        onError: handleChatKitError,
      };

      // For React-based ChatKit usage (if using @openai/chatkit-react)
      // This would require the React library to be available
      // For now, we'll use the web component directly

      // Get or create ChatKit container
      let chatkitContainer = $('#chatkit-container');
      if (!chatkitContainer) {
        chatkitContainer = document.createElement('div');
        chatkitContainer.id = 'chatkit-container';
        chatkitContainer.className = 'chatkit-wrapper';

        const appRoot = $('#maestro-app');
        if (appRoot) {
          // Replace or append to chat container
          const chatContainer = $('#chat-container');
          if (chatContainer) {
            chatContainer.parentElement.replaceChild(chatkitContainer, chatContainer);
          } else {
            appRoot.appendChild(chatkitContainer);
          }
        }
      }

      // Create ChatKit element
      const chatkitElement = document.createElement('openai-chatkit');
      chatkitElement.className = 'chatkit-instance';
      chatkitElement.style.width = '100%';
      chatkitElement.style.height = '600px';

      // Apply configuration
      // Note: Actual ChatKit API may differ - adjust based on documentation
      if (typeof chatkitElement.setOptions === 'function') {
        chatkitElement.setOptions(chatkitConfig);
      }

      chatkitContainer.innerHTML = '';
      chatkitContainer.appendChild(chatkitElement);

      state.chatkitInstance = chatkitElement;

      hideError();
      console.log('[ChatKit] Initialization complete');

      // Start watching for theme changes
      watchThemeChanges();

    } catch (error) {
      console.error('[ChatKit] Initialization failed:', error);
      showError(
        error.message || 'Failed to initialize ChatKit. Please refresh the page.',
        true
      );
    } finally {
      state.isInitializing = false;
    }
  }

  // --------- ChatKit Event Handlers ---------

  /**
   * Handle client-side tool invocations
   * @param {Object} invocation - Tool invocation data
   * @returns {Promise<Object>} Tool result
   */
  async function handleClientTool(invocation) {
    console.log('[ChatKit] Client tool invoked:', invocation);

    const { name, params } = invocation;

    // Handle theme switching
    if (name === 'switch_theme') {
      const requestedTheme = params.theme;
      if (requestedTheme === 'light' || requestedTheme === 'dark') {
        try {
          localStorage.setItem('theme', requestedTheme);
          document.documentElement.classList.toggle('dark', requestedTheme === 'dark');
          applyTheme(requestedTheme);
          return { success: true };
        } catch (error) {
          console.error('[ChatKit] Theme switch failed:', error);
          return { success: false, error: error.message };
        }
      }
      return { success: false, error: 'Invalid theme' };
    }

    // Handle persona switching
    if (name === 'switch_persona') {
      const personaId = params.persona_id;
      if (personaId) {
        try {
          localStorage.setItem('maestro_persona', personaId);
          state.currentPersona = personaId;

          // Trigger persona change event for UI updates
          document.dispatchEvent(new CustomEvent('maestro:persona-changed', {
            detail: { id: personaId },
          }));

          return { success: true };
        } catch (error) {
          console.error('[ChatKit] Persona switch failed:', error);
          return { success: false, error: error.message };
        }
      }
      return { success: false, error: 'Invalid persona' };
    }

    // Default: tool not handled
    console.warn('[ChatKit] Unhandled client tool:', name);
    return { success: false, error: 'Tool not implemented' };
  }

  /**
   * Handle response start events
   */
  function handleResponseStart() {
    console.log('[ChatKit] Response started');
    hideError();
  }

  /**
   * Handle response end events
   */
  function handleResponseEnd() {
    console.log('[ChatKit] Response ended');
  }

  /**
   * Handle thread change events
   */
  function handleThreadChange() {
    console.log('[ChatKit] Thread changed');
  }

  /**
   * Handle ChatKit errors
   * @param {Object} errorEvent - Error event data
   */
  function handleChatKitError(errorEvent) {
    const error = errorEvent.error || errorEvent;
    console.error('[ChatKit] Error occurred:', error);

    // ChatKit handles its own error UI, so we just log here
    // Only show overlay for critical errors
    if (error.message && error.message.includes('session')) {
      showError('Session error occurred. Attempting to reconnect...', true);
    }
  }

  // --------- Utility Functions ---------

  /**
   * Sleep utility for retry delays
   * @param {number} ms - Milliseconds to sleep
   * @returns {Promise<void>}
   */
  function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  /**
   * Announce to screen readers
   * @param {string} message - Message to announce
   */
  function announce(message) {
    const statusRegion = $('#maestro-status');
    if (statusRegion) {
      statusRegion.textContent = message;
    }
  }

  // --------- Event Listeners ---------

  /**
   * Wire up event listeners
   */
  function setupEventListeners() {
    // Listen for persona changes
    document.addEventListener('maestro:persona-changed', handlePersonaChange);

    // Listen for manual ChatKit initialization
    document.addEventListener('chatkit:initialize', () => {
      console.log('[ChatKit] Manual initialization requested');
      initializeChatKit();
    });

    // Listen for ChatKit script load events
    window.addEventListener('chatkit-script-loaded', () => {
      console.log('[ChatKit] Script loaded, ready to initialize');
      // Auto-initialize could happen here or wait for explicit trigger
    });

    window.addEventListener('chatkit-script-error', (event) => {
      console.error('[ChatKit] Script load error:', event);
      showError(
        'Failed to load ChatKit. Please check your internet connection and refresh.',
        true
      );
    });
  }

  // --------- Initialization ---------

  /**
   * Bootstrap the ChatKit client
   */
  function bootstrap() {
    console.log('[ChatKit] Client bootstrapping...');

    // Setup event listeners
    setupEventListeners();

    // Check if we should auto-initialize
    const autoInit = $('meta[name="chatkit-auto-init"]')?.getAttribute('content') === 'true';

    if (autoInit) {
      // Wait for DOM and ChatKit script to be ready
      if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
          // Give ChatKit script time to load
          setTimeout(initializeChatKit, 100);
        });
      } else {
        setTimeout(initializeChatKit, 100);
      }
    } else {
      console.log('[ChatKit] Auto-init disabled. Call initializeChatKit() manually or dispatch chatkit:initialize event.');
    }

    // Expose API for manual control
    window.ChatKitClient = {
      initialize: initializeChatKit,
      getState: () => ({ ...state }),
      getCurrentTheme,
      getCurrentPersona,
      applyTheme,
    };

    console.log('[ChatKit] Client ready. Use window.ChatKitClient for manual control.');
  }

  // Kickoff
  bootstrap();
})();
