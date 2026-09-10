# 意思決定ログ

アーキテクチャ選定・環境構築方針・報酬設計など、後から「なぜそうしたか」を説明できるようにするための
記録。提出時の「創意工夫レポート」の元ネタにもなるため、都度追記する。

フォーマット: 日付 / 決定事項 / 背景・調査内容 / 選んだ理由 / 却下した選択肢とその理由

---

## 2026-09-05: ローカルでのシミュレータ実行方式をDocker(Dockerfile.cpu)に決定

**決定事項**: ローカル（Intel MacBook Pro 2019, x86_64, 8GB RAM, GPUなし）でASRCAISim1本体を
要する作業（`validate.py`実行、少数エピソードの動作確認、提出直前の最終サニティチェック）は、
`dockerfiles/Dockerfile.cpu` + `zip_data/simulator_dist.zip` 内 `dist/linux` のwhlを使う
Dockerコンテナで行う。ローカルの素のvenvには ASRCAISim1 自体はインストールしない。

**背景・調査内容**:
- `zip_data/simulator_dist.zip` の `dist/macos/asrcaisim1-2.0.1-py3-none-any.whl` を展開し、
  中の `ASRCAISim1/core/libCore.so` を `file` コマンドで確認したところ
  `Mach-O 64-bit dynamically linked shared library arm64` = **Apple Silicon専用ビルド**だった。
  README.mdにも「MacOS(Apple Silicon)用のwhlファイル」と明記されている。
- このマシンは `uname -m` → `x86_64`（Intel Core i5-8257U @ 1.40GHz）。
- 同様に `dist/linux/asrcaisim1-2.0.1-py3-none-any.whl` 内の `libCore.so` を確認すると
  `ELF 64-bit ... x86-64` で、こちらはこのMacのCPUアーキテクチャと一致する。
- `dockerfiles/Dockerfile.cpu` は Ubuntu22.04 + `dist/linux` を使う構成であり、
  Intel Mac上のDocker Desktopであればエミュレーション（Rosetta/QEMU）なしで
  ネイティブ実行できる（Apple Silicon Macだとむしろ逆にこちらがエミュレーション必須になる）。

**選んだ理由**:
- 評価環境（Linux/vCPU4/メモリ16GB/GPUなし）に最も近い実行環境を、公式に用意された
  Dockerfileでそのまま再現できる。
- アーキテクチャが一致するため、Apple Silicon MacでのDocker実行のようなエミュレーションの
  性能劣化・互換性リスクがない。

**却下した選択肢**:
- **`simulator/`以下のC++ソースをx86_64向けに自前ビルド**: Docker不要で完結するが、
  README記載のビルド手順・注意点（cmake<3.30の指定、Boost互換性など）はApple Silicon向けの
  記述のみで、Intel Mac(x86_64)でのソースビルドは未検証。非力な機種（1.4GHz Core i5/8GB RAM）
  でのビルド失敗・長時間化のリスクが高いため見送り。
- **ローカルでは非実行、Kaggle/Colabのみで動作確認**: Docker導入もビルドも不要だが、
  「ローカルで少数エピソードの動作確認を行う」という当初の開発方針（非力Mac前提の役割分担）が
  実現できなくなるため見送り。

**付随する運用上の注意**:
- Docker Desktop未導入のため、導入が別途必要（本ログ作成時点では未実施）。
- 8GB RAM機であることを踏まえ、Docker Desktopのリソース割当はCPU 2コア／メモリ3〜4GB程度に
  制限する。
- ローカルDockerは「単発〜数エピソードの動作確認」「提出直前の最終サニティチェック」専用とし、
  本番の学習（self-play等）はKaggle Notebooks（主）／Google Colab（従）で行う。

---

## 2026-09-05: torch==2.7.0 のローカル実行手段をDockerに一本化

**決定事項**: ローカルの `.venv`（pip）には `torch` をインストールしない。torchを使うコード
（HandyRLサンプル等）のローカル動作確認は、Dockerコンテナ（`Dockerfile.cpu`、`dist/linux` 由来の
`torch==2.7.0+cpu`）でのみ行う。

**背景・調査内容**:
- PyPIのJSON APIで `torch==2.7.0` の配布ファイル一覧を確認したところ、macOS向けは
  `macosx_11_0_arm64` のみで、**x86_64（Intel Mac）向けwheelが存在しない**ことを確認した
  （PyTorchは近年のバージョンでIntel Mac向けビルドの提供を終了している）。
  他の固定バージョン（tensorflow==2.13.0, pandas==2.1.4, scikit-learn==1.6.1, lightgbm==4.5.0,
  opencv-python-headless==4.11.0.86, timeout-decorator==0.5.0）はいずれもx86_64 macOS向け
  wheelが存在し、実際に `.venv` へのインストール・importに成功している。
- 代替として conda-forge には `pytorch-2.7.0` の `osx-64`（Intel Mac）向けCPUビルドが
  存在することも確認した（`cpu_generic_py310`, `cpu_mkl_py310` 等）。

**選んだ理由**:
- どのみちASRCAISim1本体の実行にはDockerが必須（前項の決定）であり、`Dockerfile.cpu` は
  torchを含む評価環境相当のライブラリ一式をLinux x86_64向けに揃えている。ここに torch専用の
  conda環境を別途追加すると、pip venv・conda venv・Dockerの3系統管理になり、初心者には
  複雑になりすぎると判断した。
- Dockerコンテナ1つを「バージョン一致を保証する唯一の環境」として扱うほうがシンプルで、
  「評価環境と異なるバージョンで動作確認しない」というルールも徹底しやすい。

**却下した選択肢**:
- **conda-forge (miniforge)を追加導入し、torch関連のみconda環境で動かす**: ネイティブに
  高速にtorchコードを試せる利点はあるが、管理する環境が増え、非力なマシン・初心者という
  前提に対して複雑さがリスクに見合わないと判断し見送った。将来的にDocker起動のオーバーヘッドが
  開発速度上の実害になった場合は再検討する。

---

## 2026-09-05: プロジェクトを `~/Desktop` から `~/dev` へ移動（iCloud同期によるファイル消失事故）

**決定事項**: プロジェクトルートを `~/Desktop/defence-ai` から、iCloud「デスクトップと
ドキュメント」同期の対象外である `~/dev/defence-ai` に移動した。以後このプロジェクトは
`~/dev/defence-ai` を正とする。

**背景・調査内容**:
- 環境構築中、`.venv`（pipのpip自体が壊れる）や `rm -rf` の部分失敗（"Directory not empty"）が
  繰り返し発生した。
- 調査の結果、このMacで **iCloud Drive「デスクトップとドキュメント」同期が有効**
  （`FXICloudDriveDesktop = 1`）であり、`brctl status` で `~/Desktop/defence-ai/.venv` 以下の
  大量の小ファイル（site-packagesの`.pyc`など数千個）が同期待ちで滞留していることを確認した。
