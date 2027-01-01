// The slide-in menu, and the greeting and time above every page
(() => {
  const drawer = document.getElementById('drawer');
  // On short screens the menu scrolls, so make sure the page you're on is in view
  const showCurrent = (menu) => menu.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest' });
  showCurrent(document.querySelector('.app-menu-side'));
  document.getElementById('drawer-open').addEventListener('click', () => { drawer.showModal(); showCurrent(drawer); });
  document.getElementById('drawer-close').addEventListener('click', () => drawer.close());
  // The menu fills the dialog, so a click on the dialog itself is a click outside the menu
  drawer.addEventListener('click', (event) => { if (event.target === drawer) drawer.close(); });
  // The menu is always showing on wide screens, so a turned tablet doesn't need both
  window.matchMedia('(min-width: 64rem)').addEventListener('change', () => drawer.close());

  const greeting = document.getElementById('welcome-message');
  const time = document.getElementById('current-time');
  function update() {
    const now = new Date();
    const minutes = now.getHours() * 60 + now.getMinutes();
    const part = minutes >= 240 && minutes < 690 ? 'morning' : minutes >= 690 && minutes < 1020 ? 'afternoon' : 'evening';
    greeting.textContent = `Good ${part}, ${greeting.dataset.name}`;
    time.textContent = now.toLocaleTimeString('en-AU', { hour: 'numeric', minute: '2-digit', hour12: true });
  }
  update();
  setInterval(update, 60000);
})();
