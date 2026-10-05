"""Document final checked results without changing policies or launch artifacts."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import json
import os

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-05_tf2-feedback-channel-retry'


def main():
    v=json.loads((HERE/'verification.json').read_text())
    state=json.loads((CAMPAIGN/'controller_state.json').read_text())
    start=json.loads((CAMPAIGN/'watcher_start.json').read_text())
    assert v['total_matches_verified']==172 and v['error_matches']==0
    assert v['aggregate']['independent_confirmation_eligible'] is False
    assert not v['aggregate']['negative2SE_flags']
    assert state['status']=='complete' and not state['active_jobs'] and not state['pending_jobs']
    for pid in (51631,51632):
        try: os.kill(pid,0)
        except ProcessLookupError: pass
        else: raise RuntimeError('Expected finished controller and caffeinate')
    jst=timezone(timedelta(hours=9))
    done=datetime.fromisoformat(state['observed_at']).astimezone(jst).strftime('%Y-%m-%d %H:%M:%S JST')
    verified=datetime.fromisoformat(v['finished_at']).astimezone(jst).strftime('%Y-%m-%d %H:%M:%S JST')
    wall=(datetime.fromisoformat(state['observed_at'])-datetime.fromisoformat(start['started_at'])).total_seconds()
    h4=v['aggregate']['statistics']['H4'];bench=v['aggregate']['statistics']['BenchMark']
    table='| 相手 | 通常A平均 | TF2F平均 | 対応差TF2F−A | 差のSE | 差/SE |\n|---|---:|---:|---:|---:|---:|\n'
    for opponent,stats in [('H4',h4),('BenchMark',bench)]:
        table+=f'| {opponent} | {stats["A_mean"]:.9f} | {stats["TF2F_mean"]:.9f} | {stats["paired_difference"]:+.9f} | {stats["paired_se"]:.9f} | {stats["difference_in_se"]:.6f} |\n'
    summary=f'**TF2F全172試合を回収完了・今回は不採用（{verified}）**: 前回以降88比較を追加し、診断12/6対・保存9状態厳密一致＋本比較160/80対/20 seed、対戦エラー0。95..117全23 Notebook各v1 complete、全{v["raw_files"]:,}成果物/{v["raw_bytes"]:,} bytesのSHA・実版/4セル/旧image/CPU/offline/指定Input版/環境/helper/Agent/L50/ZIPを照合。前回84原票は全SHA不変、新規88は独立原票再検査、全172結果をvalidator原本から再照合。対H4平均A {h4["A_mean"]:.6f}→TF2F {h4["TF2F_mean"]:.6f}、対応差{h4["paired_difference"]:+.6f}/SE{h4["paired_se"]:.6f}＝{h4["difference_in_se"]:.3f} SE。BenchMark差{bench["paired_difference"]:+.6f}＝{bench["difference_in_se"]:.3f} SE。独立Decimal計算と勝敗数照合成功、負の2 SE悪化フラグなし。主指標2 SE未満なので改善未確定・独立追試候補なし/no_candidate_selected。行動最大{v["max_conservative_action_seconds"]:.6f}秒/RSS{v["max_rss_gib"]:.6f} GiB。{done}に監視完了、全体9時間41分16.4秒、両PID終了・実行中/待機0。今回手動POST0、旧70/93のerror/原本/lockと現行Agent/L50/ZIP保持。以下は以前の履歴。'
    outcome=[]
    for opponent in ('H4','BenchMark'):
        for variant in ('A','TF2F'):
            counts=v['counts'][opponent+'/'+variant]
            outcome.append(f'- {opponent} / {variant}: {counts.get("win",0)}勝{counts.get("loss",0)}敗{counts.get("draw",0)}分。')
    result=f'''# TF2F全回収結果（{verified}）

診断12試合と本比較160試合、合計172試合を回収・照合した。対戦エラー0。主指標の差は0.049 SEで事前基準の正の2 SEを満たさないため、TF2Fは今回は不採用とし、独立追試へ進める候補は選ばない。現行Agent/L50/ZIPと正式`no_candidate_selected`を維持する。

{table}
各相手・各variant 40試合。20 seedそれぞれで赤青のスコアを平均してからTF2F−Aを取り、20個の対応差からSEを計算した。診断12試合と過去TF2標本を性能へ加算していない。H4/BenchMark・赤/青の負の2 SE悪化フラグはない。ただし2 SE未満を同等性の証明にはしない。以前のTF2比較とはseedが異なり、両実験の平均値からTF2とTF2Fの優劣は判定しない。

勝敗数は原本結果と照合済み。採否は勝率ではなく平均スコアと対応差/SEで判定する。

{chr(10).join(outcome)}

defence-ai95..117全23件の保存版1がlatest GETでcomplete。kernel ID、実保存4セル、実旧image、CPU・Private・Internet/GPU/TPU Off、各Notebook指定Input版を固定計画と照合。Input元defence-ai4版2・11/64/65/66版1の正常終了も確認した。元30/追加helper、環境、提出Agent、L50重み、提出ZIPは固定SHAに一致。

全{v['raw_files']:,}成果物/{v['raw_bytes']:,} bytesのサイズ・SHAを確認（各NotebookのAPI原本6ファイルも含む）。[前回84試合の独立原票検査](../2026-10-05_tf2f-progress-recovery/final_verification.json)は報告/原票inventory/全ファイルのSHA不変を確認して再利用し、新規88試合をverify_jobで独立再検査した。全23報告が監視器報告と一致し、全172スコア/勝敗/資産数等をvalidation_results原本から再照合した。識別重複0・欠損0・NaN0。20 seed/赤青/2相手/A・TF2Fの160条件が揃っている。

別算術ではDecimal精度50で平均とSE=sqrt(sum((d−mean)^2)/(n(n−1)))を計算し、全主/副統計を1e−12以内で照合。全相手/陣営フラグも一致。[独立検算](independent_statistics.json)と[seed対応差CSV](seed_differences.csv)へ保存した。

診断6対と保存9状態は元TF2全アンカー、介入前の物理/NN/RNG/射撃、元・介入入力による行動/hidden/RNGの完全一致に合格。変更0対照は全試合一致。射撃6値以外のbytes、実Agent履歴/物理/RNGのその場不変、全{v['nn_forward_calls_verified']:,}推論のmask/logits/hidden検査も合格。NaN/+inf/合法-inf/hidden異常0、禁止スロットの正規-infのみ許容。診断どおりの経路変更が動いたことは確認できたが、平均スコア改善は未確定。旧70のhidden差の原因を解明したという意味ではない。

行動時間の保守的合計最大{v['max_conservative_action_seconds']:.9f}秒（3秒）、最大RSS{v['max_rss_gib']:.9f} GiB（7.5 GiB）、最大試合外側時間{v['max_match_wall_seconds']:.9f}秒（1,800秒）。制限は緩和していない。今回は実験モジュールの確認であり、TF2F提出ZIPを作成/検査/提出したものではない。提出前残課題も完了扱いにしない。

監視は{done}にcomplete。開始から{wall:.3f}秒（9時間41分16.4秒）、診断/比較の全原票検査と自動回収を終え、監視51631/caffeinate51632は終了した。実行中/待機/失敗ジョブ0。今回手動POST・再Save・再対戦0。旧70/93のerror/failed/原本/POST lockは保持した。通常idle sleep抑制も終了。

[全検査の記録](verification.json) / [latest GET・実版照合](live_api_verification.json) / [終了状態](controller_snapshot.json) / [次の作業と解釈の限界](next_steps.md)。
'''
    (HERE/'result.md').write_text(result)
    (HERE/'next_steps.md').write_text('''# 次の作業

TF2Fの改善は今回確認できず、事前条件を満たす独立追試候補はない。今回の全172試合の再実行と追加学習は不要。新規Notebook/Agent/ZIPは作成していない。実行中/待機0。

次は保存済みA/TF2F全80対で、履歴変更が起きた時点と後続操縦・物理射撃・勝敗を確認し、別の単一仮説を選ぶ根拠を整理する。勝敗で選んだ事後小集団や、異なるseedの過去TF2平均を改善根拠へ転用しない。今回の診断は入力経路の動作確認であり、性能の優位や履歴入力が無意味という証拠ではない。

新しい候補を実装する前に変更前コミットを保存し、測定条件と採否基準を固定する。現行Agent/L50/ZIP・正式no_candidate_selectedは維持。提出前残検査はdocs/CPU_VALIDATION_STATUS.mdの残課題を参照する。
''')
    for rel,prefix in [('docs/HANDOFF.md','../'),('docs/CPU_VALIDATION_STATUS.md','../'),('kaggle_nb/notebooks/notebook_cells.md','../../')]:
        target=ROOT/rel;old=target.read_text();n=old.index('\n')
        entry=summary+'\n[全回収結果・採否・独立検算]('+prefix+'experiments/2026-10-05_tf2f-final-recovery/result.md)。\n\n'
        target.write_text(old[:n+1]+'\n'+entry+old[n+1:].lstrip('\n'))
    log=ROOT/'docs/decision_log.md'
    log.write_text(log.read_text()+'\n## 2026-10-05 — TF2F全172試合の回収完了、事前2 SE基準未達で不採用\n\n'+summary+'\n\n前回独立検査済み84原票は全SHA不変を確認し、新規88の原票を再検査。全172結果原本のスコア/勝敗を再照合し、Decimal精度50の別算術でseed赤青平均の対応差/SEと相手/陣営フラグを検算。診断経路の正しい動作と平均スコア改善は区別する。旧TF2とはseedが違い平均値の直接比較をしない。次は既存80対のログに基づく別仮説の検討、未着手・次候補未選定。性能追加160/診断12を分離し、独立追試/自動採用なし。Agent/重み/ZIP/環境/評価制限・旧70/93失敗保持。ローカルASRC/torch/Rayなし。\n\n[全回収記録と根拠](../experiments/2026-10-05_tf2f-final-recovery/result.md)。\n')
    print('最終結果と引き継ぎ4文書を更新:',verified)


if __name__=='__main__': main()
