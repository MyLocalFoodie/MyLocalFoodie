/**
 * Unified Sidebar Manager (stateful, a11y-ready)
 * Implements collapsed/peek/expanded per 20251030T1246_sidebar_update.md
 * Persists pinned state and restores dropdowns safely.
 */

class UnifiedSidebarManager {
  constructor() {
    this.sidebar = document.getElementById('sidebar');
    if (!this.sidebar) {
      console.error('Sidebar element not found');
      return;
    }

    // Elements
    this.toggleBtn = document.getElementById('sidebar-toggle');
    this.dropdownToggles = this.sidebar.querySelectorAll('.dropdown-toggle');
    this.dropdownMenus = this.sidebar.querySelectorAll('.dropdown-menu');
    this.sidebarTexts = this.sidebar.querySelectorAll('.sidebar-text');
    this.sidebarArrows = this.sidebar.querySelectorAll('.sidebar-arrow');
    this.utilities = this.sidebar.querySelector('.sidebar__utilities');
    this.navLinks = this.sidebar.querySelectorAll('a[href]');

    // State
    this.state = 'collapsed'; // 'collapsed' | 'peek' | 'expanded'
    this.activeDropdowns = new Set();
    this.hoverTimeout = null;

    // Storage
    this.STORAGE_KEY = 'ui.sidebar.state';

    // Timing constants
    this.CONSTANTS = {
      HOVER_DELAY: 180,
      ANIMATION_DURATION: 300
    };

    this.init();
  }

  init() {
    this.attachEventListeners();
    this.restoreState();
    this.highlightActiveItems();
    this.autoExpandActiveDropdowns();
  }

  attachEventListeners() {
    // Hover for peek state (desktop / pointer-capable)
    this.sidebar.addEventListener('mouseenter', () => this.handleMouseEnter());
    this.sidebar.addEventListener('mouseleave', () => this.handleMouseLeave());

    // Toggle (pin/unpin)
    if (this.toggleBtn) {
      this.toggleBtn.addEventListener('click', () => this.handleToggleClick());
    }

    // Keyboard shortcut: Ctrl/Cmd + \
    document.addEventListener('keydown', (e) => {
      const isAccel = e.ctrlKey || e.metaKey;
      if (isAccel && e.key === '\\') {
        e.preventDefault();
        this.togglePinned();
      }
    });

    // Dropdown toggles
    this.dropdownToggles.forEach((toggle) => {
      toggle.addEventListener('click', (e) => this.handleDropdownToggle(e));
      toggle.addEventListener('keydown', (e) => this.handleDropdownKeydown(e));
    });

    // Outside click closes dropdowns (not the sidebar)
    document.addEventListener('click', (e) => {
      if (!this.sidebar.contains(e.target)) {
        this.closeAllDropdowns();
      }
    });

    // Save on unload
    window.addEventListener('beforeunload', () => this.saveState());

    // Nav link click hook
    this.navLinks.forEach((link) => {
      link.addEventListener('click', () => this.saveState());
    });
  }

  /* ---------- State machine ---------- */

  applyState(next) {
    if (next === this.state) return;
    this.state = next;

    // Width + state classes
    const isCollapsed = next === 'collapsed';
    const isExpandedPinned = next === 'expanded';

    this.sidebar.classList.toggle('is-collapsed', isCollapsed);
    this.sidebar.classList.toggle('is-pinned', isExpandedPinned);

    // Width control
    if (isCollapsed) {
      this.sidebar.classList.add('w-16');
      this.sidebar.classList.remove('w-64');
    } else {
      this.sidebar.classList.add('w-64');
      this.sidebar.classList.remove('w-16');
    }

    // Labels visibility: use Tailwind sr-only to keep for a11y
    this.sidebarTexts.forEach((el) => {
      el.classList.toggle('sr-only', isCollapsed);
    });

    // Chevron arrows opacity (visible when not collapsed)
    this.sidebarArrows.forEach((el) => {
      el.classList.toggle('opacity-0', isCollapsed);
      el.classList.toggle('opacity-100', !isCollapsed);
    });

    // Utilities block
    if (this.utilities) {
      this.utilities.classList.toggle('hidden', isCollapsed);
    }

    // ARIA updates
    this.sidebar.setAttribute('aria-expanded', String(isExpandedPinned));
    if (this.toggleBtn) {
      this.toggleBtn.setAttribute('aria-label', isExpandedPinned ? 'Collapse sidebar' : 'Expand sidebar');
      this.toggleBtn.title = isExpandedPinned ? 'Collapse sidebar' : 'Expand sidebar';
    }
  }

