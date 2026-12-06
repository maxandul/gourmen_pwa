const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('static/js/v2/docs-quick-actions.js', 'utf8');

function run(native = true) {
  const nodes = {}, closers = []; let click;
  for (const action of ['rename', 'move', 'archive', 'restore']) {
    const filename = { textContent: '' };
    Object.defineProperty(filename, 'innerHTML', { set() { throw new Error('Names must be text'); } });
    const dialog = { open: false, filename, querySelector() { return filename; }, setAttribute() { this.open = true; }, removeAttribute() { this.open = false; } };
    if (native) { dialog.showModal = () => { dialog.open = true; }; dialog.close = () => { dialog.open = false; }; }
    const closer = { closest() { return dialog; }, addEventListener(k, fn) { this[k] = fn; } };
    closers.push(closer); nodes['drive-quick-' + action + '-dialog'] = dialog;
    nodes['drive-quick-' + action + '-form'] = { action: '' };
  }
  for (const id of ['rename-title-input', 'move-parent-id', 'restore-target-id']) nodes['drive-quick-' + id] = { value: 'stale' };
  for (const id of ['move-folder-label', 'restore-folder-label']) nodes['drive-quick-' + id] = { textContent: 'Old folder' };
  const document = { querySelectorAll() { return closers; }, getElementById(id) { return nodes[id]; }, addEventListener(k, fn) { click = fn; } };
  vm.runInNewContext(source, { document });
  function activate(action, id, name) {
    const trigger = { getAttribute(k) { return { 'data-doc-id': id, 'data-filename': name }[k] ?? null; } };
    click({ target: { closest(selector) { return selector === '[data-drive-quick-' + action + ']' ? trigger : null; } } });
  }
  return { nodes, closers, activate };
}

for (const native of [true, false]) for (const action of ['rename', 'move', 'archive', 'restore']) {
  test(action + ' has current full filename and safe action, native=' + native, () => {
    const s = run(native), dlg = s.nodes['drive-quick-' + action + '-dialog'];
    s.activate(action, 'old', 'Old.pdf');
    s.activate(action, '42/[]', '<b>Änderung & "Verein".pdf</b>');
    assert.equal(dlg.filename.textContent, '<b>Änderung & "Verein".pdf</b>');
    assert.equal(dlg.open, true);
    assert.equal(s.nodes['drive-quick-' + action + '-form'].action, '/docs/file/42%2F%5B%5D/' + action);
    if (action === 'move' || action === 'restore') {
      assert.equal(s.nodes['drive-quick-' + (action === 'move' ? 'move-parent-id' : 'restore-target-id')].value, '');
      assert.equal(s.nodes['drive-quick-' + action + '-folder-label'].textContent, 'Kein Ordner gewählt');
    }
    s.closers[['rename', 'move', 'archive', 'restore'].indexOf(action)].click();
    assert.equal(dlg.open, false); // No POST on close; forms retain native submission.
  });
}

for (const action of ['rename', 'move', 'archive', 'restore']) {
  test(action + ' without an id does not open or reuse a former action', () => {
    const s = run(); s.activate(action, '', 'None.pdf');
    assert.equal(s.nodes['drive-quick-' + action + '-dialog'].open, false);
    assert.equal(s.nodes['drive-quick-' + action + '-form'].action, '');
  });
}

test('rename still retains filename stem semantics and fallback is explicit', () => {
  const s = run(); s.activate('rename', '1', 'report.v2.pdf');
  assert.equal(s.nodes['drive-quick-rename-title-input'].value, 'report.v2');
  s.activate('rename', '2', '.hidden'); assert.equal(s.nodes['drive-quick-rename-title-input'].value, '.hidden');
  s.activate('archive', '3', ''); assert.equal(s.nodes['drive-quick-archive-dialog'].filename.textContent, 'Unbenannte Datei');
});
