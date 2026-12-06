const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('static/js/v2/tabs.js','utf8');

class Element {
  constructor(classes='', dataset={}) {
    this.classes=new Set(classes.split(' ').filter(Boolean));this.dataset=dataset;this.attrs={};this.events={};
    this.scrolls=0;this.focuses=0;this.hidden=false;this.disabled=false;this.classList={contains:c=>this.classes.has(c),
      toggle:(c,active)=>active?this.classes.add(c):this.classes.delete(c),
      remove:(...classes)=>classes.forEach(c=>this.classes.delete(c)),add:c=>this.classes.add(c)};
  }
  get id(){return this.attrs.id??'';}
  set id(value){this.attrs.id=value;}
  removeAttribute(key){delete this.attrs[key];}
  addEventListener(kind,fn){(this.events[kind]??=[]).push(fn);}
  setAttribute(k,v){this.attrs[k]=String(v);}
  getAttribute(k){return this.attrs[k]??null;}
  hasAttribute(k){return Object.hasOwn(this.attrs,k);}
  scrollIntoView(){this.scrolls++;}
  closest(selector){return selector==='.tabs'?this.owner:null;}
}

function harness({url='https://gourmen.test/event/1',keys=['info','billbro','ratings'],
  panelKeys=keys,defaultTab='info',selected=defaultTab,force=[],links={},extraPanels=[],initialState={scroll:750},historyFailure=false,bindings=[]}={}) {
  const doc={};
  const container=new Element('tabs',{defaultTab});container.owner=container;container.id='gourmen-tabs';
  const nav=new Element('tabs__nav');nav.scrollWidth=1000;nav.clientWidth=300;nav.scrollLeft=0;
  const tabs=keys.map(key=>{
    const tab=new Element('tabs__tab'+(key===selected?' tabs__tab--active':''),{tab:key});
    tab.owner=container;tab.href=links[key]??`https://gourmen.test/event/1?tab=${key}`;
    if(force.includes(key))tab.dataset.forceNavigation='true';
    return tab;
  });
  const panels=panelKeys.map(key=>{
    const p=new Element('tabs__panel'+(key===selected?' tabs__panel--active':''),{tab:key});p.owner=container;p.inputValue='Unsaved synthetic input';return p;
  });
  container.querySelector=selector=>selector==='.tabs__nav'?nav:null;
  container.querySelectorAll=selector=>selector==='.tabs__panel'?[...panels,...extraPanels]:[];
  nav.querySelectorAll=selector=>selector==='.tabs__tab[href]'?tabs:[];
  nav.querySelector=selector=>selector==='.tabs__tab--active'?tabs.find(t=>t.classList.contains('tabs__tab--active')):null;
  doc.querySelectorAll=selector=>selector==='.tabs'?[container]:selector==='[data-tab-context-for]'?bindings:[];
  doc.getElementById=id=>[container,nav,...tabs,...panels,...extraPanels].find(n=>n.id===id)??null;
  nav.contains=node=>tabs.includes(node);
  for(const tab of tabs){
    tab.focus=()=>{doc.activeElement=tab;tab.focuses++;};
    tab.click=()=>click(tab.dataset.tab);
  }
  const callbacks={};const location={href:url,reloads:0,reload(){this.reloads++;}};
  const history={state:initialState,pushes:[],pushState(state,title,to){
    if(historyFailure)throw new Error('Synthetic history failure');
    this.pushes.push({state,to});this.state=state;location.href=to;
  }};
  const window={location,history,addEventListener:(key,fn)=>(callbacks[key]??=[]).push(fn)};
  vm.runInNewContext(source,{document:doc,window,URL,URLSearchParams,Set,requestAnimationFrame:fn=>fn()});
  function click(key,changes={}) {
    const event={button:0,defaultPrevented:false,preventDefault(){this.defaultPrevented=true;},...changes};
    const tab=tabs[keys.indexOf(key)];tab.clicks=(tab.clicks??0)+1;
    for(const fn of tab.events.click??[])fn(event);
    if(!event.defaultPrevented)(window.nativeNavigations??=[]).push(tab.href);
    return event;
  }
  function pop(to){location.href=to;for(const fn of callbacks.popstate??[])fn({state:history.state});}
  function active(){return {tabs:tabs.filter(t=>t.classList.contains('tabs__tab--active')).map(t=>t.dataset.tab),
    panels:panels.filter(p=>p.classList.contains('tabs__panel--active')).map(p=>p.dataset.tab)};}
  function key(which,key,changes={}){const event={key,defaultPrevented:false,preventDefault(){this.defaultPrevented=true;},...changes};
    for(const fn of tabs[keys.indexOf(which)].events.keydown??[])fn(event);return event;}
  return {tabs,panels,container,nav,window,click,pop,active,key,document:doc};
}

