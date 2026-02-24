# Frontend Component Patterns

## Table of Contents

1. [Tailwind CSS Patterns](#tailwind-css-patterns)
2. [Vanilla JavaScript Patterns](#vanilla-javascript-patterns)
3. [Form Handling](#form-handling)
4. [AJAX Requests](#ajax-requests)
5. [Component Structure](#component-structure)
6. [State Management](#state-management)

## Tailwind CSS Patterns

### Common UI Components

#### Card Component

```html
<div class="bg-white rounded-lg shadow-md hover:shadow-lg transition-shadow duration-300 overflow-hidden">
    <div class="p-6">
        <h3 class="text-xl font-bold text-gray-900 mb-2">Card Title</h3>
        <p class="text-gray-600 leading-relaxed mb-4">
            Card description with supporting text content.
        </p>
        <button class="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2 px-4 rounded transition duration-200">
            Action Button
        </button>
    </div>
</div>
```

#### Modal Component

```html
<!-- Modal Overlay -->
<div id="modal" class="fixed inset-0 bg-black bg-opacity-50 hidden items-center justify-center z-50">
    <!-- Modal Content -->
    <div class="bg-white rounded-lg shadow-xl max-w-lg w-full mx-4 transform transition-all">
        <!-- Modal Header -->
        <div class="flex items-center justify-between p-6 border-b border-gray-200">
            <h3 class="text-xl font-bold text-gray-900">Modal Title</h3>
            <button onclick="closeModal()" class="text-gray-400 hover:text-gray-600 transition">
                <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                </svg>
            </button>
        </div>
        
        <!-- Modal Body -->
        <div class="p-6">
            <p class="text-gray-600">Modal content goes here.</p>
        </div>
        
        <!-- Modal Footer -->
        <div class="flex items-center justify-end gap-3 p-6 border-t border-gray-200">
            <button onclick="closeModal()" class="px-4 py-2 text-gray-700 hover:text-gray-900 font-medium transition">
                Cancel
            </button>
            <button class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded transition">
                Confirm
            </button>
        </div>
    </div>
</div>
```

#### Alert Component

```html
<!-- Success Alert -->
<div class="bg-green-50 border-l-4 border-green-500 p-4 mb-4">
    <div class="flex items-center">
        <div class="flex-shrink-0">
            <svg class="h-5 w-5 text-green-500" fill="currentColor" viewBox="0 0 20 20">
                <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"></path>
            </svg>
        </div>
        <div class="ml-3">
            <p class="text-sm font-medium text-green-800">
                Success! Your changes have been saved.
            </p>
        </div>
    </div>
</div>

<!-- Error Alert -->
<div class="bg-red-50 border-l-4 border-red-500 p-4 mb-4">
    <div class="flex items-center">
        <div class="flex-shrink-0">
            <svg class="h-5 w-5 text-red-500" fill="currentColor" viewBox="0 0 20 20">
                <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd"></path>
            </svg>
        </div>
        <div class="ml-3">
            <p class="text-sm font-medium text-red-800">
                Error! Something went wrong.
            </p>
        </div>
    </div>
</div>
```

#### Table Component

```html
<div class="overflow-x-auto bg-white rounded-lg shadow">
    <table class="min-w-full divide-y divide-gray-200">
        <thead class="bg-gray-50">
            <tr>
                <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Name
                </th>
                <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Email
                </th>
                <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                </th>
                <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Actions
                </th>
            </tr>
        </thead>
        <tbody class="bg-white divide-y divide-gray-200">
            <tr class="hover:bg-gray-50">
                <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                    John Doe
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                    john@example.com
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                    <span class="px-2 py-1 text-xs font-semibold rounded-full bg-green-100 text-green-800">
                        Active
                    </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                    <button class="text-blue-600 hover:text-blue-900 mr-3">Edit</button>
                    <button class="text-red-600 hover:text-red-900">Delete</button>
                </td>
            </tr>
        </tbody>
    </table>
</div>
```

### Form Styling

```html
<form class="max-w-lg mx-auto bg-white rounded-lg shadow-md p-6">
    <!-- Text Input -->
    <div class="mb-4">
        <label for="name" class="block text-sm font-medium text-gray-700 mb-2">
            Name
        </label>
        <input 
            type="text" 
            id="name" 
            name="name"
            class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            placeholder="Enter your name"
        >
    </div>
    
    <!-- Select Input -->
    <div class="mb-4">
        <label for="category" class="block text-sm font-medium text-gray-700 mb-2">
            Category
        </label>
        <select 
            id="category" 
            name="category"
            class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        >
            <option value="">Select a category</option>
            <option value="a">Category A</option>
            <option value="b">Category B</option>
        </select>
    </div>
    
    <!-- Textarea -->
    <div class="mb-4">
        <label for="description" class="block text-sm font-medium text-gray-700 mb-2">
            Description
        </label>
        <textarea 
            id="description" 
            name="description"
            rows="4"
            class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            placeholder="Enter description"
        ></textarea>
    </div>
    
    <!-- Checkbox -->
    <div class="mb-4">
        <label class="flex items-center">
            <input 
                type="checkbox" 
                name="agree"
                class="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-2 focus:ring-blue-500"
            >
            <span class="ml-2 text-sm text-gray-700">I agree to the terms and conditions</span>
        </label>
    </div>
    
    <!-- Submit Button -->
    <button 
        type="submit"
        class="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2 px-4 rounded transition duration-200"
    >
        Submit
    </button>
</form>
```

## Vanilla JavaScript Patterns

### Module Pattern

```javascript
// app/static/js/components/resource_manager.js

const ResourceManager = (function() {
    // Private variables
    let resources = [];
    let isLoading = false;
    
    // Private methods
    function updateUI() {
        const container = document.getElementById('resource-list');
        if (!container) return;
        
        container.innerHTML = resources.map(resource => `
            <div class="resource-item" data-id="${resource.id}">
                <h3>${resource.name}</h3>
                <p>${resource.description}</p>
            </div>
        `).join('');
    }
    
    function showLoading(show) {
        isLoading = show;
        const loader = document.getElementById('loader');
        if (loader) {
            loader.style.display = show ? 'block' : 'none';
        }
    }
    
    // Public API
    return {
        async loadResources() {
            showLoading(true);
            try {
                const response = await fetch('/api/v1/resources');
                const result = await response.json();
                
                if (result.success) {
                    resources = result.data;
                    updateUI();
                }
            } catch (error) {
                console.error('Failed to load resources:', error);
            } finally {
                showLoading(false);
            }
        },
        
        async createResource(data) {
            showLoading(true);
            try {
                const response = await fetch('/api/v1/resources', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                
                const result = await response.json();
                
                if (result.success) {
                    resources.push(result.data);
                    updateUI();
                    return { success: true, data: result.data };
                } else {
                    return { success: false, error: result.error };
                }
            } catch (error) {
                console.error('Failed to create resource:', error);
                return { success: false, error: error.message };
            } finally {
                showLoading(false);
            }
        },
        
        getResources() {
            return [...resources];
        }
    };
})();

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    ResourceManager.loadResources();
});
```

## Form Handling

### Complete Form Handler

```javascript
// app/static/js/form_handler.js

class FormHandler {
    constructor(formId, apiEndpoint) {
        this.form = document.getElementById(formId);
        this.apiEndpoint = apiEndpoint;
        this.submitButton = null;
        this.originalButtonText = '';
        
        this.init();
    }
    
    init() {
        if (!this.form) {
            console.error(`Form with id "${this.formId}" not found`);
            return;
        }
        
        this.submitButton = this.form.querySelector('button[type="submit"]');
        if (this.submitButton) {
            this.originalButtonText = this.submitButton.textContent;
        }
        
        this.form.addEventListener('submit', (e) => this.handleSubmit(e));
    }
    
    async handleSubmit(event) {
        event.preventDefault();
        
        // Clear previous errors
        this.clearErrors();
        
        // Get form data
        const formData = new FormData(this.form);
        const data = Object.fromEntries(formData.entries());
        
        // Validate client-side
        const validation = this.validate(data);
        if (!validation.valid) {
            this.displayErrors(validation.errors);
            return;
        }
        
        // Set loading state
        this.setLoading(true);
        
        try {
            const response = await fetch(this.apiEndpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.onSuccess(result);
            } else {
                this.onError(result.error, result.details);
            }
        } catch (error) {
            console.error('Form submission error:', error);
            this.onError('Network error occurred');
        } finally {
            this.setLoading(false);
        }
    }
    
    validate(data) {
        const errors = {};
        
        // Add validation rules as needed
        if (!data.name || data.name.trim() === '') {
            errors.name = 'Name is required';
        }
        
        if (!data.email || !this.isValidEmail(data.email)) {
            errors.email = 'Valid email is required';
        }
        
        return {
            valid: Object.keys(errors).length === 0,
            errors: errors
        };
    }
    
    isValidEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    }
    
    setLoading(loading) {
        if (this.submitButton) {
            this.submitButton.disabled = loading;
            this.submitButton.textContent = loading ? 'Submitting...' : this.originalButtonText;
        }
    }
    
    clearErrors() {
        const errorElements = this.form.querySelectorAll('.error-message');
        errorElements.forEach(el => el.remove());
        
        const inputErrors = this.form.querySelectorAll('.border-red-500');
        inputErrors.forEach(el => {
            el.classList.remove('border-red-500');
            el.classList.add('border-gray-300');
        });
    }
    
    displayErrors(errors) {
        for (const [field, message] of Object.entries(errors)) {
            const input = this.form.querySelector(`[name="${field}"]`);
            if (input) {
                // Highlight input
                input.classList.remove('border-gray-300');
                input.classList.add('border-red-500');
                
                // Add error message
                const errorDiv = document.createElement('div');
                errorDiv.className = 'error-message text-red-600 text-sm mt-1';
                errorDiv.textContent = message;
                input.parentNode.appendChild(errorDiv);
            }
        }
    }
    
    onSuccess(result) {
        // Show success message
        this.showMessage('Success! Form submitted successfully.', 'success');
        
        // Reset form
        this.form.reset();
        
        // Custom success handler can be overridden
        if (typeof this.onSuccessCallback === 'function') {
            this.onSuccessCallback(result);
        }
    }
    
    onError(error, details = null) {
        if (details) {
            this.displayErrors(details);
        } else {
            this.showMessage(error || 'An error occurred', 'error');
        }
        
        // Custom error handler can be overridden
        if (typeof this.onErrorCallback === 'function') {
            this.onErrorCallback(error, details);
        }
    }
    
    showMessage(message, type = 'info') {
        // Create alert element
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} p-4 mb-4 rounded`;
        
        if (type === 'success') {
            alertDiv.className += ' bg-green-50 border-l-4 border-green-500 text-green-800';
        } else if (type === 'error') {
            alertDiv.className += ' bg-red-50 border-l-4 border-red-500 text-red-800';
        }
        
        alertDiv.textContent = message;
        
        // Insert before form
        this.form.parentNode.insertBefore(alertDiv, this.form);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            alertDiv.remove();
        }, 5000);
    }
}

// Usage example
// const myForm = new FormHandler('resource-form', '/api/v1/resources');
// myForm.onSuccessCallback = (result) => {
//     console.log('Custom success handler', result);
// };
```

## AJAX Requests

### Reusable API Client

```javascript
// app/static/js/api_client.js

const APIClient = {
    async request(url, method = 'GET', data = null, options = {}) {
        const config = {
            method: method,
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            }
        };
        
        if (data && ['POST', 'PUT', 'PATCH'].includes(method.toUpperCase())) {
            config.body = JSON.stringify(data);
        }
        
        try {
            const response = await fetch(url, config);
            const result = await response.json();
            
            if (!response.ok) {
                throw new Error(result.error || `HTTP error ${response.status}`);
            }
            
            return { success: true, data: result.data || result, response: result };
        } catch (error) {
            console.error('API request failed:', error);
            return { success: false, error: error.message };
        }
    },
    
    get(url, options) {
        return this.request(url, 'GET', null, options);
    },
    
    post(url, data, options) {
        return this.request(url, 'POST', data, options);
    },
    
    put(url, data, options) {
        return this.request(url, 'PUT', data, options);
    },
    
    delete(url, options) {
        return this.request(url, 'DELETE', null, options);
    }
};

// Usage examples
// const result = await APIClient.get('/api/v1/resources');
// const created = await APIClient.post('/api/v1/resources', { name: 'New Resource' });
```

## Component Structure

### Reusable Component Template

```javascript
// app/static/js/components/data_table.js

class DataTable {
    constructor(containerId, config = {}) {
        this.container = document.getElementById(containerId);
        this.config = {
            columns: [],
            dataSource: null,
            pagination: true,
            pageSize: 10,
            ...config
        };
        
        this.data = [];
        this.currentPage = 1;
        
        this.init();
    }
    
    async init() {
        if (!this.container) {
            console.error(`Container "${this.containerId}" not found`);
            return;
        }
        
        await this.loadData();
        this.render();
    }
    
    async loadData() {
        if (typeof this.config.dataSource === 'function') {
            this.data = await this.config.dataSource();
        } else if (typeof this.config.dataSource === 'string') {
            const result = await APIClient.get(this.config.dataSource);
            this.data = result.success ? result.data : [];
        } else {
            this.data = this.config.dataSource || [];
        }
    }
    
    render() {
        const startIndex = (this.currentPage - 1) * this.config.pageSize;
        const endIndex = startIndex + this.config.pageSize;
        const pageData = this.config.pagination ? 
            this.data.slice(startIndex, endIndex) : 
            this.data;
        
        let html = '<div class="data-table">';
        html += '<table class="min-w-full divide-y divide-gray-200">';
        html += this.renderHeader();
        html += this.renderBody(pageData);
        html += '</table>';
        
        if (this.config.pagination) {
            html += this.renderPagination();
        }
        
        html += '</div>';
        
        this.container.innerHTML = html;
        this.attachEventListeners();
    }
    
    renderHeader() {
        let html = '<thead class="bg-gray-50"><tr>';
        
        this.config.columns.forEach(column => {
            html += `<th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                ${column.title}
            </th>`;
        });
        
        html += '</tr></thead>';
        return html;
    }
    
    renderBody(data) {
        let html = '<tbody class="bg-white divide-y divide-gray-200">';
        
        data.forEach(row => {
            html += '<tr class="hover:bg-gray-50">';
            
            this.config.columns.forEach(column => {
                const value = column.render ? 
                    column.render(row) : 
                    row[column.field];
                
                html += `<td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                    ${value}
                </td>`;
            });
            
            html += '</tr>';
        });
        
        html += '</tbody>';
        return html;
    }
    
    renderPagination() {
        const totalPages = Math.ceil(this.data.length / this.config.pageSize);
        
        let html = '<div class="flex items-center justify-between px-4 py-3 border-t">';
        html += `<div class="text-sm text-gray-700">
            Showing ${(this.currentPage - 1) * this.config.pageSize + 1} to 
            ${Math.min(this.currentPage * this.config.pageSize, this.data.length)} of 
            ${this.data.length} results
        </div>`;
        
        html += '<div class="flex gap-2">';
        
        if (this.currentPage > 1) {
            html += '<button class="pagination-btn px-3 py-1 border rounded" data-page="prev">Previous</button>';
        }
        
        if (this.currentPage < totalPages) {
            html += '<button class="pagination-btn px-3 py-1 border rounded" data-page="next">Next</button>';
        }
        
        html += '</div></div>';
        
        return html;
    }
    
    attachEventListeners() {
        const paginationBtns = this.container.querySelectorAll('.pagination-btn');
        paginationBtns.forEach(btn => {
            btn.addEventListener('click', (e) => {
                const action = e.target.dataset.page;
                if (action === 'prev') {
                    this.currentPage--;
                } else if (action === 'next') {
                    this.currentPage++;
                }
                this.render();
            });
        });
    }
    
    async refresh() {
        await this.loadData();
        this.currentPage = 1;
        this.render();
    }
}

// Usage example
// const table = new DataTable('table-container', {
//     columns: [
//         { field: 'name', title: 'Name' },
//         { field: 'email', title: 'Email' },
//         { 
//             field: 'status', 
//             title: 'Status',
//             render: (row) => `<span class="badge">${row.status}</span>`
//         }
//     ],
//     dataSource: '/api/v1/users',
//     pageSize: 20
// });
```

## State Management

### Simple State Manager

```javascript
// app/static/js/state_manager.js

const StateManager = (function() {
    let state = {};
    const listeners = {};
    
    return {
        get(key) {
            return state[key];
        },
        
        set(key, value) {
            const oldValue = state[key];
            state[key] = value;
            
            // Notify listeners
            if (listeners[key]) {
                listeners[key].forEach(callback => {
                    callback(value, oldValue);
                });
            }
        },
        
        subscribe(key, callback) {
            if (!listeners[key]) {
                listeners[key] = [];
            }
            listeners[key].push(callback);
            
            // Return unsubscribe function
            return () => {
                const index = listeners[key].indexOf(callback);
                if (index > -1) {
                    listeners[key].splice(index, 1);
                }
            };
        },
        
        getAll() {
            return { ...state };
        }
    };
})();

// Usage example
// StateManager.set('user', { id: 1, name: 'John' });
// const unsubscribe = StateManager.subscribe('user', (newUser, oldUser) => {
//     console.log('User changed:', newUser);
// });
