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
（実行後に記入: 対戦成績、loss推移、完走したか、チェックポイントの保存先）

## 次に試すこと・気づいたこと
（実行後に記入）
