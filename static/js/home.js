'use strict';

/* global window, document, fetch */

/**
 * HomeUI namespace to avoid polluting the global scope and clashing
 * with inline helpers defined in templates (e.g., closeModal()).
 */
(function HomeUIModule() {
  // -----------------------------------------------------------------------------
  // Constants
  // -----------------------------------------------------------------------------
  const PREVIEW_LIMIT = 3;
  const PREVIEW_CHARS_LIMIT = 150;

  // -----------------------------------------------------------------------------
  // Utilities
  // -----------------------------------------------------------------------------
  const safeJson = async (resp) => {
    try { return await resp.json(); } catch { return null; }
  };

  const formatEventDate = (dateLike) => {
    if (!dateLike) return '';
    const date = new Date(dateLike);
    // Match broader app locale use
    try {
      return new Intl.DateTimeFormat('en-AU', {
        weekday: 'short',
        month: 'short',
        day: 'numeric',
        hour: 'numeric',
        minute: '2-digit'
      }).format(date);
    } catch {
      return date.toLocaleString('en-AU');
    }
  };

  const stripHtml = (s) => (s || '').replace(/<[^>]*>/g, '').replace(/&[^;]+;/g, '');

  const formatTaskContent = (content) => {
    const sanitized = stripHtml(content);
    return sanitized.length > PREVIEW_CHARS_LIMIT
      ? `${sanitized.substring(0, PREVIEW_CHARS_LIMIT - 3)}...`
      : sanitized;
  };

  // -----------------------------------------------------------------------------
  // Modal helpers (namespaced; do NOT conflict with inline template functions)
  // -----------------------------------------------------------------------------
  const openModalById = (modalId) => {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    // Avoid the Google Keep modal by convention
    if (!modal.classList.contains('google-keep-modal')) {
      modal.classList.remove('hidden');
      document.body.style.overflow = 'hidden';
    }
  };

  const closeModalById = (modalId) => {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    modal.classList.add('hidden');
    document.body.style.overflow = '';
    if (!modal.classList.contains('google-keep-modal')) {
      // Refresh lightweight previews on close
      updateCalendarPreview();
      updateTasksPreview();
    }
  };

  const toggleModalById = (modalId) => {
    const modal = document.getElementById(modalId);
    if (!modal || modal.classList.contains('google-keep-modal')) return;
    if (modal.classList.contains('hidden')) openModalById(modalId);
    else closeModalById(modalId);
  };

  const wireModals = () => {
    // Triggers
    document.querySelectorAll('[data-modal-target]').forEach((el) => {
      el.addEventListener('click', () => {
        const modalId = el.getAttribute('data-modal-target');
        if (modalId) toggleModalById(modalId);
      });
    });

    // Close buttons
    document.querySelectorAll('.modal-close').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        const modal = btn.closest('[id$="Modal"]');
        if (modal && !modal.classList.contains('google-keep-modal')) {
          closeModalById(modal.id);
        }
      });
    });

    // Overlay click
    document.querySelectorAll('[id$="Modal"]').forEach((modal) => {
      modal.addEventListener('click', (e) => {
        if (e.target === modal && !modal.classList.contains('google-keep-modal')) {
          closeModalById(modal.id);
        }
      });
    });

    // ESC key
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        const visible = document.querySelector('[id$="Modal"]:not(.hidden):not(.google-keep-modal)');
        if (visible) closeModalById(visible.id);
      }
    });
  };

  // -----------------------------------------------------------------------------
  // Previews
  // -----------------------------------------------------------------------------
  const updateCalendarPreview = async () => {
    // Support both containers: legacy #calendar-preview and current #calendar-events
    const previewEl =
      document.getElementById('calendar-preview') ||
      document.getElementById('calendar-events');
    if (!previewEl) return;

    try {
      const resp = await fetch('/api/calendar/events?limit=' + PREVIEW_LIMIT, {
        credentials: 'same-origin',
        headers: { 'Accept': 'application/json' }
      });

      // Handle 404 gracefully (endpoint not implemented yet)
      if (resp.status === 404) {
        previewEl.innerHTML = `
          <div class="text-center text-gray-500 dark:text-gray-400 py-4">
            <i class="fas fa-calendar-alt text-2xl mb-2"></i>
            <p class="text-sm">Calendar integration coming soon</p>
          </div>`;
        return;
      }

      if (!resp.ok) throw new Error('Failed to fetch calendar events');
      const events = (await safeJson(resp)) || [];
      if (!Array.isArray(events) || events.length === 0) {
        previewEl.innerHTML = `
          <div class="text-center text-gray-500 dark:text-gray-400 py-4">
            <p>No upcoming events</p>
          </div>`;
        return;
      }

      const html = events.slice(0, PREVIEW_LIMIT).map((ev) => {
        const title = ev.summary || ev.title || 'Untitled';
        const start = (ev.start && (ev.start.dateTime || ev.start.date)) || ev.startTime || ev.start_date || '';
        return `
          <div class="p-2 bg-gray-50 rounded">
            <p class="font-semibold text-sm">${title}</p>
            <p class="text-xs text-gray-600">${formatEventDate(start)}</p>
          </div>`;
      }).join('');

      previewEl.innerHTML = `<div class="space-y-2">${html}</div>`;
    } catch (err) {
      // Gracefully show unavailable message instead of error
      previewEl.innerHTML = `
        <div class="text-center text-gray-500 dark:text-gray-400 py-4">
          <p class="text-sm">Calendar unavailable</p>
        </div>`;
    }
  };

  const updateTasksPreview = async () => {
    const previewEl = document.getElementById('tasks-preview');
    if (!previewEl) return;

    // Use NOTE_ID if provided by the template; otherwise skip quietly
    const noteId = (typeof window !== 'undefined' && window.NOTE_ID) ? String(window.NOTE_ID) : null;
    if (!noteId) {
      previewEl.innerHTML = `
        <div class="p-2">
          <h3 class="font-semibold mb-2">Notes</h3>
          <p class="text-sm text-gray-600">No note selected.</p>
        </div>`;
      return;
    }

    try {
      const resp = await fetch('/api/keep/note/' + encodeURIComponent(noteId), {
        credentials: 'same-origin',
        headers: { 'Accept': 'application/json' }
      });
      if (!resp.ok) throw new Error('Failed to fetch tasks');
      const note = (await safeJson(resp)) || {};
      previewEl.innerHTML = `
        <div class="p-2">
          <h3 class="font-semibold mb-2">${(note.title || 'Untitled')}</h3>
          <p class="text-sm text-gray-600 line-clamp-3">
            ${formatTaskContent(note.textContent || note.content || 'No content')}
          </p>
        </div>`;
    } catch (err) {
      // eslint-disable-next-line no-console
      console.error('Error updating tasks preview:', err);
    }
  };

  // -----------------------------------------------------------------------------
  // Init
  // -----------------------------------------------------------------------------
  document.addEventListener('DOMContentLoaded', () => {
    wireModals();
    updateCalendarPreview();
    updateTasksPreview();
  });

  // -----------------------------------------------------------------------------
  // Public API (optional)
  // -----------------------------------------------------------------------------
  window.HomeUI = {
    openModalById,
    closeModalById,
    toggleModalById,
    updateCalendarPreview,
    updateTasksPreview
  };
}());
