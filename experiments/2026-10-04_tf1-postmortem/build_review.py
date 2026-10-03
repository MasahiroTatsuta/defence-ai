"""Offline interactive review of all pairs; no CDN or external service."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / 'analysis.json').read_text())
assert data['pair_count'] == len(data['pairs']) == 80 and len(data['events']) == 210
template = '''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TF1 160試合の事後診断</title><style>
body{font:15px/1.65 system-ui,sans-serif;max-width:1240px;margin:24px auto;padding:0 18px;color:#183047;background:#f6f8fb}h1{font-size:26px}p{max-width:980px}select,button{padding:7px;border:1px solid #bbc9d4;border-radius:5px;background:white;color:#183047;margin:4px}svg{background:white;border:1px solid #d9e2ea;border-radius:8px;width:100%;max-height:280px}table{border-collapse:collapse;background:white;width:100%;font-size:13px}td,th{padding:6px 9px;border-bottom:1px solid #e3eaf0;text-align:left;white-space:nowrap}th{position:sticky;top:0;background:#eaf0f5}tbody tr{cursor:pointer}tbody tr:hover{background:#e9f2fb}.scroll{overflow:auto;max-height:390px;margin:12px 0}.pos{color:#086342}.neg{color:#b02b39}.muted{color:#576879}#detail{background:white;padding:15px;border:1px solid #d9e2ea;border-radius:8px}a{color:#245e9a}label{display:inline-block;margin-right:14px}button{cursor:pointer}
</style><h1>TF1：全160試合の事後診断</h1>
<p>通常版AとTF1の80組。全原票を検査済みで、今回の性能標本追加は0です。対H4の差は1.18 SE、事前基準2 SE未満のため採用していません。</p>
<p class="muted">この画面の絞り込みは結果を見た後の診断です。小集団の勝敗や平均で採用判定を変えません。標的の護衛/戦闘機分類と味方飛翔弾の真値は診断用です。近接した発射は公式指令IDで対応したものではありません。</p>
<label>相手 <select id="opponent"><option value="all">すべて</option><option>H4</option><option>BenchMark</option></select></label>
<label>スコア差 <select id="outcome"><option value="all">すべて</option><option value="positive">上昇</option><option value="negative">低下</option><option value="equal">同点</option></select></label>
<label>最初の変更時の味方弾（真値） <select id="coverage"><option value="all">すべて</option><option value="yes">同標的にあり</option><option value="no">同標的になし</option><option value="unchanged">標的変更なし</option></select></label>
<button id="reset">条件を戻す</button><p id="count"></p><p class="muted">横軸は表示順、縦軸はTF1−Aのスコア差。大きな点は初変更時に同標的へ味方弾があった組です。点を選ぶと詳細が開きます。</p><svg id="plot" viewBox="0 0 1000 250" role="img" aria-label="各比較組のTF1と通常版のスコア差"></svg>
<div class="scroll"><table><thead><tr><th>seed</th><th>陣営</th><th>相手</th><th>A→TF1</th><th>スコア差</th><th>変更数</th><th>初変更 秒</th><th>初変更で味方弾</th><th>敵護衛向け実発射 A/TF1</th><th>自軍護衛 A/TF1</th></tr></thead><tbody id="pairs"></tbody></table></div>
<section id="detail">行またはグラフの点を選ぶと、標的変更の全判断を表示します。</section>
<p><a href="result.md">診断結果</a> · <a href="next_plan.md">次の仮説と診断仕様</a> · <a href="pairs.csv">80組CSV</a> · <a href="changed_events.csv">210判断CSV</a></p>
<script id="review-data" type="application/json">__DATA__</script><script>
'use strict';
const data=JSON.parse(document.getElementById('review-data').textContent), $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=x=>x===null?'—':Number(x).toFixed(4), alive=x=>x?'生存':'喪失';
function choose(index){const p=data.pairs.find(p=>p.tf1_index===index);if(!p)return;
const events=data.events.filter(e=>e.original_index===index);
$('detail').innerHTML=`<h2>${p.seed} / ${esc(p.color)} / ${esc(p.opponent)}</h2><p>${esc(p.a_outcome)} → ${esc(p.tf1_outcome)}、スコア ${num(p.a_score)} → ${num(p.tf1_score)}。実発射総数 ${p.a_missiles} → ${p.tf1_missiles}。</p><p class="muted">味方弾の真値と、同時刻の他Actorの自機弾観測を合算した数は別です。後者は、このActorが共有観測で受け取ったUUIDの証明になりません。発射欄は同機・同標的・指令後delay＋3秒以内の近接件数です。</p>`+
(events.length?'<div class="scroll"><table><thead><tr><th>時刻</th><th>自機</th><th>元標的→代替</th><th>RNorm/しきい値</th><th>残弾</th><th>味方弾 真値/他Actor観測</th><th>MWS</th><th>承認後サンプル追跡</th><th>近接実発射</th></tr></thead><tbody>'+events.map(e=>`<tr><td>${e.time_s}</td><td>${esc(e.asset)}</td><td>${esc(e.original_target)} → ${esc(e.chosen_target)}</td><td>${num(e.chosen_r_norm)} / ${num(e.shot_threshold)}</td><td>${e.remaining_missiles}</td><td>${e.teammate_same_target_physical} / ${e.teammate_same_target_observed_union}</td><td>${e.mws_count}</td><td>${e.chosen_tracked_ceil_due===null?'未記録':e.chosen_tracked_ceil_due?'あり':'なし'}</td><td>${e.nearby_same_asset_target_launches}</td></tr>`).join('')+'</tbody></table></div>':'<p>標的変更なし。通常版と全試合一致を検査済み。</p>');}
function render(){const o=$('opponent').value,d=$('outcome').value,c=$('coverage').value;
const rows=data.pairs.filter(p=>(o==='all'||p.opponent===o)&&(d==='all'||(d==='positive'?p.score_delta>0:d==='negative'?p.score_delta<0:p.score_delta===0))&&(c==='all'||(c==='unchanged'?p.changed_actions===0:c==='yes'?p.changed_actions>0&&p.first_change_teammate_covered_physical:p.changed_actions>0&&!p.first_change_teammate_covered_physical)));
$('count').textContent=`${rows.length}組を表示（全80組）。上昇 ${rows.filter(p=>p.score_delta>0).length} / 低下 ${rows.filter(p=>p.score_delta<0).length} / 同点 ${rows.filter(p=>p.score_delta===0).length}。この絞り込みは性能検定ではありません。`;
$('pairs').innerHTML=rows.map(p=>`<tr data-index="${p.tf1_index}"><td>${p.seed}</td><td>${esc(p.color)}</td><td>${esc(p.opponent)}</td><td>${esc(p.a_outcome)}→${esc(p.tf1_outcome)}</td><td class="${p.score_delta>0?'pos':p.score_delta<0?'neg':''}">${num(p.score_delta)}</td><td>${p.changed_actions}</td><td>${p.first_change_s===null?'—':p.first_change_s}</td><td>${p.changed_actions===0?'変更なし':p.first_change_teammate_covered_physical?'あり':'なし'}</td><td>${p.a_escort_target_launches} / ${p.tf1_escort_target_launches}</td><td>${alive(p.a_escort_alive)} / ${alive(p.tf1_escort_alive)}</td></tr>`).join('');
const svg=$('plot');svg.innerHTML='<line x1="40" x2="980" y1="125" y2="125" stroke="#aab9c7"/><text x="8" y="26">+0.8</text><text x="12" y="129">0</text><text x="8" y="238">−0.8</text>'+
rows.map((p,i)=>{const x=55+i*910/Math.max(rows.length-1,1),y=125-p.score_delta*130;return `<circle data-index="${p.tf1_index}" cx="${x}" cy="${y}" r="${p.first_change_teammate_covered_physical?6:4}" fill="${p.score_delta>0?'#11865c':p.score_delta<0?'#bc3544':'#75889a'}" style="cursor:pointer"><title>${p.seed} ${esc(p.color)} ${esc(p.opponent)} 差${num(p.score_delta)}${p.first_change_teammate_covered_physical?' 初変更時に味方弾あり':''}</title></circle>`;}).join('');
for(const e of document.querySelectorAll('[data-index]'))e.onclick=()=>choose(Number(e.dataset.index));}
for(const id of ['opponent','outcome','coverage'])$(id).addEventListener('change',render);
$('reset').onclick=()=>{for(const id of ['opponent','outcome','coverage'])$(id).value='all';render();};render();
</script></html>'''
payload = json.dumps(dict(pairs=data['pairs'], events=data['events']), ensure_ascii=False, allow_nan=False).replace('</', '<\\/')
(HERE / 'review.html').write_text(template.replace('__DATA__', payload))
print('review.html: 80 pairs / 210 events embedded')
