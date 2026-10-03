# 旧イメージ修正後、2系統の再実行・並行開始

失敗版は69出力＋API4件の全SHAを検査して840f810へ保存した。
原因はKaggleの新規Notebookイメージ変更により/usr/bin/python3.10がなくなったこと。
対戦開始前の構築エラー1件で、追加完走0・対戦エラー0。旧12完走/6対は保持する。
APIの実行imageを、正常完走した旧imageへ固定して修正した。元の環境一致チェックは緩めない。

**環境確認成功**: defence-ai19版1/kernel136890775のCPU/offline環境復元確認がAPI complete。
73出力＋API原本6件を回収して版/実image/4セル/設定/Input/全SHA/指定ライブラリ/固定L50/元helper30を検査成功。
環境診断は対戦0・性能加算0。[回収検査](smoke_verification.json)。確認保存b2d915b。

**本評価を2系統で開始済み**:

| 回 | 実行先 | 保存版 | kernel ID | 開始 JST | 元index | 試合 |
|---|---|---:|---:|---|---|---:|
| 第1回の再試行 | [defence-ai18](https://www.kaggle.com/code/masahirotatsuta/defence-ai18) | 2 | 136850673 | 2026-10-03 18:46:08 | 12〜19 | 8 |
| 第2回 | [defence-ai20](https://www.kaggle.com/code/masahirotatsuta/defence-ai20) | 1 | 136892103 | 2026-10-03 18:46:44 | 20〜27 | 8 |

18:52:46 JSTに両方runningをAPI確認。実旧image/実4セル/CPU/Private/Internet Off/Input2点を再照合済み。
各POST1回、個別lockあり。defence-ai18版1の失敗原票・lockは保持し、版2の原票は別ディレクトリへ回収する。
本評価のコード・元30 helper・固定L50・160カード/20 seed/対/対内順序/統計は変更なし。
各8件/全体6h/外側1800秒、行動3秒/RSS7.5GiB/adapter0.25秒を維持。

[並行開始の検査](parallel_launch_verification.json)、[19回の固定割当](campaign.json)、[軽量検査](verification.json)。
148件には第1回8件の再試行を含む。現在16件実行中＋132件未開始、本評価の検証済みは旧12件のみ。
今回2回の完走・性能は未回収。全160原票までnot_evaluable、固定L50/ZIP/正式no_candidate_selected維持。

## 自動回収・次回開始

標準ライブラリの監視器をバックグラウンド起動。初回PID24328、実装67341c9の状態表示修正・検査依存SHA固定後、
Kaggleの2実行とPOST lockを保持してPID24467で監視再開した。Kaggleの追加再POSTは0。
18:55 JST、PID24467/新controller状態/実行中1,2/未開始3〜19を確認。
元148カードを奇数回76件/偶数回72件の2系統へ一度ずつ割当する。

各回終了時にGETで原票を回収し、全SHA/各試合/各対を元検査器で再検査する。
同じ系統の完了原票を再検査してから次を開始。途中の平均で順序/seed/候補/終了条件を変えない。
失敗なら全体の新規開始を止め、実行中の別系統は中止せず原票を回収する。
不明なPOST応答は再送せず、監視停止を記録。ソース変更・入力版違い・実image違いも次回を許可しない。

監視器は実行ログ/controller_state.json/各回原票・検査報告/aggregate.jsonを実験ディレクトリへ保存する。
動く状態ファイルはGitに追加せず、開始時点の固定snapshotだけを保存した。監視器はGitを変更しない。
[監視開始](controller_start.json)、[再開](controller_restart.json)、[スリープ抑制](awake_guard.json)。

Mac/通信が稼働していれば、以後17回を順次開始する。監視中のみ自動idle sleepを抑制し、監視終了で解除する。
画面は通常どおりスリープ可能。手動スリープ・蓋閉じ・電源/ネット断では、開始済みKaggleは継続するが次回開始/回収は停止する。
実行枠不足・通信/検査エラーの際は状況記録を確認する。ソースを再保存・POST再送する必要はない。

全体の目安は7〜10時間。根拠は旧12完走の外側平均H4約224秒/8件、BenchMark約349秒/4件と復元時間。
復元270秒/回を足した単純2系統見積もりは約6.9h/6.4hで、API/検査・CPU差・試合時間の余裕を取った未実測の予測。
完了時刻や性能改善を保証する値ではない。[状態確認・新規開始停止の手順](README.md)。
