// 隔離ChromeでZIPと同じローカル案内HTML/画像/動画を読む。
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {spawn}=require('node:child_process');const {pathToFileURL}=require('node:url');
const here=__dirname,root=path.resolve(here,'../..'),out=path.join(root,'results/deepresearch_20261001');
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'deepresearch-package-chrome-'));
const proc=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',[
 '--headless=new','--disable-gpu','--no-first-run','--disable-background-networking',
 '--disable-component-update','--remote-debugging-port=0','--window-size=1600,1200',
 '--user-data-dir='+profile,'about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));let ws,seq=0,pending=new Map(),errors=[];
function assert(ok,message){if(!ok)throw Error(message);}
function call(method,params={}){const id=++seq;return new Promise((resolve,reject)=>{
 const timer=setTimeout(()=>reject(Error('CDP timeout')),15000);
 pending.set(id,{resolve:r=>{clearTimeout(timer);resolve(r);},reject:e=>{clearTimeout(timer);reject(e);}});
 ws.send(JSON.stringify({id,method,params}));});}
async function evaluate(expression){const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});assert(!r.exceptionDetails,'browser evaluation failed');return r.result.value;}
async function main(){
 let port;for(let i=0;i<70;i++){try{port=Number(fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').split('\n')[0]);break;}catch{await sleep(200);}}
 assert(port,'no Chrome port');const target=await(await fetch('http://127.0.0.1:'+port+'/json/new?about:blank',{method:'PUT'})).json();
 ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
 ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result);}if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text);};
 await call('Page.enable');await call('Runtime.enable');await call('Emulation.setDeviceMetricsOverride',{width:1600,height:1200,deviceScaleFactor:1,mobile:false});
 await call('Page.navigate',{url:pathToFileURL(path.join(out,'START_HERE.html')).href});
 for(let i=0;i<50;i++){if(await evaluate("document.querySelectorAll('article').length===8"))break;await sleep(100);}
 const ui=await evaluate(`(async()=>{for(const im of document.images)im.loading='eager';await Promise.all([...document.images].map(im=>im.decode()));return {title:document.title,cards:document.querySelectorAll('article').length,images:[...document.images].map(im=>({width:im.naturalWidth,height:im.naturalHeight})),work:document.body.textContent.includes('Work'),model:document.body.textContent.includes('GPT-6.1 Sol / Medium')};})()`);
 assert(ui.cards===8&&ui.images.length===8&&ui.images.every(im=>im.width===1920&&im.height===1080),'index images/cards');assert(ui.work&&ui.model,'guide settings missing');
 const shot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});fs.writeFileSync(path.join(here,'browser_index.png'),Buffer.from(shot.data,'base64'));
 const videos=await evaluate(`(async()=>{const result=[];for(let i=1;i<=8;i++){const v=document.createElement('video');v.src='videos/C'+String(i).padStart(2,'0')+'_paired_fixed_views.mp4';v.preload='metadata';await new Promise((resolve,reject)=>{v.onloadedmetadata=resolve;v.onerror=()=>reject(Error('video load failed'));setTimeout(()=>reject(Error('media timeout')),5000);v.load();});result.push({file:v.src.split('/').pop(),duration:v.duration,width:v.videoWidth,height:v.videoHeight});v.removeAttribute('src');v.load();}return result;})()`);
 assert(videos.length===8&&videos.every(v=>v.duration>0&&v.width===1920&&v.height===1080),'browser video metadata');
 assert(errors.length===0,'browser errors');
 fs.writeFileSync(path.join(here,'browser_verification.json'),JSON.stringify({status:'passed',browser:'installed Chrome / isolated headless profile',index:ui,video_metadata:videos,exceptions:errors},null,2)+'\n');
 console.log('Browser verified: guide, 8 cards, 8 PNGs, 8 H264 videos, no exceptions.');
}
main().catch(e=>{console.error(e.message);process.exitCode=1;}).finally(async()=>{if(ws)ws.close();proc.kill('SIGTERM');await sleep(350);try{fs.rmSync(profile,{recursive:true,force:true});}catch{}});
