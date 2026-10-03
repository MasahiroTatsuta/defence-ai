# 確認時点の完了分のみ回収・再検査：第1〜8回、累計76/160

対象固定: 2026-10-03 22:55:48 JST。API実版・状態照会: 2026-10-03 22:56:04 JST。
原票の独立再検査完了: 2026-10-03 22:59:44 JST。
ユーザーの「現段階で完了しているのだけ」に従い、その時点で完了していた第1〜8回を対象にした。
自動監視器がfetch_kernel.py経由で取得済みの原票を再検査し、前回未記録だった第3〜8回の48試合・24対を記録する。
実行中の第9・10回は今回の対象外。追加手動POST/再実行0、監視器PID24467は継続。

| 回 | 実行先 / 保存版 | 元index | 完走 / 対 | エラー | Notebook分 | 行動合計最大 秒 | RSS最大 GiB |
|---|---|---|---|---:|---:|---:|---:|
| 3 | [defence-ai21](https://www.kaggle.com/code/masahirotatsuta/defence-ai21) / 1 | 28〜35 | 8 / 4 | 0 | 36.20 | 0.411800 | 0.882202 |
| 4 | [defence-ai22](https://www.kaggle.com/code/masahirotatsuta/defence-ai22) / 1 | 36〜43 | 8 / 4 | 0 | 36.09 | 0.742905 | 0.882458 |
| 5 | [defence-ai23](https://www.kaggle.com/code/masahirotatsuta/defence-ai23) / 1 | 44〜51 | 8 / 4 | 0 | 39.24 | 0.434407 | 0.886551 |
| 6 | [defence-ai24](https://www.kaggle.com/code/masahirotatsuta/defence-ai24) / 1 | 52〜59 | 8 / 4 | 0 | 54.00 | 0.475489 | 0.894619 |
| 7 | [defence-ai25](https://www.kaggle.com/code/masahirotatsuta/defence-ai25) / 1 | 60〜67 | 8 / 4 | 0 | 47.68 | 0.411657 | 0.895622 |
| 8 | [defence-ai26](https://www.kaggle.com/code/masahirotatsuta/defence-ai26) / 1 | 68〜75 | 8 / 4 | 0 | 35.19 | 0.410205 | 0.901958 |

今回新たに記録する48試合は対戦エラー0、行動保守的合計最大0.742905389秒、RSS最大0.901958466 GiB。
外側の試合時間最大554.451077秒。行動3秒/RSS7.5GiB/外側1800秒を維持。
初回ロードを含むPolicy＋adapter合計を検査した。全提出条件の検査完了や性能改善を示す結果ではない。

第3〜8回は各240出力＋API6原本、計1476成果物/313,548,440 bytes。
第1〜8回全体では1968成果物/426,791,665 bytes。全SHA・サイズと実保存版/旧dockerImage/実4セル/
CPU/Private/Internet Off/Input2点/指定環境/元helper30/Agent/固定L50/ZIP/全入力重みを照合。
64試合の全原票・結果と32対の初期物理状態/観測/NN/RNG・初変更前一致を元検査器で再検査成功。
変更0なら全試合一致を確認。自機観測弾target照合成功、キュー欠損0、ローカルASRC/Ray/torch起動なし。
検査ソースのGit保存状態・SHAも照合した。

[検査報告](recovery_verification_through_08.json)、[集計の固定snapshot](aggregate_through_08.json)、
[回収対象固定](recovery_through_08_cutoff.json)、[API状態snapshot](recovery_through_08_remote.json)。
各batch03〜08のrecovery_report.jsonに出所、recovered/inventory.jsonに全原本SHAを保存。
全原票・gzip・重み・ZIP・重複helper/payloadは元byteをローカルに保持し、gzip/重み/ZIPはGit対象外。
生のcontroller状態/log/aggregate/latest-statusはGitへ追加しない。

旧339原本・12完走/6対も再検査して一度だけ結合。累計76件/38対、残り84件。
全160原票までnot_evaluable、途中の平均/勝敗で順序・seed・候補・終了条件を変えない。
診断18件、旧未完走1試行、18版1構築エラー1、環境確認0試合は性能標本へ加算しない。
固定L50/提出ZIP/正式no_candidate_selectedを維持し、採用には独立追試が必要。

API照会時点（2026-10-03 22:56:04 JST）では、
[第9回defence-ai27](https://www.kaggle.com/code/masahirotatsuta/defence-ai27)版1/kernel136912920と、
[第10回defence-ai28](https://www.kaggle.com/code/masahirotatsuta/defence-ai28)版1/kernel136910491がrunning。
16試合実行中、68試合未開始。両方の実版・旧image・4セル・設定/Inputも確認した。
既存監視は原票検査後の順次開始を継続する。今回はこの2回の完了を待たず終了する。
次の回収ではその時点の完了jobだけを確認し、最後に全160件の元20 seed統計へ進める。
Mac/通信の稼働が必要。手動再保存・追加POST・--watch二重起動・旧直列CLIへの切替は不要。