- 最終的にiCloudが競合と判断し、`~/Desktop/defence-ai` フォルダの中身
  （`CLAUDE.md`・`.claude/`・`docs/`・`zip_data/`）が丸ごと `~/Desktop/defence-ai 2` という
  別フォルダに分離され、元の `~/Desktop/defence-ai` には `.venv` しか残らないという事故が発生した
  （データ自体は `defence-ai 2` 側に無事残っており、消失はなかった）。

**選んだ理由**:
- Python venvのような大量の小ファイルを扱う開発ディレクトリと、iCloud Desktop同期の相性が
  悪いことは広く知られている問題であり、対症療法（同期を待つ、頻繁にコミットする等）では
  再発を防げない。
- アカウント全体でiCloud「デスクトップとドキュメント」同期を無効化する案もあったが、Desktop上の
  他の個人ファイルにも影響するため見送り、プロジェクトフォルダを同期対象外の場所へ移すという
  影響範囲の小さい対処を選んだ。

**対応内容**:
- `defence-ai 2`（無事だったファイル）から `CLAUDE.md`・`.claude/`・`docs/`・`zip_data/` を
  SHA256チェックサム照合の上で `~/dev/defence-ai` にコピーし、`.venv` は作り直した
  （venvは生成物であり壊れた状態を引き継ぐ理由がないため）。
- 確認・削除の許可を得た上で、Desktop側の2つのフォルダ（`defence-ai`, `defence-ai 2`）は削除した。

**教訓**: 今後このプロジェクトに関するファイルは `~/Desktop` や `~/Documents`
（iCloud同期対象）には置かない。

---

## 2026-09-05: 開発プロトコル（Phase 0〜7）を採用

**決定事項**: `docs/implementation_protocol.md` にまとめたPhase 0〜7の開発プロトコルを採用する。
土台はゼロから自作せず、`simulator/sample/`に同梱されている公式HandyRLサンプル一式
（Agent/Reward/SetTransformer実装/学習ループ/模倣学習/MatchMaker/評価ハーネス）を使う。

**背景・調査内容**:
- `docs/第5回...攻略戦略.pdf`（deepresearch）が「サンプル同梱のHandyRL改造版を土台にする」ことを
  過去大会(第3回・第4回)の上位解法から導いていた。
- 実際に `simulator/sample/` の中身（`R8ContestTorchNNSampleForHandyRL.py`,
  `SetTransformer.py`, `main.py`+`handyrl/`, `ExpertBI`設定, `R8ContestTwoTeamCombatMatchMaker`,
  `evaluator.py`）を確認し、deepresearchの想定通りの部品が実在することを検証した。
  `R8_contest_learning_config_S.json` には密報酬3種＋勝敗報酬を合成する構成が既にサンプルとして
  含まれている。

**選んだ理由**:
- 過去3回分の大会で上位者が全員「サンプル改造」路線であり、自作は非効率と判明している。
- 手持ちの部品を検証した上で採用することで、存在しない機能を前提にした計画倒れを避けられる。

**Phase構成**（詳細は `docs/implementation_protocol.md`）:
0(完了)環境疎通確認 → 0.5ベースライン投稿 → 1模倣学習 → 2密報酬RL → 3疎報酬ファインチューン →
4自己対戦・リーグ化 → 5センサ融合強化 → 6ハイパラ探索 → 7提出2体選定・レポート執筆。

**Claude Codeモデルの使い分け**: デフォルトSonnet 5、カリキュラム設計(Phase4)・アーキ設計(Phase5)・
創意工夫レポート執筆(Phase7)など設計判断の比重が高い場面のみOpus 5に切り替える方針とした
（コストと設計品質のバランス）。

---

## 2026-09-05: HandyRL(ray)の実行はローカルで一切試みず、全てKaggleで行う方針に転換

**決定事項**: `simulator/sample/scripts/R8Contest/HandyRLSample/main.py`（ray分散処理を使う
HandyRL学習ループ）は、軽量な「スモークテスト」であってもローカルDockerでは実行しない。
Phase1以降の学習系タスクは全てKaggle Notebooksで行う。ローカルは`validate.py`等、rayを
使わない範囲の実装・動作確認に限定する。

**背景・調査内容**:
- Phase1準備として、`policy_to_imitate: ["Expert"]`等パラメータを極小化したスモークテスト用yaml
  (`R8_contest_open_sample_S_smoketest.yaml`)を作成し、ローカルDockerで`main.py --train`を
  試みた。
- 1回目: `ray._private.ray_constants.NODE_DEFAULT_IP`が存在せずcrash。原因は`rayUtility`の
  依存指定が`ray>=2.7.0`と下限のみでバージョン上限を固定しておらず、pipが最新版(2.58.0、
  非公開定数削除済み)を入れていたため。→ try/exceptでハードコード代替してパッチ。
- 2回目: `ray.init()`がタイムアウト。ログを追うと、`Dockerfile.cpu`がrayの要求に反して
  `protobuf==3.20.3`へダウングレードしている影響でrayのdashboardモジュールがクラッシュし、
  それに引きずられてray本体の起動が失敗していた。→ `include_dashboard=False`でパッチ。
- 3回目（パッチ適用後）: 試みる前にホストの空きメモリを確認すると、**ユーザーが他の
  アプリを全て閉じた状態でも空きメモリが24MB**という状況だった。内訳を調べると、
  Docker Desktop用VMに4GB(3.8GiB)を確保済み、macOS自体のwired memoryが常時2.2〜2.3GB、
  という構造的な逼迫であり、個別プロセスを閉じても解消しないことが判明した。

**選んだ理由**:
- このMac(8GB RAM)は、Docker VM(4GB)を除くと実質4GB程度しか使えず、そこにray本体の
  常駐プロセス群(GCS・raylet・object store等)を追加で起動する余地がないと判断した。
- これは当初のdeepresearch戦略が既に指摘していた「学習本番はMacでは非現実的」という
  前提と整合する。境界線は「ASRCAISim1を動かせるか」ではなく「rayを起動できるか」に
  あることが今回の実験で具体的に判明した。
- 見つけた2つのバグ修正(NODE_DEFAULT_IPパッチ、include_dashboard=False)はray自体の
  問題であり、Kaggle側でも`pip install`で最新rayが入れば再発しうるため、そのまま
  Kaggleでも活用できる。

**対応内容**:
- ローカル↔Kaggleのコード同期のため、GitHubにプライベートリポジトリ
  (`git@github.com:MasahiroTatsuta/defence-ai.git`)を作成しpush。Kaggle Notebook側は
  ここから`git clone`してコードを取得する運用とする。
- `gh` CLIの導入は試みたが、Homebrewがこの機種(Intel Mac)向けのビルド済みバイナリを
  提供しておらず依存の`go`をソースからビルドする重い処理になったため中止。既存のSSH鍵が
  GitHubに登録済みだったため、リポジトリ作成はユーザーがGitHub Web UIで行い、pushは
  SSH経由で実施した。

---

## 2026-09-05〜06: Kaggle上でのPhase1模倣学習スモークテスト、複数の環境差異を修正（進行中）

Kaggle Notebook上で`main.py`（HandyRL学習ループ）を動かす過程で、ローカルでは踏まなかった
複数の問題が判明し、都度`main.py`等にパッチを当てた。

