# TF2修正後の再開記録（2026-10-04 07:02:40 JST）

エラー回収保存3b31090、ID検査修正・軽量10群保存3566f8b。
失敗defence-ai38版1/kernel136953050の旧API error/failed/error1/全126原本/POST lockは保持。
両対戦1800step完走と全ストリーム/保存TF1再現を独立に検査し、2診断だけ再利用。性能標本へ加算せず、旧最初の1対の再POSTなし。

| 実行先 | 保存版 | kernel ID | 対象 | GET確認 |
|---|---:|---:|---|---|
| [defence-ai39](https://www.kaggle.com/code/masahirotatsuta/defence-ai39) | 1 | 136955815 | 共有弾読取り診断6試合 | running |
| [defence-ai40](https://www.kaggle.com/code/masahirotatsuta/defence-ai40) | 1 | 136955837 | 共有弾読取り診断4試合 | running |

開始は07:01:28/07:01:57 JST。各POSTは一度だけ、応答後の保存4セルSHA/実旧dockerImage/CPU/Private/Internet Off/TPU Off/Input2点をGET照合。
[固定開始証拠](launch_verification.json)に実版・環境・コードSHAを記録した。

監視PID34307、caffeinate PID34308。07:02:40 JSTに両PID稼働を確認。
controller_stateはrunning/検証2/184、実行中job2・3、性能0/160/not_evaluable。
10診断が終了したらfetch_kernelのGET経路で回収し、全SHA/共有UUID/全再現/時間・メモリ制限を検査する。
全読取り12診断の合格後にA/TF2動作12診断、その全合格後に未使用seed160比較を最大CPU2系統で自動実行・回収・原票再検査・集計する。
残り新規182試合のうち10が開始済み、後続172が待機。後続の原票未確認で性能を確定せず、自動採用も行わない。
異常は新規開始停止、別系統の実行中Notebookはキャンセルせず回収する。

追加Import/Save & Run All/POST再送は不要。監視器の二重起動は排他lockで拒否する。
Macの電源・ネットワーク・蓋を開けた状態を保つ。通常idle sleepのみ監視中に抑制している。
手動sleep/蓋閉じでは既に開始したKaggleは継続し、後続開始・回収はローカル監視再開待ちとなる。

[原因・修正・監視コマンド](README.md) / [再利用原票検査](reuse_verification.json) / [全26段階の固定計画](campaign.json)。
