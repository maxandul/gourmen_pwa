const { test } = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const source = fs.readFileSync('static/js/v2/events-monatsessen-stats.js', 'utf8');

function table(rows) {
  const callbacks = {};
  function node() {
    return { textContent: '', hidden: false, children: [], attrs: {}, events: {},
      classList: { toggle() {} },
      setAttribute(key, value) { this.attrs[key] = value; },
      getAttribute(key) { return this.attrs[key]; },
      addEventListener(key, fn) { this.events[key] = fn; },
      replaceChildren() { this.children = []; },
      appendChild(child) { this.children.push(...(child.fragment ? child.children : [child])); },
      get innerHTML() { return this.html ?? this.textContent.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;'); },
      set innerHTML(value) { this.html = value; }
    };
  }
  const button = node(); button.attrs['data-sort-key'] = 'drinks_avg';
  const block = node(); block.querySelectorAll = () => [button];
  const tbody = node();
  const nodes = {
    'events-monatsessen-charts-data': { textContent: JSON.stringify({restaurantRatings: rows}) },
    'events-stats-restaurant-ratings-block': block,
    'events-stats-restaurant-ratings-tbody': tbody,
    'events-stats-restaurant-ratings-wrap': node(),
    'events-stats-restaurant-ratings-empty': node(),
  };
  const document = {
    getElementById: id => nodes[id] || null,
    addEventListener: (key, fn) => { callbacks[key] = fn; },
    querySelectorAll: () => [],
    documentElement: { addEventListener() {} },
    createElement: () => node(),
    createDocumentFragment: () => Object.assign(node(), { fragment: true }),
  };
  vm.runInNewContext(source, { document, window: { Chart: function(){} }, console });
  callbacks.DOMContentLoaded();
  return { tbody, click: () => button.events.click() };
}

const rows = [
  { restaurant: '<Unrated>', overall_avg: 5, food_avg: 5, drinks_avg: null, service_avg: null, count: 1, category_counts: { food: 1, drinks: 0, service: 0 } },
  { restaurant: 'Low', overall_avg: 2, food_avg: 2, drinks_avg: 1, service_avg: 3, count: 1 },
  { restaurant: 'High', overall_avg: 4, food_avg: 4, drinks_avg: 5, service_avg: 3, count: 1 },
];

test('original statistics module renders missing categories without zero stars or markup injection', () => {
  const { tbody } = table(rows);
  const html = tbody.children.map(row => row.innerHTML).join('');
  assert.match(html, /Nicht bewertet/);
  assert.match(html, /0 Angaben/);
  assert.match(html, /1 Angabe/);
  assert.doesNotMatch(html, /0\.00|NaN|null|<Unrated>/);
  assert.match(html, /&lt;Unrated&gt;/);
});

test('unrated category sorts last in both directions using real sort handlers', () => {
  const ui = table(rows);
  ui.click();
  assert.match(ui.tbody.children[0].innerHTML, /High/);
  assert.match(ui.tbody.children[2].innerHTML, /&lt;Unrated&gt;/);
  ui.click();
  assert.match(ui.tbody.children[0].innerHTML, /Low/);
  assert.match(ui.tbody.children[2].innerHTML, /&lt;Unrated&gt;/);
});
