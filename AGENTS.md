# AGENTS.md — 第5回 空戦AIチャレンジ オープン部門

このリポジトリ全体に適用するCodexの作業指示。ユーザーへの説明・記録は日本語を基本とし、
初心者が判断できるよう、変更の目的・検証結果・未確認事項を具体的に説明する。

## 次のプロンプトのモデル指定（ユーザー指定、2026-09-23）

- 今後の最終回答の末尾に、次の作業に推奨するモデル名とreasoning effortを必ず明記する。
  形式は「次回推奨：<モデル名> ／ effort: <値>（次の作業の短い説明）」。
- 次の作業の難しさ・検証範囲に応じて選び、必要なら理由を一文で添える。
  利用可能なモデル・対応effortを確認し、モデルを実際に変更したと誤認させない。
- ユーザーがモデル選定だけを依頼して停止を指定した場合、本作業を開始せず設定を示して終了する。

## セッション開始時に読むもの

1. [docs/HANDOFF.md](docs/HANDOFF.md) — 現在地、測定の作法、次の候補。
2. [docs/RULES.md](docs/RULES.md) — 必須ルール。必ず読んで守る。
3. [docs/decision_log.md](docs/decision_log.md) — 最新の記録と、今回の作業に関係する過去の判断・失敗。
4. 実行する場合は [kaggle_nb/notebooks/notebook_cells.md](kaggle_nb/notebooks/notebook_cells.md)。

背景・配布物・環境仕様の詳細は [docs/project_context.md](docs/project_context.md) にある
（旧 `CLAUDE.md` から移行）。`CLAUDE.md` と `.claude/RULES.md` は互換入口。
新しい実測・実装と古い説明が食い違う場合は日付とコードを照合し、訂正された最新記録を優先する。
`docs/strategy_current.md` は2026-09-12のスナップショットで、現行の数値ではない。
コードの過去の設計コメントと、`args.json` / `config.json` の実際の値も区別する。

## 次のO1研究の保持上限（ユーザー承認、2026-10-27）

- 次のO1研究だけ、既存原本を含む実験記録の論理保持上限を10 GiBに変更する。
  全工程の保守予約は当初9.047465 GiB。2026-10-29の予算再設計でmetadataを128MiBへ増やし、
  9.109965 GiBへ更新（10GiB上限・GPU全8hを維持）。新予算票は
  `experiments/2026-10-29_o1-main/full_pipeline_budget.json`。旧実験の5 GiB条件・完了票は変更しない。
  承認記録は `experiments/2026-10-27_o1-measurement-first/approval.json`。
- 容量承認によってnative中立性・新seed監査・実行枠/Input版・GPU残枠などの段階条件を省略しない。
  固定R0の通常／計測の最初1対を全回収・検査してから残りへ進む。

## Kaggle実行時の連続監視（ユーザー指定、2026-10-17）

- 2026-10-29追加（「もっと省エネで」「今後は定期確認のモデル呼出しをしない」）：
  今後の監視では定期確認を目的とするモデル呼出しを行わない。正常待機中はタイマーでモデルを起こさず、
  スクリプトのイベント待ちを使う。自動で後続へ進める段階完了・試合完了はスクリプト内で処理し、
  モデルを起こすのは全工程完了・未解決の新規エラー・判断や修正が必要な状態に限る。
  30〜60秒の監視/API/SSE/300秒検出と全回収はスクリプトが継続し、モデルの定期確認と混同しない。
- 2026-10-27追加：監視はできるだけ省エネで行い、AI使用量・トークン消費を抑える。
  定期的なAPI照会・SSE受信・死活確認・300秒無応答検出・回収は低負荷スクリプトへ任せ、
  Codexへの通知は完了・新しいエラー・対応が必要な状態変化に絞る。
  変化のない定期報告、同じログ・資料の再読、状態確認だけのモデル呼出しを可能な限り避ける。
  正常な待機中は差分だけを保持し、通知可能な環境ではイベントを待つ。
  省エネを理由に無応答対応・終了までの監視・全出力回収・独立検査を省略せず、
  スクリプト監視のみの場合とCodex自身も対応中の場合は区別して記録する。
