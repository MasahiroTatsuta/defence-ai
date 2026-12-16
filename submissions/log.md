**2026-10-29 ユーザー報告**：`learnerr0_e30_20261029_ready.zip` 1517.3464242183882。原票/戦績/サーバーZIP未照合。手元は10/28 readyと同一bytes/SHAであり、別提出間の公開点差を実装効果と扱わない。ZIP/採否/投稿操作変更0。[報告原値・検討](../experiments/2026-10-29_o1-restart-review/user_public_score.json)。

**2026-10-29 10時台 最新パッチ結果回収（投稿操作なし）**: 10/28 ready1637.6401831728276（前回比−21.0501193225971）、Rcap1496.9311790167885（−7.9390563168277）、R0が140.7090041560391点上。掲載10明細はready6勝4敗/Rcap1勝8敗1分、全20件error=false。先頭recordはready8勝5敗（13件）/Rcap8勝24敗1分（33件）で、明細と合算しない。新2原票5,343bytesのSHA/Downloads/CSV/独立集計と前回原票不変を検査合格。手元ZIPの既存SHA一致・10/28と10/29 readyの全bytes一致を確認。サーバーZIP/相手/seedは未照合。R0継続・Rcap不採用、固定CPU比較への加算/投稿/チェック変更/対戦/学習0。本学習STOPを維持。[原票・結果](../experiments/2026-10-29_public-ready28-rcap/result.md)。以下は履歴。

**2026-10-27 17時台 新公開パッチ結果回収（投稿操作なし）**：`learnerr0_e30_20261024_ready.zip` 1614.7791104406463（前回原票1627.0094216996101比−12.2303112589638）、`learnerr0_rcap1p0_e30_20261023_experimental.zip` 1569.9921073593393（1539.494976114405比＋30.4971312449343）。掲載明細は5勝5敗/3勝7敗、全20件error=false。先頭record各13件と明細10件は別集計。新2原票5,427bytes/全SHA/CSV/独立集計・前回原票の不変を検査合格、提出ID/サーバーZIP/相手/seedは未照合、ZIP/採否変更0。[原票・比較](../experiments/2026-10-27_public-r0-rcap-batch2/result.md)。以下は履歴。

**2026-10-27 公開点の追加ユーザー報告**：`learnerr0_d1_e30_20261026_experimental.zip` 1500、`learnerr0_e30_20261027_ready.zip` 1569.9208582743374。原票/戦績/サーバー実ZIP・実行完了は未照合。10/27 readyと10/24 readyの手元bytes/SHA一致を再確認。別提出名の点差をコード改善/悪化の推定へ使わず、D1不採用/R0維持、今回投稿/ZIP変更0。[原値](../experiments/2026-10-27_public-r0-rcap-recovery/user_report_additional_20261027.json)。以下は履歴。

**2026-10-27 昨日提出分の公開パッチ結果回収（新規投稿操作なし）**：`learnerr0_e30_20261024_ready.zip` 1627.0094216996101（前回報告1668.4795769711172から−41.4701552715071）、`learnerr0_rcap1p0_e30_20261023_experimental.zip` 1539.494976114405（1601.7092601411682から−62.2142840267632）。掲載明細は4勝6敗/2勝7敗1分、全20明細error=false。先頭record各8件と明細各10件は別集計。新原票2本5,318bytesを無変更回収・独立検査合格、提出ID/投稿日時/サーバーZIP SHA/相手/seedは不明。手元ZIPは既存SHA一致、ローカル不採用判断・ZIP内容の変更なし。[原票・全明細](../experiments/2026-10-27_public-r0-rcap-recovery/result.md)。以下は履歴。

**2026-10-27 D1不採用後の最終選択ZIP確定（新規投稿なし）**：`learnerr0_e30_20261027_ready.zip`、13flat/4,538,975bytes/SHA256 `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`、submissions/Desktop一致。10/24 readyと同一bytes、元実ZIP CPU/offline7戦・全原票とCRC/全13SHA/4関数/Python3.10構文/64MB以内を再監査。D1主80の対応差−0.095044±0.042012SEで不採用、未開始guard64/独立360停止。正式98/error0＋重複8別枠を全回収、旧442も完走し全監視終了。新しい性能改善・新7戦・公式投稿は0。公開チェック推奨は10/24 ready＋Rcapのまま。[確定結果・ZIP検査](../experiments/2026-10-26_d1-fair-comparison/result.md)。以下の保留・監視中は経過記録。

