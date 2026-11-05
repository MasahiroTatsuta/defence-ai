# プロジェクト背景・環境仕様 — 第5回 空戦AIチャレンジ オープン部門

旧 `CLAUDE.md` の詳細を移した背景資料。パス表記は特記がなければリポジトリルート基準。
作業指示の正本は [`AGENTS.md`](../AGENTS.md)、必須ルールは [`docs/RULES.md`](RULES.md)。

**2026-11-05追加 v1.2.0専用CPU疎通・影響診断完了**: Private Inputの全11SHAとinstalled native17,019ファイルを照合し、診断7戦（R0 ZIP4・基準3）を全回収・独立検査、error0。cold公式最大0.379831秒、生成込み0.422864秒、RSS0.863049GiB。降下旋回の左右差解消と、同seedでのIRST元順序変動をnativeで確認。今回のR0のIRST行置換ではlogits差0、長期hidden/新版性能は未確定。旧新版を混ぜず次の固定重み比較を設計する。共有dist/linuxは従来のままで、専用Kaggle Inputだけを新版にした。[CPU・機構実測と残課題](../experiments/2026-11-05_v120-cpu-impact/result.md)。

**2026-11-05 配布1.2.0を回収・静的監査、環境移行は未実施**: 旧配布と全7,187ファイルを比較し変更14、追加/削除0。オープン機体の降下旋回左右差、IRST UUID順序、Agentの座標系経由情報取得制限、ユース機体旋回上限が修正された。LinuxのASRCAISim1/r8_contest_modelsはpackage版・ファイル名が同じでもnative bytesが変わる。R0/Ctrain/Pmixの制御方式に直接関係するため、別InputでCPU/offline疎通→降下旋回/IRST反復診断→新版内の固定重み比較を今後の課題にした。現行Pmix比較はv1.1.0のまま完了させ、旧版ZIPの検査を新版互換性へ流用しない。旧新版成績の合算・現在の公開点変化を新版へ帰属しない。[変更・影響・検証課題](../experiments/2026-11-05_simulator-v1.2.0-audit/result.md)。

**2026-10-12 配布版1.1.0へ差分移行・CPU疎通7戦を確認**: パッケージ版ASRCAISim1 2.0.1は据え置きでもwheelの中身・物理・観測・対戦条件・得点集計が変更された。本体/評価/設定/新9wheelを新版へ更新し、HandyRL等の独自修正を保持。defence-ai226 v1の全7戦完走・エラー0、初回モデルロード込み最大2.545秒/RSS0.954 GiB・CPU4/Python3.10/offlineを回収原票から確認した。FREE_VECTOR・固定L50のCPUロード/両陣営完走、新runtime内wheel由来17,019ファイルSHAは成功。強さの多数戦評価と最終投稿環境の全確認は残る。旧成績は当時の環境によるもので新版に合算しない。[回収結果](../experiments/2026-10-12_simulator-v110-smoke-recovery/result.md)、[事前監査](../experiments/2026-10-12_simulator-v1.1.0-audit/result.md)、[移行条件](../experiments/2026-10-12_simulator-v1.1.0-migration/result.md)を参照する。

**2026-09-14 の運用整理**: 現在地は [`HANDOFF.md`](HANDOFF.md) を優先する。
対戦評価は Kaggle CPU、RL/ray は Kaggle で実行する。以下の Docker 手順は過去の構築記録と
必要時の再構築用であり、イメージが現在も存在するという意味ではない（2026-09-07 に削除済みの記録）。
ローカル `.venv` は Policy の軽量テスト・解析用。Intel macOS に torch 2.7.0 を入れる運用は採らない
（`decision_log.md` の2026-09-05参照）。軽量テストを提出環境での動作保証と混同しない。
大会日程・投稿機能・クラウドのクォータなどは記録時点の情報であり、利用時に再確認する。

## 0. 引き継ぎ・現在地

**新しくこのプロジェクトに入る場合は [`docs/HANDOFF.md`](HANDOFF.md) を最初に読むこと。**
現在地・測定の作法・踏んだ罠・次にやることが1枚にまとまっている。

## 1. プロジェクト概要

