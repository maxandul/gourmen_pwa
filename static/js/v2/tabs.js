/**
 * Tabs Controller (UX-1b-1)
 *
 * Zwei Arten von `.tabs`:
 * 1. Tab-Widget: gleich viele `.tabs__tab` wie `.tabs__panel`, Inhalte liegen
 *    alle auf der Seite. Umschalten ohne Neuladen, URL-Parameter `tab` per
 *    History. Vollstaendiges W3C-Tab-Muster: aria-controls/-labelledby,
 *    Roving-Tabindex, Pfeiltasten/Pos1/Ende verschieben den Fokus, Enter/
 *    Leertaste waehlen (manuelle Aktivierung, weil einzelne Tabs bewusst neu
 *    laden: `data-force-navigation`). Browser-Zurueck/Vorwaerts stellt den
 *    passenden Tab wieder her, auch den Standard ohne `tab` (A-003, A-004).
 *    Elemente mit `data-tab-sync` (Links: href, Formularfelder: value) fuehren
 *    den aktiven Tab mit (A-015).
 * 2. Seitennavigation: jeder Tab laedt eine eigene Seite (alle
 *    `data-force-navigation` oder Tabs/Panels passen nicht zusammen). Dann sind
 *    Tab-Rollen falsch; der Controller entfernt sie und markiert den aktiven
 *    Link mit `aria-current="page"` (A-004).
 *
 * Unabhaengig davon: Fades links/rechts, wenn die Tab-Leiste ueberlaeuft.
 */