**2026-10-27 現行検証済みR0を出力（D1結論は保留・投稿操作なし）**：`learnerr0_e30_20261027_ready.zip`、4,538,975bytes、13flat、SHA256 `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`、submissions/Desktop同一。10/24 readyと全bytes一致、元実ZIP CPU/offline7戦の全原票と全13SHA/CRC/提出4関数/構文を再監査して継承。新しい7戦・新しい性能向上の主張なし。ユーザー報告1668.4795769711172は10/24名の公開点。旧442が無応答のためD1主採否は保留、同条件443の8戦を重複加算せず監視継続。新ZIP2コピーと余白の容量を追加予約、既存の全将来予約を保持。[出力・検査票](../experiments/2026-10-26_d1-fair-comparison/zip_readiness_pending.json)。以下は履歴。

**2026-10-26 UTC ユーザーによる提出・公開点の報告**：`learnerr0_e30_20261024_ready.zip` 1668.4795769711172、`learnerr0_rcap1p0_e30_20261023_experimental.zip` 1601.7092601411682、`learnerr0_d1_e30_20261026_experimental.zip` 1470.0286496326376。3本から2本のチェックにはready＋Rcapを推奨。以下の「未提出/公式投稿なし」は当時の状態で、今回Codexの投稿/UI操作は0。サーバー原票・実アップロードSHAは未照合、公開点をローカル比較へ合算せず、Rcapの固定比較不採用・D1の固定試験継続は維持。[報告原値・手元ZIP SHA](../experiments/2026-10-26_d1-fair-comparison/user_public_scores_20261026.json)。以下は履歴。

**2026-10-26 D1実験候補の初回CPU4診断完了（未採用・未提出）**: learnerr0_d1_e30_20261026_experimental.zip、13flat/4,538,974bytes/SHA634c8aec317f4fc7056ba24060e1338161e924a1ce2e48077e867cb353d8ca66、Desktop同一。固定R0の推論選択False→Trueだけ、他12member不変。431/432v1のB26赤1seedで比較2＋通常/詳細2、全回収/error0・0許容中立性合格。factory込み最大0.854336秒/RSS0.863449GiB。性能優位・両色/他相手・候補最終実ZIP7戦は未認定、提出推奨ZIPではない。旧ready SHA62b9283d…を維持。[結果](../experiments/2026-10-26_d1-inference-first/result.md)。以下は履歴。

**2026-10-24 固定R0の選択ZIP出力完了（Rcap不採用・公式投稿なし）**：`learnerr0_e30_20261024_ready.zip`、13flat/4,538,975bytes、SHA256 `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`、submissions/Desktop同一。射程末尾1.0案は主80戦の20seed対応差−0.091126±0.054281SE/片側t p0.945217で改善基準不通過、未開始guard64/独立360を停止。主80＋pilot16/error0・重複6別枠を全回収。選択した固定R0の方策/重み/設定は元readyと同一bytes、CRC/全13SHA/4関数/Python3.10構文/64MB以内を確認し、既存同一実ZIP CPU/offline7戦142原票を再監査して継承。新7戦実行/新しい性能改善を主張しない。全監視終了、全保持＋新ZIP2.70505GiB/5GiB、新GPU/追加学習/Mac ML Ray/投稿0。既知環境metadata2件・Public等未確認を維持。[確定結果・ZIP準備票](../experiments/2026-10-24_rcap-performance-exploration/result.md)。以下は履歴。

**2026-10-23 Rcap実験候補の初回CPU4診断を全回収（未採用・未提出）**：`learnerr0_rcap1p0_e30_20261023_experimental.zip`、13flat/4,538,975bytes/SHA256 `62d55f46f3ffe59fd009f420c0191782d0bcdaf025d84b5039b08921e6311b7a`、submissions/Desktop/407実ZIP一致。407/408 v1でB26赤1 seedの4戦完走/error0・通常/詳細0許容中立性、拡張帯の実Shot15発、cold最大0.831064秒/RSS0.865669GiB。全原本回収・独立検査・全監視終了。元ready ZIPは同一SHAで保持、Rcapの残10診断/性能520/最終実ZIP7/正式採用/公式投稿は未実施。[確定結果・完了票](../experiments/2026-10-23_rcap-first-cpu/result.md)。以下は履歴。

**2026-10-23 Rcap実験候補を生成（CPU検証前・未提出）**：`learnerr0_rcap1p0_e30_20261023_experimental.zip`、13flat/4,538,975bytes/SHA256 `62d55f46f3ffe59fd009f420c0191782d0bcdaf025d84b5039b08921e6311b7a`、Desktop一致。固定R0 e30重みはそのまま、agent_config/configの射撃閾値6要素の最後だけ0.5→1.0。既存readyは保持。軽量15項目合格、先行比較2戦→回収ゲート後の同候補通常/詳細2戦へ接続。性能520戦・最終実ZIP7戦の完了/正式採用/投稿とは区別する。[実装・初回検証](../experiments/2026-10-23_rcap-first-cpu/result.md)。以下は履歴。

