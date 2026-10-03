# TF2の無人一貫実行を開始

実装・軽量8群の検査を2a6a4b9へ保存し、2026-10-04 06:17 JSTに監視器を開始した。
最初の共有観測診断2試合を[defence-ai38](https://www.kaggle.com/code/masahirotatsuta/defence-ai38)
保存版1 / kernel136953050へPOST一度で開始。
06:19:31 JSTのGETでrunning、保存4セルのSHA・旧image・CPU/Private/Internet Off/TPU Off・Input2版を照合した。
実環境復元・実試合の完走と再現はまだ未回収。検証完走0/184、性能0/160・not_evaluable。

監視器PID33502、caffeinate PID33503の稼働を確認した。
通常idle sleep抑制は監視PIDに結びつけ、監視終了時に解除する。
Macの電源・ネット接続を保ち、蓋を開けた状態であれば、追加の手動Save/Import/POSTは必要ない。
手動sleep・蓋閉じ・Mac/ネット停止では開始済みKaggleは継続するが、回収・未開始Notebookの自動開始は止まる。

以後は、最初の診断1対を原票検査した後に残り10読取り診断を2系統で実行する。
全12読取り診断の保存TF1との完全再現・実UUID/鮮度・死射手の生存弾確認に合格したら、
A/TF2の最初1対→残り10動作診断→全160本比較（新20 seed、20×8件）の順で自動実行する。
各回は回収・全SHA・同系統の既往原票再検査を行ってから次へ進む。
いずれかの対戦・原票・ゲート検査の失敗は全新規開始停止、既に動く別系統を保持・回収する。
通信GET/ダウンロードは再試行可能だが、POST応答不明のlockは再送せず停止する。

候補採用・重み/提出ZIP変更・Gitの自動操作は行わない。
診断24件を本比較へ加算せず、全160件を回収・再検査して20 seed単位の差/SEで独立追試候補だけを判定する。
前回8時間33分に診断24件を追加するため、全体10〜14時間程度は未測定の目安。

[開始時の固定検査記録](launch_verification.json) / [仕様・制約・状態と停止のコマンド](README.md)。
進捗は`controller_state.json`、`controller.log`、完了原票は`jobNN/recovered/`、
検査は`jobNN/recovery_report.json`、途中/最終集計は`aggregate.json`へ保存される。
起動記録は当時のsnapshotであり、現在状態は監視器の最新状態を確認する。
