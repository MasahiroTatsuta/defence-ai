# C01観察後の調査添付を8ファイルにまとめた（2026-10-01）

ユーザーが返した観察回答の不足と次比較C02/C03/C04に合わせ、C01〜C04の4対8試合を平坦な8添付ファイルにした。
`results/deepresearch_stage2_20261001/attach_now/` の01背景/列定義/正式統計、02各試合summary、03発射/喪失イベント、04観測/射撃判断、05全軌跡、06保存された方位/高度等の指令と判断直前MWS、07設定/コード抜粋、08過去の比較結果。
03〜05は元CSV全行にcase/candidate/seed/color/opponentを追加して結合。数値補完/丸めなし。
06は検査済み元traceのstate.decisionsから追加抽出し、action_timeを判断直前状態/decisions.csvへ対応させた。MWS countとFire指令も照合。
これは実際の機体姿勢/実舵角そのものではない。追跡意図/命中原因/未選択の全標的の射撃可能性は未確定のまま。

「初観測633秒」は真値traceへのミサイル初出で、Agent検知時刻ではないことを明記。
元調査プロンプトへ添付名/収録箇所/8試合範囲/時刻の注意を加えた `SEND_THIS_PROMPT.txt` を用意した。
同じ会話なら既存5添付の再送不要、新しい会話なら前観察回答とC01画像を引き継ぐ手順。
C02/C03/C04の一覧3PNGはoptional_imagesへ分離。Deep Researchは今回開始していない。

元パッケージSHAと8試合原票SHAを照合、イベント207行/判断8,436行/軌跡50,110行/方位等指令8,436行。
4対初期状態一致、Fire/残弾/実発射と判断時刻/MWSを確認。ZIP全CRC/全ファイルSHA/コピー一致、秘匿文字列と元Desktop ZIP不変を確認。
新規Agent/依存/報酬/重み変更・対戦/学習なし。ローカルRay/ASRC未起動。

Desktop: `/Users/masahiro/Desktop/defence_ai_deepresearch_stage2_20261001.zip`。
2,985,648 bytes / 14件、SHA256 `6e910f39dfc8438410956c9575eee679d72eda926c5ef1dac67fd90a08678ffc`。
作成コード `build_stage2.py`、検査 `stage2_verification.json`。本体はgitignoreのresults、DesktopへZIP単体だけ保存。
