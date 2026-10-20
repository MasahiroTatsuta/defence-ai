# R0/R1本学習の所有者寿命修正・再実行

2026-10-20。旧292/293を全回収して失敗を保持し、373d44d5後にretry2を準備した。修正はpool_hooksでactor handleを終了まで保持することと、両本学習・最終検査の予約を残したままfresh8疎通のtimeoutを最大1800秒以内で残時間に合わせること。各3h・GPU/CPUの構成・初期C0・seed・相手・8戦/各32更新・最低1000保存更新/epoch3・スコアを使わない候補選択・全回収は維持する。

GPU実累計3172.483秒を含め、Notebook上限25627秒。両3h/ready/drain/最終CPU検査用23700秒と最後60秒を確保し、準備後に残る疎通時間内ですべての疎通ゲートを通らなければ本学習を始めない。元の「常に1800秒全枠を事前確保する」保守ゲートは変更したが、既存min計算の実timeoutは厳しくなる。時間/合格条件の短縮や失敗試合の流用はしない。

旧[292失敗全118原本](../2026-10-20_reward-r1-main/failure_audit.json)・[293失敗全287原本](../2026-10-20_reward-r1-main-retry1/failure_audit.json)・元の[比較条件](../2026-10-20_reward-r1-main/result.md)を参照。CPU性能評価・投稿は範囲外。新保存版は未起動。

軽量26件合格。実release/元notifyWorkerShutdownのASTで旧所有者消滅と修正後保持を再現し、疎通1500秒枠でもmain/最終検査23700秒を確保することを確認した。ローカルnative/Ray/model起動0。[変更照合](retry_change_audit.json)ではruntime差分をhook・GPU消費票・出力先のみと確認し、train.py/ReplayBuffer.py・4群configの出力先以外はbyte一致。
