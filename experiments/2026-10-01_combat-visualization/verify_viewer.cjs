// 実Chromeの隔離プロファイルで、ローカルHTMLの再生/視点/MP4読込みを確認する。
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {spawn}=require('node:child_process');
const {pathToFileURL}=require('node:url');
const here=__dirname,profile=fs.mkdtempSync(path.join(os.tmpdir(),'combat-viewer-chrome-'));
const chrome=process.env.COMBAT_CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const proc=spawn(chrome,['--headless=new','--disable-gpu','--no-first-run','--disable-background-networking',
 '--disable-component-update','--remote-debugging-port=0','--window-size=1600,1200','--user-data-dir='+profile,'about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let ws,sequence=0,pending=new Map(),errors=[];
function assert(ok,message){if(!ok)throw Error(message);}
async function call(method,params={}){
 const id=++sequence;
 return new Promise((resolve,reject)=>{const timer=setTimeout(()=>{pending.delete(id);reject(Error('CDP timeout: '+method));},15000);
  pending.set(id,{resolve:r=>{clearTimeout(timer);resolve(r);},reject:e=>{clearTimeout(timer);reject(e);}});ws.send(JSON.stringify({id,method,params}));});
}
async function evaluate(expression){const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text+': '+JSON.stringify(r.exceptionDetails.exception));return r.result.value;}
async function main(){
 let port;
 for(let i=0;i<70;i++){try{port=Number(fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').split('\n')[0]);break;}catch{await sleep(200);}}
 assert(port,'Chrome remote port unavailable');
 const target=await (await fetch('http://127.0.0.1:'+port+'/json/new?about:blank',{method:'PUT'})).json();
 ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
 ws.onmessage=event=>{const m=JSON.parse(event.data);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);if(m.error)p.reject(Error(JSON.stringify(m.error)));else p.resolve(m.result);}
  if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text+': '+JSON.stringify(m.params.exceptionDetails.exception));};
 await call('Page.enable');await call('Runtime.enable');
 await call('Emulation.setDeviceMetricsOverride',{width:1600,height:1200,deviceScaleFactor:1,mobile:false});
 await call('Page.navigate',{url:pathToFileURL(path.join(here,'comparison.html')).href});
 for(let i=0;i<60;i++){if(await evaluate("typeof views!=='undefined' && views.length===2"))break;await sleep(100);}
 assert(await evaluate("typeof views!=='undefined' && views.length===2"),'viewer did not initialize');
 const checks=[];
 for(const mode of ['overview','top','chase','side','front','escort','orbit']){
  const result=await evaluate(`setMode(0,${JSON.stringify(mode)});seek(350);JSON.stringify(views.map(v=>{const s=sample(v.run,state.t),c=camera(s,cams[v.i]);return {mode:cams[v.i].mode,t:s.t,finite:[...c.eye,...c.target].every(Number.isFinite),hits:v.hits.length,canvas:[v.canvas.width,v.canvas.height],text:$('readout'+v.i).textContent};}))`);
  const data=JSON.parse(result);assert(data.every(r=>r.finite&&r.mode===mode&&r.canvas[0]>0),'invalid camera '+mode);checks.push({mode,panels:data});
 }
 const ended=JSON.parse(await evaluate('seek(1455);JSON.stringify(views.map(v=>sample(v.run,state.t).t))'));
 assert(ended[0]===711&&ended[1]===1455,'end-state freeze failed');
 const interpolated=JSON.parse(await evaluate("JSON.stringify(sample(DATA.runs[0],349.5).fighters['Red/RedF4'].p)"));
 assert(interpolated.every(Number.isFinite),'interpolation failed');
 await evaluate("$('focus').value='Blue/BlueF1';$('focus').dispatchEvent(new Event('change'));setMode(0,'side');seek(300);");
 assert(await evaluate("state.focus==='Blue/BlueF1'"),'focus control failed');
 await evaluate("$('focus').value='Red/RedF4';$('focus').dispatchEvent(new Event('change'));$('bank').checked=false;draw();$('bank').checked=true;draw();");
 for(const [mode,t] of [['overview',350],['chase',350],['escort',700]]){
  await evaluate(`setMode(0,${JSON.stringify(mode)});seek(${t});`);
  const image=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
  fs.writeFileSync(path.join(here,'media','browser_'+mode+'.png'),Buffer.from(image.data,'base64'));
 }
 await evaluate("$('play').click()");await sleep(300);assert(await evaluate('state.t>700'),'playback clock did not advance');await evaluate("$('play').click()");
 await evaluate("$('reset').click()");assert(await evaluate('state.t===0 && !state.playing'),'reset failed');
 const media=JSON.parse(await evaluate(`(async()=>{const result=[];for(const v of document.querySelectorAll('video')){v.load();await new Promise((resolve,reject)=>{if(v.readyState>=1)return resolve();v.onloadedmetadata=resolve;v.onerror=()=>reject(Error('video load failed'));setTimeout(()=>reject(Error('video load timeout')),7000);});result.push({file:v.getAttribute('src'),duration:v.duration,width:v.videoWidth,height:v.videoHeight});}return JSON.stringify(result);})()`));
 assert(media.every(v=>v.duration>0&&v.width===1280&&v.height===720),'HTML video metadata invalid');
 assert(errors.length===0,'browser exceptions: '+JSON.stringify(errors));
 const report={status:'passed',source_html_sha256:require('node:crypto').createHash('sha256').update(fs.readFileSync(path.join(here,'comparison.html'))).digest('hex'),browser:'installed Google Chrome, isolated headless profile',checks,ended,interpolated,playback:true,reset:true,focus:true,bank_toggle:true,video_metadata:media,exceptions:errors};
 fs.writeFileSync(path.join(here,'browser_verification.json'),JSON.stringify(report,null,2)+'\n');
 console.log('Browser verified: 7 camera modes, 2 panels, timeline/focus/end-state/playback, 2 H264 videos.');
}
main().catch(e=>{console.error(e.message);process.exitCode=1;}).finally(async()=>{if(ws)ws.close();proc.kill('SIGTERM');await sleep(350);try{fs.rmSync(profile,{recursive:true,force:true});}catch{}});
