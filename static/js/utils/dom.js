/**
 * dom.js
 * DOM utility functions for querying elements
 */

/**
 * Query all elements matching the selector
 * @param {string} selector - CSS selector
 * @param {Element|Document} root - Root element to search from (defaults to document)
 * @returns {Array} Array of matching elements
 */
window._qsa = function(selector, root = document) {
  return Array.from(root.querySelectorAll(selector));
};

/**
 * Query single element matching the selector
 * @param {string} selector - CSS selector
 * @param {Element|Document} root - Root element to search from (defaults to document)
 * @returns {Element|null} First matching element or null
 */
window._qs = function(selector, root = document) {
  return root.querySelector(selector);
};