1. **Python 3.12 vs 3.10**: Kaggleのデフォルト実行環境はPython 3.12だが、`asrcaisim1`
   wheelの`libCore.so`はPython 3.10専用ビルド。→ システムに元からあった`/usr/bin/python3.10`を
   使い、`virtualenv`（`venv`標準モジュールは`python3.10-venv`のapt取得が404で失敗したため
   使わず、ensurepip非依存の`virtualenv`パッケージを利用）でPython3.10環境を作成。
2. **tensorboard未インストール**: `handyrl/train.py`が`torch.utils.tensorboard`を使うため追加。
3. **PYTHONPATHがrayワーカープロセスに伝わらない**: `r8_contest_sample`はpipインストールされた
   パッケージではなくPYTHONPATH経由のローカルプラグインのため、rayが生成するLearner/Worker等の
   別プロセス（既に起動済みのPythonインタプリタを使い回す）には`runtime_env`経由の環境変数だけでは
   反映されない（sys.pathはインタプリタ起動時に一度だけ構築されるため）。→ `main.py`の
   `additionalInitializer`フック内で直接`sys.path`を書き換えるよう修正。
4. **configがC++版クラス名を指定**: `R8_contest_agent_ruler_reward_models.json`が
   `r8_contest_sample.R8ContestAgentSample01`等（C++版、ビルドしていない）を指定しており、
   「not registered as a class name in the Factory」エラーの真因だった。→ Python版
   （`R8ContestPyAgentSample01`等）に置き換え。

上記4点を修正後、学習ループ自体は起動し、複数エピソードが完走、Learnerも学習を開始した
（`Learner started training`）ことを確認。しかし**模倣学習(`policy_to_imitate: ["Expert"]`)を
有効にした状態で2時間経っても`epoch 0`から進まない**現象が発生。ログを見る限りExpertとの
対戦が一度も発生していなかったため、模倣学習のバッチ生成がExpertの経験データ待ちで
ハングしている可能性を疑い、切り分けのため`policy_to_imitate: []`（模倣学習オフ）で
`R8_contest_open_sample_S_kaggle.yaml`（GPU+並列4）を実行して原因を特定中。

**教訓**: `simulator_dist.zip`に同梱されたサンプル一式は、ドキュメントに書かれている
設定例（学習config等）をそのまま使うと、C++版とPython版の混在やバージョン非互換など、
提供時点から動作しない箇所が複数ある。鵜呑みにせず、エラーメッセージを都度一次情報として
突き合わせる必要がある。

---

## 2026-09-06: 「epoch 0から進まない」の真因を特定・修正 — CPU要求の合計が実コア数を超過

**決定事項**: `handyrl/train.py`・`handyrl/batcher.py`にハードコードされていた
`num_cpus=1`（ReplayBuffer, MatchMaker, Learner, BatcherWorker×num_batchers個）を
それぞれ0.25〜0.5の分数CPUに引き下げ、あわせてyaml側の`worker_options.num_cpus`も
1.0→0.25(ローカル)/0.5(Kaggle)に引き下げた。

**背景・調査内容**:
- 模倣学習を無効化した状態でも、17エピソード完走・Learner学習開始後もmodel_epochが
  0から進まない現象が継続。`ray.get([...isRunning...])`という通常のポーリング処理中に
  KeyboardInterruptで正しく止められたことで、「本当にハングしているのではなく、
  正常なポーリングループ中」であることが判明し、model_epoch不増加の原因は別プロセス
  （Learner/Trainerスレッド内部）にあると特定。
- `handyrl/train.py`のTrainer.train()は`self.batcher.batch()`(=`Batcher.batch()`=
  `self.queue.get()`)が最初の1件を返すまでブロックし続ける実装。`Batcher.batch()`の
  データは`BatcherWorker`アクター群が`replay_buffer.select_episode`から生成して
  queueに詰める。
- コードを直接確認したところ、`ReplayBuffer`(num_cpus=1)・`MatchMaker`(num_cpus=1)・
  `Learner`(num_cpus=1)・`BatcherWorker`×`num_batchers`(各num_cpus=1、ハードコード)が
  全てray上でCPUを1個ずつ占有要求する実装だった。
  - smoketest設定(num_parallel=1, num_batchers=1)でも合計5CPU要求 vs
    ローカルDocker=2CPU上限、Kaggle=4CPU(`nproc`で確認)。
  - kaggle.yaml設定(num_parallel=4, num_batchers=2)では合計9CPU要求 vs Kaggle=4CPU。
  - rayはアクターが要求するCPUを確保できない場合、**エラーを出さず該当アクターを
    無期限にpending状態にする**ため、見かけ上「進んでいるのに一部だけ進まない」
    ハングとして観測されていた。

**選んだ理由**:
- これらのアクター(ReplayBuffer/MatchMaker/BatcherWorker)はI/O待ちが主でCPU計算量は
  小さいため、フルCPU1個を占有する必要はなく、分数CPU化が妥当。Learnerも主にGPU
  (num_gpus)を使うため0.5で十分と判断。
- yaml側の`worker_options.num_cpus`も同様に引き下げ、Worker数を増やしても
  合計CPU要求が実コア数を超えないようにした。

**却下した選択肢**:
- **num_parallel/num_batchersを1に固定し続ける**: それでも固定コスト(ReplayBuffer+
  MatchMaker+Learner=3CPU程度)だけで実コア数に迫り、並列化のメリットを全く
  活かせないため見送り。

**次のアクション**: この修正を適用した状態で、模倣学習オフのままKaggleで再実行し、
model_epochが進むか確認する。進めば模倣学習(`policy_to_imitate: ["Expert"]`)を
再度有効化して同様に確認する。

**結果（2026-09-06、Kaggle GPU T4、num_parallel=4/num_batchers=2で実行）: 成功。**
epoch 0→1と正常に進み、`epochs:2`の設定通り2回のモデル更新後にワーカーが正常終了
（`Learner finished server`）。所要時間は約35分(elapsedTime 2107.0 sec)。
CPU要求超過の修正がハングを解消したことを確認。
終了直前に`ray.exceptions.OwnerDiedError`（PrioritizedReplayBuffer.add_episodes）が
出たが、これは学習完了後のシャットダウン時に既に終了したワーカーの保有データを
参照しようとした際のray側の競合エラーで、学習自体の成否には影響しない。
次は`policy_to_imitate: ["Expert"]`を再度有効化し、模倣学習込みで同様に完走するか
確認する（Phase1の本来の目的）。

**追加結果（2026-09-06、`policy_to_imitate: ["Expert"]`再有効化後）: 成功。**
epoch 0→1と正常に進み、2回のモデル更新後(`updated model(669)`→`updated model(993)`)に
`Learner finished server`で正常終了。終了直前に`OwnerDiedError`（前回と同種）と
`OSError: Writer is closed`（既に閉じたtensorboard writerへの書き込み試行）が出たが、
いずれも学習完了後のシャットダウン時競合エラーで学習の成否には影響しない。