function selected(ui,key){assert.deepEqual(ui.active(),{tabs:[key],panels:[key]});}

test('real controller restores default on Back to URL without tab and Forward to concrete panel',()=>{
  const ui=harness();assert.equal(ui.click('billbro').defaultPrevented,true);selected(ui,'billbro');
  assert.equal(ui.window.history.pushes.length,1);
  const scrolls=ui.tabs.reduce((n,t)=>n+t.scrolls,0);
  ui.pop('https://gourmen.test/event/1');selected(ui,'info');
  ui.pop('https://gourmen.test/event/1?tab=billbro');selected(ui,'billbro');
  assert.equal(ui.window.history.pushes.length,1);assert.equal(ui.tabs.reduce((n,t)=>n+t.scrolls,0),scrolls);
  assert.ok(ui.panels.every(p=>p.inputValue==='Unsaved synthetic input'));
});

for(const query of ['', '?tab=', '?tab=missing', '?tab=ratings'])test(`history missing/unknown/conditional tab defaults explicitly: ${query}`,()=>{
  const ui=harness({keys:['info','billbro']});ui.click('billbro');ui.pop(`https://gourmen.test/event/1${query}`);selected(ui,'info');
});

test('server-selected initial error form survives a different request URL',()=>{
  const ui=harness({url:'https://gourmen.test/ratings/event/1/rate',selected:'ratings'});selected(ui,'ratings');
  assert.equal(ui.click('info').defaultPrevented,false);assert.equal(ui.window.history.pushes.length,0);
});

test('default may differ from first tab and from the initial explicit selection',()=>{
  const ui=harness({keys:['today','next','archive'],defaultTab:'next',selected:'archive',url:'https://gourmen.test/event/1?tab=archive'});
  selected(ui,'archive');ui.pop('https://gourmen.test/event/1');selected(ui,'next');
});

test('stable keys handle legacy extra/reordered panels without activating supplier accidentally',()=>{
  const ui=harness({keys:['orders','articles'],panelKeys:['articles','supplier','orders'],defaultTab:'orders',selected:'orders'});
  ui.click('articles');selected(ui,'articles');ui.pop('https://gourmen.test/event/1');selected(ui,'orders');
  ui.pop('https://gourmen.test/event/1?tab=supplier');assert.equal(ui.window.location.reloads,1);selected(ui,'orders');
});

test('unlinked server-selected legacy panel keeps native navigation and its initial content',()=>{
  const ui=harness({keys:['orders','articles'],panelKeys:['orders','supplier','articles'],defaultTab:'orders',selected:'supplier'});
  assert.deepEqual(ui.active(),{tabs:[],panels:['supplier']});
  assert.equal(ui.click('articles').defaultPrevented,false);assert.equal(ui.window.history.pushes.length,0);
});

test('mixed sensitive forceNavigation target stays native and popstate rechecks server before exposing it',()=>{
  const ui=harness({keys:['profile','sensitive'],defaultTab:'profile',selected:'sensitive',force:['sensitive'],url:'https://gourmen.test/event/1?tab=sensitive'});
  assert.equal(ui.window.location.reloads,0);selected(ui,'sensitive');
  ui.click('profile');selected(ui,'profile');
  ui.pop('https://gourmen.test/event/1?tab=sensitive');assert.equal(ui.window.location.reloads,1);selected(ui,'profile');
  assert.equal(ui.click('sensitive').defaultPrevented,false);selected(ui,'profile');
});

test('all server-navigation tabs keep native behavior including bootstrap/popstate',()=>{
  const ui=harness({force:['info','billbro','ratings']});assert.equal(ui.click('billbro').defaultPrevented,false);
  ui.pop('https://gourmen.test/event/1?tab=ratings');selected(ui,'info');assert.equal(ui.window.location.reloads,0);
});

