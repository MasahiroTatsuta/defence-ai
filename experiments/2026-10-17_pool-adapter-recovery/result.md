# 固定相手adapter初回失敗の回収

## 2026-10-17 08:29 JST 現在と自動処理

旧260の回収は完了。カーネル指定修正後の261 v1/kernel139117133はrunning、出力未公開/検証済み0/4。
静的確認でCPU比較器がホスト用runtime経由で未同梱psutilをimportする箇所も確認した（旧247の実失敗原票でもCPU環境の未同梱を確認）。
別retry2でcpu_runtime.pyのstdlib管理へ変更し、追加パッケージなしでの読込み・実子processの正常終了/timeout/ログ保存を含む12群合格。実装f968009。
Policy/NN/重み/4カード/seed/評価限界を保持。retry2は未POST、261との重複起動を行わない。

監視28282/caffeinate28283が261の原票を回収する。
追加の条件付き監視29393/caffeinate29395は、261の全原票SHAと起動設定を確認し、実compare.logが既知のpsutil import失敗に一致しnative開始0の場合だけ、retry2を新slugへ一度起動する。
異なる失敗やnative開始済みなら停止。261の4戦がそのまま成功した場合はretry2を起動せず監査する。
retry2でも赤2戦→API全回収合格→青2戦→独立全原本/最新API監査の順。未知の不備・制限超過・中立性不一致で停止し、自動採用/性能比較/GPU学習/投稿へ進まない。
既知/未知/開始済みの3条件の軽量ゲート検査も合格した。

最新状態は [continuation_state.json](continuation_state.json) と各runtimeのwatch_state.json/recovery_report.jsonを優先する。
原本を残すため、実行中はMacの電源/通信と蓋を開いた状態を保つ。

2026-10-17。defence-ai260 v1/kernel139048325はセル実行前にpapermillが停止した。
生成Notebookのmetadata.kernelspecが空だったため、`No kernel name found in notebook and no override provided.` が発生した。生成器の実装不備。

元API原本・inventoryを含む5ファイル/214,935 bytesを全サイズ/SHA照合。
最新GETの保存4セル・版1・CPU/Private/offline/image/Input226 v1＋新版Dataset v1・エラーログ・出力一覧0件が一致。
試合開始0/検証0/4、性能0。青側Notebookは解除・起動していない。
監視24515/caffeinate24516は00:26 JST頃に停止。旧失敗原本とPOST lockを保持する。

再開では別のretry1実装・Notebook・新slugへカーネル指定を追加し、同じ4カード/seed/重み/限界で未開始分を実行する。
カーネル指定の欠損を検査に加え、旧保存版の上書きやPOST再送は行わない。

[独立照合](failure_verification.json) / [照合コード](verify_failed.py)。
