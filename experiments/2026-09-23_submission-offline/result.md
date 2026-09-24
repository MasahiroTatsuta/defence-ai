# 提出候補ZIP・オフライン検査の準備（2026-09-23）

**2026-09-24最新回収：defence-ai5保存版2のKaggle CPU/Internet Off 8戦を照合完了。エラー0、未提出。**

保存結果の後続診断は [2026-09-24 H4敗戦診断](../2026-09-24_h4-loss-diagnosis/result.md)を参照。
4敗は護衛対象機喪失型。重み/ソース取り違えは検出せず、環境差・乱数・具体的行動原因は未分離。
[提出前確認](../2026-09-24_h4-loss-diagnosis/submission_readiness.md)も整理済み。ZIPは変更していない。

## defence-ai5保存版2：実ZIPのオフライン動作検査完了

run `submission_offline_20260923T152033Z_14d16c`、1,233.439089秒（20分33秒）、8戦エラー0。
原本summaryは`passed_pending_metadata_verification`のまま保持し、回収時のmetadata.enableInternet=False、
CPU・defence-ai4 Inputと全原本照合を経て、analysisを`offline_validation_passed_with_known_dependency_conflicts`とした。
入力bundleはdefence-ai4保存版2。環境復元・指定版import/演算・必須4関数・実ZIPからの8戦を完走。
実行4セルAST、準備manifest・installed_packages・wheel hash・helper/評価基盤/Agent/重みを照合。
CpuCheckpoint代替ディレクトリなし、全試合がSubmissionAgent.CpuPolicyで実行されている。

| 検査項目 | 結果 |
|---|---|
| 試合数・エラー | BenchMark/H4 × 赤青 × 各2、8戦・エラー0 |
| 行動最大 | 2.538640秒（3秒未満、初回ロード含む） |
| 初回を除く行動最大 | 0.169574秒 |
| 最大RSS | 1,006,256,128 bytes、約0.937 GiB（7.5 GiB未満） |
| CPU affinity | 全試合4以下 |
| 提出ZIP | 4,536,157 bytes・12ファイル、64MB未満 |
| Internet | 保存版metadataでOff、両接続プローブも到達不可 |

ZIP SHA256は `a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54`。
Kaggleで使ったZIPとローカルsubmissions/Desktopの候補は全bytes/hash・内部12ファイルが一致する。
既知2件のTensorFlow依存不整合（numpy/typing-extensions）は残る。pip check成功や公式環境の完全再現ではない。

診断成績：BenchMark4戦3勝0敗1分、平均0.684376±0.063843 SE。
H4は4戦全敗、平均0.287055±0.012444 SE。エラー・制限超過はないが、敗戦原因は未分析。
今回は動作検査の少数戦であり、160戦の性能追試と合算せず、性能改善・最終採用の根拠にはしない。
H4は保持し、次の候補は対H4敗戦ログの診断と提出条件の最終整理。公式投稿は未実施。

bytecodeを除く69出力を回収。重複ZIP1個はsubmissions内同一候補を参照し、
68原本＋Notebook/metadata/log4件を保存。重みはGit対象外、署名URL一覧は/tmpのみ。
[照合台帳](recovered/submission_offline_20260923T152033Z_14d16c/recovery.json)と
[独立集計](recovered/submission_offline_20260923T152033Z_14d16c/analysis.json)を保存した。
準備・検査の再実行は不要。この回収では方策・重み・依存・実行コードを変更せず、追加実験も開始していない。
以下の未実行・再実行案内は各保存版の時点の履歴。

## defence-ai5保存版1：検査セル未収録

Kaggleのstatusはcompleteだが、保存されたNotebookは初期コードセル1個のみ。
ASTはnumpy/pandas/os/kagglehubのimportとInput一覧表示で、検査用4セルを含まない。
API出力一覧は0ファイル。summary・対戦結果はなく、8戦検査は開始していない。
実行エラーによる停止ではない。ログ末尾のNotebook変換時SyntaxWarningを原因とは扱わない。

保存版metadataでCPU・Internet Off・Inputはdefence-ai4だけと確認。
ログには準備保存版2のbundle_manifest.json/runtime.tar.gzがあり、Inputの接続はできている。
Notebook・metadata・ログJSON/テキストの4原本を
[回収台帳](recovered/defence_ai5_v1_default_notebook/recovery.json)とともに保存した。
API署名URLキャッシュは/tmpのみ。方策・重み・ZIP・検査セルの変更は不要。

**次の操作**: 既存defence-ai5へ `submission_offline_check.ipynb` をインポート、
または初期セルを `submission_offline_check_cells.md` のコード4セルに全置換。
CPU・Internet Off・現在のdefence-ai4 Inputを維持して新規Save & Run All。
準備版の再実行は不要。検査4セルが入った保存版の8戦結果とmetadataを次回回収する。
SIGNATE投稿は未実施。以下は準備成功・過去のエラーの履歴。