for(const modifier of ['ctrlKey','metaKey','shiftKey','altKey','defaultPrevented'])test(`native modified clicks preserved: ${modifier}`,()=>{
  const ui=harness();const e=ui.click('billbro',{[modifier]:true});
  assert.equal(ui.window.history.pushes.length,0);selected(ui,'info');
  assert.equal(e.defaultPrevented,modifier==='defaultPrevented');
});

test('other buttons, download and new-window target stay native',()=>{
  const ui=harness();assert.equal(ui.click('billbro',{button:1}).defaultPrevented,false);
  ui.tabs[1].setAttribute('download','');assert.equal(ui.click('billbro').defaultPrevented,false);
  ui.tabs[2].setAttribute('target','_blank');assert.equal(ui.click('ratings').defaultPrevented,false);
  selected(ui,'info');assert.equal(ui.window.history.pushes.length,0);
});

for(const href of ['https://elsewhere.test/event/1?tab=billbro','https://gourmen.test/event/2?tab=billbro','https://gourmen.test/event/1?tab=billbro&year=2025'])test(`native navigation on changed context: ${href}`,()=>{
  const ui=harness({links:{billbro:href}});assert.equal(ui.click('billbro').defaultPrevented,false);selected(ui,'info');
});

test('non-tab query ordering is equivalent, filters and fragment/history state stay exact',()=>{
  const href='https://gourmen.test/event/1?year=2026&tab=billbro&q=test#bill';
  const ui=harness({url:'https://gourmen.test/event/1?q=test&year=2026',links:{billbro:href}});
  assert.equal(ui.click('billbro').defaultPrevented,true);selected(ui,'billbro');assert.equal(ui.window.location.href,href);
  assert.deepEqual(ui.window.history.pushes[0].state,{scroll:750});
});

for(const changed of ['https://gourmen.test/event/2','https://gourmen.test/event/1?year=2027','https://elsewhere.test/event/1'])test(`popstate rechecks server for changed context: ${changed}`,()=>{
  const ui=harness();ui.pop(changed);assert.equal(ui.window.location.reloads,1);selected(ui,'info');
});

test('history write failure leaves UI/URL unchanged and native click enabled',()=>{
  const ui=harness({historyFailure:true});assert.equal(ui.click('billbro').defaultPrevented,false);selected(ui,'info');
  assert.equal(ui.window.location.href,'https://gourmen.test/event/1');
});

test('repeated active clicks do not add history or change default/unknown URLs',()=>{
  const ui=harness();ui.click('info');assert.equal(ui.window.history.pushes.length,0);
  ui.click('billbro');ui.click('billbro');assert.equal(ui.window.history.pushes.length,1);
});

test('malformed/missing/duplicate keys disable enhancement instead of switching wrong content',()=>{
  for(const config of [{panelKeys:['info','ratings']},{keys:['info','info']},{defaultTab:'nonexistent'}]){
    const ui=harness(config);assert.equal(ui.click(ui.tabs.at(-1).dataset.tab).defaultPrevented,false);
    assert.equal(ui.window.history.pushes.length,0);
  }
});

test('fades track scroll bounds and resize without affecting history',()=>{
  const ui=harness();assert.ok(ui.container.classes.has('tabs--fade-right'));
  ui.nav.scrollLeft=700;ui.nav.events.scroll[0]();assert.ok(ui.container.classes.has('tabs--fade-left'));assert.ok(!ui.container.classes.has('tabs--fade-right'));
  ui.nav.scrollWidth=200;ui.nav.events.scroll[0]();assert.ok(!ui.container.classes.has('tabs--fade-left'));assert.ok(!ui.container.classes.has('tabs--fade-right'));
});

test('nested tab panels are not paired with or modified by the parent controller',()=>{
  const nested=new Element('tabs__panel tabs__panel--active',{tab:'info'});nested.owner=new Element('tabs');
  const ui=harness({extraPanels:[nested]});ui.click('billbro');selected(ui,'billbro');
  assert.ok(nested.classList.contains('tabs__panel--active'));
});

