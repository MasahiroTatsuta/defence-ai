# 実装プロトコル（Phase 0〜7）

`docs/第5回 空戦AIチャレンジ...攻略戦略.pdf`（deepresearch戦略）と、実際に展開済みの
`simulator/sample/`（公式HandyRLサンプル一式）を突き合わせて策定した開発計画。
各Phaseの完了時に `experiments/` へ結果を記録し、アーキ・報酬設計の意思決定理由は
`docs/decision_log.md` に追記する（創意工夫レポートの元ネタ）。

## 手持ちの部品（`simulator/sample/`配下、実在確認済み・2026-09-05）

| 部品 | パス | 役割 |
|---|---|---|
| Agentサンプル | `sample/modules/r8_contest_sample/r8_contest_sample/R8ContestPyAgentSample01.py`（C++版も有） | 観測抽出・行動変換の土台 |
| ネットワーク | `R8ContestTorchNNSampleForHandyRL.py` + `SetTransformer.py` + `GenericTorchModelUtil.py` | PyTorch製。entity embedding→SetTransformer（順序不変集約）→RecurrentBlock（LSTM）→行動head |
| 報酬サンプル | `R8ContestPyRewardSample01/02.py` | 密な報酬（探知・接近・エネルギー等） |
| 学習ループ | `sample/scripts/R8Contest/HandyRLSample/`（`main.py` + `handyrl/`一式、ray分散） | `python main.py R8_contest_open_sample_S.yaml --train` |
| 模倣学習 | `ExpertWrapper`/`ExpertBI`（config内 `"type":"ExpertBI","expertModel":"R8RandomInitial"`） | ルールベースの行動を教師にBehavior Cloning |
| 自己対戦 | `r8_contest_models.R8ContestTwoTeamCombatMatchMaker` | 対戦相手プール管理（PFSP的） |
| 評価 | `sample/scripts/R8Contest/MinimumEvaluation/evaluator.py` + `candidates.json` | 学習済みモデル vs ルールベース等の多数対戦評価 |
| 学習設定例 | `configs/R8_contest_learning_config_S.json` | 密報酬3種＋勝敗報酬(MyWinLoseReward)を同時合成する構成が既にサンプルとして存在 |

「S」＝1機制御（single-asset）、「M」＝陣営全体制御。**Sを推奨**（経験効率・実装難易度）。

## Phase別プロトコル

| Phase | 目的 | 使用RLモデル/アルゴリズム | 実行場所 | Claude Codeモデル | 完了条件 |
|---|---|---|---|---|---|
| 0（完了） | 環境疎通確認 | `BasicAACRuleBasedAgent01`（既存） | ローカルDocker | — | 3試合完走・エラーなし（2026-09-05完了） |
| 0.5 | ベースライン投稿 | Phase0サンプルをそのまま`Agents/MyAgent`として提出 | — | **Sonnet 5**（定型作業） | 提出フロー体験、LBの動き把握 |
| 1 | 模倣学習で初期方策を作成 | `R8ContestTorchNNSampleForHandyRL`をimitator、`R8RandomInitial`をexpertに`ExpertBI`でBehavior Cloning | ローカルDocker(軽量)/Kaggle | **Sonnet 5**（config配線・実装） | ゼロ初期化よりrandom行動を脱した方策 |
| 2 | 密報酬RLで基礎的な試合運びを学習 | 同NN、`R8ContestRewardSample01/02`相当の密報酬、対戦相手=ルールベース固定 | **Kaggle（主）** | **Sonnet 5**（実装・監視）／挙動が不可解な時は**Opus 5**にエスカレーション | 対ルールベース勝率が安定して上昇 |
| 3 | 疎報酬でファインチューン | Phase2重みを初期値に、勝利+2/敗北−2/引分0のみに切替 | Kaggle | **Sonnet 5** | 勝率がさらに底上げ（過去実績+10%目安） |
| 4 | 自己対戦・リーグ化 | `R8ContestTwoTeamCombatMatchMaker`でスナップショットプール構築、勝率ベース相手選択（PFSP的） | Kaggle（主）／Colab（従） | **Opus 5**（カリキュラム設計・非推移性対策は設計判断の比重が高い）→実装は**Sonnet 5** | 非推移性に飲まれず安定して勝率上昇 |
| 5 | 観測・センサ融合の強化 | レーダー/IRSTの捕捉フラグ・鮮度・信頼度を観測追加（採点軸4の差別化点） | Kaggle | **Opus 5**（アーキ設計）→**Sonnet 5**（実装） | 同一シードでの新旧A/B比較（100戦）で改善確認 |
| 6 | ハイパラ探索・仕上げ | Optuna（`batch_size`中心、128→16の実績あり）、複数チェックポイントのアンサンブル | Kaggle/Colab | **Sonnet 5**（定型） | 探索結果を`experiments/`に記録 |
| 7 | 提出2体選定・レポート執筆 | 「非推移性で取りこぼさない安定高勝率」の2体を選択 | ローカルDocker（最終サニティチェック） | **Opus 5**（創意工夫レポートの論理構成・説得力が点数に直結）、下書きは**Sonnet 5**でも可 | 手元最強≠LB最強に注意、分散の小さい方を優先 |

### Claude Codeモデル運用の原則

- **デフォルトはSonnet 5**。定型的な実装・config編集・監視・ログ整理はSonnet 5で十分。
- **Opus 5に切り替えるのは「設計判断の比重が高い場面」に限定**: 自己対戦カリキュラム設計（Phase 4）、
  アーキテクチャ変更の意思決定（Phase 5）、創意工夫レポートの論理構成（Phase 7）。
  必要ならOpus 5の高速出力モード（`/fast`）も選択肢。
- Phase 2/3のRL学習中に**報酬ハッキング等の原因が一見して分からない不可解な挙動**が出た場合は、
  作業中のPhaseに関わらずOpus 5にエスカレーションする。

### 補足方針

- **フレームワーク**: PyTorch一本（サンプルがtorch実装のため）。tensorflowは評価環境の必須要件だが、
  学習コード自体では使わない見込み。
- **報酬設計**: スコア（命中率0.3等）を報酬に生埋め込みしない。ポテンシャルベースshaping＋密→疎の
  2段階（Phase2→3）。
