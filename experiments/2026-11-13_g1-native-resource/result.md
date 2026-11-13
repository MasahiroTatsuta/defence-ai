# G1 native12戦・資源20戦 完了

Source655のAgent bytes・315テンソル・閾値・85seed予約を維持し、native12＋資源20の全32戦を回収・独立検査した。採用32戦error0。
**これは動作/資源診断。性能改善は未確認、提出選択は同一R0を維持する。**

## 実行と実測

- nativeはR0先頭通常/計測1対→全回収→G1先頭1対→全回収→両色/selfの残8戦。資源はB26赤/A25青の先頭4戦→全回収→残16戦へ進めた。
- 全NotebookはCPU4以下/offline/private/Python3.10/torch2.7.0/v1.2.0の9wheel実bytesに固定。3秒/7.5GiBを緩めず、warmupなしの生成＋初回も検査した。
- 最大行動 0.799682044秒、生成＋初回 0.818710321秒、RSS 1092640768bytes。
- 両側全入力の通常/計測64 replay chainでNN行動・logits・hidden・RNG・maskが厳密一致。外部loggerは元deploy/apply/snapshotを各1回だけ呼び、追加NN/射撃ゲート評価は0。
- 幾何/役割/状態をSource参照実装をimportしない別計算で30401呼出し照合。4017チーム時刻で担当不一致0・同時複数介入0。両色の実turn変更は {'Red': 1913, 'Blue': 1692}。
- 自機MWS 526呼出し（うちguard警報25）ですべてNNturnを保ち、元R0回避を優先した。guard警報0の場合、その条件のlive支持は欠測として残し、Source655のCPU契約検査と区別する。
- 実INTERCEPTは 262呼出し/10戦、支持あり。modeの観察を勝敗改善と読み替えない。
- 初回G1の回収後、OS間libmの丸めで派生max角度誤差が約7e-18だけ異なり、Hostの検査票同値判定が停止した。原票/旧判定を保持し、その派生値だけ1e-15以内で照合するHost修正を行った。行動/NN/hidden/RNGの厳密比較と元のbody2e-11/last-action5e-7上限は不変、再対戦/CPU retry消費0。
- 公式Sを60桁Decimalで再計算し最大差 1.4E-16。seedはnative3/資源10の計13枠、初期物理と対のCPU条件を照合した。旧/性能標本へ合算しない。

G1 mode集計: `{'R0_ATTACK': 10338, 'GUARD': 3476, 'INTERCEPT': 262, 'R0_EVADE': 25, 'RETURN': 254}`。元R0/半減の保存軌跡上INTERCEPT0と今回の新しい飛行を別標本として扱う。

## 原票・予算

全796原票/27439844bytesをSHA再検査した。[全原票SHA](all_originals_sha256.json)、[各戦](case_summary.json)、[独立検査](independent_check.json)、[成立範囲](support_gate.json)。
資源2jobは、未計測のH4/BenchMark相手Policy出力を同形式で読んだpost-match検査器の型エラーで中断した。Agent/recorder/NNは変更せず、計測対象のActorだけをjoinする検査器修正を行った。
完走して全検査済みの2対4戦を親error jobから独立確定し、対の揃わなかったH4赤/BM赤の旧R0各1戦は主集計へ加算しない。未着手8戦を通常continuation、H4赤/BM赤のR0/G1計4戦を予約済み1回のretry jobで同CPUに揃えた。
全原票・親job error状態・旧検査器を保持し、得点で採用試合を選んでいない。実完走34戦、主32戦以外2戦は別保持。CPU retryは1job/4戦（既実行の重複は2戦）で元最大8戦以内。normal Resource旧86MiBから旧失敗原本16＋Resource0 18＋通常継続34=68MiBへ別精算し、retry36MiBと全320MiB/元期限を維持した。
管理用complete-prefixを誤って起動した665は、Notebook予算0秒で試合開始前に停止。全12原票119971bytesを2MiB上界の別回収contextで回収し、元execution/POST lockは変更していない。scheduler/launcher両方へ管理グループ起動拒否を追加。追加2MiBを未使用normal resource枠から充当し、normal70MiB/旧86MiB内・全320MiB/元期限は不変。665の実対戦0を主32戦へ加算しない。
途中jobをsuccessへ書き換えず、complete済みの対だけを証拠付きで確定した。継続の追加1POSTは既存metadata/queue予算内、全pilotのPOST上限15（Source2＋native/resource13、うち管理グループ665は実対戦0）。attempt一覧は独立検査票に保持する。

前半320MiBの既存予約を継承し、全保持16471069425bytes/16GiB（公開パッチ回収4MiBを別加算）、追加GPU/学習/Source公開/競技投稿0。
margin16MiBをレビューexportへ振り替えたが総予約を増やしていない。全原票本体をローカル実験dirへ保持し、レビューZIPはコード・全SHA一覧・小さい検査票・G1候補・選択R0を含む。
元絶対期限 2026-11-14T02:57:41.860551+00:00、前半段階期限 2026-11-13T21:35:31.815031+00:00 は不変。GPU旧込み73986.009秒/22h。

## 未確認と次工程

実ZIP7と探索160/独立追試360は未実行。G1候補をready扱いせず、submissions/Desktopの既存R0を変更しない。
1.5倍の最大case 1978905bytesが性能側の厳しい2MiB上限へ収まるか: True。
全67h工程は元期限に収まらず未解放。迎撃成立だけで採用せず、B26/A25両相手正2SE・片側p<=.025・色別悪化なしと独立360戦を維持する。
666はH4青/BM青の4戦完走後、C0読込み補助c0_reference.pyの同梱漏れで停止した。旧原票と完走2対4戦を独立確定し、既存検証済みhelperを同一SHAで追加、未着手C0赤青×R0/G1の4戦だけ通常continuationで実行した。retry追加0/同カード再試行0。666保持8MiB＋C0通常18MiBへ旧通常34MiBを別精算し、normal resource62MiB/旧86MiB内、全320MiB/元期限を維持する。
次はこの新しい資源実測で全工程票を再計算する。時計/保持を変更する場合は旧票を保持した新しい具体案が必要で、今回の完了済みcontrollerを再起動しない。

新工程のcontrol/SSE/caffeinateは終了。旧494/495の別script監視とCPU2予約は継続する。
