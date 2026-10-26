# D1推論選択の初回試験（実行中）

[残課題の比較と選定](analysis.md)を踏まえ、固定R0の推論時の選択だけを確率抽選から最頻行動へ変えるD1を実装。
変更前状態をコミット保存し、候補ZIPは__init__.pyのCpuPolicy末尾False→Trueのみ変更。他12 memberは不変。
候補は13flat/4,538,974 bytes/SHA `634c8aec317f4fc7056ba24060e1338161e924a1ce2e48077e867cb353d8ca66`、Desktop同一。
[軽量検査15項目](verification.json)合格。Macでモデル・Ray・nativeは起動していない。

初回B26赤seed26600000のF→D1の2戦をdefence-ai431 v1へPOST。
CPU4/private/InternetOff/固定image/Input/実4セルを保存版へ照合した。
全回収・独立検査後だけD1通常→詳細の2戦を解除、計4診断。性能加算0・採用未認定。
起動要求からの新保存応答300秒なしは同条件再POSTし、旧版も全回収する。
現在の正本は[state.json](state.json)、runs/watch_state.json/live/response_watch。監視は30/60秒・変化だけ読む。
新4h期限は2026-10-26T11:06:31.363121UTC、3秒/7.5GiB・既保持/将来520の暫定予測/再試行/最終ZIP込み
5,235,563,767 bytes /5GiB、空き27GiB。全保護相手のD1実資源は未測定で、多数戦は未解除。
新GPU/学習/SIGNATE投稿/旧readyZIP上書き0。D1の強さと通常/詳細の挙動一致・初回時間は未確認。
