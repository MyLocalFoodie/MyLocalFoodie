// Recipe Generator Application - Production Ready Version
// Security: XSS Protection, Input Validation, Error Handling
// Performance: Event Delegation, Caching, Optimized DOM Updates

/**
 * Configuration constants
 * @constant
 */
const CONFIG = {
    // Search settings
    SEARCH_MIN_LENGTH: 2,
    SEARCH_DEBOUNCE_MS: 300,
    SEARCH_RESULTS_LIMIT: 10,

    // Ingredient limits
    MAX_INGREDIENTS: 20,
    MIN_INGREDIENTS_FOR_RECIPE: 2,
    MAX_INGREDIENT_QUANTITY: 10000,
    UNITS: ['g', 'kg', 'ml', 'l', 'cup', 'tbsp', 'tsp', 'oz', 'lb', 'piece'],

    // Servings limits
    MIN_SERVINGS: 1,
    MAX_SERVINGS: 20,

    // Macro limits
    MIN_CALORIES: 50,
    MAX_CALORIES: 10000,
    MAX_PROTEIN: 500,
    MAX_CARBS: 1000,
    MAX_FAT: 500,

    // UI timing
    TOAST_DURATION_MS: 5000,
    TOAST_FADE_OUT_MS: 300,

    // Weight limits (in grams)
    MAX_WEIGHT_PER_SERVING: 2000,

    // Cache settings
    CACHE_EXPIRY_MS: 5 * 60 * 1000, // 5 minutes
    MAX_CACHE_SIZE: 100
};

/**
 * Utility Functions
 */
