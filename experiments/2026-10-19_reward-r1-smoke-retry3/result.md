# R0/R1 GPU疎通290 v1：GPU検査合格・終了報告で不通過

両群4戦32更新・同一T4 UUID・実固定batchのoriginal対α1完全一致、α0方策valueのみ、両Critic/priority/target/RNG一致のGPU検査は合格。CPU検査はR0終了報告のreplay12件（必須16件）で停止。R1は16件。全体の成功認定はしない。

全原本とPOST lockを保持し外側・内側inventoryを全SHA照合。詳細件数・bytesはfailure_analysis.json。終了報告が最後のfeed_episodesと並行可能な構造を確認し、別retry4で同じmutexと最大20秒のreplay16件drain待機を追加。学習式・seed・重み・相手・4戦32更新・16件・strict条件は維持。旧8完走を次の8戦へ加算しない。

監視/SSE/5分無応答監視は終了。次は修正版の同条件再実行・CPU検査・全回収。本学習・性能比較・投稿は未開始。
