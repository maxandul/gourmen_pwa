const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(process.env.DOCS_PICKER_TEST_SOURCE || 'static/js/v2/docs-folder-picker.js', 'utf8');

function harness({ native = true } = {}) {
  let focus;
  class Element {
    constructor(tag = 'div') { this.tagName = tag; this.children = []; this.attrs = {}; this.events = {}; this.hidden = false; this.disabled = false; this.text = ''; }
    setAttribute(k, v) { this.attrs[k] = String(v); if (k === 'open') this.open = true; }
    getAttribute(k) { return this.attrs[k] ?? null; }
    removeAttribute(k) { delete this.attrs[k]; if (k === 'open') this.open = false; }
    get classList() { return { toggle: (k, on) => { const set = new Set((this.className || '').split(' ').filter(Boolean)); if (on) set.add(k); else set.delete(k); this.className = [...set].join(' '); } }; }
    appendChild(el) { el.parent = this; this.children.push(el); return el; }
    replaceChildren(...items) { for (const child of this.children) child.parent = null; this.children = []; this.text = ''; items.forEach(el => this.appendChild(el)); }
    set textContent(value) { this.replaceChildren(); this.text = String(value); }
    get textContent() { return this.text + this.children.map(child => child.textContent).join(''); }
    get isConnected() { return this === doc || Boolean(this.parent && this.parent.isConnected); }
    matches(selector) { return selector.startsWith('.') ? (this.className || '').split(' ').includes(selector.slice(1)) : selector.startsWith('#') ? this.id === selector.slice(1) : selector.startsWith('[') ? Object.hasOwn(this.attrs, selector.slice(1, -1)) : this.tagName === selector; }
    querySelectorAll(selector) { return this.children.flatMap(el => [...(el.matches(selector) ? [el] : []), ...el.querySelectorAll(selector)]); }
    querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
    addEventListener(k, fn) { (this.events[k] ||= []).push(fn); }
    fire(k) { for (const fn of this.events[k] || []) fn({ stopPropagation() {}, preventDefault() {} }); }
    click() { if (!this.disabled) this.fire('click'); }
    focus() { focus = this; }
  }
  const doc = new Element('document');
  doc.createElement = tag => new Element(tag);
  doc.getElementById = id => doc.querySelector('#' + id);
  function node(parent, attr, tag = 'div') { const el = new Element(tag); if (attr) el.setAttribute(attr, ''); return parent.appendChild(el); }
  const dlg = node(doc); dlg.id = 'docs-folder-picker-dialog'; dlg.open = false;
  if (native) { dlg.showModal = () => { dlg.open = true; close.focus(); }; dlg.close = () => { dlg.open = false; }; }
  const close = node(dlg, 'data-docs-folder-picker-close', 'button');
  const tree = node(dlg, 'data-docs-folder-picker-tree');
  const status = node(dlg, 'data-docs-folder-picker-status', 'p');
  const retry = node(dlg, 'data-docs-folder-picker-retry', 'button'); retry.hidden = true;
  const apply = node(dlg, 'data-docs-folder-picker-apply', 'button'); apply.disabled = true;
  const inputA = node(doc, null, 'input'); inputA.id = 'input-a'; inputA.value = 'original-a';
  const inputB = node(doc, null, 'input'); inputB.id = 'input-b'; inputB.value = 'original-b';
  const labelA = node(doc); labelA.id = 'label-a'; labelA.textContent = 'Original';
  const openA = node(doc, 'data-docs-folder-picker-open', 'button'); openA.setAttribute('data-target-input', '#input-a'); openA.setAttribute('data-target-label', '#label-a');
  const openB = node(doc, 'data-docs-folder-picker-open', 'button'); openB.setAttribute('data-target-input', '#input-b');
  const requests = [];
  function fetch(url, options) { return new Promise((resolve, reject) => { requests.push({ url, options, reject, respond(data, ok = true, jsonError = false) { resolve({ ok, json: () => jsonError ? Promise.reject(new Error('Invalid JSON')) : Promise.resolve(data) }); } }); }); }
  vm.runInNewContext(source, { document: doc, fetch, AbortController });
  return { doc, dlg, tree, status, retry, apply, close, openA, openB, inputA, inputB, labelA, requests, get focus() { return focus; } };
}
const flush = () => new Promise(resolve => setImmediate(resolve));
const folder = (id, can_select = true, name = id) => ({ id, name, can_select });
const rows = state => state.tree.querySelectorAll('[data-folder-id]');
const choose = row => row.querySelector('.docs-folder-picker__choose');
const toggle = row => row.querySelector('.docs-folder-picker__toggle');
async function root(state, data = folder('root')) { state.openA.click(); state.requests.at(-1).respond(data); await flush(); }
async function children(state, row, data) { toggle(row).click(); state.requests.at(-1).respond({ folders: data }); await flush(); }