- 2026-10-20追加：監視は最低限にする。変化のない定期報告を省き、モデルへ渡す内容は
  完了・新しいエラー・対応が必要な状態変化に絞る。低負荷の監視・無応答検出・全回収は継続する。
- 2026-10-20追加：起動要求から、または最後に届いた保存版ログ・進捗応答から300秒以上
  新しい応答がなければ、同条件で再アップロードする。APIの`running`や監視側のポーリング成功は
  応答としてタイマーを戻さない。`kaggle_nb/response_watch.py`で30秒間隔に検出する。
  ユーザーの再指示・手動停止の完了を待つことを再アップロードの必須条件にしない。
  旧版の保存版・POST lock・無応答時点の監視原本を残し、停止できない旧版も終端・全回収まで
  監視する。実行枠・GPU枠・事前予算に抵触する場合は緩めず理由と再開先を記録する。
  終了済みの版は再アップロードせず回収へ進み、失敗・途中試合を成功へ加算しない。
- 今後のKaggle実行は、起動・終了・全出力回収・検査までの連続監視を一組の作業とする。
  起動報告だけでターンを終了せず、同じセッションで必要なエラー修正と再実行まで継続する。
- 待機は30〜60秒間隔の低負荷スクリプトを使い、出力は状態変化・新しいエラー・完了時を中心に読む。
  変更のないログや全資料を繰り返しモデルへ渡さず、トークン消費を抑える。
- `running`だけで実処理開始を断定しない。可能なら`kaggle_nb/follow_logs.py`で保存版のSSEログを
  併用し、OUT時刻・開始行から実開始と段階を確認する。接続timeoutは対戦timeoutと区別する。
- エラー時は失敗原本・保存版・POST lockを確保し、原因を特定して必要な回帰検査を追加する。
  許可済み範囲の修正・同条件の再実行は、ユーザーの再指示を待たずに行う。
- seed・比較条件・重み・採否境界・評価制限をエラー回避のために緩めない。
  初回の回収検査に合格してから後続を開始し、欠損や失敗試合を成功へ加算しない。
- スクリプトによる状態監視と、Codex自身による原因調査・コード修正を区別する。
  セッション中断などで対応を継続できない場合は、監視の実際の状態と再開先を記録して明示する。

## 必須ルールの要点

- Agentロジック・報酬・依存関係など大きな変更の前に、変更前の状態をコミットで保存する。
  最初に `git status --short` を確認し、既存のユーザー変更を取り消さない。
- APIトークン等は環境変数・gitignore対象の `.env`・Kaggle Secrets 等で扱う。
  コード、ログ、出力、コミットに実値を含めない。`.env.example` はプレースホルダのみ。
- 評価環境のバージョンと制約を守る。ローカルの軽量テストは提出互換性の保証ではない。
- プロジェクトは `~/dev/defence-ai` に置く。iCloud同期対象のDesktop/Documentsへ移さない。
  提出用zip単体をDesktopへコピーする既存運用は [submissions/README.md](submissions/README.md) に従う。

## プロジェクトの目的と現在地（2026-09-14の記録）