**2026-10-23 最新公開結果の回収（新規投稿操作なし）**：ready名レーティング1538.768088、先頭2勝5敗1分/明細4勝6敗。candidate名1508.074676、先頭3勝13敗2分/明細1勝9敗。全20明細error=false。手元candidate/readyは同一bytes/SHA62b9283d…なので、公開差+30.693412をコード改善効果とは扱わない。先頭/明細は合算せず、提出ID/サーバーZIP SHA/相手/seed不明で公平比較へ加算0。ZIP/採否/公開選択の変更・公式投稿なし。[原票と比較](../experiments/2026-10-23_public-r0-ready-recovery/result.md)。以下は履歴。

**2026-10-23 R0 ready ZIP準備完了（公式投稿なし）**：`learnerr0_e30_20261023_ready.zip`、固定R0 e30/update13855、13flat/4,538,975bytes、SHA256 `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`。既存candidateと同一bytesでsubmissions/Desktop一致。既存実ZIP CPU/offline7戦の全原票を再監査、追加4条件8診断も全回収/error0・各対0許容中立性合格。主400＋追加440の性能基準は維持、Agent/重みの変更や新しい性能向上の主張はなし。新7戦実行/新GPU/学習/正式採用・公開選択変更・投稿0。既知環境metadata2不整合とPublic/別training seed等の未確認事項は保持。[ZIP準備票・診断](../experiments/2026-10-22_r0-detail-rest/result.md)。以下は履歴。

**2026-10-22 新公開結果回収（新規投稿操作なし）**：ファイル名R0 e30/R1 e22のレーティングは1572.651326（前回比+23.933409）/1441.112931（−5.930215）。先頭各13件と明細各10件は別集計、明細は3勝7敗/1勝8敗1分、全20件error=false。提出ID/ZIP SHA/バッチ実行日時不明で、20261022最終候補の投稿・実サーバー確認と結び付けない。[回収・前回比較](../experiments/2026-10-22_public-r0-r1-recovery/result.md)。以下は履歴。

**2026-10-22 固定R0最終ZIPのCPU/offline検査完了**：`learnerr0_e30_20261022_candidate.zip`は13flat/4538975bytes、SHA256 `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`、Desktopコピー・Kaggle再現ZIP・展開前後13SHA一致。401/402v1でH4/C0/BM赤青＋同型7戦全完走/error0、初回factory込み最大0.660570545秒/RSS0.854866028GiB。全142原本/実4セル/image/Input/InternetOff/全SHAを独立照合、状態submission_zip_offline_verified。性能は既存主400＋追加440の両基準通過、互換性7戦は加算0。既知numpy/typing依存metadata不整合2件・公式サーバー動作・別学習seed/Public汎化は未解消/未確認。今回の新規投稿・正式採用/評価対象の変更なし。[確定結果](../experiments/2026-10-22_r0-final-zip/result.md) / [完了票](../experiments/2026-10-22_r0-final-zip/completion.json)。以下は履歴。

**2026-10-22 固定R0最終ZIP検査準備**：主400＋追加440の事前基準通過を受け、`learnerr0_e30_20261022_candidate.zip`を作成・Desktopコピー。旧実験ZIPと同一13flat/4538975bytes/SHA256 `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`、変更なし。静的8件合格・実ZIP offlineは検査開始前・未提出。[実行/回収記録](../experiments/2026-10-22_r0-final-zip/result.md)。以下は履歴。

**2026-10-21 R0/R1性能主比較を確定**：各80戦・全240戦/error0。平均C0 0.53853、R0 0.69333、R1 0.33995。R1−R0は−10.31SE、R1−C0は−8.29SEでR1不採用、残1530戦は段階ゲートどおり未起動。R0はC0比+4.57SEの探索結果だが、未学習相手・独立seedの追試前で採用確定ではない。下記ZIP2本のbytes/SHAとDesktopコピーは変更せず、最終ZIP自体の展開offline検査は未実施・新規投稿なし。[確定結果](../experiments/2026-10-21_reward-r1-performance-review/result.md)。以下の「性能未評価/未確定」は記録時点の履歴。

**2026-10-20 R0/R1 ZIP生成**：以下2本は静的検査合格・CPU投影各8戦との内部SHA一致。最終ZIP展開native検査は未実施、性能未確定・未提出。Desktopへ同名コピー済み。[生成・予算確認](../experiments/2026-10-20_reward-r1-budget-and-zips/result.md)。