test('Arrow/Home/End move focus manually, wrap, and leave selection URL and form input alone',()=>{
  const ui=harness();const before=ui.window.location.href;
  ui.key('info','ArrowRight');assert.equal(ui.document.activeElement,ui.tabs[1]);selected(ui,'info');
  assert.equal(ui.tabs[1].getAttribute('tabindex'),'0');assert.equal(ui.tabs[0].getAttribute('tabindex'),'-1');
  ui.key('billbro','End');assert.equal(ui.document.activeElement,ui.tabs[2]);
  ui.key('ratings','ArrowRight');assert.equal(ui.document.activeElement,ui.tabs[0]);
  ui.key('info','ArrowLeft');assert.equal(ui.document.activeElement,ui.tabs[2]);
  ui.key('ratings','Home');assert.equal(ui.document.activeElement,ui.tabs[0]);
  assert.equal(ui.window.location.href,before);assert.equal(ui.window.history.pushes.length,0);selected(ui,'info');
  assert.ok(ui.panels.every(p=>p.inputValue==='Unsaved synthetic input'));
});

for(const key of ['Enter',' ','Spacebar'])test(`manual activation uses ordinary click/history exactly once: ${key}`,()=>{
  const ui=harness();ui.key('info','ArrowRight');const e=ui.key('billbro',key);
  assert.equal(e.defaultPrevented,true);selected(ui,'billbro');assert.equal(ui.tabs[1].clicks,1);
  assert.equal(ui.window.history.pushes.length,1);assert.equal(ui.tabs[1].getAttribute('tabindex'),'0');
  assert.equal(ui.panels[1].hidden,false);assert.equal(ui.panels[0].hidden,true);
});

test('widget ARIA IDs are unique, reciprocal, labelled and panels focusable without losing anchors',()=>{
  const ui=harness();assert.equal(ui.nav.getAttribute('role'),'tablist');
  const ids=[...ui.tabs,...ui.panels].map(n=>n.id);assert.equal(new Set(ids).size,ids.length);
  for(let i=0;i<ui.tabs.length;i++){
    assert.equal(ui.tabs[i].getAttribute('aria-controls'),ui.panels[i].id);
    assert.equal(ui.panels[i].getAttribute('aria-labelledby'),ui.tabs[i].id);
    assert.equal(ui.panels[i].getAttribute('role'),'tabpanel');
    assert.equal(ui.panels[i].getAttribute('tabindex'),'0');
  }
});

test('leaving the list resets its one Tab entry to the actual selected tab without stealing focus',()=>{
  const ui=harness();ui.key('info','End');assert.equal(ui.tabs[2].getAttribute('tabindex'),'0');
  ui.nav.events.focusout[0]({relatedTarget:ui.tabs[1]});assert.equal(ui.tabs[2].getAttribute('tabindex'),'0');
  ui.nav.events.focusout[0]({relatedTarget:null});assert.equal(ui.tabs[0].getAttribute('tabindex'),'0');
  assert.equal(ui.document.activeElement,ui.tabs[2]);
});

for(const key of ['Tab','ArrowUp','ArrowDown','Escape','Delete'])test(`horizontal widgets preserve native key behavior: ${key}`,()=>{
  const ui=harness();const e=ui.key('info',key);assert.equal(e.defaultPrevented,false);selected(ui,'info');
  assert.equal(ui.window.history.pushes.length,0);
});

test('disabled controls are skipped, cannot activate, and modifiers stay native',()=>{
  const ui=harness();ui.tabs[1].setAttribute('aria-disabled','true');ui.key('info','ArrowRight');
  assert.equal(ui.document.activeElement,ui.tabs[2]);
  assert.equal(ui.key('billbro','Enter').defaultPrevented,true);selected(ui,'info');
  assert.equal(ui.click('billbro').defaultPrevented,true);selected(ui,'info');
  for(const modifier of ['ctrlKey','metaKey','altKey'])assert.equal(ui.key('info','ArrowRight',{[modifier]:true}).defaultPrevented,false);
});

test('manual activation on sensitive tab stays a real server navigation without revealing cached panel',()=>{
  const ui=harness({keys:['profile','sensitive'],defaultTab:'profile',force:['sensitive']});
  ui.key('profile','ArrowRight');selected(ui,'profile');assert.equal(ui.window.history.pushes.length,0);
  ui.key('sensitive','Enter');selected(ui,'profile');assert.equal(ui.panels[1].hidden,true);
  assert.deepEqual(ui.window.nativeNavigations,['https://gourmen.test/event/1?tab=sensitive']);
});

