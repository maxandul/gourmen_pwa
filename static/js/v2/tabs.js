/** Shared tab/history controller. Only explicitly paired, already rendered panels switch locally. */
(function () {
  const containers = Array.from(document.querySelectorAll('.tabs'));
  const THRESHOLD = 2;
  const sameContext = (a, b) => {
    const query = (url) => {
      const params = new URLSearchParams(url.search);
      params.delete('tab');
      params.sort();
      return params.toString();
    };
    return a.origin === b.origin && a.pathname === b.pathname && query(a) === query(b);
  };

  let idSequence = 0;
  const identify = (node, kind) => {
    if (node.id && document.getElementById(node.id) === node) return node.id;
    let id;
    do { id = `gourmen-${kind}-${++idSequence}`; } while (document.getElementById(id));
    node.id = id;
    return id;
  };
  const available = ({tab}) => !tab.disabled && !tab.hidden && tab.getAttribute('aria-disabled') !== 'true';
  const keyboard = (pairs, nav, activeClass) => {
    const selected = () => pairs.find(({tab}) => tab.classList.contains(activeClass));
    const rove = (pair) => pairs.forEach((p) => p.tab.setAttribute('tabindex', p === pair && available(p) ? '0' : '-1'));
    nav.setAttribute('role','tablist');
    if (!nav.getAttribute('aria-label') && !nav.getAttribute('aria-labelledby')) nav.setAttribute('aria-label','Ansichten');
    pairs.forEach((pair) => {
      const {tab,panel} = pair;
      tab.setAttribute('role','tab');
      tab.setAttribute('aria-controls',identify(panel,'panel'));
      panel.setAttribute('role','tabpanel');
      panel.setAttribute('aria-labelledby',identify(tab,'tab'));
      panel.setAttribute('tabindex','0');
      tab.addEventListener('keydown',(event) => {
        if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
        if (!available(pair)) {
          if (['Enter',' ','Spacebar'].includes(event.key)) event.preventDefault();
          return;
        }
        const enabled = pairs.filter(available);
        const index = enabled.indexOf(pair);
        const vertical = nav.getAttribute('aria-orientation') === 'vertical';
        let next;
        if (event.key === (vertical ? 'ArrowDown' : 'ArrowRight')) next = enabled[(index+1)%enabled.length];
        else if (event.key === (vertical ? 'ArrowUp' : 'ArrowLeft')) next = enabled[(index-1+enabled.length)%enabled.length];
        else if (event.key === 'Home') next = enabled[0];
        else if (event.key === 'End') next = enabled.at(-1);
        else if (event.key === 'Enter' || event.key === ' ' || event.key === 'Spacebar') {
          event.preventDefault();
          if (!event.repeat) tab.click(); // Same local/history or native/server path as an ordinary click, once only.
          return;
        } else return;
        event.preventDefault();
        rove(next);
        next.tab.focus({preventScroll:true});
        next.tab.scrollIntoView({block:'nearest',inline:'nearest',behavior:'auto'});
      });
    });
    nav.addEventListener('focusout',(event) => {
      if (!nav.contains(event.relatedTarget)) rove(selected() || pairs.find(available));
    });
    rove(selected() || pairs.find(available));
    return rove;
  };

  containers.forEach((container) => {
    const nav = container.querySelector('.tabs__nav');
    if (!nav) return;
    const tabs = Array.from(nav.querySelectorAll('.tabs__tab[href]'));
    const panels = Array.from(container.querySelectorAll('.tabs__panel'))
      .filter((panel) => panel.closest('.tabs') === container);
    const pairs = tabs.map((tab) => ({ tab, panel: panels.find((p) => p.dataset.tab === tab.dataset.tab) }));
    const keys = pairs.map(({tab}) => tab.dataset.tab);
    const valid = pairs.length && pairs.every(({tab,panel}) => tab.dataset.tab && panel) &&
      new Set(keys).size === keys.length && new Set(panels.map((p) => p.dataset.tab)).size === panels.length;
    const pageNavigation = container.dataset.tabsMode === 'navigation' || pairs.every(({tab}) => tab.dataset.forceNavigation === 'true');
    let rove = () => {};
    const renderedUrl = new URL(window.location.href);
    const update = () => {
      const max = nav.scrollWidth - nav.clientWidth;
      container.classList.toggle('tabs--fade-left', max > 0 && nav.scrollLeft > THRESHOLD);
      container.classList.toggle('tabs--fade-right', max > 0 && nav.scrollLeft < max - THRESHOLD);
    };
    const scrollActive = () => {
      const active = nav.querySelector('.tabs__tab--active');
      if (active) active.scrollIntoView({block:'nearest',inline:'center',behavior:'auto'});
    };
    const syncContext = (key) => {
      if (pageNavigation || !container.id || document.getElementById(container.id) !== container) return;
      document.querySelectorAll('[data-tab-context-for]').forEach((node) => {
        if (node.dataset.tabContextFor !== container.id) return;
        if (node.tagName === 'INPUT' && node.type === 'hidden' && node.name === 'tab' &&
            node.form && node.form.method.toLowerCase() === 'get') {
          node.value = key;
        } else if (node.tagName === 'A' && node.getAttribute('href')) {
          try {
            const target = new URL(node.getAttribute('href'), renderedUrl);
            if (!['http:','https:'].includes(target.protocol) || target.origin !== renderedUrl.origin) return;
            target.searchParams.set('tab',key);
            node.setAttribute('href',target.pathname + target.search + target.hash);
          } catch (_) { /* An invalid dependent link must not prevent tab activation. */ }
        }
      });
    };
    const activate = (pair) => {
      pairs.forEach(({tab}) => {
        const active = tab === pair.tab;
        tab.classList.toggle('tabs__tab--active', active);
        if (pageNavigation) {
          tab.removeAttribute('aria-selected');
          if (active) tab.setAttribute('aria-current','page'); else tab.removeAttribute('aria-current');
        } else tab.setAttribute('aria-selected', active ? 'true' : 'false');
      });
      panels.forEach((panel) => {
        panel.classList.toggle('tabs__panel--active', panel === pair.panel);
        panel.hidden = panel !== pair.panel;
      });
      syncContext(pair.tab.dataset.tab);
      rove(pair);
      update();
    };
    const force = (pair) => pair.tab.dataset.forceNavigation === 'true';
    const fallback = () => pairs.find(({tab}) => tab.dataset.tab === container.dataset.defaultTab);
    const resolve = (url) => {
      const key = url.searchParams.get('tab');
      const pair = pairs.find(({tab}) => tab.dataset.tab === key);
      if (pair) return pair;
      // An old server-only panel may intentionally have no tab link. Never remap it by index.
      if (key && panels.some((p) => p.dataset.tab === key)) return null;
      return fallback();
    };

    if (valid && fallback()) {
      const initial = pairs.find(({tab,panel}) => tab.classList.contains('tabs__tab--active') &&
        panel.classList.contains('tabs__panel--active'));
      const orphanActive = panels.some((p) => p.classList.contains('tabs__panel--active') &&
        !pairs.some(({panel}) => panel === p));
      // Preserve the server-selected error form even when its request URL differs from the tab links.
      if (!orphanActive) activate(initial || fallback());
      if (!orphanActive && !pageNavigation) rove = keyboard(pairs,nav,'tabs__tab--active');
      const local = !pageNavigation && !orphanActive && pairs.some((pair) => !force(pair));
      if (local) {
        pairs.forEach((pair) => {
          pair.tab.addEventListener('click', (event) => {
            if (!available(pair)) { event.preventDefault(); return; }
            if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey ||
                event.shiftKey || event.altKey || force(pair) || pair.tab.hasAttribute('download') ||
                (pair.tab.getAttribute('target') && pair.tab.getAttribute('target') !== '_self')) return;
            const target = new URL(pair.tab.href, window.location.href);
            const current = new URL(window.location.href);
            if (!sameContext(target,current) || !sameContext(current,renderedUrl)) return;
            if (resolve(target) !== pair) return;
            if (pair.tab.classList.contains('tabs__tab--active') && resolve(current) === pair) {
              event.preventDefault(); return;
            }
            try {
              if (target.href !== current.href) window.history.pushState(window.history.state, '', target.href);
              activate(pair);
              event.preventDefault();
              scrollActive();
            } catch (_) { /* Native navigation remains the fallback if history cannot be written. */ }
          });
        });
        window.addEventListener('popstate', () => {
          const current = new URL(window.location.href);
          if (!sameContext(current,renderedUrl)) { window.location.reload(); return; }
          const pair = resolve(current);
          if (!pair || force(pair)) { window.location.reload(); return; }
          activate(pair); // No pushState, focus transfer or document scrolling during history restoration.
        });
      }
    }
    update();
    requestAnimationFrame(scrollActive);
    nav.addEventListener('scroll', update, {passive:true});
    window.addEventListener('resize', update, {passive:true});
  });
  // Hamburg is a local button widget: identical semantics/keys, deliberately no URL/history.
  document.querySelectorAll('.hamburg-tabs').forEach((container) => {
    const nav = container.querySelector('.hamburg-tabs__nav');
    if (!nav) return;
    const tabs = Array.from(nav.querySelectorAll('.hamburg-tabs__tab'));
    const panels = Array.from(container.querySelectorAll('.hamburg-tabs__panel'));
    const pairs = tabs.map((tab) => ({tab,panel:panels.find((p) => p.id === tab.getAttribute('aria-controls'))}));
    if (!pairs.length || pairs.some((p) => !p.panel) || new Set(pairs.map((p) => p.panel)).size !== pairs.length) return;
    let rove = () => {};
    const activate = (pair) => {
      pairs.forEach((p) => {
        const active = p === pair;
        p.tab.classList.toggle('hamburg-tabs__tab--active',active);
        p.tab.setAttribute('aria-selected',active ? 'true' : 'false');
        p.panel.classList.toggle('hamburg-tabs__panel--active',active);
        p.panel.hidden = !active;
      });
      rove(pair);
    };
    activate(pairs.find(({tab}) => tab.classList.contains('hamburg-tabs__tab--active')) || pairs[0]);
    rove = keyboard(pairs,nav,'hamburg-tabs__tab--active');
    pairs.forEach((pair) => pair.tab.addEventListener('click',() => { if (available(pair)) activate(pair); }));
  });
})();
