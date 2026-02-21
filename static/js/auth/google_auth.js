/**
 * Google Authentication Integration (Modern GIS Version)
 * 
 * This script handles Google Sign-In using the modern Google Identity Services (GIS) library.
 * It maintains backward compatibility with existing styling and function names where possible.
 */

'use strict';

// Track initialization state
let googleAuthInitialized = false;
let googleConfig = null;

/**
 * Initialize Google Sign-In
 * Fetches configuration from the server and loads the GIS library.
 */
async function initGoogleAuth() {
    if (googleAuthInitialized) return;

    try {
        // Fetch config from server
        const response = await fetch("/auth/google-config");
        if (!response.ok) throw new Error("Failed to fetch Google config");
        
        googleConfig = await response.json();
        if (!googleConfig.client_id) throw new Error("Missing client_id in Google config");

        // Load the GIS library if not already loaded
        if (typeof google === 'undefined' || !google.accounts) {
            await loadScript("https://accounts.google.com/gsi/client");
        }

        // Initialize the Google Identity Services client
        google.accounts.id.initialize({
            client_id: googleConfig.client_id,
            callback: handleCredentialResponse,
            auto_select: false,
            cancel_on_tap_outside: true
        });

        googleAuthInitialized = true;
        console.log("Google Auth initialized successfully");
    } catch (error) {
        console.error("Google Auth setup failed:", error);
        showError("Authentication Error", "Failed to initialize Google authentication. Please refresh the page.");
    }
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
async function handleCredentialResponse(response) {
    const id_token = response.credential;
    
    // Show loading overlay
    const loadingOverlay = document.getElementById("loading-overlay");
    if (loadingOverlay) {
        loadingOverlay.classList.remove("hidden");
    }

    try {
        // Get the redirect URL from input or query parameters
        const nextInput = document.querySelector('input[name="next"]');
        const nextUrl = nextInput ? nextInput.value : "/auth/dashboard";

        // Send token to backend for verification
        const authResponse = await fetch("/auth/login/google", {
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

        const data = await authResponse.json();

        if (data.success) {
            // Store authentication token if provided
            if (data.token) {
                sessionStorage.setItem("access_token", data.token);
            }

            // Redirect to the URL provided by the server
            window.location.href = data.redirect_url;
        } else {
            showError("Authentication failed", data.message || "Unable to verify your Google account.");
        }
    } catch (error) {
        console.error("Google sign-in error:", error);
        showError("Authentication Error", "There was a problem authenticating with Google. Please try again.");
    } finally {
        // Hide loading overlay
        if (loadingOverlay) {
            loadingOverlay.classList.add("hidden");
        }
    }
}

/**
 * Trigger Google Sign-In flow
 * This is called when the user clicks the Google Sign-In button.
 */
function handleGoogleSignIn() {
    if (!googleAuthInitialized) {
        initGoogleAuth().then(() => {
            google.accounts.id.prompt();
        });
    } else {
        google.accounts.id.prompt();
    }
}

/**
 * Show error message to user
 */
function showError(title, message) {
    const loginErrors = document.getElementById('login-errors');
    if (loginErrors) {
        loginErrors.classList.remove('hidden');
        const errorMessage = loginErrors.querySelector('p');
        if (errorMessage) errorMessage.textContent = `${title}: ${message}`;
    } else {
        alert(`${title}: ${message}`);
    }
}

// Initialize when the document is ready
document.addEventListener("DOMContentLoaded", function () {
    // Set up event listeners for Google sign-in buttons
    const googleButtons = document.querySelectorAll("#google-signin-btn, .google-signin-btn, .google-btn");
    googleButtons.forEach((button) => {
        // Prevent default form submission if it's inside a form
        button.addEventListener("click", (e) => {
            e.preventDefault();
            handleGoogleSignIn();
        });
    });

    // Pre-initialize Google Auth
    initGoogleAuth();
});
