/**
 * static/js/main.js
 * Shared JavaScript utilities used across all pages.
 * Loaded in base.html so every page has access to these helpers.
 */

'use strict';

/**
 * Capitalises the first letter of a string.
 * @param {string} str
 * @returns {string}
 */
function capitalize(str) {
  if (!str) return '';
  return str.charAt(0).toUpperCase() + str.slice(1);
}

/**
 * Mobile navigation menu toggle.
 * Runs on DOMContentLoaded so it works on every page that has the nav.
 */
document.addEventListener('DOMContentLoaded', () => {
  const btn  = document.getElementById('mobile-menu-btn');
  const menu = document.getElementById('mobile-menu');

  if (btn && menu) {
    btn.addEventListener('click', () => {
      const isOpen = !menu.classList.contains('hidden');
      menu.classList.toggle('hidden');
      btn.setAttribute('aria-expanded', String(!isOpen));
    });
  }
});