// static/js/auth/auth.js
'use strict';

// Helpers
function csrfToken() {
  const el = document.querySelector('meta[name="csrf-token"]');
  return el ? el.getAttribute('content') : null;
}

function showLoginError(message) {
  const loginErrors = document.getElementById('login-errors');
  if (loginErrors) {
    loginErrors.classList.remove('hidden');
    const errorMessage = loginErrors.querySelector('p');
    if (errorMessage) errorMessage.textContent = message;
  } else {
    alert(message);
  }
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) modal.classList.add('hidden');
}

// Main
document.addEventListener('DOMContentLoaded', () => {
  const loginForm = document.getElementById('login-form');

  // Bound here because the CSP blocks inline onclick attributes
  document.getElementById('error-modal-ok')
    ?.addEventListener('click', () => closeModal('error-modal'));

  const toggle = document.getElementById('toggle-password');
  const password = document.getElementById('password');
  if (toggle && password) {
    toggle.hidden = false;
    toggle.addEventListener('click', () => {
      const reveal = password.type === 'password';
      password.type = reveal ? 'text' : 'password';
      toggle.textContent = reveal ? 'Hide' : 'Show';
      toggle.setAttribute('aria-label', toggle.textContent + ' password');
    });
  }

  if (loginForm) {
    loginForm.addEventListener('submit', async (event) => {
      event.preventDefault();

      if (password?.type === 'text') toggle.click();
      document.getElementById('login-errors')?.classList.add('hidden');
      const loadingOverlay = document.getElementById('loading-overlay');
      if (loadingOverlay) loadingOverlay.classList.remove('hidden');

      try {
        // Build form payload
        const formData = new FormData(loginForm);

        // Use fetch with JSON-friendly headers to trigger JSON response on server
        const response = await fetch(loginForm.action, {
          method: 'POST',
          body: formData,
          headers: {
            'X-Requested-With': 'XMLHttpRequest',
            ...(csrfToken() ? { 'X-CSRFToken': csrfToken() } : {})
          },
          credentials: 'same-origin'
        });

        // Expect JSON (bp returns JSON when X-Requested-With header is set)
        const contentType = response.headers.get('content-type') || '';
        if (!contentType.includes('application/json')) {
          showLoginError(response.status === 400
            ? 'This sign-in page has expired. Refresh it and try again.'
            : 'Sign-in is temporarily unavailable. Please try again later.');
          return;
        }

        const data = await response.json();
        if (data && data.success) {
          if (data.token) {
            sessionStorage.setItem('access_token', data.token);
          }
          const target = data.redirect_url || '/auth/dashboard';
          window.location.href = target;
        } else {
          showLoginError((data && data.message) || 'Login failed. Please try again.');
        }
      } catch (err) {
        console.error('Login error:', err);
        showLoginError('An error occurred during login. Please try again.');
      } finally {
        if (loadingOverlay) loadingOverlay.classList.add('hidden');
      }
    });
  }

  // Optional logout handler if a logout link/button exists on this page
  const logoutButton = document.querySelector('#logout');
  if (logoutButton) {
    logoutButton.addEventListener('click', async (e) => {
      e.preventDefault();
      try {
        await fetch('/auth/logout', {
          method: 'GET',
          headers: { 'X-Requested-With': 'XMLHttpRequest' },
          credentials: 'same-origin'
        });
      } catch (e) {
        // no-op
      } finally {
        sessionStorage.clear();
        window.location.href = '/auth/';
      }
    });
  }
});