**Phase1（模倣学習によるHandyRL学習パイプラインの疎通確認）はこれで完了とする。**
残課題（低優先度）: シャットダウン時の`OwnerDiedError`/`Writer is closed`を解消したい
場合は、ワーカーのシャットダウン順序を調整する必要があるが、学習の正常完了を妨げないため
現時点では対応しない。

---

## 2026-09-07: Phase2（密報酬RL初回本番学習）の設計

**決定事項**:
1. **報酬構成**: 密報酬3種（`MyReward01-1`, `MyRewardSample01`, `MyReward02`）のみを使用し、
   疎報酬（`MyWinLoseReward`、勝敗+2/-2/引分0相当）は除外する。deepresearch戦略が推奨する
   「密→疎の2段階学習」（Phase3で疎報酬のみに切り替えてfine-tune）に従う。
   新設定ファイル: `R8_contest_learning_config_S_phase2_dense.json`。
2. **模倣学習**: `policy_to_imitate: ["Expert"]`はPhase2でも維持する（ユーザー判断）。
   vendorサンプルの元々の仕組み上、Expertとの対戦は対戦相手プールに混ざる一種の対戦相手として
   自然に扱われるため、密報酬RLと並存させても学習を歪めるリスクは低いと判断。
3. **終了条件**: `epochs: -1`（無制限）+ `time_limit: 28800`（8時間）に変更。
   train.pyに元々`time_limit`（秒）超過で自動終了する機能があることを確認して活用。
   Kaggleの9時間セッション上限に対し1時間の安全マージンを確保。
4. **その他パラメータ**: `minimum_episodes`/`update_episodes`を5→20（診断用の極小値から、
   勾配が安定する程度に増量）、`maximum_episodes`(replay buffer)・`capacity`
   (PrioritizedReplayBuffer)をサンプル既定値(3000, 2000000)に戻す（診断用に絞る必要が
   なくなったため）。`batch_size:16`はtxfjw氏の実績値をそのまま維持。

**記録先**: `experiments/2026-09-07_phase2-dense-reward/`（config.yamlのコピー・result.md）。

**運用上の注記**: ローカルの`defence-ai-cpu` Dockerイメージ(8.93GB)は、学習が全面的にKaggle
に移った現状では使用頻度が低く、ディスク空き容量が4.2GBまで逼迫していたため削除した
（あわせて`docker system prune`でビルドキャッシュ8.9GBも削除、空き容量9.3GBまで回復）。
提出前の最終サニティチェック時に再ビルドする。

---

## 2026-09-07: Phase2（密報酬RL初回本番学習）完了・成功

Kaggle GPU T4、`R8_contest_open_sample_S_phase2.yaml`（num_gpus:1, num_parallel:4,
policy_to_imitate維持、MyWinLoseReward除外の密報酬のみ）で8時間(`time_limit:28800`)の
本番学習を実行。`Time limit reached.`で正常終了、290エピソード・12回のモデル更新完了。

**結果**: 対ルールベース(Initial)レーティングが1500→1657.21まで上昇。episode115以降で
明確にInitialへの勝率が向上しており、密報酬RLによる学習効果を実証できた。
方策損失は0.2〜0.3で安定、価値損失は一貫して小さく、エントロピーは8.25→7.64と単調減少
（方策の確信度が高まっている）。詳細は`experiments/2026-09-07_phase2-dense-reward/result.md`参照。

**副次的な確認事項**: Phase1診断時に「模倣学習(policy_to_imitate)がExpertとの対戦待ちで
ハングしているのでは」と疑ったが、模倣学習を維持したままのPhase2が問題なく機能し明確な
性能向上を示したことから、この疑いは誤りで、真因は別途特定済みのCPU要求超過だったことが
改めて裏付けられた。

**次のアクション**: Phase3（疎報酬fine-tune、`Learner-latest.pth`を`initial_weight`に指定）は、
SIGNATE主催の環境構築アドバイスミーティング（2026-09-07頃予定）の内容を確認してから
着手する方針（ユーザー判断、GPU無料枠を大きく使う前に方針転換リスクを見極めるため）。

---

## 2026-09-09: SIGNATE初級セミナー参加・Phase3着手判断の材料整理

Phase2完了時に「Phase3（疎報酬fine-tune）はSIGNATE主催ミーティングの内容を確認してから
着手する」としていた、そのミーティング（初級セミナー、講師: 中村氏／SIGNATE）に参加。
資料一式をリポジトリへ取り込んだ。要点の全文は `docs/seminar_2026-09-09/summary.md`。

**取り込んだもの**:
- `docs/seminar_2026-09-09/` … 講演スライドPDF、書き起こしPDF（質疑を含む）、スクショ6枚、`summary.md`
- `tutorial/` … 配布 `tutorial.zip` の展開物。教材が「simulator_dist直下に置く」前提のため
  リポジトリ直下に配置（`SimpleAgent/`＝最小ルールベース、`RLAgent/`＝学習可能版、
  `MyReward.py`、`seminar_config.yaml`、`setup_workspace.py`）
- `zip_data/tutorial.zip` … 配布zip本体（`.gitignore`対象）

**Phase3の判断に直結する事実**:
1. **投稿機能が未実装**。「今月中旬ごろの投稿機能実装を目指して対応中」（お詫びスライド）。
   2026-09-09時点で提出はできない。
2. **シミュレータ修正版の配布が「中旬、もしくはもう少し後」**。まとめて出す方針。
3. **講師が明言（書き起こし 59:44）**: 「強化学習をあまりこのタイミングでやってしまうと、
   修正版が来たときに役に立たない可能性もあるので、あまり詰めない方がいいかもしれない。
   アイデアベース／どう設計したら効率がいいかの検証までにして、ルールベースを詰めるとか、
   どうやったら効率よく強化学習できそうかに絞ってやるのがまずいい」
4. **索敵仕様が根本変化**（レーダ実効距離100km→60km相当・確率検出＋観測誤差、IRST新設）。
   スライド6に「重みは読込可だが索敵変化で実戦性能低下、**再学習前提**」と明記。

→ **Phase2で得た `Learner-latest.pth` は、修正版配布後に再学習が必要になる可能性が高い。**
Kaggleの週30時間GPUクォータを今このタイミングで Phase3 に投入するのは、投資が無駄になる
リスクが大きい。**Phase3の本番学習は修正版シミュレータの配布を待って着手する**方針とし、
待機期間は下記に充てる（この期間の作業はGPU不要でローカルDockerのみで完結する）。

**待機期間にやること（講師推奨のハイブリッド戦略と一致）**:
- ルールベースの作り込み。講師は「ルールベースで1〜2日頑張ればベンチマークにほぼ100%勝てる」
  「いきなり強化学習だと強い状態にならない。ルールベースで追い込みつつ徐々にRLへ置き換える」
  （49:49, 01:01:53）と述べており、これが最も効率のよい進め方とされた。
  具体案: 4機への役割分担（ディフェンス/アタッカー）と高度の使い分け、護衛対象機への
  迂回接近、対象別の射撃距離最適化（反撃してこない護衛対象には接近して確実に）、
  回避行動に必ず「降下」を入れて旋回速度を稼ぐ。
