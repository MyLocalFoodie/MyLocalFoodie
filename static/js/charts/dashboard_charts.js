/**
 * dashboard-charts.js
 * Handles the creation and management of charts on the dashboard
 */

'use strict';

// Chart Configuration Constants
const CHART_COLORS = {
    primary: '#3B82F6',    // blue-500
    secondary: '#EC4899',  // pink-500
    success: '#10B981',    // green-500
    warning: '#F59E0B',    // amber-500
    danger: '#EF4444',     // red-500
    info: '#6366F1',       // indigo-500
    dark: '#1F2937',       // gray-800
    light: '#F3F4F6'       // gray-100
};

const CHART_DEFAULTS = {
    fontFamily: "'Roboto', sans-serif",
    fontSize: 12,
    padding: 16,
    responsive: true,
    maintainAspectRatio: false
};

// Utility Functions
const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    }).format(value);
};

const formatPercentage = (value) => {
    return new Intl.NumberFormat('en-US', {
        style: 'percent',
        minimumFractionDigits: 1,
        maximumFractionDigits: 1
    }).format(value / 100);
};

/**
 * Initialize revenue chart
 * @param {string} canvasId - The ID of the canvas element
 * @param {Array} data - Revenue data array
 */
function initRevenueChart(canvasId, data = null) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) {
        console.warn(`Canvas element with ID "${canvasId}" not found.`);
        return;
    }

    // Default data if not provided
    if (!data) {
        data = {
            labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
            datasets: [
                {
                    label: 'This Year',
                    data: [95000, 90000, 105000, 115000, 130000, 135000, 140000, 150000, 155000, 160000, 175000, 180000],
                    borderColor: CHART_COLORS.primary,
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    tension: 0.4,
                    fill: true
                },
                {
                    label: 'Last Year',
                    data: [80000, 85000, 90000, 95000, 100000, 110000, 115000, 120000, 125000, 130000, 135000, 140000],
                    borderColor: CHART_COLORS.secondary,
                    backgroundColor: 'transparent',
                    borderDash: [5, 5],
                    tension: 0.4,
                    fill: false
                }
            ]
        };
    }

    try {
        const ctx = canvas.getContext('2d');
        new Chart(ctx, {
            type: 'line',
            data: data,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            font: {
                                family: CHART_DEFAULTS.fontFamily,
                                size: CHART_DEFAULTS.fontSize
                            }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                let label = context.dataset.label || '';
                                if (label) {
                                    label += ': ';
                                }
                                label += formatCurrency(context.parsed.y);
                                return label;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: {
                            display: false
                        },
                        ticks: {
                            font: {
                                family: CHART_DEFAULTS.fontFamily,
                                size: CHART_DEFAULTS.fontSize
                            }
                        }
                    },
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return formatCurrency(value);
                            },
                            font: {
                                family: CHART_DEFAULTS.fontFamily,
                                size: CHART_DEFAULTS.fontSize
                            }
                        }
                    }
                }
            }
        });
    } catch (error) {
        console.error('Error initializing revenue chart:', error);
    }
}

/**
 * Initialize expense distribution chart
 * @param {string} canvasId - The ID of the canvas element
 * @param {Array} data - Expense data array
 */
function initExpenseChart(canvasId, data = null) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) {
        console.warn(`Canvas element with ID "${canvasId}" not found.`);
        return;
    }

    // Default data if not provided
    if (!data) {
        data = {
            labels: ['Labor', 'Food', 'Beverages', 'Utilities', 'Rent', 'Marketing', 'Other'],
            datasets: [{
                data: [35, 25, 15, 10, 8, 5, 2],
                backgroundColor: [
                    CHART_COLORS.primary,
                    CHART_COLORS.secondary,
                    CHART_COLORS.success,
                    CHART_COLORS.warning,
                    CHART_COLORS.danger,
                    CHART_COLORS.info,
                    CHART_COLORS.dark
                ],
                borderWidth: 1
            }]
        };
    }

    try {
        const ctx = canvas.getContext('2d');
        new Chart(ctx, {
            type: 'doughnut',
            data: data,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            font: {
                                family: CHART_DEFAULTS.fontFamily,
                                size: CHART_DEFAULTS.fontSize
                            },
                            padding: 20
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const label = context.label || '';
                                const value = context.parsed || 0;
                                return `${label}: ${value}% (${formatCurrency(value * 1000)})`;
                            }
                        }
                    }
                },
                cutout: '70%'
            }
        });
    } catch (error) {
        console.error('Error initializing expense chart:', error);
    }
}

