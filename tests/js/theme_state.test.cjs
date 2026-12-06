// Original manager, toggle component and early-head script, synthetic DOM/storage/media.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const managerSource=fs.readFileSync('static/js/v2/theme.js','utf8');
const toggleSource=fs.readFileSync('static/js/v2/theme-toggle.js','utf8');
const earlySource=fs.readFileSync('templates/partials/_head_theme_script.html','utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
function fixture({saved=null,dark=false}={}) {
  const storage=new Map(saved===null?[]:[['theme',saved]]),timers=[];
  const node=()=>({attrs:{},events:{},style:{},classList:{add(){},remove(){}},
    setAttribute(k,v){this.attrs[k]=String(v);},getAttribute(k){return this.attrs[k]??null;},
    addEventListener(k,fn){(this.events[k]??=[]).push(fn);},
    dispatchEvent(e){for(const fn of this.events[e.type]??[])fn(e);},remove(){}});
  const html=node(),head=node(),body=node(),meta=[];
  head.appendChild=n=>meta.push(n);body.appendChild=()=>{};
  const buttons=[node(),node()];
  for(const button of buttons){button.light=node();button.dark=node();
    button.querySelector=sel=>sel==='.icon--theme-light'?button.light:button.dark;}
  const document={documentElement:html,head,body,readyState:'complete',createElement:()=>node(),
    querySelector:()=>meta[0]??null,querySelectorAll:()=>buttons};
  const media={matches:dark,addEventListener(kind,fn){this.change=fn;}};
  const window={matchMedia:()=>media};
  const localStorage={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,String(v)),removeItem:k=>storage.delete(k)};
  const context=vm.createContext({window,document,localStorage,console,setTimeout:fn=>timers.push(fn),
    CustomEvent:class {constructor(type,options){this.type=type;Object.assign(this,options);}}});
  vm.runInContext(earlySource,context);const initial=html.getAttribute('data-theme');
  vm.runInContext(managerSource,context);vm.runInContext(toggleSource,context);
  const manager=window.themeManager;
  return {manager,html,buttons,storage,initial,
    system(dark){media.matches=dark;media.change({matches:dark});},
    click(){buttons[0].dispatchEvent({type:'click'});},
    check(theme){
      assert.equal(html.getAttribute('data-theme'),theme);assert.equal(manager.getCurrentTheme(),theme);
      assert.equal(meta[0].getAttribute('content'),theme==='dark'?'#1b232e':'#ffffff');
      for(const b of buttons){assert.equal(b.getAttribute('data-theme-state'),theme);
        assert.equal(b.getAttribute('aria-checked'),theme==='dark'?'true':'false');
        assert.equal(b.getAttribute('aria-label'),`Zu ${theme==='dark'?'Light':'Dark'} Mode wechseln`);
        assert.equal(b.dark.style.display,theme==='dark'?'block':'none');
        assert.equal(b.light.style.display,theme==='dark'?'none':'block');}
    }};
}
test('system change synchronizes actual DOM, both toggles and next manual toggle',()=>{
  const ui=fixture();ui.check('light');ui.system(true);ui.check('dark');
  assert.equal(ui.storage.has('theme'),false);ui.click();ui.check('light');
  assert.equal(ui.storage.get('theme'),'light');ui.system(true);ui.check('light');
});
test('reset to dark system synchronizes controls before next toggle',()=>{
  const ui=fixture({saved:'light',dark:true});ui.check('light');
  ui.manager.resetToSystem();ui.check('dark');assert.equal(ui.storage.has('theme'),false);
  ui.click();ui.check('light');
});
test('initial light default and valid saved selections stay identical to early head and survive reload',()=>{
  for(const saved of [null,'light','dark']) {
    const ui=fixture({saved,dark:true});assert.equal(ui.initial,saved??'light');ui.check(saved??'light');
    ui.click();const chosen=ui.storage.get('theme');fixture({saved:chosen,dark:false}).check(chosen);
  }
});
test('multiple automatic system changes stay synchronized without persisting an override',()=>{
  const ui=fixture();for(const dark of [true,false,true,false]){ui.system(dark);ui.check(dark?'dark':'light');}
  assert.equal(ui.storage.has('theme'),false);
});
test('applied state and invalid DOM fallback are distinct from startup preference',()=>{
  const ui=fixture({saved:'light'});ui.manager.applyTheme('dark',false);ui.check('dark');
  assert.equal(ui.manager.getTheme(),'light');assert.equal(ui.storage.get('theme'),'light');
  ui.html.setAttribute('data-theme','invalid');assert.equal(ui.manager.getCurrentTheme(),'light');
});
