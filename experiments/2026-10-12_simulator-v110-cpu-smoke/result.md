# 配布版1.1.0のKaggle CPU疎通（2026-10-12）

**回収完了（2026-10-12）**: 保存版1 complete、7/7検査合格・対戦エラー0。
初回モデルロード込み最大2.545秒/RSS0.954 GiB。監視両PID終了・実行中/回収待ち0、Mac常時稼働不要。
[回収結果・独立照合・残検査](../2026-10-12_simulator-v110-smoke-recovery/result.md)。以下は開始時の履歴。

前回実装 `ae3b2ec` の7診断戦を開始した。2026-10-12 02:41 JSTに保存版1を受理、
02:41:43 JSTの認証GETでrunningと保存設定を照合。実検証済み0/7で、完走・モデル互換性はまだ未確認。
新Private Dataset `masahirotatsuta/asrc-simulator-v110-20261012` と
新Private Notebook `masahirotatsuta/defence-ai226` を使う。既存Dataset/Notebookを上書きしない。

実行先：[defence-ai226](https://www.kaggle.com/code/masahirotatsuta/defence-ai226)、
保存版1・kernel ID `138205902`。
新Input：[asrc-simulator-v110-20261012](https://www.kaggle.com/datasets/masahirotatsuta/asrc-simulator-v110-20261012)、
Private・保存版1・ready。保存版GETによる11ファイルの全SHA照合成功。
[Input照合記録](dataset/roundtrip.json)、[開始受理](launch/accepted.json)、[保存設定](launch/latest-metadata.json)。
実送信はblob開始POST1・Dataset作成POST1・Notebook開始POST1、storage PUT1。
送信再試行0。Dataset readinessがJSON文字列だったため受取処理をd499708で修正、
zip生成直後の一時404はGETだけ再確認して解消。これらは対戦エラーではない。

監視54532・caffeinate54533の生存を確認した。監視はGETだけで、全原本回収と独立検査まで自動継続する。
状態は [watch-state.json](watch-state.json)、履歴は [watch.log](watch.log)。
回収までMacの電源/通信を保ち、蓋を開けた状態を維持する。追加Save/再開始は不要。
現在のGETやrunning表示だけで、Inputの実マウント・nativeロード・最初の1戦成功とは扱わない。

開始前の認証GETで自己所有Notebook179件・最大番号225、新Dataset不存在、旧Inputの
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

上記create/launchは実行済み。lock付きで再送しない。状態は `remote.py --status` でGET確認する。
ローカルでASRC/torch/Rayをロードしない。Kaggleの保存版を回収するまで実動作を合格と扱わない。
初回登録のAPI仕様は[Kaggle公式Swagger](https://github.com/Kaggle/kaggle-cli/blob/1.5.16/KaggleSwagger.yaml)と
[公式CLI実装](https://github.com/Kaggle/kaggle-cli/blob/main/src/kaggle/api/kaggle_api_extended.py)を確認した。
資格情報・upload token・署名URLはソース/記録/コミットへ保存しない。