|日付|ファイル|内容・検査|状態|
|---|---|---|---|
|2026-10-20|learnerr0_e30_20261020_experimental.zip|GPU294確定R0 epoch30/保存13855更新、C0の重み/対応metadataのみ交換、13flat・4,538,975bytes、SHA256 62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13、Desktop一致|静的合格・最終ZIP offline未検査・性能未確定・未提出|
|2026-10-20|learnerr1_e22_20261020_experimental.zip|GPU294確定R1 epoch22/保存13936更新、C0の重み/対応metadataのみ交換、13flat・4,538,975bytes、SHA256 58663d9263b10ffb0db94b62fc0f1b71a30ebd52978b7f2ec19f35ee9a90400f、Desktop一致|静的合格・最終ZIP offline未検査・性能未確定・未提出|

# 提出ログ

**次バッチA25/B26を回収・比較（2026-10-19、原票の実行時刻なし）**: Downloads新2原本/5,354bytesをSHA一致保存、20明細/Decimal・独立float/前回原票SHA/CSV合格、error0。A25 1540.649206834247（−2.9850087599202）/2勝8敗、B26 1537.3454686803143（＋0.1134667922753）/4勝5敗1分。前回との内容一致明細0、固有IDはなし。累計各18件/前回比各+5、明細各10の集約単位は未確認。全判断logs空、BのTIMEUP1は引分・処理エラーなし。敗戦時自軍3〜4機残存A7/8・B4/5。ユーザー報告：首位2000超、現A/Bとの差約460以上（正確な首位値/同時刻順位表未取得）。未知相手のため明細改善を性能採用へ使わず、新規実行/投稿/重み変更/固定seed性能加算0。
[原本・前回比較・首位との差・検査](../experiments/2026-10-19_public-batch-recovery/result.md)。

2026-10-18 21:00のDownloadsログを回収：ファイル名に基づくA25 **1543.6342155941672**（今回1勝9敗）、B26 **1537.232001888039**（3勝7敗）。全20明細error0、先頭累計recordは各13件で別記。投稿ID/ZIP SHA/現在の評価対象選択は原票にないため、下表の「未提出・既存2選択保持」は04:08時点の履歴とする。相手/seed不明、強さ未確定。
[原本・検査結果](../experiments/2026-10-18_public-batch-2100/result.md)。

2026-10-17 09:00の新ログ確認：H4 **1471.8390252692768**、L50 **1534.0108356334938**。
前回21時との差はH4 +1.5043735062813、L50 −9.7132596292427。各10明細/error0。
ログ名の時刻によるラベルで、実サーバー版・時刻は原票にない。両ZIP/2選択は維持。
[回収・検算・敗戦型](../experiments/2026-10-17_public-batch-0900/result.md)。以下は提出時からの履歴。

