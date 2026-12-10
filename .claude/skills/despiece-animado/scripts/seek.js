// node seek.js <page.html> <W> <H> <prefijo> t1 t2 …  -> prefijo-t.png por instante, para revisar cuadros sueltos
const {chromium}=require('playwright');const path=require('path');
const [page,w,h,name,...ts]=process.argv.slice(2);
(async()=>{const b=await chromium.launch();const pg=await b.newPage({viewport:{width:+w,height:+h}});
const errs=[];pg.on('pageerror',e=>errs.push(e.message));
await pg.goto('file://'+path.resolve(page));await pg.evaluate(()=>document.fonts.ready);await pg.waitForTimeout(300);
for(const t of ts){await pg.evaluate(t=>window.__td.seek(+t),t);await pg.screenshot({path:`${name}-${t}.png`});}
console.log(name,errs);await b.close();})();
