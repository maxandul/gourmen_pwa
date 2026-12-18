/**
 * Gourmen App JavaScript
 * Hauptfunktionalität für die Webapp
 */

// CSRF Token für AJAX requests
const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');

// Helper, um CSRF Token konsistent zu liefern
function getCSRFToken() {
    // Bevorzugt global gecachten Wert
    if (csrfToken) return csrfToken;
    // Fallback: erneut aus dem DOM lesen
    const meta = document.querySelector("meta[name='csrf-token']");
    return meta?.getAttribute('content') || '';
}

// Stelle sicher, dass die Funktion global verfügbar ist (PWA/installed context)
// und von anderen Skripten wie pwa.js referenziert werden kann.
window.getCSRFToken = getCSRFToken;

/** Lucide-Sprite wie in Templates (use href); Fallback = aktuell ausgelieferter Hash. */
function getLucideSpriteBaseHref() {
    const useEl = document.querySelector('use[href*=".svg#"]');
    if (useEl) {
        const href = useEl.getAttribute('href') || '';
        const hash = href.indexOf('#');
        if (hash > 0) {
            return href.slice(0, hash);
        }
    }
    return '/static/icons/lucide-sprite.491ba593.svg';
}

function lucideInlineIcon(symbolId, extraIconClasses) {
    const base = getLucideSpriteBaseHref();
    const extra = (extraIconClasses || '').trim().split(/\s+/).filter(Boolean);
    const cls = ['icon'].concat(extra).join(' ');
    return `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><use href="${base}#${symbolId}"></use></svg>`;
}

/**
 * Kurz-Hinweise (AJAX, Push): einheitlich über V2 Toast (`static/js/v2/toast.js`).
 * Läuft erst nach vollem Seitenaufbau; Toast ist dann global verfügbar.
 */
function showToast(message, type = 'info', options = {}) {
    const {
        timeout = 5000,
        persistent = false,
    } = options;
    const duration = persistent ? 0 : timeout;
    const allowed = ['success', 'error', 'warning', 'info'];
    const normalized = allowed.includes(type) ? type : 'info';

    if (typeof Toast !== 'undefined' && typeof Toast.show === 'function') {
        Toast.show(normalized, String(message ?? ''), null, { duration });
        return null;
    }

    console.warn('[app] Toast nicht verfügbar:', message);
    return null;
}

/** Legacy-Hook: früher `.top-notification`; nur noch für Fremd-HTML relevant. */
function removeTopNotification(notification) {
    if (!notification || !notification.parentNode) return;
    notification.style.animation = 'slideOutUp 0.3s ease forwards';
    setTimeout(() => {
        if (notification.parentNode) {
            notification.remove();
            updateFlashMessagesPosition();
        }
    }, 300);
}

/**
 * Falls Flash-Bereich `position: fixed` nutzt (Legacy-CSS): unter `#top-notifications` ausrichten.
 * Im V2-Layout sind Flash-Meldungen im normalen Dokumentfluss — dann ist diese Funktion wirkungslos.
 */
function updateFlashMessagesPosition() {
    const container = document.getElementById('top-notifications');
    const flashRoot = document.querySelector('.flash-messages');
    if (!container || !flashRoot) return;
    const pos = window.getComputedStyle(flashRoot).position;
    if (pos !== 'fixed') return;

    flashRoot.style.top = `${70 + container.offsetHeight}px`;
}

function showLegacyToast(message, type = 'info') {
    console.warn('showLegacyToast ist veraltet, bitte showToast verwenden.');
    return showToast(message, type);
}

// Loading state management
function setLoadingState(button, loading) {
    if (loading) {
        button.disabled = true;
        button.setAttribute('data-original-text', button.textContent);
        button.innerHTML = '<span class="spinner"></span> ' + button.textContent;
    } else {
        button.disabled = false;
        button.innerHTML = button.getAttribute('data-original-text') || button.textContent;
    }
}

