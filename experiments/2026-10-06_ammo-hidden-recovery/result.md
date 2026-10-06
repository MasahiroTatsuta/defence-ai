# 残弾診断：元hidden再現・残り8推論の回収完了

検査確定: 2026-10-06 10:25:39 JST。defence-ai123保存版1（kernel137252282）はcomplete。弾数診断は前回成功4回＋今回8回＝**全12/12回検証完了**。証拠診断の8回は別に数える。前回122の失敗1回を成功へ変更していない。今回の新規16 forwardはすべて成功、対戦・学習・性能標本の追加は0。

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

今回16 forwardで禁止maskの正常な−inf以外のlogits異常、hidden非有限、制限超過、例外sidecarは0。単一forwardの行動時間最大0.021256782秒、最大RSS 0.775593 GiB。提出全体の完走・オフライン互換性検査の代替ではない。

## 旧hidden不一致について分かった範囲

今回CPUはIntel Xeon @2.20 GHz、AVX2、torch2.7.0+cpu、threads1/interop2、deterministic=True。旧失敗状態の4診断は捕捉Intel側hidden512値/logits37値に完全一致し、旧AMD EPYC7B12の122原票とはhidden427値（最大2.3171305656433105e-6）、logits25値（最大1.1920928955078125e-7）が異なる。追加mask/hidden監視の影響は今回の同CPU比較では観測されなかった。

CPUを含む計算環境の違いに対応した差を確認したが、vendorを単独変更した実験ではなく、旧122には完全な推論前後側録もないため、低水準の原因は未確定。完全一致を確認できた今回の状態から残り8回を再開したのであり、近似一致を許したわけではない。旧error/failed/原本/POST lockを保持し、通るCPUを得るまでの自動再試行は行っていない。

## 回収・解釈・現在地

304 Output＋API原本6＝310ファイル、27,607,026 bytes。全inventoryのbytes/SHA、最新GET実版/実image/保存4セル/Private/CPU/offline/Input実版、Output名/最終ログSHA、全helper/環境/Agent/重み/ZIP/保存6状態を照合。回収検査器とは別のstdlib実装でも全inventory、8診断の前後bytes、反復/監視、ゲート、前回4結果と今回8結果、1値介入/5→5対照、件数を再検算し合格。

2026-10-06 10:25:24 JSTに監視完了。全体624.193秒（10.40分）、監視PID69548/caffeinate69549終了、実行中/待機0。残り8推論の未完了は解消した。1判断で弾数観測が操縦選択へ影響する状態がある一方、別状態ではNN出力が変わっても行動は同じ。300秒で戻した入力は味方ミサイル等のAとの差を保持しており、全操縦分岐・軌跡・勝敗への因果効果は未確定。TF2F本比較の主指標は0.049 SEで改善未確認・不採用、正式no_candidate_selected/現行Agent/L50/ZIPを維持する。

[原票検査](verification.json)、[独立再検算](independent_verification.json)、[hidden/logits成分比較](hidden_analysis.json)、[回収検査の全結果](verified_job.json)、[次の作業](next_steps.md)。元実装と生原票は[実験ディレクトリ](../2026-10-06_ammo-hidden-diagnostic/README.md)を参照。
