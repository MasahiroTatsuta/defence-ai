"""Record the verified outcome once. Earlier failed runs remain unchanged."""
from pathlib import Path
from datetime import datetime,timedelta,timezone
import hashlib
import json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-06_ammo-hidden-diagnostic'
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    v=read(HERE/'verification.json');review=read(HERE/'independent_verification.json');ag=read(HERE/'aggregate.json')
    assert v['status']==review['status']=='passed' and ag['status']=='complete_remaining8'
    assert v['total_ammo_calls_verified']==review['ammo_calls_total']==12
    assert not any(p['alive'] for p in v['processes'].values())
    state=read(HERE/'controller_snapshot.json');watch=read(CAMPAIGN/'watcher_start.json')
    end=datetime.fromisoformat(state['observed_at']);start=datetime.fromisoformat(watch['started_at'])
    duration=(end-start).total_seconds();jst=timezone(timedelta(hours=9))
    checked=datetime.fromisoformat(v['checked_at']).astimezone(jst).strftime('%Y-%m-%d %H:%M:%S JST')
    finished=end.astimezone(jst).strftime('%Y-%m-%d %H:%M:%S JST')
    brief=f"""**TF2F残弾診断の残り8推論を回収・全12推論完了（{checked}）**: defence-ai123 v1/kernel137252282 complete、全310原本/27,607,026 bytes・実4セル/旧image/CPU/Private/offline/Input4 v2・11/118/120/121 v1/環境/helper/Agent/L50/ZIP/SHAを照合。成功300秒/旧失敗243秒の証拠診断8回で全入力/実NN引数/行動/hidden/RNG/logits完全一致、同入力反復と追加mask/hidden監視も全bytes一致。ゲート合格後だけ同じIntel/AVX2 Notebookで残り8推論を成功、前回4と合計12/12（証拠診断8は別計数）。300秒の残弾1→2でturn9→4、243秒の4→5はlogits/hidden変化・行動同じ、519秒の5→5は全一致。旧AMD122とのhidden427値/logits25値の差は残り、CPU原因は未確定・許容誤差変更なし。新規対戦/学習/性能追加0、TF2F不採用/no_candidate_selected/Agent/L50/ZIP維持。{finished}に監視完了、全体{duration/60:.2f}分、両PID終了・実行中/待機0。POSTは新slugへ一度のみ、旧122 error/failed/原本/lock保持。弾数診断の未完了8推論は解消、次は1判断効果の限界を踏まえた次の単一仮説設計（未実装・未開始）。以下は以前の履歴。"""
    report=f"""# 残弾診断：元hidden再現・残り8推論の回収完了

検査確定: {checked}。defence-ai123保存版1（kernel137252282）はcomplete。弾数診断は前回成功4回＋今回8回＝**全12/12回検証完了**。証拠診断の8回は別に数える。前回122の失敗1回を成功へ変更していない。今回の新規16 forwardはすべて成功、対戦・学習・性能標本の追加は0。

## 何を変えて確認したか

変更前a660d92、診断仕様bd00b84、実行実装de2cbb0で保存。出力を元hidden等の一致assertより前に保存し、全観測・実バッチ化済みNN引数・前後hidden/RNG・行動・logits・CPU/ライブラリ/重みidentityを記録する読取り診断を実装した。元NN計算、Agent、固定L50、提出ZIP、30 helper、旧image、3秒/7.5 GiBは維持した。軽量/実原票fixture10群合格後、新規slugへPOST一度のみ。

Inputはdefence-ai4 v2、defence-ai11/118/120/121各v1。122 error OutputはInputにせず、正常捕捉済み全6状態のSHAを照合した。保存300秒Aと旧失敗243秒Aを同じNotebook上の別CPUプロセスへ載せ、元入力・反復・追加mask/hidden監視あり・その反復の計8 forwardを実行。全回に共通の入力/出力読取りを置いているので、全側録なしとの比較ではない。strict重みロード後に捕捉hidden/RNGを復元し、各プロセスで推論は1回、ウォームアップなし。

## 検証結果

全8診断で観測・実NN引数・開始hidden/RNG・行動・出力hidden/RNG advance/logitsが捕捉原本と完全一致した。同入力反復、追加mask/hidden検査の有無でも全result bytes一致。独立stdlib helperの完全一致ゲート合格後のみ、同じNotebook/hostname/CPU/親PIDのまま残り2条件・8推論を実行した。

| 状態 | TF2F残弾→同時刻A値 | 行動 | logits / hidden |
|---|---|---|---|
| RedF1 300秒、seed26100526、H4 | 1→2（前回検証済み） | turn9→4、Aと行動一致 | 両方変化、A出力との完全一致ではない |
| BlueF2 243秒、seed26100510、BenchMark | 4→5 | 全5 headが同じ（turn8） | 両方変化 |
| RedF1 519秒、seed26100510、H4 | 5→5 | A/TF2F/反復/復元が全一致 | 全一致 |

各条件のA元入力・TF2F元入力は元行動/hidden/RNG/logitsまで厳密再現、TF2F反復は全result一致。介入はfloat32 parent[0,17]だけ、他入力・mask・開始hidden/RNGは不変。5→5対照はresult全体でも一致。陽性の行動変化は進行条件にしていない。Macではtorch/Ray/ASRCAISim1/pickleを起動・ロードせず、型付きbytesをstdlibで検査した。

今回16 forwardで禁止maskの正常な−inf以外のlogits異常、hidden非有限、制限超過、例外sidecarは0。単一forwardの行動時間最大{v['max_action_seconds']:.9f}秒、最大RSS {v['max_rss_gib']:.6f} GiB。提出全体の完走・オフライン互換性検査の代替ではない。

## 旧hidden不一致について分かった範囲

今回CPUはIntel Xeon @2.20 GHz、AVX2、torch2.7.0+cpu、threads1/interop2、deterministic=True。旧失敗状態の4診断は捕捉Intel側hidden512値/logits37値に完全一致し、旧AMD EPYC7B12の122原票とはhidden427値（最大2.3171305656433105e-6）、logits25値（最大1.1920928955078125e-7）が異なる。追加mask/hidden監視の影響は今回の同CPU比較では観測されなかった。

CPUを含む計算環境の違いに対応した差を確認したが、vendorを単独変更した実験ではなく、旧122には完全な推論前後側録もないため、低水準の原因は未確定。完全一致を確認できた今回の状態から残り8回を再開したのであり、近似一致を許したわけではない。旧error/failed/原本/POST lockを保持し、通るCPUを得るまでの自動再試行は行っていない。

## 回収・解釈・現在地

304 Output＋API原本6＝310ファイル、27,607,026 bytes。全inventoryのbytes/SHA、最新GET実版/実image/保存4セル/Private/CPU/offline/Input実版、Output名/最終ログSHA、全helper/環境/Agent/重み/ZIP/保存6状態を照合。回収検査器とは別のstdlib実装でも全inventory、8診断の前後bytes、反復/監視、ゲート、前回4結果と今回8結果、1値介入/5→5対照、件数を再検算し合格。

{finished}に監視完了。全体{duration:.3f}秒（{duration/60:.2f}分）、監視PID69548/caffeinate69549終了、実行中/待機0。残り8推論の未完了は解消した。1判断で弾数観測が操縦選択へ影響する状態がある一方、別状態ではNN出力が変わっても行動は同じ。300秒で戻した入力は味方ミサイル等のAとの差を保持しており、全操縦分岐・軌跡・勝敗への因果効果は未確定。TF2F本比較の主指標は0.049 SEで改善未確認・不採用、正式no_candidate_selected/現行Agent/L50/ZIPを維持する。

[原票検査](verification.json)、[独立再検算](independent_verification.json)、[hidden/logits成分比較](hidden_analysis.json)、[回収検査の全結果](verified_job.json)、[次の作業](next_steps.md)。元実装と生原票は[実験ディレクトリ](../2026-10-06_ammo-hidden-diagnostic/README.md)を参照。
"""
    (HERE/'result.md').write_text(report)
    (HERE/'next_steps.md').write_text("""# 次の作業：今回の診断を閉じ、次の単一仮説を設計する

弾数診断の元3条件/12推論は完了。旧6捕捉・成功4推論＋今回残り8推論の再実行は不要。証拠診断8回は別計数、旧122の失敗は保持。実行中/待機0、自動で起動する後続Notebookなし。

次はTF2F不採用を維持して、全80対の事後診断と今回3状態の結果から検証する仮説を一つに絞る。残弾1値の操縦選択への作用は一部状態で確認できたが、友軍ミサイル観測等の差もあり、弾数を隠すAgentや提出ZIPをこの結果だけで作らない。射撃判断・操縦・弾数/ミサイル観測のどの経路を一つだけ変えるか、改善を期待する具体的根拠と診断条件を先に固定する。

性能比較へ進む場合は、元行動/hidden/RNG再現と1戦完走・両陣営の診断を先に確認し、主指標/seed/標本数/2 SE基準/悪化フラグ/独立追試を事前固定する。単一状態の陽性だけで候補を採用せず、追加性能標本が得られるまではno_candidate_selectedを維持する。新規実装/対戦/学習はまだ開始していない。

CPU間のbitwise差の低水準原因は未確定。今回のIntel同CPU反復/追加mask・hidden検査比較は全一致。CPU原因を断定する追加調査が必要になったときは、計算backend/ライブラリ/スレッド/入力の対応測定を独立診断として設計し、通るCPUまで繰り返して旧状態を成功扱いしない。許容誤差は変更しない。

提出前のCPU制限・オフライン環境・依存整合性等の残課題はdocs/CPU_VALIDATION_STATUS.mdを参照。この1forward診断は提出検査や勝敗改善の証明ではない。
""")
    for rel,link in [('docs/HANDOFF.md','../experiments/2026-10-06_ammo-hidden-recovery/result.md'),
                     ('docs/CPU_VALIDATION_STATUS.md','../experiments/2026-10-06_ammo-hidden-recovery/result.md'),
                     ('kaggle_nb/notebooks/notebook_cells.md','../../experiments/2026-10-06_ammo-hidden-recovery/result.md')]:
        path=ROOT/rel;old=path.read_text();assert '全12推論完了（'+checked not in old
        first,rest=old.split('\n',1)
        path.write_text(first+'\n\n'+brief+'\n[全回収結果・診断の限界・次の作業]('+link+')。\n'+rest)
    path=ROOT/'docs/decision_log.md';old=path.read_text();assert '元hidden完全再現で残り8推論を完了' not in old
    path.write_text(old+'\n## 2026-10-06 — 元hidden完全再現で残り8推論を完了、全3条件/12推論を確定\n\n'+brief+'\n\n'
        +'推論前後の全側録を一致assertより前に保存し、健全な不一致は診断データに留めて再開を拒否する設計。CPU選択/自動再試行をせず、1 Notebookの8診断→独立helper厳密ゲート→同じCPUで残り8へ進めた。新規16 forwardすべて成功、別Mac側stdlib実装も全原票/前後bytes/元再現/反復/監視/介入/件数を照合。旧失敗を削除・近似通過せず、低水準CPU原因は未確定のまま記録する。追加mask/hidden検査が今回結果を変えないことを確認した範囲に限定する。\n\n'
        +'243秒では弾数を4→5へ戻すとlogits/hiddenは変わるが選択行動は同じ。519秒対照はすべて一致。300秒の陽性と合わせ、弾数観測の1判断効果は状態依存であり、全分岐/軌跡/勝敗改善は未検証。TF2F主比較0.049 SEによる不採用を維持し、残弾を隠すAgent/ZIPの作成へ直結しない。弾数診断の未完了は解消、次は次の単一仮説の設計（未実装・未開始）。\n\n'
        +'[全回収結果](../experiments/2026-10-06_ammo-hidden-recovery/result.md) / [次の作業](../experiments/2026-10-06_ammo-hidden-recovery/next_steps.md)。\n')
    p=CAMPAIGN/'README.md';old=p.read_text()
    first,rest=old.split('\n',1)
    p.write_text(first+'\n\n**2026-10-06完了**: 123 v1 complete、証拠診断8/8＋残り8/8成功、元の弾数検証12/12完了。全310原本の回収/独立再検算済み、実行中/待機0。以下は実行前に固定した仕様の記録。\n[確定結果・検査証拠](../2026-10-06_ammo-hidden-recovery/result.md)。\n'+rest)
    paths=[HERE/'result.md',HERE/'next_steps.md',ROOT/'docs/HANDOFF.md',ROOT/'docs/CPU_VALIDATION_STATUS.md',
        ROOT/'docs/decision_log.md',ROOT/'kaggle_nb/notebooks/notebook_cells.md',CAMPAIGN/'README.md']
    (HERE/'documentation_verification.json').write_text(json.dumps(dict(status='recorded',finished_at=finished,duration_seconds=duration,
        files_sha256={str(x.relative_to(ROOT)):sha(x) for x in paths}),ensure_ascii=False,indent=2)+'\n')
    print('結果・次の作業・引き継ぎ/検証状態/判断/Notebook手順に全12完了と未確認事項を記録。')

if __name__=='__main__':main()
