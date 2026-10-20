# R0/R1本学習の接続・実行条件確認

2026-10-20。今回の範囲はNotebook/本学習ランチャー/独立回収監査の接続、既定条件とlive quota/image/Inputの読み取り確認、軽量検査まで。本学習・新GPU疎通・CPU性能比較・投稿のPOSTは行わない。

変更前62c972f3。291 v1の疎通成功449原本/62,570,524bytesと実検査器・モデル再構築設定・終了同期を固定して継承する。元270保存版の学習式、C0、H4/固定C0、両Critic/TD-UPGO/priority、R0=α1/R1=α0を維持。両群とも内部arm B、同T4 UUID、各10800秒、fresh C0/optimizer/replay、R0→R1、main seed26120000〜22047/replay26124001。疎通seedと区別する。

準備・失敗・疎通・終了も含め累計28800秒、drain各300秒、出力1GiB/故障reserve64MiB。開始前のGPU quota baselineとlive usage/refreshを照合し、予算不足なら3hや件数を削らず停止する。新Notebookは既回収291のInputをSHA検証し、同じ補助コードで新8疎通を行いCPU検証合格後だけmainへ進む。

本学習は各16完走/保存1000更新/3epoch以上・相手赤青coverage・有限/更新・strict CPU load。期限までにatomic保存完了した最大更新/epochを選び、スコアで選ばない。最後の受信とreportのmutex/drainをmainでも確認する。全原票/API/保存版/環境/seed/ソース/時計/保存・prune台帳/候補2本を独立監査へ接続する。

5分無応答なら同条件新規アップロードする運用を維持し、旧版は原本とPOST lockを残して別途監視・全回収する。300秒は進捗無応答の境界で、全学習時間や正当な30秒heartbeatを失敗扱いにしない。ローカルはstdlib/stub/ASTのみでtorch/Ray/native/model/pickleはロードしない。
