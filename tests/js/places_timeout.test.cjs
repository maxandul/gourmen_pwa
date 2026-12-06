const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
for(const path of ['templates/admin/create_event.html','templates/events/edit.html']) {
  function fixture() {
    const nodes={};let next=0;const timers=new Map();
    const node=()=>({style:{},innerHTML:'',textContent:'',value:'',children:[],
      appendChild(child){this.children.push(child);},addEventListener(){},setAttribute(){}});
    for(const id of ['places-loading','places-results','places-details','place_id','place_name','place_lat','place_lng','place_price_level'])nodes[id]=node();
    nodes.place_id.value='saved-id';nodes.place_name.value='Saved name';
    const input=node();input.value='Cafe';const website=node();website.value='https://saved.example.test';
    const document={getElementById:id=>nodes[id]||null,
      querySelector:selector=>selector.includes('restaurant')?input:website,
      createElement:node,addEventListener(){}};
    let transport;const calls=[];
    const context=vm.createContext({document,console:{log(){},warn(){},error(){}},window:{},AbortController,
      fetch:(url,options)=>{calls.push({url,options});return transport(url,options);},
      setTimeout(fn,ms){timers.set(++next,{fn,ms});return next;},clearTimeout(id){timers.delete(id);}});
    const script=fs.readFileSync(path,'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
    vm.runInContext(script+'\nglobalThis.Controller=PlacesAutocomplete;',context);
    const controller=Object.create(context.Controller.prototype);controller.sessionToken='synthetic';
    controller.selectedPlace={place_id:'selected/id'};controller.showSuccessMessage=()=>{};
    return {controller,input,website,nodes,calls,timers,
      fetch(fn){transport=fn;},
      timer(ms){const found=[...timers.entries()].find(([,task])=>task.ms===ms);assert.ok(found);timers.delete(found[0]);found[1].fn();}};
  }
  const ok=value=>Promise.resolve({ok:true,json:async()=>value});
  test(path+': HTTP failure differs from empty results and does not change manual fields',async()=>{
    const ui=fixture();ui.fetch(async()=>({ok:false,status:503}));
    await ui.controller.searchPlaces('Cafe');
    assert.match(ui.nodes['places-results'].innerHTML,/nicht verfügbar.*manuell/);
    assert.equal(ui.input.value,'Cafe');assert.equal(ui.nodes.place_id.value,'saved-id');
    assert.equal(ui.nodes['places-loading'].style.display,'none');assert.equal(ui.timers.size,0);
    ui.fetch(()=>ok([]));await ui.controller.searchPlaces('Cafe');
    assert.match(ui.nodes['places-results'].innerHTML,/Keine Restaurants gefunden/);
    assert.equal(ui.calls[0].options.headers.Accept,'application/json');
  });
  for(const bad of ['invalid_json','invalid_shape'])test(path+': '+bad+' is visible as service failure',async()=>{
    const ui=fixture();ui.fetch(()=>bad==='invalid_json'?Promise.resolve({ok:true,json:async()=>{throw Error('synthetic');}}):ok({error:'bad'}));
    await ui.controller.searchPlaces('Cafe');assert.match(ui.nodes['places-results'].innerHTML,/nicht verfügbar/);
    assert.equal(ui.timers.size,0);assert.equal(ui.input.value,'Cafe');
  });
  for(const phase of ['fetch','body'])test(path+': twelve-second abort covers '+phase+' and permits retry',async()=>{
    const ui=fixture();ui.fetch((url,{signal})=>{
      const stalled=new Promise((resolve,reject)=>signal.addEventListener('abort',()=>reject(Error('aborted'))));
      return phase==='fetch'?stalled:Promise.resolve({ok:true,json:()=>stalled});
    });
    const pending=ui.controller.searchPlaces('Cafe');ui.timer(12000);await pending;
    assert.equal(ui.calls[0].options.signal.aborted,true);
    assert.match(ui.nodes['places-results'].innerHTML,/nicht verfügbar.*manuell/);
    assert.equal(ui.nodes['places-loading'].style.display,'none');
    ui.fetch(()=>ok([]));await ui.controller.searchPlaces('Cafe');
    assert.match(ui.nodes['places-results'].innerHTML,/Keine Restaurants gefunden/);
  });
  test(path+': failed details retain original fields; retry uses real fill and preserves zeroes',async()=>{
    const ui=fixture();ui.fetch(async()=>({ok:false,status:504}));
    await ui.controller.savePlaceDetails();
    assert.equal(ui.nodes.place_id.value,'saved-id');assert.equal(ui.website.value,'https://saved.example.test');
    assert.match(ui.nodes['places-results'].innerHTML,/Ortsdetails.*manuell/);
    ui.fetch(()=>ok({place_id:'new-id',name:'New Cafe',website:'https://new.example.test',geometry:{location:{lat:0,lng:0}},price_level:0}));
    await ui.controller.savePlaceDetails();
    assert.equal(ui.nodes.place_id.value,'new-id');assert.equal(ui.input.value,'New Cafe');
    assert.equal(ui.nodes.place_lat.value,0);assert.equal(ui.nodes.place_price_level.value,0);
    assert.match(ui.calls[0].url,/place_id=selected%2Fid/);assert.equal(ui.timers.size,0);
  });
  test(path+': old search failure cannot replace a newer result or hide its loading state',async()=>{
    const ui=fixture();let oldReject,newResolve;
    ui.fetch(()=>new Promise((resolve,reject)=>{oldReject=reject;}));
    const old=ui.controller.searchPlaces('Cafe');ui.input.value='New Cafe';
    ui.fetch(()=>new Promise(resolve=>{newResolve=resolve;}));
    const recent=ui.controller.searchPlaces('New Cafe');oldReject(Error('synthetic'));await old;
    assert.equal(ui.nodes['places-results'].innerHTML,'');
    assert.equal(ui.nodes['places-loading'].style.display,'block');
    newResolve({ok:true,json:async()=>[]});await recent;
    assert.match(ui.nodes['places-results'].innerHTML,/Keine Restaurants gefunden/);
  });
  test(path+': changed input discards late search and details without overwriting the form',async()=>{
    const ui=fixture();let release;
    ui.fetch(()=>new Promise(resolve=>{release=resolve;}));
    const search=ui.controller.searchPlaces('Cafe');ui.input.value='Manual';
    release({ok:true,json:async()=>[]});await search;
    assert.equal(ui.nodes['places-results'].innerHTML,'');
    const details=ui.controller.savePlaceDetails();ui.input.value='Another manual value';
    release({ok:true,json:async()=>({name:'Late Cafe',place_id:'late'})});await details;
    assert.equal(ui.input.value,'Another manual value');assert.equal(ui.nodes.place_id.value,'saved-id');
  });
}
