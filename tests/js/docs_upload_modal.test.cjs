const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('static/js/v2/docs-upload-modal.js', 'utf8');
function run({ reopen = false, native = true, folder = 'folder', title = 'Erhaltener Titel' } = {}) {
  let focused, shows = 0;
  function element(extra = {}) { return Object.assign({ events: {}, value: '', textContent: '',
    addEventListener(k, fn) { this.events[k] = fn; }, fire(k, extra = {}) { this.events[k]?.({ preventDefault() {}, ...extra }); },
    focus() { focused = this; } }, extra); }
  const file = element({ files: [] }), name = element(), titleInput = element({ value: title });
  const folderInput = element({ value: folder }), folderLabel = element({ textContent: 'Gewählte Ablage' });
  const folderName = element(), form = element(), error = element(), closer = element(), trigger = element();
  const dropzone = element({ classList: { add() {}, remove() {} } });
  const attrs = { 'data-reopen': String(reopen), 'data-max-mb': '1', 'data-allowed-mimes': '["application/pdf"]',
    'data-default-folder-id': folder, 'data-default-folder-label': 'Gewählte Ablage' };
  const nodes = { 'input[type="file"][name="file"]': file, '[data-docs-filename]': name, '#docs-upload-title': titleInput,
    '[data-docs-dropzone]': dropzone, '#docs-upload-drive-folder-id': folderInput, '#docs-upload-folder-label': folderLabel,
    '#docs-upload-folder-name': folderName, form, '#docs-upload-error': reopen ? error : null };
  const modal = element({ open: false, querySelector: key => nodes[key], querySelectorAll: () => [closer], getAttribute: k => attrs[k],
    setAttribute(k) { if (k === 'open') this.open = true; }, removeAttribute(k) { if (k === 'open') this.open = false; } });
  if (native) { modal.showModal = () => { modal.open = true; shows++; }; modal.close = () => { modal.open = false; }; }
  const alerts = [];
  vm.runInNewContext(source, { document: { querySelector: key => key === '[data-docs-upload-modal]' ? modal : trigger }, window: { alert: message => alerts.push(message) } });
  return { modal, file, name, titleInput, folderInput, folderLabel, folderName, form, error, closer, trigger, dropzone, alerts,
    get focused() { return focused; }, get shows() { return shows; } };
}

for (const native of [true, false]) {
  test('recovery opens once, focuses error and preserves fields: native=' + native, () => {
    const s = run({ reopen: true, native });
    assert.equal(s.modal.open, true); assert.equal(s.focused, s.error);
    assert.equal(s.titleInput.value, 'Erhaltener Titel'); assert.equal(s.folderInput.value, 'folder');
    assert.equal(s.folderLabel.textContent, 'Gewählte Ablage'); assert.equal(s.file.value, '');
    s.trigger.fire('click'); if (native) assert.equal(s.shows, 1);
    s.closer.fire('click'); assert.equal(s.modal.open, false); s.trigger.fire('click'); assert.equal(s.modal.open, true);
    assert.equal(s.titleInput.value, 'Erhaltener Titel');
  });
}

test('normal GET does not auto-open or relabel a subfolder as root', () => {
  const s = run(); assert.equal(s.modal.open, false); s.trigger.fire('click');
  assert.equal(s.folderLabel.textContent, 'Gewählte Ablage');
});

test('missing target stays empty until the user chooses one', () => {
  const s = run({ reopen: true, folder: '' }); assert.equal(s.folderInput.value, '');
  s.folderInput.value = 'new-target'; s.folderLabel.textContent = 'Neuer Zielordner'; s.form.fire('submit');
  assert.equal(s.folderName.value, 'Neuer Zielordner');
});

test('new file keeps an edited title and selected folder', () => {
  const s = run({ reopen: true }); s.file.files = [{ name: 'new.pdf', size: 100, type: 'application/pdf' }];
  s.file.fire('change'); assert.equal(s.name.textContent, 'new.pdf'); assert.equal(s.titleInput.value, 'Erhaltener Titel');
  assert.equal(s.folderInput.value, 'folder'); s.form.fire('submit'); assert.equal(s.folderName.value, 'Gewählte Ablage');
});

test('an empty title still gets the filename stem', () => {
  const s = run({ title: '' }); s.file.files = [{ name: 'new.report.pdf', size: 100, type: 'application/pdf' }];
  s.file.fire('change'); assert.equal(s.titleInput.value, 'new.report');
});

for (const file of [{ name: 'large.pdf', size: 2 * 1024 * 1024, type: 'application/pdf' }, { name: 'invalid.exe', size: 100, type: 'application/octet-stream' }]) {
  test('file rejection keeps other entered values: ' + file.name, () => {
    const s = run({ reopen: true }); s.file.value = file.name; s.file.files = [file]; s.file.fire('change');
    assert.equal(s.alerts.length, 1); assert.equal(s.file.value, '');
    assert.equal(s.titleInput.value, 'Erhaltener Titel'); assert.equal(s.folderInput.value, 'folder');
  });
}

test('dropzone keeps the edited title when replacing the file', () => {
  const s = run({ reopen: true }); s.dropzone.fire('drop', { dataTransfer: { files: [{ name: 'drop.pdf', size: 100, type: 'application/pdf' }] } });
  assert.equal(s.name.textContent, 'drop.pdf'); assert.equal(s.titleInput.value, 'Erhaltener Titel');
});
