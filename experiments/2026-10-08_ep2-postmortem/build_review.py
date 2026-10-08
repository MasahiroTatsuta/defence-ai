"""Self-contained local diagnostic explorer, no external service/assets."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
with (HERE/'pairs.csv').open() as f: pairs = list(csv.DictReader(f))
with (HERE/'changed_events.csv').open() as f: events = list(csv.DictReader(f))
payload = json.dumps(dict(pairs=pairs,events=events),ensure_ascii=False).replace('<','\\u003c')
html = r'''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>EP2 全80対の事後診断</title><style>
body{font:15px/1.65 system-ui,sans-serif;color:#263348;background:#f5f7fa;margin:24px auto;max-width:1100px;padding:0 18px}h1{font-size:25px}h2{font-size:19px}select,button{font:inherit;padding:5px;border:1px solid #ccd2da;border-radius:5px;background:white}label{margin-right:18px;display:inline-block}.panel{background:white;padding:20px;border-radius:10px;margin:16px 0}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;white-space:nowrap}td,th{text-align:left;padding:8px;border-bottom:1px solid #e4e9ef}tbody tr[data-id]{cursor:pointer}tbody tr[data-id]:hover{background:#eaf2fa}.hint{color:#5a6370}.up{color:#08744b}.down{color:#b43038}svg{width:100%;max-width:650px;display:block;margin:auto}a{color:#235e91}
</style><h1>EP2 全80対の事後診断</h1>
<p>主指標は対H4 −0.923 SE、対BenchMark −0.045 SE。EP2は不採用。以下は既存ログの説明で、部分集団を採用根拠や新しい性能標本にしません。</p>
<div class="panel"><label>相手 <select id="opponent"><option value="all">すべて</option><option>H4</option><option>BenchMark</option></select></label>
<label>標的変更 <select id="changed"><option value="all">すべて</option><option value="yes">あり</option><option value="no">なし</option></select></label>
<label>対応スコア <select id="outcome"><option value="all">すべて</option><option value="up">上昇</option><option value="down">低下</option><option value="same">同点</option></select></label>
<button id="reset">条件をリセット</button><p id="count"></p><h2>変更前と変更後の標的の距離変化率</h2>
<p class="hint">横軸＝元標的、縦軸＝変更標的。負は護衛へ接近、正は離隔（m/s）。速度はその時点の観測値で、敵の意図や発射済みミサイルの脅威を示しません。</p><div id="plot"></div>
<div class="scroll"><table><thead><tr><th>seed/陣営/相手</th><th>スコア差</th><th>変更数</th><th>護衛生存 A→EP2</th><th>実発射 A→EP2</th></tr></thead><tbody id="pairs"></tbody></table></div></div>
<div id="detail" class="panel"></div><p class="hint">敵の機種ラベル、物理飛翔弾、承認待ちは診断専用です。近接発射は指令IDのない関連付けで、変更による発射と断定しません。共有弾のActor側録はありません。</p>
<script id="review-data" type="application/json">__PAYLOAD__</script><script>
const data=JSON.parse(document.getElementById('review-data').textContent),$=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=(x,n=3)=>x===''||x===null?'未記録':Number(x).toFixed(n);
const alive=x=>x==='True'?'生存':'喪失';
function choose(id){const p=data.pairs.find(p=>Number(p.pair_id)===Number(id));if(!p)return;
const es=data.events.filter(e=>e.pair_id===p.pair_id);
$('detail').innerHTML=`<h2>${esc(p.seed)} / ${esc(p.color)} / ${esc(p.opponent)}</h2><p>スコア ${num(p.A_score,6)}→${num(p.EP2_score,6)}、勝敗 ${esc(p.A_outcome)}→${esc(p.EP2_outcome)}。護衛 ${alive(p.A_escort_alive)}→${alive(p.EP2_escort_alive)}。実発射 ${esc(p.A_missiles)}→${esc(p.EP2_missiles)}、射撃指令 ${esc(p.A_commands)}→${esc(p.EP2_commands)}。</p>`+
(es.length?'<div class="scroll"><table><thead><tr><th>時刻/自機</th><th>元→変更</th><th>距離 km 元→変更</th><th>距離変化 m/s 元→変更</th><th>RNorm 元→変更</th><th>同標的 物理弾/承認待ち/同時指令</th><th>近接同機発射</th></tr></thead><tbody>'+es.map(e=>`<tr><td>${esc(e.time_s)} / ${esc(e.asset)}</td><td>${esc(e.original_target)}→${esc(e.target)}</td><td>${num(Number(e.original_escort_distance_m)/1000,1)}→${num(Number(e.escort_distance_m)/1000,1)}</td><td>${num(e.original_range_rate_mps,1)}→${num(e.escort_range_rate_mps,1)}</td><td>${num(e.original_r_norm)}→${num(e.chosen_r_norm)}</td><td>${esc(e.team_same_target_physical)} / ${esc(e.teammate_pending_same_target)} / ${esc(e.same_frame_other_accepted_same_target)}</td><td>${esc(e.nearby_same_asset_target_launches)}</td></tr>`).join('')+'</tbody></table></div>':'<p>標的変更なし。全原票一致を検査し、スコア・勝敗・護衛・発射数は一致しています。</p>');}
function render(){const ps=data.pairs.filter(p=>($('opponent').value==='all'||p.opponent===$('opponent').value)&&($('changed').value==='all'||(Number(p.changed_actions)>0)===$('changed').value.startsWith('y'))&&($('outcome').value==='all'||($('outcome').value==='up'?Number(p.score_delta)>0:$('outcome').value==='down'?Number(p.score_delta)<0:Number(p.score_delta)===0)));
const ids=new Set(ps.map(p=>p.pair_id)),es=data.events.filter(e=>ids.has(e.pair_id));
$('count').textContent=`${ps.length}対 / ${es.length}標的変更（事後記述のみ）`;
$('pairs').innerHTML=ps.map(p=>`<tr data-id="${esc(p.pair_id)}"><td>${esc(p.seed)} / ${esc(p.color)} / ${esc(p.opponent)}</td><td class="${Number(p.score_delta)>0?'up':Number(p.score_delta)<0?'down':''}">${num(p.score_delta,6)}</td><td>${esc(p.changed_actions)}</td><td>${alive(p.A_escort_alive)}→${alive(p.EP2_escort_alive)}</td><td>${esc(p.A_missiles)}→${esc(p.EP2_missiles)}</td></tr>`).join('');
const extent=Math.max(100,...es.flatMap(e=>[Math.abs(Number(e.original_range_rate_mps)),Math.abs(Number(e.escort_range_rate_mps))])),x=v=>325+Number(v)/extent*245,y=v=>280-Number(v)/extent*210;
$('plot').innerHTML='<svg viewBox="0 0 650 560" role="img" aria-label="元と変更標的の距離変化率"><rect x="80" y="70" width="490" height="420" fill="#f5f7fa"/><path d="M80 280H570M325 70V490" stroke="#9daaba"/>'+es.map(e=>`<circle cx="${x(e.original_range_rate_mps)}" cy="${y(e.escort_range_rate_mps)}" r="4" fill="${Number(e.escort_range_rate_mps)>=0?'#ce7330':'#227b8d'}" opacity=".65"><title>${esc(e.seed)} ${esc(e.asset)} ${esc(e.time_s)}秒</title></circle>`).join('')+'<text x="75" y="525" font-size="13">接近 ← 元標的 → 離隔</text><text x="340" y="65" font-size="13">変更標的：離隔</text><text x="340" y="510" font-size="13">変更標的：接近</text></svg>';
for(const tr of document.querySelectorAll('tr[data-id]'))tr.onclick=()=>choose(tr.dataset.id);
if(ps.length)choose(ps[0].pair_id);else $('detail').textContent='該当する対はありません。';}
for(const id of ['opponent','changed','outcome'])$(id).addEventListener('change',render);
$('reset').onclick=()=>{for(const id of ['opponent','changed','outcome'])$(id).value='all';render();};render();
</script></html>'''
(HERE/'review.html').write_text(html.replace('__PAYLOAD__',payload))
print('全80対の対話診断を保存:',HERE/'review.html')
