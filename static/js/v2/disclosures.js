/* Native details with optional session state and explicit filter/action collapse. */
(function () {
  'use strict';
  const selector = 'details[data-disclosure-key]';
  const defaults = new WeakMap();

  function store(details) {
    try {
      window.sessionStorage.setItem(details.dataset.disclosureKey, details.open ? '1' : '0');
    } catch (error) { /* Storage is optional, including its property getter. */ }
  }

  function restore(details) {
    let value;
    try {
      value = window.sessionStorage.getItem(details.dataset.disclosureKey);
    } catch (error) {
      // On bfcache return, retain the current native state when reads are unavailable.
      return;
    }
    details.open = value === '1' || (value !== '0' && defaults.get(details));
  }

  function close(details) {
    details.open = false;
    // Persist before a native navigation unloads the page; toggle is asynchronous.
    store(details);
  }

  function bind(details) {
    if (defaults.has(details) || !details.dataset.disclosureKey) return;
    defaults.set(details, details.open);
    restore(details);
    details.addEventListener('toggle', function () { store(details); });
    details.addEventListener('submit', function (event) {
      const form = event.target;
      if (event.defaultPrevented || !form.matches('form[data-disclosure-close]') ||
          form.closest(selector) !== details ||
          (form.getAttribute('method') || 'get').toLowerCase() !== 'get') return;
      close(details);
    });
    details.addEventListener('click', function (event) {
      if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey ||
          event.shiftKey || event.altKey) return;
      const link = event.target.closest('a[data-disclosure-close]');
      if (!link || link.closest(selector) !== details || !link.hasAttribute('href') ||
          link.hasAttribute('download') ||
          (link.getAttribute('target') && link.getAttribute('target').toLowerCase() !== '_self')) return;
      close(details);
    });
  }

  function init(root) {
    if (root.matches && root.matches(selector)) bind(root);
    root.querySelectorAll(selector).forEach(bind);
  }

  window.GourmenDisclosures = { init: init };
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { init(document); });
  } else {
    init(document);
  }
  window.addEventListener('pageshow', function (event) {
    if (!event.persisted) return;
    init(document);
    document.querySelectorAll(selector).forEach(function (details) {
      if (defaults.has(details)) restore(details);
    });
  });
})();