| 日付 | ファイル | 中身 | 理由 | 結果 |
|---|---|---|---|---|
| 2026-09-05 | `baseline_phase0.5_sample_agent.zip` | `Agents/MyAgent`未改変（`BasicAACRuleBasedAgent01`をFixed設定で使うサンプルそのまま） | Phase 0.5: 投稿フロー（1日の投稿枠等）とリーダーボードの動きを掴むためのベースライン投稿 | **未提出**（2026-09-05時点でアップロード期間未開始。zipは準備済み、期間開始後にアップロード予定） |
| 2026-09-23 | `learner50_20260923_candidate.zip` | defence-ai3保存版2で追試したCpuCheckpoint＋Learner-50、config.json同内容追加、計12ファイル、4,536,157 bytes。SHA256 `a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54` | 対H4の優位候補を確認した固定重みで、最終ZIP・オフライン検査へ進む | **Kaggleオフライン動作確認済み・未提出**（2026-09-24回収）。defence-ai5保存版2で8戦エラー0、20分33秒。行動最大2.539秒・RSS0.937 GiB。Internet Off metadata・実ZIP/Desktop hash一致。既知依存不整合2件・公式環境確認は残る。対H4の4敗は診断用。[記録](../experiments/2026-09-23_submission-offline/result.md) |
| 2026-10-13 | `h4_20261013_candidate.zip` | H4確定版5ファイルを無変更flat梱包。15,433 bytes、SHA256 `7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5`。新版評価payloadと全内部SHA一致、Desktopコピー同一 | 誤削除したH4 ZIPの再作成と投稿開始への準備 | **投稿済み・評価対象のチェックを画像確認（2026-10-15）**。244/245各v1・BM/短縮L50赤青、エラー0。初回込み両軍行動最大0.425181313秒（H4自身0.001334723秒）・RSS0.863659 GiB、CPU4・3秒/7.5 GiB内。実ZIP/展開5SHA/4関数/actual Policy・全216原本SHA・実保存4セル/image/Input版/Internet Off・最新Output/ログを独立照合。性能加算0、ZIP検査時点では実サーバー原票/順位未確認。[独立検査](../experiments/2026-10-13_h4-final-zip-recovery/result.md)  Publicスコア **1487.4176625675454**（2026-10-15 21時バッチ後ログ一致、19:27の1534.045063115587から−46.6274）。21時後ログは各10明細2勝7敗1分/error=false、先頭recordは各8件で不一致。原本を別保存し合算しない。[21時回収](../experiments/2026-10-15_public-batch-2100-recovery/result.md)。[報告記録](../experiments/2026-10-15_first-submission-ratings/result.md)  メモ画面の実行結果okを画像確認。ログ取得の画面操作位置は未確認だが、ユーザーがDownloadsへ保存した原本は回収済み。[結果確認手順](../experiments/2026-10-15_evaluation-rules-and-results/result.md) |
| 2026-10-14 | `learner50_20261014_candidate.zip` | 固定Learner-50/設定/NNを保持、初回短縮2ファイルを反映した13ファイルflat。4,539,323 bytes、SHA256 `e5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994`、Desktop同一 | H4以外の相手別比較候補を準備 | **投稿済み・評価対象のチェックを画像確認（2026-10-15）**。248/249各v1、BM/H4赤青・エラー0。初回込み行動最大0.377951547秒・RSS0.857880 GiB、CPU4/3秒/7.5 GiB内。実ZIP/13SHA/4関数/actual Policy/Scopeと全230原票・保存版/image/Input/offline・最新出力/ログを独立照合。指定Torch公開ソースAST一致。旧ZIP/検査器失敗2件を保持・性能加算0・H4第一候補/L50追加比較候補、ZIP検査時点では実サーバー原票/順位未確認。[独立検査](../experiments/2026-10-14_l50-final-zip-recovery/result.md)  Publicスコア **1524.6623664045276**（2026-10-15 21時バッチ後ログ一致、19:27の1507.98901450388から＋16.6734）。21時後ログは各10明細2勝7敗1分/error=false、先頭recordは各8件で不一致。原本を別保存し合算しない。[21時回収](../experiments/2026-10-15_public-batch-2100-recovery/result.md)。[報告記録](../experiments/2026-10-15_first-submission-ratings/result.md)  メモ画面の実行結果okを画像確認。ログ取得の画面操作位置は未確認だが、ユーザーがDownloadsへ保存した原本は回収済み。[結果確認手順](../experiments/2026-10-15_evaluation-rules-and-results/result.md) |


新しい実験候補の作成・検査履歴です。最新状態は2026-10-18の行を参照してください。

| 日付 | ファイル | 内容・検査 | 状態 |
|---|---|---|---|
| 2026-10-17 | learnera25_20261017_experimental.zip | 固定A25・既存L50のmodel.pth/対応checkpoint.jsonのみ交換、13flat、4,539,168 bytes、SHA832a92b4010239c1b0dd1804a83bfc64164627398f570e88849648f45c9132c3、Desktop一致 | ユーザー指示による実験候補ZIP。静的合格・offline未検証・未提出。270探索/660追試未実施、性能未確定 |
| 2026-10-17 | learnerb26_20261017_experimental.zip | 固定B26・既存L50のmodel.pth/対応checkpoint.jsonのみ交換、13flat、4,539,168 bytes、SHAae2c118d2cd58852445853df737217a38dcee0a0f56d572827e4641119b32e21、Desktop一致 | 同上、静的合格・offline未検証・未提出・性能未確定 |
| 2026-10-18 | learnera25_20261017_experimental.zip | 同一SHA832a92b4…/4,539,168bytes/Desktop一致。279/280v1の実ZIP offline7戦全回収・監査合格、エラー0、初回factory込み最大0.633614502秒/RSS0.852905GiB | submission_zip_offline_verified。性能探索270/660未実施・強さ未確定の実験候補、未提出、既存2選択保持。原票は2026-10-18_experimental-zips-retry1/job01・02 |
| 2026-10-18 | learnerb26_20261017_experimental.zip | 同一SHAae2c118d…/4,539,168bytes/Desktop一致。281/282v1の実ZIP offline7戦全回収・監査合格、エラー0、初回factory込み最大0.769631681秒/RSS0.847965GiB/NN8979/cold10 | submission_zip_offline_verified。性能未確定の実験候補、未提出、既存2選択保持。原票は2026-10-18_experimental-zips-retry1/job03・04 |

