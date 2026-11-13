// Isolated headless Chrome profile. No existing login/profile, no external network.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawn} from 'node:child_process';
import {fileURLToPath,pathToFileURL} from 'node:url';
const here=path.dirname(fileURLToPath(import.meta.url));
if(fs.existsSync(path.join(here,'completion.json')))throw Error('completed phase is immutable');
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'defence-d0-viewer-'));
const chrome='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const child=spawn(chrome,['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-extensions','--disable-component-update','--disable-sync','--disable-client-side-phishing-detection','--metrics-recording-only','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost',`--user-data-dir=${profile}`,'--remote-debugging-port=0','--window-size=1440,1500',pathToFileURL(path.join(here,'mission_viewer.html')).href],{stdio:'ignore'});
let ws;
try{
 const portfile=path.join(profile,'DevToolsActivePort');let deadline=Date.now()+20000;
 while(!fs.existsSync(portfile)){if(Date.now()>deadline)throw Error('Chrome startup timeout');await new Promise(r=>setTimeout(r,100))}
 const port=fs.readFileSync(portfile,'utf8').split('\n')[0];let targets=[];
 while(!targets.some(x=>x.type==='page')){targets=await(await fetch(`http://localhost:${port}/json/list`)).json();if(Date.now()>deadline)throw Error('Chrome page timeout')}
 const target=targets.find(x=>x.type==='page');ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject});
 let next=0;const pending=new Map(),errors=[];
 ws.onmessage=e=>{let x=JSON.parse(e.data);if(x.id){const p=pending.get(x.id);pending.delete(x.id);x.error?p.reject(Error(x.error.message)):p.resolve(x.result)}else if(x.method==='Runtime.exceptionThrown')errors.push(x.params.exceptionDetails.text)};
 const call=(method,params={})=>new Promise((resolve,reject)=>{const id=++next;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}))});
 await call('Runtime.enable');await call('Page.enable');await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1500,deviceScaleFactor:1,mobile:false});
 const ready=await call('Runtime.evaluate',{expression:`new Promise((resolve,reject)=>{let stop=Date.now()+20000;let timer=setInterval(()=>{if(typeof DATA!=='undefined'&&DATA){clearInterval(timer);resolve(Object.keys(DATA).length)}else if(Date.now()>stop){clearInterval(timer);reject(new Error(document.getElementById('status').textContent))}},50)})`,awaitPromise:true,returnByValue:true});
 if(ready.exceptionDetails||ready.result.value!==320)throw Error('viewer did not decode 320 views');
 const checks=await call('Runtime.evaluate',{expression:`(()=>{let panels=0;for(const op of ['B26','A25'])for(const color of ['Red','Blue'])for(let seed=27935000;seed<27935020;seed++)for(const view of ['SubmissionAgent','OpponentAgent']){$('op').value=op;$('color').value=color;$('seed').value=seed;$('view').value=view;choose();for(const t of [0,Math.floor(Number($('time').max)/6)*3,Number($('time').max)]){$('time').value=t;render();if(document.querySelectorAll('svg.map').length!==2)throw Error('missing map');for(const variant of ['R0','SwitchResidual']){let text=$(variant).innerHTML;if(/NaN|undefined/.test(text))throw Error('nonfinite rendering');panels++}}}return {panels,views:Object.keys(DATA).length,frames:Object.values(DATA).reduce((n,v)=>n+v.frames.length,0)}})()`,returnByValue:true});
 if(checks.exceptionDetails)throw Error(JSON.stringify(checks.exceptionDetails));
 await call('Runtime.evaluate',{expression:`$('op').value='B26';$('color').value='Blue';$('seed').value='27935000';$('view').value='SubmissionAgent';choose();$('time').value=540;render();`});
 const shot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});fs.writeFileSync(path.join(here,'viewer_preview.png'),Buffer.from(shot.data,'base64'));
 const proof={status:'passed',browser:'isolated headless Chrome',...checks.result.value,script_errors:errors,external_network_disabled:true,preview_case:'B26 Blue seed27935000 t540',real_browser_rendered:true};
 if(errors.length)throw Error(JSON.stringify(errors));fs.writeFileSync(path.join(here,'viewer_browser_check.json'),JSON.stringify(proof,null,2)+'\n');process.stdout.write(JSON.stringify(proof)+'\n');
}finally{if(ws)ws.close();child.kill('SIGTERM');await new Promise(r=>{if(child.exitCode!==null)r();else{child.once('exit',r);setTimeout(()=>{child.kill('SIGKILL');r()},3000)}});fs.rmSync(profile,{recursive:true,force:true})}
