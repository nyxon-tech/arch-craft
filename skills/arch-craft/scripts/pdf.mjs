// node pdf.mjs in.html out.pdf widthMm heightMm [pngScale]   one PNG per .sh element when pngScale is given
import fs from 'node:fs';import path from 'node:path';import {pathToFileURL} from 'node:url';import {open} from './chrome.mjs';
const [I,O,w,h,png]=process.argv.slice(2);if(!h){console.error('usage: node pdf.mjs in.html out.pdf widthMm heightMm [pngScale]');process.exit(2)}
const c=await open(pathToFileURL(path.resolve(I)).href,{log:console.error});let code=0;
try{
 await c.ev('new Promise(r=>document.readyState=="complete"?r():addEventListener("load",r))');
 const bad=await c.ev('document.fonts.ready.then(()=>Promise.all([...document.images].map(i=>i.decode().then(()=>null,()=>i.getAttribute("src").slice(0,120))))).then(a=>a.filter(Boolean))');
 if(bad.length){console.error('images that did not load: '+bad.join(', '));code=1}
 if(png){const W=Math.round(w*96/25.4),H=Math.round(h*96/25.4),n=await c.ev('document.querySelectorAll(".sh").length||1');await c.send('Emulation.setDeviceMetricsOverride',{width:W,height:H,deviceScaleFactor:+png,mobile:false});
  for(let i=0;i<n;i++){const[x,y,a,b]=await c.ev(`(()=>{const b=(document.querySelectorAll(".sh")[${i}]||document.body).getBoundingClientRect();return[b.x+scrollX,b.y+scrollY,b.width,b.height]})()`);const s=await c.send('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x,y,width:a,height:b,scale:1}});fs.writeFileSync(O.replace(/\.pdf$/,`_${i+1}.png`),Buffer.from(s.data,'base64'))}}
 const p=await c.send('Page.printToPDF',{printBackground:true,preferCSSPageSize:true,paperWidth:w/25.4,paperHeight:h/25.4,marginTop:0,marginBottom:0,marginLeft:0,marginRight:0});
 fs.writeFileSync(O,Buffer.from(p.data,'base64'));console.log(O,Math.round(fs.statSync(O).size/1024)+' KB')
}catch(e){console.error(e.message);code=1}
await c.close();process.exit(code);