  setCollapsed() { this.applyState('collapsed'); }
  setPeek() { if (this.state === 'collapsed') this.applyState('peek'); }
  setExpanded() { this.applyState('expanded'); }

  /* ---------- Hover handlers (peek) ---------- */

  handleMouseEnter() {
    if (this.state === 'collapsed') this.setPeek();
  }

  handleMouseLeave() {
    if (this.activeDropdowns.size > 0) return; // keep open while interacting
    if (this.state === 'expanded') return; // pinned
    clearTimeout(this.hoverTimeout);
    this.hoverTimeout = setTimeout(() => this.setCollapsed(), this.CONSTANTS.HOVER_DELAY);
  }

  /* ---------- Toggle / Persistence ---------- */

  handleToggleClick() {
    this.togglePinned();
  }

  togglePinned() {
    if (this.state === 'expanded') {
      // Expanded → Collapsed
      this.setCollapsed();
      this.persistPinned(false);
    } else {
      // Collapsed/Peek → Expanded
      this.setExpanded();
      this.persistPinned(true);
    }
    this.saveState();
  }

  persistPinned(pinned) {
    try {
      const stored = this.readStorage() || {};
      stored.pinned = !!pinned;
      localStorage.setItem(this.STORAGE_KEY, JSON.stringify(stored));
    } catch { /* no-op */ }
  }

  saveState() {
    try {
      const payload = {
        pinned: this.state === 'expanded',
        activeDropdowns: Array.from(this.activeDropdowns),
        ts: Date.now()
      };
      localStorage.setItem(this.STORAGE_KEY, JSON.stringify(payload));
    } catch { /* no-op */ }
  }

  readStorage() {
    const raw = localStorage.getItem(this.STORAGE_KEY);
    if (!raw) return null;
    try { return JSON.parse(raw); } catch { return null; }
  }

  restoreState() {
    const data = this.readStorage();
    // Default: collapsed on desktop
    const pinned = data?.pinned === true;
    if (pinned) {
      this.setExpanded();
    } else {
      this.setCollapsed();
    }

    // Restore dropdowns (best-effort)
    if (Array.isArray(data?.activeDropdowns)) {
      data.activeDropdowns.forEach((id) => {
        const menu = document.getElementById(id);
        const toggle = this.sidebar.querySelector(`[data-target="${id}"]`);
        if (menu && toggle && !menu.classList.contains('open')) {
          setTimeout(() => this.openDropdown(toggle, menu), 100);
        }
      });
    }
  }

  /* ---------- Dropdowns ---------- */

  handleDropdownToggle(e) {
    e.preventDefault();
    e.stopPropagation();

    const toggle = e.currentTarget;
    const targetId = toggle.getAttribute('data-target');
    if (!targetId) return;
    const menu = document.getElementById(targetId);
    if (!menu) return;

    // Ensure visible while interacting
    if (this.state !== 'expanded') this.setPeek();

    this.toggleDropdown(toggle, menu);
  }