## 保存版2の成功回収（2026-09-24）

run `submission_bundle_20260923T083421Z_d67ac3`、`bundle_ready`、1,104.366829秒（18分24秒）。
保存版metadataでCPU・Internet On・simulator Datasetとdefence-ai3 Outputの接続を確認した。
前回のLightGBM importエラーはAgg固定で解消。指定バージョンの実import、TensorFlow/torchの簡単な演算、
提出必須4関数の検査に通過。GPU非表示、実Matplotlib backendはAgg。
既知のTensorFlow依存metadata不整合2件（numpy/typing-extensions）は残る。pip check成功とは扱わない。
準備処理のため計画対戦0・実対戦0。strict重みロード・推論時間・オフライン復元は8戦側で確認する。

実行Notebookの全コードASTを修正版と照合し、全helper・評価基盤・Agent/重み・bundle内ソースのhashを確認。
出力のZIP2個はローカル候補とSHA256・全12ファイルが一致。提出ZIPのbytesは変更なし。
環境アーカイブは3,337,856,788 bytes（約3.34GB）、SHA256は
`bfa5d8b11ca7356d56e96ed7c1126e3789302bc4f2b638bcb4d40d834835f816`。
分割読込みで回収し、全体hash・gzip CRC・tar全パス/リンク・3つのPythonバイナリhashを照合。
Macでは展開・実行せず、Git対象外の
`checkpoints/2026-09-23_submission-runtime/submission_bundle_20260923T083421Z_d67ac3/runtime.tar.gz` に保存。
Kaggle保存版2 Outputも保持される。署名URL一覧は/tmpだけに置いた。

Python bytecodeを除く全80出力を取得。77原本＋Notebook/metadata/log4件を実験フォルダへ保存。
アーカイブ内部90,693項目を検査し、Python 3.10.12を確認した。
原本・Notebook・metadata・ログは
[回収台帳](recovered/submission_bundle_20260923T083421Z_d67ac3/recovery.json)のhash一覧を参照。
重複ZIP2個はsubmissions内の同一候補、巨大runtimeは上記checkpointsのファイルを参照する。
**次は別の新Notebook（例defence-ai5）、CPU・Internet Off、Inputはdefence-ai4保存版2 Outputだけ**。
`submission_offline_check.ipynb`で8戦を実行し、保存版metadataのInternet Offまで回収照合する。
準備版の再実行は不要。実対戦・最終提出互換性・公式投稿は未確認。
以下の保存版1・作成時の未確認事項は、その時点の履歴。


## 保存版1のエラー回収と修正

defence-ai4保存版1、run `submission_bundle_20260923T075918Z_9380e9`。
CPU・Internet On、simulator Datasetとdefence-ai3 Outputの接続をmetadataで確認。
固定ZIP生成と環境インストールは完了したが、セル3のLightGBM importで停止した。
Kaggleホストの `MPLBACKEND=module://matplotlib_inline.backend_inline` をvenv子プロセスが継承し、
LightGBMが読み込むMatplotlibで `ValueError: Key backend` となった。

指定バージョン照合と既知2件だけの依存不整合検査、TensorFlow/torch/ASRCAISim1/pandas/sklearnのimportまでは通過。
演算・必須4関数の検査には未到達。環境アーカイブなし、対戦0戦であり、オフライン検査は始められない。
ZIPはローカル候補と全bytes一致。全helper・評価基盤・Agent/重み・Notebook ASTも準備版と照合した。

変更前を `370a53c` に保存。準備側bootstrapとオフライン側envに `MPLBACKEND=Agg` を明示し、
環境検査でも実際のbackendがAggであることを確認・記録するよう修正した。
ライブラリのバージョン、方策、重み、提出ZIPのbytesは変更していない。
同じ不正なホスト変数を与えた8セルfixtureで、全venv子プロセスへのAgg指定を確認して通過。
修正版の実Kaggle import・環境保存・オフライン8戦は未確認。

原本49出力（Python bytecode除外）を取得。ZIP1個は同一bytesのsubmissions内候補を参照し、
残り48原本＋Notebook/metadata/log4ファイルを
`recovered/submission_bundle_20260923T075918Z_9380e9/`へ保存。
[照合台帳](recovered/submission_bundle_20260923T075918Z_9380e9/recovery.json)に全hashと停止箇所を記録。
重みはGit対象外。署名付きURL一覧は/tmpのみに保存した。

