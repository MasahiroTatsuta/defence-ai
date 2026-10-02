"use strict";
const DATA=JSON.parse(document.getElementById('data').textContent);
const $=id=>document.getElementById(id), TAU=Math.PI*2;
const add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),mul=(a,s)=>a.map(v=>v*s);
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>Math.hypot(...a),unit=a=>mul(a,1/(norm(a)||1));
const lerp=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t);
const teamColor=t=>t==='Red'?'#ff8190':'#71baff';
const state={t:0,playing:false,last:0,focus:'Red/RedF4',drag:null};
const cams=[{mode:'overview',yaw:-.9,pitch:.7,distance:320},{mode:'overview',yaw:-.9,pitch:.7,distance:320}];
const views=DATA.runs.map((run,i)=>({run,i,canvas:$('scene'+i),ctx:$('scene'+i).getContext('2d'),hits:[]}));
const maxTime=Math.max(...DATA.runs.map(r=>r.duration));
$('time').max=maxTime;
for(const name of Object.keys(DATA.runs[0].frames[0].fighters)){
 const opt=document.createElement('option');opt.value=name;opt.textContent=name.split('/')[1]+(name.endsWith('E')?'（護衛）':'');$('focus').append(opt);
}
$('focus').value=state.focus;
function sample(run,t){
 t=Math.min(t,run.duration);let lo=0,hi=run.frames.length-1;
 while(lo<hi){let mid=Math.ceil((lo+hi)/2);if(run.frames[mid].t<=t)lo=mid;else hi=mid-1;}
 const a=run.frames[lo],b=run.frames[Math.min(lo+1,run.frames.length-1)],fraction=(t-a.t)/Math.max(.01,b.t-a.t),result={t,index:lo};
 for(const kind of ['fighters','missiles']){
  result[kind]={};for(const [name,obj] of Object.entries(a[kind])){
   const other=b[kind][name]||obj,item={...obj};
   if(obj.alive&&other.alive){item.p=lerp(obj.p,other.p,fraction);item.v=lerp(obj.v,other.v,fraction);if(obj.bank!==undefined)item.bank=obj.bank+(other.bank-obj.bank)*fraction;}
   result[kind][name]=item;
  }
 }return result;
}
function rotate(point,obj,bank=true){
 const yaw=Math.atan2(obj.v[1],obj.v[0]),pitch=Math.atan2(obj.v[2],Math.hypot(obj.v[0],obj.v[1]));
 const roll=bank&&$('bank').checked?-(obj.bank||0):0;
 const cr=Math.cos(roll),sr=Math.sin(roll),cp=Math.cos(pitch),sp=Math.sin(pitch),cy=Math.cos(yaw),sy=Math.sin(yaw);
 const a=[point[0],cr*point[1]-sr*point[2],sr*point[1]+cr*point[2]];
 const b=[cp*a[0]-sp*a[2],a[1],sp*a[0]+cp*a[2]];
 return [cy*b[0]-sy*b[1],sy*b[0]+cy*b[1],b[2]];
}
function camera(s,cam){
 const obj=s.fighters[state.focus],p=obj.p;let eye,target=p;
 const offset=o=>add(p,rotate(o,obj,false));
 if(cam.mode==='chase'){eye=offset([-.045,.018,.015]);target=offset([.01,0,0]);}
 else if(cam.mode==='side')eye=offset([.005,-.04,.009]);
 else if(cam.mode==='front')eye=offset([.045,.018,.015]);
 else if(cam.mode==='top'){eye=[0,0,cam.distance];target=[0,0,0];}
 else if(cam.mode==='overview'){target=[0,0,6];eye=add(target,[cam.distance*Math.cos(cam.pitch)*Math.cos(cam.yaw),cam.distance*Math.cos(cam.pitch)*Math.sin(cam.yaw),cam.distance*Math.sin(cam.pitch)]);}
 else{
  target=cam.mode==='escort'?s.fighters['Red/RedE'].p:p;
  eye=add(target,[cam.distance*Math.cos(cam.pitch)*Math.cos(cam.yaw),cam.distance*Math.cos(cam.pitch)*Math.sin(cam.yaw),cam.distance*Math.sin(cam.pitch)]);
 }return {eye,target};
}
function setMode(index,mode){
 const indices=$('sync').checked?[0,1]:[index];
 for(const i of indices){cams[i].mode=mode;cams[i].pitch=.7;cams[i].yaw=-.9;cams[i].distance=mode==='orbit'?.14:mode==='escort'?65:320;document.querySelector(`.camera[data-index="${i}"]`).value=mode;}
 $('scale').value=['chase','side','front','orbit'].includes(mode)?'1':'160';draw();
}
function drawScene(view){
 const {run,canvas,ctx,i}=view,s=sample(run,state.t),rect=canvas.getBoundingClientRect(),dpr=Math.min(window.devicePixelRatio||1,2);
 if(canvas.width!==Math.round(rect.width*dpr)||canvas.height!==Math.round(rect.height*dpr)){canvas.width=Math.round(rect.width*dpr);canvas.height=Math.round(rect.height*dpr);}
 ctx.setTransform(dpr,0,0,dpr,0,0);const w=rect.width,h=rect.height;
 const gradient=ctx.createLinearGradient(0,0,0,h);gradient.addColorStop(0,'#14283d');gradient.addColorStop(1,'#223d50');ctx.fillStyle=gradient;ctx.fillRect(0,0,w,h);
 const {eye,target}=camera(s,cams[i]),forward=unit(sub(target,eye));let right=cross(forward,[0,0,1]);if(norm(right)<1e-8)right=[1,0,0];right=unit(right);const up=cross(right,forward),focal=w*.87;
 function project(p){const v=sub(p,eye),z=dot(v,forward);return [w/2+focal*dot(v,right)/Math.max(z,.0001),h/2-focal*dot(v,up)/Math.max(z,.0001),z];}
 function line3(points,color,width=1,dashed=false){
  const ps=points.map(project);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.setLineDash(dashed?[5,5]:[]);ctx.beginPath();let pen=false;
  for(const p of ps){if(p[2]>.0002&&Math.abs(p[0])<1e6&&Math.abs(p[1])<1e6){if(pen)ctx.lineTo(p[0],p[1]);else ctx.moveTo(p[0],p[1]);pen=true;}else pen=false;}
  ctx.stroke();ctx.setLineDash([]);
 }
 for(let a=-150;a<=150;a+=25){line3([[a,-150,0],[a,150,0]],'#355264');line3([[-150,a,0],[150,a,0]],'#355264');}
 line3([[-150,-150,0],[150,-150,0],[150,150,0],[-150,150,0],[-150,-150,0]],'#94a8b5',1.5);
 line3([[-150,0,0],[150,0,0]],'#6b8798',1.2);
 const polys=[],labels=[];view.hits=[];const scale=Number($('scale').value);
 for(const [name,obj] of Object.entries(s.fighters)){
  const color=teamColor(obj.team),screen=project(obj.p);
  if($('trails').checked){const start=Math.max(0,s.index-35),trail=run.frames.slice(start,s.index+1).filter(f=>f.fighters[name].alive).map(f=>f.fighters[name].p);if(trail.length>1)line3(trail,color+'88',1.6);}
  if(screen[2]>.0002&&screen[0]>5&&screen[0]<w-5&&screen[1]>5&&screen[1]<h-5){labels.push({screen,name,obj,color});view.hits.push({x:screen[0],y:screen[1],name});}
  if(!obj.alive)continue;
  const mesh=DATA.meshes[name.endsWith('E')?'escort':'fighter'],world=mesh.vertices.map(v=>add(obj.p,rotate(mul(v,scale),obj))),proj=world.map(project);
  for(const [a,b,c,material] of mesh.faces){
   const points=[proj[a],proj[b],proj[c]];if(points.some(p=>p[2]<.0002||Math.abs(p[0])>1e6||Math.abs(p[1])>1e6))continue;
   const normal=unit(cross(sub(world[b],world[a]),sub(world[c],world[a]))),shade=.5+.5*Math.abs(dot(normal,[.3,-.4,.866]));
   const rgb=material===1?(obj.team==='Red'?[255,120,135]:[109,185,255]):material===2?[38,48,58]:material===3?[68,148,191]:[186,199,210];
   polys.push({depth:(points[0][2]+points[1][2]+points[2][2])/3,points,color:`rgb(${rgb.map(v=>Math.round(v*shade)).join(',')})`});
  }
 }
 polys.sort((a,b)=>b.depth-a.depth);for(const p of polys){ctx.fillStyle=p.color;ctx.beginPath();p.points.forEach((v,j)=>j?ctx.lineTo(v[0],v[1]):ctx.moveTo(v[0],v[1]));ctx.closePath();ctx.fill();}
 for(const [name,obj] of Object.entries(s.missiles)){
  if(!obj.alive)continue;const p=project(obj.p),color=obj.team==='Red'?'#ffb95d':'#8dffe8';
  if(p[2]>.0002&&p[0]>0&&p[0]<w&&p[1]>0&&p[1]<h){ctx.fillStyle=color;ctx.beginPath();ctx.arc(p[0],p[1],3,0,TAU);ctx.fill();line3([sub(obj.p,mul(obj.v,2)),obj.p],color,2);}
  if($('targets').checked&&s.fighters[obj.target])line3([obj.p,s.fighters[obj.target].p],color+'77',1,true);
 }
 for(const {screen:p,name,obj,color} of labels){
  ctx.strokeStyle=color;ctx.fillStyle=color;
  if(!obj.alive){ctx.beginPath();ctx.moveTo(p[0]-6,p[1]-6);ctx.lineTo(p[0]+6,p[1]+6);ctx.moveTo(p[0]-6,p[1]+6);ctx.lineTo(p[0]+6,p[1]-6);ctx.stroke();}
  else{ctx.beginPath();ctx.arc(p[0],p[1],2,0,TAU);ctx.fill();}
  if(obj.warning&&obj.alive){ctx.strokeStyle='#ffe081';ctx.beginPath();ctx.arc(p[0],p[1],12,0,TAU);ctx.stroke();}
  if(name===state.focus){ctx.strokeStyle='#ffffff';ctx.strokeRect(p[0]-16,p[1]-16,32,32);}
  if($('labels').checked){ctx.font='12px sans-serif';ctx.fillText(name.split('/')[1],p[0]+8,p[1]+16);}
 }
 ctx.fillStyle='#09121fe8';ctx.fillRect(12,12,Math.min(410,w-24),65);ctx.fillStyle='#e0ebf6';ctx.font='14px sans-serif';
 ctx.fillText(`時刻 ${s.t.toFixed(0)}秒  /  表示 ×${scale}  /  注目 ${state.focus.split('/')[1]}`,24,35);
 ctx.fillStyle='#a9c3db';ctx.font='12px sans-serif';ctx.fillText('位置・速度：実ログ   外観：参考   バンク角：推定',24,58);
 if(state.t>=run.duration){ctx.fillStyle='#09121fee';ctx.fillRect(w/2-135,h-60,270,42);ctx.fillStyle='#ffffff';ctx.font='16px sans-serif';ctx.fillText(`試合終了 ${run.duration}秒 / ${run.outcome==='win'?'勝利':'敗北'}`,w/2-115,h-33);}
 const focus=s.fighters[state.focus],own=s.fighters['Red/RedE'],fs=Object.entries(s.fighters).filter(([n,a])=>n.startsWith('Red/')&&!n.endsWith('E')&&a.alive),enemy=Object.entries(s.fighters).filter(([n,a])=>n.startsWith('Blue/')&&!n.endsWith('E')&&a.alive);
 const closest=fs.length?Math.min(...fs.map(([n,a])=>norm(sub(a.p,own.p)))):null;
 const threat=enemy.length?Math.min(...enemy.map(([n,a])=>norm(sub(a.p,own.p)))):null;
 $('readout'+i).innerHTML=`<strong>${state.focus.split('/')[1]}</strong> 高度 ${focus.p[2].toFixed(1)} km / 速度 ${(norm(focus.v)*1000).toFixed(0)} m/s / 残弾 ${focus.ammo} / MWS ${focus.warning?'警報あり':'なし'}<br>自軍 ${fs.length}/4機・護衛 ${own.alive?'生存':'喪失'} ｜ 最寄り自軍→護衛 <b>${closest===null?'—':closest.toFixed(1)} km</b> ｜ 最寄り敵→自軍護衛 ${threat===null?'—':threat.toFixed(1)} km`;
 drawAltitude(view,s);
}
function drawAltitude(view,s){
 const canvas=$('alt'+view.i),rect=canvas.getBoundingClientRect(),dpr=Math.min(window.devicePixelRatio||1,2);canvas.width=Math.round(rect.width*dpr);canvas.height=Math.round(rect.height*dpr);const ctx=canvas.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);const w=rect.width,h=rect.height;
 ctx.fillStyle='#0a1523';ctx.fillRect(0,0,w,h);ctx.fillStyle='#92adc7';ctx.font='11px sans-serif';ctx.fillText('自軍高度 [km]   0–20',10,16);
 for(let v=0;v<=20;v+=10){let y=h-20-v*(h-44)/20;ctx.strokeStyle='#25364a';ctx.beginPath();ctx.moveTo(30,y);ctx.lineTo(w-8,y);ctx.stroke();ctx.fillText(String(v),8,y+3);}
 for(let j=1;j<=4;j++){const n='Red/RedF'+j;ctx.strokeStyle=['#ff8c9b','#ffd093','#c5a9ff','#99e2b4'][j-1];ctx.beginPath();let pen=false;
  for(const f of view.run.frames){if(!f.fighters[n].alive){pen=false;continue;}const x=30+f.t/maxTime*(w-40),y=h-20-f.fighters[n].p[2]/20*(h-44);if(!pen){ctx.moveTo(x,y);pen=true;}else ctx.lineTo(x,y);}ctx.stroke();ctx.fillStyle=ctx.strokeStyle;ctx.fillText('F'+j,w-155+(j-1)*35,16);
 }const x=30+s.t/maxTime*(w-40);ctx.strokeStyle='#ffffff';ctx.beginPath();ctx.moveTo(x,22);ctx.lineTo(x,h-20);ctx.stroke();ctx.fillStyle='#92adc7';ctx.fillText('0',30,h-4);ctx.fillText(maxTime+'秒',w-48,h-4);
}
function draw(){for(const view of views)drawScene(view);$('clock').textContent=state.t.toFixed(0)+'秒';$('time').value=state.t;}
function seek(t){state.t=Math.max(0,Math.min(maxTime,t));draw();}
$('play').onclick=()=>{if(state.t>=maxTime)state.t=0;state.playing=!state.playing;$('play').textContent=state.playing?'⏸ 停止':'▶ 再生';};
$('reset').onclick=()=>{state.playing=false;$('play').textContent='▶ 再生';seek(0);};
$('time').oninput=e=>seek(Number(e.target.value));
$('focus').onchange=e=>{state.focus=e.target.value;draw();};
for(const id of ['scale','bank','trails','labels','targets'])$(id).onchange=draw;
for(const el of document.querySelectorAll('.camera'))el.onchange=e=>setMode(Number(e.target.dataset.index),e.target.value);
for(const el of document.querySelectorAll('.jump'))el.onclick=()=>{seek(Number(el.dataset.time));if(el.dataset.camera)setMode(0,el.dataset.camera);};
for(const view of views){
 const list=$('events'+view.i);
 for(const e of view.run.events){const button=document.createElement('button');button.textContent=`${e.t}秒 ${e.text}`;button.title=e.range_km!==undefined?`初観測フレームでの距離 ${e.range_km.toFixed(1)} km / 高度差 ${e.altitude_advantage_km.toFixed(1)} km`:e.text;button.onclick=()=>{seek(e.t-15);if(e.target&&e.target.endsWith('E'))setMode(view.i,'escort');};list.append(button);}
 const canvas=view.canvas;
 canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);state.drag={i:view.i,x:e.clientX,y:e.clientY,startX:e.clientX,startY:e.clientY,moved:false};};
 canvas.onpointermove=e=>{const drag=state.drag;if(!drag||drag.i!==view.i)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(e.clientX-drag.startX)+Math.abs(e.clientY-drag.startY)>5)drag.moved=true;if(!drag.moved)return;
  if(['chase','side','front'].includes(cams[view.i].mode))setMode(view.i,'orbit');else if(cams[view.i].mode==='top')setMode(view.i,'overview');
  const indices=$('sync').checked?[0,1]:[view.i];for(const i of indices){cams[i].yaw-=dx*.008;cams[i].pitch=Math.max(.02,Math.min(1.54,cams[i].pitch+dy*.006));}drag.x=e.clientX;drag.y=e.clientY;draw();};
 canvas.onpointerup=e=>{const drag=state.drag;if(drag&&!drag.moved){const rect=canvas.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;const hit=view.hits.map(h=>({...h,d:Math.hypot(h.x-x,h.y-y)})).sort((a,b)=>a.d-b.d)[0];if(hit&&hit.d<22){state.focus=hit.name;$('focus').value=hit.name;draw();}}state.drag=null;};
 canvas.onpointercancel=()=>state.drag=null;
 canvas.onwheel=e=>{e.preventDefault();if(['chase','side','front'].includes(cams[view.i].mode))setMode(view.i,'orbit');const indices=$('sync').checked?[0,1]:[view.i];for(const i of indices)cams[i].distance=Math.max(.03,Math.min(650,cams[i].distance*Math.exp(e.deltaY*.001)));draw();};
}
for(const text of DATA.limitations){const p=document.createElement('p');p.textContent=text;$('limits').append(p);}
function tick(now){const dt=Math.min(.15,(now-state.last)/1000)||0;state.last=now;if(state.playing){state.t=Math.min(maxTime,state.t+dt*Number($('speed').value));draw();if(state.t>=maxTime){state.playing=false;$('play').textContent='▶ 再生';}}requestAnimationFrame(tick);}
window.addEventListener('resize',draw);draw();requestAnimationFrame(tick);