/** Entfernt eine Flash-Meldung (und den leeren Bereich) sofort. */
function dismissFlashMessage(message) {
    if (!message || !message.parentNode) return;
    const root = message.closest('.flash-messages');
    message.remove();
    if (root && !root.querySelector('.flash-message')) {
        root.remove();
    }
    updateFlashMessagesPosition();
}

// Flash-Meldungen: Schliessen-Knopf (A-120) und Ausblenden nach Typ.
// Erfolg/Info verschwinden nach 5 s; Fehler und Warnungen bleiben, bis man
// sie schliesst, damit sie lesbar bleiben.
function initializeFlashMessages() {
    const flashMessages = document.querySelectorAll('.flash-message');
    flashMessages.forEach(message => {
        const close = message.querySelector('.flash-close');
        if (close) {
            close.addEventListener('click', () => {
                const next = message.nextElementSibling || message.previousElementSibling;
                dismissFlashMessage(message);
                const nextClose = next && next.querySelector('.flash-close');
                if (nextClose) nextClose.focus();
            });
        }

        const persistent = message.classList.contains('flash-error')
            || message.classList.contains('flash-warning');
        if (persistent) return;

        setTimeout(() => {
            message.style.opacity = '0';
            setTimeout(() => dismissFlashMessage(message), 300);
        }, 5000);
    });

    updateFlashMessagesPosition();
}

// Feldfehler (UX-1b-1, A-018): Jede `.form-field__error` gehoert zum Eingabefeld
// im selben `.form-field`. Hier zentral verknuepfen (aria-invalid,
// aria-describedby). UX-1b-3: pro Formular zusaetzlich eine
// Fehlerzusammenfassung oben mit Links zu den Feldern (.error-summary).
// Fokus: auf die Zusammenfassung des ersten Formulars mit Fehlern
// (entschieden 13.12.2026, docs/UX_KONZEPT.md Abschnitt 4).
let fieldErrorUid = 0;

function fieldLabelText(input) {
    let label = null;
    if (input.id) {
        label = document.querySelector('label[for="' + CSS.escape(input.id) + '"]');
    }
    if (!label) {
        const field = input.closest('.form-field');
        label = field && field.querySelector('.form-field__label, label');
    }
    const raw = label ? label.textContent : (input.getAttribute('aria-label') || input.name || '');
    return raw.replace(/\*/g, '').replace(/\s+/g, ' ').trim().replace(/:$/, '');
}

function revealField(input) {
    // Geschlossene Klappen oeffnen und inaktive Tabs aktivieren, damit das Feld sichtbar ist.
    let node = input.parentElement;
    while (node) {
        if (node.tagName === 'DETAILS' && !node.open) node.open = true;
        if (node.classList && node.classList.contains('tabs__panel') &&
            !node.classList.contains('tabs__panel--active')) {
            const tab = node.id && document.querySelector('[aria-controls="' + CSS.escape(node.id) + '"]');
            if (tab) tab.click();
        }
        node = node.parentElement;
    }
}

