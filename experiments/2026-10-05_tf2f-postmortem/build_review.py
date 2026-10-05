"""Offline comparison browser for all80 pairs and interventions."""
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
data=json.loads((HERE/'analysis.json').read_text())
assert len(data['pairs'])==80
template='''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TF2F 全80対の診断</title>
<style>body{font:15px/1.65 system-ui,sans-serif;margin:24px auto;max-width:1250px;padding:0 18px;background:#f6f8fb;color:#183047}h1{font-size:26px}select,button{padding:7px;margin:4px;border:1px solid #bbc9d4;border-radius:5px;background:white;color:#183047}label{display:inline-block;margin-right:10px}table{border-collapse:collapse;width:100%;font-size:13px;background:white}th,td{padding:6px 9px;border-bottom:1px solid #e3eaf0;text-align:left;white-space:nowrap}th{position:sticky;top:0;background:#eaf0f5}tbody tr:hover{background:#e9f2fb}#pairs tr,button{cursor:pointer}.scroll{overflow:auto;max-height:390px;margin:12px 0}svg{background:white;border:1px solid #d9e2ea;border-radius:8px;width:100%;max-height:280px}#detail{background:white;padding:15px;border:1px solid #d9e2ea;border-radius:8px}.muted{color:#576879}.pos{color:#086342}.neg{color:#b02b39}a{color:#245e9a}</style>
<h1>TF2F：全80対の事後診断</h1>
<p>通常L50（A）とTF2Fの固定160試合。対H4の対応差は0.049 SE、採用基準2 SE未満で今回は不採用です。追加対戦・学習・性能標本は0。</p>
<p class="muted">絞り込みは記録を調べるための操作です。事後小集団の成績で採否を変更しません。敵護衛の分類・承認待ちの真値は診断用です。近接した発射を指令による発射と断定しません。</p>
<label>相手 <select id="opponent"><option value="all">すべて</option><option>H4</option><option>BenchMark</option></select></label>
<label>スコア差 <select id="outcome"><option value="all">すべて</option><option value="up">上昇</option><option value="down">低下</option><option value="same">同点</option></select></label>
<label>標的変更 <select id="changed"><option value="all">すべて</option><option value="yes">あり</option><option value="no">なし</option></select></label>
<label>次判断で6値以外の親入力差 <select id="parent"><option value="all">すべて</option><option value="yes">あり</option><option value="no">なし</option><option value="unknown">比較不能</option><option value="unchanged">標的変更なし</option></select></label>
<button id="reset">条件を戻す</button><p id="count"></p>
<svg id="plot" viewBox="0 0 1000 250" role="img" aria-label="各対のTF2FとAのスコア差"></svg>
<div class="scroll"><table><thead><tr><th>seed</th><th>陣営</th><th>相手</th><th>A→TF2F</th><th>スコア差</th><th>変更数</th><th>初変更 秒</th><th>次判断6値以外の差</th><th>最初の操縦分岐 秒</th><th>実発射 A/TF2F</th></tr></thead><tbody id="pairs"></tbody></table></div>
<section id="detail">行または点を選ぶと、入力・操縦の分岐と全標的変更を表示します。</section>
<p><a href="result.md">診断結果</a> · <a href="next_plan.md">次の診断仕様</a> · <a href="pairs.csv">80対CSV</a> · <a href="changed_events.csv">全変更CSV</a></p>
<script id="review-data" type="application/json">__DATA__</script><script>
'use strict';
const data=JSON.parse(document.getElementById('review-data').textContent),$=id=>document.getElementById(id);
const esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=x=>x===null?'—':Number(x).toFixed(4),time=x=>x===null?'未観測':String(x);
function parentState(p){return !p.changed_actions?'unchanged':!p.changed_actors_at_next?'unknown':p.next_other_parent_differences?'yes':'no';}
function choose(id){const p=data.pairs.find(x=>x.pair_id===id);if(!p)return;const es=data.events.filter(e=>e.pair_id===id);
$('detail').innerHTML=`<h2>${p.seed} / ${esc(p.color)} / ${esc(p.opponent)}</h2><p>${esc(p.a_outcome)}→${esc(p.b_outcome)}、スコア ${num(p.a_score)}→${num(p.b_score)}。実発射 ${p.a_missiles}→${p.b_missiles}、射撃指令 ${p.a_fire_commands}→${p.b_fire_commands}。</p><p>初変更 ${time(p.first_change_s)}秒、履歴入力変更 ${time(p.first_channel_change_s)}秒、最初の味方操縦分岐 ${time(p.first_team_steering_divergence_s)}秒。共通記録は${time(p.last_common_s)}秒まで。</p><p>次判断で比較できた変更機 ${p.changed_actors_at_next}機、射撃6値の差 ${p.next_shot_feedback_differences}機、6値以外の親入力差 ${p.next_other_parent_differences}機。異なる観測抜粋: ${esc(p.next_observation_blocks_different.join(', ')||'未観測または差なし')}。</p>`+
(es.length?'<div class="scroll"><table><thead><tr><th>時刻</th><th>自機</th><th>元標的→代替</th><th>RNorm/しきい値</th><th>残弾</th><th>他機承認待ち/同時指令</th><th>MWS</th><th>承認後追跡</th><th>近接同機発射</th></tr></thead><tbody>'+es.map(e=>`<tr><td>${e.time_s}</td><td>${esc(e.asset)}</td><td>${esc(e.original_target)}→${esc(e.chosen_target)}</td><td>${num(e.chosen_r_norm)}/${num(e.shot_threshold)}</td><td>${e.remaining_missiles}</td><td>${e.teammate_pending_same_chosen}/${e.same_frame_other_accepted_same_chosen}</td><td>${e.mws_count}</td><td>${e.chosen_tracked_ceil_due===null?'未記録':e.chosen_tracked_ceil_due?'あり':'なし'}</td><td>${e.nearby_same_asset_target_launches}</td></tr>`).join('')+'</tbody></table></div>':'<p>標的変更なし。スコア・発射数・勝敗は一致しています。</p>')+
'<p class="muted">観測抜粋の比較であり、全観測/hiddenを復元した再推論ではありません。近接発射は同機・同標的・指令後delay＋3秒以内の関連候補です。</p>';}
function render(){const o=$('opponent').value,d=$('outcome').value,c=$('changed').value,h=$('parent').value;
const ps=data.pairs.filter(p=>(o==='all'||p.opponent===o)&&(d==='all'||(d==='up'?p.score_delta>0:d==='down'?p.score_delta<0:p.score_delta===0))&&(c==='all'||(c==='yes'?p.changed_actions>0:p.changed_actions===0))&&(h==='all'||parentState(p)===h));
$('count').textContent=`${ps.length}対を表示（全80対）。上昇 ${ps.filter(p=>p.score_delta>0).length} / 低下 ${ps.filter(p=>p.score_delta<0).length} / 同点 ${ps.filter(p=>p.score_delta===0).length}。この絞り込みは性能検定ではありません。`;
$('pairs').innerHTML=ps.map(p=>`<tr data-index="${p.pair_id}"><td>${p.seed}</td><td>${esc(p.color)}</td><td>${esc(p.opponent)}</td><td>${esc(p.a_outcome)}→${esc(p.b_outcome)}</td><td class="${p.score_delta>0?'pos':p.score_delta<0?'neg':''}">${num(p.score_delta)}</td><td>${p.changed_actions}</td><td>${time(p.first_change_s)}</td><td>${({unknown:'比較不能',unchanged:'変更なし',yes:'あり',no:'なし'})[parentState(p)]}</td><td>${time(p.first_team_steering_divergence_s)}</td><td>${p.a_missiles}/${p.b_missiles}</td></tr>`).join('');
$('plot').innerHTML='<line x1="40" x2="980" y1="125" y2="125" stroke="#aab9c7"/><text x="8" y="26">+1</text><text x="12" y="129">0</text><text x="8" y="238">−1</text>'+ps.map((p,i)=>`<circle data-index="${p.pair_id}" cx="${55+i*910/Math.max(ps.length-1,1)}" cy="${125-p.score_delta*110}" r="4" fill="${p.score_delta>0?'#11865c':p.score_delta<0?'#bc3544':'#75889a'}" style="cursor:pointer"><title>${p.seed} ${esc(p.color)} ${esc(p.opponent)} 差${num(p.score_delta)}</title></circle>`).join('');
for(const el of document.querySelectorAll('[data-index]'))el.onclick=()=>choose(Number(el.dataset.index));}
for(const id of ['opponent','outcome','changed','parent'])$(id).addEventListener('change',render);
$('reset').onclick=()=>{for(const id of ['opponent','outcome','changed','parent'])$(id).value='all';render();};render();
</script></html>'''
payload=json.dumps(dict(pairs=data['pairs'],events=data['events']),ensure_ascii=False,allow_nan=False).replace('</','<\\/')
(HERE/'review.html').write_text(template.replace('__DATA__',payload))
print('review.html: 全80対と',len(data['events']),'変更を埋込み')
