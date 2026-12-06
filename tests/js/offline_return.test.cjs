// Original inline offline controller from both retained sources; no network/browser.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
for(const path of ['static/offline.html','templates/offline.html']) {
  function fixture(online) {
    const source=fs.readFileSync(path,'utf8');
    const scripts=[...source.matchAll(/<script>([\s\S]*?)<\/script>/g)];
    const events={},tasks=[],nodes={'connection-status':{textContent:''},'last-sync':{textContent:''}};
    const original='https://audit.invalid/events/123/edit?tab=details#form';
    const location={href:original,reloads:0,reload(){this.reloads++;}};
    const navigator={onLine:online};
    const context=vm.createContext({navigator,document:{getElementById:id=>nodes[id]},
      window:{location,addEventListener:(name,fn)=>events[name]=fn},Date,
      setTimeout(fn){tasks.push(fn);},setInterval(fn){tasks.push(fn);}});
    vm.runInContext(scripts.at(-1)[1],context);
    return {source,nodes,location,original,tasks,
      transition(value){navigator.onLine=value;events[value?'online':'offline']();},
      retry(){const action=source.match(/<button[^>]*onclick="([^"]+)"[^>]*>Erneut laden/);assert.ok(action);vm.runInContext(action[1],context);}};
  }
  for(const online of [true,false])test(path+': initial network state never navigates or invents sync',()=>{
    const ui=fixture(online);
    assert.equal(ui.tasks.length,0);
    assert.equal(ui.location.href,ui.original);assert.equal(ui.location.reloads,0);
    assert.match(ui.nodes['connection-status'].textContent,online?/Netzwerk verfügbar/:/Keine Netzwerkverbindung/);
    assert.doesNotMatch(ui.source,/Zuletzt gecachte Seiten|id="last-sync"/);
    assert.match(ui.source,/bestätigt nicht, dass die App erreichbar ist/);
  });
  test(path+': repeated network transitions retain target until explicit retry',()=>{
    const ui=fixture(false);
    for(const online of [true,true,false,true,false])ui.transition(online);
    for(const task of ui.tasks)task();
    assert.equal(ui.location.href,ui.original);assert.equal(ui.location.reloads,0);
    ui.retry();assert.equal(ui.location.reloads,1);assert.equal(ui.location.href,ui.original);
    assert.match(ui.source,/<a class="btn btn--outline" href="\/">Startseite<\/a>/);
  });
}
