/**
 * Carousel Component JavaScript
 * Provides functionality for an interactive, accessible carousel
 */
document.addEventListener('DOMContentLoaded', function() {
  const items = document.querySelectorAll('.carousel-item');
  const prevBtn = document.getElementById('prevBtn');
  const nextBtn = document.getElementById('nextBtn');
  const container = document.querySelector('.carousel-container');
  const indicatorsContainer = document.querySelector('.carousel-indicators');
  
  // If no carousel exists on the page, exit early
  if (!container) return;
  
  let currentIndex = 0;
  const totalItems = items.length;
  let autoSlideInterval;
  let isPaused = false;
  let startX = 0;
  let currentX = 0;
  let xDiff = 0;
  
  // Create indicator dots
  function createIndicators() {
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
  
  // Update the carousel display
  function updateCarousel() {
    items.forEach((item, index) => {
      // Remove all classes first
      item.classList.remove('active', 'left', 'right', 'far-left', 'far-right');
      item.setAttribute('aria-hidden', 'true');
      
      // Calculate relative positions
      const diff = (index - currentIndex + totalItems) % totalItems;
      
      // Apply classes based on position relative to current
      if (diff === 0) {
        item.classList.add('active');
        item.setAttribute('aria-hidden', 'false');
      } else if (diff === 1 || diff === -4) {
        item.classList.add('right');
      } else if (diff === 2 || diff === -3) {
        item.classList.add('far-right');
      } else if (diff === -1 || diff === 4) {
        item.classList.add('left');
      } else if (diff === -2 || diff === 3) {
        item.classList.add('far-left');
      }
    });
    
    // Update indicators
    const indicators = document.querySelectorAll('.indicator');
    indicators.forEach((indicator, index) => {
      indicator.classList.toggle('active', index === currentIndex);
      indicator.setAttribute('aria-selected', index === currentIndex ? 'true' : 'false');
    });
    
    // Announce to screen readers
    announceSlide(currentIndex + 1, totalItems);
  }
  
  // Go to a specific slide
  function goToSlide(index) {
    currentIndex = index;
    updateCarousel();
  }
  
  // Go to next slide
  function nextSlide() {
    currentIndex = (currentIndex + 1) % totalItems;
    updateCarousel();
  }
  
  // Go to previous slide
  function prevSlide() {
    currentIndex = (currentIndex - 1 + totalItems) % totalItems;
    updateCarousel();
  }
  
  // Start auto-sliding
  function startAutoSlide() {
    autoSlideInterval = setInterval(() => {
      if (!isPaused) {
        nextSlide();
      }
    }, 4000);
  }
  
  // Restart auto-sliding (after user interaction)
  function restartAutoSlide() {
    clearInterval(autoSlideInterval);
    startAutoSlide();
  }
  
  // Announce current slide to screen readers
  function announceSlide(current, total) {
    const liveRegion = document.getElementById('carousel-live-region') || createLiveRegion();
    liveRegion.textContent = `Slide ${current} of ${total}`;
  }
  
  // Create live region for accessibility
  function createLiveRegion() {
    const region = document.createElement('div');
    region.id = 'carousel-live-region';
    region.setAttribute('aria-live', 'polite');
    region.setAttribute('aria-atomic', 'true');
    region.className = 'sr-only';
    document.body.appendChild(region);
    return region;
  }
  
  // Touch event handlers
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
  
  // Keyboard navigation
  function handleKeyDown(e) {
    if (e.key === 'ArrowRight') {
      nextSlide();
      restartAutoSlide();
    } else if (e.key === 'ArrowLeft') {
      prevSlide();
      restartAutoSlide();
    }
  }
  
  // Event listeners
  if (nextBtn && prevBtn) {
    nextBtn.addEventListener('click', () => {
      nextSlide();
      restartAutoSlide();
    });
    
    prevBtn.addEventListener('click', () => {
      prevSlide();
      restartAutoSlide();
    });
  }
  
  container.addEventListener('mouseenter', () => {
    isPaused = true;
  });
  
  container.addEventListener('mouseleave', () => {
    isPaused = false;
  });
  
  container.addEventListener('touchstart', handleTouchStart, { passive: true });
  container.addEventListener('touchmove', handleTouchMove, { passive: true });
  container.addEventListener('touchend', handleTouchEnd);
  
  document.addEventListener('keydown', handleKeyDown);
  
  // Pause auto-slide when tab is inactive
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      clearInterval(autoSlideInterval);
    } else {
      startAutoSlide();
    }
  });
  
  // Initialize carousel
  createIndicators();
  updateCarousel();
  startAutoSlide();
  
  window.addEventListener('resize', () => {
    updateCarousel();
  });
});