**再実行**: defence-ai4へ修正版 `submission_runtime_prepare.ipynb` を再インポート、またはコード4セル全置換。
CPU・Internet On・同じInputで新しくSave & Run All。既存の対話セッションでセル2だけを再実行しない。
`bundle_ready`を回収確認してから、別NotebookでInternet Offの検査へ進む。

## 作成時の記録

変更前に固定重み追試と回収記録を `4dca79b` へ保存した。

提出候補は `submissions/learner50_20260923_candidate.zip`。
4,536,157 bytes（64MB未満）、SHA256は
`a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54`。
Desktopにも同じZIPをコピーし、ハッシュ一致を確認した。**未検証・未提出**として提出ログに記録した。

追試で実行済みのAgent 11ファイル（Learner-50含む）を同一bytesで固定し、
既存agent_config.jsonの同一内容をconfig.jsonとして追加した計12ファイル。
必須4関数・関連Python/JSON・重みをZIP直下へ置いた。H4や評価器はZIPに含まない。
ZIP_STORED・固定日時/属性/順序により、Kaggle上で再生成しても同じZIPハッシュになる方式。
元Agent・重み・行動ロジック・モデル構造を変更していない。

## 作成時に用意した実行手順（準備は保存版2で完了）

1. `kaggle_nb/notebooks/submission_runtime_prepare.ipynb`（約43KB）。
   新Notebook（例defence-ai4）、CPU・Internet On。
   simulator Datasetとdefence-ai3保存版2 OutputをInputへ追加。
   固定ZIPの再生成・指定版の環境構築・実importを確認し、環境アーカイブをOutputへ保存する。
2. 1が正常終了した後、`submission_offline_check.ipynb`（約42KB）。
   別の新Notebook（例defence-ai5）、CPU・Internet Off。
   準備版OutputだけをInputにして、環境を復元しZIPからBenchMark/H4×両陣営×2の計8戦。

ともに貼付4セル版も生成済み。手順の正本は [plan.md](plan.md)。
各Notebook全体3時間、1戦10分、実対戦は毎戦保存。準備30〜60分、検査20〜40分は未実測の見込み。
環境アーカイブは数GBになる可能性があり、提出ZIPとは別物。GitHub Secret・pushは不要。
Internet到達失敗だけで成功にせず、回収時の保存版metadata.enableInternet=False照合まで保留する。

## 指定版の依存条件について

追試環境にはTensorFlowがなかったため、今回は2.13.0を加えて全指定版の実importを確認する。
[TensorFlow 2.13.0の配布メタデータ](https://pypi.org/pypi/tensorflow/2.13.0/json)は
typing-extensions<4.6.0・numpy<=1.24.3を要求する。一方、
[torch 2.7.0の配布メタデータ](https://pypi.org/pypi/torch/2.7.0/json)はtyping-extensions>=4.10.0を要求する。
指定バージョンのまま通常の依存解決を完全に満たすことはできない。

numpy 1.26.4は追試から維持、typing-extensions 4.15.0/protobuf 4.25.8を固定。
TensorFlowを先に入れた後に実測済みCPU構成へ揃え、この2件のpip check不整合だけを明示的に記録する。
その他の依存不整合や実import/演算の失敗は停止。`pip check`が正常終了したとは記録しない。
この併存環境のimport・演算は保存版2で確認済み。主催評価イメージそのものとの一致・公式評価の完走保証ではない。
Agent自身はTensorFlowを直接importしない。追加に伴う実行時の影響も8戦で確認する。

## ローカルで確認した範囲

- 回収元34ソースと重みのhash、候補ZIPの全12ファイル、再生成bytes一致、Desktopコピー一致。
- 入力リンク/循環探索、入力欠落、重み欠落/破損、ZIP破損・余分なパスの拒否。
- 実tarの保存/復元・内部シンボリックリンク、アーカイブhash/OS指紋不一致、展開先逸脱の拒否。
- 指定した依存不整合だけを許容する判定、外部接続可能時の拒否。
- 準備4セルと検査4セルの連結。pip処理・実import・実対戦は模擬処理へ置換。
- 回収済み8戦を使うfixture、3秒/7.5 GiB/10分引数、途中エラー時の1戦保持、時間予算不足での停止。
- 検査Notebookからpip installや学習を呼ばないこと、Notebook/貼付コードの一致・構文・1MB未満。

模擬実行は新たな8戦の性能・提出互換性の測定ではない。ローカルでtorch/Ray/シミュレータは起動していない。

```bash
.venv/bin/python experiments/2026-09-23_submission-offline/build_notebooks.py
PYTHONPATH=/tmp/defence_cpu_duration_testdeps_20260922 .venv/bin/python experiments/2026-09-23_submission-offline/verify_local.py
```

既存の/tmpの検証用psutilを再利用。ローカルvenvの依存は変更していない。
