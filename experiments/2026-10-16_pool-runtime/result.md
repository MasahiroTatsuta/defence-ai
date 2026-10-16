# CPU比較器・学習用アダプターの実装記録

## 2026-10-17 00:23 JST 実行開始

`defence-ai260` v1 / kernel139048325 にPOST一度、GETでrunningを確認。
実4セル・固定CPU image・Private/offline・Input226 v1＋新版Dataset v1を保存版から照合した。
実装156a0e5、実行固定915895f。赤通常/adapter2戦が実行中、native回収0/4・性能0。
監視PID24515、caffeinate24516を起動し生存確認。初回全原本/API合格後に青2戦を自動起動する。
以後の最新状態は [watch_state.json](watch_state.json)、[最初の実行先](job01/execution.json)、各jobのrecovery_report.jsonを参照。
失敗時は原本回収後停止。学習・投稿へは進まない。監視中はMacの電源/通信・蓋を開いた状態を維持する。

2026-10-17。変更前 `eb90a52`、事前計画 `ead37ab`。

CPUで完全な候補組を同一環境の別processへ割り当てる比較器と、固定提出L50をHandyRLの生成器へ接続するアダプターを実装した。
全カード、対戦相手、報酬、採否条件は事前計画を保持。提出済みH4/L50、重み、選択を変更していない。

軽量検査10群に合格。実Generator/ReplayBufferのASTをstub環境で実行し、固定相手の外側推論/標本化を呼ばないこと、元Policyへの1回委譲と4機hidden、replayの学習側限定、完全組・初回回収・時間/RNG/原票/ハッシュの異常系を確認した。
`verification.json` はローカル検査時点の記録であり、native/API/学習/重み読込み0を示す。

ユーザーの「実装したらすぐにKaggleで回し始める」指示により、まず固定adapter赤2戦を起動し、全原本回収合格後に青2戦を自動開始する。
実行先と進捗の正本は `job01/execution.json`、`job02/execution.json`、`watch_state.json`、各 `recovery_report.json` とする。
異常時は後続を停止して原本を残す。4戦は性能へ加算せず、自動採用/投稿/GPU学習へ進まない。

実GPU生成ループ・3時間A/B学習のランチャーと新規重みは未完了で、次段階の作業。
実行手順、接続API、未確認事項は [README](README.md) を参照。
