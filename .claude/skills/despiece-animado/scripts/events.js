// node events.js <page.html> <events.json>  -> exporta window.__td.events() para la banda sonora
const {chromium}=require('playwright');const path=require('path');
const [page,out]=process.argv.slice(2);
(async()=>{const b=await chromium.launch();const pg=await b.newPage({viewport:{width:1100,height:950}});
await pg.goto('file://'+path.resolve(page));
const ev=await pg.evaluate(()=>window.__td.events());
require('fs').writeFileSync(out,JSON.stringify(ev,null,1));
console.log(JSON.stringify(ev.T),ev.parts.length,'piezas',ev.labels.length,'nombres');await b.close();})();
