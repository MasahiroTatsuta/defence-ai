# Phase2: 密報酬RL（初回本番学習）

## 日付・実行環境
- 開始日: 2026-09-07
- 実行環境: Kaggle Notebooks（GPU T4等）
- コード: GitHub `defence-ai` main branch（`git log -1`のコミットハッシュを実行後に追記）

## 変更点（Phase1からの差分）
- 学習config: `R8_contest_learning_config_S_phase2_dense.json`
  （`R8_contest_learning_config_S.json`から`MyWinLoseReward`を除外、密報酬3種のみ）
- `epochs: -1` + `time_limit: 28800`（8時間で自動終了、9時間セッション上限に対し1時間マージン）
- `minimum_episodes`/`update_episodes`: 5→20
- `maximum_episodes`(replay buffer): 200→3000（サンプル既定値）
- `capacity`(PrioritizedReplayBuffer): 2000→2000000（サンプル既定値）
- `policy_to_imitate: ["Expert"]`は維持（ユーザー判断: Phase2でも模倣学習を並存させる）

## 設定ファイル
`config.yaml`（このディレクトリ内）参照。

## 結果

**成功。`time_limit`(28800秒=8時間)で正常終了。**

- 実測所要時間: `elapsedTime 28832.6 sec`（約8時間0分33秒。time_limitは各epoch境界でチェックされるため僅かに超過）
- 総エピソード数: 290
- モデル更新回数(epoch): 12回（epoch 0〜11）
- 終了メッセージ: `Time limit reached.` → 全4ワーカー正常close → `Learner finished server`（今回はシャットダウン時のエラーも無し）

### 対Initial(ルールベース)レーティング推移
| エピソード範囲 | レーティング(Learner側) | 傾向 |
|---|---|---|
| 開始時 | 1500.00 | - |
| 〜episode 100前後 | 1355.19まで下降 | Initialに負け越し |
| episode 115〜 | 上昇に転じる | Initialに勝ち越し始める |
| episode 290(終了時) | **1657.21** | 開始比+157 |

episode115以降、Initial相手にBlue(Learner)勝利が明確に増加（PayOffも0.2台→0.6台まで上昇）。
**学習によって実際に強くなったことを示す明確な証拠。**

### loss推移
- 方策損失(p): 0.276(epoch0) 〜 0.235(epoch3, 最小) 〜 0.30前後で安定(epoch8以降)
- 価値損失(v): 0.002〜0.005と一貫して小さい(価値関数はうまく適合)
- エントロピー(ent): 8.25(epoch0) → 7.64(epoch11)と単調減少（方策が確信を持ち始めている）

### チェックポイント
Kaggle側: `results/Open/Single_phase2/policies/checkpoints/Learner-latest.pth`（最終重み、epoch11）
`Learner-5.pth`, `Learner-10.pth`など`checkpoint_interval:5`ごとの番号付き中間チェックポイントも保存。

ローカル: `checkpoints/2026-09-07_phase2-dense-reward/`に`Learner-latest.pth`,
`Learner-5.pth`, `Learner-10.pth`をダウンロード・保存済み（2026-09-07）。
KaggleのOutputタブからのダウンロード時、拡張子が`.zip`表示になっていたが、
中身はPyTorchの標準ZIPコンテナ形式そのもの（`.format_version`, `data.pkl`等を含む）
であり、`.pth`への拡張子変更のみで復元可能。`unzip -t`でアーカイブ破損がないことを確認済み。

## 次に試すこと・気づいたこと

- **模倣学習(policy_to_imitate)を有効にしたままでも、密報酬RLは問題なく機能し、明確な性能向上が見られた。**
  Phase1診断時に疑った「Expertとの対戦待ちでハングする」問題は、実際にはCPU要求超過が
  真因であり、模倣学習自体に問題はなかったことが改めて確認できた。
- 対Learner*(自己対戦)は概ね五分五分で推移しており、自己対戦としては妥当な挙動。
- 次のPhase3（疎報酬でのfine-tune）は、このチェックポイント(`Learner-latest.pth`)を
  `initial_weight`に指定して開始する。ただし、SIGNATE主催の環境構築アドバイスミーティング
  （2026-09-07頃予定）の内容を確認してから着手する方針（ユーザー判断）。
