# 護衛と回避の診断：固定乱数・時系列ログ（CPU / Internet Off）

既存 **defence-ai5** にこのNotebookをインポート、またはコード4セルを全置換する。
**CPU・Internet Off、Inputはmasahirotatsuta/defence-ai4保存版2 Outputだけ**。
新規 **Save & Run All**。初期セルだけの保存や既存セッションの途中セル再実行はしない。
環境準備Notebookの再実行、GPU、Secret、追加Dataset、pip installは不要。

2026-09-25修正版。保存版3は最初の2戦とも正常完走したが、毎回変わる座標系参照ID（CRS）の
比較で停止した。実数値・行動・結果は一致。CRSの参照関係を保ってIDをラベルへ変換するよう修正済み。
**修正版を全4セル置換して新しい実行で8戦をやり直す。途中セルだけ再実行しない。**

固定Learner-50とH4で、2seed×赤青×同条件2回、計8戦を診断する。
seedは事前固定の24092401/24092402。まず最初の2戦を比較し、不一致ならそこで停止して回収する。
環境復元は実行済みの3セルを再利用。方策・重み・依存・提出ZIPは維持する。

ユーザー仮説：「護衛対象機を守るためなら戦闘機の危険をもう少し許容する余地がある」。
残存戦闘機が多いだけでは原因を特定できないため、次を記録する。

- 全戦闘機と護衛対象機の位置・速度・生死・残弾、MWS警報。
- 発射済みミサイルの位置・目標・誘導状態。
- 両方策の実行動とAgentが記録するdecision（発射対象・旋回/高度/速度指令）。
- 実際のManager/Factory設定、対戦設定、Python/NumPy/torchの開始乱数状態。

実行後の診断では「警報時に護衛から離れる」「接敵・迎撃が遅い」「標的が護衛への脅威と合っていない」
を区別する。現在の学習AgentにはMWS時の回避上書き設定があるが、この試験では無効化しない。
犠牲機数を増やすこと自体を目標にせず、護衛の生存と平均スコアへの効果を後の独立比較で判断する。
真の位置等は評価側から診断用に読み取るだけで、方策入力には追加しない。

Python/NumPy/torch・シミュレータseedとPYTHONHASHSEEDを固定。
torchの確率的行動を維持し、同条件2回のtrace・初期状態・Manager/Factory・結果・開始乱数を比較する。
時刻/RSS計測は比較から除外し、既知のtrack UUIDは機体名へ、CRSのmanager/entity UUIDは
ソート済み走査の初出順ラベルへ変換する。参照の共有・区別・途中の変更は保持し、浮動小数値は丸めない。
CRS以外の未知UUIDは除外しない。対応表はcoordinate_ids.jsonへ保存する。
未対応の非決定要因があれば`reproducibility_failed`で停止する。既存4敗の完全再現とは呼ばない。

全体3時間、1戦10分、行動3秒/最大RSS7.5 GiB/最大4CPU。ログは1戦128MiB（圧縮前）上限で逐次保存。
対戦20〜40分＋環境復元が目安。保存版3は復元＋2戦で11分59秒（1戦約4分）、全8戦の実測は未確認。ログは行動計測の外側で記録し、その時間も保存する。
既存の`--make-log`は0のまま、メモリへ全観測を蓄積せず独自の小さいgzip時系列を保存する。

成功時は`trace_complete_pending_recovery`。各戦のsummary、trace.jsonl.gz、trace_manifest.json、
initial_config.json、rng_initial.json、coordinate_ids.json、metrics.json、validation_results.jsonを回収する。
8戦は性能採否に使わない。既知のTensorFlow依存不整合2件は継続記録する。
**旧版の2戦を回収済み。修正版のKaggle実行と全8戦の診断は未完了。公式提出・方策変更・追加学習は行わない。**
