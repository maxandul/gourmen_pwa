// Original PWA lifecycle; synthetic DOM, worker, timers and navigation only.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
function fixture({controller=true,form=false,host=true}={}) {
  const listeners={}, swListeners={}, windowListeners={}, nodes=[], timers=[];
  const state={form,edits:'unchanged',file:'synthetic-file',reloads:0,confirms:0,answer:false};
  function node(tag) {
    const n={tag,children:[],attrs:{},events:{},parentNode:null,
      setAttribute(k,v){this.attrs[k]=v;},
      addEventListener(k,f){this.events[k]=f;},
      appendChild(child){this.children.push(child);child.parentNode=this;},
      remove(){if(this.parentNode)this.parentNode.children=this.parentNode.children.filter(n=>n!==this);this.parentNode=null;},
      click(){this.events.click?.();}};
    nodes.push(n);return n;
  }
  const body=node('body'),main=node('main'),notifications=host?node('notifications'):null;
  const document={body,createElement:node,
    getElementById:id=>id==='top-notifications'?notifications:nodes.find(n=>n.id===id&&n.parentNode)||null,
    querySelector:selector=>selector==='main'?main:state.form?{}:null,
    addEventListener:(kind,fn,capture)=>{listeners[kind]=fn;}};
  const registration={waiting:null,updates:0,update:async()=>{registration.updates++;}};
  const navigator={serviceWorker:{controller:controller?{postMessage(){}}:null,
    addEventListener:(kind,fn)=>swListeners[kind]=fn,
    getRegistration:async()=>registration}};
  const window={location:{reload(){state.reloads++;}},confirm(message){state.confirms++;assert.match(message,/Nicht gespeicherte Eingaben/);return state.answer;},
    addEventListener:(kind,fn)=>windowListeners[kind]=fn};
  const context={window,document,navigator,console:{log(){},warn(){},error(){}},
    setTimeout(fn,ms){timers.push({fn,ms});},setInterval(){}};
  vm.runInNewContext(fs.readFileSync('static/js/pwa.js','utf8')+'\nglobalThis.Controller=PWA;',context);
  const pwa=Object.create(context.Controller.prototype);
  pwa.waitForServiceWorker=async()=>registration;
  pwa.showToast=()=>{};
  const statuses=[];pwa.showUpdateStatus=(a,b,text,kind)=>statuses.push({text,kind});
  pwa.setupUpdateDetection();
  return {state,pwa,registration,statuses,nodes,document,timers,
    async flush(){for(let i=0;i<12;i++)await Promise.resolve();},
    async timer(ms){const index=timers.findIndex(t=>t.ms===ms);assert.notEqual(index,-1);await timers.splice(index,1)[0].fn();},
    takeover(){navigator.serviceWorker.controller={postMessage(){}};swListeners.controllerchange();},
    edit(kind='input'){state.edits='unsaved';listeners[kind]({});},
    notice(){return document.getElementById('pwa-update-notice');},
    focus(){windowListeners.focus?.();}};
}

test('first takeover never reloads; later clean takeover reloads once',()=>{
  const ui=fixture({controller:false});ui.takeover();assert.equal(ui.state.reloads,0);
  ui.takeover();ui.takeover();assert.equal(ui.state.reloads,1);assert.equal(ui.state.confirms,0);
});

test('existing form is preserved without prior editing and gets one persistent notice',()=>{
  const ui=fixture({form:true});
  ui.takeover();ui.takeover();
  assert.equal(ui.state.reloads,0);assert.equal(ui.state.confirms,0);
  assert.equal(ui.state.edits,'unchanged');assert.equal(ui.state.file,'synthetic-file');
  assert.equal(ui.nodes.filter(n=>n.id==='pwa-update-notice').length,1);
  assert.equal(ui.notice().attrs.role,'status');
  assert.equal(ui.notice().children[0].type,'button');
});