| 2026-10-28 | learnerr0_e30_20261028_ready.zip | 既選択R0 e30/update13855の継続版。10/24・10/27 readyと全bytes同一（SHA62b9283d…）、4,538,975bytes/flat13/CRC/全member SHA/必須4関数、旧実ZIP CPU/offline7戦全原票を再監査して継承。Desktopにも同一コピー。O1はGPU環境manifest旧パス参照エラー/キュー予約検査不備で新規起動停止、全投入4版回収済み・対戦/更新0。本学習/性能/採用は未実行。 | 未投稿・R0維持（O1改善版ではない） |

**2026-10-28追加ユーザー報告**：`learnerr0_e30_20261028_ready.zip` 公開点1677.7301851498。サーバー原票/戦績/実ZIPは未照合。次のパッチ選択は10/28 ready（本命）とRcap 10/23 experimental（比較用）。10/24・10/27 readyは手元全bytes/SHA同一のため重複選択しない。固定比較の採否はR0維持、操作/新規対戦/学習0。[報告・選択票](../experiments/2026-10-28_public-r0-rcap/user_report_ready28_selection.json)。

**2026-10-28 18時台公開パッチ回収**：10/28 ready 1658.6903024954247（掲載5勝5敗）、Rcap 1504.8702353336162（掲載1勝9敗）、全20明細error=false。先頭recordと明細は合算しない。新2原票5,413bytesのSHA/Downloads/CSV/Decimal・float独立集計を確認、R0維持・新規投稿なし。[原票と結果](../experiments/2026-10-28_public-ready28-rcap/result.md)。
| 2026-10-29 | learnerr0_e30_20261029_ready.zip | R0・本学習後の事前固定ゲートによる選択。本学習の得点計測検査で停止。失敗消費を含むGPU8時間枠では各3時間の2群を再実行できないため。実ZIP CPU/offline検査済み、Desktop同一SHA、未提出。 | — |
| 2026-10-30 | learnerr0_e30_20261030_ready.zip | R0維持。raw本学習正常終了後、主探索120戦でO1_rawが両対照の採用ゲート不合格。旧readyと同一bytes/SHA62b9283d…、既存実ZIP CPU/offline7戦原票を再監査して継承（新7戦0）、Desktop同一SHA、未提出。 | — |

**2026-11-02 Pmix待機中のR0 fallback ZIP（未提出）**：`learnerr0_e30_20261102_fallback.zip`、13 flat/4,538,975 bytes/SHA256 `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`、submissions/Desktop一致。従来の検証済みR0と同一bytes、既存CPU/offline 7戦の検査を継承。新しい対戦・学習・性能改善・公式投稿は0。Pmix研究は継続。詳細は `experiments/2026-11-02_pmix-gpu2-release/r0_fallback_receipt.json`。
| 2026-11-05 | learnerr0_e30_20261105_ready.zip | experiments/2026-11-04_pmix-cpu-plan / R0・本学習後の事前固定ゲートによる選択。explorationの事前統計ゲート不合格。実ZIP CPU/offline検査済み、Desktop同一SHA、未提出。 | — |

**2026-11-05検証範囲の補足**：同日ready ZIPは既存R0と完全同一bytes/SHA62b9283d…77ee13。既存実ZIP CPU/offline7戦を原票再監査して継承し、新規実ZIP7戦は0。検証環境は配布v1.1.0。回収したv1.2.0での互換性・性能は未検証で、今後のCPU疎通・固定重み比較の課題として保存した。

**2026-11-05 v1.2.0専用CPU診断**：同日ready ZIPは従来R0と同一bytes/SHA62b9283d…77ee13。新版でR0対BM/H4両陣営の実ZIP4戦＋基準3戦の計7診断を全回収・独立照合しerror0、cold公式最大0.379831秒/生成込み0.422864秒/RSS0.863049GiB。新版の強さ・サーバー環境版は未確定、7戦全てをR0 ZIP戦と数えない。ユーザー報告の公開点1654.8624489140252を保存（原票未照合）、本作業の新規投稿なし。[原票・影響診断](../experiments/2026-11-05_v120-cpu-impact/result.md)。

**2026-11-07 新版固定比較の完了（11/10引き継ぎ追記）**：v1.2.0で資源30＋探索240を270完走/error0、全回収/独立検査完了。Ctrain/Pmixは両方とも改善ゲート不合格でR0維持。既存ready ZIPのbytes/SHAは不変。独立追試540と新版の実ZIP7戦は未実行で、資源/探索を最終ZIP7戦の代用に数えない。新規競技投稿なし。[結果](../experiments/2026-11-06_v120-resource-performance/result.md)。

2026-11-11 状況依存残差研究: R0を選択。v1.2.0実ZIP7戦合格、learnerr0_v120_20261111_ready.zip、SHA 62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13。競技投稿は未実施。

