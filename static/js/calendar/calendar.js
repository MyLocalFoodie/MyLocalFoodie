// Calendar Component JavaScript
// Handles calendar widget interactions and event management

(function() {
  'use strict';

  // Wait for DOM to be ready
  document.addEventListener('DOMContentLoaded', initCalendar);

  function initCalendar() {
    // Update today's date label in the calendar summary card
    updateTodayLabel();

    // Initialize event form handlers
    initEventForm();

    // Initialize calendar settings form
    initSettingsForm();

    // Initialize date pickers with today's date
    initDatePickers();
  }

  /**
   * Update the "Today" label with a nicely formatted date
   */
  function updateTodayLabel() {
    const todayLabel = document.querySelector('[data-mlf-calendar-today-label]');
    if (!todayLabel) return;

    const today = new Date();
    const formatted = today.toLocaleDateString('en-AU', {
      weekday: 'short',
      day: 'numeric',
      month: 'short',
      year: 'numeric'
    });

    todayLabel.textContent = formatted;
  }

  /**
   * Initialize event form handlers
   */
  function initEventForm() {
    const form = document.querySelector('[data-mlf-calendar-event-form]');
    if (!form) return;

    // Clear form button
    const resetBtn = document.querySelector('[data-mlf-calendar-reset-form]');
    if (resetBtn) {
      resetBtn.addEventListener('click', () => {
        form.reset();
        const eventIdField = form.querySelector('[data-mlf-calendar-event-id]');
        if (eventIdField) eventIdField.value = '';
      });
    }

    // Handle form submission
    form.addEventListener('submit', handleEventFormSubmit);

    // Listen for edit event button clicks
    document.addEventListener('click', (e) => {
      const editBtn = e.target.closest('[data-mlf-calendar-edit-event]');
      if (editBtn) {
        populateEventForm(editBtn);
      }
    });
  }

  /**
   * Populate event form with data from edit button
   */
  function populateEventForm(btn) {
    const form = document.querySelector('[data-mlf-calendar-event-form]');
    if (!form) return;

    const eventData = {
      id: btn.dataset.eventId || '',
      title: btn.dataset.eventTitle || '',
      date: btn.dataset.eventDate || '',
      timeStart: btn.dataset.eventTimeStart || '',
      timeEnd: btn.dataset.eventTimeEnd || '',
      type: btn.dataset.eventType || 'event',
      location: btn.dataset.eventLocation || ''
    };

    // Populate form fields
    const titleField = form.querySelector('#event_title');
    const dateField = form.querySelector('#event_date');
    const timeStartField = form.querySelector('#event_time_start');
    const timeEndField = form.querySelector('#event_time_end');
    const typeField = form.querySelector('#event_type');
    const locationField = form.querySelector('#event_location');
    const idField = form.querySelector('[data-mlf-calendar-event-id]');

    if (titleField) titleField.value = eventData.title;
    if (dateField) dateField.value = eventData.date;
    if (timeStartField) timeStartField.value = eventData.timeStart;
    if (timeEndField) timeEndField.value = eventData.timeEnd;
    if (typeField) typeField.value = eventData.type;
    if (locationField) locationField.value = eventData.location;
    if (idField) idField.value = eventData.id;
  }

  /**
   * Handle event form submission
   */
  function handleEventFormSubmit(e) {
    e.preventDefault();

    const form = e.target;
    const formData = new FormData(form);

    // Get event data
    const eventData = {
      id: formData.get('event_id') || generateEventId(),
      title: formData.get('event_title'),
      date: formData.get('event_date'),
      time_start: formData.get('event_time_start'),
      time_end: formData.get('event_time_end'),
      type: formData.get('event_type'),
      location: formData.get('event_location'),
      notes: formData.get('event_notes')
    };

    // TODO: Send to backend API endpoint
    console.log('Event data:', eventData);

    // Show success message
    showNotification('Event saved successfully!', 'success');

    // Reset form
    form.reset();
    const eventIdField = form.querySelector('[data-mlf-calendar-event-id]');
    if (eventIdField) eventIdField.value = '';

    // Close modal after save
    setTimeout(() => {
      const modal = document.getElementById('calendar-modal');
      if (modal && window.modal) {
        window.modal.close('calendar-modal');
      }
    }, 1000);
  }

  /**
   * Initialize calendar settings form
   */
  function initSettingsForm() {
    const form = document.querySelector('[data-mlf-calendar-settings-form]');
    if (!form) return;

    // Handle radio button changes for calendar view type
    const viewRadios = form.querySelectorAll('input[name="calendar_view_type"]');
    viewRadios.forEach(radio => {
      radio.addEventListener('change', (e) => {
        // TODO: Send to backend API to save preference
        console.log('Calendar view changed to:', e.target.value);
        showNotification(`Calendar view changed to ${e.target.value}`, 'info');
      });
    });

    // Handle reminder dropdown change
    const reminderSelect = form.querySelector('#reminder_minutes');
    if (reminderSelect) {
      reminderSelect.addEventListener('change', (e) => {
        // TODO: Send to backend API to save preference
        console.log('Default reminder changed to:', e.target.value, 'minutes');
      });
    }
  }

  /**
   * Initialize date pickers with today's date as default
   */
  function initDatePickers() {
    const dateField = document.querySelector('#event_date');
    if (!dateField && !dateField.value) {
      const today = new Date().toISOString().split('T')[0];
      dateField.value = today;
    }
  }

  /**
   * Generate a unique event ID
   */
  function generateEventId() {
    return 'evt_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
  }

  /**
   * Show notification message
   */
  function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg text-white transition-all duration-300 transform translate-x-0 ${
      type === 'success' ? 'bg-green-600' :
      type === 'error' ? 'bg-red-600' :
      'bg-blue-600'
    }`;
    notification.textContent = message;

    document.body.appendChild(notification);

    // Animate in
    requestAnimationFrame(() => {
      notification.style.transform = 'translateX(0)';
    });

    // Remove after 3 seconds
    setTimeout(() => {
      notification.style.transform = 'translateX(400px)';
      setTimeout(() => {
        notification.remove();
      }, 300);
    }, 3000);
  }

  // Make functions available globally if needed
  window.calendarAPI = {
    updateTodayLabel,
    showNotification
  };
})();