function buildErrorSummary(form, entries) {
    const existing = form.querySelector('.error-summary');
    if (existing) existing.remove();

    const summary = document.createElement('div');
    const titleId = 'error-summary-' + (++fieldErrorUid);
    summary.className = 'alert alert--error error-summary';
    summary.setAttribute('tabindex', '-1');
    summary.setAttribute('role', 'group');
    summary.setAttribute('aria-labelledby', titleId);

    const spriteUse = document.querySelector('use[href*="lucide-sprite"]');
    if (spriteUse) {
        const sprite = spriteUse.getAttribute('href').split('#')[0];
        const svgNs = 'http://www.w3.org/2000/svg';
        const icon = document.createElementNS(svgNs, 'svg');
        icon.setAttribute('class', 'alert__icon');
        icon.setAttribute('viewBox', '0 0 24 24');
        icon.setAttribute('fill', 'none');
        icon.setAttribute('stroke', 'currentColor');
        icon.setAttribute('stroke-width', '2');
        icon.setAttribute('aria-hidden', 'true');
        const use = document.createElementNS(svgNs, 'use');
        use.setAttribute('href', sprite + '#circle-alert');
        icon.appendChild(use);
        summary.appendChild(icon);
    }

    const content = document.createElement('div');
    content.className = 'alert__content';
    const title = document.createElement('h2');
    title.className = 'error-summary__title';
    title.id = titleId;
    title.textContent = entries.length === 1
        ? 'Bitte 1 Angabe prüfen'
        : 'Bitte ' + entries.length + ' Angaben prüfen';
    content.appendChild(title);

    const list = document.createElement('ul');
    list.className = 'error-summary__list';
    entries.forEach(({ input, error }) => {
        const item = document.createElement('li');
        const link = document.createElement('a');
        if (!input.id) input.id = 'field-' + (++fieldErrorUid);
        link.href = '#' + input.id;
        const label = fieldLabelText(input);
        const message = error.textContent.replace(/\s+/g, ' ').trim();
        link.textContent = label ? label + ': ' + message : message;
        link.addEventListener('click', (event) => {
            event.preventDefault();
            revealField(input);
            input.focus({ preventScroll: true });
            input.scrollIntoView({ block: 'center', behavior: 'smooth' });
        });
        item.appendChild(link);
        list.appendChild(item);
    });
    content.appendChild(list);
    summary.appendChild(content);

    form.insertBefore(summary, form.firstChild);
    return summary;
}

function initializeFieldErrors() {
    const errors = document.querySelectorAll('.form-field .form-field__error');
    let firstInvalid = null;
    const byForm = new Map();
    errors.forEach(error => {
        if (!error.textContent.trim()) return;
        const field = error.closest('.form-field');
        const input = field && field.querySelector(
            'input:not([type="hidden"]), select, textarea'
        );
        if (!input) return;
        if (!error.id) {
            error.id = (input.id || ('field-' + (++fieldErrorUid))) + '-error';
        }
        const described = (input.getAttribute('aria-describedby') || '')
            .split(/\s+/).filter(Boolean);
        if (!described.includes(error.id)) described.push(error.id);
        input.setAttribute('aria-describedby', described.join(' '));
        input.setAttribute('aria-invalid', 'true');
        if (!firstInvalid && !input.disabled) firstInvalid = input;
        const form = input.form || error.closest('form');
        if (form) {
            if (!byForm.has(form)) byForm.set(form, []);
            byForm.get(form).push({ input, error });
        }
    });

    let focusTarget = null;
    byForm.forEach((entries, form) => {
        const summary = buildErrorSummary(form, entries);
        if (!focusTarget) {
            focusTarget = summary;
        }
    });
    if (!focusTarget) focusTarget = firstInvalid;

    const focusTaken = document.activeElement && document.activeElement !== document.body;
    if (focusTarget && !focusTaken) {
        focusTarget.focus({ preventScroll: false });
    }
}

// Star Rating System
function initializeStarRatings() {
    const starRatings = document.querySelectorAll('.star-rating');
    
    starRatings.forEach(rating => {
        const stars = rating.querySelectorAll('.star');
        const hiddenInput = rating.querySelector('input[type="hidden"]');
        
        // Set initial state
        if (hiddenInput.value) {
            const value = parseInt(hiddenInput.value);
            stars.forEach((star, index) => {
                if (index < value) {
                    star.classList.add('selected');
                }
            });
        }
        
        // Add click handlers
        stars.forEach((star, index) => {
            star.addEventListener('click', () => {
                const value = index + 1;
                hiddenInput.value = value;
                
                // Update visual state
                stars.forEach((s, i) => {
                    if (i < value) {
                        s.classList.add('selected');
                    } else {
                        s.classList.remove('selected');
                    }
                });
            });
            
            // Add hover effects
            star.addEventListener('mouseenter', () => {
                stars.forEach((s, i) => {
                    if (i <= index) {
                        s.classList.add('active');
                    } else {
                        s.classList.remove('active');
                    }
                });
            });
            
            star.addEventListener('mouseleave', () => {
                stars.forEach(s => s.classList.remove('active'));
            });
        });
    });
}