**2026-09-15更新**: H4の改善を初回・独立追試で確認し、次回以降の比較基準に採用。
H4累計400戦の平均0.6101・勝率74.75%、旧RuleBasedV1は同時期400戦で0.4759。
800戦すべてエラー0。確定版は `experiments/2026-09-15_h4-confirmation/recovered/`
`h4_confirm_20260915T051504Z_c189c9/B_h4/` の5ファイル。
`Agents/RuleBasedV1` は旧版再現用として保持し、上書きしない。
2026-09-16回収：経由点省略は各200戦でH4 0.6038対0.5107（差-4.30 SE、エラー0）となり不採用。
保存版26回収：初期位置側への割当も各200戦でH4 0.6194対0.5610（差-2.74 SE、エラー0）となり不採用。
2026-09-17保存版27回収：夜間600戦＋疎通6戦、エラー0、5時間45分で正常終了。
H4 0.61356、全機迂回0.22371、中央守備0.54146。2案とも不採用、H4を維持。
H4はBenchMark相手累計1,000戦平均0.61139・勝率75.3%。CPU検証全体が完了したとは扱わない。
2026-09-18保存版28回収：相手変更600戦＋疎通6戦、エラー0、4時間32分で正常終了。
H4対BenchMark 0.62015、対旧V1 0.55253、同型戦0.50139。陣営差・同型戦診断フラグなし。
保存版30でGPU疎通成功：37分14秒、2 epoch、更新2,533回、14試合、保存重みCPU読込み成功。
2026-09-21 defence-ai2保存版2でCPU疎通8戦完走・エラー0。24分10秒、行動最大2.43秒、最大RSS0.66 GiB。
学習モデルは0勝7敗1分。次はGPU学習を延ばす段階。性能・オフライン提出検査は残る。詳細はHANDOFFを参照。
2026-09-22 defence-ai2保存版4の6時間GPU学習を回収。50 epoch・38,126更新・206試合、全体6時間17分。
最終Learner-50の有限値/CPUロード検査成功。次はこの重みのCPU対戦評価。性能改善はまだ未確認。
2026-09-22 CPU比較セル準備: kaggle_nb/notebooks/cpu_duration_eval.ipynb。長短2重み×2相手×赤青、計80戦。
新規Notebookにsimulator Datasetとdefence-ai2保存版4/defence-ai保存版30 OutputをInput追加。全体8時間。実対戦未実行。
2026-09-22 defence-ai3保存版1で上記80戦回収・エラー0、3時間32分。Learner-50はBenchMark平均0.59919、H4平均0.55957。
短時間重みとの差3.59 SE/3.12 SE。探索で改善、H4より強いとは未確定。次は固定重みのCPU独立追試。
H4対BenchMark累計1,200戦平均0.61285・勝率75.5%。CPUでの学習モデル評価・提出条件検査は残る。
残作業と根拠は `docs/CPU_VALIDATION_STATUS.md`。Ray2.46.0指定はGPU版の一時requirementsへ同梱する。
以下の0.4862等はH4導入前の記録。

