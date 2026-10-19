# R0/R1 Kaggle疎通・実GPU検証・全回収

2026-10-19、実装6d6b2c56・実行固定e1f6d8fd。defence-ai287 v1/kernelはjob01/response.jsonを正本とする。起動受理後、実4セル・Private/T4/Internet/image/Input270 v1＋新版Dataset v1をGET照合した。

**287 v1は固定batch検査のモデル再構築で失敗し、全278原票34,218,652bytesを回収・SHA再照合済み。R0の4戦/32更新は完了、R1未開始、検証済み8戦への加算0。**

停止原因はモデル構築後に出力層が追加されたmodel.model_configを再利用したこと。検査器を元C0のSHA固定model_config.jsonから再構築するよう別retry1で修正する。失敗原本・batch・POST lockを保持する。監視8331/SSE8332/caffeinate8334は終了。以下は起動時の履歴。

起動時は監視中。状態APIのrunningと区別して、SSEの `R0/R1 GPU疎通の実処理開始`（OUT elapsed 11.928755547）と `開始: setup.log` を確認した。終了・全出力回収・独立監査前であり、GPU疎通/勾配一致の合格は未宣言。本学習/性能比較/投稿へは進まない。

固定seed26111000〜03、各4完走/32更新以上、内部arm=B・固定H4/C0、R0→R1、単一T4 UUID、指定torch/Ray/wheelとC0を保持。97ファイルのruntimeを固定し、C0重みだけGPU270 InputからSHA一致で復元する。モジュール参照先と所有Ray子孫のwatchdogを追加。ローカル接続10件合格、独立集計器の合成契約検査2件合格（新規native証拠ではない）。

監視・再開先：watch_state.json、live/state.json、job01/actual_start_evidence.json。状態監視PID/SSE PIDはwatch_state.json、スリープ抑止はhold_awake.json。30秒GETと保存版SSEを併用し、Codexが同セッションで追跡する。失敗時も原本/POST lockを保持し、全回収後に原因調査と同条件修正・再実行を行う。
