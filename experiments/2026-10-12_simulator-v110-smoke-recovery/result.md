# 配布版1.1.0のCPU7戦を回収・確認（2026-10-12）

[defence-ai226](https://www.kaggle.com/code/masahirotatsuta/defence-ai226) 保存版1
（kernel ID 138205902）はcomplete。7戦すべて完走、対戦エラー0、原票検査7/7合格。
BenchMark同士1戦、H4対BenchMark赤青2戦、固定Learner-50対BenchMark/H4の赤青4戦を確認した。
Notebook実処理は2,329.200秒（38分49秒）、自動回収・独立検査は03:33:34 JSTに正常終了。
今回の認証GETでも同じ保存版のcomplete、123成果物一覧・保存コード・ログと設定を照合した。

初回モデル読込みを含む行動時間は最大 **2.544887420秒**（制限3秒）、
全試合の最大RSSは **0.953709 GiB**（制限7.5 GiB）。
対戦・Kaggle側原票検査はPython 3.10.12、固定executable、CPU affinity 4、GPU/TPU Off、Internet Off。
L50の4試合はモデルの事前warmupなしで成功し、初回行動が各試合の最大時間だった。
固定提出ZIP由来の実Agent全12ファイル（重みを含む）をSHA照合した。
新wheel 9個のnative/Python/config由来17,019ファイルは自動回収時に圧縮runtime内を独立SHA照合済み。
今回も全129原本・3,352,611,069 bytesを再SHA照合し、自動検査と同じ原本であることを確認した。
新版FREE_VECTORと315個の有限重みテンソルのCPUロードを実環境の出力で確認した。

| 方策 | 相手 | 陣営 | 自方策スコア | 勝敗 |
|---|---|---|---:|---|
| BenchMark | BenchMark | 赤 | 0.260000 | 敗 |
| H4 | BenchMark | 赤 | 0.254806 | 敗 |
| H4 | BenchMark | 青 | 0.200000 | 敗 |
| Learner-50 | BenchMark | 赤 | 0.500000 | 分 |
| Learner-50 | BenchMark | 青 | 0.710194 | 勝 |
| Learner-50 | H4 | 赤 | 0.180095 | 敗 |
| Learner-50 | H4 | 青 | 0.689333 | 勝 |

原票のHitイベント数・発射弾数・経過時間から公式得点をDecimal50桁でも再計算し一致。
TIMEUPの引き分け1戦は両軍0.5。旧hit_rate/time_bonus直下項目はなく、新diagnosticsの形式を確認した。
詳細は[matches.csv](matches.csv)、[今回の検査記録](verification.json)、
[自動回収の独立検査](../2026-10-12_simulator-v110-cpu-smoke/recovery_report.json)、
[原本のSHA一覧](../2026-10-12_simulator-v110-cpu-smoke/recovered/inventory.json)を参照する。
runtime SHAは `a56c1fa629c5caccff26c956f17acf2777191b8ed67eb6fdda56915f3f0f5205`。
3.34GBのruntime等バイナリはローカル保持・Git対象外、検査原票とmanifestをGit保存する。

Kaggle metadataのlastRunTimeはGET間で値が変わり、実開始日とも一致しないため、実行日時の根拠に用いない。
保存版番号・image・Input・CPU/offline/Privateを含むその他の全metadataは一致した。
実行日時は開始受理記録・Notebookログ・監視UTC時刻で確認した。
TensorFlowのnumpy/typing-extensionsの既知metadata競合2件は旧bundleから継承し、今回も記録されている。
実importと今回の対戦成功を確認した範囲であり、最終投稿サーバーの全条件確認は別に残る。

7戦は疎通診断で、性能標本への追加0・採用変更なし・no_candidate_selectedを維持。
L50の2勝1敗1分だけでH4より強いとは判定しない。旧版の多数戦・アンカーとも合算しない。
次は新版でH4/L50対BenchMark等の両陣営多数戦を設計し、平均・SE・エラー数で基準を作り直す。
今回の新規対戦・学習・外部POSTは0。監視54532/caffeinate54533は終了、実行中/回収待ち0。
追加Save・再開始は不要、Macを常時起動しておく必要はない。

再照合コマンド（標準ライブラリのみ、native/torch/Rayはロードしない）：

```bash
.venv/bin/python experiments/2026-10-12_simulator-v110-smoke-recovery/audit.py
```
