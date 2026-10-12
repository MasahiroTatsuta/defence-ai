# 初回forward内部の切分け（2026-10-12、事前固定）

変更前コミット14ec28d。237の8診断/全原本と旧233の失敗1件を保持する。
237で初回チーム行動の推論4回合計が約88%、特に1回目forwardが1.858〜1.977秒だった。
内部原因を確認してから短縮する。現時点でAgentの数値計算・重み・ロード形式は変更しない。

- Input226保存版1、新版Dataset保存版1、固定CPU image/Python3.10.12/offline/Private/CPU4を継承。
- 同じseed26101242・L50対BenchMark/H4・赤青4条件。capture_only→phase_timingの8冷process。
- phase_timingだけ、子Module.forwardの包含spanと、最初のroot forwardのcProfileを追加する。
  forward hookは使わず、既存Moduleのforwardへ戻り値をそのまま返すラッパーを付ける。
  cProfileは最初のroot forwardの中で開始/終了し、集計と保存は3秒測定の終了後に行う。
- 実コード・入出力を替えず、事前の推論/重みロード/追加importのwarmupは行わない。
  tracemallocと初回モデル構築/ロード込み3秒/RSS7.5 GiBを維持する。
- 観測/NN入出力/hidden/315state/行動/Python・numpy・torch RNG前後SHAを4対で厳密照合。
  計測中立性は全8完了/全4対一致後に限り確認する。タイムアウト/不一致は保持し成功へ変換しない。
- cProfileはPython/C関数の包含/自己時間・呼出数と呼出元をJSON化。ローカルではJSONのみ解析し、
  モデル・pickle・torch・ASRCAISim1はロードしない。時間の包含と自己時間を二重加算しない。
- 8診断は初回チーム行動で終了。試合完走/性能追加0、採用候補なし。
- 新slug予定238 v1をGET不存在確認後、実装/軽量検査/固定コミット後にPOST一度。
  旧237/233、未開始234〜236は変更せず、GET監視で成功/失敗原本を自動回収する。
- 内部原因が実測で確定した後に、別実行版で単一の短縮変更を事前固定する。
  行動/hidden/RNGの完全一致と冷状態3秒・両陣営CPU対戦の確認後だけ300戦再評価へ進む。