- 場外対策の実装確認。今年から範囲外は 0.01点/km/秒 の**独立ペナルティ（得点相殺不可）**、
  10km×100秒の逸脱で失格。戦域は±150km四方だが初期配置では後方の余裕が55km程度しかなく、
  被弾警報での180度反転を繰り返すと `PENALTY` で失格して負ける。
  → **場外までの余裕を Observation に必ず入れる**（教材が実測で確認した事例として明記されている）。
- `tutorial/SimpleAgent` をローカルDockerで動かし、ベースラインを実測する
  （Dockerイメージは2026-09-07に削除済みのため再ビルドが必要）。

**その他、方針の裏付けが取れた点**:
- **S方式（分散型）**は昨年の上位入賞者でほぼ主流。1試合で複数機分のデータが取れ学習効率が
  約4倍、機数増減に強い。我々の `R8_contest_learning_config_S_*` は妥当。
  ただしチーム連携の学習にはネットワーク側の工夫（Attention等）が要るとされた。
- **最終評価はランキング50%＋レポート50%**で、コンペのテーマが強化学習であるため
  「ルールベースだけで1位になってもレポートは0点」（44:33）。入賞目標である以上、
  RLの組み込みは必須であり、Phase2〜3の路線自体は正しい。

**未反映の技術的注意点**（実装時に効くもの、詳細は summary.md §7）:
- `commands` は必ず `control()` で出す。`deploy()` だけで書くと基底クラスが毎tickリセットして
  `asset.CONTROL() failed` で落ちる。`interval.step: 3.0` では確実に顕在化する。
- 学習時（`seminar_config.yaml` の `policy_config.Learner.model_config`）と推論時
  （`RLAgent/model_config.yaml`）のネットワーク構成は完全一致必須。不一致だと `.pth` 読込に失敗。
- 制限時間は 1200→**1800秒**に延長。`hit_rate` は引き分け時に0になる仕様。
- 仕様の正はドキュメントではなく**シミュレータの実動作**（Doxygenに更新漏れあり）。
- 生成AIの利用はOK（入力データが学習される設定は外すこと）。講師自身も環境構築を
  コーディングエージェントに任せたと明言。

**次のアクション**: 中級セミナー（2026年10月予定、昨年上位入賞者のアプローチ／レポートで
高得点を取るポイント／強化学習サンプルコード紹介）にも参加する。

---

## 2026-09-09: Kaggle成果物の回収と、Phase2学習環境がバージョン規定から逸脱していた件

Phase1/2 の Kaggle Notebook (`masahirotatsuta/defence-ai`, version 2) の成果物をローカルへ
回収した。あわせて `kaggle_nb/` にクラウド実行用のスクリプトを整備した。

**回収したもの**（`experiments/2026-09-07_phase2-dense-reward/` 配下）:
- `matches.csv` … 290エピソード分の全対戦記録。`Rating[Learner]`/`Rating[Initial]` を含み、
  1500→1657 の推移の一次資料。レポート用の図はここから作れる
- `tensorboard/events.out.tfevents.*` … 学習曲線の原本（2ファイル）
- `matchmaker/Learner-{5,10}.dat` … MatchMaker の状態スナップショット
- `kaggle_stdout.log` … 実行時の標準出力全文（316KB）
- `installed_packages.txt` … 実際に入ったパッケージ一覧（pip freeze 相当）
- `kaggle_nb/notebooks/defence-ai.ipynb` … Notebook 本体（4セル）と `kernel-metadata.json`

`.pth` 3ファイルはローカルの `checkpoints/` と md5 一致を確認済みのため再取得しない。

### 判明した問題: Phase2の学習環境が評価環境の指定バージョンとズレていた

`installed_packages.txt` により、Phase2 の学習が以下の環境で行われていたことが判明した。

| パッケージ | 評価環境の規定（CLAUDE.md §3） | Phase2の実際 |
|---|---|---|
| torch | 2.7.0 | **2.14.0** |
| pandas | 2.1.4 | **2.3.3** |
| lightgbm | 4.5.0 | 4.5.0 |
| numpy | （規定なし） | 2.2.6 |
| ray | （規定なし） | 2.58.0 |
| protobuf | （規定なし） | 7.36.1 |

**原因**: `dist/linux/requirements.txt` は whl のファイル名を並べているだけで依存の
バージョンを一切固定していないため、pip が全ての推移的依存を最新に解決した。Notebook 側でも
`lightgbm==4.5.0` しか固定していなかった。

**影響**: 学習済み `.pth` は state_dict なので torch 2.14→2.7 で読める可能性は高いが保証はない。
また提出物は評価環境の torch 2.7.0 上で動くため、モデル定義が 2.7 以降の API に依存していれば
そこで落ちる。CLAUDE.md §3 の「ここからズレると『ローカルは動くのに本番で動かない』事故になる
ため一切妥協しない」という方針に照らして、これは是正すべき逸脱である。

**対応**: `kaggle_nb/setup.sh` を修正した。whl を入れた**後**に評価環境の指定バージョンへ
強制的に揃える順序とし（先に torch を入れても whl のインストールで上書きされるため）、
最後に torch/pandas の実際のバージョンを表示して確認できるようにした。
Phase3 の学習はこの修正版セットアップで行う。

なお protobuf は、初級セミナー教材が 3系 + `googleapis-common-protos==1.63.0` を案内している
一方、Phase2 は 7.36.1 のまま ray が正常動作していた。したがって固定せず、
ImportError が出た場合のみ教材の案内を試す方針とした（`setup.sh` にコメントで記載）。

### 副次的な発見

- **Kaggle の新形式APIトークン（`KGAT_` 始まり）は公式 `kaggle` CLI では使えない。**
  新形式は `Authorization: Bearer` 専用だが、CLI は最新の 1.7.4.5 時点でも
  `username:key` の HTTP Basic 認証しか実装しておらず 401 になる（実測で確認）。
  そのため REST API を Bearer で直接叩く `kaggle_nb/fetch_kernel.py` を用意した。
- **Notebook の出力に `git clone` したリポジトリ全体が含まれ、65,874ファイルに膨れていた**
  （`.git/` 込み、venv も `/kaggle/working` 配下）。Save Version のたびにこれが保存される。
  `setup.sh` では venv を `/tmp/venv310` に置いて出力から外した。
- Kaggle Dataset `masahirotatsuta/asrc-simulator-dist` に `dist/` が登録済みであることを確認。
- Kaggle CPU セッションは 4コアで**評価環境の vCPU 4 と一致**し、インターネットを OFF にできる。
  ローカルDockerは8GB機の制約で2コアに絞る必要があり `--time-out 3.0` の検証が本番とズレるため、
  対戦の動作確認は Kaggle CPU セッションで行う方針とする（GPUクォータも消費しない）。
  そのためのバッチ実行スクリプトとして `kaggle_nb/run_matches.py` を用意した。

---

## 2026-09-09: 評価ループの整備（src/fight.py の計測項目を追加）

