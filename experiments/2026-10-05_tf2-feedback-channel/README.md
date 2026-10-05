# TF2F: 追加射撃からNNへ戻る射撃履歴の経路だけを変更（2026-10-05）

2026-10-05回収更新：初回は検査器KeyErrorで停止。基準側1件のみ実対戦完走・原票検査済み、候補側未実行、hidden差は原因未確認。実行中0・残り171未開始。旧error/lockを保持。最新は[回収結果](../2026-10-05_tf2f-recovery/result.md)と[次の修正](../2026-10-05_tf2f-recovery/next_steps.md)を参照。以下は開始時点の記録。

変更前51785b2。前回の9状態検査に基づき、変更は「TF2が別標的へ追加射撃した後のNN親観測6値」だけに限定する。実Agent/L50/ZIP/元30 helper/共有TF2/評価制約は保持する。ローカル軽量12群合格、Kaggle実NN・対戦は未確認。

元の`last_action_obs[3:9]`は、発射承認前に元deployの射撃ゲートを通った指令のone-hotである。発射済み弾数でも、ゲート前のNNの希望標的でもない。TF2の発動条件は元NNの選択標的の射程ゲートがFalseであり、元NNのゲート後履歴なら「射撃なし」になることを保存5事例で照合した。

TF2Fは、元deployが生成する実射撃指令・launchFlag/target・lastShotTimes・last_action_obsを維持する。次の`makeParentStateObservation`の返却配列の6値だけを、元NNのゲート後履歴（無射撃one-hot）へ戻す。TF2追加射撃以外、初期状態・死機は元配列を維持する。他の観測・mask・操縦入力・LSTM/乱数・重みは直接変更しない。後続のNN行動・戦況は入力変更の結果として変わり得る。

```mermaid
flowchart LR
  NN[NNの元行動] --> TF2[TF2の標的選択]
  TF2 --> Deploy[元deploy・射撃ゲート]
  Deploy --> Physical[実射撃指令・lastShotTimes]
  Deploy --> Buffer[元last_action_obs]
  Buffer --> Obs[親観測のコピー]
  Obs --> Route[追加射撃後だけ6値を元NNのゲート後履歴へ]
  Route --> Next[次のNN推論]
```

NN自身が想定したゲート後履歴を保つと操縦の副作用が減る、という仮説であり改善は未確認。実際の弾は他の観測で見えるため、入力と物理状態の組合せが学習分布とずれるリスクもある。前回の5例は診断用で、性能標本に使わない。

## 固定した診断と比較

最初の1対2試合は元TF2＋読取り側録(TF2S)対TF2F。前回と同じ6条件、計12診断。側録元TF2の全元ストリームを保存アンカーへ完全照合し、候補は最初のNN入力変更まで実射撃/物理/NN/RNGが一致することを検査する。最初の9状態の元入力と候補の行動・観測・推論前後hidden/RNGを前回の別プロセス再推論に照合する。変更0対照は全軌跡一致を必須にする。

6値の変更範囲を元bytesと状態/RNG不変検査で毎判断確認し、全NN forwardで実マスクに対応する-infだけを許可、NaN/+inf/合法-inf/hidden非有限・policy/hiddenの形違いを拒否する。初回モデル読込み込みPolicy時間に同stepの各追加処理時間を加え3秒未満、RSS7.5GiB/試合1800秒を守る。観測がenv.step内で次の時刻へ進んでも、実際にPolicyが消費した時刻の側録だけを照合する。

全12診断の独立回収検査後だけ、新しい20 seed（26100510..26100529）×赤青×H4/BenchMark×通常A/TF2F、計160試合/80対を開始する。各seedの赤青を平均して対応差/SEを計算し、主指標は対H4のTF2F−A。正の2 SE以上・エラー0・相手/陣営の負の2 SEフラグなしなら独立追試の候補にする。未完了はnot_evaluable、今回も自動採用なし・正式no_candidate_selectedを維持。元TF2の0.975 SE不採用を新案の改善に流用しない。

## 監視と回収

23 Notebookをすべて固定してからPOSTする。70 v1で最初2診断→独立原票検査後に71/72で残り10を最大2系統→全12合格後に73..92で160比較を最大2系統。CPU/Private/Internet Off/TPU Off・元旧imageを固定。診断Inputは4 v2・11/64/65/66 v1、比較Inputは4 v2・11 v1。

POST一度・排他lock・受理不明再送禁止。異常で新規開始を止め、実行中の別系統は保持して回収する。回収はfetch_kernel.pyのAPIで保存版出力を取り、版/4セル/設定/image/全SHA/Agent/L50/ZIP/環境と原票を独立検査してから次へ進む。監視中のみcaffeinateでidle sleepを抑制。電源/通信・蓋を開けたMacが必要。

```bash
.venv/bin/python experiments/2026-10-05_tf2-feedback-channel/controller.py --status
.venv/bin/python experiments/2026-10-05_tf2-feedback-channel/controller.py --step
```

開始後は手動Save/POST追加不要。開始・現在地はlaunch_result.md/controller_state.json/各jobのlaunch_report・recovery_report・failure_reportで確認する。ローカルtorch/Ray/ASRC/保存pickleロードは禁止。提出ZIP・元RuleBasedV1を上書きしない。

[事前固定仕様](design.json) / [元コードと原票の根拠](basis.json) / [軽量検査](verification.json) / [前回9状態](../2026-10-05_tf2-feedback-replay-retry/result.md)。
