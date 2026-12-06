const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const families = [
  ['events', 'static/js/v2/events-monatsessen-stats.js', 'events-stats', 'function syncStatsChartsTheme'],
  ['ggl', 'static/js/v2/ggl-season.js', 'ggl', '\n});'],
  ['accounting', 'templates/accounting/index.html', 'accounting', '\n  })();'],
];

function harness(file, prefix, endMarker, { supported = true, throwOnOpen = false } = {}) {
  const full = fs.readFileSync(file, 'utf8');
  const start = full.indexOf(`const modal = document.getElementById('${prefix}-chart-fullscreen-modal')`);
  const end = full.indexOf(endMarker, start);
  assert.ok(start >= 0 && end > start);
  const callbacks = {}, tasks = [], charts = [];
  let document;
  class Node {
    constructor(name) { this.name=name; this.attrs={}; this.events={}; this.children=[]; this.parentNode=null;
      this.hidden=false; this.isConnected=true; this.disabled=false; this.style={}; this.scrollLeft=37;
      const classes=new Set(); this.classList={add: c=>classes.add(c), remove:c=>classes.delete(c),contains:c=>classes.has(c)}; }
    getAttribute(key) { return this.attrs[key]; }
    setAttribute(key,value) { this.attrs[key]=value; }
    addEventListener(key,fn) { (this.events[key] ??= []).push(fn); }
    fire(key,event={}) { for (const fn of this.events[key] ?? []) fn(event); }
    focus() { if (this.isConnected && !this.disabled) document.activeElement=this; }
    appendChild(child) { child.remove(); this.children.push(child); child.parentNode=this; }
    insertBefore(child,before) { child.remove(); const i=this.children.indexOf(before); assert.ok(i>=0);this.children.splice(i,0,child);child.parentNode=this; }
    remove() { if(this.parentNode) this.parentNode.children.splice(this.parentNode.children.indexOf(this),1);this.parentNode=null; }
  }
  const modal=new Node('modal'), body=new Node('body'), close=new Node('close'), backdrop=new Node('backdrop');
  modal.hidden=true; modal.open=false; modal.attrs['data-open']='false';
  modal.querySelector=s=>s.includes('modal-body')?body:s.includes('button')||s.includes('autofocus')?close:null;
  modal.querySelectorAll=()=>[backdrop, close];
  modal.showCalls=0;
  if(supported) {
    modal.showModal=()=>{ if(throwOnOpen) throw Error('synthetic open failure');modal.open=true;modal.showCalls++;close.focus(); };
    modal.close=()=>{ modal.open=false; tasks.push(()=>modal.fire('close')); };
  }
  const buttons=[], parents=[], nodes={ [`${prefix}-chart-fullscreen-modal`]:modal };
  for(let i=0;i<2;i++) {
    const button=new Node('button'+i), parent=new Node('parent'+i), node=new Node('chart'+i), tail=new Node('tail'+i);
    button.attrs['data-chart-target']='chart'+i;button.attrs['data-chart-canvas-id']='canvas'+i;
    parent.appendChild(node);parent.appendChild(tail);nodes['chart'+i]=node;
    const chart={resizes:0,resize(){this.resizes++;}};charts.push(chart);
    buttons.push(button);parents.push(parent);
  }
  document={body:{style:{overflow:'auto'}},activeElement:buttons[0],
    getElementById:id=>nodes[id]??null,querySelectorAll:()=>buttons,createElement:()=>new Node('placeholder'),
    addEventListener:(key,fn)=>{ (callbacks[key]??=[]).push(fn); }};
  const viewport={scrollX:7,scrollY:345,scrollTo(x,y){this.scrollX=x;this.scrollY=y;}};
  vm.runInNewContext(full.slice(start,end),{document,window:viewport,chartInstances:new Map(charts.map((chart,i)=>['canvas'+i,chart])),
    setTimeout:fn=>{tasks.push(fn);return tasks.length;},console});
  return {modal,body,close,backdrop,buttons,parents,nodes,charts,document,viewport,
    flush(){while(tasks.length)tasks.shift()();},
    escape(){const event={key:'Escape',preventDefault(){this.prevented=true;}};
      if(modal.open)modal.fire('cancel',event);
      for(const fn of callbacks.keydown??[])fn(event);return event;}};
}

for(const [name,file,prefix,end] of families) {
  test(`${name}: native open and Escape restore chart, scroll, resize and trigger focus`,()=>{
    const h=harness(file,prefix,end);h.buttons[0].fire('click');
    assert.equal(h.modal.showCalls,1);assert.equal(h.modal.open,true);assert.equal(h.document.activeElement,h.close);
    assert.equal(h.nodes.chart0.parentNode,h.body);
    h.viewport.scrollX=0;h.viewport.scrollY=12;
    assert.equal(h.escape().prevented,true);h.flush();
    assert.equal(h.modal.open,false);assert.equal(h.modal.hidden,true);
    assert.deepEqual(h.parents[0].children.map(n=>n.name),['chart0','tail0']);
    assert.equal(h.nodes.chart0.scrollLeft,37);assert.equal(h.document.body.style.overflow,'auto');
    assert.equal(h.viewport.scrollX,7);assert.equal(h.viewport.scrollY,345);
    assert.equal(h.document.activeElement,h.buttons[0]);assert.ok(h.charts[0].resizes>=2);
  });
  test(`${name}: close button/backdrop are idempotent and stale close cannot undo a new chart`,()=>{
    const h=harness(file,prefix,end);h.buttons[0].fire('click');h.backdrop.fire('click');
    h.close.fire('click');h.buttons[1].fire('click');h.flush();
    assert.equal(h.modal.open,true);assert.equal(h.nodes.chart1.parentNode,h.body);
    h.close.fire('click');h.flush();assert.equal(h.document.activeElement,h.buttons[1]);
    assert.equal(h.parents[1].children[0],h.nodes.chart1);
  });
  test(`${name}: unsupported native dialog keeps inline charts without false modal UI`,()=>{
    const h=harness(file,prefix,end,{supported:false});
    assert.ok(h.buttons.every(b=>b.hidden));h.buttons[0].fire('click');
    assert.equal(h.nodes.chart0.parentNode,h.parents[0]);assert.equal(h.modal.hidden,true);
  });
  test(`${name}: open failure restores state and removed opener falls back to another trigger`,()=>{
    const bad=harness(file,prefix,end,{throwOnOpen:true});bad.buttons[0].fire('click');bad.flush();
    assert.equal(bad.nodes.chart0.parentNode,bad.parents[0]);assert.equal(bad.modal.hidden,true);
    const h=harness(file,prefix,end);h.buttons[0].fire('click');h.buttons[0].isConnected=false;
    h.close.fire('click');h.flush();assert.equal(h.document.activeElement,h.buttons[1]);
  });
  test(`${name}: external native close restores its chart and focus`,()=>{
    const h=harness(file,prefix,end);h.buttons[0].fire('click');h.modal.close();h.flush();
    assert.equal(h.nodes.chart0.parentNode,h.parents[0]);
    assert.equal(h.modal.hidden,true);assert.equal(h.document.activeElement,h.buttons[0]);
  });
}