- ASRCAISim1 v2.0.1を使う空戦シミュレーション競技。目標は上位10位と創意工夫レポートの提出。
  2026-10-27確認の[主催者案内](https://www.mod.go.jp/atla/kousouken/aichall_the5th.html)では
  開催期間が2026-12-18まで2週間延長。旧投稿締切の記録は2026-12-04 23:59であり、
  SIGNATE上の新しい投稿締切時刻・部門別日程は未照合。最終評価の旧記録はランキング50%・レポート50%。
- 開発対象は `Agents/RuleBasedV1`。現行は500戦の平均スコア **0.4862**、
  BenchMark同士は200戦で **0.4931**。実質互角であり、単発の0.528を現在の実力と扱わない。
- 現行設定は `cruiseAltIndex=5` / `evadeAltIndex=5`（18,000m指定）、
  `weaveDeg=0`、`evadeOffsetDeg=180`、`breakThreshold=0.05`。
  完全な設定は `Agents/RuleBasedV1/args.json` / `config.json` を読む。
- 単純なパラメータ掃引は打ち止めという判断。次は構造変更の仮説検証またはRLへの移行。
  未実装候補は `docs/HANDOFF.md` / `docs/deepresearch_bvr_tactics.md` にある。
- Phase1/2は実施済みだが、旧学習環境のバージョン逸脱と周回条件の不一致が判明したため再学習前提。
  RL再開前にKaggle Dataset `masahirotatsuta/asrc-simulator-dist` の更新状況を確認し、
  新配布の `dist/linux/`（`ray[default,tune,rllib]==2.46.0` 指定を含む）を使う。
  配布更新で評価用wheel・ミッション・BenchMarkは不変だったという記録があり、既存の対戦測定は有効。
- 投稿機能の開放状況やクラウド利用枠は記録時点の情報。外部サービスを実際に使う際に再確認する。

## コードの役割

| 場所 | 役割 |
|---|---|
| `Agents/RuleBasedV1/__init__.py` | `RoleBasedPolicy` の判断と提出必須4関数 |
| `Agents/RuleBasedV1/agent.py` | 観測・行動空間、シミュレータへの制御出力 |
| `Agents/RuleBasedV1/args.json` / `config.json` | 方策パラメータ / 行動テーブル・モデル設定 |
| `Agents/MyAgent` / `Agents/BenchMark` | 配布の提出サンプル / 比較相手。開発中のRuleBasedV1と混同しない |
| `src/fight.py` / `src/validator.py` | 評価・計測の実体。配布物にプロジェクト独自修正がある |
| `kaggle_nb/` | 環境構築・対戦評価・掃引・診断・結果回収 |
| `tutorial/` | 初級セミナー教材（SimpleAgent・RLAgent・報酬） |
| `simulator/` | 配布ソース・HandyRL等。独自修正があるため新版で一括上書きしない |
| `experiments/` / `checkpoints/` / `submissions/` | 実験記録 / 重み / 提出物。それぞれのREADMEに従う |

## 実行環境と確認コマンド

ローカルはIntel Mac・8GB RAM・GPUなし。macOS版ASRCAISim1 wheelはarm64専用で使えない。
**ローカルでrayを起動しない。スモークテストもKaggleで行う。**
ローカルでは編集、Policyの軽量テスト、ログ解析を行う。

```bash
# リポジトリルートで実行。ASRCAISim1をスタブする軽量テスト
.venv/bin/python tests/test_rulebased_v1_policy.py
```

対戦評価はKaggle CPU、RL学習はKaggle（GPUを使う本番学習を含む）。
Notebookの既存セル一式はCPU評価用なので、学習手順と混同しない。
Dockerは必要時の予備手段。`defence-ai-cpu:latest` は2026-09-07に削除された記録がある。
再構築する場合は `dockerfiles/Dockerfile.cpu` と `dist/linux` を使用し、
コンテナ内では `python3` ではなく `python` を使う。CPU 2コア・メモリ3〜4GBに抑える。

```bash
# Kaggle専用。リポジトリルートで実行
bash kaggle_nb/setup.sh validate
/tmp/venv310/bin/python tests/test_rulebased_v1_policy.py
/tmp/venv310/bin/python validate.py --myagent-module-path Agents/RuleBasedV1 --num-validation 1 --make-log 0
```

Kaggleの詳細な評価・掃引・結果回収手順はNotebookセルの正本を使う。
`--myagent-module-path` 等はCWDからの相対パス。`run_matches.py` の `--num N` は
陣営ごとN戦、合計2N戦。学習環境は `setup.sh train` を使う。

評価仕様: Python 3.10 / tensorflow 2.13.0 / torch 2.7.0 / scikit-learn 1.6.1 /
lightgbm 4.5.0 / pandas 2.1.4 / timeout-decorator 0.5.0 / opencv-python-headless 4.11.0.86。
vCPU 4・メモリ16GB・GPUなし・オフライン。行動出力3秒以内、実行時メモリ7.5GB、提出zip 64MB以内。
`validate.py` の `--time-out 3.0` / `--memory-limit 7.5` は変更しない。

## 実験と検証の進め方

- 対戦に関わるコードを変更したら、軽量テスト → Kaggleで1戦完走 → 両陣営で多数戦、の順に確認。
  文書だけの変更ではリンク・差分・参照の整合性を確認する。
- 強さの比較は**平均スコアと標準誤差（SE）**。1試合の観察は診断用。
  差が **2 SE未満なら採用しない**。測定を増やし、エラー試合数も必ず確認する。
- 値が動かない場合は、観測分布と行動テーブルの上限・下限を確認する。
  既存の行動空間の範囲外を指定しても効果を試したことにはならない。
- 掃引用モジュール名は `run_sweep.py` の `sanitize()` を通す。
  エラー・欠損・NaNを成功や採用根拠に変換しない。
- Kaggle出力の回収は `fetch_kernel.py` を使う（既存CLIで認証失敗の実績）。
  APIはSave Versionした出力を返すため、実行版・内容・ハッシュで結果の新しさを確認する。
- 実験の設定・結果・環境・対応重みを `experiments/<日付>_<実験名>/` に記録。
  判断理由は `docs/decision_log.md`、引き継ぎ状況は `docs/HANDOFF.md` を更新する。
- `zip_data/`・`dist/`・重み・提出zipはGit対象外。提出は必須4関数と関連ファイルを
  zip直下に置き、サイズと評価環境での完走を確認し、`submissions/log.md` に記録する。
