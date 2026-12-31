/**
 * Google Authentication Integration (Modern GIS Version)
 *
 * This script handles Google Sign-In using the modern Google Identity Services (GIS) library.
 * It maintains backward compatibility with existing styling and function names where possible.
 */

'use strict';

// Track initialization state
var googleAuthInitialized = false;
var googleAuthInitializing = false;
var googleConfig = null;

/**
 * Fetch Google OAuth config from the server.
 * Returns { client_id, scopes } or null on failure.
 */
function fetchGoogleConfig() {
  if (googleConfig && googleConfig.client_id) {
    return Promise.resolve(googleConfig);
  }
  return fetch('/auth/google-config')
    .then(function (response) {
      if (!response.ok) throw new Error('Failed to fetch Google config');
      return response.json();
    })
    .then(function (config) {
      if (!config.client_id) throw new Error('Missing client_id in Google config');
      googleConfig = config;
      return config;
    });
}

/**
 * Helper to dynamically load external scripts.
 * @param {string} src - URL of the script to load
 * @returns {Promise} Resolves when script is loaded
 */
function loadScript(src) {
  return new Promise(function (resolve, reject) {
    var script = document.createElement('script');
    script.src = src;
    script.async = true;
    script.defer = true;
    script.onload = resolve;
    script.onerror = reject;
    document.head.appendChild(script);
  });
}

/**
 * Initialize Google Identity Services.
 * Fetches configuration from the server and loads the GIS library if needed.
 */
function initGoogleAuth() {
  if (googleAuthInitialized) return Promise.resolve();
  if (googleAuthInitializing) {
    return new Promise(function (resolve) {
      var checkInterval = setInterval(function () {
        if (googleAuthInitialized) {
          clearInterval(checkInterval);
          resolve();
        }
      }, 100);
    });
  }

  googleAuthInitializing = true;

  return fetchGoogleConfig()
    .then(function (config) {
      // Check if current origin is in the authorized origins list
      var currentOrigin = window.location.origin;
      var authorizedOrigins = config.authorized_origins || [];
      if (authorizedOrigins.length > 0 && authorizedOrigins.indexOf(currentOrigin) === -1) {
        var msg = 'This origin (' + currentOrigin + ') is not registered as an authorized JavaScript origin for Google Sign-In. '
          + 'Add it to GOOGLE_AUTHORIZED_ORIGINS in your .env file and to the Google Cloud Console '
          + '(APIs & Services > Credentials > OAuth 2.0 Client IDs > Authorized JavaScript origins).';
        console.error('Google Auth origin mismatch:', msg);
        throw new Error(msg);
      }

      // Load the GIS library dynamically if not already present
      if (typeof google === 'undefined' || !google.accounts || !google.accounts.id) {
        return loadScript('https://accounts.google.com/gsi/client').then(function () {
          return config;
        });
      }
      return config;
    })
    .then(function (config) {
      // Initialize the Google Identity Services client
      google.accounts.id.initialize({
        client_id: config.client_id,
        callback: handleCredentialResponse,
        auto_select: false,
        cancel_on_tap_outside: true,
      });

      googleAuthInitialized = true;
      googleAuthInitializing = false;
      console.log('Google Auth initialized successfully');
    })
    .catch(function (error) {
      console.error('Google Auth initialization error:', error);
      googleAuthInitializing = false;
      var errorMsg = error && error.message && error.message.indexOf('origin') !== -1
        ? error.message
        : 'Failed to initialize Google authentication. Please refresh the page.';
      showError('Authentication Error', errorMsg);
      return Promise.reject(error);
    });
}

/**
 * Handle the credential response from Google Identity Services.
 * Called by GIS after the user signs in.
 * @param {Object} response - GIS credential response with `credential` (JWT)
 */
function handleCredentialResponse(response) {
  if (!response || !response.credential) {
    showError('Authentication Error', 'No credential received from Google.');
    return;
  }

  var idToken = response.credential;
  var nextUrl = localStorage.getItem('redirect_after_login') || '/auth/dashboard';

  // Show loading overlay
  var loadingOverlay = document.getElementById('loading-overlay');
  if (loadingOverlay) {
    loadingOverlay.classList.remove('hidden');
  }

  // Send token to backend for verification
  fetch('/auth/login/google', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCSRFToken(),
    },
    credentials: 'same-origin',
    body: JSON.stringify({
      id_token: idToken,
      next: nextUrl,
    }),
  })
    .then(function (resp) { return resp.json(); })
    .then(function (data) {
      if (data.success) {
        localStorage.removeItem('redirect_after_login');
        // Store authentication token if provided
        if (data.token) {
          sessionStorage.setItem('access_token', data.token);
        }
        // Redirect to the URL provided by the server
        window.location.href = data.redirect_url;
      } else {
        showError('Authentication failed', data.message || 'Unable to verify your Google account.');
      }
    })
    .catch(function (error) {
      console.error('Google sign-in error:', error);
      showError('Authentication Error', 'There was a problem authenticating with Google. Please try again.');
    })
    .finally(function () {
      if (loadingOverlay) {
        loadingOverlay.classList.add('hidden');
      }
    });
}

