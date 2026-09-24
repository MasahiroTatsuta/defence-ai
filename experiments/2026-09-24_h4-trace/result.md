# 護衛と回避の時系列診断を準備（2026-09-24）

ユーザーの「戦闘機の犠牲をもう少し許容する方がよいかもしれない」という仮説を診断対象に追加した。
護衛対象機喪失時に戦闘機が残ることは確認済みだが、残存数だけで自己保存過剰とは断定しない。
犠牲数の増加ではなく、護衛対象機の生存・平均スコアが改善するかを後の比較で判断する。

変更前のオフライン検査・敗戦解析を`782093f`へコミットして保存した。
方策・重み・報酬・依存・提出ZIPは変更せず、評価側の読取りログと乱数固定だけを別Notebookに追加。
[Notebook](../../kaggle_nb/notebooks/h4_guard_diagnostics.ipynb) /
[貼付4セル](../../kaggle_nb/notebooks/h4_guard_diagnostics_cells.md)を生成済み。
**実Kaggleは未実行**。今回のローカル検証は実推論・シミュレータ互換性の保証ではない。

## 実行設定

既存defence-ai5へインポートまたはコード4セル全置換。CPU・Internet Off。
Inputはmasahirotatsuta/defence-ai4保存版2 Outputだけ。新規Save & Run All。
準備環境は実行済みオフラインNotebookの先頭3セルを再利用し、固定ZIPを展開する。
全体3時間・1戦10分・行動3秒・RSS7.5 GiB・CPU affinity最大4を維持。
計画はseed24092401/24092402 × 赤青 × 同条件2回の計8戦。時間は20〜40分＋復元を見込むが診断付き実測は未確認。
最初の1戦で実APIの疎通を確認し、次の同条件1戦で再現性を検査。不一致・欠損・エラーなら追加seedへ進まない。

## 観測する内容

全戦闘機/護衛対象機の位置・速度・生死・残弾、MWS警報、発射済みミサイルの位置・目標・誘導状態、
方策が返した行動、Agentのdecision（旋回/高度/速度・発射対象）を毎環境stepで保存。
MWSが取得できない機体はnullとして記録し、「警報0件」と混同しない。
初期Manager/Factory設定・対戦設定・Python/NumPy/torch乱数状態も保存する。
シミュレータ真値は診断用に外側から読むだけで、Agentの観測や選択行動には加えない。

学習Agent設定の`use_override_evasion=true`では、MWS警報時に通常の旋回テーブルを回避テーブルへ切り替える。
「警報時に護衛から離れる」「接敵・迎撃が遅い」「脅威と標的選択が不一致」を区別するための材料を集める。
この設定を今回無効化したり、撃墜ペナルティや方策を変更したりはしていない。
今回の8戦は両陣営の挙動と再現性の診断で、性能採否に使わない。

## 実装と判定

- `trace_validate.py`：子プロセスで乱数・CPU数を固定し、既存Fightのinit/環境reset/stepを包む。
  行動計測は従来と同じチーム単位。ログは環境step後に取得し、記録時間は別に保存。
- `trace_io.py`：gzip JSONLへ逐次保存。1戦128MiB（圧縮前）で打切り。
  非有限値や不正な初期機数は停止。UUIDは把握したtrack IDだけを名前に変換し、数値は丸めない。
- `compare_trace.py`：同条件2回の全trace・初期状態・Manager/Factory・乱数開始状態・結果を照合。
  実時間とRSSは比較から除外。未対応の非決定要因は`reproducibility_failed`で保留する。
- `run_diagnostics.py`：各戦直後に結果・hashを確認しsummaryを保存。
  成功は`trace_complete_pending_recovery`、回収metadataと原本照合は別途必要。
- `build_notebook.py`：4セル版と貼付版、seed・helper hash・元3セルhashのmanifestを生成。

## ローカル検証

` .venv/bin/python experiments/2026-09-24_h4-trace/verify_local.py `が通過。

- gzipへ実際に書き出し、展開した全行とhashを照合。異なるUUIDを持つ同じ状態の一致を確認。
- 記録によるPython乱数状態・入力行動の不変、nil target扱い、ログ上限・NaN・2回目reset拒否。
- wrapper本体を偽のASRCAISim1/torch/NumPyで実行し、seed/CPU数・reset/stepの戻り値・行動の非改変を確認。
- 実回収bundleのソース・ZIPを使った先頭3セル＋8戦セルの連結fixture。
  実対戦部分は既存対戦結果の複製で、新たな8戦ではない。
- 全8条件、固定seed・3秒/7.5 GiB/10分指定、trace不一致時2戦で停止、途中失敗時1戦保持、期限不足時0戦を確認。
- Notebook/貼付4セルの一致、構文、1MB未満、固定ZIPとDesktop hash維持。

本物のtorch/ASRCAISim1/Rayはローカルで起動していない。実シミュレータの読取りAPI・ログの実量・
同条件の数値一致・性能影響はKaggleで確認する。取得が失敗した場合はtrace/metrics/ログを回収して修正する。
