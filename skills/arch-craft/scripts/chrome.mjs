// Starts a headless Chrome/Edge and talks to it over the DevTools protocol. No dependencies.
import {spawn} from 'node:child_process';import fs from 'node:fs';import os from 'node:os';import path from 'node:path';
const sleep=t=>new Promise(r=>setTimeout(r,t));
export function findChrome(){
 const E=process.env,c=[E.CHROME_PATH];
 if(process.platform=='win32')for(const b of[E.PROGRAMFILES,E['PROGRAMFILES(X86)'],E.LOCALAPPDATA])b&&c.push(b+'/Google/Chrome/Application/chrome.exe',b+'/Microsoft/Edge/Application/msedge.exe');
 else if(process.platform=='darwin')c.push('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge','/Applications/Chromium.app/Contents/MacOS/Chromium');
 else c.push('/usr/bin/google-chrome','/usr/bin/google-chrome-stable','/usr/bin/chromium','/usr/bin/chromium-browser','/usr/bin/microsoft-edge');
 const f=c.find(p=>p&&fs.existsSync(p));if(!f)throw Error('Chrome or Edge was not found. Install one, or set CHROME_PATH to its executable.');return f}
export async function open(url,{log=()=>{}}={}){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'arch-craft-'));
 const p=spawn(findChrome(),['--headless=new','--remote-debugging-port=0','--user-data-dir='+dir,'--no-first-run','--disable-background-timer-throttling','--disable-renderer-backgrounding','--allow-file-access-from-files','--enable-unsafe-swiftshader','about:blank'],{stdio:'ignore'});
 const close=async()=>{try{ws?.close()}catch{}p.kill();await sleep(500);try{fs.rmSync(dir,{recursive:true,force:true,maxRetries:4})}catch{}};
 let port,t,ws;
 for(let i=0;i<120&&!t;i++){await sleep(200);try{port=fs.readFileSync(path.join(dir,'DevToolsActivePort'),'utf8').split('\n')[0];t=(await(await fetch(`http://127.0.0.1:${port}/json`)).json()).find(x=>x.type=='page')}catch{}}
 if(!t){await close();throw Error('Chrome did not start')}
 ws=new WebSocket(t.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
 let id=0;const cb={};ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){cb[m.id]?.(m);delete cb[m.id]}else if(m.method=='Runtime.exceptionThrown')log('page error: '+(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text));else if(m.method=='Runtime.consoleAPICalled'&&['error','warning'].includes(m.params.type))log(m.params.type+': '+m.params.args.map(a=>a.value??a.description).join(' ').slice(0,400))};
 const send=(method,params={})=>new Promise((r,j)=>{cb[++id]=m=>m.error?j(Error(method+': '+m.error.message)):r(m.result);ws.send(JSON.stringify({id,method,params}))});
 const ev=async x=>{const m=await send('Runtime.evaluate',{expression:x,awaitPromise:true,returnByValue:true});if(m.exceptionDetails)throw Error(m.exceptionDetails.exception?.description||m.exceptionDetails.text);return m.result.value};
 await send('Runtime.enable');await send('Page.enable');await send('Page.navigate',{url});await sleep(400);
 return{send,ev,close}}
export{sleep};
