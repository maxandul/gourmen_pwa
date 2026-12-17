/* Events › Statistik (UX-2): Auswahl sofort anwenden, Verlauf als Linie.
 * Alle anderen Diagramme sind HTML-Balken ohne Skript. Ohne Chart.js
 * (offline) bleibt die Tabelle, und ein Satz erklaert das. */
(function () {
    'use strict';

    function bindAutosubmit() {
        document.querySelectorAll('select[data-autosubmit]').forEach(function (select) {
            select.addEventListener('change', function () {
                if (select.form) { select.form.submit(); }
            });
        });
    }

    function token(styles, name) {
        return styles.getPropertyValue(name).trim();
    }

    function drawTrend() {
        var canvas = document.getElementById('events-stats-trend');
        var dataEl = document.getElementById('events-stats-trend-data');
        if (!canvas || !dataEl) { return; }
        if (typeof window.Chart === 'undefined') {
            canvas.closest('.chart-panel__canvas').hidden = true;
            var note = document.getElementById('events-stats-trend-offline');
            if (note) { note.hidden = false; }
            return;
        }
        var data = JSON.parse(dataEl.textContent);
        var styles = getComputedStyle(document.documentElement);
        var datasets = [{
            data: data.values,
            borderColor: token(styles, '--color-interactive-primary'),
            pointBackgroundColor: token(styles, '--color-interactive-primary'),
            borderWidth: 3,
            tension: 0,
            pointRadius: 3
        }];
        if (data.overallAvg !== null && data.overallAvg !== undefined) {
            datasets.push({
                data: data.values.map(function () { return data.overallAvg; }),
                borderColor: token(styles, '--color-text-secondary'),
                borderWidth: 2,
                borderDash: [6, 4],
                pointRadius: 0
            });
        }
        new window.Chart(canvas, {
            type: 'line',
            data: { labels: data.labels, datasets: datasets },
            options: {
                maintainAspectRatio: false,
                animation: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            title: function (items) {
                                var i = items[0].dataIndex;
                                return data.labels[i] + ' · ' + (data.restaurants[i] || '');
                            },
                            label: function (item) {
                                return 'CHF ' + Number(item.parsed.y).toFixed(2);
                            }
                        }
                    }
                },
                scales: {
                    x: { ticks: { color: token(styles, '--color-text-secondary'), maxRotation: 0, autoSkip: true }, grid: { display: false } },
                    y: { ticks: { color: token(styles, '--color-text-secondary') }, grid: { color: token(styles, '--color-border-default') } }
                }
            }
        });
    }

    function init() {
        bindAutosubmit();
        drawTrend();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
