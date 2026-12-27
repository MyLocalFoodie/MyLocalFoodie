/* Light or dark: the person's saved choice, or the device's setting if they haven't chosen.
   Load it in <head> without defer, so the page never shows in the wrong colours first. */
(function () {
  const root = document.documentElement;
  const device = window.matchMedia('(prefers-color-scheme: dark)');
  let choice = null; // for this page, if the browser won't let us save

  function saved() {
    try { return localStorage.getItem('theme') || choice; } catch (_) { return choice; }
  }

  // 'light', 'dark', or 'system' to clear the saved choice and follow the device
  function choose(theme) {
    choice = null;
    try {
      if (theme === 'system') localStorage.removeItem('theme');
      else localStorage.setItem('theme', theme);
    } catch (_) {
      choice = theme === 'system' ? null : theme; // lasts until the page is left
    }
    apply();
  }

  function apply() {
    const theme = saved();
    const dark = theme === 'dark' || (theme !== 'light' && device.matches);
    root.classList.toggle('dark', dark);
    // Pages that offer both let the browser draw pop-ups and form fields to match
    const scheme = document.querySelector('meta[name="color-scheme"]');
    if (scheme) scheme.content = dark ? 'dark' : 'light';
    document.querySelectorAll('[data-theme-toggle]').forEach((button) => {
      button.setAttribute('aria-pressed', String(dark));
      button.title = dark ? 'Switch to light mode' : 'Switch to dark mode';
    });
    // The Light / Dark / System default choice on the settings page
    const selected = theme === 'light' || theme === 'dark' ? theme : 'system';
    document.querySelectorAll('[data-theme-choice]').forEach((radio) => { radio.checked = radio.value === selected; });
  }

  apply();
  device.addEventListener('change', apply);
  window.addEventListener('storage', apply); // changed in another tab
  document.addEventListener('DOMContentLoaded', apply);
  document.addEventListener('click', (event) => {
    if (!event.target.closest('[data-theme-toggle]')) return;
    choose(root.classList.contains('dark') ? 'light' : 'dark');
  });
  document.addEventListener('change', (event) => {
    if (event.target.matches('[data-theme-choice]')) choose(event.target.value);
  });
})();
