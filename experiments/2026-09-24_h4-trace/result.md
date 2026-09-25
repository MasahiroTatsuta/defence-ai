# 護衛と回避の時系列診断：保存版3の回収と修正（2026-09-25）

**2026-09-25追記**: 修正版は保存版4で8戦完走・エラー0、同条件4組が完全一致し、回収照合も完了。
最新結果・時系列診断は[result_v4.md](result_v4.md)。再実行は不要。以下は保存版3回収時点の履歴。

## 保存版3の停止原因と修正

`defence-ai5`保存版3、`h4_trace_20260924T074141Z_9a0a3a`をfetch_kernel.pyで回収した。
CPU・Internet Offのmetadata、Notebook AST、全ソース/重み/ZIP/helper、準備環境との一致を照合。
変更前の診断一式は`5037a61`へ保存済み。

最初の同条件2戦（seed24092401・Red）は両方正常完走。各429step・430フレーム、両方勝利・スコア0.732。
全体11分59秒、対戦エラー0、行動最大2.882519秒、最大RSS約0.920 GiB。
3秒制限内だが余裕は約0.117秒で、全8戦の確認は残る。
停止理由は再現性比較の`trace_sha256`と`initial_state_sha256`の不一致だった。

全フレームを展開し原本hashも照合したところ、9,088箇所の差は全て座標系参照`crs.m/e`のUUIDだった。
位置・速度・MWS・行動・標的・対戦結果は完全一致、開始乱数とManager/Factory設定も一致した。
シミュレータの座標系参照はプロセスごとに異なるUUIDを持ち、旧ログがそれを比較していた。
`trace_io.py`でCRSのmanager/entity IDを初出順ラベルへ変換するよう修正した。
辞書はソートして走査し、同じ参照の共有・異なる参照の区別・途中の参照変更を保持する。
未知UUID一般や数値を削除せず、浮動小数値も丸めない。対応表を`coordinate_ids.json`へ追加保存する。

回収した全430フレームは修正後の規則で完全一致した。
参照の共有/変更、数値、行動、MWS、標的を変えた負例が不一致になる回帰テストも追加した。
**原本の`reproducibility_failed`は維持。計画8戦のうち2戦のみ完了で、修正版Kaggle実行は未確認。**
この2勝は同一条件の反復であり、独立2標本として性能判断に使わない。
戦闘機の危険許容と護衛の関係は残りの診断待ち。

[回収・独立解析](recovered/h4_trace_20260924T074141Z_9a0a3a/analysis.json) /
[原本照合台帳](recovered/h4_trace_20260924T074141Z_9a0a3a/recovery.json)。
修正版Notebookを既存defence-ai5へ再インポート、または4セル全置換し、新規Save & Run Allで8戦を実行する。
CPU・Internet Off、Inputはdefence-ai4保存版2 Outputのまま。環境準備の再実行は不要。

## 診断の目的と当初準備

ユーザーの「戦闘機の犠牲をもう少し許容する方がよいかもしれない」という仮説を診断対象に追加した。
護衛対象機喪失時に戦闘機が残ることは確認済みだが、残存数だけで自己保存過剰とは断定しない。
犠牲数の増加ではなく、護衛対象機の生存・平均スコアが改善するかを後の比較で判断する。

変更前のオフライン検査・敗戦解析を`782093f`へコミットして保存した。
方策・重み・報酬・依存・提出ZIPは変更せず、評価側の読取りログと乱数固定だけを別Notebookに追加。
[Notebook](../../kaggle_nb/notebooks/h4_guard_diagnostics.ipynb) /
[貼付4セル](../../kaggle_nb/notebooks/h4_guard_diagnostics_cells.md)を生成済み。
当初準備時点では実Kaggle未実行。保存版3では上記2戦を実測し、修正版全8戦は未確認。

## 実行設定

既存defence-ai5へインポートまたはコード4セル全置換。CPU・Internet Off。
Inputはmasahirotatsuta/defence-ai4保存版2 Outputだけ。新規Save & Run All。
準備環境は実行済みオフラインNotebookの先頭3セルを再利用し、固定ZIPを展開する。
全体3時間・1戦10分・行動3秒・RSS7.5 GiB・CPU affinity最大4を維持。
計画はseed24092401/24092402 × 赤青 × 同条件2回の計8戦。全8戦は20〜40分＋復元を見込む。旧版2戦は復元込み11分59秒。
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
  非有限値や不正な初期機数は停止。把握したtrack IDを名前へ、CRS参照UUIDを関係を保ったラベルへ変換。数値は丸めない。
- `compare_trace.py`：同条件2回の全trace・初期状態・Manager/Factory・乱数開始状態・結果を照合。
  実時間とRSSは比較から除外。未対応の非決定要因は`reproducibility_failed`で保留する。
- `run_diagnostics.py`：各戦直後に結果・hashを確認しsummaryを保存。
  成功は`trace_complete_pending_recovery`、回収metadataと原本照合は別途必要。
- `build_notebook.py`：4セル版と貼付版、seed・helper hash・元3セルhashのmanifestを生成。

## ローカル検証

` .venv/bin/python experiments/2026-09-24_h4-trace/verify_local.py `が通過。

- 保存版3の原本430フレーム/9,088参照差の再解析、参照関係・物理値・行動変更の不一致検出。
- gzipへ実際に書き出し、展開した全行とhashを照合。異なるUUIDを持つ同じ状態の一致を確認。
- 記録によるPython乱数状態・入力行動の不変、nil target扱い、ログ上限・NaN・2回目reset拒否。
- wrapper本体を偽のASRCAISim1/torch/NumPyで実行し、seed/CPU数・reset/stepの戻り値・行動の非改変を確認。
- 実回収bundleのソース・ZIPを使った先頭3セル＋8戦セルの連結fixture。
  実対戦部分は既存対戦結果の複製で、新たな8戦ではない。
- 全8条件、固定seed・3秒/7.5 GiB/10分指定、trace不一致時2戦で停止、途中失敗時1戦保持、期限不足時0戦を確認。
- Notebook/貼付4セルの一致、構文、1MB未満、固定ZIPとDesktop hash維持。

本物のtorch/ASRCAISim1/Rayはローカルで起動していない。保存版3で読取りAPIは2戦完走し、
圧縮前ログは各4,947,550 bytes、記録時間は45.09秒/39.32秒だった。
修正版の実環境完走・全8戦の再現性・他seed/陣営の挙動は次回Kaggleで確認する。