/**
 * Initialize staff performance chart
 * @param {string} canvasId - The ID of the canvas element
 * @param {Array} data - Staff performance data
 */
function initStaffPerformanceChart(canvasId, data = null) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) {
        console.warn(`Canvas element with ID "${canvasId}" not found.`);
        return;
    }

    // Default data if not provided
    if (!data) {
        data = {
            labels: ['Kitchen', 'Bar', 'Wait Staff', 'Hosts', 'Management'],
            datasets: [{
                label: 'Performance Score',
                data: [85, 92, 88, 90, 95],
                backgroundColor: [
                    CHART_COLORS.success,
                    CHART_COLORS.primary,
                    CHART_COLORS.warning,
                    CHART_COLORS.info,
                    CHART_COLORS.secondary
                ],
                borderColor: CHART_COLORS.light,
                borderWidth: 2
            }]
        };
    }

    try {
        const ctx = canvas.getContext('2d');
        new Chart(ctx, {
            type: 'bar',
            data: data,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return `Score: ${context.parsed.y}%`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: {
                            display: false
                        },
                        ticks: {
                            font: {
                                family: CHART_DEFAULTS.fontFamily,
                                size: CHART_DEFAULTS.fontSize
                            }
                        }
                    },
                    y: {
                        beginAtZero: true,
                        max: 100,
                        ticks: {
                            callback: function(value) {
                                return value + '%';
                            },
                            font: {
                                family: CHART_DEFAULTS.fontFamily,
                                size: CHART_DEFAULTS.fontSize
                            }
                        }
                    }
                }
            }
        });
    } catch (error) {
        console.error('Error initializing staff performance chart:', error);
    }
}

/**
 * Fetch dashboard data from the server
 * @param {string} endpoint - API endpoint to fetch data from
 * @param {Function} callback - Callback function to execute with the fetched data
 */
function fetchDashboardData(endpoint, callback) {
    fetch(endpoint)
        .then(response => {
            if (!response.ok) {
                throw new Error(`Network response was not ok: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (typeof callback === 'function') {
                callback(data);
            }
        })
        .catch(error => {
            console.error(`Error fetching data from ${endpoint}:`, error);
        });
}

/**
 * Update dashboard cards with real-time data
 * @param {Object} data - Dashboard metrics data
 */
function updateDashboardCards(data) {
    if (!data) return;

    // Update wage cost card
    const wageCostEl = document.querySelector('.bg-blue-500').closest('.bg-white').querySelector('.text-2xl');
    if (wageCostEl && data.wageCost) {
        wageCostEl.textContent = formatCurrency(data.wageCost);
    }

    // Update purchase expenditure card
    const purchaseEl = document.querySelector('.bg-pink-500').closest('.bg-white').querySelector('.text-2xl');
    if (purchaseEl && data.purchaseExpenditure) {
        purchaseEl.textContent = formatCurrency(data.purchaseExpenditure);
    }

    // Update revenue card
    const revenueEl = document.querySelector('.bg-green-500').closest('.bg-white').querySelector('.text-2xl');
    if (revenueEl && data.dailyRevenue) {
        revenueEl.textContent = formatCurrency(data.dailyRevenue);
    }

    // Update sales card
    const salesEl = document.querySelector('.bg-orange-500').closest('.bg-white').querySelector('.text-2xl');
    if (salesEl && data.sales) {
        salesEl.textContent = formatCurrency(data.sales);
    }
}

/**
 * Initialize all dashboard charts
 */
function initDashboardCharts() {
    document.addEventListener('DOMContentLoaded', () => {
        // Initialize charts if canvas elements exist
        if (document.getElementById('revenueChart')) {
            initRevenueChart('revenueChart');
        }
        
        if (document.getElementById('expenseChart')) {
            initExpenseChart('expenseChart');
        }
        
        if (document.getElementById('staffPerformanceChart')) {
            initStaffPerformanceChart('staffPerformanceChart');
        }
        
        // Fetch real data from API endpoints
        // fetchDashboardData('/api/dashboard/metrics', updateDashboardCards);
        // fetchDashboardData('/api/dashboard/revenue', data => initRevenueChart('revenueChart', data));
        // fetchDashboardData('/api/dashboard/expenses', data => initExpenseChart('expenseChart', data));
        // fetchDashboardData('/api/dashboard/staff-performance', data => initStaffPerformanceChart('staffPerformanceChart', data));
    });
}

// Initialize dashboard
initDashboardCharts();

// Export functions for use in other scripts
window.dashboardCharts = {
    initRevenueChart,
    initExpenseChart,
    initStaffPerformanceChart,
    updateDashboardCards,
    fetchDashboardData
};