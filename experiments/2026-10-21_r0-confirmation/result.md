# 固定R0：2者実行器への接続と初回2戦（2026-10-21）

今回は[固定840戦の事前登録](../2026-10-21_r0-confirmation-design/design.md)のうち、初回`primary_001`の**2戦だけ**を起動・終了・全回収・独立監査する。H4赤・seed26110140、C0→R0。後続838戦・GPU学習・投稿を起動する許可にはしない。採否判定は主400戦が完備するまで行わない。

変更前は`72c61664`。前回302〜322で完走した基盤を別ディレクトリへ保存し、native runnerの3者制約を固定C0/R0の2者制約へ変更、順序・seed・カード同一性・初回API監査・段階採否・資源leaseを接続した。計測/Policy/重み/投影/環境復元など既存41helperはSHA不変。旧R1不通過・後続1530停止の記録・コード・原票は変更しない。

`campaign.json`の73jobが840戦の正本と一致するが、現在の起動許可は`authorized_job_ids=['primary_001']`だけ。launcherとnative両方で他jobを拒否し、初回完了で`initial_pair_verified_remaining_held`として終了する。主・追加の統計部品は新R0の事前登録済み比較器へ接続しており、不完全な段階を拒否する。

全未開始840戦分も含む1.25倍見積りのleaseを保持量3.48GiB/5GiBへ予約してPOST前に検査。以前の成功・失敗40回収アーカイブと既存ZIP計927,335,767bytes、将来ZIP/再試行各128MiBを含む。空き10GiBに回収余裕2GiBを加えて起動判定する。48時間のUTC期限はこのcampaignの初回準備から固定し、再アップロードで戻さない。公式3秒・cold生成込み3秒・7.5GiB・4CPU・offline・warmupなし・試合外側1800秒を維持する。

30秒のGET/SSE/無応答検出とCodexの同セッション対応を併用。300秒無応答は同条件の別slugへ再アップロードし、旧版も終端・全出力回収まで監視する。重複の原票はPOST順で最初に全監査を通ったもの、得点では選ばない。モデルへは状態変化・新エラー・完了だけを返す。

検査・状態の正本：`verification.json`、`state.json`、各`runs/*/watch_state.json`・`job01/recovery_report.json`。独立完了票は`finish.py`で原票・API・固定カード・全監視終了を再照合して`completion.json`へ保存する。まだ完了票がない段階ではnative完走・性能・提出互換性を認定しない。R0実ZIPそのもののoffline展開検査と別学習seed再現は別作業。