for(const activity of ['input','change','submit'])test(activity+' prevents reload after dynamic controls disappear',()=>{
  const ui=fixture();ui.edit(activity);ui.state.form=false;ui.takeover();
  assert.equal(ui.state.reloads,0);assert.ok(ui.notice());assert.equal(ui.state.edits,'unsaved');
});

test('explicit notice reload can be cancelled repeatedly; consent reloads once',()=>{
  const ui=fixture({form:true});ui.edit();ui.takeover();
  ui.notice().children[0].click();ui.takeover();ui.notice().children[0].click();
  assert.equal(ui.state.reloads,0);assert.equal(ui.state.confirms,2);
  assert.equal(ui.state.edits,'unsaved');assert.equal(ui.state.file,'synthetic-file');
  ui.state.answer=true;ui.notice().children[0].click();ui.takeover();ui.notice().children[0].click();
  assert.equal(ui.state.reloads,1);assert.equal(ui.state.confirms,3);
});

test('native submit is not cancelled or treated as saved after validation failure',()=>{
  const ui=fixture({form:true});ui.edit('submit');ui.takeover();
  assert.equal(ui.state.reloads,0);assert.ok(ui.notice());
});

test('tabs decide independently and missing notification host uses main',()=>{
  const busy=fixture({form:true,host:false}),clean=fixture();
  busy.takeover();clean.takeover();
  assert.equal(busy.state.reloads,0);assert.equal(clean.state.reloads,1);
  assert.equal(busy.notice().parentNode.tag,'main');
  busy.takeover();assert.equal(busy.state.reloads,0);
});

test('legacy manual update timer rechecks edits made while checking',async()=>{
  const ui=fixture();ui.pwa.updateApp();await ui.flush();ui.edit();
  await ui.timer(1000);
  assert.equal(ui.state.confirms,1);assert.equal(ui.state.reloads,0);assert.ok(ui.notice());
  ui.state.answer=true;ui.notice().children[0].click();assert.equal(ui.state.reloads,1);
});

test('technical manual install timer cannot bypass guard or double-reload',async()=>{
  const ui=fixture();let messages=0;
  ui.registration.waiting={postMessage(){messages++;}};
  const result=ui.pwa.performManualUpdate({}, {}, {});await ui.flush();
  await ui.timer(500);await result;
  assert.equal(messages,1);ui.state.form=true;await ui.timer(1000);
  assert.equal(ui.state.reloads,0);assert.equal(ui.state.confirms,1);
  ui.state.answer=true;ui.notice().children[0].click();ui.takeover();
  assert.equal(ui.state.reloads,1);
});

test('manual check acknowledges activated update deferred on this tab',async()=>{
  const ui=fixture({form:true});ui.takeover();
  const result=ui.pwa.performManualUpdate({}, {}, {});await ui.flush();await ui.timer(500);await result;
  assert.match(ui.statuses.at(-1).text,/zuerst speichern/);
  assert.equal(ui.state.reloads,0);assert.equal(ui.state.confirms,0);
});

test('focus/update check does not grant reload permission',async()=>{
  const ui=fixture({form:true});await ui.flush();ui.takeover();ui.focus();await ui.flush();
  await ui.timer(1000);ui.takeover();assert.equal(ui.state.reloads,0);
});


test('update-check error leaves edits intact and re-enables manual button',async()=>{
  const ui=fixture({form:true});const button={};
  ui.registration.update=async()=>{throw Error('Synthetic update failure');};
  await ui.pwa.performManualUpdate(button,{},{});
  assert.equal(button.disabled,false);assert.equal(ui.statuses.at(-1).kind,'error');
  assert.equal(ui.state.reloads,0);assert.equal(ui.state.confirms,0);
});

test('initial takeover on a form waits for a later real update before showing notice',()=>{
  const ui=fixture({controller:false,form:true});ui.takeover();
  assert.equal(ui.state.reloads,0);assert.equal(ui.notice(),null);
  ui.takeover();assert.equal(ui.state.reloads,0);assert.ok(ui.notice());
});
