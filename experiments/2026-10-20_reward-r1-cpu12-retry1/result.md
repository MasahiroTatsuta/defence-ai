**2026-10-21 JST確定**: 301 v1で12戦/BM6戦・エラー0、285原本29,151,521bytesを全回収・監査合格。監視全終了、性能1770は未起動。資源中心＋1.25倍は範囲内、1.5倍は容量超過。[確定結果](../2026-10-20_reward-r1-cpu12-review/result.md)。以下は実行前の記録。

# CPU12資源診断のSubmissionAgent復元修正版

300 v1はC0参照化で環境検査が必要とするSubmissionAgent展開を省き、ModuleNotFoundErrorで対戦開始前に停止。旧61原本1,770,793bytes/POST lock/失敗はcpu12へ保存・全SHA/保存実コード/metadata/helperを検査。C0参照は成功、対戦開始/成功加算0、旧監視は全終了。

新retry1はNotebookの/tmpへの元SubmissionAgent展開1行を復元する。C0は引き続きInput295参照で、Output ZIPを再生成しない。Agent/重み/seed26110102/12診断/H4赤・C0青・BM赤青/42runtime helper/cold3秒・7.5GiB/CPU4/warmupなし/各1800秒/8h/128MiB/資源判定基準は不変。旧300原本も5GiB事前計数へ加える。

実際の旧/新Notebook準備文を実行する回帰を追加し、旧版でSubmissionAgentのみ欠損、修正版でcheck_runtimeの3依存先とC0の13SHAが揃うことを確認。9件合格、ローカルML/Ray起動0。原本/凍結ソースは変更しない。

性能1770カードは最大12戦/152jobへ実配置済みだが未解放。今回も診断12戦だけ起動し、30秒GET/SSE/300秒無応答検出/caffeinateとCodexで全回収・監査まで継続する。