2026-11-11 状況依存残差研究: R0を選択。v1.2.0実ZIP7戦合格、learnerr0_v120_20261111_ready.zip、SHA 62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13。競技投稿は未実施。

2026-11-12 半減候補比較: R0、実ZIP7合格、learnerr0_v120_20261112_ready.zip、SHA 62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13。競技投稿なし。

2026-11-15 S1a（突破役K=1、R0のNN＋水平旋回の差替え）: 探索240・独立追試360通過、v1.2.0実ZIP7戦合格、learnerr0_s1a_v120_20261115_experimental.zip、SHA b54bfbec6a562176768a6f1d6ef79d99e62396101415c2fd66a68fb077b72943、4551655bytes/16flat。公開枠でR0と同時比較するための実験版。最終提出の選択はR0のまま。競技投稿は未実施（投稿はユーザー操作）。

2026-11-20 P1（S1a＋通過阻止：自陣へ侵入する相手機に最寄りの支援機1機がtargetとturnを向ける）: 探索540 noninferior・独立追試720 superior（最終noninferior）、v1.2.0実ZIP7戦合格、learnerr0_p1_v120_20261120_experimental.zip、SHA 082d7788f52462612583def85bf0ec995e5b6c3108b40fb5153b88bc6b57b61d、4560350bytes/17flat。提出2枠の案は①S1a②P1（R0と入れ替え、ユーザー判断）。競技投稿は未実施（投稿はユーザー操作）。

2026-11-21 W1（P1＋突破役の弾温存：S1の突破役は残り2発以下なら護衛と識別できない航跡へ撃たない）: 探索540 noninferior・独立追試720 superior（最終noninferior、対P1）、v1.2.0実ZIP7戦合格、learnerr0_w1_v120_20261121_experimental.zip、SHA 54d7eebd43f46bf05f3740a616348d7e3cfeb53208b6764d10f43063d1716679、4565467bytes/18flat。提出枠②をP1からW1に替える案（ユーザー判断）。競技投稿は未実施（投稿はユーザー操作）。

2026-11-22 D2（W1＋通過阻止の担当を侵入航跡ごとに近い順2機）: 探索540 noninferior・独立追試720 superior（最終noninferior、対W1）、v1.2.0実ZIP7戦合格、learnerr0_d2_v120_20261122_experimental.zip、SHA 6e06408b4386ddbbb245ef177041a6bb1fee3bdceea58847c7f01568c47983a7、4571494bytes/19flat。提出枠②をW1からD2に替える案（ユーザー判断）。競技投稿は未実施（投稿はユーザー操作）。

2026-11-24 W2（D2＋支援機の弾温存：担当でない間、残り2発以下なら護衛でも侵入航跡でもない航跡へ撃たない）: 探索540 noninferior・独立追試720 noninferior（最終noninferior、対D2）、v1.2.0実ZIP7戦合格、learnerr0_w2_v120_20261124_experimental.zip、SHA dd6683f4da3409c076f73f61b46c6750b4e2bc84b6739fc948b36dc0949b05ec、4583799bytes/21flat。公開比較・提出枠の候補（ユーザー判断）。競技投稿は未実施（投稿はユーザー操作）。

2026-11-25 Q1（W2＋支援機の接近速度の規律：護衛でない航跡への接近が300m/s未満なら撃たない）: 探索540 noninferior・独立追試720 noninferior（最終noninferior、対W2）、v1.2.0実ZIP7戦合格、learnerr0_q1_v120_20261125_experimental.zip、SHA 5a4cd865f78d0647f683228d3a2348d18d0d2899cdb69035c467767728bb00a1、4589913bytes/22flat。公開比較・提出枠の候補（ユーザー判断）。競技投稿は未実施（投稿はユーザー操作）。

2026-11-28 L2（Q1＋試合の時刻630秒以降だけ、弾のある支援機1機を自軍護衛の前方40km±15kmへ戻す）: 探索540 noninferior・独立追試720 noninferior（最終noninferior、対Q1）、v1.2.0実ZIP7戦合格、learnerr0_l2_v120_20261128_experimental.zip、SHA 42157d50946da9f0e9930f3e623acd6e4e9945fbaf7070bcc317e772bdd97bc4、4600358bytes/24flat。公開比較・提出枠の候補（ユーザー判断）。競技投稿は未実施（投稿はユーザー操作）。

2026-11-29 E1（L2＋相手護衛と識別できる航跡を狙う行で3次元距離40km超なら撃たない）: 探索540 superior・独立追試720 noninferior（最終noninferior、対L2）、v1.2.0実ZIP7戦合格、learnerr0_e1_v120_20261129_experimental.zip、SHA e1dc7aa3b3b5c1c68e5d2521591ee7214dd9cc14208c3f7713a13e00af892c9c、4605776bytes/25flat。公開比較・提出枠の候補（ユーザー判断）。競技投稿は未実施（投稿はユーザー操作）。

