// Optional local Chromium probe. First export synthetic responses with test_shell_layout.py
// --basetemp=<directory>, then: node tests/browser/shell_layout.cjs <directory> [report.json]
// Requires an available Playwright installation and Chromium; never starts the application.
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const root=path.resolve(__dirname,'../..');
const directory=process.argv[2];
assert.ok(directory,'Pass the synthetic pytest response directory');
function collect(dir) {
  return fs.readdirSync(dir,{withFileTypes:true}).flatMap(entry=>{
    const file=path.join(dir,entry.name);
    return entry.isSymbolicLink()?[]:entry.isDirectory()?collect(file):file.endsWith('.html')?[file]:[];
  });
}
(async()=>{
  const files=collect(directory);
  assert.equal(files.length,7,'Expected exactly seven synthetic shell responses');
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',headless:true,args:['--no-sandbox']});
  const results=[];
  try {
    const context=await browser.newContext({javaScriptEnabled:false,reducedMotion:'reduce'});
    await context.route('**/*',async route=>{
      const url=new URL(route.request().url());
      const file=path.resolve(root,'.'+decodeURIComponent(url.pathname));
      if(url.origin==='https://audit.invalid' && file.startsWith(root+'/static/') && fs.existsSync(file) && fs.statSync(file).isFile()) {
        const type=file.endsWith('.css')?'text/css':file.endsWith('.svg')?'image/svg+xml':undefined;
        await route.fulfill({path:file,contentType:type});
      } else await route.abort();
    });
    const page=await context.newPage();
    for(const file of files) {
      const scenario=path.basename(file,'.html');
      // No application JS, requests or serviceworker; only original local styles/images.
      const html=fs.readFileSync(file,'utf8').replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi,'')
        .replace('<head>','<head><base href="https://audit.invalid/">');
      for(const theme of ['light','dark']) {
        for(const width of [390,640,1023,1024,1100,1280,1365,1440,1920]) {
          await page.setViewportSize({width,height:900});
          await page.setContent(html,{waitUntil:'load'});
          await page.evaluate(theme=>{
            document.documentElement.dataset.theme=theme;
            // Reserve real scrollbar space even on overlay-scrollbar environments.
            document.documentElement.style.scrollbarGutter='stable';
            document.documentElement.style.overflowY='scroll';
          },theme);
          const geometry=await page.evaluate(()=>{
            const box=node=>{const r=node.getBoundingClientRect();return {left:r.left,right:r.right,width:r.width};};
            const main=document.querySelector('main.main-content');
            const sidebar=document.querySelector('.sidebar');
            const visibleSidebar=sidebar&&getComputedStyle(sidebar).display!=='none';
            const body=document.body;
            const controls=[...main.querySelectorAll('.event-detail-nav__next, #year-select, form button[type="submit"]')]
              .filter(node=>node.getClientRects().length && !node.closest('[hidden],details:not([open])'))
              .map(node=>box(node));
            return {main:box(main),body:box(body),sidebar:visibleSidebar?box(sidebar):null,
              viewport:document.documentElement.clientWidth,controls};
          });
          const label=`${scenario}/${theme}/${width}`;
          assert.ok(geometry.main.left>=geometry.body.left-1,label+' starts outside body');
          assert.ok(geometry.main.right<=geometry.body.right+1,label+' right content clipped: '+JSON.stringify(geometry));
          if(geometry.sidebar) assert.ok(geometry.main.left>=geometry.sidebar.right-1,label+' overlaps sidebar');
          else assert.ok(Math.abs((geometry.main.left-geometry.body.left)-(geometry.body.right-geometry.main.right))<2,label+' unbalanced sidebar-free margins');
          for(const control of geometry.controls) {
            assert.ok(control.left>=geometry.main.left-1&&control.right<=geometry.main.right+1,label+' unreachable control');
          }
          results.push({scenario,theme,width,...geometry});
        }
      }
    }
    console.log(`${results.length} offline Chromium shell scenarios passed (${await browser.version()}).`);
    if(process.argv[3]) fs.writeFileSync(process.argv[3],JSON.stringify(results,null,2)+'\n');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
