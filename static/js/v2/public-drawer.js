/**
 * Oeffentliche Top-Navigation: Modal-Drawer (< 1024px) fuer Start / Hitlist.
 * Steuert aria-expanded am Hamburger-Button; schliesst bei Link-Klick und Backdrop-Klick.
 */
(function () {
  'use strict';

  var dialog = document.getElementById('public-nav-drawer');
  var btn = document.getElementById('public-nav-menu-btn');
  if (!dialog || !btn || typeof dialog.showModal !== 'function') {
    return;
  }
  var desktop = window.matchMedia('(min-width: 1024px)');

  function setExpanded(open) {
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  function openDrawer() {
    if (desktop.matches) return;
    try {
      dialog.showModal();
      setExpanded(true);
    } catch (e) {
      /* Ungueltiger Zustand oder Dialog nicht nutzbar */
      setExpanded(dialog.open);
    }
  }

  function closeDrawer() {
    setExpanded(false);
    if (!dialog.open) {
      return;
    }
    dialog.close();
    var target = btn;
    if (desktop.matches) {
      var links = Array.from(document.querySelectorAll('.public-topnav__nav--desktop .pill-tabs__tab'));
      var visible = links.filter(function (link) { return link.isConnected && link.getClientRects().length; });
      target = visible.find(function (link) { return link.classList.contains('pill-tabs__tab--active'); }) || visible[0];
    }
    try {
      if (target && target.isConnected && target.getClientRects().length) target.focus({preventScroll:true});
    } catch (e2) {
      /* Fokus optional */
    }
  }

  btn.addEventListener('click', function () {
    if (dialog.open) {
      closeDrawer();
    } else {
      openDrawer();
    }
  });

  dialog.querySelectorAll('[data-drawer-close]').forEach(function (el) {
    el.addEventListener('click', function () {
      closeDrawer();
    });
  });

  dialog.querySelectorAll('.public-drawer__link').forEach(function (a) {
    a.addEventListener('click', closeDrawer);
  });

  dialog.addEventListener('cancel', function (event) {
    event.preventDefault();
    closeDrawer();
  });

  dialog.addEventListener('close', function () {
    setExpanded(dialog.open); // A queued close must not reset an already reopened drawer.
  });

  dialog.addEventListener('click', function (e) {
    if (e.target === dialog) {
      closeDrawer();
    }
  });

  function syncViewport() {
    if (desktop.matches) closeDrawer();
  }
  if (typeof desktop.addEventListener === 'function') {
    desktop.addEventListener('change', syncViewport);
  } else if (typeof desktop.addListener === 'function') {
    desktop.addListener(syncViewport);
  }
  setExpanded(dialog.open);
  syncViewport();
})();
