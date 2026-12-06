const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function timers() {
  let now = 0, next = 0;
  const pending = new Map();
  return {
    setTimeout(fn, ms) { pending.set(++next, { fn, at: now + ms }); return next; },
    clearTimeout(id) { pending.delete(id); },
    size() { return pending.size; },
    advance(ms) {
      const until = now + ms;
      for (;;) {
        const due = [...pending].filter(([, task]) => task.at <= until).sort((a,b) => a[1].at-b[1].at)[0];
        if (!due) break;
        now = due[1].at; pending.delete(due[0]); due[1].fn();
      }
      now = until;
    }
  };
}

function statusHarness() {
  const clock = timers();
  const context = { ...clock, document: { addEventListener() {} }, window: {}, navigator: {}, console };
  vm.runInNewContext(fs.readFileSync('static/js/pwa.js', 'utf8')+'\nglobalThis.Controller=PWA;', context);
  const controller = Object.create(context.Controller.prototype);
  function area() {
    return { hidden: true, className: 'update-status', attrs: {},
      style: { display: 'none', removeProperty(name) { delete this[name]; } },
      setAttribute(name, value) { this.attrs[name] = value; } };
  }
  return { clock, controller, area };
}

for (const kind of ['info', 'success', 'warning', 'error']) {
  test(`technical ${kind} status removes hidden and uses existing semantic styles`, () => {
    const { controller, area } = statusHarness();
    const div = area(), text = { textContent: '' };
    controller.showUpdateStatus(div, text, 'Synthetic <message>', kind);
    assert.equal(div.hidden, false);
    assert.equal(div.style.display, undefined);
    assert.match(div.className, new RegExp(`alert--${kind}`));
    assert.equal(text.textContent, 'Synthetic <message>');
    assert.equal(div.attrs.role, 'status');
    assert.equal(div.attrs['aria-live'], 'polite');
  });
}

test('old success timer cannot hide a later error and areas remain independent', () => {
  const { controller, clock, area } = statusHarness();
  const first = area(), second = area(), text = { textContent: '' };
  controller.showUpdateStatus(first, text, 'Success', 'success');
  controller.showUpdateStatus(second, { textContent: '' }, 'Other success', 'success');
  clock.advance(2000);
  controller.showUpdateStatus(first, text, 'Error stays', 'error');
  clock.advance(3000);
  assert.equal(first.hidden, false); assert.equal(text.textContent, 'Error stays');
  assert.equal(second.hidden, true);
  controller.showUpdateStatus(first, text, 'New success', 'success');
  clock.advance(4999); assert.equal(first.hidden, false);
  clock.advance(1); assert.equal(first.hidden, true);
  controller.showUpdateStatus(first, text, 'Shown again', 'info');
  assert.equal(first.hidden, false);
});

function flashHarness(kinds) {
  const clock = timers();
  const messages = kinds.map(kind => {
    const handlers = {};
    return { dataset: {}, style: {}, removed: false,
      classList: { contains: name => name === `flash-${kind}` },
      querySelector: () => ({ addEventListener: (event, fn) => { (handlers[event] ??= []).push(fn); } }),
      remove() { this.removed = true; },
      click() { for (const fn of handlers.click ?? []) fn(); }, handlers };
  });
  const document = {
    querySelector: () => null,
    querySelectorAll: selector => selector === '.flash-message' ? messages : [],
    getElementById: () => null, addEventListener() {},
  };
  const context = { ...clock, document, window: {}, console };
  vm.runInNewContext(fs.readFileSync('static/js/app.js', 'utf8'), context);
  return { clock, messages, init: context.initializeFlashMessages };
}

test('native close click removes only its message immediately, without timer or duplicate handler', () => {
  const { messages, init, clock } = flashHarness(['success', 'info']);
  init(); init();
  assert.equal(messages[0].handlers.click.length, 1);
  assert.equal(messages[0].handlers.keydown, undefined);
  messages[0].click();
  assert.equal(messages[0].removed, true); assert.equal(messages[1].removed, false);
  assert.equal(clock.size(), 1);
  clock.advance(5000); assert.equal(messages[1].style.opacity, '0');
  assert.equal(messages[1].removed, false);
  clock.advance(300); assert.equal(messages[1].removed, true);
});

test('warnings/errors persist until explicit close while info/success retain existing duration', () => {
  const { messages, init, clock } = flashHarness(['warning', 'error', 'info', 'success']);
  init(); clock.advance(5300);
  assert.deepEqual(messages.map(m => m.removed), [false, false, true, true]);
  messages[0].click(); messages[1].click();
  assert.deepEqual(messages.map(m => m.removed), [true, true, true, true]);
  assert.equal(clock.size(), 0);
});