/**
 * Handle Google Sign-In button click.
 * Triggers the GIS One Tap or popup flow.
 */
function handleGoogleSignIn(event) {
  if (event) event.preventDefault();

  // Store redirect URL
  var nextInput = document.querySelector('input[name="next"]');
  var nextUrl = nextInput ? nextInput.value : '/auth/dashboard';
  localStorage.setItem('redirect_after_login', nextUrl);

  // Show loading overlay
  var loadingOverlay = document.getElementById('loading-overlay');
  if (loadingOverlay) {
    loadingOverlay.classList.remove('hidden');
  }

  initGoogleAuth()
    .then(function () {
      // Trigger the Google sign-in popup
      google.accounts.id.prompt(function (notification) {
        if (notification.isNotDisplayed()) {
          // One Tap not displayed; fall back to rendering a GIS button
          console.warn('Google One Tap not displayed:', notification.getNotDisplayedReason());

          var tempContainer = document.createElement('div');
          tempContainer.id = 'g_id_temp_btn';
          tempContainer.style.position = 'fixed';
          tempContainer.style.top = '50%';
          tempContainer.style.left = '50%';
          tempContainer.style.transform = 'translate(-50%, -50%)';
          tempContainer.style.zIndex = '10000';
          document.body.appendChild(tempContainer);

          google.accounts.id.renderButton(tempContainer, {
            type: 'standard',
            theme: 'outline',
            size: 'large',
            text: 'signin_with',
            shape: 'rectangular',
          });

          // Auto-click the rendered button
          setTimeout(function () {
            var btn = tempContainer.querySelector('[role="button"]') || tempContainer.querySelector('div[aria-labelledby]');
            if (btn) btn.click();
            // Clean up temp container after a delay
            setTimeout(function () {
              if (tempContainer.parentNode) {
                tempContainer.parentNode.removeChild(tempContainer);
              }
            }, 60000);
          }, 300);
        }
        if (notification.isSkippedMoment()) {
          // User closed the prompt
          if (loadingOverlay) loadingOverlay.classList.add('hidden');
        }
      });
    })
    .catch(function (error) {
      console.error('Google sign-in error:', error);
      if (loadingOverlay) loadingOverlay.classList.add('hidden');
      showError('Authentication Error', 'Failed to initialize Google authentication. Please try again.');
    });
}

/**
 * Show error message to user.
 * Supports login-errors element, error modal, or falls back to alert.
 */
function showError(title, message) {
  // Try inline login-errors element first
  var loginErrors = document.getElementById('login-errors');
  var modal = document.getElementById('error-modal');
  var titleEl = document.getElementById('error-title');
  var messageEl = document.getElementById('error-message');

  if (loginErrors) {
    loginErrors.classList.remove('hidden');
    var errorMessage = loginErrors.querySelector('p');
    if (errorMessage) errorMessage.textContent = title + ': ' + message;
  } else if (modal && titleEl && messageEl) {
    titleEl.textContent = title;
    messageEl.textContent = message;
    modal.classList.remove('hidden');
  } else {
    alert(title + ': ' + message);
  }
}

/**
 * Close a modal by its element ID.
 * @param {string} modalId - The ID of the modal element to hide
 */
function closeModal(modalId) {
  var modal = document.getElementById(modalId);
  if (modal) {
    modal.classList.add('hidden');
  }
}

/**
 * Retrieve the CSRF token from the page meta tag.
 * @returns {string} The CSRF token value or empty string
 */
function getCSRFToken() {
  var token = document.querySelector('meta[name="csrf-token"]');
  return token ? token.content : '';
}

// Initialize when the document is ready
document.addEventListener('DOMContentLoaded', function () {
  // Set up event listeners for Google sign-in buttons (all known selectors)
  var googleButtons = document.querySelectorAll('#google-signin-btn, .google-signin-btn, .google-btn');
  googleButtons.forEach(function (button) {
    button.addEventListener('click', handleGoogleSignIn);
  });

  fetchGoogleConfig().then(function (config) {
    const origins = config.authorized_origins || [];
    if (origins.length && !origins.includes(window.location.origin)) {
      throw new Error('Origin unavailable');
    }
  }).catch(function () {
    googleButtons.forEach(function (button) {
      button.disabled = true;
      button.textContent = 'Google sign-in unavailable';
      button.setAttribute('aria-label', button.textContent);
    });
  });
});
