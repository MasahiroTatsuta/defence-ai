# CPU12/C0参照方式とBM資源診断

ユーザー指示により12戦処理とC0参照方式を実装。診断はseed26110102、H4赤/C0青/BenchMark赤/BenchMark青の4組×C0/R0/R1、計12戦に事前固定。性能1770カードとは別の診断で、性能標本加算0。実行中/完了状態はwatch_state.json、保存版SSEはlive/state.json、全回収票はjob01/recovery_report.json。

元の性能1770カードは1件も変えず、初回3者API回収ゲートと段階依存を保持した最大12戦/152jobへ実配置。実行器は12戦/4組を処理できるが、今回の起動入口は診断job1だけ。性能jobの実行口・出力割当は閉じたまま（execution_connected=false/output_lease=null）。

C0はInput295 v1のZIPをinventory/completion/SHA/CRC/13memberで検査し、/tmpのFinalL50へ展開。新しいOutput ZIPは作らずc0_reference.jsonへ参照証拠を残す。既回収C0 ZIP原本は保持し、独立回収監査で同じ保存原本へ再照合する。Agent/重み/40既存helper/計測境界は不変、run_cpuの上限/入口/全Output lease計数だけ更新、参照helper1本追加。

Private/CPU/offline/固定image/Input226・270・294・295各v1、3秒/7.5GiB/CPU4/warmupなし、各試合外側1800秒・Notebook8h・12戦比較21900秒・出力128MiB。全件分の時間をnative起動前に予約する。既原票・ZIP・将来ZIP/再試行予約込みの5GiB枠をpreflightでも確認する。

軽量8件合格（固定12診断/元1770完全保持/152job/性能拒否/実C0参照展開13SHA/欠損・改変拒否/実4セル/helper/4組receipt/ローカルnative拒否）。ローカルML/モデル/Ray起動0。acceptance.jsonでnative完了条件と資源予算のx1.25判定/x1.5診断を実測前に固定。性能採否2SE/seed/件数/候補の規則は変更しない。全12回収後も性能比較へ自動進行しない。

起動後30秒GET/SSE/300秒無応答検出/caffeinateで同セッション中に全回収まで継続。無応答は原本/lockを保全して同条件の新規保存版へ再アップロードし、既存監視/全回収も維持する。
