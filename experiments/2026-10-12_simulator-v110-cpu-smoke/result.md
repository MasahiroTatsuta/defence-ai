# 配布版1.1.0のKaggle CPU疎通（2026-10-12）

前回実装 `ae3b2ec` の7診断戦を実行・回収する作業。現時点は開始前。
新Private Dataset `masahirotatsuta/asrc-simulator-v110-20261012` と
新Private Notebook `masahirotatsuta/defence-ai226` を使う。既存Dataset/Notebookを上書きしない。

認証GETで自己所有Notebook179件・最大番号225、新Dataset不存在、旧Inputの
defence-ai4保存版2 completeと固定imageを確認した。
元Notebook/カード/wheel/Agent/L50/ZIPは[移行計画](../2026-10-12_simulator-v1.1.0-migration/result.md)のまま。
Private新Inputの11ファイルは登録後に版1をGETダウンロードして全SHAを検査する。

送信は段階ごとに一度だけで、通信中断時はlockを保持してGETで確認する。
開始後に保存4セル・image・CPU/Internet Off/Private・Input参照・版を照合する。
Notebook内でBenchMark同士1戦の原票合格後だけ残り6戦へ進み、初回ロード込み3秒/
RSS7.5GiB/CPU4、Python3.10の対戦と検査、エラー0を確認する。

監視はGETだけで、成功・失敗とも原本を回収する。回収後は全ファイルSHA、原スコア、
時間/RSS、保存版設定、各rawcheck、固定Agent/ZIPを独立照合する。
新runtime.tar.gzもMacで実行せず、圧縮ファイル内の新wheel由来Python/native/configの全bytesを検査する。
7戦は診断専用、性能加算0・自動採用なし・no_candidate_selectedを保持する。

```bash
.venv/bin/python experiments/2026-10-12_simulator-v110-cpu-smoke/remote.py --create-dataset
.venv/bin/python experiments/2026-10-12_simulator-v110-cpu-smoke/remote.py --verify-dataset
.venv/bin/python experiments/2026-10-12_simulator-v110-cpu-smoke/remote.py --launch
.venv/bin/python experiments/2026-10-12_simulator-v110-cpu-smoke/watch.py
```

上記create/launchはlock付きで再送しない。状態は `remote.py --status` でGET確認する。
ローカルでASRC/torch/Rayをロードしない。Kaggleの保存版を回収するまで実動作を合格と扱わない。
初回登録のAPI仕様は[Kaggle公式Swagger](https://github.com/Kaggle/kaggle-cli/blob/1.5.16/KaggleSwagger.yaml)と
[公式CLI実装](https://github.com/Kaggle/kaggle-cli/blob/main/src/kaggle/api/kaggle_api_extended.py)を確認した。
資格情報・upload token・署名URLはソース/記録/コミットへ保存しない。
