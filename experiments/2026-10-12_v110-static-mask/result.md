# 整数マスク検査を保つ初回短縮案

**2026-10-12 19:47 JST開始**: 実装d69275e・軽量12群と旧Policyテスト合格後、自己所有一覧で新slug不存在と固定Input/Dataset版をGET確認し、defence-ai239 v1/kernel138316933へPOST一度。実保存4セルSHA/image/CPU/Private/offline/Input226 v1＋新版Dataset v1を照合しrunning。初回検証0/8・完走検証0/8・性能0。監視70124/caffeinate70125がGET全回収・独立検査まで継続する。追加Save/再POST不要、監視終了までMac電源/通信・蓋を開けた状態を維持。Phase 2の短縮候補実装済み、効果は実測前で未確認。以下は準備時の記録。

変更前07cdd18、事前計画432a556。確認済みTorchのマスク検査を、候補Policy.step中だけ
通常整数の同じ2検査へ置換し、必ず復元する。記号形状やTensor派生型は元へ委譲する。
元のAgent/重み/ZIP/評価コード/native wheelは原本として保持し、別workへ候補を配置する。

stdlib/スタブ12群と旧Policy軽量テストに合格。整数形状の正常・異常、エラーの型・文言・順序、
特殊入力の元処理への委譲、未知実装拒否、入れ子・TimeoutError等の復元、初回7SHAと全行動一致
ゲートの異常拒否を確認した。ローカルtorch/numpy/ASRC/Ray実行なし。

実行先は新Private/CPU/offlineのdefence-ai239保存版1。Input226 v1・新版Dataset v1と固定image、
初回モデルロード込み3秒/RSS7.5GiB。POST・実版照合・監視状態は開始後に追記する。
まず同seed26101242の対BenchMark/H4赤青で元/候補8冷診断。全4対の観測/NN/hidden/315state/
行動/RNG前後SHA一致・3秒以内・全4条件短縮・symbolic import回避を確認できた場合だけ、
同CPUの元/候補8完走へ進む。全行動と得点を比較し、通常validatorの原票検査を通す。

実CPUの短縮量・完全一致・完走はまだ未確認。初回8件と完走8件はいずれも診断で性能加算0。
候補の自動採用なし、旧233失敗1件・旧300戦failed_not_evaluable/no_candidate_selectedを保持。
全回収後、短縮成功の範囲と300戦再開・最終提出の残検査を更新する。
