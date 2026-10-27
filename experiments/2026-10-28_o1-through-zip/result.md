# O1学習接続の実装・実行停止とR0 ZIP出力（2026-10-28）

提出用ZIP `learnerr0_e30_20261028_ready.zip` をsubmissionsとDesktopへ出力した。
4,538,975bytes/flat13/CRC/全member SHA/必須4関数を確認。
ZIP SHA: `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`。
10月24日・27日のR0 readyと全bytes同一。実ZIP CPU/offline7戦の全原票と保存4セル・環境・SHAを再監査して継承した。
新しいO1重みを採用したZIPではなく、既選択R0の継続版。SIGNATE投稿は行っていない。

## 実装と検証範囲

src/terminal_teacher.pyは全10Fighter・初期/残弾・発射・Hitから公式S/Uを再計算し、
元episode/計測票を残してoutcomeだけをO1へ接続する。Ctrainは元episodeを返す。
密報酬actor係数1/gamma.997/record_hidden_in=falseと元train/ReplayBuffer/Generator/Environmentを維持。
旧B26初回rewards未定義補正は検証済みASTを継承した。
GPU固定batch検査は最初の実Trainer batchとreplayの対応を監査し、4実episodeの終局windowから
対照/候補を再構成、元controlの損失/勾配/Adam一致と密報酬系不変を要求するコードを準備した。
軽量5件（終局9分岐等を含む）/99ソース・設定一致/12セル構文を確認。
NumPy→torch変換欠落は静的発見・修正し、元Trainer同式の両batch適用をASTで検査した。
**実GPU固定batch検査・教師値の実学習接続・疎通完走は未確認**。

## 実行結果と停止理由

453/455の共通Inputは完了、454/456 GPUは環境検査でエラー。
環境検査helperが移設済みmanifestを旧OUT/distribution.jsonで読み、FileNotFoundErrorとなった。
両版ともepisode/optimizer記録なし、対戦0・更新0。旧版のNumPy変換検査には未到達。
ライブラリのインストール成功をGPU疎通成功や提出互換性の保証にしない。

300秒無応答で456へ再投入した際、キュー中454を一覧がenableGpu=false/version0、quotaが予約0と返し、
事前判定が旧版のGPU予約を数え損ねた。旧2版最大7200秒＋将来本学習25200秒＝32400秒は8h予約を超える。
根拠はbudget_guard_incident.json。実使用の8h超過を観測したものではないが、先予約ルールに反するため
RULESに従いSTOP_NEW_POSTS.jsonでprepare/pushを両方禁止した。拒否はAPIアクセス前の軽量検査で確認済み。
本学習・CPU性能・採用は停止。8hの引上げや短縮学習、疎通重みの提出は行っていない。

## 全回収と残課題

4保存版の全46原票1,437,867bytes、実4セル/metadata/Input/全SHA/出力一覧coverageを独立再監査合格。
API申告GPU使用791.355秒（約13分11秒）/8h。保持は承認10GiB内、全工程予約9.047465GiBを維持、
付帯記録36,727,830bytes/64MiB（最終追記前）を確認。旧CPU再試行80/128MiBを維持した。
30秒制御/60秒GET/SSE/無応答原本を維持し、旧版を含む全終端・回収後に監視/caffeinateを終了した。

再開にはキュー中のローカルPOST台帳・pull metadataを含めるGPU予約集計と回帰、
環境検査のRUNTIME入力/OUT出力の明示分離、固定batchと両群4完走/32更新の実GPU検査が必要。
その後の各3h本学習、資源30診断、3者780性能比較・採否ゲートは未実行。
現在のSTOPは維持し、自動再開しない。

公開パッチ回収は ../2026-10-28_public-r0-rcap/result.md に記録。
ready1552.8153172157859/Rcap1551.2538335946458、掲載10件はready10敗/Rcap2勝7敗1分、全20件error=false。
相手/seed/サーバーZIP不明のため固定比較へ加算せず、R0維持。