2026-12-01 Q2（E1＋突破役は相手護衛でない航跡への接近速度が300m/s未満なら撃たない）: 探索540 noninferior・独立追試720 noninferior（最終noninferior、対E1）、v1.2.0実ZIP7戦合格、learnerr0_q2_v120_20261130_experimental.zip、SHA adb786d8095c51447e6a38a94089b8fdc7cf6661daf05c76ef89e731bd321c36、4612191bytes/26flat。公開比較・提出枠の候補（ユーザー判断）。競技投稿は未実施（投稿はユーザー操作）。

2026-12-02 S3（Q2＋S1が介入中の突破役のpitchを高度12,000m保持＋相手護衛へ撃てる距離の上限を自機の高度10,000m以上で60km）: 探索540 superior・独立追試720 superior（最終superior、対Q2）、v1.2.0実ZIP7戦合格、learnerr0_s3_v120_20261202_experimental.zip、SHA f8150fcb4b536ffe614a6277ad5a5b0cc9ac1f0eff901cd7e955143e1dd92880、4623024bytes/27flat。公開比較・提出枠の候補（ユーザー判断）。競技投稿は未実施（投稿はユーザー操作）。

2026-12-04 G2H（S3＋開始から守り役〈S3G〉＋守り役は自機MWSが無い間pitchを高度12,000m保持）: 探索540 superior・独立追試720 superior（最終superior、対S3G、判定J2＝.64×速攻型＋.36×B26・A25）、v1.2.0実ZIP7戦合格、learnerr0_g2h_v120_20261204_experimental.zip、SHA a5a5dacef070d6dde28083086e53752245af9dfc68648da58902abfdc0734e2c、4629901bytes/28flat。公開比較・提出枠の候補（ユーザー判断）。競技投稿は未実施（投稿はユーザー操作）。

2026-12 LC（L2＋E2・EVF・PD・RC）: 探索660 superior（M +.068）・独立追試880 superior（M +.0505）、v1.2.0実ZIP7戦合格、learnerr0_lc_v120_20261210_experimental.zip、SHA 27f0919d95baf153a5022017bd161145de480430a912ccce386c4b05c12fc525、4677309bytes/33flat。公開比較・提出枠の候補（ユーザー判断）。競技投稿は未実施（投稿はユーザー）。

2026-12 LCR（LC＋HG＋HR）: 探索660 noninferior（M +.0139）・独立追試880 noninferior（M +.0133、速攻型 62→86勝/160）、v1.2.0実ZIP7戦合格、learnerr0_lcr_v120_20261212_experimental.zip、SHA 14f6caec59e383fed5c129b26125622bcd93c4ff33a23944a2a8d7ba6b64e49d、4697143bytes/35flat。公開比較・提出枠の候補（ユーザー判断）。競技投稿は未実施（投稿はユーザー）。

2026-12 SPR（LCD＋突破役の先行：最初から高く速く・高く速い相手を避ける、大きく狙う案）: 試験660 試験の判定はまだ、v1.2.0実ZIP7戦合格、learnerr0_spr_v120_20261213_experimental.zip、SHA 93a1b595721b4ed77c28f2fc9d64f0ec7ffa8b331689ee1845fb1963a9ee1a32、4715193bytes/36flat。12/14 16:55:55 JST にユーザーが投稿、最初の公開点 1673.35（公開の2枠は ①LCR ②LC のまま、SPR は枠に入れていない）。

2026-12 LCD（LCR＋上昇の遅れ60秒＝LC＋HG＋HR＋遅れ）: 探索660 superior（M +.0381）・独立追試880 superior（M +.0267、速攻型 68→97勝/160）、v1.2.0実ZIP7戦合格、learnerr0_lcd_v120_20261213_experimental.zip、SHA 331fbedbddeff978c1540eb25d78f44fbedb69c171d633eb58e1cce57a6bdf9f、4699920bytes/35flat。公開比較・提出枠の候補（ユーザー判断）。競技投稿は未実施（投稿はユーザー）。※ export.py が書いた行は LCR の数字のまま（写したときの残り）だったので、12/15 に手で LCD の数字へ直した。

2026-12-16 公開パッチ回収で、ユーザーが12/15に枠②を SPR → LCD（learnerr0_lcd_v120_20261213_experimental.zip）へ替えたことを確認（投稿時刻は未照合）。公開の2枠は ①LCR ②LCD。
