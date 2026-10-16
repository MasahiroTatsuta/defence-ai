# CPU比較器とFrozenL50学習用アダプター（retry4）

旧260はNotebookのカーネル指定漏れでセル実行前に停止。失敗原本をc8f1d61で保存後、Python kernelspecと言語情報を追加し、欠損拒否の検査を追加した。カード/seed/元Policy/NN/重み/限界は変更しない。

2026-10-17実装。事前計画は `../2026-10-16_pool-and-training-plan/`、変更前保存は `eb90a52`。
主相手・カード・seed・採否規則を変更せず、提出済みC0の13ファイルをSHAで固定する。

## 実装

- `compare_cpu.py` / `pool_worker.py`: 同CPU内の完全な2/3候補組を別の新規processで順次実行。初回回収、同一CPU、段階の期限、出力容量の条件を満たす場合だけ後続を許可する。
- `frozen_policy.py`: 元の提出CpuPolicyを1チーム1個生成し、4機の名前別hiddenを保持。resetとstepをそのまま委譲する。
- `training_adapter.py`: 実HandyRL Generatorの既知の2箇所へ接続し、固定相手では外側ModelWrapperのforward/hidden/標本化を通らない。空のmarkerモデルは呼ばれれば失敗する。実replayの独立学習経路を検査し、固定相手の観測/行動を勾配用サンプルへ入れない。
- `check_block.py` / `check_output.py` / `recover.py`: v1.1.0原得点、初回込み3秒/RSS7.5GiB、全圧縮ログ、行動・NN・hidden・物理・公開RNG・真値イベント、環境/実4セル/全原本SHAを検査する。wall時計のfinishedTimeは厳密一致から除く。
- `analyze_cpu.py`: 全カードと回収証跡が揃った段階だけ事前規則で集計する。探索の選択と独立追試を分離し、重みと設定の差替えを拒否する。

実学習へ接続するときは、各actor/learnerの初期化で `training_adapter.register(custom_classes, binding, generator_source_sha256)` を呼ぶ。
bindingには固定提出パッケージのmodule名 `package` と13ファイルの `members` を指定する。
`config_overlay(agent_config)` を環境設定へ反映し、固定側4機を非学習 `PoolFrozenL50Agent` とする。
生成actorはCPU・torch1thread、独立replayを必須とする。GPU learner上で固定Policyを実行しない。
報酬R0・入力・NN・既存重みは変更しない。

## 今回すぐ実行する4戦

`pool_adapter_retry4_j01.ipynb` はseed26101800/Redの通常C0相手とadapter相手の2戦。
APIを含む全原本の回収検査が合格した後にだけ、`release_job.py` がBlueの `pool_adapter_retry4_j02.ipynb` を解除する。
両Notebookとも4セル、CPU4、Private、offline、固定image、Input226 v1＋新版Dataset v1。
2件目には1件目の検査済みOutputも追加する。最初の2戦を並列に分離しない。

```bash
.venv/bin/python experiments/2026-10-17_pool-runtime-retry4/build_notebooks.py
.venv/bin/python experiments/2026-10-17_pool-runtime-retry4/verify_local.py
# 実装・生成物・検査結果をcommitする。
.venv/bin/python experiments/2026-10-17_pool-runtime-retry4/launch.py preflight --job 1
# job01/execution.json と job01/preflight をcommitする。
.venv/bin/python experiments/2026-10-17_pool-runtime-retry4/launch.py push --job 1
.venv/bin/python experiments/2026-10-17_pool-runtime-retry4/watch.py
```

preflight以降はbuilderを再実行しない。POSTはlockを先に作る一度限りの操作で、応答不明でも再送しない。
ユーザーの就寝中実行指示によりwatcherは30秒間隔で状態をGETし、最初の全回収合格→解除・記録→残2戦起動→全回収まで進める。
失敗時は原本を保存して停止し、異常試合を成功や性能へ加算しない。監視の上限24h。
`watch_state.json` が監視状態、`watch.log` がローカル実行ログ。監視中はMacの電源・通信・蓋を開いた状態が必要。

## 確認済みと未確認

軽量14群はstdlibとstubだけを使い、実Generator/ReplayBufferの固定ASTも実行した。
固定相手で外側NN/標本化が動かないこと、元Policyのstep/名前別hidden/reset、学習4機だけのreplay、カード/原票/API改ざん拒否を検査した。
ローカルでtorch/NumPy/Ray/ASRC・pickle・重みを実行/読込みしない。

この4戦はadapterの診断で、性能比較ではない。実GPU生成ループでの接続、A/Bの新版GPUランチャー、各3時間学習、新規A/B重みは未完了。
旧NR1の固定8動作は別計画のまま0/8。C++内部RNGの直接比較も範囲外。
既存H4/L50の提出ZIPと選択を維持する。

CPU子processの実行管理はcpu_runtime.pyのstdlib版。psutilを使う既存runtime.pyはNotebookホスト専用とし、CPU venvへimportしない。正常終了/timeout時のprocess group回収とログ保存を実子processで検査する。

262の生成器の置換範囲不備を修正。実Notebookの準備/比較起動/完了セルをstub実行し、コマンド引数・順序・回収ゲートを確認する。

263の隔離CWDへのcommon配置漏れを修正。実Fightの設定パス式からopen/youthの4設定ファイルを生成し、隔離先で読めることと全SHAを検査する。
