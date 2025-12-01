'use strict';

/* global window, document, fetch */

/**
 * ReportingMetrics module
 * - Weekly panels for revenue / invoices / wages
 * - Payment chart with current-week vs prior-year comparison
 */
(function ReportingMetricsModule() {
  // -----------------------------------------------------------------------------
  // Config
  // -----------------------------------------------------------------------------
  const METRICS_ENDPOINT = '/api/reporting/weekly-metrics';
  const TICK_STEPS = 5; // min + 5 increments (6 labelled ticks)

  // -----------------------------------------------------------------------------
  // Utilities
  // -----------------------------------------------------------------------------
  const safeJson = async (resp) => {
    try { return await resp.json(); } catch { return null; }
  };

  const setText = (id, value) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = value;
  };

  const formatCurrency = (value) => {
    const num = Number(value) || 0;
    return num.toLocaleString('en-AU', {
      style: 'currency',
      currency: 'AUD',
      maximumFractionDigits: 0
    });
  };

  const formatPercent = (value) => {
    const num = Number(value) || 0;
    return `${num.toFixed(1)}%`;
  };

  const getCurrentWeekRangeLabel = () => {
    const today = new Date();
    // Assume Monday-start week
    const day = today.getDay(); // 0 = Sunday, 1 = Monday, ...
    const diffToMonday = (day === 0 ? -6 : 1 - day);
    const monday = new Date(today);
    monday.setDate(today.getDate() + diffToMonday);
    const sunday = new Date(monday);
    sunday.setDate(monday.getDate() + 6);

    const fmt = (d) =>
      d.toLocaleDateString('en-AU', {
        day: 'numeric',
        month: 'short'
      });

    return `${fmt(monday)} – ${fmt(sunday)}`;
  };

  const extractNumberArray = (arr) =>
    (Array.isArray(arr) ? arr : [])
      .map((v) => Number(v))
      .filter((v) => !Number.isNaN(v));

  // -----------------------------------------------------------------------------
  // Weekly Panels
  // -----------------------------------------------------------------------------
  const applyWeeklyPanels = (payload) => {
    const weekLabel =
      payload?.week_label || getCurrentWeekRangeLabel();

    const revenue = payload?.revenue || {};
    const invoices = payload?.invoices || {};
    const wages = payload?.wages || {};

    // Revenue panel
    setText('weekly-range-label', weekLabel);
    setText('weekly-revenue-total', formatCurrency(revenue.total || 0));
    setText('weekly-revenue-kitchen', formatCurrency(revenue.kitchen || 0));
    setText('weekly-revenue-bar', formatCurrency(revenue.bar || 0));

    // Invoices panel (work-area scoped)
    setText('weekly-invoices-count', String(invoices.count || 0));
    setText('weekly-invoices-amount', formatCurrency(invoices.amount || 0));

    const invoicesAvg =
      invoices.average != null && !Number.isNaN(Number(invoices.average))
        ? invoices.average
        : (invoices.amount || 0) / 7;
    setText('weekly-invoices-average', formatCurrency(invoicesAvg));

    // Wages panel (work-area scoped)
    setText(
      'weekly-wage-percent',
      formatPercent(wages.percent || 0)
    );
    setText('weekly-wage-amount', formatCurrency(wages.amount || 0));
    setText(
      'weekly-wage-target',
      formatPercent(wages.target_percent || 0)
    );
  };

  const getFallbackWeeklyMetrics = () => {
    // Example data – deterministic, used only if API is unavailable
    return {
      week_label: getCurrentWeekRangeLabel(),
      revenue: {
        total: 30569,
        kitchen: 18000,
        bar: 12569,
        series_current: [4200, 5600, 4800, 6100, 7300, 6900, 7050],
        series_prev_year: [3800, 5200, 4500, 5700, 6800, 6400, 6600]
      },
      invoices: {
        count: 76,
        amount: 25000,
        average: 3571,
        series_current: [3100, 3900, 3400, 4200, 4600, 4300, 4450],
        series_prev_year: [2800, 3600, 3200, 3900, 4300, 4000, 4150]
      },
      wages: {
        percent: 27.8,
        amount: 8500,
        target_percent: 25
      }
    };
  };

  const loadWeeklyMetrics = async () => {
    try {
      const resp = await fetch(METRICS_ENDPOINT, {
        credentials: 'same-origin',
        headers: { Accept: 'application/json' }
      });

      if (!resp.ok) {
        // 404 or any failure -> fallback
        const fallback = getFallbackWeeklyMetrics();
        applyWeeklyPanels(fallback);
        return fallback;
      }

      const data = await safeJson(resp);
      const payload = data || getFallbackWeeklyMetrics();
      applyWeeklyPanels(payload);
      return payload;
    } catch (err) {
      const fallback = getFallbackWeeklyMetrics();
      applyWeeklyPanels(fallback);
      return fallback;
    }
  };

  // -----------------------------------------------------------------------------
  // Payment Chart
  // -----------------------------------------------------------------------------
  const initPaymentChart = (metrics) => {
    if (typeof window === 'undefined' || typeof window.Chart === 'undefined') {
      return;
    }

    const canvas = document.getElementById('paymentChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const labels = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

    const revenueCurrent = extractNumberArray(
      metrics?.revenue?.series_current
    );
    const invoicesCurrent = extractNumberArray(
      metrics?.invoices?.series_current
    );
    const revenuePrevYear = extractNumberArray(
      metrics?.revenue?.series_prev_year
    );
    const invoicesPrevYear = extractNumberArray(
      metrics?.invoices?.series_prev_year
    );

    const allValues = [
      ...revenueCurrent,
      ...invoicesCurrent,
      ...revenuePrevYear,
      ...invoicesPrevYear
    ].filter((v) => typeof v === 'number' && !Number.isNaN(v));

    if (!allValues.length) {
      return;
    }

    let rawMin = Math.min(...allValues);
    let rawMax = Math.max(...allValues);

    if (rawMin === rawMax) {
      const delta = rawMin || 1;
      rawMin = rawMin - delta * 0.1;
      rawMax = rawMax + delta * 0.1;
    }

    const range = rawMax - rawMin || 1;
    const stepSize = range / TICK_STEPS;
    const axisMin = rawMin;
    const axisMax = rawMin + stepSize * TICK_STEPS;

    const colors = {
      // current week
      revenueCurrentLine: 'rgba(22, 101, 52, 1)',      // green-800
      revenueCurrentFill: 'rgba(22, 101, 52, 0.08)',
      invoicesCurrentLine: 'rgba(159, 18, 57, 1)',     // rose-800
      invoicesCurrentFill: 'rgba(159, 18, 57, 0.08)',
      // previous year
      revenuePrevLine: 'rgba(134, 239, 172, 1)',       // green-300
      revenuePrevFill: 'rgba(134, 239, 172, 0.25)',
      invoicesPrevLine: 'rgba(253, 164, 175, 1)',      // rose-300
      invoicesPrevFill: 'rgba(253, 164, 175, 0.25)'
    };

    try {
      // eslint-disable-next-line no-new
      new window.Chart(ctx, {
        type: 'line',
        data: {
          labels,
          datasets: [
            {
              label: 'Revenue (Current Week)',
              data: revenueCurrent,
              borderColor: colors.revenueCurrentLine,
              backgroundColor: colors.revenueCurrentFill,
              tension: 0.35,
              fill: true,
              pointRadius: 3,
              pointHoverRadius: 5,
              yAxisID: 'y'
            },
            {
              label: 'Invoices (Current Week)',
              data: invoicesCurrent,
              borderColor: colors.invoicesCurrentLine,
              backgroundColor: colors.invoicesCurrentFill,
              tension: 0.35,
              fill: true,
              pointRadius: 3,
              pointHoverRadius: 5,
              yAxisID: 'y'
            },
            {
              label: 'Revenue (Same Week Last Year)',
              data: revenuePrevYear,
              borderColor: colors.revenuePrevLine,
              backgroundColor: colors.revenuePrevFill,
              borderDash: [6, 4],
              tension: 0.35,
              fill: true,
              pointRadius: 2,
              pointHoverRadius: 4,
              yAxisID: 'y'
            },
            {
              label: 'Invoices (Same Week Last Year)',
              data: invoicesPrevYear,
              borderColor: colors.invoicesPrevLine,
              backgroundColor: colors.invoicesPrevFill,
              borderDash: [6, 4],
              tension: 0.35,
              fill: true,
              pointRadius: 2,
              pointHoverRadius: 4,
              yAxisID: 'y'
            }
          ]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              display: true,
              position: 'bottom',
              labels: {
                usePointStyle: true,
                padding: 16
              }
            },
            tooltip: {
              mode: 'index',
              intersect: false
            }
          },
          interaction: {
            mode: 'nearest',
            intersect: false
          },
          scales: {
            x: {
              display: true,
              grid: {
                display: false
              }
            },
            y: {
              type: 'linear',
              display: true,
              position: 'left',
              beginAtZero: false,
              min: axisMin,
              max: axisMax,
              ticks: {
                stepSize,
                callback: (value) =>
                  '$' + Number(value).toLocaleString('en-AU')
              },
              title: {
                display: true,
                text: 'Value'
              }
            }
          }
        }
      });
    } catch (err) {
      // eslint-disable-next-line no-console
      console.error('Error initialising paymentChart:', err);
    }
  };

  // -----------------------------------------------------------------------------
  // Init
  // -----------------------------------------------------------------------------
  document.addEventListener('DOMContentLoaded', async () => {
    // Load metrics (from API or fallback), then render chart
    const metrics = await loadWeeklyMetrics();
    initPaymentChart(metrics);
  });

  // -----------------------------------------------------------------------------
  // Public API (optional)
  // -----------------------------------------------------------------------------
  window.ReportingMetrics = {
    loadWeeklyMetrics,
    initPaymentChart
  };
}());
