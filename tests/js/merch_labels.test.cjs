// Original dynamic render/add functions; synthetic DOM/catalog; inline listener setup is excluded from the rendering probe.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
for(const family of ['shop','edit']) {
  test(`${family}: labels match distinct controls after removal gaps and across articles`,()=>{
    const containers={};
    const container=()=>({rows:[{dataset:{rowIndex:'0'}},{dataset:{rowIndex:'2'}}],
      querySelectorAll(){return this.rows;},appendChild(row){this.rows.push(row);}});
    containers.variants_container_7=container();containers.variants_container_8=container();
    const document={addEventListener(){},getElementById:id=>containers[id],
      createElement:()=>({dataset:{},querySelector:()=>null,querySelectorAll:()=>[]})};
    const context=vm.createContext({document,console,variantsData:{7:{availableColors:['Blue']},8:{availableColors:['Blue']}},
      updateOrderSummary(){},updateSummary(){},attachEventListenersToRow(){}});
    const source=fs.readFileSync(`static/js/v2/merch-order${family==='edit'?'-edit':''}.js`,'utf8');
    vm.runInContext(source.replace(/\}\)\(\);\s*$/,'globalThis.addVariantRow=addVariantRow;})();'),context);
    const catalog={7:{colors:['Blue']},8:{colors:['Blue']}};
    for(const article of [7,7,8])context.addVariantRow(article,catalog);
    assert.equal(containers.variants_container_7.rows[2].dataset.rowIndex,3);
    assert.equal(containers.variants_container_7.rows[3].dataset.rowIndex,4);
    const ids=[];
    for(const [cid,c] of Object.entries(containers)) {
      for(const row of c.rows.slice(2)) {
        const html=row.innerHTML;
        for(const key of ['color','size','quantity']) {
          const expected=`merch-${key}-${cid.split('_').at(-1)}-${row.dataset.rowIndex}`;
          assert.equal((html.match(new RegExp(`id="${expected}"`,'g'))??[]).length,1);
          assert.equal((html.match(new RegExp(`for="${expected}"`,'g'))??[]).length,1);
          assert.ok(html.includes(`name="${key}_${cid.split('_').at(-1)}[]"`));ids.push(expected);
        }
      }
    }
    assert.equal(new Set(ids).size,ids.length);
  });
}
