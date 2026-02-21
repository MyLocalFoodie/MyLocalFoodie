/**
 * Google Authentication Integration (Modern GIS Version)
 * 
 * This script handles Google Sign-In using the modern Google Identity Services (GIS) library.
 * It maintains backward compatibility with existing styling and function names where possible.
 */

'use strict';

// Track initialization state
let googleAuthInitialized = false;
let googleAuthInitializing = false;
let googleConfig = null;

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
 * Initialize Google Sign-In
 * Fetches configuration from the server and loads the GIS library.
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
            // Load the GIS library if not already loaded
            if (typeof google === 'undefined' || !google.accounts || !google.accounts.id) {
                return loadScript("https://accounts.google.com/gsi/client").then(() => config);
            }
            return config;
        })
        .then(function (config) {
            // Initialize the Google Identity Services client
            google.accounts.id.initialize({
                client_id: config.client_id,
                callback: handleCredentialResponse,
                auto_select: false,
                cancel_on_tap_outside: true
            });

            googleAuthInitialized = true;
            googleAuthInitializing = false;
            console.log("Google Auth initialized successfully");
        })
        .catch(function (error) {
            console.error("Google Auth setup failed:", error);
            googleAuthInitializing = false;
            showError("Authentication Error", "Failed to initialize Google authentication. Please refresh the page.");
            return Promise.reject(error);
        });
}

/**
 * Helper to load external scripts
 */
function loadScript(src) {
    return new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = src;
        script.async = true;
        script.defer = true;
        script.onload = resolve;
        script.onerror = reject;
        document.head.appendChild(script);
    });
}

/**
 * Handle the credential response from Google
 */
function handleCredentialResponse(response) {
    if (!response || !response.credential) {
        showError('Authentication Error', 'No credential received from Google.');
        return;
    }

    const id_token = response.credential;
    const nextUrl = localStorage.getItem('redirect_after_login') || "/auth/dashboard";
    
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
            "X-CSRFToken": getCSRFToken(),
        },
        credentials: 'same-origin',
        body: JSON.stringify({
            id_token: id_token,
            next: nextUrl,
        }),
    })
    .then(function (resp) { return resp.json(); })
    .then(function (data) {
        if (data.success) {
            localStorage.removeItem('redirect_after_login');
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
    .catch(function (error) {
        console.error("Google sign-in error:", error);
        showError("Authentication Error", "There was a problem authenticating with Google. Please try again.");
    })
    .finally(function () {
        // Hide loading overlay
        if (loadingOverlay) {
            loadingOverlay.classList.add("hidden");
        }
    });
}

/**
 * Trigger Google Sign-In flow
 * This is called when the user clicks the Google Sign-In button.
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
 * Show error message to user
 */
function showError(title, message) {
    const loginErrors = document.getElementById('login-errors');
    const modal = document.getElementById('error-modal');
    const titleEl = document.getElementById('error-title');
    const messageEl = document.getElementById('error-message');

    if (loginErrors) {
        loginErrors.classList.remove('hidden');
        const errorMessage = loginErrors.querySelector('p');
        if (errorMessage) errorMessage.textContent = `${title}: ${message}`;
    } else if (modal && titleEl && messageEl) {
        titleEl.textContent = title;
        messageEl.textContent = message;
        modal.classList.remove('hidden');
    } else {
        alert(`${title}: ${message}`);
    }
}

function closeModal(modalId) {
    var modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('hidden');
    }
}

function getCSRFToken() {
    var token = document.querySelector('meta[name="csrf-token"]');
    return token ? token.content : '';
}

// Initialize when the document is ready
document.addEventListener("DOMContentLoaded", function () {
    // Set up event listeners for Google sign-in buttons
    const googleButtons = document.querySelectorAll("#google-signin-btn, .google-signin-btn, .google-btn");
    googleButtons.forEach((button) => {
        button.addEventListener("click", handleGoogleSignIn);
    });

    // Pre-fetch config for faster sign-in experience
    setTimeout(function () {
        if (!googleConfig && !googleAuthInitialized && !googleAuthInitializing) {
            fetchGoogleConfig().catch(function (err) {
                console.warn('Failed to pre-fetch Google config:', err);
            });
        }
    }, 1000);
});