function isLocalhostServiceWorkerDisabled() {
    const isLocalhost = ['localhost', '127.0.0.1', '::1'].includes(window.location.hostname);
    const forceEnableSw = (
        new URLSearchParams(window.location.search).get('pwa_sw') === '1' ||
        localStorage.getItem('PWA_SW_DEV') === '1'
    );
    return isLocalhost && !forceEnableSw;
}

/** Wenn auf localhost kein SW registriert ist (pwa.js Dev-Default), darf nicht auf `serviceWorker.ready` gewartet werden – das blockiert ohne Ende. */
function wireTechnicalPushButtonWithoutServiceWorker() {
    const enableBtn = document.getElementById('enable-push-btn');
    if (!enableBtn) {
        return;
    }
    enableBtn.addEventListener('click', () => {
        const msg = 'Auf localhost ist der Service Worker standardmässig aus. Für Push dieselbe Seite mit ?pwa_sw=1 aufrufen oder localStorage PWA_SW_DEV auf "1" setzen, dann neu laden.';
        if (typeof Toast !== 'undefined') {
            Toast.warning('Service Worker fehlt', msg, { duration: 14000 });
        } else {
            alert(msg);
        }
    });
}

// Push Notification Management
async function initializePushNotifications() {
    console.log('🔔 Initializing push notifications...');
    
    if (!('serviceWorker' in navigator) || !('PushManager' in window)) {
        console.log('Push notifications not supported');
        return;
    }
    
    try {
        if (isLocalhostServiceWorkerDisabled()) {
            const existingReg = await navigator.serviceWorker.getRegistration();
            if (!existingReg) {
                console.warn('Push: Kein Service Worker auf localhost (ohne ?pwa_sw=1) – Hinweis am Einstellungen-Button');
                wireTechnicalPushButtonWithoutServiceWorker();
                return;
            }
        }

        // Warte auf Service Worker (nutzt das native ready-Promise)
        const registration = await navigator.serviceWorker.ready;
        console.log('✅ Service Worker bereit für Push-Benachrichtigungen:', registration);
        
        // Hole VAPID public key
        const vapidPublicKey = await getVAPIDPublicKey();
        if (!vapidPublicKey) {
            console.error('Could not get VAPID public key');
            return;
        }
        
        // Prüfe Subscription-Status auf dem Server
        const serverStatus = await getPushSubscriptionStatus();
        if (!serverStatus.subscribed) {
            console.log('Not subscribed to push notifications yet');
            // Button per UI vorhanden (Account-Seite). Klick-Handler jetzt registrieren.
            const enableBtn = document.getElementById('enable-push-btn');
            if (enableBtn) {
                enableBtn.addEventListener('click', async () => {
                    enableBtn.disabled = true;
                    enableBtn.innerHTML = lucideInlineIcon('loader-circle', 'icon--spin') + '<span class="btn-text">Aktiviere...</span>';
                    const ok = await subscribeToPushNotifications(registration, vapidPublicKey);
                    if (!ok) {
                        enableBtn.disabled = false;
                        enableBtn.innerHTML = lucideInlineIcon('bell') + '<span class="btn-text">Benachrichtigungen aktivieren</span>';
                    } else {
                        // Erfolg: Button ausblenden
                        enableBtn.remove();
                    }
                });
            }
        } else {
            console.log('Already subscribed to push notifications:', serverStatus);
            // Prüfe ob Browser-Subscription noch existiert
            const existingSubscription = await registration.pushManager.getSubscription();
            if (!existingSubscription) {
                console.log('Browser subscription lost, re-subscribing...');
                await subscribeToPushNotifications(registration, vapidPublicKey);
            }
            // Falls bereits subscribed, Button ausblenden
            const enableBtn = document.getElementById('enable-push-btn');
            if (enableBtn) enableBtn.remove();
        }
        
    } catch (error) {
        console.error('Error initializing push notifications:', error);
    }
}

