const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('static/js/v2/public-drawer.js','utf8');
function fixture({desktop=false,legacy=false,initialOpen=false,activeLink=true}={}) {
  const node=()=>({events:{},attrs:{},isConnected:true,visible:true,focuses:0,
    addEventListener(kind,fn){(this.events[kind]??=[]).push(fn);},
    setAttribute(key,value){this.attrs[key]=value;},
    getClientRects(){return this.visible?[{}]:[];},classList:{contains:()=>false},
    focus(){this.focuses++;},
    fire(kind,event={}){for(const fn of this.events[kind]??[])fn(event);}});
  const btn=node(),dialog=node(),close=node(),link=node(),active=node(),first=node();
  active.classList.contains=key=>activeLink&&key==='pill-tabs__tab--active';
  dialog.open=initialOpen;dialog.opens=0;dialog.closes=0;
  dialog.showModal=()=>{dialog.open=true;dialog.opens++;};
  dialog.close=()=>{dialog.open=false;dialog.closes++;}; // Native close event is asynchronous.
  dialog.querySelectorAll=selector=>selector==='[data-drawer-close]'?[close]:selector==='.public-drawer__link'?[link]:[];
  const media={matches:desktop};let change;
  if(legacy)media.addListener=fn=>change=fn;
  else media.addEventListener=(kind,fn)=>{assert.equal(kind,'change');change=fn;};
  const document={getElementById:id=>id==='public-nav-drawer'?dialog:btn,
    querySelector:selector=>selector.includes('pill-tabs__tab--active')?(active.visible?active:null):first,
    querySelectorAll:()=>[first,active]};
  const window={matchMedia:query=>{assert.equal(query,'(min-width: 1024px)');return media;}};
  function resize(value){media.matches=value;btn.visible=!value;active.visible=value;first.visible=value;change?.({matches:value});}
  btn.visible=!desktop;active.visible=desktop;first.visible=desktop;
  vm.runInNewContext(source,{window,document});
  return {btn,dialog,close,link,active,first,resize};
}
test('desktop transition closes native modal, clears expanded and focuses visible active navigation',()=>{
  const ui=fixture();ui.btn.fire('click');assert.equal(ui.dialog.open,true);
  assert.equal(ui.btn.attrs['aria-expanded'],'true');
  ui.resize(true);
  assert.equal(ui.dialog.open,false);assert.equal(ui.dialog.closes,1);
  assert.equal(ui.btn.attrs['aria-expanded'],'false');
  assert.equal(ui.btn.focuses,0);assert.equal(ui.active.focuses,1);
  ui.resize(false);assert.equal(ui.dialog.open,false);assert.equal(ui.btn.focuses,0);
});
test('closed drawer does not steal resize focus or open at desktop, including initial state and legacy listener',()=>{
  for(const legacy of [false,true]) {
    const ui=fixture({desktop:true,legacy});
    ui.btn.fire('click');assert.equal(ui.dialog.opens,0);assert.equal(ui.dialog.open,false);
    ui.resize(false);ui.resize(true);assert.equal(ui.active.focuses+ui.first.focuses+ui.btn.focuses,0);
    ui.resize(false);ui.btn.fire('click');ui.resize(true);assert.equal(ui.dialog.open,false);
  }
  const restored=fixture({desktop:true,initialOpen:true});assert.equal(restored.dialog.open,false);
});
test('mobile Escape, close, backdrop and native link share close and visible trigger return',()=>{
  for(const method of ['escape','close','backdrop','link']) {
    const ui=fixture();ui.btn.fire('click');let prevented=false;
    if(method==='escape')ui.dialog.fire('cancel',{preventDefault(){prevented=true;}});
    if(method==='close')ui.close.fire('click');
    if(method==='backdrop')ui.dialog.fire('click',{target:ui.dialog});
    if(method==='link')ui.link.fire('click',{ctrlKey:true,preventDefault(){throw Error('Link navigation must stay native');}});
    assert.equal(ui.dialog.open,false,method);assert.equal(ui.btn.attrs['aria-expanded'],'false');
    assert.equal(ui.btn.focuses,1,method);assert.equal(prevented,method==='escape');
    ui.close.fire('click');assert.equal(ui.dialog.closes,1);assert.equal(ui.btn.focuses,1);
  }
});
test('fallback uses first visible desktop link and stale native close cannot reset reopened expanded state',()=>{
  const fallback=fixture({activeLink:false});fallback.btn.fire('click');fallback.resize(true);
  assert.equal(fallback.first.focuses,1);assert.equal(fallback.active.focuses,0);
  const ui=fixture();ui.btn.fire('click');ui.close.fire('click');
  ui.btn.fire('click');ui.dialog.fire('close');
  assert.equal(ui.dialog.open,true);assert.equal(ui.btn.attrs['aria-expanded'],'true');
});
test('showModal failure and external native close leave accurate expanded state',()=>{
  const ui=fixture();ui.dialog.showModal=()=>{throw Error('Synthetic open failure');};
  ui.btn.fire('click');assert.equal(ui.dialog.open,false);assert.equal(ui.btn.attrs['aria-expanded'],'false');
  ui.dialog.open=true;ui.dialog.fire('close');assert.equal(ui.btn.attrs['aria-expanded'],'true');
  ui.dialog.open=false;ui.dialog.fire('close');assert.equal(ui.btn.attrs['aria-expanded'],'false');
});
