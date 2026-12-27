/* Light or dark: the person's saved choice, or the device's setting if they haven't chosen.
   Load it in <head> without defer, so the page never shows in the wrong colours first. */
(function () {
  const root = document.documentElement;
  const device = window.matchMedia('(prefers-color-scheme: dark)');
  let choice = null; // for this page, if the browser won't let us save

  function saved() {
    try { return localStorage.getItem('theme') || choice; } catch (_) { return choice; }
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
  }

  apply();
  device.addEventListener('change', apply);
  window.addEventListener('storage', apply); // changed in another tab
  document.addEventListener('DOMContentLoaded', apply);
  document.addEventListener('click', (event) => {
    if (!event.target.closest('[data-theme-toggle]')) return;
    choice = root.classList.contains('dark') ? 'light' : 'dark';
    try { localStorage.setItem('theme', choice); } catch (_) { /* lasts until the page is left */ }
    apply();
  });
})();