  handleDropdownKeydown(e) {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      this.handleDropdownToggle(e);
    } else if (e.key === 'Escape') {
      this.closeAllDropdowns();
      if (this.state === 'peek') this.setCollapsed();
    }
  }

  toggleDropdown(toggle, menu) {
    const isOpen = menu.classList.contains('open');
    const level = this.getDropdownLevel(menu);

    this.closeSiblingDropdowns(menu, level);

    if (isOpen) {
      this.closeDropdown(toggle, menu);
    } else {
      this.openDropdown(toggle, menu);
    }
  }

  openDropdown(toggle, menu) {
    menu.classList.add('open');
    toggle.classList.add('active');
    toggle.setAttribute('aria-expanded', 'true');
    this.activeDropdowns.add(menu.id);

    // Rotate arrow
    const arrow = toggle.querySelector('.sidebar-arrow');
    if (arrow) arrow.style.transform = 'rotate(180deg)';
  }

  closeDropdown(toggle, menu) {
    menu.classList.remove('open');
    toggle.classList.remove('active');
    toggle.setAttribute('aria-expanded', 'false');
    this.activeDropdowns.delete(menu.id);

    const arrow = toggle.querySelector('.sidebar-arrow');
    if (arrow) arrow.style.transform = '';

    // Close nested
    const nestedMenus = menu.querySelectorAll('.dropdown-menu');
    nestedMenus.forEach((nested) => {
      const nestedToggle = this.sidebar.querySelector(`[data-target="${nested.id}"]`);
      if (nestedToggle && nested.classList.contains('open')) {
        this.closeDropdown(nestedToggle, nested);
      }
    });
  }

  closeAllDropdowns() {
    this.dropdownMenus.forEach((menu) => {
      const toggle = this.sidebar.querySelector(`[data-target="${menu.id}"]`);
      if (toggle && menu.classList.contains('open')) {
        this.closeDropdown(toggle, menu);
      }
    });
  }

  closeSiblingDropdowns(targetMenu, targetLevel) {
    const container = this.getDropdownContainer(targetMenu, targetLevel);
    const siblingMenus = container.querySelectorAll(':scope > .sidebar-item .dropdown-menu, :scope > li .dropdown-menu');
    siblingMenus.forEach((menu) => {
      if (menu !== targetMenu && menu.classList.contains('open')) {
        const toggle = this.sidebar.querySelector(`[data-target="${menu.id}"]`);
        if (toggle) this.closeDropdown(toggle, menu);
      }
    });
  }

  getDropdownLevel(menu) {
    let level = 0;
    let p = menu.parentElement;
    while (p && p !== this.sidebar) {
      if (p.classList.contains('dropdown-menu')) level++;
      p = p.parentElement;
    }
    return level;
    }

  getDropdownContainer(menu, level) {
    if (level === 0) return this.sidebar;
    let p = menu.parentElement;
    let current = 0;
    while (p && p !== this.sidebar) {
      if (p.classList.contains('dropdown-menu')) {
        current++;
        if (current === level) return p;
      }
      p = p.parentElement;
    }
    return this.sidebar;
  }

  /* ---------- Active link helpers ---------- */

  highlightActiveItems() {
    const currentEndpoint = document.body.dataset.endpoint;
    if (!currentEndpoint) return;

    this.navLinks.forEach((link) => {
      const href = link.getAttribute('href');
      if (href && this.isActiveLink(href, currentEndpoint)) {
        link.classList.add('bg-blue-600', 'text-white');
      }
    });
  }

  isActiveLink(href, endpoint) {
    const cleanHref = href.replace(/^\//, '');
    return endpoint.includes(cleanHref) || cleanHref.includes(endpoint);
  }

  autoExpandActiveDropdowns() {
    const activeLinks = this.sidebar.querySelectorAll('a.bg-blue-600');
    activeLinks.forEach((link) => {
      let parentMenu = link.closest('.dropdown-menu');
      while (parentMenu) {
        const toggle = this.sidebar.querySelector(`[data-target="${parentMenu.id}"]`);
        if (toggle && !parentMenu.classList.contains('open')) {
          this.openDropdown(toggle, parentMenu);
        }
        const parentToggle = toggle ? toggle.closest('.dropdown-menu') : null;
        parentMenu = parentToggle;
      }
    });
  }

  /* ---------- Public API ---------- */

  expandAll() {
    this.setExpanded();
    this.dropdownMenus.forEach((menu) => {
      const toggle = this.sidebar.querySelector(`[data-target="${menu.id}"]`);
      if (toggle && !menu.classList.contains('open')) {
        this.openDropdown(toggle, menu);
      }
    });
  }

  collapseAll() {
    this.closeAllDropdowns();
    this.setCollapsed();
  }

  navigateTo(endpoint) {
    const link = this.sidebar.querySelector(`a[href*="${endpoint}"]`);
    if (link) link.click();
  }
}

/* Global initializer */
document.addEventListener('DOMContentLoaded', function () {
  window.sidebarManager = new UnifiedSidebarManager();

  // Optional dev helpers
  if (window.location.hostname === 'localhost' || window.location.hostname.includes('dev')) {
    window.debugSidebar = {
      state: () => window.sidebarManager?.state,
      expandAll: () => window.sidebarManager?.expandAll(),
      collapseAll: () => window.sidebarManager?.collapseAll()
    };
  }
});

// CJS export (if bundled)
if (typeof module !== 'undefined' && module.exports) {
  module.exports = UnifiedSidebarManager;
}
