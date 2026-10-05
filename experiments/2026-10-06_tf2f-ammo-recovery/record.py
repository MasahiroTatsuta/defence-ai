"""Japanese recovery report and handoff; preserve all campaign failure artifacts."""
from datetime import datetime,timezone,timedelta
from pathlib import Path
import json
import re
import hashlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    v=read(HERE/'verification.json');failure=read(HERE/'failed_replay_analysis.json');independent=read(HERE/'independent_verification.json')
    assert independent['status']=='passed' and v['capture_matches_verified']==6 and v['replay_inferences_verified']==4
    jst=timezone(timedelta(hours=9))
    verified=datetime.fromisoformat(v['finished_at']).astimezone(jst).strftime('%Y-%m-%d %H:%M:%S JST')
    stopped=datetime.fromisoformat(v['controller_ended_at']).astimezone(jst).strftime('%Y-%m-%d %H:%M:%S JST')
    hidden=failure['hidden_difference'];logits=failure['logit_difference']
    table='| Notebook | 保存版 | API状態 | 独立検査結果 |\n|---|---:|---|---|\n'
    for row in read(HERE/'live_api_verification.json')['jobs']:
        result='捕捉2試合・全原票再現成功' if row['job'] in (1,3,4) else '元/反復/残弾介入4推論成功' if row['job']==2 else '元入力1推論でhidden不一致、後続7未実行'
        table+=f'| {row["kernel"].split("/")[-1]} | {row["version"]} | {row["status"]} | {result} |\n'
    result=f'''# TF2F残弾診断の回収結果（{verified}）

全5 Notebookの出力を回収・独立検査した。捕捉6試合/6状態は成功・対戦エラー0。再推論は12予定のうち4成功・1失敗・7未実行で、3条件すべての診断は完了していない。失敗したdefence-ai122版1の原本・error/failed状態・POST lockを保持し、今回はGETのみで確認した。新規開始・再Save・再対戦・学習・性能標本追加0。

{table}
最初の条件（seed26100526/Red/H4、Red/RedF1の300秒）では、A元入力・TF2F元入力・TF2F同入力反復が保存済みの行動/hidden/RNG advance/logitsを完全再現した。TF2Fの親残弾1値だけを1→2へ戻すと、旋回選択turnは9→4へ変わり、行動全体が同時刻Aと一致した。pitch/射撃間隔/射撃しきい値/標的の選択は同じ。元観測の他bytes/マスク、推論前hiddenとRNG、実Agent残弾/発射状態は変更していない。

したがって、この保存状態・同じ他入力/hidden/RNGに限って、残弾1値が旋回選択へ影響することを確認できた。ただし、残弾を戻した後も観測全体・logits・hiddenはAと一致しない。A/TF2F間には味方ミサイル特徴18値・マスク1値の差が残り、それらを保持したままの介入だからである。全後続操縦分岐・勝敗・平均性能の原因を残弾だけと断定しない。事後選択1例の1判断診断で、新しい方策の性能検証ではない。

243秒の条件も、捕捉したA/TF2Fの推論前hidden/RNGは同じで、親残弾5→4と味方ミサイル特徴18値/マスク1値に差がある。519秒の陰性対照は、捕捉時の全観測・推論前hidden/RNGがA/TF2Fで一致した。両条件の再推論は未完了で、519秒の介入対照を成功扱いにはしていない。[全入力の比較](captured_input_comparison.json)へ元bytesに基づく差を保存した。

defence-ai122は、243秒条件の最初のA元入力1forwardで`original hidden mismatch`となった。保存hiddenと再計算hiddenの512値中{hidden['changed_elements']}値が異なり、最大絶対差{hidden['max_absolute_finite_difference']:.12g}。logitsも{logits['changed_elements']}値が異なり、有限値の最大差{logits['max_absolute_finite_difference']:.12g}。合法logits/hiddenは健全で、禁止マスクに対応する正常な−infのみを含み、NaN/+inf/合法−inf/非有限hiddenはない。元行動のassertは通過したと凍結コードの順序とtracebackから推定できるが、乱数advanceとlogitsの元一致assertには未到達。失敗時のresult.jsonは保存されておらず、推論後RNGなどの完全な側録は残っていない。

捕捉と成功した4推論のCPUはIntel Xeon @2.20GHz、失敗推論はAMD EPYC 7B12だった。どちらもtorch CPU capability AVX2・torch thread1・interop2・deterministic algorithms有効。torch設定文字列と指定ライブラリ/Agent/重み/ZIP/入力原本は照合済み。CPUのvendor/model差は観測したが、同一CPUでの反復・完全な失敗側録がないので原因をCPU差と確定しない。小さな数値差を許容して通過させたり、hidden一致ゲートを緩めたりしていない。[失敗の成分差・実行環境・限界](failed_replay_analysis.json) / [全CPU記録](cpu_comparison.json)。

全{v['raw_files']:,}原本/{v['raw_bytes']:,} bytesのサイズとSHAを確認（各NotebookのAPI原本6点を含む）。最新GETで118〜121各v1 complete・122 v1 error、kernel ID・保存4セル・実旧image・CPU/Private/offline/Input実版を照合し、fetch_kernel.pyの読取りで全出力名と最終ログSHAが保存inventoryと同じことを確認した。Input4 v2・11/98/114 v1はcomplete。新たなダウンロードが必要な欠損はなく、監視器が回収済みの原本を保持した。

正常4 jobはverify_jobで全原票/保存6状態/捕捉前後不変/固定A・TF2Fアンカー/各推論を独立再検査し、監視器報告と一致。失敗jobも全inventory、版/設定/環境/元30・追加helper/固定Agent/L50/ZIP、元入力snapshot SHA、健全な生logits/hidden、停止箇所を別途検査した。独立のstdlib再検算でも、元入力・同入力反復の完全一致、残弾17列だけの変更、A行動一致とA入力/hidden不一致の区別、5実行=4成功+1失敗、12予定=4成功+1失敗+7未実行を確認した。Macでtorch/Ray/ASRCAISim1を起動せず、pickleをロードしていない。

捕捉の保守的行動合計最大{v['max_capture_action_seconds']:.9f}秒、RSS最大{v['max_capture_rss_gib']:.9f} GiB。成功再推論は最大{v['max_successful_replay_action_seconds']:.9f}秒/RSS{v['max_successful_replay_rss_gib']:.9f} GiB、失敗推論も{failure['limits']['action_seconds']:.9f}秒/RSS{failure['limits']['peak_rss_bytes']/1024**3:.9f} GiBで制限内。3秒/7.5 GiB/試合1,800秒の制限は維持した。

監視器は{stopped}に新規開始停止、開始から{v['watcher_elapsed_seconds']:.3f}秒（49分7.6秒）。監視62703・idle sleep抑制62704は終了済み、実行中/待機0。原本と失敗状態は改変せず、現行Agent/L50/ZIP・正式`no_candidate_selected`を維持する。TF2F不採用と提出前残検査も完了扱いにしない。

[全検査記録](verification.json) / [独立再検算](independent_verification.json) / [最新API照合](live_api_verification.json) / [停止時状態](controller_snapshot.json) / [次の切り分け](next_steps.md)。
'''
    (HERE/'result.md').write_text(result)
    (HERE/'next_steps.md').write_text('''# 次の作業：元hidden再現失敗の切り分け

今回の回収は完了したが、3条件/12再推論は未完了。成功6捕捉と最初4推論は有効な診断として保持し、残り8推論は検証未完了（失敗1・未実行7）。全完了や性能改善とは扱わない。実行中/待機0、今回は新規POSTを行っていない。

次は、失敗時にも元snapshot/実NN引数・推論前hidden/RNG・action/logits/hidden/RNG advance・CPU/ライブラリ/重みidentityをassertより前に保存する読取り診断を用意する。変更前コミットを保存し、元NN計算・Agent/重み/ZIP・image・Input・制限を保持し、厳密一致条件は緩めない。

保存済みの成功状態と失敗状態をKaggleの同じCPUへ載せ、同入力反復と読取り監視の有無を比較する。Intel/AMD差を原因と決めつけず、実際のCPU/vendor/capability/thread/configと全入力・hidden・開始乱数、成分差を記録する。異なるCPUの影響を判断するには対応する実測が必要。成功結果だけを選んで原因としない。

原因と元再現を確認した後、正常完了した捕捉Notebook 118/120/121のOutputをInputにし、残り2条件/8推論のみを新規slugで段階再実行する。既に原票再現に合格した6対戦を繰り返す必要はない。errorの122 OutputをInputへ追加しない。元122のerror/failed/原票/POST lockと未到達検査の記録は保持する。実版とInput版をGET照合し、POST一度・異常で新規停止を守る。

上記は次の作業案であり、helper修正・新規Notebook作成・再実行は未着手。残弾を隠すAgentや提出ZIPは作らない。1判断で旋回選択が戻ったという結果だけから、全操縦分岐や勝敗の改善を結論にしない。追加性能標本0・自動採用なし・正式no_candidate_selected/現行Agent/L50/ZIP維持。
''')
    summary=f'**TF2F残弾診断の全出力回収・一部再推論失敗（{verified}）**: 118〜121 v1 complete/122 v1 error、全{v["raw_files"]}原本/{v["raw_bytes"]:,} bytes・版/4セル/旧image/CPU/offline/Input/環境/helper/Agent/L50/ZIP/SHAを照合。捕捉6/6・保存6状態・対戦エラー0、再推論4/12成功・1失敗・7未実行。300秒例で残弾1→2だけによりturn9→4、Aと行動一致、元/反復の行動/hidden/RNG/logits厳密再現。ただし味方ミサイル観測差を保持し、戻した入力/logits/hiddenはAと異なるので全分岐/勝敗の原因は未確定。122は243秒A元再推論のhidden一致で停止、512値中427差/最大{hidden["max_absolute_finite_difference"]:.6g}、logits25差/最大{logits["max_absolute_finite_difference"]:.6g}、NN健全・制限内。保存/成功側Intelと失敗側AMD（両AVX2）の差を観測、原因未確定・許容誤差変更なし。{stopped}に49分7.6秒で新規停止、両PID終了・実行中/待機0。原票/失敗/lock保持、今回POST0・性能追加0・no_candidate_selected/Agent/L50/ZIP維持。次は失敗側録と同CPU反復による原因切り分け、残り8推論のみ再開（未着手）。以下は以前の履歴。'
    for rel,prefix in [('docs/HANDOFF.md','../'),('docs/CPU_VALIDATION_STATUS.md','../'),('kaggle_nb/notebooks/notebook_cells.md','../../')]:
        path=ROOT/rel;old=path.read_text();head,body=old.split('\n',1)
        head=head.replace('2026-10-05','2026-10-06')
        entry=summary+'\n[全回収結果・失敗証拠・次の切り分け]('+prefix+'experiments/2026-10-06_tf2f-ammo-recovery/result.md)。\n'
        assert entry not in old,'documentation entry already written'
        path.write_text(head+'\n\n'+entry+'\n'+body.lstrip('\n'))
    log=ROOT/'docs/decision_log.md';old=log.read_text()
    title='## 2026-10-06 — 残弾1値の1判断効果を確認、別CPUの元hidden再現失敗を保持'
    assert title not in old
    log.write_text(old+'\n'+title+'\n\n'+summary+'''\n\n全717原本/132,874,916 bytesをGET実版/保存コード/実image/Output名/最終ログ・inventory全SHAで照合し、正常4 jobを原票から独立再検査。失敗jobを成功集計へ混ぜず、環境/入力原本/生logits/hidden/例外箇所を検査。別stdlib実装で元/反復・1float32値の介入・A行動一致と全入力/hidden不一致・件数を検算した。元行動assertは通過したと凍結コード順とtracebackから推定、RNG advance/logits元一致assertは未到達で未確認。CPUはIntel→AMDだが両AVX2、同CPU反復もなく原因未確定。小数値差だからとhidden一致を通さない。519秒は捕捉入力が完全一致しているが再推論対照は未実行。全3条件/12推論完了とは扱わない。\n\n今回の指示は回収なので、新規修正/学習/対戦/POSTは実施していない。次は失敗時も完全な側録を保存して同CPUで成功/失敗状態・反復/監視有無を切り分ける。元6捕捉は再実行せず、原因確認後に正常Outputから残り2条件/8推論を再開する。122 error/failed/原票/lock・現行Agent/L50/ZIP・正式no_candidate_selected保持。\n\n[回収結果と解釈の限界](../experiments/2026-10-06_tf2f-ammo-recovery/result.md) / [次の作業案](../experiments/2026-10-06_tf2f-ammo-recovery/next_steps.md)。\n''')
    files=[HERE/'result.md',HERE/'next_steps.md',ROOT/'docs/HANDOFF.md',ROOT/'docs/CPU_VALIDATION_STATUS.md',
        ROOT/'docs/decision_log.md',ROOT/'kaggle_nb/notebooks/notebook_cells.md']
    for path in files:
        for link in re.findall(r'\]\(([^)]+)\)',path.read_text()):
            if path.parent==HERE or '2026-10-06_tf2f-ammo-recovery' in link:
                if not link.startswith(('http:','https:')):assert (path.parent/link.split('#')[0]).exists(),(str(path),link)
    proof=dict(status='passed',links_verified=True,report_consistent_with_recovery=True,
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},
        implementation_sha256={p.name:sha(p) for p in HERE.glob('*.py')})
    (HERE/'documentation_verification.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
    print('結果・限界・次の作業と引き継ぎ4文書を更新:',verified)


if __name__=='__main__':main()