test('all server page links are not converted to a keyboard tab widget',()=>{
  const ui=harness({force:['info','billbro','ratings']});
  assert.ok(ui.tabs.every(tab=>!tab.events.keydown));
  assert.equal(ui.tabs[0].getAttribute('aria-current'),'page');
  assert.ok(ui.tabs.every(tab=>tab.getAttribute('aria-selected')===null));
  assert.equal(ui.click('billbro').defaultPrevented,false);
});

test('popstate updates roving selection and hidden state without transferring keyboard focus',()=>{
  const ui=harness();ui.click('billbro');ui.tabs[2].focus();const focuses=ui.tabs.map(t=>t.focuses);
  ui.pop('https://gourmen.test/event/1');selected(ui,'info');
  assert.equal(ui.tabs[0].getAttribute('tabindex'),'0');assert.equal(ui.panels[1].hidden,true);
  assert.deepEqual(ui.tabs.map(t=>t.focuses),focuses);assert.equal(ui.document.activeElement,ui.tabs[2]);
});

function hamburg(){
  const root=new Element('hamburg-tabs');const nav=new Element('hamburg-tabs__nav');
  nav.setAttribute('aria-label','Programm Tag-für-Tag');
  const tabs=['fr','sa','so'].map(key=>{const t=new Element('hamburg-tabs__tab'+(key==='fr'?' hamburg-tabs__tab--active':''),{tab:key});t.id='tab-'+key;t.setAttribute('aria-controls','panel-'+key);return t;});
  const panels=['fr','sa','so'].map(key=>{const p=new Element('hamburg-tabs__panel'+(key==='fr'?' hamburg-tabs__panel--active':''));p.id='panel-'+key;return p;});
  nav.querySelectorAll=()=>tabs;nav.contains=n=>tabs.includes(n);
  root.querySelector=()=>nav;root.querySelectorAll=()=>panels;
  const doc={querySelectorAll:s=>s==='.hamburg-tabs'?[root]:[],getElementById:id=>[...tabs,...panels].find(n=>n.id===id)};
  tabs.forEach(tab=>{tab.focus=()=>{doc.activeElement=tab;tab.focuses++;};tab.click=()=>{for(const fn of tab.events.click??[])fn({});};});
  const window={location:{href:'https://gourmen.test/hamburg?tab=unrelated'},history:{pushState(){throw new Error('Local day must not modify history');}}};
  vm.runInNewContext(source,{document:doc,window,URL,URLSearchParams,Set,requestAnimationFrame:fn=>fn()});
  const key=(i,key)=>{const e={key,preventDefault(){this.defaultPrevented=true;}};for(const fn of tabs[i].events.keydown??[])fn(e);return e;};
  return {tabs,panels,doc,key,window};
}

test('Hamburg day buttons share manual keyboard and reciprocal ARIA without touching URL/history',()=>{
  const ui=hamburg();ui.key(0,'ArrowRight');assert.equal(ui.doc.activeElement,ui.tabs[1]);
  assert.equal(ui.panels[0].hidden,false);assert.equal(ui.panels[1].hidden,true);
  ui.key(1,' ');assert.equal(ui.panels[1].hidden,false);assert.equal(ui.panels[0].hidden,true);
  assert.equal(ui.tabs[1].getAttribute('aria-selected'),'true');
  assert.equal(ui.panels[1].getAttribute('aria-labelledby'),'tab-sa');
  assert.equal(ui.tabs[1].events.click.length,1);assert.equal(ui.window.location.href,'https://gourmen.test/hamburg?tab=unrelated');
});

test('vertical orientation uses Up/Down; Shift shortcuts and repeated activation stay native/single',()=>{
  const ui=harness();ui.nav.setAttribute('aria-orientation','vertical');
  ui.key('info','ArrowDown');assert.equal(ui.document.activeElement,ui.tabs[1]);selected(ui,'info');
  assert.equal(ui.key('billbro','ArrowRight').defaultPrevented,false);
  assert.equal(ui.key('billbro','Enter',{shiftKey:true}).defaultPrevented,false);
  ui.key('billbro',' ');ui.key('billbro',' ',{repeat:true});assert.equal(ui.tabs[1].clicks,1);
});


