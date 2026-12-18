/**
 * Horizontaler Scroll-Hinweis (rechter Edge-Fade) fuer breite data-table-Huellen.
 * Markup: .data-table-scroll-outer > .data-table-scroll-inner (table-responsive.data-table-wrap)
 */
(function () {
  'use strict';

  /** @type {Map<Element, () => void>} */
  const registry = new Map();

  function teardownIn(root) {
    root.querySelectorAll('.data-table-scroll-outer').forEach((outer) => {
      const fn = registry.get(outer);
      if (fn) {
        fn();
        registry.delete(outer);
      }
    });
  }

  function bindPair(inner, outer) {
    const slack = 2;
    function updateFade() {
      const hasOverflow = inner.scrollWidth > inner.clientWidth + slack;
      const atEnd = inner.scrollLeft + inner.clientWidth >= inner.scrollWidth - slack;
      outer.classList.toggle(
        'data-table-scroll-outer--fade-right',
        hasOverflow && !atEnd,
      );
    }

    inner.addEventListener('scroll', updateFade, { passive: true });
    window.addEventListener('resize', updateFade, { passive: true });
    let ro = null;
    if (typeof ResizeObserver !== 'undefined') {
      ro = new ResizeObserver(updateFade);
      ro.observe(inner);
    }

    updateFade();

    return function cleanup() {
      inner.removeEventListener('scroll', updateFade);
      window.removeEventListener('resize', updateFade);
      if (ro) ro.disconnect();
      outer.classList.remove('data-table-scroll-outer--fade-right');
    };
  }

  function initIn(root) {
    teardownIn(root);
    root.querySelectorAll('.data-table-scroll-inner').forEach((inner) => {
      const outer = inner.closest('.data-table-scroll-outer');
      if (!outer) return;
      registry.set(outer, bindPair(inner, outer));
    });
  }

  function bindApis(fn) {
    return function (root) {
      fn(root || document);
    };
  }

  window.gourmenTeardownRestaurantsTableScroll = teardownIn;
  window.gourmenInitRestaurantsTableScroll = bindApis(initIn);
  window.gourmenTeardownDataTableScroll = teardownIn;
  window.gourmenInitDataTableScroll = bindApis(initIn);

  function boot() {
    initIn(document);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
