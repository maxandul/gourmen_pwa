const assert = require('node:assert/strict');
const fs = require('node:fs');
const test = require('node:test');
const vm = require('node:vm');

const source = fs.readFileSync('templates/public/restaurants.html', 'utf8')
  .match(/<script>([\s\S]*?)<\/script>/)[1].replace(/\{\{[^}]+\}\}/g, '/restaurants');

function hitlist(fetch, parsedBlock) {
  const input = { value: 'Bistro' };
  const sort = { value: 'name', addEventListener() {} };
  const block = { innerHTML: 'Original', getBoundingClientRect: () => ({ top: 0 }) };
  const listeners = {};
  const section = { addEventListener: (event, callback) => { listeners[event] = callback; } };
  const form = { addEventListener() {} };
  const document = {
    querySelector: (selector) => ({
      '.landing-hitlist-filter': form,
      '.landing-restaurants--page': section,
    })[selector],
    getElementById: (id) => ({
      'hitlist-search': input,
      'hitlist-sort': sort,
      'landing-hitlist-block': block,
    })[id],
  };
  const addresses = [];
  const window = {
    location: { href: 'https://gourmen.test/restaurants', origin: 'https://gourmen.test' },
    history: { replaceState: (_state, _title, url) => addresses.push(url) },
    scrollBy() {},
  };
  class DOMParser {
    parseFromString(html) {
      return {
        querySelector() {},
        getElementById: (id) => id === 'landing-hitlist-block' ? parsedBlock(html) : undefined,
      };
    }
  }
  vm.runInNewContext(source, { document, window, fetch, URL, DOMParser });
  return {
    window, block, addresses,
    page: (href) => listeners.click({ target: { closest: () => ({ href }) }, preventDefault() {} }),
  };
}

const page = '/restaurants?q=Bistro&sort=name&page=2';
const unavailable = { ok: false, status: 503, text: async () => 'Wiederholen' };
const settle = () => new Promise(setImmediate);

test('application 503 updates the results in place and preserves the requested URL', async () => {
  const state = hitlist(async () => unavailable, (innerHTML) => ({ innerHTML }));
  state.page(page);
  await settle();
  assert.equal(state.block.innerHTML, 'Wiederholen');
  assert.deepEqual(state.addresses, [page]);
  assert.equal(state.window.location.href, 'https://gourmen.test/restaurants');
});

test('503 without the results block uses the full-page fallback', async () => {
  const state = hitlist(async () => unavailable, () => null);
  state.page(page);
  await settle();
  assert.equal(state.window.location.href, page);
  assert.deepEqual(state.addresses, []);
});

test('a late 503 cannot overwrite more recent results', async () => {
  let resolve;
  const pending = new Promise((done) => { resolve = done; });
  const state = hitlist((href) => href === page
    ? pending : Promise.resolve({ ok: true, text: async () => 'Neue Treffer' }),
  (innerHTML) => ({ innerHTML }));
  state.page(page);
  const next = '/restaurants?q=New&page=1';
  state.page(next);
  await settle();
  resolve(unavailable);
  await settle();
  assert.equal(state.block.innerHTML, 'Neue Treffer');
  assert.deepEqual(state.addresses, [next]);
});
