# 2026-10-29 本学習468の停止・全回収・選択ZIP

ユーザー承認「寝るので、そのまま本学習〜zip生成まで」に従い、本学習468v1から下流までの接続を用意した。結果は本学習の計測例外で停止。全出力を独立監査・GPU精算し、事前選択規則に従って検証済みR0を選択した。**新O1重みは生成・採用していない。**

- 回収: 777 API原票、38,296,837 bytes。保存版4セル、private/T4/image/Input、API一覧全件とnative inventory全SHAを照合。
- Ctrain: fresh R0/optimizer/replayで開始。117発行、教師票まで完了115、診断用episode票116。optimizerの逐次原票は12,402更新（最後の定期進捗12,387より新しい）。終了8,980.644秒、normal_shutdown=false。
- 最後のatomic checkpoint: epoch27、11,945更新、8,642.291秒、SHA `beb7ade202277c64559233dd638324018211c0f2ceea49dde939f2153642f49f`。**3時間完了/正常終了/最終CPU strict再ロード未合格なので提出に使用しない。**
- O1は未開始。失敗した組を本学習成功pairへ加算せず、途中試合や115件を性能比較へ使用しない。
- 失敗: generation116、seed26812116。`terminal_score_probe.finish → score_terminal` の「命中イベント数が発射数を超えている」でworkerが停止。失敗試合の生カウンタは旧実装が例外前に保存しておらず、具体的な命中数/発射数や、その試合での多重命中は未確定。

## 原因の照合と修正

配布v1.1.0 `src/fight.py` の得点分岐はHitイベント数/全Fighter発射数を直接使い、命中率を1でクリップしない。リポジトリの公式C++ `simulator/src/Missile.cpp` のMissile.behaveは敵機をループし、Hit発火・kill要求後もbreakしないため、1発から複数Hitが発火し得る。したがって純粋な公式得点再計算に課していた `hits<=shots` の前提は根拠がない。

`src/official_terminal_score.py` の当該拒否だけを除き、配布得点分岐と演算順を維持した。生S/Uをクリップ・再正規化しない。エラー・欠損・不正整数・不明終了理由は従来どおり拒否する。`write_episode_probe` が得点化に失敗した場合、今後は `episodes/<index>/failure.json` に生カウンタ・初期/終局inventory・旧教師値・例外を排他的保存して元例外を再送出する。正常経路にnative照会やforwardを追加しない。

**O1教師値の登録範囲[-1,1]は緩めていない。** 多重Hitで勝者のS>1/U>1となる場合は、公式生得点は保存するが、O1学習接続は引き続き拒否する。loser側の命中率>1でも勝者のSが範囲内なら、その理由だけで公式計測を拒否しない。範囲外Uへの扱いは次の研究仕様として未解決。Ctrainの二値outcomeは不変。

軽量検査22件合格（公式得点10・計測6・教師接続6）。配布ZIPから抽出した未変更得点ASTへの従来3,564条件と、新しい複数Hit/率>1/ゼロ発射/TIMEUPのケースを照合。失敗sidecarの原本保持・元例外同一性・episode不変、Ctrain非介入/O1範囲維持を確認。ローカルML/Ray/native起動0。修正版のKaggle native/多重命中再現/学習改善は未確認。Source466等の保存原本は書き換えず、次回は新しいSourceと検証を要する。

## GPU精算と停止

同じquota起点0/2026-10-31更新枠で、全試行累計13,338.334秒、今回9,335.401秒。ローカル未精算・稼働中GPU・API予約0。8時間上限まで15,461.666秒（約4時間18分）。各10800秒のfresh2群だけで21600秒必要、登録main lease24400秒も入らないため、8時間を緩めず新POSTを停止した。継ぎ足し学習やCtrain短縮、seed変更による回避はしない。main rootのSTOP_NEW_POSTS、独立精算票、失敗原本を保持。

次回のmainだけでも累計13,338.334+24,400=37,738.334秒（約10.483時間）が必要。新しい教師値仕様の検証や追加GPU疎通があれば別途上乗せが必要であり、未承認の追加GPUを実行しない。

## 下流準備と監視

新seedの資源30・探索240・独立追試540・実ZIP7を事前固定し、三方式/同CPU/RNG/初期物理/設定・theta限定差分・欠損/重複拒否・2対照統計・累積失敗容量・全将来予約を接続した。軽量6検査と、3段階それぞれの模擬凍結/保存4セル可逆展開/全予約検査は合格。**実CPU評価・新しい候補Input公開・実ZIP新規7戦は未開始。** この準備だけをnative合格と扱わない。

「もっと省エネで」「今後は定期確認のモデル呼出しをしない」に従いAGENTS.mdへ明記。30〜60秒の低負荷監視/API/SSE/300秒検出・回収はスクリプトが担い、モデルは全工程完了か未解決要対応だけで起床する。正常時の試合/段階完了は自動処理し、モデルへの定期照会・定期報告を行わない。実際に今回もエラー通知までイベント待ちし、通知後に原因調査した。現在は全対象が終端・回収済みで監視プロセスも終了。

## 最終ZIP

`submissions/learnerr0_e30_20261029_ready.zip` と `~/Desktop/learnerr0_e30_20261029_ready.zip` を生成。

- 4,538,975 bytes、flat13ファイル、CRC/必須4関数/Python3.10構文合格。
- SHA256 `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`。
- 20261028 readyと**同一bytesのR0**。新しく強化できたZIPではない。
- 過去の実ZIP CPU/offline7戦の全原票・保存4セル・private/GPUなし/Internet Off/image/全SHAを再監査し、同一bytesの検査結果を継承。新規7戦を実施したとは主張しない。
- SIGNATE投稿・パッチ投入は行っていない。

主要票: `failed_main_settlement.json`、`selection.json`、`zip_readiness.json`、main rootの `independent_verification.json` / `quota_final.json` / `STOP_NEW_POSTS.json`。
