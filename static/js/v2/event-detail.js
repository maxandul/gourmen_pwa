/* Eventdetail (UX-2): Bestaetigungsdialoge und BillBro-Abgleich ohne Datenverlust. */
(function () {
    'use strict';

    // Bestaetigungsdialog oeffnen: Knopf mit data-dialog-open="<id des dialog>".
    document.addEventListener('click', function (event) {
        var opener = event.target.closest('[data-dialog-open]');
        if (!opener) { return; }
        var dialog = document.getElementById(opener.getAttribute('data-dialog-open'));
        if (dialog && typeof dialog.showModal === 'function') {
            event.preventDefault();
            dialog.showModal();
        }
    });

    // BillBro-Abgleich (#43): statt die Seite neu zu laden, Hinweis «Neue Werte da»
    // zeigen. So geht keine angefangene Eingabe verloren.
    var panel = document.querySelector('[data-billbro-sync-url]');
    var notice = document.querySelector('[data-billbro-refresh]');
    if (!panel || !notice || typeof fetch !== 'function') { return; }
    var url = panel.getAttribute('data-billbro-sync-url');
    var lastSig = null;
    var timer = null;

    function pull() {
        if (document.visibilityState !== 'visible' || !notice.hidden) { return; }
        fetch(url, { credentials: 'same-origin', cache: 'no-store' })
            .then(function (response) { return response.ok ? response.json() : null; })
            .then(function (data) {
                if (!data) { return; }
                var sig = JSON.stringify(data);
                if (lastSig !== null && sig !== lastSig) {
                    notice.hidden = false;
                    window.clearInterval(timer);
                }
                lastSig = sig;
            })
            .catch(function () { /* offline: naechster Versuch spaeter */ });
    }

    pull();
    timer = window.setInterval(pull, 12000);
    document.addEventListener('visibilitychange', function () {
        if (document.visibilityState === 'visible') { pull(); }
    });
})();
