// node render.js <page.html> <W> <H> <outdir> [dsf]  -> outdir/f00000.png … (30 fps, hasta __td.end+0.4 s)
// Salida por defecto 1080p: viewport 1280×720 o 720×1280 con dsf 1.5 = 1920×1080 / 1080×1920.
// Nunca más grande salvo que la persona lo pida.
const {chromium}=require('playwright');const path=require('path'),fs=require('fs');
const [page,w,h,dir,dsf='1.5']=process.argv.slice(2);fs.mkdirSync(dir,{recursive:true});
(async()=>{const b=await chromium.launch();const pg=await b.newPage({viewport:{width:+w,height:+h},deviceScaleFactor:+dsf});
const errs=[];pg.on('pageerror',e=>errs.push(e.message));
await pg.goto('file://'+path.resolve(page));
await pg.evaluate(()=>document.fonts.ready);await pg.waitForTimeout(500);
await pg.evaluate(()=>window.__td.video());
const end=await pg.evaluate(()=>window.__td.end)+0.4, fps=30, n=Math.round(end*fps);
for(let i=0;i<=n;i++){await pg.evaluate(t=>window.__td.seek(t),i/fps);
 await pg.screenshot({path:`${dir}/f${String(i).padStart(5,'0')}.png`});}
console.log(dir,n+1,'frames',errs);await b.close();})();
