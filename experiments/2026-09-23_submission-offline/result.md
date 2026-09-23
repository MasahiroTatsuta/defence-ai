# 提出候補ZIP・オフライン検査の準備（2026-09-23）

**ZIP生成とローカル検証まで完了。実Kaggle準備・オフライン対戦・SIGNATE投稿は未実施。**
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

## 次に実行するもの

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
この併存環境は実Kaggleで未確認。主催評価イメージそのものとの一致・公式評価の完走保証ではない。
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