自作エージェントの強さを測れるようにするため、`src/fight.py` に診断用の出力項目を追加した。
初級セミナーで講師が「出力する項目を増やしても投稿ファイルには全く影響しない」（22:07）と
明言しているため、配布物への手入れとして許容される範囲と判断した。

**背景**: 配布版の `fight.py` は `hit_rate` / `time_bonus` / `step_count` を既に出力している
（当初「hit_rateは講師が独自に追加したもの」と誤解していたが、配布版に元から入っていた）。
実際の不足は、`hit_rate` が**勝者の分しか計算されず、引き分けや無効試合では 0.0 に潰れる**点
だけだった（`fight.py:452`。講師も 22:21 で同じ指摘をしている）。今年は評価軸に命中率が
入ったため、負け試合・引き分け試合でも自陣営の命中率を追えないと改善の方向が分からない。

**変更内容**: 得点計算に使われる `hit_rate` は一切変更せず、診断用の内訳を別キーで追加した。
- `hit_rates` … 陣営別の命中率（勝敗によらず算出）
- `launchedMissiles` / `wastedMissiles` … 陣営別の射撃弾数・非命中弾数
- `spentTime` … シミュレーション内の経過秒数（900秒が時間点の境界。既存の `finishedTime` は
  実時間、`step_count` はステップ数であり、いずれも時間点の判定には直接使えない）

算出式は公式のものと同一にして比較可能性を保った。したがって公式実装の癖もそのまま引き継ぐ:
撃墜された機体が抱えていた残弾も「射撃した」と数えられる（`remainedNumMissiles` が生存機の
分しか集計されないため）、誘導弾以外の要因で彼機が減ると命中率が 1.0 を超えうる、の2点。

**あわせて** `kaggle_nb/run_matches.py` を新項目に対応させ、自陣営命中率・平均決着時間・
「決着した試合のうち900秒以内だった割合」を集計するようにした。集計ロジックは合成データで
単体検証済み（引き分け時に公式 `hit_rate` が 0 でも自陣営の値を拾えることを確認）。
実機での検証は Kaggle CPU セッションでのベースライン実測時に行う。

---

## 2026-09-09: ベースライン初回実測と、計測系のバグ3件の修正

Kaggle CPU セッション(nproc 4)でベースラインを実測した。環境は
**torch 2.7.0+cpu / pandas 2.1.4** で評価環境の規定どおりに揃い、前回のズレは解消。
`ASRCAISim1 OK`、3組×20戦（Red/Blue 各10戦）を**エラー0件**で完走した。

### 初回の実測値（この数値は下記バグのため参考値）

| 対戦 | 結果 | 平均スコア | 終了理由 |
|---|---|---|---|
| BenchMark 対 BenchMark | 3勝6敗（+引分11） | 0.472 | ELIMINATION 9 / TIMEUP 11 |
| MyAgent 対 BenchMark | 3勝8敗（+引分9） | 0.446 | ELIMINATION 11 / TIMEUP 9 |
| SimpleAgent 対 BenchMark | 0勝16敗（+引分4） | 0.277 | ELIMINATION 16 / TIMEUP 4 |

SimpleAgent の全敗は教材の記述どおりで、**エラー0件**という健全性の要件は満たしている。

### 修正したバグ

**(1) `src/validator.py` — 引き分けが常に0と数えられていた（配布版のバグ）**

`fight.py` の `run()` は引き分け時に `winner = 'Draw'` を返すが、`validator.py:174` が
`elif winner == '':` としか比較しておらず、`num_draw` が一度も加算されていなかった。
実測で「勝敗数の合計が試合数に満たない」ことから発覚（例: Red 10戦で
ELIMINATION 4・TIMEUP 6 なのに 1勝3敗0分）。今年は TIMEUP による引き分けが半数を占めるため、
放置すると勝率の分母を誤読する。`winner in ('', 'Draw')` に修正した。

**(2) `kaggle_nb/run_matches.py` — 勝敗判定を配布版に依存させない形に変更**

上記の修正とは別に、集計側でも `validation_results.json` の `win`/`loss`/`draw` に頼らず、
`scores` の大小から自前で勝敗を判定するようにした。配布版の実装に依存しないほうが安全なため。
合成データで「勝敗数の合計が試合数に一致する」ことを検証済み。

**(3) `src/fight.py` — 命中率が実態より大幅に低く出る問題**

公式の命中率は `launchedMissiles = 初期弾数 - 生存機の残弾` で算出するため、
**撃墜された機体が抱えていた未使用の弾も「射撃した」と数えられる**。自軍が多く撃墜される
ほど分母が水増しされ、実測では BenchMark 同士でも命中率 0.033 という非現実的な値になった。
公式スコアの算出は勝者に対してのみ行われるため公式実装では問題が表面化しにくいが、
改善の方向を見る診断指標としては使えない。

→ 撃墜機の残弾も差し引いた `hit_rates_all` を追加した(`hitCounts` / `launchedMissilesAll` も
併せて出力)。公式の `hit_rate` / `hit_rates` はそのまま残してあるので混同しないこと。
`run_matches.py` は両方を表示する（`命中率 x.xxx(公式式 y.yyy)`）。

### あわせて確認できたこと

- `fight.py` を読んで、**オープン部門は機体性能がランダム化される**ことを確認した
  （`asset_spec_randomization`）。`num_missiles` が **4〜8 でランダム**、`rcs_scale`・
  `radar_range`・`radar_coverage`・`irst_range`・`maximum_speed`・`missile_thrust`・
  `shot_approval_delay` も機体ごとにランダム。護衛対象機は `rcs_scale` 6.4〜16.0。
  初級セミナーの「ランダム性増加、固定パターン最適化は不利」はこれを指す。
  **弾数が試合ごとに変わるため、命中率の比較には試行回数が要る。**
- 1試合あたりの所要時間は 4並列で約 90〜150 秒。20戦で約10分。

### 次のアクション

修正版で再実測する。BenchMark 同士（および中身が同一の MyAgent 対 BenchMark）は
理論上 50% になるはずで、初回は決着した20戦中6勝（30%）だった。二項検定で p≈0.12 と
有意ではないため、バグ修正後に試行回数を増やして確認する。ここが 50% から外れるなら
陣営そのものに有利不利があることになり、戦術設計に影響する。

---

## 2026-09-10: ベースライン実測（600戦）完了。計測系の健全性を確認し、伸びしろを特定

Kaggle CPU セッションで 3組×200戦（計600戦、約4時間、**エラー0件**）を実施。
詳細は `experiments/2026-09-10_baseline/result.md`。環境は torch 2.7.0+cpu / pandas 2.1.4 /
nproc 4 で評価環境の規定どおり。

**計測系は健全と判定した。** `Agents/MyAgent` は配布時点で `Agents/BenchMark` と同一なので、
BenchMark対BenchMark と MyAgent対BenchMark は「同一エージェント同士＝勝率50%」という
同じ仮説の独立した反復にあたる。平均スコアは 0.4931 / 0.4867（理論値0.5）、決着ベース勝率は
46.7% / 44.3% でいずれも二項検定 p>0.25。合算237戦中108勝（45.6%）。
**2026-09-09 の初回実測で見えた「30%」はサンプル不足によるノイズだった**（決着20戦、p≈0.12）。
陣営（Red/Blue）による有意な偏りも検出されなかった。

