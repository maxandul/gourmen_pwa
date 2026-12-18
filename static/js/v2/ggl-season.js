/* GGL (UX-3, Steckbrief GGL): Saison sofort wechseln, «Punkte im Verlauf» als Linie.
 * Nur du (Orange) und die Spitze hervorgehoben, alle anderen duenn in Grau
 * (Musterseite 11 und 24 A). «Ø daneben je Schätzung» sind HTML-Balken ohne Skript.
 * Ohne Chart.js (offline) bleibt die Tabelle, und ein Satz erklaert das. */
(function () {
    'use strict';

    function bindAutosubmit() {
        document.querySelectorAll('select[data-autosubmit]').forEach(function (select) {
            select.addEventListener('change', function () {
                if (select.form) { select.form.submit(); }
            });
        });
    }

    function points(value) {
        var rounded = Math.round(value * 10) / 10;
        return String(rounded % 1 === 0 ? rounded : rounded.toFixed(1));
    }

    function drawPoints() {
        var canvas = document.getElementById('ggl-points-chart');
        var dataEl = document.getElementById('ggl-points-data');
        if (!canvas || !dataEl) { return; }
        if (typeof window.Chart === 'undefined') {
            canvas.closest('.chart-panel__canvas').hidden = true;
            var note = document.getElementById('ggl-points-offline');
            if (note) { note.hidden = false; }
            return;
        }
        var data = JSON.parse(dataEl.textContent);
        var styles = getComputedStyle(document.documentElement);
        function token(name) { return styles.getPropertyValue(name).trim(); }
        var self = token('--color-interactive-primary');
        var strong = token('--color-text-primary');
        var muted = token('--brand-primary-400');

        var datasets = data.series.map(function (member, i) {
            var isSelf = member.id === data.selfId;
            var isLeader = data.leaderIds.indexOf(member.id) !== -1;
            return {
                label: member.label,
                data: data.values[i],
                borderColor: isSelf ? self : (isLeader ? strong : muted),
                borderWidth: isSelf ? 3 : (isLeader ? 2.5 : 1),
                tension: 0.25,
                // Hervorgehobene Linien zuletzt zeichnen, damit sie oben liegen.
                order: isSelf ? 0 : (isLeader ? 1 : 2)
            };
        });

        new window.Chart(canvas, {
            type: 'line',
            data: { labels: data.labels, datasets: datasets },
            options: {
                maintainAspectRatio: false,
                animation: false,
                interaction: { mode: 'nearest', intersect: false },
                elements: { point: { radius: 0, hitRadius: 8 } },
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            title: function (items) {
                                var i = items[0].dataIndex;
                                return data.labels[i] + (data.restaurants[i] ? ' · ' + data.restaurants[i] : '');
                            },
                            label: function (item) {
                                return item.dataset.label + ': ' + points(item.parsed.y) + ' Punkte';
                            }
                        }
                    }
                },
                scales: {
                    x: { ticks: { color: token('--color-text-secondary'), maxRotation: 0, autoSkip: true }, grid: { display: false } },
                    y: { beginAtZero: true, ticks: { color: token('--color-text-secondary') }, grid: { color: token('--color-border-default') } }
                }
            }
        });
    }

    function init() {
        bindAutosubmit();
        drawPoints();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
