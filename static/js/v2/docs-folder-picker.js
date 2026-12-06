/** Native disclosure buttons and single folder selection for the Drive picker. */
(function () {
  'use strict';

  const dlg = document.getElementById('docs-folder-picker-dialog');
  const tree = document.querySelector('[data-docs-folder-picker-tree]');
  const applyBtn = document.querySelector('[data-docs-folder-picker-apply]');
  const status = document.querySelector('[data-docs-folder-picker-status]');
  const retry = document.querySelector('[data-docs-folder-picker-retry]');
  if (!dlg || !tree || !applyBtn || !status || !retry) return;

  let generation = 0;
  let sequence = 0;
  let selectedId = null;
  let selectedName = null;
  let targetInput = null;
  let targetLabel = null;
  let opener = null;
  const requests = new Set();

  function invalidate() {
    generation += 1;
    requests.forEach(function (controller) { controller.abort(); });
    requests.clear();
  }

  function restoreFocus() {
    if (opener && opener.isConnected && !opener.disabled) opener.focus();
  }

  function closeDlg() {
    invalidate();
    if (typeof dlg.close === 'function') dlg.close(); else dlg.removeAttribute('open');
    restoreFocus();
  }

  document.querySelectorAll('[data-docs-folder-picker-close]').forEach(function (btn) {
    btn.addEventListener('click', closeDlg);
  });
  dlg.addEventListener('cancel', function () { invalidate(); });
  dlg.addEventListener('close', function () {
    // An old queued close event must not invalidate a newly opened picker.
    if (dlg.open) return;
    invalidate();
    restoreFocus();
  });

  function setSelection(id, name) {
    selectedId = id;
    selectedName = name;
    applyBtn.disabled = !id;
    tree.querySelectorAll('[data-folder-id]').forEach(function (row) {
      const selected = row.getAttribute('data-folder-id') === id;
      row.classList.toggle('docs-folder-picker__row--selected', selected);
      row.querySelector('.docs-folder-picker__choose').setAttribute('aria-pressed', String(selected));
    });
    status.textContent = 'Ausgewählt: ' + name;
  }

  function fetchJson(url) {
    const controller = new AbortController();
    requests.add(controller);
    return fetch(url, { credentials: 'same-origin', signal: controller.signal,
      headers: { Accept: 'application/json' } }).then(function (response) {
      if (!response.ok) throw new Error('Netzwerkfehler');
      return response.json();
    }).finally(function () { requests.delete(controller); });
  }

  function validFolder(folder) {
    return folder && typeof folder.id === 'string' && folder.id.length > 0 &&
      (folder.name === undefined || typeof folder.name === 'string');
  }

  function renderFolder(container, folder, current) {
    const name = folder.name || 'Dokumente';
    const row = document.createElement('div');
    row.className = 'docs-folder-picker__row';
    row.setAttribute('data-folder-id', folder.id);
    const toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.className = 'docs-folder-picker__toggle';
    const children = document.createElement('div');
    children.className = 'docs-folder-picker__children';
    children.id = 'docs-picker-children-' + (++sequence);
    children.hidden = true;
    toggle.setAttribute('aria-controls', children.id);
    function expanded(value) {
      toggle.setAttribute('aria-expanded', String(value));
      toggle.setAttribute('aria-label', 'Unterordner von ' + name + (value ? ' zuklappen' : ' aufklappen'));
      toggle.textContent = value ? '–' : '+';
      children.hidden = !value;
    }
    expanded(false);
    const label = document.createElement('button');
    label.type = 'button';
    label.className = 'docs-folder-picker__choose';
    label.textContent = name;
    label.disabled = folder.can_select !== true;
    label.setAttribute('aria-pressed', String(selectedId === folder.id));
    row.classList.toggle('docs-folder-picker__row--selected', selectedId === folder.id);
    label.addEventListener('click', function () { setSelection(folder.id, name); });
    row.appendChild(toggle);
    row.appendChild(label);
    container.appendChild(row);
    // Each branch owns its children, before the next sibling branch.
    container.appendChild(children);
    let loaded = false;
    let pending = false;
    let attempt = 0;
    function load() {
      const ownAttempt = ++attempt;
      pending = true;
      children.replaceChildren();
      children.setAttribute('aria-busy', 'true');
      const message = document.createElement('p');
      message.setAttribute('role', 'status');
      message.textContent = 'Unterordner werden geladen …';
      children.appendChild(message);
      function active() {
        return current === generation && ownAttempt === attempt && children.isConnected;
      }
      fetchJson('/docs/api/folder/' + encodeURIComponent(folder.id) + '/children').then(function (data) {
        if (!active()) return;
        if (!data || !Array.isArray(data.folders) || !data.folders.every(validFolder)) throw new Error('Ungültige Ordnerliste');
        pending = false;
        loaded = true;
        children.setAttribute('aria-busy', 'false');
        message.textContent = data.folders.length ? '' : 'Keine Unterordner.';
        data.folders.forEach(function (child) { renderFolder(children, child, current); });
      }).catch(function () {
        if (!active()) return;
        pending = false;
        children.setAttribute('aria-busy', 'false');
        message.textContent = 'Ordnerliste konnte nicht geladen werden.';
        const again = document.createElement('button');
        again.type = 'button';
        again.className = 'btn btn--outline btn--sm';
        again.textContent = 'Erneut versuchen';
        again.setAttribute('aria-label', 'Unterordner von ' + name + ' erneut laden');
        again.addEventListener('click', function () { load(); toggle.focus(); });
        children.appendChild(again);
      });
    }
    toggle.addEventListener('click', function () {
      const opening = children.hidden;
      expanded(opening);
      if (!opening && pending) { attempt += 1; pending = false; }
      if (opening && !loaded) load();
    });
  }

  function loadRoot() {
    invalidate();
    const current = generation;
    selectedId = null;
    selectedName = null;
    applyBtn.disabled = true;
    tree.replaceChildren();
    tree.setAttribute('aria-busy', 'true');
    retry.hidden = true;
    status.textContent = 'Ordner werden geladen …';
    fetchJson('/docs/api/root').then(function (root) {
      if (current !== generation) return;
      if (!validFolder(root)) throw new Error('Ungültiger Wurzelordner');
      renderFolder(tree, root, current);
      tree.setAttribute('aria-busy', 'false');
      status.textContent = 'Ordner geladen. Bitte einen Zielordner wählen.';
    }).catch(function () {
      if (current !== generation) return;
      tree.setAttribute('aria-busy', 'false');
      status.textContent = 'Ordnerliste konnte nicht geladen werden.';
      retry.hidden = false;
    });
  }

  function openPicker(btn) {
    opener = btn;
    const input = btn.getAttribute('data-target-input');
    const label = btn.getAttribute('data-target-label');
    targetInput = input ? document.querySelector(input) : null;
    targetLabel = label ? document.querySelector(label) : null;
    // Open before transport so loading and errors are visible and cancellable.
    if (!dlg.open) {
      if (typeof dlg.showModal === 'function') dlg.showModal(); else dlg.setAttribute('open', 'open');
    }
    loadRoot();
  }

  retry.addEventListener('click', function () {
    const closer = dlg.querySelector('[data-docs-folder-picker-close]');
    if (closer) closer.focus();
    loadRoot();
  });
  document.querySelectorAll('[data-docs-folder-picker-open]').forEach(function (btn) {
    btn.addEventListener('click', function () { openPicker(btn); });
  });
  applyBtn.addEventListener('click', function () {
    if (selectedId && targetInput) {
      targetInput.value = selectedId;
      if (targetLabel) targetLabel.textContent = selectedName || selectedId;
    }
    closeDlg();
  });
})();