function contextLink(href,owner='gourmen-tabs') {
  const node=new Element('',{tabContextFor:owner});node.tagName='A';node.setAttribute('href',href);return node;
}
function contextField(method='get',owner='gourmen-tabs') {
  const node=new Element('',{tabContextFor:owner});node.tagName='INPUT';node.type='hidden';node.name='tab';
  node.form={method};node.value='stale';return node;
}
test('dependent event links and GET filter follow selection and history without changing other context',()=>{
  const previous=contextLink('/events/12?year=2025&tab=stale&q=a%20b#ratings');
  const next=contextLink('/events/14?tab=stale');
  const filter=contextField();const reset=contextLink('/accounting/?tab=stale#tab-area');
  const ui=harness({bindings:[previous,next,filter,reset]});
  assert.equal(filter.value,'info');
  ui.key('info','ArrowRight');assert.equal(filter.value,'info');
  ui.click('ratings');assert.equal(filter.value,'ratings');
  assert.equal(previous.getAttribute('href'),'/events/12?year=2025&tab=ratings&q=a+b#ratings');
  assert.equal(next.getAttribute('href'),'/events/14?tab=ratings');
  assert.equal(reset.getAttribute('href'),'/accounting/?tab=ratings#tab-area');
  ui.pop('https://gourmen.test/event/1');assert.equal(filter.value,'info');
  ui.pop('https://gourmen.test/event/1?tab=billbro');assert.equal(filter.value,'billbro');
});
test('bindings use server-selected error view and ignore a failed history write',()=>{
  const filter=contextField();
  harness({bindings:[filter],url:'https://gourmen.test/ratings/event/1/rate',selected:'ratings'});
  assert.equal(filter.value,'ratings');
  const link=contextLink('/events/14?tab=info');
  const ui=harness({bindings:[link],historyFailure:true});
  ui.click('billbro');assert.equal(link.getAttribute('href'),'/events/14?tab=info');
});
test('binding is explicit and instance-scoped; POST identities, user fields and foreign URLs stay intact',()=>{
  const foreign=contextLink('https://elsewhere.test/events/1?tab=old');
  const invalid=contextLink('http://[');const script=contextLink('javascript:void(0)');
  const other=contextLink('/events/2?tab=old','other-widget');
  const unmarked=contextLink('/events/3?tab=old');delete unmarked.dataset.tabContextFor;
  const post=contextField('post'),year=contextField(),visible=contextField(),detached=contextField();
  year.name='year';visible.type='text';detached.form=null;
  const nodes=[foreign,invalid,script,other,unmarked,post,year,visible,detached];
  const before=nodes.map(n=>({href:n.getAttribute('href'),value:n.value}));
  const ui=harness({bindings:nodes});ui.click('billbro');
  assert.deepEqual(nodes.map(n=>({href:n.getAttribute('href'),value:n.value})),before);
});
test('server navigation and orphaned widgets never rewrite dependent controls',()=>{
  for(const options of [{force:['info','billbro','ratings']},{keys:['info','ratings'],panelKeys:['info','billbro','ratings'],selected:'billbro'}]) {
    const filter=contextField();const ui=harness({...options,bindings:[filter]});
    ui.click('ratings');assert.equal(filter.value,'stale');
  }
});

test('accounting widget keeps independent list pages locally and reloads changed page context',()=>{
  const query='year=7&journal_page=2&receipts_page=3&konto=6&richtung=out';
  const keys=['uebersicht','journal','belege'];
  const links=Object.fromEntries(keys.map(tab=>[tab,`https://gourmen.test/accounting/?${query}&tab=${tab}#gourmen-tabs`]));
  const ui=harness({url:`https://gourmen.test/accounting/?${query}&tab=journal`,keys,defaultTab:'uebersicht',selected:'journal',links});
  assert.equal(ui.click('belege').defaultPrevented,true);selected(ui,'belege');
  const current=new URL(ui.window.location.href);
  assert.equal(current.searchParams.get('journal_page'),'2');assert.equal(current.searchParams.get('receipts_page'),'3');
  assert.equal(current.searchParams.get('konto'),'6');assert.equal(current.searchParams.get('richtung'),'out');
  assert.ok(ui.panels.every(panel=>panel.inputValue==='Unsaved synthetic input'));
  ui.pop(`https://gourmen.test/accounting/?${query}&tab=journal`);selected(ui,'journal');
  ui.pop(`https://gourmen.test/accounting/?${query.replace('journal_page=2','journal_page=1')}&tab=journal`);
  assert.equal(ui.window.location.reloads,1);
});
