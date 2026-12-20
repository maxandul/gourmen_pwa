/* Merch (UX-6a): Menge mit «−» und «+», Betrag rechnet beim Eintippen mit
 * (vorlaeufig, gleiche Regel wie der Server: Zuschuss hoechstens Warenwert),
 * «n gewählt» je Artikel, Bestaetigungsdialoge und Schutz vor doppeltem Absenden.
 * Ohne JavaScript bleibt das Zahlenfeld; den Betrag rechnet dann die Pruefseite. */
(function () {
    'use strict';

    function chf(rappen) {
        var text = (rappen / 100).toFixed(2);
        var parts = text.split('.');
        parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, '’');
        return 'CHF ' + parts.join('.');
    }

    function qty(input) {
        var value = parseInt(input.value, 10);
        return isNaN(value) || value < 0 ? 0 : Math.min(value, 10);
    }

    function refresh(form) {
        var goods = 0;
        form.querySelectorAll('input[data-price]').forEach(function (input) {
            goods += qty(input) * parseInt(input.getAttribute('data-price'), 10);
        });
        var subsidy = Math.min(parseInt(form.getAttribute('data-subsidy'), 10) || 0, goods);
        var box = form.querySelector('[data-merch-amounts]');
        if (box) {
            box.querySelector('[data-merch-goods]').textContent = chf(goods);
            box.querySelector('[data-merch-subsidy]').textContent = '− ' + chf(subsidy);
            box.querySelector('[data-merch-due]').textContent = chf(goods - subsidy);
        }
        form.querySelectorAll('[data-merch-article]').forEach(function (group) {
            var chosen = 0;
            group.querySelectorAll('input[data-price]').forEach(function (input) {
                if (qty(input) > 0) { chosen += 1; }
            });
            var label = group.querySelector('[data-merch-chosen]');
            if (label) { label.textContent = chosen ? chosen + ' gewählt' : label.getAttribute('data-empty'); }
        });
    }

    document.querySelectorAll('form[data-merch-order]').forEach(function (form) {
        form.addEventListener('input', function () { refresh(form); });
        form.querySelectorAll('[data-qty-stepper]').forEach(function (box) {
            var input = box.querySelector('input');
            box.querySelectorAll('[data-qty-step]').forEach(function (button) {
                button.addEventListener('click', function () {
                    input.value = Math.max(0, Math.min(10, qty(input) + parseInt(button.getAttribute('data-qty-step'), 10)));
                    refresh(form);
                });
            });
        });
        refresh(form);
    });

    document.addEventListener('click', function (event) {
        var opener = event.target.closest('[data-dialog-open]');
        if (!opener) { return; }
        var dialog = document.getElementById(opener.getAttribute('data-dialog-open'));
        if (dialog && typeof dialog.showModal === 'function') {
            event.preventDefault();
            dialog.showModal();
        }
    });

    // Doppeltes Absenden (A-052): nach dem ersten Absenden Knoepfe sperren.
    document.querySelectorAll('form[data-once]').forEach(function (form) {
        form.addEventListener('submit', function () {
            window.setTimeout(function () {
                form.querySelectorAll('button[type="submit"]').forEach(function (button) { button.disabled = true; });
            }, 0);
        });
    });
})();