さらにスコア式の検算も一致した。勝者57戦の平均で
`0.6 + 0.3×0.1152 + 0.0852 = 0.7197` が実際の平均スコア 0.7197 と小数点以下4桁まで一致し、
`fight.py` のパッチを含む集計パイプライン全体の正しさが確認できた。

### 判明した伸びしろ（今後の設計判断の根拠）

勝者スコア 0.720 の内訳は **勝利 0.600 ＋ 命中率 0.035 ＋ 時間点 0.085**。

1. **時間点はほぼ天井**。最大0.1に対して既に0.085取れている（勝てる試合は平均919秒で決着）。
   ここを詰めても伸びは 0.015 しかない。**速攻を主目的に据える必要はない。**
2. **命中率が最大の伸びしろ**。寄与はわずか 0.035（最大0.3）で、勝者の命中率は中央値0.09・
   最大0.33。BenchMark ですら10発撃って1発当たる程度であり、**最大 +0.265 の余地がある。**
   セミナーで講師が「射撃距離の最適化」「無駄撃ちを減らす」を繰り返し挙げていたのは
   このスコア構造を踏まえたものと考えられる。
3. **引き分けが約4割**（BenchMark同士で200戦中78戦がTIMEUP、双方0.5点）。
   引き分けを勝ちに変えれば1試合あたり +0.22 で、命中率改善と同等以上のインパクトがあり、
   しかも決着を早めれば時間点も付く。

→ **改善の優先順位は「引き分けの削減 ≧ 命中率の改善 > 時間短縮」**とする。
deepresearch戦略資料およびセミナーの「速攻が有利」という表現は、時間点そのものより
「決着させること（引き分けを避けること）」の効果が大きいという形で理解するのが正確である。

### SimpleAgent の位置づけ

200戦で **0勝182敗18分**、平均スコア 0.2423。教材の記述（3戦全敗）どおりで、1勝もできない。
ただしエラー0件、場外失格（PENALTY）は200戦中2件（1%）に留まり、教材の場外対策は機能している。

→ 自作ルールベースは SimpleAgent の延長ではなく、**BenchMark（`BasicAACRuleBasedAgent01`）の
挙動を参考にして組む**方が近道と判断する。SimpleAgent は Observation/action の設計例および
「エラーなく完走する最小構成」の参照先として使う。

### 次のアクション

自作ルールベース `Agents/RuleBasedV1` の実装に着手する。

---

## 2026-09-10: 勝敗条件の解明 — 戦闘機の撃墜は1点にもならない

`Agents/RuleBasedV1` の設計に入る前に、なぜ引き分けが4割発生するのかを調べたところ、
**このコンペの勝敗条件を根本的に誤解していた**ことが判明した。

### 根拠: `r8_contest_models/config/factory/ruler.json`

```json
"modelNamesToBeConsideredForElimination": { "Red":[".*Escorted.*"], "Blue":[".*Escorted.*"] },
"terminalAtElimination": true,
"terminalAtBreak": false,
"pHit":   { "Default":0.0, ".*Escorted.*":1.0 },
"pCrash": { "Default":0.0, ".*Escorted.*":1.0 },
"pAlive": { "Default":0.0, ".*Escorted.*":0.0 },
"pAdv": 0.0,
"pBreak": 0.0,
"maxTime": 1800, "minTime": 100
```

- **ELIMINATION（試合終了かつ勝利）の判定対象は `.*Escorted.*` のみ。**
  `BasicAACRuler01.cpp:270` の `aliveCount` は `isToBeConsideredForElimination` を通った
  Asset しか数えず、その集合が空になった瞬間に `eliminatedTime` が立つ。
  **戦闘機を4機全滅させても試合は終わらないし、1点も入らない**（`pHit`/`pCrash` の
  `Default` が 0.0）。
- 前進による加点（`pAdv`）も防衛ライン突破（`pBreak`）も 0。
- したがって**得点が動くのは「敵の護衛対象機を落とす」ときだけ**である。

### 実測データとの整合

- 決着した122戦の終了理由は**全て ELIMINATION**、引き分け78戦は全て TIMEUP。
  BREAK も WITHDRAWAL も一度も発生していない。
- 勝利時の生存機数は自軍4.70／敵3.37（5機中）。最頻値は **5/4**（22戦）＝
  自軍は無傷で、敵は護衛対象機1機だけを失っている。**消耗戦では決着していない。**
- 引き分け78戦のうち69戦で自軍が4機以上生存。平均17.6発撃って命中0.60。
  **どちらも敵の護衛対象機に到達できず、戦闘機同士で撃ち合って弾を浪費している。**

### 戦略への含意（従来の想定からの転換）

これまで「命中率を上げる」「速攻で倒す」を改善方針としていたが、より上位の原則がある。

1. **敵戦闘機との交戦は勝敗に寄与しない。** 落としても加点ゼロ、試合も終わらない。
   価値は「自軍護衛対象機への脅威を減らす」という防御的なものに限られる。
2. **勝ち筋は敵の護衛対象機を落とすことのみ。** しかも今年の護衛対象機は
   `rcs_scale` 6.4〜16.0（探知距離約2倍）・速度低下・**反撃してこない**という、
   極めて狙いやすい標的になっている（セミナー「護衛機の探知性UP・防御力DOWN」）。
3. **命中率が低い真因は「無価値な標的に撃っている」こと。** 引き分け試合で17.6発撃って
   0.6命中という数字は、敵戦闘機への遠距離射撃が大半を占めていると考えられる。
   護衛対象機に絞れば、命中率と勝率が同時に改善する。

セミナーの「アタッカーの機動：敵護衛対象機に対しては、少し迂回しながら接近する」
「反撃してこない護衛対象には接近して撃つ（命中率改善）」という助言は、この構造を
踏まえたものだったと理解できる。

### 実装上の制約: 護衛対象機は航跡から直接は識別できない

`Track3D` が公開するのは **`pos` と `vel` のみ**（`simulator/src/Track.cpp:299-315`）。
機種や陣営内での役割は入っていない（セミナー「相手の機体諸元は位置と速度のみ」と一致）。
基底の `TrackBase` は `truth`(UUID) を持つが、ヘッダに「この情報を取得可能とするかどうかは
シミュレーションモデルの作成者が決めてよい」とあり、依存すべきでない。

→ **幾何的に推定する**しかない。手掛かりは `fight.py` の `initial_states` にある:

```
Fighter : pos [-20000..20000, 95000..105000, -12000..-6000], vel 260..280
Escorted: p1 [100000,120000,-10000] ↔ p2 [-100000,120000,-10000], radius 5000, vel 250
```

