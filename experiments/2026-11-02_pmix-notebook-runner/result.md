# Pmix Notebook・省エネ監視・全回収の作業結果（未完成）

変更前のPmix preview/監査を `b5877199` に保存。旧3件のAPIキャッシュ変更は保持。今回API/GPU/対戦/公開0。

`notebook_template_v3.ipynb`は旧Kaggle 4セルの環境構築を土台とし、第3セルに4群runner呼出し、第4セルにPmix native検査呼出しを入れたテンプレート。Source版・実Input・GPU予約・承認・host監視に未束縛で、先頭セルが必ず停止する。したがって正規Notebookの公開・起動は不可。候補runnerのCLIも拒否を維持。旧ZIP/旧source/旧承認票を変更しない。

既存native検査は試合番号0..3しか許さず独立Pmix後半4..7を誤拒否するため、別`offset_clock.py`と`native_verify_pmix.py`を準備。4群の3時間本学習ではなく4完走/32更新疎通、両学習群の通常Ctrain教師、同GPU、初期物理/score・全moment・strict CPUロード、相手種別・weight SHA、既存の両群fixed-batch境界検査を維持する。実Kaggle環境での検査は未実施。Python3.10構文と4..7成功/0開始設定の誤拒否をstdlibで検査。

`monitor.py`は30秒毎のscript用コントローラで、300秒の保存進捗欠如、旧原本/POST lock保持後の同条件再POST要求、旧版/新版を共に終端・全回収、枠不足では停止を模擬backendで検査。running/API pollは進捗時計を戻さず、backendへイベント時のみ通知する。正常待機時にモデルを定期起床させない。**実際のSSE/response_watch/予約・POSTへのbackendは未実装で、監視プロセスは開始していない。**

`recover_all.py`は既存`kaggle_nb/fetch_kernel.py`のpull/status/全outputページングを使い、終端した保存版の全ファイルを原本上書き禁止で保存し、URLを記録から除いてSHA inventoryを生成する。`recover_and_audit.py`はその後の保存版archive監査を接続し、error/cancel原本も保持し成功へ変換しない。`offline_audit.py`は更にepisode/teacher/初期物理/GPU/fixedbatchを検査する候補で、本学習解放票は出さない。模擬APIによる終端→回収→保存版SHA/コード/Input監査の一巡、改変/パストラバーサル/予算不足/重複の拒否を確認。実Pmix原票/署名URL/共有API rate制御/実SSE/自動POSTとの結合は未検証である。

`verify.py`で全Python3.10構文、4セルと先頭停止、offset、模擬監視・全回収、既存476の360原票照合に合格。ローカルTorch/numpy/Ray/ASRC起動0。監視はユーザー指定の省エネ方針で、完成後もモデル通知を全工程完了・新規エラー・判断が必要な状態に限定する。

今回の新規準備を1MiB保守予約。旧研究保守9,909,440,051+1,048,576=9,910,488,627bytes/10GiB、条件付き全工程16,651,107,966+1,048,576=16,652,156,542bytes/16GiB。GPU案72,220.573秒/21hは変更なし・未承認、実quota未照会。

残作業：実運用の事前固定Source/Input/Notebookと本学習予算の再照合、host reservation/POSTとresponse_watch・SSEを低負荷監視へ接続、既存API rate制御/失敗原本を含む全回収、別過程からのraw実検査・教師/UUID/固定batchと相手・replay証拠の結合。固定batch verifierの実Kaggle検査、実配布/空き枠/quota確認も必要。監視・全回収の実接続と正規Notebookは完成しておらず、新条件の承認を求められる段階ではない。
