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


## 2026-11-06 JST 完了結果

最終private Sourceは **defence-ai531 v1**、ZIP SHA `2b3278da759ffcf47918ff19b2ced589b446e33d5fa7789408df89c457cd69f2`。初回532のR0赤通常／計測2戦を全回収・独立検査後、533の残6戦・534の残4戦を実行した。最終SourceでR0/Ctrain/Pmix×赤青×通常／計測の**12完走/error0、厳密replay24回合格**。初期物理・ペア内CPU条件、実入力からのNN/hidden/行動/全RNGの厳密照合、cold制限を検査した。

公式行動最大 **0.917539秒**、生成＋初回 **0.940603秒**、最大RSS **939,548,672bytes（0.8751GiB）**。最大1件の全保存量3,069,732bytes/8MiB、全API・host固定費最大281,949bytes/1MiBを確認。全10保存版の**398原票・77,671,389bytes**をSHAと完全inventoryで再監査した。過去Sourceで成功した6診断を最終12件へ重複加算しない。

526はreplay保存処理がhost用psutilへ不要依存し失敗。stdlib保存へ直し527/528で初回対を合格した。その後530は長いPmix試合の原票が7MiB stream枠へ到達して失敗。設計どおりNNは厳密SHA、観測は機体別の可逆zlib辞書で全値を保持する形式へ変更した。保存済み3原票の全入力を復元して一致を確認し、例として7,350,433→2,625,974bytesへ縮小した。helper変更後はSourceを別ID531へ固定し、先頭対を含め全12件を再実行した。旧Source・失敗2版・POST lock・全原本を残し、依存版・seed・重み・行動制限・容量枠は緩めていない。接続/改変拒否/可逆圧縮のstdlib検査は**15件合格**。

Source原本コピーの配分は、既存Source16MiB内で256KiBへ更新（全4 ZIPで144,225bytes）。共有失敗/再試行枠は34,905,516bytes/128MiB、全将来予約17,152,643,825bytes/16GiBを維持した。新GPU・学習・競技投稿・性能標本への加算は0。今回の監視/SSE/response/caffeinateは終了し、旧494/495の受付不明監視PID22016だけを維持する。

完了の正本は`completion.json`、独立再監査は`final_independent_verification.json`。これは新版での計測接続・実行互換性の診断であり、強さの採否ではない。次は資源30の実行器・初回3方式ブロック・全回収ゲートを接続し、最大実測×1.5で全工程の時間/容量を再予測する。探索240・追試540の入口は閉じたままとする。既存ready提出ZIPは変更していない。
