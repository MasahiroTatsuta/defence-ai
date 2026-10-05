# TF2Fの残弾1値診断

[前回固定した仕様](../2026-10-05_tf2f-postmortem/next_plan.md)の3条件をそのまま実装した。変更前は`8126bf9`。既存Agent・固定L50・提出ZIP・元30 helper・旧Kaggle imageは保持する。これは追加射撃後のNN入力を切り分ける診断で、性能改善の採用試験ではない。

|順序|Notebook|内容|開始条件|
|---|---|---|---|
|1|defence-ai118 v1|300秒の通常A/TF2F、2試合を捕捉|開始前検査|
|2|defence-ai119 v1|同条件の4推論|1の回収・独立原票検査成功|
|3|defence-ai120 v1|243秒の通常A/TF2F、2試合を捕捉|1・2の検査成功|
|4|defence-ai121 v1|519秒の通常A/TF2F、2試合を捕捉|1・2の検査成功、3と最大2系統|
|5|defence-ai122 v1|残り2条件の8推論|1〜4の全原票検査成功|

各条件の4推論はA元入力、TF2F元入力、TF2F同入力反復、TF2Fのparent[0,17]だけ同時刻A残弾へ戻す入力。全12回を別CPUプロセスにし、モデルを構築・厳密ロードするだけでウォームアップ推論を行わない。各プロセスは捕捉したhidden・Python/NumPy/torch RNGを別コピーで復元して1回だけforwardする。前の診断のhiddenや乱数は継承しない。

捕捉ではNNへ渡った全観測、対応Actorのhidden、乱数の前後、step引数/空間、モデル設定、行動、logits、hiddenの出力、実際のバッチ化済みmodel引数を保存する。pickle原本はKaggleのみでロードし、MacではSHAと型・shape・元bytesを持つJSONを独立に検査する。元行動・hidden・乱数advance・logitsの厳密一致と、同入力反復の厳密一致を必須にする。519秒の対照では残弾5→5なので介入も同一結果である必要がある。介入で行動が変わることは進行条件にしない。

変更できるのはコピーしたfloat32親観測の17列目だけ。元観測・実残弾・発射状態・マスク・他特徴を書き換えない。modelへの変換後も対応する1値以外のbytesが一致することを確認する。合法logits/hiddenは有限、禁止maskの正常な−infのみ許可し、全logits/hiddenをlosslessで保存する。NaN/+inf/合法−infを許容しない。

全試合の物理・NN/RNG・観測・行動・結果は固定した以前の通常A/TF2F原票と照合する。既存のUUID→連番label対応を保持する。`channel`の物理状態guardには生のプロセス固有UUID（target/lastShotTimes）が含まれるため、その2つのdigestは各プロセス内の前後一致を検査し、それ以外のchannel項目と正規化済み全原票は厳密一致させる。wall-clock計測値の既存2除外を継承する。NN再現の許容誤差は追加しない。

ローカルの軽量・スタブ11群を通した。5 Notebookの4セルAST/全helper SHA、1値だけの変更/マスク・他入力変更の拒否、捕捉callbackの行動・hidden・乱数不変、合法maskの−inf検査、実際の旧9保存状態のlogits/hidden検査、段階ゲートと失敗停止、forward1回を確認した。実NNと対戦はKaggleで検証する。

開始は保存済みコードで`start_watcher.py --launch`。最大2系統、各slugへPOST一度・lock、保存版/4セル/実旧image/Private/CPU/Internet Off/TPU Off/Input実版をGET照合する。異常では新規開始停止、別系統は取消せず回収する。Macは電源・通信・蓋を開けた状態を維持し、監視中の通常idle sleepは`caffeinate`で抑制する。進行は`controller_state.json`、原票検査は各jobの`recovery_report.json`、全体は`aggregate.json`。認証値や署名付き取得URLを記録しない。

6試合/12推論は診断専用。追加性能標本0・自動採用なし・正式`no_candidate_selected`維持。ここから反実仮想の勝敗や整合的な新方策の強さを推測しない。
