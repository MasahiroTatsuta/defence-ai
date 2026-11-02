# Pmix GPU2・SSE監視backend作業結果（実行未開始）

変更前 `737a2c58`。ユーザーのGPU2並列指定を反映し、同一T4型・同じimage・各GPU UUIDを記録する比較へ設計を変更した。2群の初期scenario/物理・seed、通常教師・R0初期重み・学習時間の照合は維持。異なるGPU UUIDを許す代わりに、同一GPUで順番に実行した以前の条件と区別する。gpu2のpaired smoke 2 job全回収・独立検査後に、独立route 2 jobを解放する案。個々のNotebookは4件、全16件。別GPUでの実際の数値再現性・性能は未確認。

## 監視・回収

`backend.py`は既存の`follow.py`実SSE、`response_watch.py`の300秒検出、共有rate制御、保存版status、`fetch_kernel.py`全output取得、原本と途中downloadの保持・容量加算、保存版archiveの一次検査を接続する。`monitor.py`は30秒間隔で各試行を独立に扱い、片方の通信エラーでももう片方の終端回収を妨げない。新たな保存ログがない限りrunning/pollは進捗時計を更新しない。無応答は元POST lock/原票snapshotを検証してから`dispatcher.py`へ送り、旧版も終端全回収まで残す。受理不明POSTも新試行のlockを保持し監視対象にする。固定票・承認票・quota・枠・Input・源泉SHAに不備があればPOST前に拒否。quota/枠不足で検査や採否は緩めない。model定期起床はなく、scriptの状態変化・全回収・新エラー/要対応のみ通知する。

今回の実API確認は読み取りのみ：旧完了版defence-ai476 v1に実SSE接続、59イベントを受信して正常終了。原文は新研究の原票として扱わず保存していない。Kaggle quotaを一度照会し、更新時刻2026-11-07T00:00:00Z・新週GPU使用0秒/予約0秒・提供上限108,000秒（30h）。空きGPUの実際の稼働枠は未照会。新GPU・POST・対戦・監視常駐は0。API token値や署名URLは記録しない。

`gpu_two_epoch.py`は週跨ぎでも旧研究39,120.573秒を明示継承し、新週provider使用・ローカル未精算・API予約・新lease・将来予約を保守的に合算。providerの週上限は新週側で別計算し、API/ローカル予約の重複は控除しない。GPU同時枠はローカル予約とlive GPUの集合で2まで。週次epochが変われば再照合前に拒否。旧proofとquota epochのSHA束縛をdispatcherで要求する。以前の21h案では、2台それぞれの環境構築と回収時間を足りなく見積もっていた。

## GPU2予算の提案

`parallel_budget.json`：旧消費39,120.573秒＋疎通2×3,300秒＋独立route2×2,300秒＋本学習2×12,880秒＋限定検査再試行1,800秒＝**77,880.573秒／22h**、余白1,319.427秒。保持は旧予約と各準備物・別Notebook用128MiBを含め**16,787,422,846 bytes／16GiB**、余白392,446,338 bytes。旧研究10GiBの保守予約は旧9,910,488,627＋新backend準備1MiB＝9,911,537,203 bytes。各Notebookは仮の疎通lease3300/route2300秒とGPU出力上限128MiB、実測前の保守予測。全本学習を再試行する枠は含まない。追加の失敗や上限不足時に「成功まで」の指示を理由に予約を無制限に拡大せず停止・全回収する。

## 検査と未完成

標準Python検査でGPU2の枠数、旧週carry/新週quota、期限・承認不足で拒否、300秒と原本保全、片方の通信失敗中も他方の終端回収、模擬API全出力/改変拒否、別UUIDの物理一致・欠損拒否、4 Notebookの構文/起動拒否を確認。実SSEの単発接続は成功したが、Pmixの実POST/予約/全回収は行っておらずnativeや実評価の成功は未確認。

4個の一群一NotebookはSource版・release・実Input未束縛で先頭停止するテンプレート。`native_runner_single.py`/`native_verify_single.py`とsplit archive監査も下書き。実Source公開、Pmix初回の2件同時POSTを生成するコントローラ、実Source・seed・Notebook・2GPU/2群条件の独立release、split archive同士の本学習解放ゲートは未接続。`run.py`はrelease未完成時にAPIより前に拒否し、現在監視プロセスは稼働していない。22h/16GiB上限案も未承認であり、現13h残で本学習は開始できない。ユーザーの「成功するまで回し続けて」は継続意向として記録するが、未完成のSourceや全試行の予約枠を完了済みと見なさない。
