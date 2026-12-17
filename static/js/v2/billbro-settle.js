/* BillBro abrechnen, Schritt Rechnung: Betrag zum Bezahlen waehrend der Eingabe.
   Nur Anzeige. Gleiche Formel wie der Server (backend/routes/billbro.py):
   Trinkgeld = Rechnung * 7 // 100 (Rappen), Vorschlag = auf 10 Franken aufgerundet.
   Gespeichert und abgerechnet wird ausschliesslich serverseitig. */
(function () {
    'use strict';

    var PATTERN = /^(?:[0-9]+|[0-9]{1,3}(?:['’ ][0-9]{3})+)(?:[.,][0-9]{1,2})?$/;

    function toRappen(text) {
        text = (text || '').trim();
        if (text.indexOf('CHF ') === 0) { text = text.slice(4).trim(); }
        if (!PATTERN.test(text)) { return null; }
        var parts = text.replace(/['’ ]/g, '').replace(',', '.').split('.');
        var cents = parts[1] ? (parts[1] + '0').slice(0, 2) : '00';
        var value = parseInt(parts[0], 10) * 100 + parseInt(cents, 10);
        return value > 0 ? value : null;
    }

    function chf(rappen) {
        var franken = Math.floor(rappen / 100);
        var rest = String(rappen % 100);
        if (rest.length < 2) { rest = '0' + rest; }
        return 'CHF ' + String(franken).replace(/\B(?=(\d{3})+(?!\d))/g, '’') + '.' + rest;
    }

    function setText(root, selector, text) {
        root.querySelectorAll(selector).forEach(function (el) { el.textContent = text; });
    }

    function update(root) {
        var input = root.querySelector('[data-settle-bill]');
        var bill = input ? toRappen(input.value) : null;
        var empty = root.getAttribute('data-settle-empty') || '–';
        if (bill === null) {
            setText(root, '[data-settle-tip]', empty);
            setText(root, '[data-settle-suggested]', empty);
            return;
        }
        var tip = Math.floor(bill * 7 / 100);
        var suggested = Math.ceil((bill + tip) / 1000) * 1000;
        setText(root, '[data-settle-tip]', chf(tip));
        setText(root, '[data-settle-suggested]', chf(suggested));
        setText(root, '[data-settle-effective]', chf(suggested - bill) + ' (' + ((suggested - bill) * 100 / bill).toFixed(1) + ' %)');
    }

    function syncOwnTotal(root) {
        var own = root.querySelector('[data-settle-own]');
        var field = root.querySelector('[data-settle-own-field]');
        if (!own || !field) { return; }
        field.hidden = !own.checked;
        var input = field.querySelector('input');
        if (input) { input.required = own.checked; }
    }

    /* «Auslegendes Mitglied» nur zeigen, wenn ein Mitglied auslegt. */
    function syncPayer(root) {
        var payer = root.querySelector('[data-settle-payer]');
        var field = root.querySelector('[data-settle-payer-field]');
        if (!payer || !field) { return; }
        field.hidden = !payer.checked;
        var select = field.querySelector('select');
        if (select) { select.required = payer.checked; }
    }

    document.querySelectorAll('[data-settle-live]').forEach(function (root) {
        root.addEventListener('input', function () { update(root); });
        root.addEventListener('change', function () { syncOwnTotal(root); syncPayer(root); });
        update(root);
        syncOwnTotal(root);
        syncPayer(root);
    });
})();