(function () {
  const containers = Array.from(document.querySelectorAll('.tabs'));
  if (!containers.length) return;

  const THRESHOLD = 2; // kleine Toleranz für Rundung
  let uid = 0;

  // Nur die Tab-Leiste seitlich verschieben, nie die Seite (UX-1b-3: bis 4 Tabs
  // passen auf dem Handy ohne Scrollen; scrollIntoView verschob sonst die Seite).
  const scrollActiveTabIntoView = (nav) => {
    const active = nav.querySelector('.tabs__tab--active');
    if (!active || nav.scrollWidth <= nav.clientWidth) return;
    const navBox = nav.getBoundingClientRect();
    const tabBox = active.getBoundingClientRect();
    nav.scrollLeft += (tabBox.left + tabBox.width / 2) - (navBox.left + navBox.width / 2);
  };

  const updateFades = (container, nav) => {
    const maxScroll = nav.scrollWidth - nav.clientWidth;
    if (maxScroll <= 0) {
      container.classList.remove('tabs--fade-left', 'tabs--fade-right');
      return;
    }

    const atStart = nav.scrollLeft <= THRESHOLD;
    const atEnd = nav.scrollLeft >= (maxScroll - THRESHOLD);

    container.classList.toggle('tabs--fade-left', !atStart);
    container.classList.toggle('tabs--fade-right', !atEnd);
  };

  const sameQueryWithoutTab = (a, b) => {
    const paramsA = new URLSearchParams(a.search);
    const paramsB = new URLSearchParams(b.search);
    paramsA.delete('tab');
    paramsB.delete('tab');
    return paramsA.toString() === paramsB.toString();
  };

  const tabValueOf = (tab) => new URL(tab.href, window.location.href).searchParams.get('tab');

  /** Links und Formularfelder mit data-tab-sync auf den aktiven Tab setzen. */
  const syncDependents = (value) => {
    if (!value) return;
    document.querySelectorAll('[data-tab-sync]').forEach((el) => {
      if (el.tagName === 'A' && el.hasAttribute('href')) {
        const url = new URL(el.getAttribute('href'), window.location.href);
        url.searchParams.set('tab', value);
        el.setAttribute('href', url.pathname + url.search + url.hash);
      } else if ('value' in el) {
        el.value = value;
      }
    });
  };

  /** Tab-Leiste, die nur Seiten verlinkt: Rollen entfernen, aria-current setzen. */
  const setupPageNavigation = (nav, tabs, panels) => {
    nav.removeAttribute('role');
    tabs.forEach((tab) => {
      tab.removeAttribute('role');
      tab.removeAttribute('aria-selected');
      if (tab.classList.contains('tabs__tab--active')) {
        tab.setAttribute('aria-current', 'page');
      } else {
        tab.removeAttribute('aria-current');
      }
    });
    panels.forEach((panel) => panel.removeAttribute('role'));
  };

  const setupWidget = (container, nav, tabs, panels) => {
    const base = container.id || `gourmen-tabs-${++uid}`;

    tabs.forEach((tab, idx) => {
      const panel = panels[idx];
      if (!tab.id) tab.id = `${base}-tab-${idx}`;
      if (!panel.id) panel.id = `${base}-panel-${idx}`;
      tab.setAttribute('role', 'tab');
      tab.setAttribute('aria-controls', panel.id);
      panel.setAttribute('role', 'tabpanel');
      panel.setAttribute('aria-labelledby', tab.id);
    });
    nav.setAttribute('role', 'tablist');

    const activeIndex = () => tabs.findIndex((t) => t.classList.contains('tabs__tab--active'));

    const activate = (nextIndex) => {
      tabs.forEach((tab, idx) => {
        const isActive = idx === nextIndex;
        tab.classList.toggle('tabs__tab--active', isActive);
        tab.setAttribute('aria-selected', isActive ? 'true' : 'false');
        tab.setAttribute('tabindex', isActive ? '0' : '-1');
      });
      panels.forEach((panel, idx) => {
        panel.classList.toggle('tabs__panel--active', idx === nextIndex);
      });
      syncDependents(tabValueOf(tabs[nextIndex]));
    };

    // Ausgangszustand: was der Server aktiv gerendert hat, sonst der erste Tab.
    const initialIndex = Math.max(0, activeIndex());
    activate(initialIndex);

    const indexForUrl = (url) => {
      const value = url.searchParams.get('tab');
      if (!value) return initialIndex;
      const match = tabs.findIndex((tab) => tabValueOf(tab) === value);
      return match >= 0 ? match : initialIndex;
    };

    tabs.forEach((tab, idx) => {
      tab.addEventListener('click', (event) => {
        if (
          event.defaultPrevented ||
          event.button !== 0 ||
          event.metaKey ||
          event.ctrlKey ||
          event.shiftKey ||
          event.altKey
        ) {
          return;
        }

        // Einzelne Tabs brauchen bewusst einen Full-Page-Navigate
        // (z. B. Re-Auth/Server-Checks vor Tab-Inhalt).
        if (tab.dataset.forceNavigation === 'true') {
          return;
        }

        const targetUrl = new URL(tab.href, window.location.href);
        const currentUrl = new URL(window.location.href);

        // Nur dann clientseitig umschalten, wenn wir auf derselben Seite bleiben
        // und sich ausschliesslich der tab-Parameter aendert.
        if (
          targetUrl.pathname !== currentUrl.pathname ||
          !sameQueryWithoutTab(currentUrl, targetUrl)
        ) {
          return;
        }

        event.preventDefault();
        if (activeIndex() !== idx) {
          activate(idx);
          window.history.pushState({}, '', targetUrl.toString());
        }
      });

      tab.addEventListener('keydown', (event) => {
        let next = null;
        switch (event.key) {
          case 'ArrowRight':
            next = (idx + 1) % tabs.length;
            break;
          case 'ArrowLeft':
            next = (idx - 1 + tabs.length) % tabs.length;
            break;
          case 'Home':
            next = 0;
            break;
          case 'End':
            next = tabs.length - 1;
            break;
          case ' ':
            // Leertaste waehlt wie Enter (Links reagieren nativ nur auf Enter).
            event.preventDefault();
            tab.click();
            return;
          default:
            return;
        }
        event.preventDefault();
        tabs[next].focus();
        tabs[next].scrollIntoView({ block: 'nearest', inline: 'nearest' });
      });
    });

    window.addEventListener('popstate', () => {
      const index = indexForUrl(new URL(window.location.href));
      if (index !== activeIndex()) activate(index);
    });
  };

  containers.forEach((container) => {
    const nav = container.querySelector('.tabs__nav');
    if (!nav) return;

    const tabs = Array.from(nav.querySelectorAll('.tabs__tab[href]'));
    const panels = Array.from(container.querySelectorAll('.tabs__panel'));
    const allForce = tabs.length > 0 && tabs.every((t) => t.dataset.forceNavigation === 'true');

    if (tabs.length && panels.length === tabs.length && !allForce) {
      setupWidget(container, nav, tabs, panels);
    } else if (tabs.length) {
      setupPageNavigation(nav, tabs, panels);
    }

    const handler = () => updateFades(container, nav);
    handler();
    requestAnimationFrame(() => scrollActiveTabIntoView(nav));

    nav.addEventListener('scroll', handler, { passive: true });
    window.addEventListener('resize', handler, { passive: true });
  });
})();
