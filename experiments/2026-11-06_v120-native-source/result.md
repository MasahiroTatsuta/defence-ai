# v1.2.0 完全seed監査・Source固定・native接続

2026-11-06 JST。実行範囲はprivate Source公開・全回収とnative12だけ。先頭R0赤の通常／計測2戦を全回収し、厳密replayを独立検査してから残10戦へ進める。資源30・性能探索240・独立追試540は今回の起動器では拒否する。Agent・重み・旧Input・共有distは変更しない。

## seed監査

112,180通常ファイル、ZIP内9,962項目、JSON gzip13件を対象に、記録された設定seedを監査。埋込みgzip/Base64 payload71種類と、Pythonの辞書内rangeを含む2,308種類のソースを補足照合した。候補84seedの既知重複0。旧予約票を変更せず`seed_binding.json`へ実予約した。型説明`"seed": int`の2資料は数値がないため、SHA付き解決票へ記録。初回のparse失敗原本・テストで検出したrange走査の修正前原票も保持する。

これは記録された設定値の非重複であり、未記録のC++内部RNGや歴史上の全乱数列の非重複の証明ではない。同じseedを方式・陣営・相手・計測モードで共用するのは事前固定の対応比較である。

## Sourceと中立性

Source ZIPと全member、配布9wheel、提出3重み、B26、Input226/270/295/504 v1、固定imageをSHAで束縛。Sourceをprivate Inputとして再利用し、各Notebookはhelperを`/tmp`へ展開する。Source公開・実行版4セル・全API・全出力の回収後だけnativeへ進む。Python3.10 ASTとstdlib接続・改変拒否13検査が合格。これはnative実測の代用ではない。

公式Fightにforced sensorやAgentへの外部情報注入を加えず、許可された実観測と両チームの呼出順、初期全RNG、各行動・NN・hidden・RNGを圧縮保存する。別processで同じ保存観測から通常／計測を両方再生し、原票に対する完全一致を要求する。lazyモデル初回、warmモデルreset、StaticMaskScope復元、環境側RNG進行の境界も検査する。v1.2.0のUUID順序変動があるため、別実行同士の最終勝敗・全観測の一致を中立性の根拠にしない。

## 予算・監視

旧原票と全将来段階の予約を残し、設計の17,152,643,825bytes/16GiBへ再配分を発効。GPU追加0。Source原本のローカル2コピーはSource16MiB内の128KiBへ拘束。失敗・受付不明・重複版の全回収は共有128MiBへ予約する。nativeは1件8MiB、全API/host固定費1MiB/jobを回収後にも検査。metadata8MiBと空き12GiBも保持する。

全体192hは最初の実行準備時刻から開始し、再起動で戻さない。厳密replay専用600秒×caseを追加し、native正常上界を5hから6h20mへ再計算。未配分4hから80分を拘束し、残160分。native hard12h・公式対戦1800秒・行動3秒・7.5GiB・CPU4・offlineは維持する。

監視は30秒のAPI/SSE/300秒無進捗検出・予算付き同条件再POST・旧版全回収をスクリプトへ任せる。モデルの定期起床なし。完了・新エラーだけ通知。旧494/495の受付不明監視は別系統で保持し、新版のCPU予約2件を占有させる。

## 状態の正本

`source_manifest.json`/`release.json`が固定内容、`supervisor_state.json`が実行状態、`runs/*/job01/recovered/inventory.json`が全原票。native12完了の認定は`completion.json`の`all_native12_recovered_verified`を条件とする。初回実行前にはnative成功を主張しない。
