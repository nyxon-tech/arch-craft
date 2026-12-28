#!/usr/bin/env node
// 3D studio: turns project.json into stills, a film or model files.
//   studio.mjs info   project.json              shots, their middle times, speed per frame
//   studio.mjs stills project.json [t1 t2 ...]  frames of the film at those seconds (default: middle of every shot)
//   studio.mjs views  project.json              the named "views" at high quality
//   studio.mjs film   project.json              film.mp4 (H.264)
//   studio.mjs export project.json              model.glb, model.obj + mtl + textures
// options: --out DIR --size 1920x1080 --samples 16 --fps 30 --workers 1 --mbps 14
import http from 'node:http';import fs from 'node:fs';import path from 'node:path';import {spawnSync} from 'node:child_process';import {fileURLToPath} from 'node:url';import {open,sleep} from './chrome.mjs';
const here=path.dirname(fileURLToPath(import.meta.url)),skill=path.resolve(here,'..'),A=process.argv.slice(2),O={},P=[];for(let i=0;i<A.length;i++)A[i].startsWith('--')?O[A[i].slice(2)]=A[++i]:P.push(A[i]);
const[mode,proj,...times]=P;if(!['info','stills','views','film','export'].includes(mode)||!proj){console.error(fs.readFileSync(fileURLToPath(import.meta.url),'utf8').split('\n').slice(1,9).join('\n').replace(/^\/\/ ?/gm,''));process.exit(2)}
if(!fs.existsSync(path.join(skill,'node_modules/three'))){console.error(`Missing packages. Run: npm install --prefix "${skill}"`);process.exit(2)}
const out=path.resolve(O.out||path.join(path.dirname(proj),'out'));fs.mkdirSync(out,{recursive:true});const[W,H]=(O.size||(mode=='views'?'2560x1440':'1920x1080')).split('x').map(Number),fps=+(O.fps||30),ns=+(O.samples||(mode=='views'?64:mode=='film'?16:24));
const py=[process.env.PYTHON,'python3','python','py'].filter(Boolean).find(p=>{const r=spawnSync(p,['-c','import shapely,ezdxf'],{stdio:'ignore'});return r.status===0});if(!py){console.error('Python with shapely and ezdxf was not found. Install: python -m pip install shapely ezdxf (or set PYTHON).');process.exit(2)}
const r0=spawnSync(py,[path.join(here,'arch.py'),'scene',proj,'--out',out],{encoding:'utf8'});if(r0.status){console.error(r0.stderr);process.exit(1)}
const mt={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.ttf':'font/ttf'},chunks=[];let dc;
const srv=http.createServer((q,r)=>{const u=new URL(q.url,'http://x'),body=f=>{const b=[];q.on('data',d=>b.push(d));q.on('end',()=>{f(Buffer.concat(b));r.end()})};
 if(q.method=='POST'&&u.pathname=='/save')return body(b=>{const f=path.join(out,u.searchParams.get('name'));if(!f.startsWith(out+path.sep))return;fs.mkdirSync(path.dirname(f),{recursive:true});fs.writeFileSync(f,b)});
 if(q.method=='POST'&&u.pathname=='/chunk')return body(b=>{if(q.headers['x-dc'])dc??=JSON.parse(q.headers['x-dc']);chunks.push({b:new Uint8Array(b),ts:+u.searchParams.get('ts'),du:+u.searchParams.get('du'),ty:u.searchParams.get('ty')})});
 const p=decodeURIComponent(u.pathname),base=p.startsWith('/skill/')?skill:out,f=p=='/'?path.join(here,'studio/index.html'):path.join(base,p.replace(/^\/(skill|project)\//,''));if(!(f.startsWith(skill+path.sep)||f.startsWith(out+path.sep))||!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.statusCode=404;return r.end()}r.setHeader('content-type',mt[path.extname(f)]||'application/octet-stream');fs.createReadStream(f).pipe(r)}).listen(0,'127.0.0.1');
await new Promise(r=>srv.on('listening',r));const pages=[];let code=0;
const page=async()=>{const p=await open(`http://127.0.0.1:${srv.address().port}/?w=${W}&h=${H}&ns=${ns}`,{log:s=>/error/.test(s)&&console.error(s)});pages.push(p);const t=Date.now();while(!await p.ev('window.READY||0')){if(Date.now()-t>90000)throw Error('the 3D page did not start');await sleep(250)}return p};
const save=(f,d)=>{fs.writeFileSync(path.join(out,f),Buffer.from(d.split(',')[1],'base64'));console.log(path.join(out,f))};
try{const p=await page(),I=await p.ev('info()');
 if(mode=='info'){const ms=await p.ev('speed()');console.log(`film ${I.TOTAL.toFixed(1)} s, ${I.triangles} triangles, ${ms.toFixed(0)} ms per frame, about ${(I.TOTAL*fps*ms/60000).toFixed(1)} min to render with one worker`);for(const s of I.shots)console.log(`${String(s.i).padStart(3)}  ${String(s.mid).padStart(6)} s  ${s.kind}  ${s.caption}`)}
 else if(mode=='stills')for(const t of times.length?times.map(Number):I.shots.map(s=>s.mid))save(`still_${t.toFixed(1).padStart(5,'0')}.jpg`,await p.ev(`still(${t})`));
 else if(mode=='views'){if(!I.views.length)console.error('project.json has no "views"');for(const[i,n]of I.views.entries())save(`view_${String(n||i).replace(/[^\p{L}\p{N}_-]+/gu,'_')}.jpg`,await p.ev(`shotView(${i},${ns})`))}
 else if(mode=='export')console.log(`${await p.ev('exportModel()')} triangles in ${out}: model.glb, model.obj, model.mtl, textures`);
 else{const{Muxer,ArrayBufferTarget}=await import('mp4-muxer');const n=Math.max(1,+(O.workers||1)),N=Math.round(I.TOTAL*fps),t0=Date.now();while(pages.length<n)await page();await Promise.all(pages.map((p,i)=>p.ev(`render(${Math.round(N*i/n)},${Math.round(N*(i+1)/n)},${fps},${(+(O.mbps||14))*1e6})`)));
  chunks.sort((a,b)=>a.ts-b.ts);if(chunks.length!=N)throw Error(`only ${chunks.length} of ${N} frames were encoded`);const m=new Muxer({target:new ArrayBufferTarget(),video:{codec:'avc',width:W,height:H,frameRate:fps},fastStart:'in-memory'}),{desc,...c}=dc;chunks.forEach((k,i)=>m.addVideoChunkRaw(k.b,k.ty,k.ts,k.du,i?undefined:{decoderConfig:{...c,description:new Uint8Array(desc)}}));m.finalize();const f=path.join(out,'film.mp4');fs.writeFileSync(f,Buffer.from(m.target.buffer));console.log(`${f}  ${N} frames, ${(N/fps).toFixed(1)} s, rendered in ${((Date.now()-t0)/1000).toFixed(0)} s`)}
}catch(e){console.error(e.message);code=1}
for(const p of pages)await p.close();srv.close();process.exit(code);
