const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {spawn}=require('node:child_process');const {pathToFileURL}=require('node:url');
const here=__dirname,root=path.resolve(here,'../..');
const media=path.join(root,'results/target-fallback-review');fs.mkdirSync(media,{recursive:true});
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'target-fallback-review-chrome-'));
const proc=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',[
 '--headless=new','--disable-gpu','--no-first-run','--disable-background-networking',
 '--disable-component-update','--remote-debugging-port=0','--window-size=1500,1050',
 '--user-data-dir='+profile,'about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));let ws,seq=0,pending=new Map(),errors=[];
function assert(ok,message){if(!ok)throw Error(message);}
function call(method,params={}){const id=++seq;return new Promise((resolve,reject)=>{
 const timer=setTimeout(()=>reject(Error('CDP timeout')),10000);
 pending.set(id,{resolve:r=>{clearTimeout(timer);resolve(r);},reject:e=>{clearTimeout(timer);reject(e);}});
 ws.send(JSON.stringify({id,method,params}));});}
async function evaluate(expression){const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});assert(!r.exceptionDetails,'browser evaluation failed');return r.result.value;}
async function main(){
 let port;for(let i=0;i<60;i++){try{port=Number(fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').split('\n')[0]);break;}catch{await sleep(150);}}
 assert(port,'Chrome startup blocked');const target=await(await fetch('http://127.0.0.1:'+port+'/json/new?about:blank',{method:'PUT'})).json();
 ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
 ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result);}if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text);};
 await call('Page.enable');await call('Runtime.enable');
 await call('Emulation.setDeviceMetricsOverride',{width:1500,height:1050,deviceScaleFactor:1,mobile:false});
 await call('Page.navigate',{url:pathToFileURL(path.join(here,'review.html')).href});
 for(let i=0;i<40;i++){if(await evaluate("document.querySelectorAll('#rows tr').length===39"))break;await sleep(100);}
 const tests=await evaluate(`(()=>{
  const result=[],test=(name,ok)=>{if(!ok)throw Error(name);result.push(name)},rows=()=>document.querySelectorAll('#rows tr').length;
  const change=(id,value)=>{const e=document.getElementById(id);if(e.type==='checkbox')e.checked=value;else e.value=value;e.dispatchEvent(new Event('change'));};
  test('all_39_decisions',rows()===39);test('four_case_timelines',document.querySelectorAll('#charts svg').length===4);
  change('case','C01');test('C01_four',rows()===4);change('guard',true);test('C01_guard_two',rows()===2);
  document.querySelector('#rows button').click();test('detail_324_ammo_four',document.getElementById('detail').textContent.includes('324秒')&&document.getElementById('detail').textContent.includes('残弾 4'));
  const points=[...document.querySelectorAll('circle')];points.find(p=>p.getAttribute('aria-label').includes('1395秒')).dispatchEvent(new KeyboardEvent('keydown',{key:'Enter'}));
  test('keyboard_1395_BlueE',document.getElementById('detail').textContent.includes('1395秒')&&document.getElementById('detail').textContent.includes('BlueE'));
  change('case','C02');test('C02_zero',rows()===0);change('guard',false);change('case','C04');test('C04_33',rows()===33);
  change('guard',true);test('C04_guard_30',rows()===30);change('guard',false);change('escort',true);test('C04_selected_E_21',rows()===21);
  change('case','all');test('all_selected_E_22',rows()===22);change('escort',false);change('guard',true);test('all_guard_33',rows()===33);
  change('guard',false);test('restored_all_39',rows()===39);test('standalone_no_external_assets',[...document.querySelectorAll('script[src],link[href],img[src],iframe[src]')].length===0);
  return result;
 })()`);
 assert(errors.length===0,'browser exceptions');
 const shot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});fs.writeFileSync(path.join(media,'review.png'),Buffer.from(shot.data,'base64'));
 fs.writeFileSync(path.join(here,'browser_verification.json'),JSON.stringify({status:'passed',browser:'installed Chrome, isolated headless profile',tests,exceptions:errors,screenshot:'results/target-fallback-review/review.png'},null,2)+'\n');
 console.log('Browser verified: '+tests.length+' rendering, filter, detail, keyboard and standalone checks.');
}
main().catch(e=>{fs.writeFileSync(path.join(here,'browser_verification.json'),JSON.stringify({status:'failed',reason:e.message},null,2)+'\n');console.error(e.message);process.exitCode=1;}).finally(async()=>{if(ws)ws.close();proc.kill('SIGTERM');await sleep(200);try{fs.rmSync(profile,{recursive:true,force:true});}catch{}});
