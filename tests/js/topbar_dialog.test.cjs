// Original controller, synthetic mobile viewport/scroll and native dialog presence.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('static/js/v2/topbar-scroll.js','utf8');
test('open native chart dialog pauses topbar movement and closing resumes it',()=>{
  const attrs=new Map(),listeners={};let open=false;
  const body={getAttribute:k=>attrs.get(k),setAttribute:(k,v)=>attrs.set(k,v),removeAttribute:k=>attrs.delete(k)};
  const document={body,querySelector:selector=>selector==='dialog[open]'&&open?{}:null};
  const window={scrollY:100,matchMedia:()=>({matches:true,addEventListener(){}}),
    addEventListener:(kind,fn)=>listeners[kind]=fn,removeEventListener(){},requestAnimationFrame:fn=>fn()};
  vm.runInNewContext(source,{window,document});
  const scroll=y=>{window.scrollY=y;listeners.scroll();};
  open=true;scroll(200);assert.equal(attrs.has('data-topbar-hidden'),false);
  open=false;scroll(240);assert.equal(attrs.get('data-topbar-hidden'),'true');
  open=true;scroll(210);assert.equal(attrs.get('data-topbar-hidden'),'true');
  open=false;scroll(190);assert.equal(attrs.has('data-topbar-hidden'),false);
});