const Utils = {
    /**
     * Sanitizes HTML string to prevent XSS attacks
     * @param {string} html - HTML string to sanitize
     * @returns {string} - Sanitized HTML
     */
    sanitizeHTML(html) {
        if (typeof html !== 'string') return '';
        const div = document.createElement('div');
        div.textContent = html;
        return div.innerHTML;
    },

    /**
     * Escapes HTML attribute values
     * @param {string} str - String to escape
     * @returns {string} - Escaped string
     */
    escapeAttribute(str) {
        if (typeof str !== 'string') return '';
        return str
            .replace(/&/g, '&amp;')
            .replace(/'/g, '&#39;')
            .replace(/"/g, '&quot;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
    },

    /**
     * Creates an element with safe text content
     * @param {string} tag - HTML tag name
     * @param {string} className - CSS class name
     * @param {string} text - Text content
     * @returns {HTMLElement}
     */
    createElement(tag, className, text) {
        const element = document.createElement(tag);
        if (className) element.className = className;
        if (text) element.textContent = text;
        return element;
    }
};

/**
 * Recipe Generator Application
 * Manages the recipe generation interface and user interactions
 * @class
 */
class RecipeGenerator {
    /**
     * Creates a new RecipeGenerator instance
     * Initializes state and sets up UI bindings
     */
    constructor() {
        // Configuration
        this.config = CONFIG;

        // State
        this.selectedIngredients = [];
        this.currentRecipe = null;
        this.currentSearchResults = [];
        this.searchCache = new Map();

        // Loading state tracking
        this.isLoading = false;
        this.loadingOperations = new Set();

        // Search state
        this.searchTimeout = null;
        this.searchAbortController = null;
        this.currentSearchQuery = null;

        // Event listeners (for cleanup)
        this.searchDropdownListener = null;
        this.ingredientsListenerAttached = false;

        this.init();
    }

    /**
     * Initializes the application
     * Binds DOM elements and attaches event listeners
     * @returns {void}
     */
    init() {
        this.bindElements();
        this.attachEventListeners();
        this.setupAccessibility();
        this.setupErrorHandling();
        this.updateUI();
    }

    /**
     * Binds DOM elements to class properties
     * @returns {void}
     */
    bindElements() {
        // Search elements
        this.searchInput = document.getElementById('product-search-input');
        this.searchDropdown = document.getElementById('searchDropdown');
        this.searchSpinner = document.getElementById('searchSpinner');

        // Ingredients table
        this.emptyState = document.getElementById('emptyState');
        this.ingredientsTable = document.getElementById('ingredientsTable');
        this.ingredientsList = document.getElementById('ingredientsList');
        this.ingredientCount = document.getElementById('ingredientCount');

        // Options
        this.servingsInput = document.getElementById('servings');
        this.dietaryCheckboxes = document.querySelectorAll('.dietary-checkbox');
        this.cuisineSelect = document.getElementById('cuisine');
        this.difficultySelect = document.getElementById('difficulty');
        this.toggleMacrosBtn = document.getElementById('toggleMacros');
        this.macroTargets = document.getElementById('macroTargets');

        // Macro inputs
        this.targetCalories = document.getElementById('targetCalories');
        this.targetProtein = document.getElementById('targetProtein');
        this.targetCarbs = document.getElementById('targetCarbs');
        this.targetFat = document.getElementById('targetFat');

        // Generate button
        this.generateBtn = document.getElementById('generateBtn');

        // Recipe display
        this.recipeEmptyState = document.getElementById('recipeEmptyState');
        this.loadingState = document.getElementById('loadingState');
        this.recipeDisplay = document.getElementById('recipeDisplay');
    }

    /**
     * Attaches event listeners
     * @returns {void}
     */
    attachEventListeners() {
        // Search input
        this.searchInput.addEventListener('input', (e) => this.handleSearch(e));
        this.searchInput.addEventListener('focus', () => {
            if (this.searchDropdown.children.length > 0) {
                this.searchDropdown.classList.remove('hidden');
            }
        });
        this.searchInput.addEventListener('keydown', (e) => this.handleSearchKeyboard(e));

        // Click outside to close dropdown
        document.addEventListener('click', (e) => {
            if (!e.target.closest('#product-search-input') && !e.target.closest('#searchDropdown')) {
                this.searchDropdown.classList.add('hidden');
            }
        });

        // Macro targets toggle
        this.toggleMacrosBtn.addEventListener('click', () => this.toggleMacroTargets());

        // Generate button
        this.generateBtn.addEventListener('click', () => this.generateRecipe());
    }

    /**
     * Sets up accessibility features
     * @returns {void}
     */
    setupAccessibility() {
        // Add ARIA labels
        this.searchInput.setAttribute('aria-label', 'Search for ingredients');
        this.searchDropdown.setAttribute('role', 'listbox');
        this.searchDropdown.setAttribute('aria-label', 'Search results');

        // Create live region for screen reader announcements
        this.liveRegion = document.createElement('div');
        this.liveRegion.setAttribute('role', 'status');
        this.liveRegion.setAttribute('aria-live', 'polite');
        this.liveRegion.setAttribute('aria-atomic', 'true');
        this.liveRegion.className = 'sr-only';
        this.liveRegion.style.position = 'absolute';
        this.liveRegion.style.width = '1px';
        this.liveRegion.style.height = '1px';
        this.liveRegion.style.padding = '0';
        this.liveRegion.style.margin = '-1px';
        this.liveRegion.style.overflow = 'hidden';
        this.liveRegion.style.clip = 'rect(0, 0, 0, 0)';
        this.liveRegion.style.whiteSpace = 'nowrap';
        this.liveRegion.style.border = '0';
        document.body.appendChild(this.liveRegion);
    }

    /**
     * Sets up global error handling
     * @returns {void}
     */
    setupErrorHandling() {
        window.addEventListener('error', (e) => {
            console.error('Uncaught error:', e.error);
            this.handleGlobalError(e.error);
            e.preventDefault();
        });

        window.addEventListener('unhandledrejection', (e) => {
            console.error('Unhandled promise rejection:', e.reason);
            this.handleGlobalError(e.reason);
            e.preventDefault();
        });
    }

    /**
     * Handles global errors gracefully
     * @param {Error} error - Error object
     * @returns {void}
     */
    handleGlobalError(error) {
        this.showToast('An unexpected error occurred. Please refresh the page.', 'error');
        this.resetToSafeState();
    }

    /**
     * Resets UI to safe state after error
     * @returns {void}
     */
    resetToSafeState() {
        this.loadingOperations.clear();
        this.isLoading = false;
        this.updateLoadingUI();

        if (this.searchDropdown) {
            this.searchDropdown.classList.add('hidden');
        }

        if (this.loadingState) {
            this.loadingState.classList.add('hidden');
        }
    }

    /**
     * Announces message to screen readers
     * @param {string} message - Message to announce
     * @returns {void}
     */
    announce(message) {
        if (this.liveRegion) {
            this.liveRegion.textContent = message;
        }
    }

    /**
     * Handles keyboard navigation in search dropdown
     * @param {KeyboardEvent} e - Keyboard event
     * @returns {void}
     */
    handleSearchKeyboard(e) {
        if (this.searchDropdown.classList.contains('hidden')) {
            return;
        }

        const items = Array.from(this.searchDropdown.querySelectorAll('.dropdown-item'));
        if (items.length === 0) return;

        let currentIndex = items.findIndex(item => item.classList.contains('focused'));

        switch (e.key) {
            case 'ArrowDown':
                e.preventDefault();
                currentIndex = currentIndex < items.length - 1 ? currentIndex + 1 : 0;
                this.focusSearchItem(items, currentIndex);
                break;

            case 'ArrowUp':
                e.preventDefault();
                currentIndex = currentIndex > 0 ? currentIndex - 1 : items.length - 1;
                this.focusSearchItem(items, currentIndex);
                break;

            case 'Enter':
                e.preventDefault();
                if (currentIndex >= 0 && currentIndex < items.length) {
                    const index = parseInt(items[currentIndex].dataset.index, 10);
                    const ingredient = this.currentSearchResults[index];
                    if (ingredient) {
                        this.addIngredient(ingredient);
                    }
                }
                break;

            case 'Escape':
                e.preventDefault();
                this.searchDropdown.classList.add('hidden');
                break;
        }
    }

    /**
     * Focuses a search item for keyboard navigation
     * @param {Array<HTMLElement>} items - Array of items
     * @param {number} index - Index to focus
     * @returns {void}
     */
    focusSearchItem(items, index) {
        items.forEach((item, i) => {
            if (i === index) {
                item.classList.add('focused', 'bg-gray-100');
                item.setAttribute('aria-selected', 'true');

                const nameElement = item.querySelector('.font-medium');
                if (nameElement) {
                    this.announce(`${nameElement.textContent}, ${i + 1} of ${items.length}`);
                }
            } else {
                item.classList.remove('focused', 'bg-gray-100');
                item.setAttribute('aria-selected', 'false');
            }
        });
    }

    /**
     * Gets cached search results if available
     * @param {string} query - Search query
     * @returns {Array|null} Cached results or null
     */
    getCachedSearch(query) {
        const cached = this.searchCache.get(query.toLowerCase());
        if (!cached) return null;

        if (Date.now() - cached.timestamp > this.config.CACHE_EXPIRY_MS) {
            this.searchCache.delete(query.toLowerCase());
            return null;
        }

        return cached.results;
    }

    /**
     * Caches search results
     * @param {string} query - Search query
     * @param {Array} results - Search results
     * @returns {void}
     */
    cacheSearch(query, results) {
        if (this.searchCache.size > this.config.MAX_CACHE_SIZE) {
            const firstKey = this.searchCache.keys().next().value;
            this.searchCache.delete(firstKey);
        }

        this.searchCache.set(query.toLowerCase(), {
            results,
            timestamp: Date.now()
        });
    }

    /**
     * Handles ingredient search with debouncing and race condition prevention
     * @param {Event} e - Input event from search field
     * @returns {Promise<void>}
     */
    async handleSearch(e) {
        const query = e.target.value.trim();

        if (query.length < this.config.SEARCH_MIN_LENGTH) {
            this.searchDropdown.classList.add('hidden');
            this.currentSearchQuery = null;
            return;
        }

        // Check cache first
        const cached = this.getCachedSearch(query);
        if (cached) {
            this.displaySearchResults(cached);
            return;
        }

        // Clear previous timeout
        if (this.searchTimeout) {
            clearTimeout(this.searchTimeout);
        }

        // Abort previous request
        if (this.searchAbortController) {
            this.searchAbortController.abort();
        }

        // Show spinner
        this.searchSpinner.classList.remove('hidden');

        // Store current query
        this.currentSearchQuery = query;

        // Debounce search
        this.searchTimeout = setTimeout(async () => {
            this.searchAbortController = new AbortController();

            try {
                const response = await fetch(
                    `/api/v1/product-search/search?q=${encodeURIComponent(query)}&limit=${this.config.SEARCH_RESULTS_LIMIT}`,
                    { signal: this.searchAbortController.signal }
                );

                // Check if this is still the current query
                if (query !== this.currentSearchQuery) {
                    return;
                }

                const payload = await this.parseAPIResponse(response);

                // Validate results is an array
                if (!Array.isArray(payload.items)) {
                    throw new Error('Invalid search results format');
                }

                const results = payload.items.map(product => this.toIngredient(product));

                // Double-check query is still current
                if (query === this.currentSearchQuery) {
                    this.cacheSearch(query, results);
                    this.displaySearchResults(results);
                }

            } catch (error) {
                if (error.name === 'AbortError') {
                    return;
                }

                console.error('Search error:', error);

                if (query === this.currentSearchQuery) {
                    this.showToast('Search failed. Please try again.', 'error');
                }
            } finally {
                if (query === this.currentSearchQuery) {
                    this.searchSpinner.classList.add('hidden');
                }
            }
        }, this.config.SEARCH_DEBOUNCE_MS);
    }

    /**
     * Converts a product-search item into the ingredient shape used here
     * @param {Object} product - Item from /api/v1/product-search/search
     * @returns {Object} Ingredient object
     */
    toIngredient(product) {
        const recipeUnit = (product.RU || '').trim().toLowerCase();
        const unit = { each: 'piece', ea: 'piece', pc: 'piece', lt: 'l' }[recipeUnit] || recipeUnit;
        const details = [product.SUPPLIER, ...(product.category || [])];

        return {
            _id: product._id,
            name: product.INGREDIENT || product.name,
            category: details.filter(Boolean).join(' - '),
            common_units: this.config.UNITS.includes(unit) ? [unit] : []
        };
    }

    /**
     * Headers for JSON POST requests, including the CSRF token
     * @returns {Object}
     */
    jsonHeaders() {
        const token = document.querySelector('meta[name="csrf-token"]')?.content || '';
        return {
            'Content-Type': 'application/json',
            ...(token ? { 'X-CSRFToken': token } : {})
        };
    }

    /**
     * Validates and parses API response
     * @param {Response} response - Fetch API response
     * @returns {Promise<Object>} Parsed and validated JSON
     * @throws {Error} If response is invalid
     */
    async parseAPIResponse(response) {
        // Check content type
        const contentType = response.headers.get('content-type');
        if (!contentType || !contentType.includes('application/json')) {
            throw new Error('Invalid response format from server');
        }

        // Handle rate limiting specifically
        if (response.status === 429) {
            const retryAfter = response.headers.get('Retry-After');
            throw new Error(`Rate limit exceeded. Please try again in ${retryAfter || '1 hour'}.`);
        }

        // Handle other errors
        if (!response.ok) {
            let errorMessage = 'Request failed';
            try {
                const errorData = await response.json();
                errorMessage = errorData.error || errorData.message || errorMessage;
            } catch (e) {
                errorMessage = response.statusText || errorMessage;
            }
            const error = new Error(errorMessage);
            error.fromServer = true;
            throw error;
        }

        // Parse JSON
        let data;
        try {
            data = await response.json();
        } catch (e) {
            throw new Error('Failed to parse server response');
        }

        if (data === null || data === undefined) {
            throw new Error('Server returned empty response');
        }

        return data;
    }

    /**
     * Displays search results in dropdown using safe DOM methods
     * @param {Array<Object>} results - Array of ingredient objects from API
     * @returns {void}
     */
    displaySearchResults(results) {
        // Clear previous results
        this.searchDropdown.innerHTML = '';

        if (results.length === 0) {
            const emptyDiv = Utils.createElement('div', 'p-4 text-center text-gray-500 text-sm', 'No ingredients found');
            this.searchDropdown.appendChild(emptyDiv);
            this.searchDropdown.classList.remove('hidden');
            return;
        }

        // Store results
        this.currentSearchResults = results;

        // Create dropdown items safely
        results.forEach((ingredient, index) => {
            const item = document.createElement('div');
            item.className = 'dropdown-item px-4 py-3 cursor-pointer border-b border-gray-100 last:border-0';
            item.setAttribute('role', 'option');
            item.setAttribute('aria-selected', 'false');
            item.setAttribute('tabindex', '0');
            item.dataset.index = index;

            const contentDiv = document.createElement('div');
            contentDiv.className = 'flex items-center justify-between';

            const textDiv = document.createElement('div');

            const nameP = Utils.createElement('p', 'font-medium text-gray-900', ingredient.name || 'Unknown');
            const categoryP = Utils.createElement('p', 'text-xs text-gray-500', ingredient.category || '');

            textDiv.appendChild(nameP);
            textDiv.appendChild(categoryP);
            contentDiv.appendChild(textDiv);

            if (ingredient.match_score) {
                const scoreSpan = Utils.createElement('span', 'text-xs text-gray-400',
                    `${Math.round(ingredient.match_score * 100)}% match`);
                contentDiv.appendChild(scoreSpan);
            }

            item.appendChild(contentDiv);
            this.searchDropdown.appendChild(item);

            // Add keyboard support
            item.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    const idx = parseInt(e.currentTarget.dataset.index, 10);
                    const ing = this.currentSearchResults[idx];
                    if (ing) {
                        this.addIngredient(ing);
                    }
                }
            });
        });

        this.searchDropdown.classList.remove('hidden');

        // Remove old listener
        if (this.searchDropdownListener) {
            this.searchDropdown.removeEventListener('click', this.searchDropdownListener);
        }

        // Add single delegated listener
        this.searchDropdownListener = (e) => {
            const item = e.target.closest('.dropdown-item');
            if (item) {
                const index = parseInt(item.dataset.index, 10);
                const ingredient = this.currentSearchResults[index];
                if (ingredient) {
                    this.addIngredient(ingredient);
                }
            }
        };

        this.searchDropdown.addEventListener('click', this.searchDropdownListener);

        // Announce results
        this.announce(`Found ${results.length} ingredient${results.length === 1 ? '' : 's'}`);
    }

    /**
     * Validates ingredient quantity
     * @param {number} quantity - Quantity to validate
     * @returns {Object} { valid: boolean, value: number, error: string }
     */
    validateQuantity(quantity) {
        const parsed = parseFloat(quantity);

        if (isNaN(parsed)) {
            return { valid: false, value: 0, error: 'Quantity must be a number' };
        }

        if (parsed <= 0) {
            return { valid: false, value: 0, error: 'Quantity must be greater than 0' };
        }

        if (parsed > this.config.MAX_INGREDIENT_QUANTITY) {
            return { valid: false, value: 0, error: `Quantity too large (max ${this.config.MAX_INGREDIENT_QUANTITY})` };
        }

        return { valid: true, value: parsed, error: null };
    }

    /**
     * Adds an ingredient to the selected list
     * @param {Object} ingredient - Ingredient object from search results
     * @returns {void}
     */
    addIngredient(ingredient) {
        // Validate ingredient object
        if (!ingredient || !ingredient._id || !ingredient.name) {
            this.showToast('Invalid ingredient data', 'error');
            return;
        }

        // Check if already added
        if (this.selectedIngredients.some(ing => ing.id === ingredient._id)) {
            this.showToast('Ingredient already added', 'warning');
            return;
        }

        // Check max limit
        if (this.selectedIngredients.length >= this.config.MAX_INGREDIENTS) {
            this.showToast(`Maximum ${this.config.MAX_INGREDIENTS} ingredients allowed`, 'warning');
            return;
        }

        // Get default unit
        const defaultUnit = (ingredient.common_units && ingredient.common_units[0]) || 'g';

        // Add to list
        this.selectedIngredients.push({
            id: ingredient._id,
            name: ingredient.name,
            quantity: ['g', 'ml'].includes(defaultUnit) ? 100 : 1,
            unit: defaultUnit
        });

        // Clear search
        this.searchInput.value = '';
        this.searchDropdown.classList.add('hidden');

        // Update UI
        this.updateUI();

        // Announce to screen readers
        this.announce(`Added ${ingredient.name}. Total ingredients: ${this.selectedIngredients.length}`);
        this.showToast(`Added ${ingredient.name}`, 'success');
    }

    /**
     * Removes an ingredient from the selected list
     * @param {number} index - Index of ingredient to remove
     * @returns {void}
     */
    removeIngredient(index) {
        if (index < 0 || index >= this.selectedIngredients.length) {
            return;
        }

        const ingredient = this.selectedIngredients[index];
        this.selectedIngredients.splice(index, 1);
        this.updateUI();

        this.announce(`Removed ${ingredient.name}. Total ingredients: ${this.selectedIngredients.length}`);
        this.showToast('Ingredient removed', 'info');
    }

    /**
     * Updates ingredient quantity with validation
     * @param {number} index - Index of ingredient
     * @param {string|number} quantity - New quantity value
     * @returns {void}
     */
    updateIngredientQuantity(index, quantity) {
        if (index < 0 || index >= this.selectedIngredients.length) {
            return;
        }

        const validation = this.validateQuantity(quantity);

        if (!validation.valid) {
            this.showToast(validation.error, 'warning');
            // Reset input to previous value
            this.updateUI();
            return;
        }

        this.selectedIngredients[index].quantity = validation.value;
    }

    /**
     * Updates ingredient unit
     * @param {number} index - Index of ingredient
     * @param {string} unit - New unit value
     * @returns {void}
     */
    updateIngredientUnit(index, unit) {
        if (index < 0 || index >= this.selectedIngredients.length) {
            return;
        }

        this.selectedIngredients[index].unit = unit;
    }

    /**
     * Updates UI elements based on current state
     * @returns {void}
     */
    updateUI() {
        const hasIngredients = this.selectedIngredients.length > 0;

        // Toggle empty state
        if (hasIngredients) {
            this.emptyState.classList.add('hidden');
            this.ingredientsTable.classList.remove('hidden');
        } else {
            this.emptyState.classList.remove('hidden');
            this.ingredientsTable.classList.add('hidden');
        }

        // Update count
        this.ingredientCount.textContent = this.selectedIngredients.length;

        // Clear and rebuild table
        this.ingredientsList.innerHTML = '';

        this.selectedIngredients.forEach((ing, index) => {
            const row = this.createIngredientRow(ing, index);
            this.ingredientsList.appendChild(row);
        });

        // Attach event listeners
        this.attachIngredientListeners();

        // Update generate button
        this.updateLoadingUI();
    }

    /**
     * Creates an ingredient row element safely
     * @param {Object} ingredient - Ingredient data
     * @param {number} index - Row index
     * @returns {HTMLTableRowElement}
     */
    createIngredientRow(ingredient, index) {
        const row = document.createElement('tr');
        row.className = 'ingredient-row';
        row.dataset.index = index;

        // Name cell
        const nameCell = Utils.createElement('td', 'px-4 py-3 text-sm text-gray-900', ingredient.name);
        row.appendChild(nameCell);

        // Quantity cell
        const quantityCell = document.createElement('td');
        quantityCell.className = 'px-4 py-3';

        const quantityInput = document.createElement('input');
        quantityInput.type = 'number';
        quantityInput.value = ingredient.quantity;
        quantityInput.min = '0.1';
        quantityInput.step = '0.1';
        quantityInput.className = 'ingredient-quantity w-20 px-2 py-1 text-sm border border-gray-300 rounded focus:ring-2 focus:ring-primary focus:border-transparent';
        quantityInput.dataset.index = index;
        quantityInput.setAttribute('aria-label', `Quantity for ${ingredient.name}`);

        quantityCell.appendChild(quantityInput);
        row.appendChild(quantityCell);

        // Unit cell
        const unitCell = document.createElement('td');
        unitCell.className = 'px-4 py-3';

        const unitSelect = document.createElement('select');
        unitSelect.className = 'ingredient-unit px-2 py-1 text-sm border border-gray-300 rounded focus:ring-2 focus:ring-primary focus:border-transparent';
        unitSelect.dataset.index = index;
        unitSelect.setAttribute('aria-label', `Unit for ${ingredient.name}`);

        this.config.UNITS.forEach(unit => {
            const option = document.createElement('option');
            option.value = unit;
            option.textContent = unit;
            option.selected = unit === ingredient.unit;
            unitSelect.appendChild(option);
        });

        unitCell.appendChild(unitSelect);
        row.appendChild(unitCell);

        // Remove button cell
        const removeCell = document.createElement('td');
        removeCell.className = 'px-4 py-3 text-right';

        const removeBtn = document.createElement('button');
        removeBtn.className = 'remove-ingredient text-red-600 hover:text-red-800 transition duration-200';
        removeBtn.dataset.index = index;
        removeBtn.setAttribute('aria-label', `Remove ${ingredient.name}`);

        // Create SVG safely
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('class', 'w-5 h-5');
        svg.setAttribute('fill', 'none');
        svg.setAttribute('stroke', 'currentColor');
        svg.setAttribute('viewBox', '0 0 24 24');

        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('stroke-linecap', 'round');
        path.setAttribute('stroke-linejoin', 'round');
        path.setAttribute('stroke-width', '2');
        path.setAttribute('d', 'M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16');

        svg.appendChild(path);
        removeBtn.appendChild(svg);
        removeCell.appendChild(removeBtn);
        row.appendChild(removeCell);

        return row;
    }

    /**
     * Attaches event listeners to ingredient list using event delegation
     * @returns {void}
     */
    attachIngredientListeners() {
        if (this.ingredientsListenerAttached) {
            this.ingredientsList.removeEventListener('change', this.handleIngredientChange);
            this.ingredientsList.removeEventListener('click', this.handleIngredientClick);
        }

        this.handleIngredientChange = (e) => {
            const target = e.target;
            const index = parseInt(target.dataset.index, 10);

            if (isNaN(index)) return;

            if (target.classList.contains('ingredient-quantity')) {
                this.updateIngredientQuantity(index, target.value);
            } else if (target.classList.contains('ingredient-unit')) {
                this.updateIngredientUnit(index, target.value);
            }
        };

        this.handleIngredientClick = (e) => {
            const target = e.target.closest('.remove-ingredient');
            if (target) {
                const index = parseInt(target.dataset.index, 10);
                if (!isNaN(index)) {
                    this.removeIngredient(index);
                }
            }
        };

        this.ingredientsList.addEventListener('change', this.handleIngredientChange);
        this.ingredientsList.addEventListener('click', this.handleIngredientClick);
        this.ingredientsListenerAttached = true;
    }

    /**
     * Toggles macro targets visibility
     * @returns {void}
     */
    toggleMacroTargets() {
        const isHidden = this.macroTargets.classList.contains('hidden');

        if (isHidden) {
            this.macroTargets.classList.remove('hidden');
            this.toggleMacrosBtn.textContent = 'Hide Macro Targets';
        } else {
            this.macroTargets.classList.add('hidden');
            this.toggleMacrosBtn.textContent = 'Set Macro Targets (Optional)';
        }
    }

    /**
     * Gets selected dietary requirements
     * @returns {Array<string>|null}
     */
    getDietaryRequirements() {
        const selected = [];
        this.dietaryCheckboxes.forEach(checkbox => {
            if (checkbox.checked) {
                selected.push(checkbox.value);
            }
        });
        return selected.length > 0 ? selected : null;
    }

    /**
     * Validates macro targets
     * @param {Object} targets - Macro targets object
     * @returns {Object} { valid: boolean, error: string }
     */
    validateMacroTargets(targets) {
        if (!targets) return { valid: true };

        const ranges = {
            calories: { min: this.config.MIN_CALORIES, max: this.config.MAX_CALORIES, name: 'Calories' },
            protein: { min: 0, max: this.config.MAX_PROTEIN, name: 'Protein' },
            carbs: { min: 0, max: this.config.MAX_CARBS, name: 'Carbs' },
            fat: { min: 0, max: this.config.MAX_FAT, name: 'Fat' }
        };

        for (const [key, value] of Object.entries(targets)) {
            if (ranges[key]) {
                if (typeof value !== 'number' || isNaN(value)) {
                    return { valid: false, error: `${ranges[key].name} must be a number` };
                }

                if (value < ranges[key].min || value > ranges[key].max) {
                    return {
                        valid: false,
                        error: `${ranges[key].name} must be between ${ranges[key].min} and ${ranges[key].max}`
                    };
                }
            }
        }

        return { valid: true };
    }

    /**
     * Gets macro targets from inputs
     * @returns {Object|null}
     */
    getMacroTargets() {
        const targets = {};

        if (this.targetCalories.value) {
            targets.calories = parseFloat(this.targetCalories.value);
        }
        if (this.targetProtein.value) {
            targets.protein = parseFloat(this.targetProtein.value);
        }
        if (this.targetCarbs.value) {
            targets.carbs = parseFloat(this.targetCarbs.value);
        }
        if (this.targetFat.value) {
            targets.fat = parseFloat(this.targetFat.value);
        }

        return Object.keys(targets).length > 0 ? targets : null;
    }

    /**
     * Sets loading state
     * @param {string} operation - Name of operation
     * @param {boolean} loading - Loading state
     * @returns {void}
     */
    setLoading(operation, loading) {
        if (loading) {
            this.loadingOperations.add(operation);
        } else {
            this.loadingOperations.delete(operation);
        }

        this.isLoading = this.loadingOperations.size > 0;
        this.updateLoadingUI();
    }

    /**
     * Updates UI based on loading state
     * @returns {void}
     */
    updateLoadingUI() {
        const hasIngredients = this.selectedIngredients.length > 0;

        this.searchInput.disabled = this.isLoading;
        this.generateBtn.disabled = this.isLoading || !hasIngredients;
        this.servingsInput.disabled = this.isLoading;
        this.cuisineSelect.disabled = this.isLoading;
        this.difficultySelect.disabled = this.isLoading;

        this.dietaryCheckboxes.forEach(cb => {
            cb.disabled = this.isLoading;
        });

        if (this.isLoading) {
            document.body.style.cursor = 'wait';
        } else {
            document.body.style.cursor = '';
        }
    }

    /**
     * Validates recipe structure
     * @param {Object} recipe - Recipe object to validate
     * @throws {Error} If recipe structure is invalid
     */
    validateRecipeStructure(recipe) {
        const requiredFields = [
            'title', 'description', 'dietary_info', 'tags',
            'difficulty', 'prep_time', 'cook_time', 'servings',
            'total_cost', 'cost_per_serving', 'nutrition',
            'ingredients', 'instructions', 'storage_instructions'
        ];

        for (const field of requiredFields) {
            if (!(field in recipe)) {
                throw new Error(`Invalid recipe: missing ${field}`);
            }
        }

        if (!Array.isArray(recipe.ingredients) || recipe.ingredients.length === 0) {
            throw new Error('Invalid recipe: ingredients must be a non-empty array');
        }

        if (!Array.isArray(recipe.instructions) || recipe.instructions.length === 0) {
            throw new Error('Invalid recipe: instructions must be a non-empty array');
        }

        if (!recipe.nutrition.per_serving) {
            throw new Error('Invalid recipe: missing nutrition.per_serving');
        }

        const nutritionFields = ['calories', 'protein', 'carbs', 'fat'];
        for (const field of nutritionFields) {
            if (typeof recipe.nutrition.per_serving[field] !== 'number') {
                throw new Error(`Invalid recipe: nutrition.${field} must be a number`);
            }
        }
    }

    /**
     * Generates a recipe based on selected ingredients and options
     * @returns {Promise<void>}
     */
    async generateRecipe() {
        // Prevent double-submission
        if (this.isLoading) {
            return;
        }

        // Validate ingredients exist
        if (this.selectedIngredients.length === 0) {
            this.showToast('Please add at least one ingredient', 'warning');
            return;
        }

        // Validate minimum ingredients
        if (this.selectedIngredients.length < this.config.MIN_INGREDIENTS_FOR_RECIPE) {
            this.showToast(`Please add at least ${this.config.MIN_INGREDIENTS_FOR_RECIPE} ingredients for a proper recipe`, 'warning');
            return;
        }

        // Validate ingredient quantities
        for (const ingredient of this.selectedIngredients) {
            const validation = this.validateQuantity(ingredient.quantity);
            if (!validation.valid) {
                this.showToast(`Invalid quantity for ${ingredient.name}: ${validation.error}`, 'warning');
                return;
            }
        }

        // Validate servings
        const servings = parseInt(this.servingsInput.value);
        if (isNaN(servings) || servings < this.config.MIN_SERVINGS || servings > this.config.MAX_SERVINGS) {
            this.showToast(`Servings must be between ${this.config.MIN_SERVINGS} and ${this.config.MAX_SERVINGS}`, 'warning');
            this.servingsInput.focus();
            return;
        }

        // Validate macro targets
        const macroTargets = this.getMacroTargets();
        const macroValidation = this.validateMacroTargets(macroTargets);
        if (!macroValidation.valid) {
            this.showToast(macroValidation.error, 'warning');
            return;
        }

        // Prepare request data
        const requestData = {
            ingredients: this.selectedIngredients,
            servings: servings,
            dietary_requirements: this.getDietaryRequirements(),
            macro_targets: macroTargets,
            cuisine_preference: this.cuisineSelect.value || null,
            difficulty: this.difficultySelect.value
        };

        // Set loading state
        this.setLoading('generate', true);

        // Show loading state
        this.recipeEmptyState.classList.add('hidden');
        this.recipeDisplay.classList.add('hidden');
        this.loadingState.classList.remove('hidden');

        const originalButtonHTML = this.generateBtn.innerHTML;
        this.generateBtn.textContent = 'Generating...';

        try {
            const response = await fetch('/api/v1/recipes/generate', {
                method: 'POST',
                headers: this.jsonHeaders(),
                body: JSON.stringify(requestData)
            });

            const recipe = await this.parseAPIResponse(response);

            // Validate recipe structure
            this.validateRecipeStructure(recipe);

            this.currentRecipe = recipe;
            this.displayRecipe(recipe);
            this.showToast('Recipe generated successfully!', 'success');

        } catch (error) {
            console.error('Generation error:', error);

            let userMessage = 'Failed to generate recipe. Please try again.';

            if (error.fromServer || error.message.includes('Rate limit')) {
                userMessage = error.message;
            } else if (error.message.includes('Invalid recipe')) {
                userMessage = 'Received invalid recipe data. Please contact support.';
            } else if (error.message.includes('network') || error.message.includes('fetch')) {
                userMessage = 'Network error. Please check your connection.';
            }

            this.showToast(userMessage, 'error');
            this.recipeEmptyState.classList.remove('hidden');
        } finally {
            this.setLoading('generate', false);
            this.loadingState.classList.add('hidden');
            this.generateBtn.innerHTML = originalButtonHTML;
        }
    }

    /**
     * Displays a generated recipe safely
     * @param {Object} recipe - Recipe object
     * @returns {void}
     */
    displayRecipe(recipe) {
        // Show recipe display
        this.recipeDisplay.classList.remove('hidden');
        this.recipeDisplay.classList.add('fade-in');

        // Scroll to recipe
        this.recipeDisplay.scrollIntoView({ behavior: 'smooth', block: 'start' });

        // Title and description - use textContent for safety
        document.getElementById('recipeTitle').textContent = recipe.title || 'Untitled Recipe';
        document.getElementById('recipeDescription').textContent = recipe.description || '';

        // Tags - create elements safely
        const tagsContainer = document.getElementById('recipeTags');
        tagsContainer.innerHTML = '';

        if (Array.isArray(recipe.dietary_info)) {
            recipe.dietary_info.forEach(diet => {
                const span = Utils.createElement('span', 'px-3 py-1 bg-green-100 text-green-800 text-xs font-medium rounded-full', diet);
                tagsContainer.appendChild(span);
            });
        }

        if (Array.isArray(recipe.tags)) {
            recipe.tags.forEach(tag => {
                const span = Utils.createElement('span', 'px-3 py-1 bg-blue-100 text-blue-800 text-xs font-medium rounded-full', tag);
                tagsContainer.appendChild(span);
            });
        }

        if (recipe.difficulty) {
            const span = Utils.createElement('span', 'px-3 py-1 bg-gray-100 text-gray-800 text-xs font-medium rounded-full', recipe.difficulty);
            tagsContainer.appendChild(span);
        }

        // Quick info
        document.getElementById('recipePrepTime').textContent = `${recipe.prep_time || 0} min`;
        document.getElementById('recipeCookTime').textContent = `${recipe.cook_time || 0} min`;
        document.getElementById('recipeServings').textContent = recipe.servings || 0;

        // Cost - null when an ingredient has no usable price
        const formatCost = cost => typeof cost === 'number' ? `$${cost.toFixed(2)}` : 'N/A';
        document.getElementById('recipeTotalCost').textContent = formatCost(recipe.total_cost);
        document.getElementById('recipeCostPerServing').textContent = formatCost(recipe.cost_per_serving);

        // Nutrition
        const perServing = recipe.nutrition.per_serving;
        document.getElementById('recipeCalories').textContent = Math.round(perServing.calories || 0);
        document.getElementById('recipeProtein').textContent = `${(perServing.protein || 0).toFixed(1)}g`;
        document.getElementById('recipeCarbs').textContent = `${(perServing.carbs || 0).toFixed(1)}g`;
        document.getElementById('recipeFat').textContent = `${(perServing.fat || 0).toFixed(1)}g`;

        // Ingredients list - create safely
        const ingredientsContainer = document.getElementById('recipeIngredients');
        ingredientsContainer.innerHTML = '';

        if (Array.isArray(recipe.ingredients)) {
            recipe.ingredients.forEach(ing => {
                const li = document.createElement('li');
                li.className = 'flex items-start';

                // Create checkmark SVG
                const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
                svg.setAttribute('class', 'w-5 h-5 text-primary mt-0.5 mr-2 flex-shrink-0');
                svg.setAttribute('fill', 'currentColor');
                svg.setAttribute('viewBox', '0 0 20 20');

                const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                path.setAttribute('fill-rule', 'evenodd');
                path.setAttribute('d', 'M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z');
                path.setAttribute('clip-rule', 'evenodd');
                svg.appendChild(path);

                const contentDiv = document.createElement('div');
                contentDiv.className = 'flex-1';

                const mainSpan = Utils.createElement('span', 'text-gray-900',
                    `${ing.quantity || ''} ${ing.unit || ''} ${ing.ingredient_name || ''}`);
                contentDiv.appendChild(mainSpan);

                if (ing.notes) {
                    const notesSpan = Utils.createElement('span', 'text-gray-500 text-sm', ` - ${ing.notes}`);
                    contentDiv.appendChild(notesSpan);
                }

                if (typeof ing.cost === 'number') {
                    const costSpan = Utils.createElement('span', 'text-gray-400 text-sm ml-2', `($${ing.cost.toFixed(2)})`);
                    contentDiv.appendChild(costSpan);
                }

                li.appendChild(svg);
                li.appendChild(contentDiv);
                ingredientsContainer.appendChild(li);
            });
        }

        // Instructions - create safely
        const instructionsContainer = document.getElementById('recipeInstructions');
        instructionsContainer.innerHTML = '';

        if (Array.isArray(recipe.instructions)) {
            recipe.instructions.forEach((instruction, index) => {
                const li = document.createElement('li');
                li.className = 'flex items-start';

                const numberSpan = Utils.createElement('span',
                    'flex-shrink-0 w-8 h-8 bg-primary text-white rounded-full flex items-center justify-center font-semibold text-sm mr-3',
                    (index + 1).toString());

                const instructionP = Utils.createElement('p', 'flex-1 text-gray-700 pt-1', instruction);

                li.appendChild(numberSpan);
                li.appendChild(instructionP);
                instructionsContainer.appendChild(li);
            });
        }

        // Storage
        document.getElementById('recipeStorage').textContent = recipe.storage_instructions || 'No storage instructions available';

        // Attach save button listener
        const saveBtn = document.getElementById('saveRecipeBtn');
        if (saveBtn) {
            // Remove old listener if exists
            const newSaveBtn = saveBtn.cloneNode(true);
            saveBtn.parentNode.replaceChild(newSaveBtn, saveBtn);

            newSaveBtn.addEventListener('click', () => this.saveRecipe());
        }

        // Announce recipe generation
        this.announce(`Recipe generated: ${recipe.title}`);
    }

    /**
     * Saves the current recipe
     * @returns {Promise<void>}
     */
    async saveRecipe() {
        if (this.isLoading) {
            this.showToast('Please wait for current operation to complete', 'warning');
            return;
        }

        if (!this.currentRecipe) {
            this.showToast('No recipe to save', 'warning');
            return;
        }

        this.setLoading('save', true);

        const saveBtn = document.getElementById('saveRecipeBtn');
        const originalHTML = saveBtn.innerHTML;
        saveBtn.textContent = 'Saving...';

        try {
            const response = await fetch('/api/v1/recipes/generate/save', {
                method: 'POST',
                headers: this.jsonHeaders(),
                body: JSON.stringify({ recipe: this.currentRecipe })
            });

            await this.parseAPIResponse(response);
            this.showToast('Recipe saved successfully!', 'success');

            // Update button state
            saveBtn.textContent = 'Saved';
            saveBtn.disabled = true;
            saveBtn.classList.remove('bg-secondary', 'hover:bg-blue-700');
            saveBtn.classList.add('bg-gray-400', 'cursor-not-allowed');

        } catch (error) {
            console.error('Save error:', error);
            this.showToast(error.fromServer ? error.message : 'Failed to save recipe', 'error');
            saveBtn.innerHTML = originalHTML;
        } finally {
            this.setLoading('save', false);
        }
    }

    /**
     * Displays a toast notification
     * @param {string} message - Message to display
     * @param {'success'|'error'|'warning'|'info'} type - Toast type
     * @returns {void}
     */
    showToast(message, type = 'info') {
        const toastContainer = document.getElementById('toastContainer');
        if (!toastContainer) return;

        const colors = {
            success: 'bg-green-500',
            error: 'bg-red-500',
            warning: 'bg-yellow-500',
            info: 'bg-blue-500'
        };

        const icons = {
            success: 'M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z',
            error: 'M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z',
            warning: 'M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z',
            info: 'M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z'
        };

        const toast = document.createElement('div');
        toast.className = `${colors[type]} text-white px-6 py-3 rounded-lg shadow-lg flex items-center space-x-3 max-w-sm fade-in`;

        // Create SVG icon
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('class', 'w-6 h-6 flex-shrink-0');
        svg.setAttribute('fill', 'none');
        svg.setAttribute('stroke', 'currentColor');
        svg.setAttribute('viewBox', '0 0 24 24');

        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('stroke-linecap', 'round');
        path.setAttribute('stroke-linejoin', 'round');
        path.setAttribute('stroke-width', '2');
        path.setAttribute('d', icons[type]);
        svg.appendChild(path);

        const messageSpan = Utils.createElement('span', 'flex-1', message);

        const closeBtn = document.createElement('button');
        closeBtn.className = 'text-white hover:text-gray-200';
        closeBtn.setAttribute('aria-label', 'Close notification');

        const closeSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        closeSvg.setAttribute('class', 'w-5 h-5');
        closeSvg.setAttribute('fill', 'none');
        closeSvg.setAttribute('stroke', 'currentColor');
        closeSvg.setAttribute('viewBox', '0 0 24 24');

        const closePath = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        closePath.setAttribute('stroke-linecap', 'round');
        closePath.setAttribute('stroke-linejoin', 'round');
        closePath.setAttribute('stroke-width', '2');
        closePath.setAttribute('d', 'M6 18L18 6M6 6l12 12');
        closeSvg.appendChild(closePath);

        closeBtn.appendChild(closeSvg);
        closeBtn.addEventListener('click', () => toast.remove());

        toast.appendChild(svg);
        toast.appendChild(messageSpan);
        toast.appendChild(closeBtn);

        toastContainer.appendChild(toast);

        // Auto remove after configured duration
        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateX(100%)';
            toast.style.transition = 'all 0.3s ease-out';
            setTimeout(() => toast.remove(), this.config.TOAST_FADE_OUT_MS);
        }, this.config.TOAST_DURATION_MS);
    }

    /**
     * Cleanup method to remove event listeners and clear state
     * @returns {void}
     */
    destroy() {
        // Remove event listeners
        if (this.searchDropdownListener) {
            this.searchDropdown.removeEventListener('click', this.searchDropdownListener);
        }

        if (this.handleIngredientChange) {
            this.ingredientsList.removeEventListener('change', this.handleIngredientChange);
        }

        if (this.handleIngredientClick) {
            this.ingredientsList.removeEventListener('click', this.handleIngredientClick);
        }

        // Clear timeouts
        if (this.searchTimeout) {
            clearTimeout(this.searchTimeout);
        }

        // Abort pending requests
        if (this.searchAbortController) {
            this.searchAbortController.abort();
        }

        // Remove live region
        if (this.liveRegion && this.liveRegion.parentNode) {
            this.liveRegion.parentNode.removeChild(this.liveRegion);
        }

        // Clear references
        this.currentSearchResults = [];
        this.currentRecipe = null;
        this.selectedIngredients = [];
        this.searchCache.clear();
    }
}

// Initialize application when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        window.recipeGenerator = new RecipeGenerator();
    });
} else {
    window.recipeGenerator = new RecipeGenerator();
}
