"""Standalone, interactive presentation of recorded opportunities."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def render():
    data = json.loads((HERE / 'analysis.json').read_text())
    payload = json.dumps(dict(rows=data['opportunities'], totals=data['totals'],
                              cases=data['cases']), ensure_ascii=False).replace('</', '<\\/')
    template = r'''<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>L50 射撃機会の確認</title>
<style>
body{font:15px/1.6 system-ui,sans-serif;color:#163044;background:#f3f6f8;margin:0;padding:24px}
main{max-width:1300px;margin:auto}h1{font-size:25px}h2{font-size:19px}
.card{background:white;padding:18px;margin:14px 0;border-radius:10px}.note{color:#536574}
label{display:inline-block;margin-right:14px}select{padding:6px;font-size:15px}.scroll{overflow:auto}
table{border-collapse:collapse;width:100%;font-size:13px;white-space:nowrap}th,td{text-align:left;padding:8px;border-bottom:1px solid #d9e1e7}
th{background:#edf3f7}tr.active{background:#dfeff6}svg{width:100%;min-width:680px;height:195px}
circle{cursor:pointer;stroke:white;stroke-width:2}circle:focus{stroke:#152b3e;stroke-width:3}
button{font:inherit;padding:4px 10px;background:white;border:1px solid #9aa8b5;border-radius:5px}
.detail{white-space:pre-line}.legend span{margin-right:18px}.green{color:#137955}.orange{color:#ab5a00}
</style><main><h1>L50：別標的への射撃機会</h1>
<p>defence-ai13 の回収ログを読む画面です。候補の行動を実行したシミュレーションではありません。</p>
<div class="card" id="summary"></div>
<div class="card"><label>条件 <select id="case"><option value="all">すべて</option><option>C01</option><option>C02</option><option>C03</option><option>C04</option></select></label>
<label><input type="checkbox" id="guard">重複射撃を避ける案の対象だけ</label>
<label><input type="checkbox" id="escort">元の選択が敵護衛機Eだった場面だけ</label>
<p class="note">点をクリックすると機体・標的・残弾を表示します。横軸は試合開始からの秒数。各条件で試合長が異なります。</p>
<p class="legend"><span class="green">● 切替候補あり</span><span class="orange">● 自機の既発射弾があり候補を除外</span></p>
<div id="charts"></div></div>
<div class="card detail" id="detail" aria-live="polite">点または表の「詳細」を選択してください。</div>
<div class="card"><p id="count"></p><div class="scroll"><table><thead><tr><th>条件</th><th>秒</th><th>自機</th><th>元の標的</th><th>条件を通る標的</th><th>重複を避ける案</th><th>残弾</th><th>自機の既発射弾</th><th></th></tr></thead><tbody id="rows"></tbody></table></div></div>
<div class="card note">39判断は26の連続区間を含み、独立39試合・追加39発ではありません。33判断の「重複を避ける案」は真値ログによる事後見積もりです。実装時にはAgentが取得できる自機のミサイル観測で判定し、値の一致を確認する必要があります。敵Eや機体名の分類は診断用で、候補の入力には使いません。承認待ち時間後の追跡も元の試合の記録です。候補を実行した後の追跡継続・発射・命中・得点は未検証です。</div>
</main><script>
const data=__DATA__, el=id=>document.getElementById(id);
const short=x=>x==null?'除外':x.split('/').pop(), fmt=x=>x==null?'不明':Number(x).toFixed(3), esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const svgNS='http://www.w3.org/2000/svg';
const node=(kind,attrs,text)=>{const n=document.createElementNS(svgNS,kind);for(const[k,v]of Object.entries(attrs))n.setAttribute(k,v);if(text!=null)n.textContent=text;return n};
el('summary').textContent=`39判断 / 49標的行 / 26連続区間。元の選択が敵護衛機E：22判断。同じ標的へ自機の弾が既に飛ぶ最小射程指標案：8判断。重複を避ける案の対象：33判断。改善効果は未検証。`;
function detail(r){el('detail').textContent=`${r.case} ／ ${r.time_s}秒 ／ ${short(r.asset)}\n元の標的：${short(r.original_target)}　射程指標 ${fmt(r.original_r_norm)}\n全条件を通る最小指標の標的：${short(r.proposed_target)}　指標 ${fmt(r.proposed_r_norm)}　しきい値 ${r.threshold}\n重複を避ける案：${short(r.guarded_target)}\n残弾 ${r.remaining_missiles} ／ 承認待ち ${r.queue_count} ／ MWS警報数 ${r.mws_count}\n最小指標の標的へ飛ぶ弾：自機 ${r.own_live_missiles_to_proposed}、味方全体 ${r.team_live_missiles_to_proposed}\n承認待ちの設定 ${r.delay_s}秒。元の試合の${r.baseline_ceil_due_s}秒サンプルでの追跡：${r.proposed_tracked_at_ceil_due?'あり':'なしまたは不明'}\n元の試合でこの後に自機が敵護衛機へ撃つ弾：${r.baseline_later_asset_escort_shots}発。候補がこの数を維持する保証はありません。`;}
function render(){const chosen=el('case').value, filtered=data.rows.filter(r=>(chosen==='all'||r.case===chosen)&&(!el('guard').checked||r.guarded_target!=null)&&(!el('escort').checked||r.original_target_is_escort));
 el('count').textContent=`表示中：${filtered.length}判断`;el('rows').replaceChildren();el('charts').replaceChildren();
 for(const c of data.cases.filter(c=>chosen==='all'||c.case===chosen)){const h=document.createElement('h2');h.textContent=`${c.case} ／ 試合長 ${c.duration_s}秒 ／ 元の該当 ${c.opportunities}判断`;el('charts').append(h);const box=document.createElement('div');box.className='scroll';const s=node('svg',{viewBox:'0 0 1060 195',role:'img','aria-label':`${c.case} 機体別の射撃機会`});box.append(s);el('charts').append(box);
  for(let i=0;i<4;i++){const y=32+i*36;s.append(node('text',{x:4,y:y+5,'font-size':14},`F${i+1}`),node('line',{x1:55,y1:y,x2:1030,y2:y,stroke:'#d8e2e8'}));}
  for(let t=0;t<=c.duration_s;t+=150){const x=55+t/c.duration_s*975;s.append(node('line',{x1:x,y1:18,x2:x,y2:151,stroke:'#edf1f5'}),node('text',{x,y:178,'font-size':11,'text-anchor':'middle'},String(t)));}
  for(const r of filtered.filter(r=>r.case===c.case)){const i=Number(short(r.asset).slice(-1))-1,x=55+r.time_s/c.duration_s*975,y=32+i*36;const dot=node('circle',{cx:x,cy:y,r:5,fill:r.guarded_target==null?'#be6b14':'#17825b',tabindex:0,role:'button','aria-label':`${r.time_s}秒 ${short(r.asset)}`});dot.append(node('title',{},`${r.time_s}秒 ${short(r.asset)}：${short(r.original_target)} → ${short(r.guarded_target)}`));dot.addEventListener('click',()=>detail(r));dot.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();detail(r)}});s.append(dot);}
 }
 for(const r of filtered){const tr=document.createElement('tr');tr.innerHTML=`<td>${esc(r.case)}</td><td>${r.time_s}</td><td>${esc(short(r.asset))}</td><td>${esc(short(r.original_target))}</td><td>${esc(short(r.proposed_target))}</td><td>${esc(short(r.guarded_target))}</td><td>${r.remaining_missiles}</td><td>${r.own_live_missiles_to_proposed}</td><td><button>詳細</button></td>`;tr.querySelector('button').addEventListener('click',()=>{detail(r);for(const row of el('rows').children)row.classList.remove('active');tr.classList.add('active')});el('rows').append(tr);}
}
for(const id of ['case','guard','escort'])el(id).addEventListener('change',render);render();
</script></html>'''
    (HERE / 'review.html').write_text(template.replace('__DATA__', payload))


if __name__ == '__main__':
    render()