test('opens immediately, exposes loading, sends same-origin JSON and disables apply', async () => {
  const s = harness(); s.openA.click();
  assert.equal(s.dlg.open, true); assert.equal(s.apply.disabled, true);
  assert.equal(s.tree.getAttribute('aria-busy'), 'true'); assert.match(s.status.textContent, /geladen/);
  assert.equal(s.requests[0].url, '/docs/api/root');
  assert.equal(s.requests[0].options.credentials, 'same-origin');
  assert.equal(s.requests[0].options.headers.Accept, 'application/json');
  s.requests[0].respond(folder('root')); await flush();
  assert.equal(s.tree.getAttribute('aria-busy'), 'false'); assert.equal(rows(s).length, 1);
});

for (const kind of ['http', 'network', 'json', 'invalid']) {
  test('root failure is visible and retry succeeds: ' + kind, async () => {
    const s = harness(); s.openA.click(); const req = s.requests[0];
    if (kind === 'network') req.reject(new Error(kind));
    else if (kind === 'json') req.respond(null, true, true);
    else req.respond(kind === 'invalid' ? {} : {}, kind !== 'http');
    await flush();
    assert.equal(s.dlg.open, true); assert.match(s.status.textContent, /nicht geladen/); assert.equal(s.retry.hidden, false);
    assert.equal(s.apply.disabled, true); assert.equal(s.tree.getAttribute('aria-busy'), 'false');
    s.retry.click(); assert.equal(s.retry.hidden, true); assert.equal(s.focus, s.close);
    s.requests[1].respond(folder('root')); await flush(); assert.equal(rows(s).length, 1);
  });
}

test('nested children precede both neighbours; controls and cached expanded states agree', async () => {
  const s = harness(); await root(s); const r = rows(s)[0];
  await children(s, r, [folder('A'), folder('B')]);
  const a = rows(s)[1]; await children(s, a, [folder('A1'), folder('A2')]);
  await children(s, rows(s)[2], [folder('deep')]);
  assert.deepEqual(rows(s).map(row => row.getAttribute('data-folder-id')), ['root', 'A', 'A1', 'deep', 'A2', 'B']);
  const t = toggle(a), group = a.parent.children[a.parent.children.indexOf(a) + 1];
  assert.equal(t.getAttribute('aria-controls'), group.id); assert.equal(t.getAttribute('aria-expanded'), 'true');
  const n = s.requests.length; t.click(); assert.equal(group.hidden, true); assert.equal(t.getAttribute('aria-expanded'), 'false');
  t.click(); assert.equal(group.hidden, false); assert.equal(s.requests.length, n);
});

test('single selection is semantic, safe text and changes only the selected target on apply', async () => {
  const s = harness(); await root(s); const r = rows(s)[0];
  await children(s, r, [folder('a"[]', true, '<script>unsafe</script>'), folder('B')]);
  choose(rows(s)[1]).click(); assert.equal(choose(rows(s)[1]).getAttribute('aria-pressed'), 'true');
  choose(rows(s)[2]).click(); assert.equal(choose(rows(s)[1]).getAttribute('aria-pressed'), 'false');
  assert.equal(choose(rows(s)[2]).getAttribute('aria-pressed'), 'true');
  choose(rows(s)[1]).click(); assert.equal(s.inputA.value, 'original-a'); s.apply.click();
  assert.equal(s.inputA.value, 'a"[]'); assert.equal(s.labelA.textContent, '<script>unsafe</script>');
  assert.equal(s.inputB.value, 'original-b'); assert.equal(s.dlg.open, false); assert.equal(s.focus, s.openA);
});

test('read-only folder still browses but cannot be selected', async () => {
  const s = harness(); await root(s, folder('root', false)); const r = rows(s)[0];
  assert.equal(choose(r).disabled, true); choose(r).click(); assert.equal(s.apply.disabled, true);
  await children(s, r, [folder('allowed')]); choose(rows(s)[1]).click(); assert.equal(s.apply.disabled, false);
});

