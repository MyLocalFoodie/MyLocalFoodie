// Google Authentication Integration

// Track initialization state
let googleAuthInitialized = false;
let googleAuthInitializing = false;
let googleConfig = null;

// Initialize Google Sign-In
function initGoogleAuth() {
  // Prevent duplicated initialization
  if (googleAuthInitialized) return Promise.resolve();
  if (googleAuthInitializing) {
    return new Promise((resolve) => {
      const checkInterval = setInterval(() => {
        if (googleAuthInitialized) {
          clearInterval(checkInterval);
          resolve();
        }
      }, 100);
    });
  }

  googleAuthInitializing = true;

  // First try to get client ID from meta tag (backward compatibility)
  const metaClientId = document.querySelector('meta[name="google-signin-client_id"]')?.content;

  // If meta tag is present and has content, use it directly
  if (metaClientId) {
    return new Promise((resolve) => {
      gapi.load("auth2", () => {
        gapi.auth2
          .init({
            client_id: metaClientId,
            cookiepolicy: "single_host_origin",
            scope: "profile email",
          })
          .then(() => {
            googleAuthInitialized = true;
            googleAuthInitializing = false;
            resolve();
          })
          .catch((error) => {
            console.error("Google Auth initialization error:", error);

            // If meta tag initialization fails, try server config
            fetchConfigAndInit()
              .then(resolve)
              .catch((e) => {
                googleAuthInitializing = false;
                showError("Authentication Error", "Failed to initialize Google authentication");
              });
          });
      });
    });
  } else {
    // No meta tag, use server config
    return fetchConfigAndInit();
  }
}

// Fetch config from server and initialize
function fetchConfigAndInit() {
  return fetch("/auth/google-config")
    .then((response) => {
      if (!response.ok) throw new Error("Failed to fetch Google config");
      return response.json();
    })
    .then((config) => {
      if (!config.client_id) throw new Error("Missing client_id in Google config");
      googleConfig = config;

      return new Promise((resolve, reject) => {
        gapi.load("auth2", () => {
          gapi.auth2
            .init({
              client_id: config.client_id,
              cookiepolicy: "single_host_origin",
              scope: config.scopes || "profile email",
            })
            .then(() => {
              googleAuthInitialized = true;
              googleAuthInitializing = false;
              resolve();
            })
            .catch((error) => {
              console.error("Google Auth initialization error:", error);
              googleAuthInitializing = false;
              reject(error);
            });
        });
      });
    })
    .catch((error) => {
      console.error("Google Auth setup failed:", error);
      googleAuthInitializing = false;
      return Promise.reject(error);
    });
}

// Handle Google Sign-In button click
function handleGoogleSignIn() {
  // Store the redirect URL from input or query parameters
  const nextInput = document.querySelector('input[name="next"]');
  const nextUrl = nextInput ? nextInput.value : "/auth/dashboard";
  localStorage.setItem("redirect_after_login", nextUrl);

  // Show loading overlay
  const loadingOverlay = document.getElementById("loading-overlay");
  if (loadingOverlay) {
    loadingOverlay.classList.remove("hidden");
  }

  // Initialize and trigger sign in
  initGoogleAuth()
    .then(() => gapi.auth2.getAuthInstance().signIn())
    .then((googleUser) => {
      const id_token = googleUser.getAuthResponse().id_token;

      // Send token to backend for verification
      return fetch("/auth/login/google", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": document.querySelector('meta[name="csrf-token"]')?.content || "",
        },
        body: JSON.stringify({
          id_token: id_token,
          next: nextUrl,
        }),
      });
    })
    .then((response) => response.json())
    .then((data) => {
      if (data.success) {
        // Clear stored redirect URL
        localStorage.removeItem("redirect_after_login");

        // Store authentication token if provided
        if (data.token) {
          sessionStorage.setItem("access_token", data.token);
        }

        // Redirect to the URL provided by the server
        window.location.href = data.redirect_url;
      } else {
        showError("Authentication failed", data.message || "Unable to verify your Google account.");
      }
    })
    .catch((error) => {
      console.error("Google sign-in error:", error);
      showError("Authentication Error", "There was a problem authenticating with Google. Please try again.");
    })
    .finally(() => {
      // Hide loading overlay
      if (loadingOverlay) {
        loadingOverlay.classList.add("hidden");
      }
    });
}

// (Optional callback pattern; kept for compatibility)
function onSignIn(googleUser) {
  const id_token = googleUser.getAuthResponse().id_token;

  // Get the next URL from localStorage or default to dashboard
  const nextUrl = localStorage.getItem("redirect_after_login") || "/auth/dashboard";

  // Show loading overlay
  const loadingOverlay = document.getElementById("loading-overlay");
  if (loadingOverlay) {
    loadingOverlay.classList.remove("hidden");
  }

  // Send token to backend for verification
  fetch("/auth/login/google", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRF-Token": getCSRFToken(),
    },
    body: JSON.stringify({
      id_token: id_token,
      next: nextUrl,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      if (data.success) {
        localStorage.removeItem("redirect_after_login");
        if (data.token) {
          sessionStorage.setItem("access_token", data.token);
        }
        window.location.href = data.redirect_url;
      } else {
        showError("Authentication failed", data.message || "Unable to verify your Google account.");
      }
    })
    .catch((error) => {
      console.error("Google sign-in error:", error);
      showError("Authentication Error", "There was a problem authenticating with Google. Please try again.");
    })
    .finally(() => {
      if (loadingOverlay) {
        loadingOverlay.classList.add("hidden");
      }
    });
}

function onSignInError(error) {
  console.error("Google Sign-In Error:", error);
  showError("Google Sign-In Error", "There was a problem signing in with Google. Please try again.");
}

function showError(title, message) {
  const modal = document.getElementById("error-modal");
  const titleEl = document.getElementById("error-title");
  const messageEl = document.getElementById("error-message");

  if (modal && titleEl && messageEl) {
    titleEl.textContent = title;
    messageEl.textContent = message;
    modal.classList.remove("hidden");
  } else {
    alert(`${title}: ${message}`);
  }
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.classList.add("hidden");
  }
}

function getCSRFToken() {
  const token = document.querySelector('meta[name="csrf-token"]');
  return token ? token.content : "";
}

// Initialize when the document is ready
document.addEventListener("DOMContentLoaded", function () {
  // Set up event listeners for Google sign-in buttons
  const googleButtons = document.querySelectorAll("#google-signin-btn, .google-signin-btn");
  googleButtons.forEach((button) => {
    button.addEventListener("click", handleGoogleSignIn);
  });

  // Pre-fetch config for faster sign-in experience
  setTimeout(() => {
    if (!googleConfig && !googleAuthInitialized && !googleAuthInitializing) {
      fetch("/auth/google-config")
        .then((response) => response.json())
        .then((config) => {
          googleConfig = config;
        })
        .catch((err) => {
          console.warn("Failed to pre-fetch Google config:", err);
        });
    }
  }, 1000);
});

// If window.onGapiLoaded was defined by the template
if (typeof window.onGapiLoaded === "function") {
  const originalCallback = window.onGapiLoaded;
  window.onGapiLoaded = function () {
    originalCallback();
  };
}

// Do not auto-initialize auth; initialize on demand when the user clicks sign-in.
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", function () {
    if (typeof gapi === "undefined") {
      window.onGapiLoaded = initGoogleAuth;
    }
  });
} else {
  if (typeof gapi === "undefined") {
    window.onGapiLoaded = initGoogleAuth;
  }
}
