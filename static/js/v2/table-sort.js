/* Sortierbare Tabellen (UX-2, Musterseite Abschnitt 13).
 * Tabelle mit data-sortable-table; Kopf-Knopf .sort-button mit data-sort-col
 * (Zellindex) und data-sort-best (asc|desc). Werte aus data-value der Zellen.
 * Erster Klick sortiert in die beste Richtung der Spalte, der zweite dreht. */
(function () {
    'use strict';

    function sortTable(table, button) {
        var th = button.closest('th');
        var col = Number(button.getAttribute('data-sort-col'));
        var current = th.getAttribute('aria-sort');
        var dir;
        if (current) {
            dir = current === 'ascending' ? 'descending' : 'ascending';
        } else {
            dir = button.getAttribute('data-sort-best') === 'asc' ? 'ascending' : 'descending';
        }
        table.querySelectorAll('th[aria-sort]').forEach(function (cell) {
            cell.removeAttribute('aria-sort');
        });
        th.setAttribute('aria-sort', dir);
        var body = table.tBodies[0];
        var rows = Array.prototype.slice.call(body.rows);
        rows.sort(function (a, b) {
            var va = Number(a.cells[col].getAttribute('data-value'));
            var vb = Number(b.cells[col].getAttribute('data-value'));
            return dir === 'ascending' ? va - vb : vb - va;
        });
        rows.forEach(function (row) { body.appendChild(row); });
    }

    function init() {
        document.querySelectorAll('[data-sortable-table]').forEach(function (table) {
            table.addEventListener('click', function (event) {
                var button = event.target.closest('[data-sort-col]');
                if (button) { sortTable(table, button); }
            });
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