function urlBase64ToUint8Array(base64String) {
    const padding = '='.repeat((4 - base64String.length % 4) % 4);
    const base64 = (base64String + padding)
        .replace(/\-/g, '+')
        .replace(/_/g, '/');
        
    const rawData = window.atob(base64);
    const outputArray = new Uint8Array(rawData.length);
    
    for (let i = 0; i < rawData.length; ++i) {
        outputArray[i] = rawData.charCodeAt(i);
    }
    return outputArray;
}

async function getVAPIDPublicKey() {
    try {
        const response = await fetch('/api/vapid-public-key');
        if (!response.ok) {
            throw new Error(`Server hat geantwortet mit HTTP ${response.status}.`);
        }
        const data = await response.json();
        if (!data.public_key) {
            throw new Error('Kein öffentlicher Schlüssel in der Antwort.');
        }
        return data.public_key;
    } catch (error) {
        console.error('Error getting VAPID public key:', error);
        throw new Error('Öffentlicher VAPID-Schlüssel konnte nicht geladen werden. Push ist derzeit nicht möglich.');
    }
}

async function getPushSubscriptionStatus() {
    try {
        const csrf = document.querySelector("meta[name='csrf-token']")?.getAttribute('content') || '';
        const headers = csrf ? { 'X-CSRFToken': csrf } : {};
        const response = await fetch('/api/push/subscription-status', {
            headers,
            credentials: 'same-origin'
        });
        return await response.json();
    } catch (error) {
        console.error('Error getting push subscription status:', error);
        return { subscribed: false };
    }
}

async function subscribeToPushNotifications(registration, vapidPublicKey) {
    try {
        // Validiere VAPID Key
        if (!vapidPublicKey || vapidPublicKey.length < 80) {
            throw new Error('Der Server hat einen ungültigen VAPID-Schlüssel geliefert.');
        }
        
        // iOS Version Check
        const isIOS = /iPhone|iPad|iPod/.test(navigator.userAgent);
        if (isIOS) {
            const iOSVersionMatch = navigator.userAgent.match(/OS (\d+)_/);
            const iOSVersion = iOSVersionMatch ? parseFloat(iOSVersionMatch[1]) : 0;
            if (iOSVersion > 0 && iOSVersion < 16.4) {
                throw new Error('Push benötigt iOS 16.4 oder neuer. Bitte aktualisiere dein Gerät.');
            }
        }
        
        // Request permission
        const permission = await Notification.requestPermission();
        if (permission !== 'granted') {
            throw new Error('Zugriff auf Benachrichtigungen wurde verweigert.');
        }
        
        // Subscribe to push notifications
        let subscription;
        try {
            subscription = await registration.pushManager.subscribe({
                userVisibleOnly: true,
                applicationServerKey: urlBase64ToUint8Array(vapidPublicKey)
            });
        } catch (subError) {
            console.error('Push subscription error:', subError);
            throw new Error(`Push-Subscription fehlgeschlagen: ${subError.message}`);
        }
        
        // Send subscription to server
        const csrf = document.querySelector("meta[name='csrf-token']")?.getAttribute('content') || '';
        const response = await fetch('/api/push/subscribe', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                ...(csrf ? { 'X-CSRFToken': csrf } : {})
            },
            credentials: 'same-origin',
            body: JSON.stringify({
                subscription: subscription.toJSON()
            })
        });
        
        if (!response.ok) {
            let details = '';
            try {
                const err = await response.json();
                details = err?.error || JSON.stringify(err);
            } catch (_) {}
            throw new Error(`Registrierung der Subscription fehlgeschlagen (HTTP ${response.status} ${response.statusText}) ${details}`);
        }
        
        const result = await response.json();
        console.log('Successfully subscribed to push notifications:', result);

        document.querySelectorAll('.pwa-push-standalone-alert').forEach((el) => el.remove());

        const button = document.getElementById('push-notification-btn');
        if (button) {
            button.remove();
        }
        
        showToast('Push-Benachrichtigungen aktiviert.', 'success');
        return true;
        
    } catch (error) {
        console.error('Error subscribing to push notifications:', error);
        showToast(`Fehler beim Aktivieren der Push-Benachrichtigungen: ${error.message}`, 'error');
        return false;
    }
}

