const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('static/js/v2/disclosures.js','utf8');
const selector='details[data-disclosure-key]';
class Node {
  constructor(tag,attrs={}){this.tag=tag;this.attrs=attrs;this.children=[];this.listeners={};this.open='open' in attrs;this.value='Unsaved synthetic input';}
  get dataset(){return {disclosureKey:this.attrs['data-disclosure-key']};}
  append(node){node.parent=this;this.children.push(node);return node;}
  matches(s){return s===selector?this.tag==='details'&&this.hasAttribute('data-disclosure-key'):
    s==='form[data-disclosure-close]'?this.tag==='form'&&this.hasAttribute('data-disclosure-close'):
    s==='a[data-disclosure-close]'?this.tag==='a'&&this.hasAttribute('data-disclosure-close'):false;}
  closest(s){return this.matches(s)?this:this.parent?.closest(s)??null;}
  querySelectorAll(s){return this.children.flatMap(n=>[...(n.matches(s)?[n]:[]),...n.querySelectorAll(s)]);}
  getAttribute(key){return this.attrs[key]??null;}
  hasAttribute(key){return Object.hasOwn(this.attrs,key);}
  addEventListener(type,fn){(this.listeners[type]??=[]).push(fn);}
  fire(type,extra={}){
    const event={target:this,button:0,defaultPrevented:false,preventDefault(){this.defaultPrevented=true;},...extra};
    for(let node=this;node;node=type==='toggle'?null:node.parent){for(const fn of node.listeners[type]??[])fn(event);}
    return event;
  }
}
function harness({state={},getFailure=false,setFailure=false,propertyFailure=false,loading=false,initialOpen=false}={}){
  const document=new Node('document');document.readyState=loading?'loading':'complete';
  const details=document.append(new Node('details',{'data-disclosure-key':'existing-key',...(initialOpen?{open:''}:{})}));
  const form=details.append(new Node('form',{'data-disclosure-close':'',method:'GET'}));
  const link=form.append(new Node('a',{'data-disclosure-close':'',href:'/events/?tab=archiv#list'}));
  const icon=link.append(new Node('svg'));
  const input=form.append(new Node('input'));
  const writes=[];const data={...state};const window=new Node('window');
  Object.defineProperty(window,'sessionStorage',{get(){if(propertyFailure)throw Error('Denied storage getter');return {
    getItem(key){if(getFailure)throw Error('Denied read');return data[key]??null;},
    setItem(key,value){if(setFailure)throw Error('Quota exceeded');writes.push([key,value]);data[key]=value;}
  };}});
  vm.runInNewContext(source,{document,window});
  return {document,window,details,form,link,icon,input,writes,data,init:root=>window.GourmenDisclosures.init(root)};
}
for(const [value,expected] of [['1',true],['0',false],['bad',false],[undefined,false]])test(`restores existing 1/0 contract: ${value}`,()=>{
  const h=harness({state:{'existing-key':value}});assert.equal(h.details.open,expected);assert.deepEqual(h.writes,[]);
});
test('markup default open survives absent/invalid state',()=>{
  for(const value of [undefined,'bad'])assert.equal(harness({initialOpen:true,state:{'existing-key':value}}).details.open,true);
});
for(const failure of ['getFailure','setFailure','propertyFailure'])test(`storage ${failure} cannot disable native disclosure or actions`,()=>{
  const h=harness({[failure]:true});h.details.open=true;h.details.fire('toggle');
  assert.equal(h.link.fire('click').defaultPrevented,false);assert.equal(h.details.open,false);
  h.details.open=true;assert.equal(h.form.fire('submit').defaultPrevented,false);assert.equal(h.details.open,false);
});
test('toggle persists only existing key with boolean value, never input',()=>{
  const h=harness();h.details.open=true;h.details.fire('toggle');h.details.open=false;h.details.fire('toggle');
  assert.deepEqual(h.writes,[['existing-key','1'],['existing-key','0']]);assert.equal(h.input.value,'Unsaved synthetic input');
});
test('GET submits close synchronously before native unload and preserve form values/actions',()=>{
  const h=harness({initialOpen:true});const attrs={...h.form.attrs};const event=h.form.fire('submit');
  assert.equal(h.details.open,false);assert.equal(event.defaultPrevented,false);assert.deepEqual(h.writes,[['existing-key','0']]);
  assert.deepEqual(h.form.attrs,attrs);assert.equal(h.input.value,'Unsaved synthetic input');
});
for(const method of ['get','GET',undefined])test(`GET method ${method} collapses`,()=>{
  const h=harness({initialOpen:true});if(method===undefined)delete h.form.attrs.method;else h.form.attrs.method=method;
  h.form.fire('submit');assert.equal(h.details.open,false);
});
for(const method of ['POST','post','dialog'])test(`non-filter ${method} retains open editing context`,()=>{
  const h=harness({initialOpen:true});h.form.attrs.method=method;h.form.fire('submit');assert.equal(h.details.open,true);assert.deepEqual(h.writes,[]);
});
test('cancelled submit and unmarked form stay open',()=>{
  const h=harness({initialOpen:true});h.form.fire('submit',{defaultPrevented:true});assert.equal(h.details.open,true);
  delete h.form.attrs['data-disclosure-close'];h.form.fire('submit');assert.equal(h.details.open,true);assert.deepEqual(h.writes,[]);
});
test('ordinary reset/action activation through SVG closes without preventing navigation',()=>{
  const h=harness({initialOpen:true});const href=h.link.attrs.href;assert.equal(h.icon.fire('click').defaultPrevented,false);
  assert.equal(h.details.open,false);assert.equal(h.link.attrs.href,href);assert.deepEqual(h.writes,[['existing-key','0']]);
});
for(const changes of [{ctrlKey:true},{metaKey:true},{shiftKey:true},{altKey:true},{button:1},{button:2},{defaultPrevented:true}])test(`modified/cancelled link ${JSON.stringify(changes)} stays native`,()=>{
  const h=harness({initialOpen:true});h.link.fire('click',changes);assert.equal(h.details.open,true);assert.deepEqual(h.writes,[]);
});
for(const attrs of [{target:'_blank'},{target:'elsewhere'},{download:''},{href:undefined},{'data-disclosure-close':undefined}])test(`excluded link ${JSON.stringify(attrs)} retains context`,()=>{
  const h=harness({initialOpen:true});for(const [key,value] of Object.entries(attrs)){if(value===undefined)delete h.link.attrs[key];else h.link.attrs[key]=value;}
  h.link.fire('click');assert.equal(h.details.open,true);assert.deepEqual(h.writes,[]);
});
test('explicit self target and keyboard synthetic click keep normal activation',()=>{
  const h=harness({initialOpen:true});h.link.attrs.target='_SELF';h.link.fire('click',{detail:0});assert.equal(h.details.open,false);
});
test('native summary and unmarked links do not get custom activation',()=>{
  const h=harness({initialOpen:true});const summary=h.details.append(new Node('summary'));
  assert.equal(summary.fire('click').defaultPrevented,false);assert.equal(h.details.open,true);assert.deepEqual(h.writes,[]);
});
test('init is idempotent and never restores over unsaved interaction',()=>{
  const h=harness();h.details.open=true;h.init(h.document);h.init(h.details);
  assert.equal(h.details.open,true);assert.equal(h.details.listeners.toggle.length,1);h.link.fire('click');assert.equal(h.writes.length,1);
});
test('new descendants use delegation and new root details can be initialized repeatedly',()=>{
  const h=harness();const fresh=h.details.append(new Node('a',{'data-disclosure-close':'',href:'/new'}));
  h.details.open=true;fresh.fire('click');assert.equal(h.details.open,false);
  const next=h.document.append(new Node('details',{'data-disclosure-key':'second',open:''}));
  const form=next.append(new Node('form',{'data-disclosure-close':'',method:'GET'}));h.init(next);h.init(next);
  form.fire('submit');assert.deepEqual(h.writes.at(-1),['second','0']);assert.equal(next.listeners.submit.length,1);
});
test('nested managed instances close only their own owner',()=>{
  const h=harness({initialOpen:true});const child=h.details.append(new Node('details',{'data-disclosure-key':'child',open:''}));
  const link=child.append(new Node('a',{'data-disclosure-close':'',href:'/child'}));h.init(child);link.fire('click');
  assert.equal(child.open,false);assert.equal(h.details.open,true);assert.deepEqual(h.writes,[['child','0']]);
});
test('unmanaged/empty-key details receive no behavior',()=>{
  const h=harness();for(const attrs of [{},{'data-disclosure-key':''}]){
    const n=h.document.append(new Node('details',attrs));h.init(h.document);assert.deepEqual(n.listeners,{});
  }
});
test('DOMContentLoaded init works once when loaded while parsing',()=>{
  const h=harness({loading:true,state:{'existing-key':'1'}});assert.equal(h.details.listeners.toggle,undefined);
  h.document.fire('DOMContentLoaded');assert.equal(h.details.open,true);h.init(h.document);assert.equal(h.details.listeners.toggle.length,1);
});
test('bfcache pageshow restores latest state without replacing form values or initial default',()=>{
  const h=harness({initialOpen:true});h.data['existing-key']='0';h.window.fire('pageshow',{persisted:false});assert.equal(h.details.open,true);
  h.window.fire('pageshow',{persisted:true});assert.equal(h.details.open,false);delete h.data['existing-key'];
  h.window.fire('pageshow',{persisted:true});assert.equal(h.details.open,true);assert.equal(h.input.value,'Unsaved synthetic input');assert.deepEqual(h.writes,[]);
});

test('bfcache with denied reads preserves current native editing state',()=>{
  const h=harness({getFailure:true});h.details.open=true;h.window.fire('pageshow',{persisted:true});
  assert.equal(h.details.open,true);assert.equal(h.input.value,'Unsaved synthetic input');
});
