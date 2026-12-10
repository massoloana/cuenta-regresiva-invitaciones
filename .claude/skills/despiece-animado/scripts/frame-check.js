// node frame-check.js <page.html> <W> <H>  -> instantes (cada 0.05 s) en que alguna pieza sale del encuadre
const {chromium}=require('playwright');const path=require('path');
const [page,w,h]=process.argv.slice(2);
(async()=>{const b=await chromium.launch();const pg=await b.newPage({viewport:{width:+w,height:+h}});
const errs=[];pg.on('pageerror',e=>errs.push(e.message));
await pg.goto('file://'+path.resolve(page));await pg.waitForTimeout(400);
await pg.evaluate(()=>window.__td.video());
const r=await pg.evaluate(()=>{const out=[];const gs=[...document.querySelectorAll('#under>g,#over>g,#base')];
  for(let t=0;t<=window.__td.end;t+=.05){window.__td.seek(t);let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;
    gs.forEach(g=>{if(g.getAttribute('display')==='none'||!g.firstChild)return;if(g.querySelector('[fill="#272727"]'))return;const b=g.getBoundingClientRect();if(!b.width)return;x0=Math.min(x0,b.left);y0=Math.min(y0,b.top);x1=Math.max(x1,b.right);y1=Math.max(y1,b.bottom);});
    const over=Math.max(-x0,-y0,x1-innerWidth,y1-innerHeight);if(over>0)out.push(t.toFixed(2)+':'+over.toFixed(0));}
  return out;});
console.log(w+'x'+h,r.length?r.join(' '):'all in frame',errs);await b.close();})();
