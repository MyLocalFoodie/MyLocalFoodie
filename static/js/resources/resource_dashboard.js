/**
 * static\js\resources\resource_dashboard.js
 * ------------------
 * Comprehensive JavaScript for the Resource Center dashboard.
 * 
 * Features:
 *   - Interactive carousel with overlapping tile effect
 *   - Dynamic content loading via AJAX
 *   - Sidebar navigation with dropdown menus
 *   - Accessibility enhancements
 *   - Search functionality
 *   - Loading indicators and error handling
 *   - Support for subcategories with proper navigation
 *
 * @author Le Repertoire
 * @version 2.1.0
 */

(function() {
  'use strict';

  /**
   * Resource Routes mapped to content keys.
   * Used for dynamically loading content into the main area.
   */
  const resourceRoutes = {
    // Main category dashboards
    'compliance-dashboard':     '/resources/compliance_dashboard.html',
    'employment-dashboard':     '/resources/employment_dashboard.html',
    'kitchen-dashboard':        '/resources/kitchen_dashboard.html',
    'restaurant-dashboard':     '/resources/restaurant_dashboard.html',
    'suppliers-dashboard':      '/resources/suppliers_dashboard.html',
    'venue-dashboard':          '/resources/venue_dashboard.html',
    'government-dashboard':     '/resources/government_dashboard.html',
    'resource-center':          '/resources/resource_center',
    
    // Kitchen subcategory dashboards
    'kitchen-butchery-dashboard': '/resources/kitchen/butchery_dashboard.html',
    'kitchen-forms-dashboard':    '/resources/kitchen/forms_dashboard.html',
    'kitchen-produce-dashboard':  '/resources/kitchen/produce_dashboard.html',
    
    // Restaurant subcategory dashboards
    'restaurant-aperitifs-dashboard': '/resources/restaurant/aperitifs_dashboard.html',
    'restaurant-wines-dashboard':     '/resources/restaurant/wines_dashboard.html',
    'restaurant-spirits-dashboard':   '/resources/restaurant/spirits_dashboard.html',
    
    // Venue routes
    'venue-history':        '/resources/venue/history',
    'venue-sequence':       '/resources/venue/sequence',
    'venue-emergency':      '/resources/venue/emergency',

    // Employment routes
    'employment-fair_work': '/resources/employment/fair_work',
    'payroll-award':        '/resources/employment/payroll/award_rates',
    'payroll-leave':        '/resources/employment/payroll/leave_entitlements',

    // Kitchen content routes
    'kitchen-butchery-beef':     '/resources/kitchen/butchery/beef',
    'kitchen-butchery-lamb':     '/resources/kitchen/butchery/lamb',
    'kitchen-butchery-pork':     '/resources/kitchen/butchery/pork',
    'kitchen-butchery-poultry':  '/resources/kitchen/butchery/poultry',
    'kitchen-butchery-game':     '/resources/kitchen/butchery/game',
    'kitchen-produce-winter':    '/resources/kitchen/produce/winter',
    'kitchen-produce-spring':    '/resources/kitchen/produce/spring',
    'kitchen-produce-summer':    '/resources/kitchen/produce/summer',
    'kitchen-produce-autumn':    '/resources/kitchen/produce/autumn',
    'kitchen-forms-temp_logs':   '/resources/kitchen/forms/temp_logs',
    'kitchen-forms-cleaning_schedules': '/resources/kitchen/forms/cleaning_schedules',
    'kitchen-forms-inventory':   '/resources/kitchen/forms/inventory',
    'kitchen-forms-prep_sheets': '/resources/kitchen/forms/prep_sheets',
    'kitchen-forms-incident_reports': '/resources/kitchen/forms/incident_reports',

    // Restaurant content routes
    'restaurant-cocktails':      '/resources/restaurant/cocktails',
    'restaurant-beers':          '/resources/restaurant/beers',
    'restaurant-wines-red':      '/resources/restaurant/wines/red',
    'restaurant-wines-white':    '/resources/restaurant/wines/white',
    'restaurant-wines-dessert':  '/resources/restaurant/wines/dessert',
    'restaurant-wines-sparkling':'/resources/restaurant/wines/sparkling',
    'restaurant-wines-fortified':'/resources/restaurant/wines/fortified',
    'restaurant-spirits-rums':   '/resources/restaurant/spirits/rums',
    'restaurant-spirits-whiskey':'/resources/restaurant/spirits/whiskey',
    'restaurant-spirits-bourbon':'/resources/restaurant/spirits/bourbon',
    'restaurant-spirits-gin':    '/resources/restaurant/spirits/gin',
    'restaurant-spirits-tequila':'/resources/restaurant/spirits/tequila',
    'restaurant-aperitifs':      '/resources/restaurant/aperitifs',

    // Compliance routes
    'compliance-food_safety':    '/resources/compliance/food_safety',
    'compliance-ohs':           '/resources/compliance/ohs',
    'compliance-rsa':           '/resources/compliance/rsa',
    'compliance-first_aid':     '/resources/compliance/first_aid',

    // Government routes
    'government-main':          '/resources/government',

    // Suppliers routes
    'suppliers-kitchen':        '/resources/suppliers/kitchen',
    'suppliers-restaurant':     '/resources/suppliers/restaurant',
    'suppliers-local':          '/resources/suppliers/local',
    'suppliers-sustainable':    '/resources/suppliers/sustainable'
  };

  // Ensure code runs only after DOM is fully loaded
  document.addEventListener('DOMContentLoaded', function() {
    initSidebar();
    initCarousel();
    initSearch();
    initNavigation();
    initAccessibility();
    
    console.info("resource_routes.js loaded successfully.");
  });

  /**
   * Carousel Component
   * Controls the main resource category carousel
   */
  function initCarousel() {
    // Core elements
    const items = document.querySelectorAll('.carousel-item');
    const prevBtn = document.getElementById('prevBtn');
    const nextBtn = document.getElementById('nextBtn');
    const container = document.querySelector('.carousel-container');
    const indicatorsContainer = document.querySelector('.carousel-indicators');
    
    // Early exit if carousel elements aren't found
    if (!container || !items.length) {
      console.warn('Carousel elements not found. Skipping carousel initialization.');
      return;
    }
    
    // Carousel state
    let currentIndex = 0;
    const totalItems = items.length;
    let autoSlideInterval;
    let isPaused = false;
    
    // Touch tracking variables
    let startX = 0;
    let currentX = 0;
    let xDiff = 0;
    
    /**
     * Creates indicator dots for each carousel item
     */
    function createIndicators() {
      if (!indicatorsContainer) return;
      
      // Clear any existing indicators
      indicatorsContainer.innerHTML = '';
      
      for (let i = 0; i < totalItems; i++) {
        const indicator = document.createElement('button');
        indicator.classList.add('indicator');
        indicator.setAttribute('role', 'tab');
        indicator.setAttribute('aria-label', `Go to slide ${i + 1}`);
        indicator.setAttribute('aria-selected', i === 0 ? 'true' : 'false');
        indicator.dataset.index = i;
        
        if (i === 0) {
          indicator.classList.add('active');
        }
        
        indicator.addEventListener('click', () => {
          goToSlide(i);
          restartAutoSlide();
        });
        
        indicatorsContainer.appendChild(indicator);
      }
    }
    
    /**
     * Updates the carousel display based on currentIndex
     */
    function updateCarousel() {
      try {
        items.forEach((item, index) => {
          // Remove all position classes first
          item.classList.remove('active', 'left', 'right', 'far-left', 'far-right');
          item.setAttribute('aria-hidden', 'true');
          
          // Calculate relative positions accounting for wrapping
          const diff = (index - currentIndex + totalItems) % totalItems;
          
          // Apply appropriate classes based on position
          if (diff === 0) {
            item.classList.add('active');
            item.setAttribute('aria-hidden', 'false');
          } else if (diff === 1 || diff === -(totalItems-1)) {
            item.classList.add('right');
          } else if (diff === 2 || diff === -(totalItems-2)) {
            item.classList.add('far-right');
          } else if (diff === -1 || diff === (totalItems-1)) {
            item.classList.add('left');
          } else if (diff === -2 || diff === (totalItems-2)) {
            item.classList.add('far-left');
          }
        });
        
        // Update indicator states
        const indicators = document.querySelectorAll('.indicator');
        indicators.forEach((indicator, index) => {
          indicator.classList.toggle('active', index === currentIndex);
          indicator.setAttribute('aria-selected', index === currentIndex ? 'true' : 'false');
        });
        
        // Announce to screen readers
        announceSlide(currentIndex + 1, totalItems);
      } catch (error) {
        console.error('Error updating carousel:', error);
      }
    }
    
    /**
     * Go to a specific slide by index
     * @param {number} index - The index to navigate to
     */
    function goToSlide(index) {
      if (index < 0 || index >= totalItems) {
        console.warn(`Invalid slide index: ${index}. Must be between 0 and ${totalItems - 1}.`);
        return;
      }
      
      currentIndex = index;
      updateCarousel();
    }
    
    /**
     * Navigate to the next slide
     */
    function nextSlide() {
      currentIndex = (currentIndex + 1) % totalItems;
      updateCarousel();
    }
    
    /**
     * Navigate to the previous slide
     */
    function prevSlide() {
      currentIndex = (currentIndex - 1 + totalItems) % totalItems;
      updateCarousel();
    }
    
    /**
     * Start auto-sliding with set interval
     */
    function startAutoSlide() {
      // Clear any existing interval first
      if (autoSlideInterval) {
        clearInterval(autoSlideInterval);
      }
      
      autoSlideInterval = setInterval(() => {
        if (!isPaused) {
          nextSlide();
        }
      }, 4000); // 4 second interval
    }
    
    /**
     * Restart auto-sliding (after user interaction)
     */
    function restartAutoSlide() {
      clearInterval(autoSlideInterval);
      startAutoSlide();
    }
    
    /**
     * Announce current slide position to screen readers
     * @param {number} current - Current slide number
     * @param {number} total - Total number of slides
     */
    function announceSlide(current, total) {
      const liveRegion = document.getElementById('carousel-live-region') || createLiveRegion();
      liveRegion.textContent = `Slide ${current} of ${total}`;
    }
    
    /**
     * Create live region for screen reader announcements
     * @returns {HTMLElement} - The live region element
     */
    function createLiveRegion() {
      const region = document.createElement('div');
      region.id = 'carousel-live-region';
      region.setAttribute('aria-live', 'polite');
      region.setAttribute('aria-atomic', 'true');
      region.className = 'sr-only';
      document.body.appendChild(region);
      return region;
    }
    
    /**
     * Touch event handlers
     */
    function handleTouchStart(e) {
      startX = e.touches[0].clientX;
      isPaused = true;
    }
    
    function handleTouchMove(e) {
      if (!startX) return;
      currentX = e.touches[0].clientX;
      xDiff = startX - currentX;
    }
    
    function handleTouchEnd() {
      if (Math.abs(xDiff) > 50) {
        if (xDiff > 0) {
          nextSlide();
        } else {
          prevSlide();
        }
      }
      startX = 0;
      xDiff = 0;
      isPaused = false;
      restartAutoSlide();
    }
    
    /**
     * Keyboard navigation handler
     * @param {KeyboardEvent} e - Keyboard event
     */
    function handleKeyDown(e) {
      // Only handle keyboard navigation when carousel is in view
      if (!isElementInViewport(container)) return;
      
      if (e.key === 'ArrowRight') {
        nextSlide();
        restartAutoSlide();
      } else if (e.key === 'ArrowLeft') {
        prevSlide();
        restartAutoSlide();
      }
    }
    
    /**
     * Check if element is in viewport
     * @param {HTMLElement} el - Element to check
     * @returns {boolean} - Whether element is in viewport
     */
    function isElementInViewport(el) {
      if (!el) return false;
      
      const rect = el.getBoundingClientRect();
      return (
        rect.top >= 0 &&
        rect.left >= 0 &&
        rect.bottom <= (window.innerHeight || document.documentElement.clientHeight) &&
        rect.right <= (window.innerWidth || document.documentElement.clientWidth)
      );
    }
    
    // Set up carousel button event listeners
    if (prevBtn && nextBtn) {
      nextBtn.addEventListener('click', () => {
        nextSlide();
        restartAutoSlide();
      });
      
      prevBtn.addEventListener('click', () => {
        prevSlide();
        restartAutoSlide();
      });
    }
    
    // Set up carousel container event listeners
    if (container) {
      container.addEventListener('mouseenter', () => {
        isPaused = true;
      });
      
      container.addEventListener('mouseleave', () => {
        isPaused = false;
      });
      
      container.addEventListener('touchstart', handleTouchStart, { passive: true });
      container.addEventListener('touchmove', handleTouchMove, { passive: true });
      container.addEventListener('touchend', handleTouchEnd);
    }
    
    // Global keyboard navigation
    document.addEventListener('keydown', handleKeyDown);
    
    // Pause auto-slide when tab is inactive using Page Visibility API
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        clearInterval(autoSlideInterval);
      } else {
        startAutoSlide();
      }
    });
    
    // Handle window resize events
    window.addEventListener('resize', debounce(() => {
      updateCarousel();
    }, 200));
    
    // Initialize carousel
    createIndicators();
    updateCarousel();
    startAutoSlide();
    
    // Setup category tile click handlers
    items.forEach(item => {
      // Check for subcategory classes
      const classList = Array.from(item.classList);
      const subcategory = getSubcategoryFromClasses(classList);
      
      const button = item.querySelector('button');
      if (button) {
        // Replace standard onclick with our content loading function if not already using loadContent
        const onclickAttr = button.getAttribute('onclick');
        
        if (onclickAttr && !onclickAttr.includes('loadContent') && !onclickAttr.includes('loadSubcategoryContent')) {
          // Extract the URL from the onclick attribute
          const match = onclickAttr.match(/location\.href=['"](.*?)['"]/);
          if (match && match[1]) {
            // Create a new click handler
            button.removeAttribute('onclick');
            button.addEventListener('click', function(e) {
              e.preventDefault();
              
              const url = match[1];
              // Extract path parts to determine how to load
              const pathParts = url.split('/').filter(part => part.length > 0);
              
              // Handle different path patterns
              if (pathParts.length >= 2 && pathParts[0] === 'resources') {
                const category = pathParts[1];
                
                if (pathParts.length >= 3) {
                  // It's a subcategory or content item
                  const subcategory = pathParts[2];
                  
                  // Check if it ends with _dashboard.html
                  if (subcategory.endsWith('_dashboard.html')) {
                    const subcat = subcategory.replace('_dashboard.html', '');
                    loadSubcategoryContent(category, subcat);
                  } else {
                    // It's a content page
                    let contentKey;
                    if (pathParts.length >= 4) {
                      // It's a nested content page (like wines/red)
                      contentKey = `${category}-${subcategory}-${pathParts[3]}`;
                    } else {
                      // It's a direct content page (like aperitifs)
                      contentKey = `${category}-${subcategory}`;
                    }
                    loadContent(contentKey, null);
                  }
                } else {
                  // It's a main category dashboard
                  loadContent(`${category}-dashboard`, null);
                }
              }
            });
          }
        }
      }
      
      // If item has subcategory classes, add direct click handler for the entire tile
      if (subcategory) {
        item.addEventListener('click', function(e) {
          // Only handle clicks on the tile itself, not on buttons or links inside
          if (e.target === this || e.target.closest('.tile-content') && !e.target.closest('button, a')) {
            loadSubcategoryContent(subcategory.category, subcategory.subcategory);
          }
        });
        
        // Make the tile look clickable
        item.style.cursor = 'pointer';
      }
    });
  }

  /**
   * Get subcategory information from class list
   * @param {Array} classList - Array of classes to check
   * @returns {Object|null} - { category, subcategory } or null if not found
   */
  function getSubcategoryFromClasses(classList) {
    // Kitchen subcategories
    if (classList.includes('kitchen-butchery')) return { category: 'kitchen', subcategory: 'butchery' };
    if (classList.includes('kitchen-forms')) return { category: 'kitchen', subcategory: 'forms' };
    if (classList.includes('kitchen-produce')) return { category: 'kitchen', subcategory: 'produce' };
    
    // Restaurant subcategories
    if (classList.includes('restaurant-aperitifs')) return { category: 'restaurant', subcategory: 'aperitifs' };
    if (classList.includes('restaurant-wines')) return { category: 'restaurant', subcategory: 'wines' };
    if (classList.includes('restaurant-spirits')) return { category: 'restaurant', subcategory: 'spirits' };
    if (classList.includes('restaurant-beers')) return { category: 'restaurant', subcategory: 'beers' };
    if (classList.includes('restaurant-cocktails')) return { category: 'restaurant', subcategory: 'cocktails' };
    
    // Check for wine subcategories
    for (const cls of classList) {
      if (cls.startsWith('wine-')) {
        return { category: 'restaurant', subcategory: 'wines' };
      }
    }
    
    // Suppliers subcategories
    for (const cls of classList) {
      if (cls.startsWith('suppliers-')) {
        const subcategory = cls.replace('suppliers-', '');
        return { category: 'suppliers', subcategory: subcategory };
      }
    }
    
    return null;
  }

  /**
   * Sidebar Functionality
   * Controls sidebar behavior and interactions
   */
  function initSidebar() {
    const sidebar = document.getElementById('sidebar');
    if (!sidebar) return;
    
    // Handle submenu interactions
    const submenuButtons = sidebar.querySelectorAll('button[aria-expanded]');
    submenuButtons.forEach(button => {
      button.addEventListener('click', function() {
        const isExpanded = this.getAttribute('aria-expanded') === 'true';
        
        // Toggle aria-expanded
        this.setAttribute('aria-expanded', !isExpanded);
        
        // Find target submenu
        const parentLi = this.closest('li');
        if (!parentLi) return;
        
        const submenu = parentLi.querySelector('.submenu');
        if (submenu) {
          submenu.classList.toggle('hidden', isExpanded);
        }
      });
    });

    // Handle direct resource links
    const resourceLinks = sidebar.querySelectorAll('a[href*="resources"]');
    resourceLinks.forEach(link => {
      link.addEventListener('click', function(e) {
        console.log('Resource link clicked:', this.href);
        
        // Check if this is a direct navigation or should use content loading
        const href = this.getAttribute('href');
        if (href && href.includes('/resources/')) {
          e.preventDefault();
          
          // Extract the route key from the URL
          const parts = href.split('/');
          let routeKey;
          
          if (parts.length >= 3) {
            // It's a main dashboard or direct resource
            if (parts[2] === '' || parts[2] === 'resource_center') {
              routeKey = 'resource-center';
            } else if (parts.length === 3) {
              // Main category dashboard
              routeKey = `${parts[2]}-dashboard`;
            } else if (parts.length === 4) {
              // Subcategory dashboard or content
              if (parts[3].includes('_dashboard')) {
                const subcategory = parts[3].replace('_dashboard.html', '');
                routeKey = `${parts[2]}-${subcategory}-dashboard`;
              } else {
                routeKey = `${parts[2]}-${parts[3]}`;
              }
            } else if (parts.length === 5) {
              // Nested content
              routeKey = `${parts[2]}-${parts[3]}-${parts[4]}`;
            }
          }
          
          if (routeKey) {
            loadContent(routeKey, this);
          } else {
            // Fall back to direct navigation
            window.location.href = href;
          }
        }
      });
    });
  }

  /**
   * Navigation Component
   * Handles category navigation in the top bar
   */
  function initNavigation() {
    const categoryLinks = document.querySelectorAll('.resource-nav a');
    
    categoryLinks.forEach(link => {
      link.addEventListener('click', function(e) {
        // Don't process Resource Center Home button
        if (this.textContent.trim() === 'Resource Center Home') return;

        // Links with a real URL navigate normally
        if (this.getAttribute('href') !== '#') return;
        
        e.preventDefault();
        
        // Remove active class from all links
        categoryLinks.forEach(catLink => {
          catLink.classList.remove('bg-indigo-50', 'text-indigo-600');
          catLink.classList.add('text-gray-700');
        });
        
        // Add active class to clicked link
        this.classList.add('bg-indigo-50', 'text-indigo-600');
        this.classList.remove('text-gray-700');
        
        // Get category data attribute if available, otherwise use text content
        let category = this.getAttribute('data-category');
        if (!category) {
          category = this.textContent.trim().toLowerCase();
          category = category.replace(/\s+/g, '-');
        }
        
        // Load the appropriate dashboard
        loadContent(`${category}-dashboard`, this);
      });
    });
  }

  /**
   * Search Functionality
   */
  function initSearch() {
    const searchInput = document.querySelector('input[placeholder="Search resources..."]');
    if (!searchInput) return;
    
    searchInput.addEventListener('keydown', function(e) {
      if (e.key === 'Enter') {
        performSearch(this.value.trim());
      }
    });
    
    function performSearch(query) {
      if (!query) return;
      
      showSpinner();
      
      fetch(`/resources/search?q=${encodeURIComponent(query)}`)
        .then(response => {
          if (!response.ok) {
            throw new Error(`Search failed with status ${response.status}`);
          }
          return response.text();
        })
        .then(html => {
          const mainContent = document.getElementById("main-content") || document.getElementById("rightLower");
          if (mainContent) {
            mainContent.innerHTML = html;
          } else {
            console.error('Main content element not found.');
          }
        })
        .catch(err => {
          showErrorMessage(`Search error: ${err.message}`);
        })
        .finally(() => {
          hideSpinner();
        });
    }
  }

  /**
   * Accessibility Enhancements
   */
  function initAccessibility() {
    ensureAriaAttributes();
    addSkipToContent();
    
    function ensureAriaAttributes() {
      document.querySelectorAll('button:not([aria-label])').forEach(button => {
        if (!button.textContent.trim() && !button.getAttribute('aria-label')) {
          const icon = button.querySelector('i, svg');
          if (icon) {
            const iconName = icon.className.split(' ')
              .find(cls => cls.startsWith('fa-'))?.replace('fa-', '');
            
            if (iconName) {
              button.setAttribute('aria-label', iconName.replace(/-/g, ' '));
            }
          }
        }
      });
    }
    
    function addSkipToContent() {
      const skipLink = document.createElement('a');
      skipLink.href = '#main-content';
      skipLink.className = 'sr-only focus:not-sr-only focus:absolute focus:top-0 focus:left-0 focus:z-50 focus:p-2 focus:bg-indigo-600 focus:text-white';
      skipLink.textContent = 'Skip to main content';
      
      document.body.insertBefore(skipLink, document.body.firstChild);
      
      const mainContent = document.querySelector('#rightLower');
      if (mainContent && !mainContent.id) {
        mainContent.id = 'main-content';
      }
    }
  }

  /**
   * Toggle show/hide a dropdown <ul> by its element ID.
   */
  function toggleDropdown(dropdownId) {
    const menu = document.getElementById(dropdownId);
    if (!menu) {
      console.warn(`Dropdown element with id "${dropdownId}" not found.`);
      return;
    }
    menu.classList.toggle('hidden');
  }

  /**
   * Load subcategory content based on category and subcategory
   */
  function loadSubcategoryContent(category, subcategory) {
    if (!category || !subcategory) return;
    
    const routeKey = `${category}-${subcategory}-dashboard`;
    loadContent(routeKey, null);
  }

  /**
   * Load partial content from a given route into the main content area.
   */
  function loadContent(key, menuItem) {
    if (menuItem) {
      highlightMenuItem(menuItem);
    }
    showSpinner();

    const url = resourceRoutes[key];
    if (!url) {
      console.error(`No route found for key: ${key}`);
      
      // Try direct URL navigation if resource route key not found
      if (key.includes('resources-') || key.includes('-dashboard')) {
        // Convert key to endpoint
        let endpoint = key.replace('resources-', '').replace('-', '/');
        
        // If it's a dashboard, format properly
        if (endpoint.includes('dashboard')) {
          endpoint = endpoint.replace('/dashboard', '_dashboard.html');
        }
        
        let directUrl = `/resources/${endpoint}`;
        console.log(`Attempting direct navigation to: ${directUrl}`);
        
        // Try the direct URL
        fetch(directUrl)
          .then(response => {
            if (response.ok) {
              return response.text();
            }
            throw new Error(`Route not found: ${directUrl}`);
          })
          .then(html => {
            const mainContent = document.getElementById("main-content") || document.getElementById("rightLower");
            if (mainContent) {
              mainContent.innerHTML = html;
            }
            hideSpinner();
          })
          .catch(err => {
            console.error(`Direct navigation failed: ${err.message}`);
            hideSpinner();
            showErrorMessage(`Navigation failed: ${err.message}`);
            
            // Last resort: try direct page navigation
            window.location.href = directUrl;
          });
        
        return;
      }
      
      hideSpinner();
      showErrorMessage(`No route found for: ${key}`);
      return;
    }

    fetch(url)
      .then(response => {
        if (!response.ok) {
          throw new Error(`Request failed with status ${response.status}`);
        }
        return response.text();
      })
      .then(html => {
        const mainContent = document.getElementById("main-content") || document.getElementById("rightLower");
        if (mainContent) {
          mainContent.innerHTML = html;
          // Re-initialize any necessary components in the loaded content
          const scripts = mainContent.querySelectorAll('script');
          scripts.forEach(script => {
            eval(script.textContent);
          });
          
          // If the content contains a carousel, initialize it
          if (mainContent.querySelector('.carousel-container')) {
            initCarousel();
          }
        } else {
          console.error('Main content element not found.');
        }
      })
      .catch(err => {
        showErrorMessage(err.message);
      })
      .finally(() => {
        hideSpinner();
      });
  }

  /**
   * Highlight the active menu item visually.
   */
  function highlightMenuItem(item) {
    if (!item) return;
    
    // Remove highlight from all menu items
    const menuItems = document.querySelectorAll('.menu-item, .resource-nav a');
    menuItems.forEach(li => {
      li.classList.remove('text-amber-600', 'font-bold', 'bg-indigo-50', 'text-indigo-600');
      li.classList.add('text-gray-700');
    });
    
    // Add highlight class to the selected item
    item.classList.add('text-indigo-600', 'bg-indigo-50');
    item.classList.remove('text-gray-700');
  }

  /**
   * Display the loading spinner
   */
  function showSpinner() {
    const spinner = document.getElementById("loading-spinner");
    if (spinner) {
      spinner.classList.remove("hidden");
    } else {
      // Create spinner if it doesn't exist
      const newSpinner = document.createElement('div');
      newSpinner.id = 'loading-spinner';
      newSpinner.className = 'fixed top-0 left-0 w-full h-full flex items-center justify-center bg-black bg-opacity-50 z-50';
      newSpinner.innerHTML = `
        <div class="animate-spin rounded-full h-16 w-16 border-t-2 border-b-2 border-indigo-500"></div>
      `;
      document.body.appendChild(newSpinner);
    }
  }

  /**
   * Hide the loading spinner
   */
  function hideSpinner() {
    const spinner = document.getElementById("loading-spinner");
    if (spinner) {
      spinner.classList.add("hidden");
    }
  }

  /**
   * Display an error message to the user.
   */
  function showErrorMessage(message) {
    let errorEl = document.getElementById("error-message");
    
    // Create error element if it doesn't exist
    if (!errorEl) {
      errorEl = document.createElement('div');
      errorEl.id = 'error-message';
      errorEl.className = 'fixed top-4 right-4 bg-red-500 text-white px-4 py-3 rounded shadow-lg z-50 hidden';
      errorEl.innerHTML = `
        <div class="flex items-center">
          <div class="mr-2">
            <i class="fas fa-exclamation-circle"></i>
          </div>
          <span class="message-text"></span>
          <button class="ml-4 text-white focus:outline-none" onclick="document.getElementById('error-message').classList.add('hidden')">
            <i class="fas fa-times"></i>
          </button>
        </div>
      `;
      document.body.appendChild(errorEl);
    }
    
    errorEl.classList.remove("hidden");
    const messageSpan = errorEl.querySelector(".message-text");
    if (messageSpan) {
      messageSpan.textContent = message;
    }
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
      errorEl.classList.add("hidden");
    }, 5000);
  }

  /**
   * Debounce function for limiting how often a function can be called
   */
  function debounce(func, wait, immediate) {
    let timeout;
    return function() {
      const context = this, args = arguments;
      const later = function() {
        timeout = null;
        if (!immediate) func.apply(context, args);
      };
      
      const callNow = immediate && !timeout;
      clearTimeout(timeout);
      timeout = setTimeout(later, wait);
      
      if (callNow) func.apply(context, args);
    };
  }

  // Expose functions to the global scope
  window.toggleDropdown = toggleDropdown;
  window.loadContent = loadContent;
  window.loadSubcategoryContent = loadSubcategoryContent;
  window.highlightMenuItem = highlightMenuItem;
  window.showSpinner = showSpinner;
  window.hideSpinner = hideSpinner;
  window.showErrorMessage = showErrorMessage;
  
})();
