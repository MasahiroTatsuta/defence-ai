# TF2保存9状態の再推論修正（2026-10-05）

**完了**: 両Notebook正常終了・9/9回収と独立再検査合格、エラー0、監視終了。介入5状態のlogits/hiddenすべて変化、操縦3/5変化、同入力対照4状態は一致。[結果と限界](result.md)。以下は実行前からの設計記録。

変更前をd87517fへ保存。12診断試合は原票から独立再検査済み（verify_job 1/2/3、元報告と完全一致）、再対戦は不要。旧67 v1のerror/failure/lock/原本を保持する。

修正は別helperの検査・保存だけ。元Agent/L50/ZIP/30 helper/依存版/旧image/CPU/Private/offline/Input64/65/66 v1と全9状態SHAを固定。policyの実Tuple/Dict順にモデルと同じ禁止マスクを作り、NaN/+inf/合法-inf/マスク未適用を拒否。hiddenは全有限を要求。全-zero action maskのfallbackとtargetのdummy+enemy observation maskを維持する。

logitsはdtype/shape/C-order bytes/base64/byteSHAと元fingerprintを保存し、hiddenも型付き元bytesを保存する。0補完・丸めなし。判定前に生の出力と成分別異常数を保存する。元行動/hidden/RNG再現と同入力対照を省略しない。入力介入はparent[0,3:9]の射撃6値だけ、変更0の4状態は同入力対照のみ。回収時にJSON数値を独立IEEEデコードし、mask/hidden/改変範囲と全SHAを再検査する。性能標本追加0、採用候補なし。

軽量・スタブ11群合格。Macでは実モデル/torch/Ray/ASRC/保存pickleを起動・読込みしない。実NNの再現はKaggle実行待ち。

新規Notebookはdefence-ai68で最初1状態、独立回収検査合格後だけ69で残り8状態。POST一度・排他lock・受理不明再送禁止。異常で新規開始停止し、失敗原本を回収する。監視中だけidle sleepを抑制し、監視終了でcaffeinateも終了する。電源/通信・蓋を開けたMacが必要。

```bash
.venv/bin/python experiments/2026-10-05_tf2-feedback-replay-retry/verify_local.py
.venv/bin/python experiments/2026-10-05_tf2-feedback-replay-retry/start_watcher.py --launch
.venv/bin/python experiments/2026-10-05_tf2-feedback-replay-retry/controller.py --status
```

開始・完了の実証はlaunch_report.json/controller_state.json/recovery_report.json/aggregate.json。未実行の段階を成功と扱わない。以下の過去回収は変更しない。
[原12診断と失敗原因](../2026-10-05_tf2-feedback-recovery/result.md)。
