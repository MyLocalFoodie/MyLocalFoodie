(function () {
  const drawer   = document.getElementById('drawer');
  const panel    = document.getElementById('drawer-panel');
  const openBtn  = document.getElementById('drawer-open');
  const closeBtn = document.getElementById('drawer-close');

  if (!drawer || !panel || !openBtn || !closeBtn) return;

  function openDrawer() {
    if (!drawer.open) drawer.showModal();
    panel.setAttribute('data-open', '');
    openBtn.setAttribute('aria-expanded', 'true');
  }
  function closeDrawer() {
    panel.removeAttribute('data-open');
    openBtn.setAttribute('aria-expanded', 'false');
    if (drawer.open) drawer.close();
  }
  function onBackdrop(e) { if (e.target === drawer) closeDrawer(); }

  drawer.addEventListener('click', onBackdrop);
  openBtn.addEventListener('click', openDrawer);
  closeBtn.addEventListener('click', closeDrawer);
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && drawer.open) closeDrawer();
  });
})();