/** Fuer `pwa.js` (Top-Leiste): gleicher Subscribe-Flow wie Account/Dashboard. */
window.gourmenSubscribeToPushNotifications = subscribeToPushNotifications;
window.gourmenGetVAPIDPublicKey = getVAPIDPublicKey;

function showPushNotificationButton(registration, vapidPublicKey) {
    // Prüfe ob Button bereits existiert
    if (document.getElementById('push-notification-btn')) return;
    
    // Erstelle Button für Push-Benachrichtigungen
    const button = document.createElement('button');
    button.id = 'push-notification-btn';
    button.className = 'btn btn--primary push-notification-btn';
    button.innerHTML = lucideInlineIcon('bell') + '<span class="btn-text">Push-Benachrichtigungen aktivieren</span>';
    
    button.addEventListener('click', async () => {
        button.disabled = true;
        button.innerHTML = lucideInlineIcon('loader-circle', 'icon--spin') + '<span class="btn-text">Aktiviere...</span>';
        
        const success = await subscribeToPushNotifications(registration, vapidPublicKey);
        
        if (!success) {
            button.disabled = false;
            button.innerHTML = lucideInlineIcon('bell') + '<span class="btn-text">Push-Benachrichtigungen aktivieren</span>';
        }
    });
    
    // Füge Button zur Seite hinzu (z.B. in der Account-Sektion)
    const container = document.querySelector('.page-actions') || document.querySelector('.card-actions') || document.body;
    container.appendChild(button);
}

// Meldung des Test-Push direkt unter dem Knopf (Einstellungen, A-119); sonst als Toast.
function showPushTestStatus(message, type) {
    const box = document.getElementById('push-test-status');
    const text = box ? box.querySelector('.status-text') : null;
    if (box && text && window.gourmenPWA && typeof window.gourmenPWA.showUpdateStatus === 'function') {
        window.gourmenPWA.showUpdateStatus(box, text, message, type);
        return true;
    }
    return false;
}

async function testPushNotification() {
    showPushTestStatus('Test-Push wird gesendet …', 'info');
    try {
        const csrf = document.querySelector("meta[name='csrf-token']")?.getAttribute('content') || '';
        const response = await fetch('/api/push/test', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                ...(csrf ? { 'X-CSRFToken': csrf } : {})
            },
            credentials: 'same-origin'
        });
        
        const result = await response.json();
        
        if (result.success) {
            if (!showPushTestStatus(result.message, 'success')) showToast(result.message, 'success');
        } else {
            throw new Error(result.error || 'Test fehlgeschlagen');
        }
        
    } catch (error) {
        console.error('Error testing push notification:', error);
        const failMessage = `Push-Test fehlgeschlagen: ${error.message}`;
        if (!showPushTestStatus(failMessage, 'error')) showToast(failMessage, 'error');
    }
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Gourmen App initialisiert');
    
    // Initialize flash messages
    initializeFlashMessages();
    
    // Feldfehler mit Feldern verknuepfen (vor anderen Initialisierungen,
    // damit ein Fehler dort die Verknuepfung nicht verhindert)
    initializeFieldErrors();

    // Initialize star ratings
    initializeStarRatings();
    
    // Check if user is authenticated (this will be set by the template)
    const isAuthenticated = document.body.hasAttribute('data-authenticated');
    
    if (isAuthenticated) {
        initializePushNotifications();
    }
});

// Export functions for global use
window.showToast = showToast;
window.removeTopNotification = removeTopNotification;
window.updateFlashMessagesPosition = updateFlashMessagesPosition;
window.setLoadingState = setLoadingState;
window.testPushNotification = testPushNotification;



