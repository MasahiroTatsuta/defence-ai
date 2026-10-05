# 次の作業：元hidden再現失敗の切り分け

今回の回収は完了したが、3条件/12再推論は未完了。成功6捕捉と最初4推論は有効な診断として保持し、残り8推論は検証未完了（失敗1・未実行7）。全完了や性能改善とは扱わない。実行中/待機0、今回は新規POSTを行っていない。

次は、失敗時にも元snapshot/実NN引数・推論前hidden/RNG・action/logits/hidden/RNG advance・CPU/ライブラリ/重みidentityをassertより前に保存する読取り診断を用意する。変更前コミットを保存し、元NN計算・Agent/重み/ZIP・image・Input・制限を保持し、厳密一致条件は緩めない。

保存済みの成功状態と失敗状態をKaggleの同じCPUへ載せ、同入力反復と読取り監視の有無を比較する。Intel/AMD差を原因と決めつけず、実際のCPU/vendor/capability/thread/configと全入力・hidden・開始乱数、成分差を記録する。異なるCPUの影響を判断するには対応する実測が必要。成功結果だけを選んで原因としない。

原因と元再現を確認した後、正常完了した捕捉Notebook 118/120/121のOutputをInputにし、残り2条件/8推論のみを新規slugで段階再実行する。既に原票再現に合格した6対戦を繰り返す必要はない。errorの122 OutputをInputへ追加しない。元122のerror/failed/原票/POST lockと未到達検査の記録は保持する。実版とInput版をGET照合し、POST一度・異常で新規停止を守る。

上記は次の作業案であり、helper修正・新規Notebook作成・再実行は未着手。残弾を隠すAgentや提出ZIPは作らない。1判断で旋回選択が戻ったという結果だけから、全操縦分岐や勝敗の改善を結論にしない。追加性能標本0・自動採用なし・正式no_candidate_selected/現行Agent/L50/ZIP維持。
