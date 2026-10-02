# 射撃機会の計測準備（2026-10-02）

ユーザーの「続きお願いします」に対応し、前段で提案した直近成果物である計測専用Notebook・ログ項目・次段階の判定基準を作成した。**準備と軽量検証は完了、実Kaggle計測は未実行。射撃機会の実在・改善効果はまだ測定していない。**

使うファイルは [cpu_shadow_gates.ipynb](../../kaggle_nb/notebooks/cpu_shadow_gates.ipynb)。[操作手順](START_HERE.md)、[API確認](API_AUDIT.md)、[ログ列と判定基準](DATA_DICTIONARY.md)を作成した。4コードセルの [貼付版](../../kaggle_nb/notebooks/cpu_shadow_gates_cells.md)も用意している。

## 対象と実行

同じ固定L50でC01〜C04の4条件、通常/計測の各1回とC01通常の再現1回、計9試合。C01/C02/C03はRed、C04はBlue、相手H4。3 seedの選択済み診断例であり、性能評価への追加0試合。

新規Kaggle NotebookへImport。CPU・Internet Off・Private、Inputはdefence-ai4保存版2 Outputとdefence-ai11保存版1 Outputの2点。既存の環境復元/重み入力/初回ロード込み3秒検査を再使用する。目安1〜2時間（新計測未実測）、全体3時間、各試合600秒上限。新Dataset/GPUは不要。過去のB42/L50本評価は再実行しない。

plan_id: `b4ff8fc93bedf9e717de0b99c17e3a36a4baf49bbcf557b275c854a62368b00d`。コード・入力・原票の固定値は [manifest.json](manifest.json) に記録した。

## 計測するもの

元のmakeObs内で計算される自機対各標的のraw-double RNormを記録し、追加距離計算は0にする。追加のisLaunchableAt読取りは1機/判断につき現在観測の最大5標的。元のしきい値・間隔・同時弾数・マスクを使う。射撃履歴の未登録キーは元と同じepochを参照し、登録しない。

shadow_targets.csv / shadow_decisions.csv / weapon_pipeline.csvを出力し、JSONL原票も保存する。承認待ちキュー・現在追跡ID・指令は3秒サンプル。AgentのFireから承認/追跡再確認を経て実発射へ進むため、Fireと実発射を区別する。内部の指令IDや連続承認/取消イベントは取得したことにしない。

選択標的の最初の停止がrangeで、別の現在観測標的が同じ設定で全ゲートを通るかを測る。指令を増やさず、代替標的を選択せず、方策/NN/LSTMを追加呼出ししない。真値をActorへ追加しない。既存ログと追加ログは座標IDの正規化器も分離する。

## 検査と進行条件

全9試合を保存済みの4条件L50原票と照合。通常/計測の物理ログ・行動・既存decision・勝敗/得点・開始乱数・設定の一致も検査する。履歴/RNG変更、欠損/非有限値、コードSHA差異、初回込み3秒・7.5GiB等の違反、計測時間上限超過で失敗として保存する。

候補機会ありなら区間・機体・弾配分を確認して小さな候補の設計を検討する。0なら選択4条件で根拠が得られなかったとして観測/共有経路/既存LSTM監査を優先する。一般的なH1棄却にはしない。途中失敗は0件へ変換せず、採用/性能判定は行わない。

## 軽量検証の結果

`.venv/bin/python experiments/2026-10-02_shadow-gates/verify_local.py` が成功。[verification.json](verification.json)。

- 未登録履歴のepoch参照、間隔、mask、キャッシュ欠損、履歴/RNG変化の拒否。
- 実行版deploy本体をスタブで9分岐実行し、通常/計測の行動・内部出力と距離API呼出数が一致。
- 元の観測距離APIを再実行せず、自機MotionStateのraw値だけを記録。
- キューのチーム・登録時刻・現追跡・読み取り不変、追加ログの正規化分離。
- 保存済み実4条件L50ログの再検査。
- 4セルを代用環境/代用対戦9回で通し、CSV出力と回収再検査を確認。
- 基準SHA/プロセス/再現/時間枠/helper改変で停止。RNG改変をチェックサムまで再計算しても拒否。準備計画と違う回収計画も拒否。

代用対戦のshadow値は検査器を試すための仮の値であり、実測ではない。ASRCAISim1/Ray/torchはローカルで起動していない。NumPyはdeployスタブの軽量演算だけに使用し、提出環境での動作保証として扱わない。compiled wheelのgetter副作用・全試合一致は実Kaggleで確認する。

既存のAgent・重み・報酬・依存・提出ZIPには変更なし。診断プロセス内の読取りtapだけを新設した。正式no_candidate_selected/固定L50を維持。最終提出ZIP初期化/オフライン検査とGPU NaNの未完了事項は別途残る。