護衛対象機は**自陣の戦闘機よりさらに後方（奥）を、2点間で周回**している。したがって
「敵陣方向にもっとも深い位置にある彼機航跡」がほぼ護衛対象機に対応する。
速度が 250 で一定（`maximum_speed` は 0.9〜1.1 倍のみランダム）という手掛かりも使える。

### 次のアクション

この理解に基づき `Agents/RuleBasedV1` を設計・実装する。設計方針は
`docs/rulebased_v1_design.md` に記す。

---

## 2026-09-10: RuleBasedV1 初版は完敗。役割配分は原因ではなかった

`numAttackers` を 0〜4 で掃引（各100戦、計500戦、エラー0件）。詳細は
`experiments/2026-09-10_rulebasedv1-sweep/result.md`。

**結果は完敗**: 500戦で3勝482敗15分。平均スコアは 0.234〜0.276 で、SimpleAgent の
0.2423 とほぼ同じ。BenchMark 同士の 0.4931 には遠く及ばない。

### 掃引が答えたこと

役割配分はこの問題の原因ではない。最良の `numAttackers=4` でも2位との差は 1.1 SE で
有意ではなく、**`numAttackers=0`（全機ディフェンダー、誰も敵護衛対象機を狙わない）でも
0勝94敗**だった。役割の割り振りを変えても結果はほとんど動かない。

掃引は「役割配分が伸びしろか」という問いに「違う」と明確に答えたので、投資としては有効
だった。パラメータを更に振っても意味がないことも同時に分かった。

### 本当の問題: 一方的に殲滅されている

生存機数（自/敵、5機中）の最頻値が **0/5 で 77〜86%** を占める。自軍平均生存は
0.09〜0.27機、敵は4.81〜4.95機。BenchMark 同士では敗者でも3.38機残っていたのに、
RuleBasedV1 は戦闘機4機と護衛対象機の全てを失っている。決着も早い
（平均672〜847秒 対 BenchMark同士1285秒）。

つまり「戦術が拙い」のではなく、**空戦そのものが成立していない**。

`numAttackers` が増えるほど自射撃数が減る（8.9 → 1.2発）ことから、アタッカーは
敵護衛対象機に射程40km以内まで近づく前に撃墜されていると考えられる。

### 教訓

「勝敗条件は敵護衛対象機の撃破のみ」という発見自体は正しいが、**その前提として
自軍が生き残っていなければ何も始まらない**。BenchMark に対して生存できる基礎的な
空戦能力（回避・反撃）を先に確立する必要がある。セミナーで講師が「まずベンチマークに
勝てるものを作る」と言っていたのは、この基礎の部分を含んでいたと理解すべきだった。

### 次のアクション: パラメータ調整ではなく原因の切り分け

自軍が全滅する原因の候補は2つあり、区別しないと次の手が決まらない。

1. **一方的に撃墜されている** — 敵戦闘機を無視して撃たないため反撃を受け続ける、
   あるいは回避機動（180度反転＋降下）が BenchMark の誘導弾に対して無効
2. **自機が墜落している** — `control()` の高度制御を SimpleAgent の「altMin/altMax で
   挟む」方式から「目標高度へ向かう」方式に変更した影響。ここは SimpleAgent で
   実績のある書き方から離れた箇所であり、疑う価値がある

`--make-log 1` で1試合の observation を残して高度の推移を見れば区別できる。
高度が0に向かっていれば墜落、そうでなければ被撃墜。動画化（`--replay 1` → `replay.py`）は
さらに情報量が多く、セミナーでも講師が繰り返し勧めていた手段である。

---

## 2026-09-10: 全滅の原因を特定し、RuleBasedV1 を設計し直した

`--make-log 1` の1試合ログを `kaggle_nb/diagnose_match.py` で解析し、原因を特定した。

### 診断結果: 墜落ではなく、BVRで一方的に撃墜されていた

```
t=225s  4機 → 3機   直前の高度[9.0, 8.82, 8.85, 9.0]   高度を保ったまま
t=228s  3機 → 2機   直前の高度[9.0, 8.46, 8.86]
t=237s  2機 → 1機   直前の高度[8.96, 7.23]
射撃要求を出したステップ数: 15 / 405
敵護衛対象機を推定できていた割合: 25.7%   最接近距離: 30.0 km
```

- **高度9kmを保ったまま12秒間で3機が連続撃墜。** `control()` の高度制御は無実だった
  （疑っていた2候補のうち「自機が墜落している」は否定された）
- **その直前まで被弾警報は0。** t=210 の時点で警報0、その15秒後から全滅が始まる。
  回避行動は一度も発動していない。撃たれたことに気づかないまま落ちている
- **射撃要求は405ステップ中15回(3.7%)。** 撃たれる一方で撃ち返してもいない

### 設計上の誤り3点

1. **射程のしきい値が小さすぎた。** 護衛対象機40km・戦闘機60kmにしていたが、教材が
   「しきい値は大きめにして `isLaunchableAt` の判定に任せる。小さすぎると近づく前に
   撃墜されて一発も撃てない（30kmでは実測で射撃要求が0回だった）」と**明記していた罠**を
   そのまま踏んでいた（tutorial.ipynb §5）。→ 両方 80km に。
2. **役割で「撃たない」を作ってしまった。** 「得点が動くのは護衛対象機の撃破だけ」という
   発見から「敵戦闘機は無視してよい」と結論したのが飛躍だった。撃ち返すこと自体が相手を
   回避行動に追い込む防御になる。撃たない側は一方的に撃たれ続ける。
   → 役割は「何を優先して狙うか」と「どこに位置取るか」だけに留め、
   **どの役割でも撃てるものは撃つ**。
3. **警報を待ってから避けていた。** 実測で警報0のまま全滅しており、警報後の回避では遅い。
   → 撃った直後は進路を大きく振り（クランク、既定50度×6ステップ）、平時も一定周期で
   蛇行する（既定20度×8ステップ周期）。直線飛行を避ける。

あわせて `maxSimulShot` を 2→4 に上げた（教材の RLAgent と同じ）。撃ち返して相手を
回避行動に追い込むには2発では足りないと判断。

### 実装

`Agents/RuleBasedV1` を書き換えた（新しいディレクトリは作らない。初版の実測値は
`experiments/2026-09-10_rulebasedv1-sweep/` に、コードは git 履歴に残っている）。
Policy を「射撃判断」と「進路判断」に分離し、射撃は進路と独立に毎ステップ判断する。
機体ごとの状態（クランク・蛇行の位相）は `agentFullName` で引く。

単体テスト（`tests/test_rulebased_v1_policy.py`）も書き直し、22項目すべて通過。
特に「どの役割でも撃てるものは撃つ」「機体ごとに状態が独立している」を明示的に検証した。

### 中断した実験

この診断と並行して Save & Run All で回っていた `numAttackers` の再掃引は途中で止めた。
初版で既に実施済み（500戦）で、今回も `numAttackers=0` が 0勝91敗 0.243、`=1` が
0勝85敗 0.261 と前回とほぼ同じ数字が出ており、新しい情報が無いため。
同じセッションで回した200戦の評価（1勝177敗22分、平均スコア 0.256）も前回の追認だった。