test('child failures have retry, empty response is explicit and keeps selection', async () => {
  const s = harness(); await root(s); const r = rows(s)[0]; choose(r).click(); toggle(r).click();
  s.requests.at(-1).respond({}, false); await flush();
  const group = s.tree.children[1]; assert.match(group.textContent, /nicht geladen/);
  assert.equal(group.getAttribute('aria-busy'), 'false');
  // Locate the native retry without relying on a tree keyboard model.
  group.children.find(child => child.tagName === 'button').click();
  assert.equal(s.focus, toggle(r)); s.requests.at(-1).respond({ folders: [] }); await flush();
  assert.match(group.textContent, /Keine Unterordner/); assert.equal(s.apply.disabled, false);
});

test('collapsed pending branch rejects stale completion and loads a fresh attempt', async () => {
  const s = harness(); await root(s); const r = rows(s)[0]; toggle(r).click(); const old = s.requests.at(-1);
  toggle(r).click(); toggle(r).click(); const fresh = s.requests.at(-1);
  fresh.respond({ folders: [folder('fresh')] }); await flush(); old.respond({ folders: [folder('stale')] }); await flush();
  assert.deepEqual(rows(s).map(row => row.getAttribute('data-folder-id')), ['root', 'fresh']);
});

for (const lateError of [false, true]) {
  test('overlapping opens retain newest target despite stale ' + (lateError ? 'error' : 'success'), async () => {
    const s = harness(); s.openA.click(); const old = s.requests[0]; s.openB.click();
    assert.equal(old.options.signal.aborted, true); s.requests[1].respond(folder('new')); await flush();
    if (lateError) old.reject(new Error('late')); else old.respond(folder('old'));
    await flush(); assert.deepEqual(rows(s).map(row => row.getAttribute('data-folder-id')), ['new']);
    assert.equal(s.retry.hidden, true); choose(rows(s)[0]).click(); s.apply.click();
    assert.equal(s.inputA.value, 'original-a'); assert.equal(s.inputB.value, 'new'); assert.equal(s.focus, s.openB);
  });
}

for (const native of [true, false]) {
  test('cancel/close prevents reopening or writing, including fallback: ' + native, async () => {
    const s = harness({ native }); s.openA.click(); const old = s.requests[0]; s.close.click();
    old.respond(folder('late')); await flush(); assert.equal(s.dlg.open, false); assert.equal(rows(s).length, 0);
    assert.equal(s.inputA.value, 'original-a'); assert.equal(s.focus, s.openA);
    await root(s); choose(rows(s)[0]).click(); s.dlg.fire('cancel'); s.dlg.open = false; s.dlg.fire('close');
    assert.equal(s.inputA.value, 'original-a'); assert.equal(s.focus, s.openA);
  });
}

test('old child success and queued close cannot corrupt a new opening', async () => {
  const s = harness(); await root(s); toggle(rows(s)[0]).click(); const old = s.requests.at(-1);
  s.close.click(); s.openB.click(); s.dlg.fire('close'); s.requests.at(-1).respond(folder('new')); await flush();
  old.respond({ folders: [folder('stale-child')] }); await flush();
  assert.deepEqual(rows(s).map(row => row.getAttribute('data-folder-id')), ['new']);
  assert.equal(s.dlg.open, true); assert.equal(s.apply.disabled, true);
});

for (const data of [{}, { folders: [{}] }, { folders: null }]) {
  test('malformed child payload is retryable rather than treated as empty: ' + JSON.stringify(data), async () => {
    const s = harness(); await root(s); const r = rows(s)[0]; toggle(r).click();
    s.requests.at(-1).respond(data); await flush();
    const group = s.tree.children[1]; assert.match(group.textContent, /nicht geladen/);
    assert.ok(group.querySelector('button')); assert.equal(s.apply.disabled, true);
  });
}

test('reopening clears old selection and ignores a late child rejection', async () => {
  const s = harness(); await root(s); choose(rows(s)[0]).click(); toggle(rows(s)[0]).click();
  const old = s.requests.at(-1); s.openB.click(); s.requests.at(-1).respond(folder('new')); await flush();
  old.reject(new Error('late child failure')); await flush();
  assert.equal(s.apply.disabled, true); assert.equal(choose(rows(s)[0]).getAttribute('aria-pressed'), 'false');
  assert.doesNotMatch(s.tree.textContent, /nicht geladen/); assert.equal(s.inputA.value, 'original-a');
});