- **コンペ**: 防衛装備庁×SIGNATE主催「第5回 空戦AIチャレンジ」オープン部門
- **日程更新（2026-10-27確認）**: [主催者案内](https://www.mod.go.jp/atla/kousouken/aichall_the5th.html)は
  開催期間2026/8/28〜2026/12/18、2週間延長と記載。SIGNATEの投稿締切時刻・部門別日程は未照合。
  旧投稿締切の記録は2026/12/04 23:59。
- **評価期間**: 2026/12/06〜12/07
- **目標**: 入賞（上位10位 ＋ 創意工夫レポート提出）
- **参加者**: 初心者。ASRCAISim1・強化学習・空戦ドメイン知識ともにこのプロジェクトで学びながら進める。
- **参考資料**:
  - `docs/空対空戦闘AIコンペ_説明資料.pdf` — 主催者説明資料
  - `docs/第5回 空戦AIチャレンジ オープン部門 入賞ロードマップ：初心者・非力Mac・無料クラウド前提の攻略戦略.pdf` — deepresearchで作成した戦略資料
  - `zip_data/` — SIGNATEからダウンロードした配布データ（simulator_dist.zip, sample_submit.zip）

旧CLAUDE.mdの構成は「Everything Claude Code」ガイド（`docs/ECC_beginner_guide.html`）の
CLAUDE.md／experiment-tracking／eval-harnessの発想を参考にしていますが、ECC本体（Web開発向け設定集）は
このRL/シミュレータ開発とはほぼ無関係なためインストールしていません。発想のみ流用しています。

## 2. 開発環境と役割分担

**プロジェクトの置き場所**: `~/dev/defence-ai`。`~/Desktop` や `~/Documents` など iCloud
「デスクトップとドキュメント」同期の対象になる場所には**絶対に置かない**こと（venvのような
大量の小ファイルとiCloud同期の相性が悪く、実際にファイル分裂事故が発生した。詳細は
`docs/decision_log.md` の2026-09-05のエントリと `docs/RULES.md` 参照）。

### ローカル: Intel MacBook Pro 2019（1.4GHz Core i5 / 8GB RAM / GPUなし）

非力なため、ローカルでは重い処理（本番の強化学習）を行わない。役割は以下の2系統に分離する。

| 用途 | 環境 | 備考 |
|---|---|---|
| コード編集・非シミュレータ依存のロジック確認 | `venv`（Python 3.10, pyenv経由） | tensorflow/torch/sklearn/lightgbm等の単体デバッグ。**ASRCAISim1自体はここに入れない**（下記の理由） |
| ASRCAISim1を要する動作確認（`validate.py`実行、少数エピソード確認、提出直前の最終サニティチェック） | Docker（`dockerfiles/Dockerfile.cpu` + `dist/linux`） | 評価環境（Linux/vCPU4/16GB）に最も近い。Intel Mac(x86_64)ならエミュレーションなしでネイティブ実行できる |

**⚠️ 重要な既知の制約（2026-09-05に検証済み）**:
`zip_data/simulator_dist.zip` の `dist/macos/asrcaisim1-2.0.1-py3-none-any.whl` を実際に展開して
中の `ASRCAISim1/core/libCore.so` を `file` コマンドで確認したところ **arm64（Apple Silicon）専用ビルド**
だった。このマシンは `uname -m` → `x86_64`（Intel Core i5-8257U）であり、**`dist/macos` のwheelはこの
マシンでは動作しない**（アーキテクチャ不一致でimport不可）。
一方 `dist/linux/asrcaisim1-2.0.1-py3-none-any.whl` の中身は `x86-64` ビルドで、こちらはこのMacの
CPUアーキテクチャと一致する。そのため、ローカルでASRCAISim1本体を動かす場合は
**Dockerfile.cpu（Ubuntu22.04 + dist/linux）を使う**方針とした。
詳しい経緯は `docs/decision_log.md` の初回エントリを参照。

Docker Desktopのリソース割当は8GB RAM機であることを踏まえ、CPU 2コア／メモリ3〜4GB程度に
制限すること（Docker Desktop設定 → Resources）。

**イメージ**: `docker build -f dockerfiles/Dockerfile.cpu -t defence-ai-cpu:latest .` でビルド済み
（2026-09-05検証済み: Python 3.10.16 / tensorflow 2.13.0 / torch 2.7.0+cpu / scikit-learn 1.6.1 /
lightgbm 4.5.0 / pandas 2.1.4 / opencv 4.11.0 / ASRCAISim1 import成功）。

**⚠️ コンテナ内では `python3` ではなく `python` コマンドを使うこと**: `Dockerfile.cpu` はPATHの末尾に
`/opt/conda/bin` を追加しているだけなので、`python3` はUbuntu標準の裸のPython（tensorflow等が
入っていない）を指してしまう。`python`（`/opt/conda/bin/python`）が正しいminiconda環境を指す。

実行例:
```bash
docker run --rm -v "$(pwd):/workspace" -w /workspace defence-ai-cpu:latest \
  python validate.py --myagent-id 0 --myagent-module-path Agents/MyAgent \
  --opponent-id 1 --opponent-module-path Agents/BenchMark --result-dir ./results
```

**Dockerビルド時の注意（8GB RAM機特有）**: ホストのメモリ逼迫（他アプリ・複数のAIコーディングセッション等）
でビルド中に `rpc error: ... EOF` が発生することがある。その場合は他の重いアプリを閉じてから再実行する。

**⚠️ `ray`を使う処理（HandyRLサンプルの学習ループ`main.py --train`等）はローカルで一切試みない**:
Docker VM用に4GB確保済みのこの8GB RAM機では、他アプリを全て閉じても空きメモリが確保できず、
`ray.init()`がタイムアウトすることを2026-09-05に実証済み（詳細は`docs/decision_log.md`）。
境界線は「ASRCAISim1を動かせるか」ではなく「rayを起動できるか」にある。ray関連のスモーク
テストも含め、必ずKaggle Notebooksで行うこと。

### クラウド: 本番の強化学習はここで行う

- **Kaggle Notebooks（主）**: 週30時間の無料GPUクォータを本番の学習に充てる。ray/HandyRLを
  使う処理は全てここで実行する（ローカルでは試みない、上記参照）
- **Google Colab（従）**: Kaggleのクォータを使い切った場合や補助的な実験に使用
- **コード同期**: GitHubプライベートリポジトリ `git@github.com:MasahiroTatsuta/defence-ai.git`
  経由。Kaggle Notebook側は`git clone`でコードを取得する運用とする
  （`zip_data/`等の大容量配布データは`.gitignore`対象のため含まれない。Kaggle側で別途
  `simulator_dist.zip`を配置し直す必要がある）

## 3. 評価環境の仕様（絶対厳守）

ここからズレると「ローカルは動くのに本番で動かない」事故になるため、バージョン・リソース制約は
一切妥協しない。

| 項目 | 値 |
|---|---|
| Python | 3.10 |
| tensorflow | 2.13.0 |
| torch | 2.7.0 |
| scikit-learn | 1.6.1 |
| lightgbm | 4.5.0 |
| その他（`simulator_dist/README.md`より） | pandas==2.1.4, timeout-decorator==0.5.0, opencv-python-headless==4.11.0.86 |
| vCPU | 4 |
| メモリ | 16GB |
| GPU | なし |
| ネットワーク | インターネットアクセス不可 |
| 1ステップの行動出力時間 | 3.0秒以内 |
| 実行時メモリ上限 | 7.5GB |
| 投稿ファイルサイズ上限 | 64MB以内 |

`validate.py` のデフォルト引数（`--time-out 3.0` `--memory-limit 7.5`）はこの評価環境の制約を
そのまま反映したものなので、動作確認時のパラメータは変更しないこと。

## 4. シミュレータと配布データ（ASRCAISim1 v2.0.1）

`zip_data/simulator_dist.zip` を展開すると以下の構造になる（2026-09-05に展開して実物確認済み）:

```
simulator_dist/
├── Agents/
│   ├── MyAgent/        提出するAgent。__init__.py・args.json・config.json
│   └── BenchMark/      対戦相手サンプル（ベンチマークAgent。本番でも対戦相手として参戦）
├── common/             対戦設定json（R8_contest_open/youth の asset_placeholder・mission_config）
├── dist/
│   ├── linux/          Linux(x86_64)用whl  ← ローカルDocker(Dockerfile.cpu)で使用
│   ├── linux_aarch64/  Linux(arm64)用whl   ← Apple Silicon向けDockerイメージ用
│   └── macos/          MacOS(Apple Silicon)用whl ← このIntel Macでは使用不可
├── dockerfiles/        Dockerfile.{cpu, gpu, macos}
├── docker-compose.yml
├── docs/html/core/     Doxygen生成の説明資料（index.htmlがトップページ）
├── figs/
├── simulator/          ASRCAISim1本体のC++ソース + core_plugins
│   └── core_plugins/   HandyRLUtility, MatchMaker, rayUtility, Supervised, torch_truncnorm
├── src/                validate.py/replay.pyの実体（fight.py, utils.py, validator.py）
├── license.txt
├── make_agent.ipynb    Agent作成手順の簡易ノートブック
├── replay.py           対戦ログを動画化するプログラム
└── validate.py          Agent同士の対戦を実行するプログラム(src/validator.pyのラッパー)
```

### 提出物の仕様

提出は zip 1本にまとめる。実例は `zip_data/sample_submit.zip`（展開すると以下の3ファイル）:

```
sample_submit/
├── __init__.py   以下4関数を実装する
│   ├── getUserAgentClass(args)         Agentクラスオブジェクトを返す
│   ├── getUserAgentModelConfig(args)   Agentのmodel configを返す
│   ├── isUserAgentSingleAsset(args)    1機操作(True) or 陣営全体操作(False)
│   └── getUserPolicy(args)             StandalonePolicyを返す
├── args.json     上記4関数に渡す引数
└── config.json   Agentモデルのconfig定義
```

サイズ上限は64MB。学習済みモデルの重みを同梱する場合はこの上限に注意する。

### スコア構造

- 勝者スコア = 0.6 + 命中率×0.3 + 時間点（最大0.1）
- 敗者スコア = 1 − 勝者スコア
- 命中率と900秒以内の撃破が重要
- レーダーとIRSTの2センサの使い分けが定性評価の採点軸に含まれる
- **最終評価はランキング50% + 創意工夫レポート50%**。コンペのテーマが強化学習であるため、
  ルールベースのみだとレポートが0点になりうる（2026-09-09初級セミナー、44:33）

### 去年からの主な仕様変更（2026-09-09初級セミナーで確認。詳細は `docs/seminar_2026-09-09/summary.md`）

- **索敵が根本変化**: レーダは確率検出＋観測誤差モデル化、実効距離ほぼ半減（100km→60km基準）。
  IRST新設（距離測定不可、方位＋方位変化率のみ）
- **場外＝実質失格**: 戦域±150km四方。範囲外は 0.01点/km/秒 の独立ペナルティで**得点相殺不可**、
  10km×100秒の逸脱で失格ライン。**場外対策は必須**（`Observation`に場外までの余裕を入れる）
- **制限時間 1200 → 1800秒**
- **護衛機の探知性UP・防御力DOWN**（RCS×16で探知距離約2倍、周回域拡大、速度低下）→ 早期発見・先回りが有効
- **ランダム性増加**（護衛の周回方向・速度・IRST性能など）→ 固定パターン最適化は不利
- 仕様の正はドキュメントではなく**シミュレータの実動作**（Doxygenに更新漏れあり）

## 5. リポジトリのディレクトリ構成

```
defence-ai/                 (実体: ~/dev/defence-ai。iCloud同期対象外)
├── AGENTS.md                 Codexの作業指示（正本）
├── CLAUDE.md                 Claude Code向け互換入口
├── .claude/
│   └── RULES.md              docs/RULES.mdへの互換入口
├── docs/
│   ├── project_context.md    このファイル（旧CLAUDE.mdの詳細）
│   ├── RULES.md              絶対厳守のルール（正本）
│   ├── HANDOFF.md            最新の引き継ぎ状況
│   ├── decision_log.md       アーキテクチャ選定・報酬設計等の意思決定ログ（創意工夫レポートの元ネタ）
│   ├── simulator_dist_README.md  simulator_dist.zip同梱README（配布データ・応募ファイル作成方法）
│   ├── seminar_2026-09-09/   初級セミナー資料（summary.md・スライドPDF・書き起こしPDF・スクショ）
│   ├── 空対空戦闘AIコンペ_説明資料.pdf
│   └── 第5回 空戦AIチャレンジ オープン部門 入賞ロードマップ....pdf
├── tutorial/                 初級セミナー配布のチュートリアル教材（SimpleAgent, RLAgent, MyReward.py,
│                             seminar_config.yaml, setup_workspace.py, tutorial.ipynb）。
│                             simulator_dist直下に置く前提なのでリポジトリ直下に配置している
├── zip_data/                 SIGNATEからダウンロードした配布データ（simulator_dist.zip, sample_submit.zip, tutorial.zip）
├── experiments/               学習実験ごとの設定・ハイパラ・結果ログ（README参照）
├── submissions/               提出用zipと投稿ログ（zip本体は.gitignore対象）
├── checkpoints/                学習済みモデル（.gitignore対象、README参照）
├── .venv/                     ローカルvenv（Python3.10, 非simulator依存ライブラリのみ。.gitignore対象）
├── Agents/                    展開したsimulator_distのAgents/（MyAgent, BenchMark）
├── common/                    展開したsimulator_distのcommon/
├── simulator/                 展開したsimulator_distのsimulator/（C++ソース、core_plugins）
├── src/                       展開したsimulator_distのsrc/（validate.py実体: fight.py, utils.py, validator.py）
├── dist/linux/                Dockerビルド用whl一式（.gitignore対象。macos/linux_aarch64は未展開・zip内に残存）
├── dockerfiles/               Dockerfile.{cpu, gpu, macos}
├── docker-compose.yml
├── validate.py / replay.py / make_agent.ipynb / license.txt
└── results/                   validate.py の実行結果出力先（.gitignore対象）
```

## 6. 開発方針（ワークフロー）

1. ローカルvenvでロジックを実装・単体テスト
2. ローカルDockerで `validate.py` を実行し、BenchMarkとの対戦が正常完走するか確認
3. Kaggle Notebooks（主）／Colab（従）で本番の強化学習を実行
4. 学習結果を `checkpoints/` に保存し、`experiments/` に設定・結果を記録
5. 提出前にローカルDockerで最終サニティチェック（args.json/config.json/`__init__.py`の4関数・64MB制限）
6. 意思決定（アーキテクチャ選定・報酬設計など）は都度 `docs/decision_log.md` に記録

## 7. 絶対厳守のルール

→ [`docs/RULES.md`](RULES.md) を参照。
