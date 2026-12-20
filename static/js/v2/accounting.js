/* Buchhaltung (UX-5): Bestaetigungsdialoge, Jahreswahl sofort wirksam und
 * «Jahresergebnis im Verlauf» als Linie (Musterseite 11). Ohne Chart.js (offline)
 * bleibt die Tabelle unter dem Diagramm, und ein Satz erklaert das. */
(function () {
    'use strict';

    document.addEventListener('click', function (event) {
        var opener = event.target.closest('[data-dialog-open]');
        if (!opener) { return; }
        var dialog = document.getElementById(opener.getAttribute('data-dialog-open'));
        if (dialog && typeof dialog.showModal === 'function') {
            event.preventDefault();
            dialog.showModal();
        }
    });

    document.querySelectorAll('select[data-autosubmit]').forEach(function (select) {
        select.addEventListener('change', function () {
            if (select.form) { select.form.submit(); }
        });
    });

    function chf(value) {
        return Number(value).toLocaleString('de-CH', { minimumFractionDigits: 0, maximumFractionDigits: 0 });
    }

    function drawResult() {
        var canvas = document.getElementById('accounting-result-chart');
        var dataEl = document.getElementById('accounting-result-data');
        if (!canvas || !dataEl) { return; }
        if (typeof window.Chart === 'undefined') {
            canvas.closest('.chart-panel__canvas').hidden = true;
            var note = document.getElementById('accounting-result-offline');
            if (note) { note.hidden = false; }
            return;
        }
        var data = JSON.parse(dataEl.textContent);
        var styles = getComputedStyle(document.documentElement);
        function token(name) { return styles.getPropertyValue(name).trim(); }
        var line = token('--color-interactive-primary');
        new window.Chart(canvas, {
            type: 'line',
            data: { labels: data.labels, datasets: [{ data: data.values, borderColor: line, borderWidth: 3, tension: 0, pointRadius: 3, pointBackgroundColor: line }] },
            options: {
                maintainAspectRatio: false,
                animation: false,
                elements: { point: { hitRadius: 8 } },
                plugins: {
                    legend: { display: false },
                    tooltip: { callbacks: { label: function (item) { return 'CHF ' + chf(item.parsed.y); } } }
                },
                scales: {
                    x: { ticks: { color: token('--color-text-secondary'), maxRotation: 0, autoSkip: true }, grid: { display: false } },
                    y: { ticks: { color: token('--color-text-secondary'), callback: chf }, grid: { color: token('--color-border-default') } }
                }
            }
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', drawResult);
    } else {
        drawResult();
    }
})();
