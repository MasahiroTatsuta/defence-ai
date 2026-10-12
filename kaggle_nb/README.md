# kaggle_nb/

Kaggle Notebooks 上で ASRCAISim1 を動かすためのセットアップとバッチ実行スクリプト。

**2026-10-12 配布版1.1.0へ移行、CPU疎通7戦は完走・回収検査合格（エラー0）。**
初回読込み込み最大2.545秒/RSS約0.95 GiB、CPU4/Python3.10/offline。強さの多数戦評価と最終投稿環境の全確認は残る。
[回収結果・残作業](../experiments/2026-10-12_simulator-v110-smoke-recovery/result.md)。
`setup.sh`は[新版manifest](distributions/v1.1.0.json)の全wheel/requirements SHAを検査し、
同名・同版の旧wheelを拒否する。新版専用InputとCPU疎通は
[移行記録](../experiments/2026-10-12_simulator-v1.1.0-migration/result.md)を参照。
以下の「事前準備済み」は旧配布Datasetの履歴で、新版のアップロード完了を示さない。

## なぜ Docker ではなく Kaggle なのか

ローカルの `dockerfiles/Dockerfile.cpu` は「Intel Mac(x86_64) で Linux 用 whl を動かす」
ためのものだが、Kaggle Notebooks は最初から Ubuntu の x86_64 なので **Docker は不要**で、
whl を直接 pip install すれば動く（Kaggle Notebook に Docker デーモンは無いので、
そもそも `docker build` は実行できない）。

さらに評価環境への忠実度はこちらの方が高い。

| | ローカルDocker | Kaggle CPU | 評価環境 |
|---|---|---|---|
| vCPU | 2（8GB機の制約で絞る必要がある） | 4（`nproc`実測） | **4** |
| メモリ | 3〜4GB | 約30GB | 16GB |
| インターネット | 通っている | **OFFにできる** | **不可** |

`--time-out 3.0`（1ステップの行動出力時間）の検証は CPU 数に左右されるため、
2コアのローカルDockerで測った数字は本番とズレる。またインターネットを OFF にできるので、
提出前の最終サニティチェックでは「ネットワークアクセス不可」制約を実際に検証できる。

`validate.py` は CPU のみで動くので、**CPUセッションで回せば週30時間のGPUクォータを消費しない。**

## 事前準備（済み）

`zip_data/` と `dist/` は `.gitignore` 対象でリポジトリに入っていないため、
simulator_dist の `dist/linux/` 一式（whl 9個 + `requirements.txt`）は
**Kaggle Dataset `masahirotatsuta/asrc-simulator-dist` として登録済み**。
Notebook に Add Data しておけば `setup.sh` が `/kaggle/input` 配下から
`asrcaisim1-*.whl` を探して自動検出する。

## API トークンの注意（重要）

Kaggle が現在発行するトークンは `KGAT_` で始まる新形式で、**`Authorization: Bearer` 専用**。
一方 **公式の `kaggle` CLI は最新の 1.7.4.5 時点でも `username:key` の HTTP Basic 認証しか
実装していない**（`kaggle/configuration.py` の `get_basic_auth_token`）ため、新形式トークンを
`kaggle.json` に入れても **401 になり、CLI は使えない**。実測で確認済み:

| 方式 | 結果 |
|---|---|
| `Authorization: Bearer KGAT_...` | 200 |
| Basic 認証（`username:key`） | 401 |

そのため Notebook のソースや出力の取得には CLI ではなく `fetch_kernel.py`（REST API を
Bearer で直接叩く）を使う。トークンは `~/.kaggle/kaggle.json` の `"key"` か環境変数
`KAGGLE_KEY` に置く（**リポジトリ内には絶対に置かない**）。

## Notebook 側の手順

```python
# 1. リポジトリを取得（プライベートリポジトリなので Kaggle Secrets に PAT を入れておく）
#    Notebook 側の設定: GPU/CPU の選択、Internet ON、Add Data で asrc-simulator-dist
!git clone https://<TOKEN>@github.com/MasahiroTatsuta/defence-ai.git /kaggle/working/defence-ai

# 2. 環境構築（validate 用。学習を回すなら train）
!bash /kaggle/working/defence-ai/kaggle_nb/setup.sh validate

# 3. 動作確認
%cd /kaggle/working/defence-ai
!/tmp/venv310/bin/python validate.py --num-validation 1
```

2回目以降のセッションでは `git pull` するだけでコードが最新になる。
`setup.sh` は毎セッション実行が必要（`/tmp/venv310` はセッションごとに消える）。

## ベースラインを測る

```bash
/tmp/venv310/bin/python kaggle_nb/run_matches.py \
    --myagent-module-path tutorial/SimpleAgent \
    --opponent-module-path Agents/BenchMark \
    --num 20 --jobs 4 --json-out results/baseline_simpleagent.json
```

今年から初期配置がランダム化されたため、`validate.py` の既定である 3 戦では勝率の差を
判定できない。このスクリプトは Red/Blue 両陣営で N 戦ずつ回し、勝率・平均スコア・命中率・
時間点・平均step数・終了理由の内訳をまとめて出す。エラーのあった試合は最後に必ず列挙する
（投稿前チェックの本体）。

**module path は実行時のカレントディレクトリからの相対パス**で指定する必要がある
（内部でパス区切り文字を `.` に置き換えてモジュールとして読み込むため、絶対パスだと失敗する）。
必ずリポジトリのルートから実行すること。

## ファイル

| ファイル | 内容 |
|---|---|
| `setup.sh` | Python3.10 venv の作成と依存インストール。`validate` / `train` の2モード |
| `run_matches.py` | validate.py を並列でまとめて回して集計する |
| `fetch_kernel.py` | Notebook のソース・stdoutログ・出力ファイルをローカルへ取得する |
| `notebooks/` | 取得した Notebook のソース（`.ipynb`）とメタデータ |

## 既知の落とし穴（`docs/decision_log.md` 2026-09-05〜06 より）

- **Python 3.12 では動かない。** Kaggle の既定は 3.12 だが `asrcaisim1` wheel の
  `libCore.so` は 3.10 専用ビルド。`/usr/bin/python3.10` + `virtualenv` で切る
  （`venv` 標準モジュールは `python3.10-venv` の apt 取得が 404 で失敗するため使わない）。
- **ray のワーカープロセスに PYTHONPATH が伝わらない。** `r8_contest_sample` は
  PYTHONPATH 経由のローカルプラグインなので、ray が生成する別プロセスには
  `runtime_env` 経由の環境変数だけでは反映されない（`sys.path` はインタプリタ起動時に
  一度だけ構築されるため）。`main.py` の `additionalInitializer` フック内で
  直接 `sys.path` を書き換える対応済み（commit 9dac464）。
- **ray の CPU 要求が Kaggle の 4 コアを超えるとハングする。** `ReplayBuffer`・
  `MatchMaker`・`Learner`・`BatcherWorker`×`num_batchers` が各 1 CPU を占有要求する。
  合計が確保できないと ray は**エラーを出さずに該当アクターを無期限 pending** にするため、
  「一部だけ進まない」ハングとして観測される。`num_parallel` / `num_batchers` を
  合計 4 以内に収めること。
- **config が C++ 版クラス名を指定していると Factory エラーになる。**
  ビルドしていないので Python 版（`R8ContestPyAgentSample01` 等）に置き換える。
- **ray が `google.protobuf.runtime_version` の ImportError で起動しない場合**は
  `googleapis-common-protos==1.63.0` / `google-api-core==2.15.0` を入れる（`train` モードで自動）。
