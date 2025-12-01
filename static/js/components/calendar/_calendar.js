// static/js/calendar/booking_calendar.js
// MyLocalFoodie Booking Calendar + Event/Settings integration

(function (window, document) {
  "use strict";

  const GLOBAL_KEY = "MyLocalFoodie";
  const WIDGET_KEY = "bookingCalendar";

  const MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
  ];
  const DOW_NAMES_LONG = [
    "Sunday", "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday"
  ];

  function toISODateString(date) {
    const y = date.getFullYear();
    const m = String(date.getMonth() + 1).padStart(2, "0");
    const d = String(date.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
  }

  function formatLongDate(date) {
    const dow = DOW_NAMES_LONG[date.getDay()];
    const month = MONTH_NAMES[date.getMonth()];
    return `${dow}, ${month} ${date.getDate()}`;
  }

  function parseInitialDate(attr) {
    if (!attr || attr === "today") {
      return new Date();
    }
    const parsed = new Date(attr);
    return isNaN(parsed.getTime()) ? new Date() : parsed;
  }

  function buildMonthMatrix(year, monthIndex) {
    const first = new Date(year, monthIndex, 1);
    const startDow = (first.getDay() + 6) % 7; // Monday = 0
    const matrix = [];
    let dayOffset = 1 - startDow;

    for (let week = 0; week < 6; week++) {
      const row = [];
      for (let dow = 0; dow < 7; dow++) {
        row.push(new Date(year, monthIndex, dayOffset));
        dayOffset++;
      }
      matrix.push(row);
    }
    return matrix;
  }

  function initCalendar(root) {
    if (!root || root._mlfBookingCalendarInitialised) return;
    root._mlfBookingCalendarInitialised = true;

    const defaultDateAttr = root.getAttribute("data-default-date") || "today";

    let slotsByDate = {};
    const jsonSlotsByDate = root.getAttribute("data-slots-by-date");
    if (jsonSlotsByDate) {
      try {
        slotsByDate = JSON.parse(jsonSlotsByDate);
      } catch (err) {
        console.warn("[BookingCalendar] Invalid data-slots-by-date JSON", err);
      }
    }

    let defaultSlots = ["09:00", "10:00", "11:00", "12:00", "13:00"];
    const jsonDefaultSlots = root.getAttribute("data-default-slots");
    if (jsonDefaultSlots) {
      try {
        const parsed = JSON.parse(jsonDefaultSlots);
        if (Array.isArray(parsed) && parsed.length) {
          defaultSlots = parsed;
        }
      } catch (err) {
        console.warn("[BookingCalendar] Invalid data-default-slots JSON", err);
      }
    }

    let currentDate = parseInitialDate(defaultDateAttr);
    let viewYear = currentDate.getFullYear();
    let viewMonth = currentDate.getMonth();
    let selectedDate = new Date(currentDate);
    let selectedTime = null;

    const monthLabelEl = root.querySelector("[data-mlf-calendar-month-label]");
    const daysContainer = root.querySelector("[data-mlf-calendar-days]");
    const dateLabelEl = root.querySelector("[data-mlf-calendar-selected-date-label]");
    const timeSlotsEl = root.querySelector("[data-mlf-calendar-time-slots]");
    const inputDateEl = root.querySelector("[data-mlf-calendar-input-date]");
    const inputTimeEl = root.querySelector("[data-mlf-calendar-input-time]");
    const prevBtn = root.querySelector("[data-mlf-calendar-prev]");
    const nextBtn = root.querySelector("[data-mlf-calendar-next]");

    if (!monthLabelEl || !daysContainer || !dateLabelEl || !timeSlotsEl) {
      console.warn("[BookingCalendar] Missing required DOM nodes; aborting init.");
      return;
    }

    // optional: form integration (event form lives in the same shell)
    const shell = root.closest("[data-mlf-calendar-shell], [data-mlf-calendar-modal-shell]") || root;
    const eventForm = shell.querySelector("[data-mlf-calendar-event-form]");
    const eventIdInput = eventForm ? eventForm.querySelector("[data-mlf-calendar-event-id]") : null;
    const eventDateInput = eventForm ? eventForm.querySelector("#event_date") : null;
    const eventTimeStartInput = eventForm ? eventForm.querySelector("#event_time_start") : null;
    const eventTimeEndInput = eventForm ? eventForm.querySelector("#event_time_end") : null;
    const resetFormBtn = eventForm ? eventForm.querySelector("[data-mlf-calendar-reset-form]") : null;

    function renderCalendar() {
      monthLabelEl.textContent = `${MONTH_NAMES[viewMonth]} ${viewYear}`;

      const matrix = buildMonthMatrix(viewYear, viewMonth);
      const today = new Date();
      const todayISO = toISODateString(today);
      const selectedISO = toISODateString(selectedDate);
      const currentMonthIndex = viewMonth;

      const frag = document.createDocumentFragment();

      matrix.forEach(row => {
        row.forEach(date => {
          const button = document.createElement("button");
          const dateISO = toISODateString(date);
          const inCurrentMonth = date.getMonth() === currentMonthIndex;

          button.type = "button";
          button.dataset.date = dateISO;

          const baseClasses = [
            "w-10", "h-10", "mx-auto",
            "flex", "items-center", "justify-center",
            "rounded-full", "text-sm", "font-medium",
            "transition", "duration-150",
            "focus:outline-none", "focus-visible:ring-2", "focus-visible:ring-offset-2",
            "focus-visible:ring-blue-500", "focus-visible:ring-offset-white",
            "dark:focus-visible:ring-offset-slate-900",
            "cursor-pointer"
          ];

          if (!inCurrentMonth) {
            baseClasses.push("text-slate-300", "dark:text-slate-600");
          } else {
            baseClasses.push(
              "text-slate-700", "dark:text-slate-100",
              "hover:bg-slate-100", "dark:hover:bg-slate-800"
            );
          }

          if (dateISO === todayISO) {
            baseClasses.push("ring-1", "ring-blue-500/60");
          }

          if (dateISO === selectedISO) {
            baseClasses.push(
              "bg-blue-600", "text-white",
              "hover:bg-blue-600", "dark:hover:bg-blue-600",
              "ring-0"
            );
          }

          button.className = baseClasses.join(" ");
          button.textContent = String(date.getDate());

          button.addEventListener("click", () => handleDateClick(date));

          frag.appendChild(button);
        });
      });

      while (daysContainer.firstChild) {
        daysContainer.removeChild(daysContainer.firstChild);
      }
      daysContainer.appendChild(frag);

      updateSelectedDateUI();
      renderTimeSlots();
    }

    function updateSelectedDateUI() {
      if (!selectedDate) return;
      dateLabelEl.textContent = formatLongDate(selectedDate);
      const iso = toISODateString(selectedDate);
      if (inputDateEl) inputDateEl.value = iso;
      if (eventDateInput) eventDateInput.value = iso;
    }

    function getSlotsForDate(date) {
      const iso = toISODateString(date);
      if (slotsByDate && Object.prototype.hasOwnProperty.call(slotsByDate, iso)) {
        const val = slotsByDate[iso];
        if (Array.isArray(val) && val.length) return val;
      }
      return defaultSlots;
    }

    function renderTimeSlots() {
      const slots = selectedDate ? getSlotsForDate(selectedDate) : [];
      const frag = document.createDocumentFragment();

      if (!slots.length) {
        const empty = document.createElement("p");
        empty.className = "text-sm text-slate-400 dark:text-slate-500";
        empty.textContent = "No time slots available for this date.";
        frag.appendChild(empty);
      } else {
        slots.forEach(time => {
          const button = document.createElement("button");
          button.type = "button";
          button.dataset.time = time;

          const baseClasses = [
            "w-full",
            "py-3",
            "border",
            "rounded-xl",
            "text-sm",
            "font-medium",
            "text-blue-600",
            "border-blue-200",
            "hover:bg-blue-50",
            "hover:border-blue-400",
            "dark:text-blue-300",
            "dark:border-blue-700",
            "dark:hover:bg-blue-900/40",
            "transition",
            "duration-150",
            "flex",
            "items-center",
            "justify-between",
            "px-4",
            "cursor-pointer"
          ];

          if (selectedTime === time) {
            baseClasses.push(
              "bg-blue-600",
              "text-white",
              "border-blue-600",
              "hover:bg-blue-600"
            );
          }

          button.className = baseClasses.join(" ");
          button.textContent = time;

          button.addEventListener("click", () => handleTimeClick(time));

          frag.appendChild(button);
        });
      }

      while (timeSlotsEl.firstChild) {
        timeSlotsEl.removeChild(timeSlotsEl.firstChild);
      }
      timeSlotsEl.appendChild(frag);
    }

    function handleDateClick(date) {
      selectedDate = new Date(date);
      selectedTime = null;
      if (inputTimeEl) inputTimeEl.value = "";
      if (eventTimeStartInput) eventTimeStartInput.value = "";
      if (eventTimeEndInput) eventTimeEndInput.value = "";
      renderCalendar();
      dispatchSelectionEvent();
    }

    function handleTimeClick(time) {
      selectedTime = time;
      if (inputTimeEl) inputTimeEl.value = time;
      if (eventTimeStartInput && !eventTimeStartInput.value) {
        eventTimeStartInput.value = time;
      }
      renderTimeSlots();
      dispatchSelectionEvent();
    }

    function dispatchSelectionEvent() {
      if (!selectedDate) return;
      const detail = {
        root,
        date: toISODateString(selectedDate),
        time: selectedTime || null
      };
      const evt = new CustomEvent("mlf:booking-selected", { detail });
      root.dispatchEvent(evt);
    }

    function gotoPreviousMonth() {
      if (viewMonth === 0) {
        viewMonth = 11;
        viewYear -= 1;
      } else {
        viewMonth -= 1;
      }
      renderCalendar();
    }

    function gotoNextMonth() {
      if (viewMonth === 11) {
        viewMonth = 0;
        viewYear += 1;
      } else {
        viewMonth += 1;
      }
      renderCalendar();
    }

    if (prevBtn) prevBtn.addEventListener("click", gotoPreviousMonth);
    if (nextBtn) nextBtn.addEventListener("click", gotoNextMonth);

    // React to selection for the event form
    root.addEventListener("mlf:booking-selected", function (ev) {
      if (!eventForm || !ev.detail) return;
      if (eventDateInput) eventDateInput.value = ev.detail.date || "";
      if (eventTimeStartInput && ev.detail.time && !eventTimeStartInput.value) {
        eventTimeStartInput.value = ev.detail.time;
      }
    });

    if (resetFormBtn && eventForm) {
      resetFormBtn.addEventListener("click", function () {
        eventForm.reset();
        if (eventIdInput) eventIdInput.value = "";
        // ensure current selected date stays on date input
        if (eventDateInput && selectedDate) {
          eventDateInput.value = toISODateString(selectedDate);
        }
      });
    }

    if (eventForm) {
      eventForm.addEventListener("submit", function (ev) {
        // let app decide whether to prevent default (AJAX) or not.
        // Here we just dispatch a custom event and allow default submit.
        const payload = {
          id: eventIdInput ? eventIdInput.value || null : null,
          title: eventForm.event_title ? eventForm.event_title.value : null,
          date: eventDateInput ? eventDateInput.value : null,
          time_start: eventTimeStartInput ? eventTimeStartInput.value : null,
          time_end: eventTimeEndInput ? eventTimeEndInput.value : null
        };
        const custom = new CustomEvent("mlf:calendar-event-submit", {
          detail: payload
        });
        eventForm.dispatchEvent(custom);
      });
    }

    viewYear = currentDate.getFullYear();
    viewMonth = currentDate.getMonth();
    renderCalendar();
  }

  function initAllCalendars() {
    const nodes = document.querySelectorAll("[data-mlf-booking-calendar]");
    nodes.forEach(initCalendar);

    // Fill "Today" label in any summary cards
    const today = new Date();
    const todayLabel = `${MONTH_NAMES[today.getMonth()]} ${today.getDate()}, ${today.getFullYear()}`;
    document
      .querySelectorAll("[data-mlf-calendar-today-label]")
      .forEach(el => {
        if (!el.textContent.trim()) {
          el.textContent = todayLabel;
        }
      });

    // Hook "edit event" buttons to populate form when opening modal
    document
      .querySelectorAll("[data-mlf-calendar-edit-event]")
      .forEach(btn => {
        btn.addEventListener("click", function () {
          const shell =
            btn.closest("[data-mlf-calendar-shell]") ||
            document.querySelector("[data-mlf-calendar-modal-shell]") ||
            document;
          const eventForm = shell.querySelector("[data-mlf-calendar-event-form]");
          if (!eventForm) return;

          const idInput = eventForm.querySelector("[data-mlf-calendar-event-id]");
          const dateInput = eventForm.querySelector("#event_date");
          const titleInput = eventForm.querySelector("#event_title");
          const typeSelect = eventForm.querySelector("#event_type");
          const timeStartInput = eventForm.querySelector("#event_time_start");
          const timeEndInput = eventForm.querySelector("#event_time_end");
          const locInput = eventForm.querySelector("#event_location");
          const notesInput = eventForm.querySelector("#event_notes");

          if (idInput) idInput.value = btn.dataset.eventId || "";
          if (titleInput) titleInput.value = btn.dataset.eventTitle || "";
          if (dateInput && btn.dataset.eventDate) {
            dateInput.value = btn.dataset.eventDate;
          }
          if (typeSelect && btn.dataset.eventType) {
            typeSelect.value = btn.dataset.eventType;
          }
          if (timeStartInput) timeStartInput.value = btn.dataset.eventTimeStart || "";
          if (timeEndInput) timeEndInput.value = btn.dataset.eventTimeEnd || "";
          if (locInput) locInput.value = btn.dataset.eventLocation || "";
          if (notesInput && !notesInput.value) {
            notesInput.value = "";
          }
        });
      });
  }

  const global = (window[GLOBAL_KEY] = window[GLOBAL_KEY] || {});
  global.widgets = global.widgets || {};

  const widget = {
    initAll: initAllCalendars,
    initOne(root) {
      initCalendar(root);
    }
  };

  global.widgets[WIDGET_KEY] = widget;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initAllCalendars);
  } else {
    initAllCalendars();
  }
})(window, document);
