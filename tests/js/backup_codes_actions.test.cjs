const assert = require('node:assert/strict');
const fs = require('node:fs');
const test = require('node:test');
const vm = require('node:vm');

const source = fs.readFileSync('templates/auth/backup_codes.html', 'utf8')
  .match(/<script>([\s\S]*?)<\/script>/)[1];

function setup(clipboard) {
  const listeners = new Map();
  const copied = [];
  const alerts = [];
  const textArea = { focus() {}, select() {} };
  const document = {
    querySelectorAll(selector) {
      assert.equal(selector, '.backup-code');
      return [{ textContent: '  synthetic-first  ' }, { textContent: 'synthetic-second' }];
    },
    createElement(tag) {
      assert.equal(tag, 'textarea');
      return Object.assign(textArea, { style: {} });
    },
    body: {
      appendChild(node) { assert.equal(node, textArea); },
      removeChild(node) { assert.equal(node, textArea); textArea.removed = true; },
    },
    execCommand(command) {
      assert.equal(command, 'copy');
      copied.push(textArea.value);
      return true;
    },
  };
  const window = {
    isSecureContext: true,
    addEventListener(event, fn) { listeners.set(event, fn); },
    removeEventListener(event, fn) {
      if (fn === listeners.get(event)) listeners.delete(event);
    },
  };
  const context = vm.createContext({
    window, document, navigator: { clipboard }, alert: (text) => alerts.push(text),
    console: { error() {} },
  });
  vm.runInContext(source, context);
  return { context, listeners, alerts, copied, textArea };
}

test('backup codes copy as newline-separated text through the local clipboard', async () => {
  const writes = [];
  const { context, alerts, copied } = setup({
    writeText: async (text) => writes.push(text),
  });
  vm.runInContext('copyAllCodes()', context);
  await new Promise(setImmediate);
  assert.deepEqual(writes, ['synthetic-first\nsynthetic-second']);
  assert.deepEqual(copied, []);
  assert.deepEqual(alerts, ['Alle Backup-Codes kopiert!']);
});

test('backup code copy uses the existing local fallback on clipboard rejection', async () => {
  const { context, copied, alerts, textArea } = setup({
    writeText: async () => { throw new Error('Synthetic clipboard failure'); },
  });
  vm.runInContext('copyAllCodes()', context);
  await new Promise(setImmediate);
  assert.deepEqual(copied, ['synthetic-first\nsynthetic-second']);
  assert.equal(textArea.removed, true);
  assert.deepEqual(alerts, ['Alle Backup-Codes kopiert!']);
});

test('confirming that backup codes are saved removes the leave warning', () => {
  const { context, listeners } = setup();
  let prevented = false;
  listeners.get('beforeunload')({ preventDefault() { prevented = true; } });
  assert.equal(prevented, true);
  vm.runInContext('confirmCodesSaved()', context);
  assert.equal(listeners.has('beforeunload'), false);
});
