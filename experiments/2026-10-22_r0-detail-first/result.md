# 固定R0の初回通常/詳細2戦：Kaggle接続と全回収

2026-10-22。変更前53153809。前回実装を別snapshotへ固定し、H4赤・seed26110146・R0 e30の通常/詳細2戦だけを接続した。Agent/重み/報酬/評価制限は不変、残6戦は実行器へ解放しない。

接続回帰8件合格。CPU4/private/offline/固定image/配布v1.1.0、Input226/294/295保存版1、3秒/7.5GiB/cold、初回2戦257MiB・後続容量769MiB・再試行257MiB・既保持込み5GiB、固定UTC期限を検査してから新slugへ一度だけPOSTする。実資源/環境/Inputのpreflightは各試行に保存する。

30秒controller・60秒GET・45秒SSEと300秒無応答検出を継続。APIのrunningだけで開始を断定しない。無応答時は同条件を新slugへ再POSTし、旧版も終端/全回収まで追う。最大2自キャンペーン・全体5枠、全原票/失敗/POST lockを保持し、通常だけの途中完走を成功へ流用しない。

現在の状態はstate.jsonと各runs/*/watch_state.jsonを参照。完了はcompletion.jsonの作成まで未認定。API全出力をfetch_kernel由来の回収器で保存し、全SHA/保存4セル/環境/2戦の独立中立性検査、真値とShot/指令の対応まで確認する。新GPU/学習/投稿/性能標本への追加は0。
