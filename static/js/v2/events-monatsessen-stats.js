document.addEventListener('DOMContentLoaded', () => {
  const dataEl = document.getElementById('events-monatsessen-charts-data');
  if (!dataEl || !window.Chart) return;

  let payload;
  try {
    payload = JSON.parse(dataEl.textContent.trim());
  } catch (e) {
    console.error('events-monatsessen-charts-data parse error', e);
    return;
  }

  function getChartThemeColors() {
    const root = document.documentElement;
    const theme = root.getAttribute('data-theme');
    const isDark = theme === 'dark';
    return {
      /* Abgestimmt mit GGL (`ggl-season.js`) */
      gridColor: isDark ? 'rgba(203, 213, 225, 0.34)' : 'rgba(0, 0, 0, 0.1)',
      tickColor: isDark ? '#cbd5e1' : '#0f172a',
      avgLineColor: isDark ? '#cbd5e1' : '#64748b',
      tooltipBg: isDark ? 'rgba(15, 23, 42, 0.96)' : 'rgba(15, 23, 42, 0.9)',
      tooltipText: '#f8fafc',
      tooltipBorder: isDark ? 'rgba(148, 163, 184, 0.55)' : 'rgba(100, 116, 139, 0.35)',
    };
  }

  function getTooltipTheme(colorsTheme) {
    return {
      backgroundColor: colorsTheme.tooltipBg,
      titleColor: colorsTheme.tooltipText,
      bodyColor: colorsTheme.tooltipText,
      borderColor: colorsTheme.tooltipBorder,
      borderWidth: 1,
    };
  }
  const barColors = [
    '#dc693c', '#73c8a8', '#45b7d1', '#96ceb4', '#8a9db1',
    '#f88958', '#2fa885', '#667a91', '#f59e0b', '#4f6477',
    '#ff9f43', '#10ac84', '#ee5a24', '#0984e3', '#bb8fce',
  ];

  const TOP_RESTAURANTS = 10;
  const chartInstances = new Map();

  function attachTouchTooltipToggle(chart) {
    let lockedKey = null;
    const isTouchDevice = () => window.matchMedia('(pointer: coarse)').matches;
    chart.options.onClick = function onClick(event) {
      if (!isTouchDevice()) return;
      const tapped = chart.getElementsAtEventForMode(event, 'nearest', { intersect: true }, true);
      if (!tapped.length) return;
      event.native?.preventDefault?.();
      const el = tapped[0];
      const key = `${el.datasetIndex}:${el.index}`;
      const tooltip = chart.tooltip;
      if (lockedKey === key) {
        lockedKey = null;
        tooltip.setActiveElements([], { x: 0, y: 0 });
      } else {
        lockedKey = key;
        tooltip.setActiveElements([el], { x: event.x, y: event.y });
      }
      chart.update('none');
    };
  }

  function registerChart(canvasId, chart) {
    if (!chart) return;
    chartInstances.set(canvasId, chart);
    attachTouchTooltipToggle(chart);
  }

  function barChart(canvasId, labels, values, xTitle) {
    const canvas = document.getElementById(canvasId);
    if (!canvas || !labels.length) return;

    const colors = labels.map((_, i) => barColors[i % barColors.length]);

    const colorsTheme = getChartThemeColors();
    const chart = new Chart(canvas.getContext('2d'), {
      type: 'bar',
      data: {
        labels,
        datasets: [{
          label: xTitle,
          data: values,
          backgroundColor: colors.map((c) => `${c}cc`),
          borderColor: colors,
          borderWidth: 1,
        }],
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'nearest', intersect: true },
        plugins: {
          legend: { display: false },
          tooltip: {
            ...getTooltipTheme(colorsTheme),
            mode: 'nearest',
            intersect: true,
            callbacks: {
              label(ctx) {
                const v = ctx.parsed.x;
                if (xTitle.includes('%')) return `${v} %`;
                if (xTitle.includes('CHF')) return `${v} CHF`;
                return `${v}`;
              },
            },
          },
        },
        scales: {
          x: {
            title: {
              display: true,
              text: xTitle,
              color: colorsTheme.tickColor,
              font: { size: 12, weight: '600' },
            },
            beginAtZero: true,
            grid: { color: colorsTheme.gridColor, borderColor: colorsTheme.gridColor },
            ticks: { color: colorsTheme.tickColor },
            border: { display: true, color: colorsTheme.gridColor },
          },
          y: {
            grid: { display: false },
            ticks: { color: colorsTheme.tickColor, font: { size: 11 } },
            border: { display: true, color: colorsTheme.gridColor },
          },
        },
      },
    });

    const n = labels.length;
    const rowH = 28;
    const minH = 200;
    const h = Math.max(minH, 48 + n * rowH);
    const container = canvas.closest('.events-stats-chart__container');
    if (container) {
      container.style.height = `${h}px`;
    }
    chart.resize();
    registerChart(canvasId, chart);
  }

  /** Balken 1–5 (Gesamtbewertung) */
  function barChartRating(canvasId, labels, values, xTitle) {
    const canvas = document.getElementById(canvasId);
    if (!canvas || !labels.length) return;

    const colors = labels.map((_, i) => barColors[i % barColors.length]);

    const colorsTheme = getChartThemeColors();
    const chart = new Chart(canvas.getContext('2d'), {
      type: 'bar',
      data: {
        labels,
        datasets: [{
          label: xTitle,
          data: values,
          backgroundColor: colors.map((c) => `${c}cc`),
          borderColor: colors,
          borderWidth: 1,
        }],
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'nearest', intersect: true },
        plugins: {
          legend: { display: false },
          tooltip: {
            ...getTooltipTheme(colorsTheme),
            mode: 'nearest',
            intersect: true,
            callbacks: {
              label(ctx) {
                const v = ctx.parsed.x;
                return `${v} / 5`;
              },
            },
          },
        },
        scales: {
          x: {
            min: 0,
            max: 5,
            title: {
              display: true,
              text: xTitle,
              color: colorsTheme.tickColor,
              font: { size: 12, weight: '600' },
            },
            grid: { color: colorsTheme.gridColor, borderColor: colorsTheme.gridColor },
            ticks: {
              color: colorsTheme.tickColor,
              stepSize: 1,
              callback(v) {
                return v;
              },
            },
            border: { display: true, color: colorsTheme.gridColor },
          },
          y: {
            grid: { display: false },
            ticks: { color: colorsTheme.tickColor, font: { size: 11 } },
            border: { display: true, color: colorsTheme.gridColor },
          },
        },
      },
    });

    const n = labels.length;
    const rowH = 28;
    const minH = 200;
    const h = Math.max(minH, 48 + n * rowH);
    const container = canvas.closest('.events-stats-chart__container');
    if (container) {
      container.style.height = `${h}px`;
    }
    chart.resize();
    registerChart(canvasId, chart);
  }

  function pieChart(canvasId, labels, values) {
    const canvas = document.getElementById(canvasId);
    if (!canvas || !labels.length) return;

    const colors = labels.map((_, i) => barColors[i % barColors.length]);

    const colorsTheme = getChartThemeColors();
    const chart = new Chart(canvas.getContext('2d'), {
      type: 'pie',
      data: {
        labels,
        datasets: [{
          data: values,
          backgroundColor: colors.map((c) => `${c}cc`),
          borderColor: colors,
          borderWidth: 1,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'nearest', intersect: true },
        plugins: {
          legend: {
            position: 'bottom',
            labels: { color: colorsTheme.tickColor, boxWidth: 12, font: { size: 11 } },
          },
          tooltip: {
            ...getTooltipTheme(colorsTheme),
            mode: 'nearest',
            intersect: true,
          },
        },
      },
    });
    registerChart(canvasId, chart);
  }

  function lineShareTrendChart(canvasId, labels, values, restaurants, overallAvg) {
    const canvas = document.getElementById(canvasId);
    if (!canvas || !labels.length || !values.length) return;

    const trendColor = '#dc693c';
    const hasOverall = overallAvg !== null && overallAvg !== undefined;
    const overallSeries = hasOverall ? labels.map(() => Number(overallAvg)) : [];
    const numericValues = values
      .map((v) => Number(v))
      .filter((v) => Number.isFinite(v));
    const maxValue = numericValues.length ? Math.max(...numericValues, ...(hasOverall ? [Number(overallAvg)] : [])) : null;
    const minValue = numericValues.length ? Math.min(...numericValues, ...(hasOverall ? [Number(overallAvg)] : [])) : 0;
    const yMax = maxValue !== null ? Number((maxValue * 1.1).toFixed(2)) : undefined;
    const yMin = minValue > 0 ? Number((minValue * 0.9).toFixed(2)) : 0;

    const colorsTheme = getChartThemeColors();
    const chart = new Chart(canvas.getContext('2d'), {
      type: 'line',
      data: {
        labels,
        datasets: [
          {
            label: 'Ø Anteil je Monatsessen',
            data: values,
            borderColor: trendColor,
            backgroundColor: `${trendColor}20`,
            pointBackgroundColor: trendColor,
            pointBorderColor: trendColor,
            pointRadius: 5,
            pointHoverRadius: 7,
            borderWidth: 2,
            tension: 0.2,
          },
          ...(hasOverall ? [{
            label: 'Gesamtdurchschnitt',
            data: overallSeries,
            borderColor: colorsTheme.avgLineColor,
            borderWidth: 2,
            borderDash: [6, 6],
            pointRadius: 0,
            pointHoverRadius: 0,
            tension: 0,
          }] : []),
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'nearest', intersect: true },
        plugins: {
          legend: { display: false },
          tooltip: {
            ...getTooltipTheme(colorsTheme),
            mode: 'nearest',
            intersect: true,
            callbacks: {
              title(ctx) {
                if (!ctx || !ctx.length) return '';
                const i = ctx[0].dataIndex;
                const date = labels[i] || '';
                const restaurant = (restaurants && restaurants[i]) ? restaurants[i] : '';
                return restaurant ? `${date} ${restaurant}` : date;
              },
              label(ctx) {
                const v = Number(ctx.parsed.y || 0).toFixed(2);
                return `${ctx.dataset.label === 'Gesamtdurchschnitt' ? 'Gesamtdurchschnitt' : 'Ø Anteil'}: ${v} CHF`;
              },
            },
          },
        },
        scales: {
          x: {
            title: {
              display: true,
              text: 'Monatsessen (mit BillBro)',
              color: colorsTheme.tickColor,
              font: { size: 12, weight: '600' },
            },
            grid: { color: colorsTheme.gridColor, borderColor: colorsTheme.gridColor },
            ticks: { color: colorsTheme.tickColor, maxRotation: 0, autoSkip: true, maxTicksLimit: 8 },
            border: { display: true, color: colorsTheme.gridColor },
          },
          y: {
            title: {
              display: true,
              text: 'Ø Anteil (CHF)',
              color: colorsTheme.tickColor,
              font: { size: 12, weight: '600' },
            },
            beginAtZero: false,
            min: yMin,
            max: yMax,
            grid: { color: colorsTheme.gridColor, borderColor: colorsTheme.gridColor },
            ticks: {
              color: colorsTheme.tickColor,
              callback(v) {
                return `${v} CHF`;
              },
            },
            border: { display: true, color: colorsTheme.gridColor },
          },
        },
        elements: {
          point: {
            hitRadius: 16,
          },
        },
      },
    });

    const eventCount = labels.length;
    const isMobileLayout = window.innerWidth <= 768;
    const minWidth = Math.max(isMobileLayout ? 560 : 760, eventCount * (isMobileLayout ? 110 : 140));
    const container = canvas.closest('.events-stats-chart__container');
    if (container) {
      container.style.minWidth = `${minWidth}px`;
      container.style.width = `${minWidth}px`;
      container.style.height = isMobileLayout ? '340px' : '420px';
    }
    chart.resize();
    registerChart(canvasId, chart);
  }

  const mp = payload.memberParticipation;
  if (mp && mp.labels && mp.values) {
    barChart('events-stats-chart-members', mp.labels, mp.values, 'Teilnahmequote (%)');
  }

  const oc = payload.organizerCost;
  if (oc && oc.labels && oc.values) {
    barChart('events-stats-chart-organizers', oc.labels, oc.values, 'Ø Anteil (CHF)');
  }

  const or = payload.organizerRatings;
  if (or && or.labels && or.values && or.labels.length) {
    barChartRating(
      'events-stats-chart-organizer-ratings',
      or.labels,
      or.values,
      'Ø Gesamtbewertung (1–5)',
    );
  }

  const k = payload.kitchens;
  if (k && k.labels && k.values && k.labels.length) {
    barChart('events-stats-chart-kitchens', k.labels, k.values, 'Anzahl Monatsessen');
  }

  const ast = payload.avgShareTrend;
  if (ast && ast.labels && ast.values && ast.labels.length) {
    lineShareTrendChart(
      'events-stats-chart-avg-share-trend',
      ast.labels,
      ast.values,
      ast.restaurants || [],
      ast.overallAvg,
    );
  }

  /* —— Restaurant-Tabelle (sortierbar, Top 10) —— */
  const ratingsBlock = document.getElementById('events-stats-restaurant-ratings-block');
  const rr = payload.restaurantRatings;
  const tbody = document.getElementById('events-stats-restaurant-ratings-tbody');
  const wrap = document.getElementById('events-stats-restaurant-ratings-wrap');
  const emptyEl = document.getElementById('events-stats-restaurant-ratings-empty');
  const caption = document.getElementById('events-stats-restaurant-ratings-caption');
  const captionText = document.getElementById('events-stats-restaurant-ratings-caption-text');

  const SORT_LABELS = {
    restaurant: 'Restaurant',
    overall_avg: 'Gesamt',
    food_avg: 'Essen',
    drinks_avg: 'Getränke',
    service_avg: 'Service',
    count: 'n',
  };

  if (ratingsBlock && tbody && wrap && emptyEl) {
    if (!Array.isArray(rr) || rr.length === 0) {
      emptyEl.hidden = false;
      wrap.hidden = true;
      if (caption) caption.hidden = true;
    } else {
      emptyEl.hidden = true;
      wrap.hidden = false;
      if (caption && captionText) {
        caption.hidden = false;
        const n = rr.length;
        if (n <= TOP_RESTAURANTS) {
          captionText.innerHTML = `Es werden <strong>alle ${n}</strong> Restaurants mit Bewertungen angezeigt.`;
        } else {
          captionText.innerHTML = `Es werden die <strong>ersten ${TOP_RESTAURANTS}</strong> von <strong>${n}</strong> Restaurants angezeigt (nach gewählter Sortierung).`;
        }
      }

      let rows = rr.map((r) => ({ ...r }));
      let sortKey = 'overall_avg';
      let sortDir = 'desc';

      function cmp(a, b, key) {
        const va = a[key];
        const vb = b[key];
        if (key === 'restaurant') {
          return String(va).localeCompare(String(vb), 'de', { sensitivity: 'base' });
        }
        return va - vb;
      }

      function sortRows() {
        rows.sort((a, b) => {
          // Unrated categories stay last in either direction, never zero stars.
          if (a[sortKey] == null || b[sortKey] == null) {
            if (a[sortKey] == null && b[sortKey] == null) return 0;
            return a[sortKey] == null ? 1 : -1;
          }
          const c = cmp(a, b, sortKey);
          return sortDir === 'asc' ? c : -c;
        });
      }

      function fmtRating(v) {
        return v == null ? 'Nicht bewertet' : (Math.round(v * 100) / 100).toFixed(2);
      }

      function categoryRating(row, category) {
        const value = fmtRating(row[category + '_avg']);
        const count = row.category_counts?.[category] ?? row.count;
        return `${value} <span class="text-secondary">(${escapeHtml(String(count))} ${Number(count) === 1 ? 'Angabe' : 'Angaben'})</span>`;
      }

      function escapeHtml(s) {
        const d = document.createElement('div');
        d.textContent = s;
        return d.innerHTML;
      }

      function renderTable() {
        sortRows();
        const slice = rows.slice(0, TOP_RESTAURANTS);
        tbody.replaceChildren();
        const frag = document.createDocumentFragment();
        slice.forEach((row) => {
          const tr = document.createElement('tr');
          tr.innerHTML = `
        <td class="events-stats-restaurant-ratings-table__col-name">${escapeHtml(row.restaurant)}</td>
        <td class="events-stats-restaurant-ratings-table__col-score">${fmtRating(row.overall_avg)}</td>
        <td class="events-stats-restaurant-ratings-table__col-score">${categoryRating(row, 'food')}</td>
        <td class="events-stats-restaurant-ratings-table__col-score">${categoryRating(row, 'drinks')}</td>
        <td class="events-stats-restaurant-ratings-table__col-score">${categoryRating(row, 'service')}</td>
        <td class="events-stats-restaurant-ratings-table__col-count">${row.count}</td>`;
          frag.appendChild(tr);
        });
        tbody.appendChild(frag);
      }

      function updateSortButtons() {
        ratingsBlock.querySelectorAll('.events-stats-sort-btn').forEach((btn) => {
          const key = btn.getAttribute('data-sort-key');
          const active = key === sortKey;
          btn.classList.toggle('events-stats-sort-btn--active', active);
          const base = SORT_LABELS[key] || key;
          const arrow = sortDir === 'asc' ? '↑' : '↓';
          btn.textContent = active ? `${base} ${arrow}` : base;
          btn.setAttribute('aria-sort', active ? (sortDir === 'asc' ? 'ascending' : 'descending') : 'none');
        });
      }

      ratingsBlock.querySelectorAll('.events-stats-sort-btn').forEach((btn) => {
        btn.addEventListener('click', () => {
          const key = btn.getAttribute('data-sort-key');
          if (!key) return;
          if (key === sortKey) {
            sortDir = sortDir === 'asc' ? 'desc' : 'asc';
          } else {
            sortKey = key;
            sortDir = key === 'restaurant' ? 'asc' : 'desc';
          }
          renderTable();
          updateSortButtons();
        });
      });

      sortRows();
      renderTable();
      updateSortButtons();
    }
  }

  const modal = document.getElementById('events-stats-chart-fullscreen-modal');
  const modalBody = modal ? modal.querySelector('[data-events-stats-modal-body]') : null;
  const expandButtons = Array.from(document.querySelectorAll('.events-stats-chart-expand-btn'));
  const supportsModal = modal && typeof modal.showModal === 'function' && typeof modal.close === 'function';
  let activeChartNode = null;
  let activePlaceholder = null;
  let activeChartInstance = null;
  let activeOpener = null;
  let previousBodyOverflow = '';
  let previousViewport = null;

  function finishFullscreenClose() {
    if (!activeChartNode) return;
    if (activePlaceholder && activePlaceholder.parentNode) {
      activePlaceholder.parentNode.insertBefore(activeChartNode, activePlaceholder);
      activePlaceholder.remove();
    }
    activeChartNode.classList.remove('events-stats-chart--fullscreen');
    modal.setAttribute('data-open', 'false');
    modal.hidden = true;
    document.body.style.overflow = previousBodyOverflow;
    const chart = activeChartInstance;
    const opener = activeOpener;
    activeChartNode = null;
    activePlaceholder = null;
    activeChartInstance = null;
    activeOpener = null;
    if (chart) setTimeout(() => chart.resize(), 60);
    const target = opener && opener.isConnected && !opener.disabled && !opener.hidden
      ? opener : expandButtons.find(button => button.isConnected && !button.disabled && !button.hidden);
    target?.focus({ preventScroll: true });
    if (previousViewport) window.scrollTo(previousViewport.x, previousViewport.y);
    previousViewport = null;
  }

  function closeFullscreenModal() {
    if (!activeChartNode) return;
    if (modal.open) modal.close();
    finishFullscreenClose();
  }

  function openFullscreenModal(button) {
    if (!supportsModal || !modalBody) return;
    const chartTarget = button.getAttribute('data-chart-target');
    const chartCanvasId = button.getAttribute('data-chart-canvas-id');
    const chartNode = chartTarget ? document.getElementById(chartTarget) : null;
    if (!chartNode || !chartNode.parentNode) return;
    if (activeChartNode) closeFullscreenModal();
    activePlaceholder = document.createElement('div');
    activePlaceholder.className = 'events-stats-chart-placeholder';
    chartNode.parentNode.insertBefore(activePlaceholder, chartNode);
    modalBody.appendChild(chartNode);
    chartNode.classList.add('events-stats-chart--fullscreen');
    activeChartNode = chartNode;
    activeChartInstance = chartCanvasId ? chartInstances.get(chartCanvasId) || null : null;
    activeOpener = button;
    previousBodyOverflow = document.body.style.overflow || '';
    previousViewport = { x: window.scrollX, y: window.scrollY };
    document.body.style.overflow = 'hidden';
    modal.hidden = false;
    modal.setAttribute('data-open', 'true');
    try {
      modal.showModal();
    } catch (error) {
      finishFullscreenClose();
      return;
    }
    modal.querySelector('button[data-events-stats-modal-close]')?.focus({ preventScroll: true });
    const chart = activeChartInstance;
    if (chart) setTimeout(() => chart.resize(), 60);
  }

  expandButtons.forEach(button => {
    if (!supportsModal) button.hidden = true;
    button.addEventListener('click', () => openFullscreenModal(button));
  });
  if (modal) {
    modal.querySelectorAll('[data-events-stats-modal-close]').forEach(element => {
      element.addEventListener('click', closeFullscreenModal);
    });
    modal.addEventListener('cancel', event => {
      event.preventDefault();
      closeFullscreenModal();
    });
    modal.addEventListener('close', () => {
      // A queued close from the previous chart must not close a reopened dialog.
      if (!modal.open) finishFullscreenClose();
    });
  }

function syncStatsChartsTheme() {
    const t = getChartThemeColors();
    const tt = getTooltipTheme(t);
    chartInstances.forEach((chart) => {
      const { options } = chart;
      if (options.plugins?.tooltip) {
        Object.assign(options.plugins.tooltip, tt);
      }
      if (options.plugins?.legend?.labels) {
        options.plugins.legend.labels.color = t.tickColor;
      }
      if (chart.config.type === 'line' && chart.data.datasets?.length) {
        chart.data.datasets.forEach((ds) => {
          if (ds.label === 'Gesamtdurchschnitt') {
            ds.borderColor = t.avgLineColor;
          }
        });
      }
      Object.keys(options.scales || {}).forEach((key) => {
        const sc = options.scales[key];
        if (!sc) return;
        if (sc.grid && sc.grid.display !== false) {
          sc.grid.color = t.gridColor;
          if ('borderColor' in sc.grid) sc.grid.borderColor = t.gridColor;
        }
        if (sc.ticks) sc.ticks.color = t.tickColor;
        if (sc.title && sc.title.display) sc.title.color = t.tickColor;
        if (sc.border) sc.border.color = t.gridColor;
        else sc.border = { display: true, color: t.gridColor };
      });
      chart.update('none');
    });
  }

  document.documentElement.addEventListener('themechange', syncStatsChartsTheme);
});
