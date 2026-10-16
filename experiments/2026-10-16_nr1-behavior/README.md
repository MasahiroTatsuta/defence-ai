# NR1の動作診断・Phase2

2026-10-16実装済み、**Kaggle実行0/8戦**。軽量検査17群合格。
結果と未確認事項は[result.md](result.md)。変更前保存コミット870be59。

元NNの標的が全射撃条件を通った場合に限り、同条件を通る航跡からraw RNormが
厳密に小さいものへ変更する。同値は元標的を保持し、代替同士の同値は小さいindex。
ターン・高度・速度・しきい値・射撃間隔・同時弾数・重み・NN出力は保持する。
標的変更後の射撃履歴・前回行動観測・次のNN入力/hiddenは実際の行動に従って変わる。

## 固定8戦

各行を元L50→NR1の隣接fresh processで実行する。性能比較標本には加算しない。

| 相手 | 陣営 | seed | 固定支持イベント | Notebook |
|---|---|---:|---|---|
| BenchMark | Red | 26101214 | RedF1・408秒・target 1→3 | j01・最初の2戦 |
| BenchMark | Blue | 26101210 | BlueF1・201秒・target 2→1 | j02・残り6戦 |
| H4 | Red | 26101502 | 事前固定の新seed | j02 |
| H4 | Blue | 26101502 | 事前固定の新seed | j02 |

[binding.json](binding.json)に枝・具体8カード・候補ソースSHA・支持原本SHA/行番号/行SHA・
全Phase1回収証拠を固定。選択にはスコアを使わない。

## 実行と回収

Notebookは[最初の1対](../../kaggle_nb/notebooks/nr1_behavior_phase2_j01.ipynb)と
[残り3対](../../kaggle_nb/notebooks/nr1_behavior_phase2_j02.ipynb)の4セル×2本。
必要Inputは226 v1、新版Dataset v1、Phase1の252〜259各v1。
j02には、回収合格したj01のOutputも追加する。launch.pyが必要Inputを構成する。
先に既存実行状態とKaggle枠を確認し、固定1並列で実行する。

ローカル確認（stdlibのみ）:

```bash
python3 experiments/2026-10-16_nr1-behavior/verify_local.py
```

起動時は下の順に進める。今回は以下のAPI通信・実行をしていない。
preflightはGETのみで実版/全所有一覧/Input/保存コードを確認し、未使用slugをexecution.jsonへ記録する。
そのexecution.jsonをコミットしてからpushする。pushは事前lockで一度だけ送る。
受理不明・失敗時は原票とlockを残し、再POSTしない。

```bash
python3 experiments/2026-10-16_nr1-behavior/launch.py preflight --job 1
# job01/execution.jsonを確認・コミットした後
python3 experiments/2026-10-16_nr1-behavior/launch.py push --job 1
python3 experiments/2026-10-16_nr1-behavior/launch.py status --job 1
# completeまたはerrorになったら
python3 experiments/2026-10-16_nr1-behavior/launch.py recover --job 1
```

最初の1対の回収・保存コード/CPU/offline/Input版/全SHA検査が合格した場合にだけ、
`python3 experiments/2026-10-16_nr1-behavior/release_job.py 2`でj02を解除する。
生成されたNotebookとjob02_release.jsonをコミットしてから、上記コマンドの`--job 2`へ進む。
解除前のj02は最初のセルで停止する。探索160戦・追試400戦は起動しない。

各Notebook4時間、1試合1800秒、Phase2開始から24時間、出力合計2GiB、空き10GiB予備。
監視・GET回収は24時間以内とし、上限後に未着手カードを自動開始しない。
初回モデル読込み・native/hooks・追加記録費用を含む3秒、RSS7.5GiBを緩めない。
実行中のエラーや不一致を同じseed/別CPUで自動再試行しない。

**実行開始後にbuild_notebooks.pyを再実行しない。** 生成済みNotebook・binding・コードを保持する。
verify_local.pyは解除前・未実行状態の検査も含むため、実行後は原票検査器を使う。

## 検査の範囲

実ZIPのdeployをASTで検査し、元射撃間隔が成立したブロックの時刻書込み直前だけに
標的選択を挿入する。元標的の条件/API/距離計算を再実行しない。
代替の発射可否はマスクを通った航跡だけに1回照会し、既存raw距離を使う。
元ゲートによるepoch初期値の挿入は保持するが、変更元には実発射時刻を書き込まない。

workerは候補ごとの条件・実標的・発射時刻履歴・one-hot・実control指令を照合する。
最初の介入までNN入力/出力/hidden/公開RNG/物理を許容差0で比較し、
主相手ではPhase1支持ケースの同区間も照合する。介入後の自然な分岐は許容する。
無介入の対は全試合一致を要求する。8戦すべて無介入なら動作失敗として停止する。
敵真値は対戦側の別記録だけで、候補フックへ渡さない。

nativeでの実発射・介入前一致・時間/RSS・改善効果は未確認。
ここで合格しても候補採用ではなく、次の探索へ進める動作条件を満たしただけと扱う。
