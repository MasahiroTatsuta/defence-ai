# AGENTS.md — 第5回 空戦AIチャレンジ オープン部門

このリポジトリ全体に適用するCodexの作業指示。ユーザーへの説明・記録は日本語を基本とし、
初心者が判断できるよう、変更の目的・検証結果・未確認事項を具体的に説明する。

## 次のプロンプトのモデル指定（ユーザー指定、2026-09-23）

- 今後の最終回答の末尾に、次の作業に推奨するモデル名とreasoning effortを必ず明記する。
  形式は「次回推奨：<モデル名> ／ effort: <値>（次の作業の短い説明）」。
- 次の作業の難しさ・検証範囲に応じて選び、必要なら理由を一文で添える。
  利用可能なモデル・対応effortを確認し、モデルを実際に変更したと誤認させない。
- ユーザーがモデル選定だけを依頼して停止を指定した場合、本作業を開始せず設定を示して終了する。
- 2026-11-16ユーザー報告：Fable 5.2は11/16までで使えなくなる。11/17以降の次回推奨にはFableを書かず、設計が要る作業もOpus 5.5（effort high以上）を推奨する。S2は設計・判定式・判断部分の実装まで固定済みなので、以後は[手順書](experiments/2026-11-16_s2-design/runbook.md)どおりに進め、設計を作り直さない。

## セッション開始時に読むもの

### 使用枠に応じる運用（ユーザー更新、2026-11-11）

- ユーザー「指定内容はASTRA使っていないので白紙にして作業を続けて」により、Solでの作業では残20%/15%による自主休止とquota reset後の自動再開を解除する。
- 並列モデル呼出しは行わず、単一モデルで研究を進める。正常待機の監視・回収は低負荷scriptへ任せる。
- 実験のGPU/保持/期限・公式制限・全回収/独立検査の条件は維持する。
- 以前の使用枠運用の原記録は研究の`RESUME.md`とgit履歴へ保持する。

別エージェント/Claude Codeへ移行する場合は [docs/AGENT_TRANSFER.md](docs/AGENT_TRANSFER.md) も参照。
`docs/HANDOFF.md` は2026-11-10に短い現在地へ整理し、以前の全文を `docs/HANDOFF_HISTORY_20261110.md` に保持した。

1. [docs/HANDOFF.md](docs/HANDOFF.md) — 現在地、測定の作法、次の候補。
2. [docs/RULES.md](docs/RULES.md) — 必須ルール。必ず読んで守る。
3. [docs/decision_log.md](docs/decision_log.md) — 最新の記録と、今回の作業に関係する過去の判断・失敗。
4. 実行する場合は [kaggle_nb/notebooks/notebook_cells.md](kaggle_nb/notebooks/notebook_cells.md)。

背景・配布物・環境仕様の詳細は [docs/project_context.md](docs/project_context.md) にある
（旧 `CLAUDE.md` から移行）。`CLAUDE.md` と `.claude/RULES.md` は互換入口。
新しい実測・実装と古い説明が食い違う場合は日付とコードを照合し、訂正された最新記録を優先する。
`docs/strategy_current.md` は2026-09-12のスナップショットで、現行の数値ではない。
コードの過去の設計コメントと、`args.json` / `config.json` の実際の値も区別する。

## G1期限内性能票の現在地（2026-11-13）

- [新正本](experiments/2026-11-13_g1-deadline-performance/design.md)。新資源実測×1.5では、探索160＋独立360の仕事量だけでも理想3並列で23.8965h、固定費等込みはさらに長く、元期限に入らない。G1採用条件を短縮せず、探索160→全回収/独立監査→同一R0最終出力の17h票を設計した。有望でも追試未実施としてR0を維持する。後半の実行/POSTは0。
- 元期限2026-11-14T02:57:41.860551+00:00を維持。準備開始の最終時刻は11/13 09:57:41 UTC（18:57:41 JST）。`admission.py`で準備前の全17hを現在時計に照合する。Notebook/監視/統計/全回収の新凍結接続、変更分seed閉鎖、fresh Input/live枠確認等が未了でlaunch_ready=false。既存G1 Agent/315tensor/160カード/85seed予約/採否式不変。
- 設計8MiBのみ発効し現在16479458033bytes/16GiB。後半448MiB提案を足しても16949220081bytes（余白230649103bytes）、旧320MiB/492MiB精算案は変更・流用しない。Source/CPU retry各1回は消費済みで追加retry0、新GPU/学習0。300秒無応答も予算を優先して再POSTせず、全回収とR0終了へ進む。以下の保持額は各完了時点の原記録。

## G1 native・資源診断の現在地（2026-11-13）

- [正本](experiments/2026-11-13_g1-native-resource/result.md)。Source655/Agent/315テンソル/閾値/seedを固定してnative12＋資源20の主32戦を完了、全796原票27439844bytesを独立検査。実完走34戦の旧不揃いR0単独2戦は主集計から除外し、主32/全実試合error0。実INTERCEPT262、guard自身MWS25で元R0を優先、担当不一致/複数介入0。最大公式行動.799682秒/生成初回.818710秒/RSS1092640768bytes。
- 663/664/665/666の失敗原票とコード/POST lockを保持。型誤認/C0 helper同梱漏れは計測・接続側、665は管理用グループ誤起動で実対戦0。完走済みの対だけを別票で確定し、1CPU retry/4戦（重複実試合2）と未着手分の通常継続で完了した。Source/Agent/比較条件・3秒7.5GiBは不変。現在はcompletion.json/watch_final_state.jsonを優先し、完了controllerを再起動しない。
- 前半320MiB内と、別の最新公開パッチ回収4MiBで全保持16471069425bytes/16GiB。GPU旧込み73986.009秒/22h・元絶対期限不変、新GPU/学習/競技投稿0。全67h工程と492MiB精算案は未発効。性能改善/実ZIP7/採用は未確認で、提出は同一R0を維持する。次は新資源実測を用いる全工程予算の再予測。
- 最新公開11/12 readyは1621.3889847419027、掲載4勝6敗/error0を回収済み。手元は旧readyと同一R0。サーバーZIP/相手/seed等未照合、G1未投稿、固定CPU性能標本へ合算しない。[公開パッチ](experiments/2026-11-13_public-latest-patch/result.md)。

## G1実装・Source・seedの現在地（2026-11-13）

- [今回の正本](experiments/2026-11-13_g1-source/result.md)。G1 Agent/Source655 v1/新85seed完全監査・559カード対応まで完了。R0他12ファイル/315テンソル/Policy/NN不変。実native型のCPU契約528条件/48入力と両側128保存入力×通常/計測の厳密再生に合格したが、Source時点で未確認だったlive対戦/実迎撃/公式制限は上記後段で確認した。性能/実ZIP7は未確認で提出は既存R0を維持する。
- 初回654の失敗原票/凍結Sourceは保持。Source retry1は消費済み、native CPU retry1予約。前半320MiBだけ発効し全保持16466875121bytes/16GiB、旧GPU73986.009秒/22h/元絶対期限は不変。全67hの性能工程と492MiB精算案は未発効。
- Source時点の[native接続条件](experiments/2026-11-13_g1-source/native_next.md)を読み、残時計/予算/Input/live枠を再確認してnative12→資源20を新しい凍結計測Notebookへ接続する。完了済みSource controllerを再起動せず、G1 SourceのAgent bytesを変えない。未解放の85seedも別案へ再利用しない。正常監視は最小scriptだけを維持する。

## 配布v1.2.0の回収と今後の課題（2026-11-05）

- 同日追加：新版固定重み比較の設計を `experiments/2026-11-05_v120-performance-design/` に固定した。R0/Ctrain/Pmix、native12＋資源30＋探索240＋独立追試540＋実ZIP7で最大829戦/試験99job＋Source公開1件。Ctrain/Pmixの2候補を探索のHolm補正で選抜し、両相手B26/A25・両対照への正2SEと独立追試を要求する。GPU追加0、保持案17,152,643,825bytes/16GiB、全体192h。予算再配分は未発効・旧票は変更しない。新Source/厳密replay中立性監査器・全seed監査/実予約・live枠/Input確認・資源再予測が未了でlaunch_ready=false、実行/POST0。[設計](experiments/2026-11-05_v120-performance-design/design.md)。

- 同日追加：専用v1.2.0 InputでCPU診断7戦（R0実ZIP4・基準3）と隔離影響診断を全回収・独立検査して完了。公式行動最大0.379831秒、生成＋初回0.422864秒、RSS0.863049GiB、採用7戦error0。nativeで降下旋回の左右差解消、同seedでIRST元順序変動、今回R0の行置換logits差0、Agent getCRS/getCRSes拒否を確認。長期hidden・新版性能は未確認。次は新版内の固定重み性能比較を設計し、旧版標本を足さない。共有dist/Agent/重み/ZIP・旧Inputは変更せず、新GPU/学習/競技投稿0。[実測結果](experiments/2026-11-05_v120-cpu-impact/result.md)。

- Pmixの最終ZIPまでの工程は同日完了した。資源30/探索B26 120戦error0、改善gate未達でR0を維持し `learnerr0_e30_20261105_ready.zip` をsubmissions/Desktopへ保存。検証はv1.1.0限定、同一bytesの既存実ZIP7戦を再監査継承した。正本は [完了結果](experiments/2026-11-04_pmix-cpu-plan/result.md)。新実行は終了し、旧494/495だけ受付不明の別監視を継続する。

- ユーザー指定で `zip_data/simulator_dist_v1.2.0.zip` を回収・静的監査した。SHAは `5dbb73bb23f0e54cb33da6b42d5986ce13f72b64c60dc913581b1e9b18fff4bc`。稼働中のPmix Source/CPU比較・Kaggle Inputはv1.1.0のまま固定し、途中で切り替えない。
- v1.2.0ではオープン機体の降下旋回の左右差修正もある。これはv1.1.0暫定告知のユース旋回差とは別で、R0/Ctrain/Pmixの `fromDirAndVel` / `dstDir` に直接関係する。IRST UUID順序変更（同seedでも実行ごとに順序が変わる）、Agentの座標系経由取得制限も移行時に確認する。
- Linuxは同じpackage版・ファイル名の2wheelのnative bytesが更新された。版文字列だけで新旧を判定しない。別Input/SHA固定→CPU/offline疎通・公式制限→降下旋回/IRST反復診断→新版内の固定重み比較を今後の課題とし、必要な再学習は測定後に判断する。旧新版標本は合算せず、旧版ZIP検査を新版互換性の保証に使わない。
- 差分・保持配分は [静的監査結果](experiments/2026-11-05_simulator-v1.2.0-audit/result.md)。当初は回収だけで、その後の専用CPU実測は上記追記を優先する。共有環境の移行はまだ行っていない。

## 次のO1研究の保持上限（ユーザー承認、2026-10-27）

- 2026-11-02追加：Pmix GPU2全工程の22時間・保持16 GiBへの上限変更について、具体的な上限を尋ねた直後のユーザー回答「買えてよし」を承認として記録する。正本は `experiments/2026-11-02_pmix-live-backend/approval.json` と `budget.json`。従来の13時間・10 GiBの原本や既消費を変更せず、旧版全回収・seed・Input固定・実行枠・独立検査の条件も維持する。

- 次のO1研究だけ、既存原本を含む実験記録の論理保持上限を10 GiBに変更する。
  全工程の保守予約は当初9.047465 GiB。2026-10-29の予算再設計でmetadataを128MiBへ増やし、
  9.109965 GiBへ更新（10GiB上限・GPU全8hを維持）。新予算票は
  `experiments/2026-10-29_o1-main/full_pipeline_budget.json`。旧実験の5 GiB条件・完了票は変更しない。
  承認記録は `experiments/2026-10-27_o1-measurement-first/approval.json`。
- 容量承認によってnative中立性・新seed監査・実行枠/Input版・GPU残枠などの段階条件を省略しない。
  固定R0の通常／計測の最初1対を全回収・検査してから残りへ進む。

## O1_raw再開のGPU上限（ユーザー承認、2026-10-29）

- 「GPU上限の変更やSourceの公開・起動モヤって」に基づき、直前提案の累計13時間（46800秒）への変更と、新Source公開・初回GPU疎通の起動を承認済みとして扱う。
- 承認票は `experiments/2026-10-29_o1-raw-live/approval.json`。旧失敗を含む13338.334秒と旧quota起点を継承し、旧8時間記録・STOP・原本は書き換えない。
- 疎通予約4500秒、本学習将来24400秒、検査限定再試行1800秒を同時予約する。初回予約上界44038.334秒、余白2761.666秒。検査条件を落とさず時間が足りなければ停止する。
- 保持10GiB・公式制限・各4完走32更新・新Source/seed監査・全API回収と独立検査を維持する。定期モデル起床は禁止のまま。

- 2026-10-29追加：「検証済みSourceから本学習への接続」により、Source475/疎通476を固定したCtrain/O1_raw各3hの本学習と全回収・独立検査を承認済み。正本は `experiments/2026-10-29_o1-raw-main/`。GPU累計13h/保持10GiB/旧失敗消費を継承し、旧Source・STOPは変更しない。

- 2026-10-29追加：「しばらく出かけるので、可能なら最終zip作成までぶっ通しで回して下さい」により、既存raw main477から全回収/独立検査→CPU資源30→固定探索240→通過時追試540→実ZIP7→選択ZIP/Desktop保存まで継続する。正本は `experiments/2026-10-29_o1-raw-cpu-plan/`。10GiB内でmetadataを256MiBへ再配分（全保持予約9,799,287,801bytes）、GPU累計13hは不変。定期モデル起床をせず、各段階はスクリプト内で自動処理。新しい未解決エラー/全工程完了だけモデルへ通知。既定ゲート未達ならR0を選び、競技投稿/チェック操作は行わない。

## Kaggleの並列利用枠（ユーザー補足、2026-10-29）

- 2026-11-04追加：ユーザー「あなたが別IDで自動上げ直し」「今kaggleはNo Active Events」に基づき、受付不明の旧CPU Source494/495を独立監視へ委譲し、検証済みSource497から新IDのGPU実行を再開する。旧原本・POST lockを保持し、旧版を終端/回収済みと偽らない。正本は `experiments/2026-11-02_pmix-live-backend/fresh_id_restart.json`。同時点のユーザーによる空き枠確認とAPI一覧・GPU使用/予約0を固定し、版/実行時刻の変わった行や追加匿名行にはその確認を流用しない。新GPU初回の全回収・独立検査、累計22h/保持16GiB、固定seed/Source/比較条件は維持する。

- サービス枠はCPU最大5件、GPU最大2件。必要時の並行実行は許可済み。実際の空き枠はPOST前に確認する。
- 実験で事前固定した同一GPU/同時数/seed/予算/先行全回収ゲートは別条件として維持する。今回のraw CPUは先頭完全3方式ブロックの回収後に最大5並列、raw学習は同一GPU UUIDの両群比較としてGPU同時1件を保持する。

## Kaggle実行時の連続監視（ユーザー指定、2026-10-17）

- 2026-10-29追加（「もっと省エネで」「今後は定期確認のモデル呼出しをしない」）：
  今後の監視では定期確認を目的とするモデル呼出しを行わない。正常待機中はタイマーでモデルを起こさず、
  スクリプトのイベント待ちを使う。自動で後続へ進める段階完了・試合完了はスクリプト内で処理し、
  モデルを起こすのは全工程完了・未解決の新規エラー・判断や修正が必要な状態に限る。
  30〜60秒の監視/API/SSE/300秒検出と全回収はスクリプトが継続し、モデルの定期確認と混同しない。
- 2026-10-27追加：監視はできるだけ省エネで行い、AI使用量・トークン消費を抑える。
  定期的なAPI照会・SSE受信・死活確認・300秒無応答検出・回収は低負荷スクリプトへ任せ、
  Codexへの通知は完了・新しいエラー・対応が必要な状態変化に絞る。
  変化のない定期報告、同じログ・資料の再読、状態確認だけのモデル呼出しを可能な限り避ける。
  正常な待機中は差分だけを保持し、通知可能な環境ではイベントを待つ。
  省エネを理由に無応答対応・終了までの監視・全出力回収・独立検査を省略せず、
  スクリプト監視のみの場合とCodex自身も対応中の場合は区別して記録する。
- 2026-10-20追加：監視は最低限にする。変化のない定期報告を省き、モデルへ渡す内容は
  完了・新しいエラー・対応が必要な状態変化に絞る。低負荷の監視・無応答検出・全回収は継続する。
- 2026-10-20追加：起動要求から、または最後に届いた保存版ログ・進捗応答から300秒以上
  新しい応答がなければ、同条件で再アップロードする。APIの`running`や監視側のポーリング成功は
  応答としてタイマーを戻さない。`kaggle_nb/response_watch.py`で30秒間隔に検出する。
  ユーザーの再指示・手動停止の完了を待つことを再アップロードの必須条件にしない。
  旧版の保存版・POST lock・無応答時点の監視原本を残し、停止できない旧版も終端・全回収まで
  監視する。実行枠・GPU枠・事前予算に抵触する場合は緩めず理由と再開先を記録する。
  終了済みの版は再アップロードせず回収へ進み、失敗・途中試合を成功へ加算しない。
- 今後のKaggle実行は、起動・終了・全出力回収・検査までの連続監視を一組の作業とする。
  起動報告だけでターンを終了せず、同じセッションで必要なエラー修正と再実行まで継続する。
- 待機は30〜60秒間隔の低負荷スクリプトを使い、出力は状態変化・新しいエラー・完了時を中心に読む。
  変更のないログや全資料を繰り返しモデルへ渡さず、トークン消費を抑える。
- `running`だけで実処理開始を断定しない。可能なら`kaggle_nb/follow_logs.py`で保存版のSSEログを
  併用し、OUT時刻・開始行から実開始と段階を確認する。接続timeoutは対戦timeoutと区別する。
- エラー時は失敗原本・保存版・POST lockを確保し、原因を特定して必要な回帰検査を追加する。
  許可済み範囲の修正・同条件の再実行は、ユーザーの再指示を待たずに行う。
- seed・比較条件・重み・採否境界・評価制限をエラー回避のために緩めない。
  初回の回収検査に合格してから後続を開始し、欠損や失敗試合を成功へ加算しない。
- スクリプトによる状態監視と、Codex自身による原因調査・コード修正を区別する。
  セッション中断などで対応を継続できない場合は、監視の実際の状態と再開先を記録して明示する。

## 必須ルールの要点

- Agentロジック・報酬・依存関係など大きな変更の前に、変更前の状態をコミットで保存する。
  最初に `git status --short` を確認し、既存のユーザー変更を取り消さない。
- APIトークン等は環境変数・gitignore対象の `.env`・Kaggle Secrets 等で扱う。
  コード、ログ、出力、コミットに実値を含めない。`.env.example` はプレースホルダのみ。
- 評価環境のバージョンと制約を守る。ローカルの軽量テストは提出互換性の保証ではない。
- プロジェクトは `~/dev/defence-ai` に置く。iCloud同期対象のDesktop/Documentsへ移さない。
  提出用zip単体をDesktopへコピーする既存運用は [submissions/README.md](submissions/README.md) に従う。

## v1.1.0暫定ルール（2026-10-29受領）

- 自機/味方の観測（センサ・データリンク）と公開情報だけをAgent判断へ使う。敵機/敵ミサイル/敵Agentの観測外情報や内部オブジェクトの参照・変更は禁止。IRST元順序によるID識別・味方航跡照合をしない。学習結果の順序感度は提示告知では違反としない。
- 第3項の旋回差はユース部門。新配布へ移るときは版を固定して互換・CPU/offline・必要な性能再検査を行い、旧新版標本を混ぜない。
- 実ZIPとSourceの監査・学習環境側の終局得点計測の未確認範囲は `experiments/2026-10-29_v110-interim-rule-audit/result.md`。提出Agentの入力と外部計測を区別し、運営の適合認定や学習環境への例外許可を得たとは主張しない。

## プロジェクトの目的と現在地（2026-09-14の記録）

**2026-09-15更新**: H4の改善を初回・独立追試で確認し、次回以降の比較基準に採用。
H4累計400戦の平均0.6101・勝率74.75%、旧RuleBasedV1は同時期400戦で0.4759。
800戦すべてエラー0。確定版は `experiments/2026-09-15_h4-confirmation/recovered/`
`h4_confirm_20260915T051504Z_c189c9/B_h4/` の5ファイル。
`Agents/RuleBasedV1` は旧版再現用として保持し、上書きしない。
2026-09-16回収：経由点省略は各200戦でH4 0.6038対0.5107（差-4.30 SE、エラー0）となり不採用。
保存版26回収：初期位置側への割当も各200戦でH4 0.6194対0.5610（差-2.74 SE、エラー0）となり不採用。
2026-09-17保存版27回収：夜間600戦＋疎通6戦、エラー0、5時間45分で正常終了。
H4 0.61356、全機迂回0.22371、中央守備0.54146。2案とも不採用、H4を維持。
H4はBenchMark相手累計1,000戦平均0.61139・勝率75.3%。CPU検証全体が完了したとは扱わない。
2026-09-18保存版28回収：相手変更600戦＋疎通6戦、エラー0、4時間32分で正常終了。
H4対BenchMark 0.62015、対旧V1 0.55253、同型戦0.50139。陣営差・同型戦診断フラグなし。
保存版30でGPU疎通成功：37分14秒、2 epoch、更新2,533回、14試合、保存重みCPU読込み成功。
2026-09-21 defence-ai2保存版2でCPU疎通8戦完走・エラー0。24分10秒、行動最大2.43秒、最大RSS0.66 GiB。
学習モデルは0勝7敗1分。次はGPU学習を延ばす段階。性能・オフライン提出検査は残る。詳細はHANDOFFを参照。
2026-09-22 defence-ai2保存版4の6時間GPU学習を回収。50 epoch・38,126更新・206試合、全体6時間17分。
最終Learner-50の有限値/CPUロード検査成功。次はこの重みのCPU対戦評価。性能改善はまだ未確認。
2026-09-22 CPU比較セル準備: kaggle_nb/notebooks/cpu_duration_eval.ipynb。長短2重み×2相手×赤青、計80戦。
新規Notebookにsimulator Datasetとdefence-ai2保存版4/defence-ai保存版30 OutputをInput追加。全体8時間。実対戦未実行。
2026-09-22 defence-ai3保存版1で上記80戦回収・エラー0、3時間32分。Learner-50はBenchMark平均0.59919、H4平均0.55957。
短時間重みとの差3.59 SE/3.12 SE。探索で改善、H4より強いとは未確定。次は固定重みのCPU独立追試。
H4対BenchMark累計1,200戦平均0.61285・勝率75.5%。CPUでの学習モデル評価・提出条件検査は残る。
残作業と根拠は `docs/CPU_VALIDATION_STATUS.md`。Ray2.46.0指定はGPU版の一時requirementsへ同梱する。
以下の0.4862等はH4導入前の記録。

- ASRCAISim1 v2.0.1を使う空戦シミュレーション競技。目標は上位10位と創意工夫レポートの提出。
  2026-10-27確認の[主催者案内](https://www.mod.go.jp/atla/kousouken/aichall_the5th.html)では
  開催期間が2026-12-18まで2週間延長。旧投稿締切の記録は2026-12-04 23:59であり、
  SIGNATE上の新しい投稿締切時刻・部門別日程は未照合。最終評価の旧記録はランキング50%・レポート50%。
- 開発対象は `Agents/RuleBasedV1`。現行は500戦の平均スコア **0.4862**、
  BenchMark同士は200戦で **0.4931**。実質互角であり、単発の0.528を現在の実力と扱わない。
- 現行設定は `cruiseAltIndex=5` / `evadeAltIndex=5`（18,000m指定）、
  `weaveDeg=0`、`evadeOffsetDeg=180`、`breakThreshold=0.05`。
  完全な設定は `Agents/RuleBasedV1/args.json` / `config.json` を読む。
- 単純なパラメータ掃引は打ち止めという判断。次は構造変更の仮説検証またはRLへの移行。
  未実装候補は `docs/HANDOFF.md` / `docs/deepresearch_bvr_tactics.md` にある。
- Phase1/2は実施済みだが、旧学習環境のバージョン逸脱と周回条件の不一致が判明したため再学習前提。
  RL再開前にKaggle Dataset `masahirotatsuta/asrc-simulator-dist` の更新状況を確認し、
  新配布の `dist/linux/`（`ray[default,tune,rllib]==2.46.0` 指定を含む）を使う。
  配布更新で評価用wheel・ミッション・BenchMarkは不変だったという記録があり、既存の対戦測定は有効。
- 投稿機能の開放状況やクラウド利用枠は記録時点の情報。外部サービスを実際に使う際に再確認する。

## コードの役割

| 場所 | 役割 |
|---|---|
| `Agents/RuleBasedV1/__init__.py` | `RoleBasedPolicy` の判断と提出必須4関数 |
| `Agents/RuleBasedV1/agent.py` | 観測・行動空間、シミュレータへの制御出力 |
| `Agents/RuleBasedV1/args.json` / `config.json` | 方策パラメータ / 行動テーブル・モデル設定 |
| `Agents/MyAgent` / `Agents/BenchMark` | 配布の提出サンプル / 比較相手。開発中のRuleBasedV1と混同しない |
| `src/fight.py` / `src/validator.py` | 評価・計測の実体。配布物にプロジェクト独自修正がある |
| `kaggle_nb/` | 環境構築・対戦評価・掃引・診断・結果回収 |
| `tutorial/` | 初級セミナー教材（SimpleAgent・RLAgent・報酬） |
| `simulator/` | 配布ソース・HandyRL等。独自修正があるため新版で一括上書きしない |
| `experiments/` / `checkpoints/` / `submissions/` | 実験記録 / 重み / 提出物。それぞれのREADMEに従う |

## 実行環境と確認コマンド

ローカルはIntel Mac・8GB RAM・GPUなし。macOS版ASRCAISim1 wheelはarm64専用で使えない。
**ローカルでrayを起動しない。スモークテストもKaggleで行う。**
ローカルでは編集、Policyの軽量テスト、ログ解析を行う。

```bash
# リポジトリルートで実行。ASRCAISim1をスタブする軽量テスト
.venv/bin/python tests/test_rulebased_v1_policy.py
```

対戦評価はKaggle CPU、RL学習はKaggle（GPUを使う本番学習を含む）。
Notebookの既存セル一式はCPU評価用なので、学習手順と混同しない。
Dockerは必要時の予備手段。`defence-ai-cpu:latest` は2026-09-07に削除された記録がある。
再構築する場合は `dockerfiles/Dockerfile.cpu` と `dist/linux` を使用し、
コンテナ内では `python3` ではなく `python` を使う。CPU 2コア・メモリ3〜4GBに抑える。

```bash
# Kaggle専用。リポジトリルートで実行
bash kaggle_nb/setup.sh validate
/tmp/venv310/bin/python tests/test_rulebased_v1_policy.py
/tmp/venv310/bin/python validate.py --myagent-module-path Agents/RuleBasedV1 --num-validation 1 --make-log 0
```

Kaggleの詳細な評価・掃引・結果回収手順はNotebookセルの正本を使う。
`--myagent-module-path` 等はCWDからの相対パス。`run_matches.py` の `--num N` は
陣営ごとN戦、合計2N戦。学習環境は `setup.sh train` を使う。

評価仕様: Python 3.10 / tensorflow 2.13.0 / torch 2.7.0 / scikit-learn 1.6.1 /
lightgbm 4.5.0 / pandas 2.1.4 / timeout-decorator 0.5.0 / opencv-python-headless 4.11.0.86。
vCPU 4・メモリ16GB・GPUなし・オフライン。行動出力3秒以内、実行時メモリ7.5GB、提出zip 64MB以内。
`validate.py` の `--time-out 3.0` / `--memory-limit 7.5` は変更しない。

## 実験と検証の進め方

- 対戦に関わるコードを変更したら、軽量テスト → Kaggleで1戦完走 → 両陣営で多数戦、の順に確認。
  文書だけの変更ではリンク・差分・参照の整合性を確認する。
- 強さの比較は**平均スコアと標準誤差（SE）**。1試合の観察は診断用。
  差が **2 SE未満なら採用しない**。測定を増やし、エラー試合数も必ず確認する。
- 値が動かない場合は、観測分布と行動テーブルの上限・下限を確認する。
  既存の行動空間の範囲外を指定しても効果を試したことにはならない。
- 掃引用モジュール名は `run_sweep.py` の `sanitize()` を通す。
  エラー・欠損・NaNを成功や採用根拠に変換しない。
- Kaggle出力の回収は `fetch_kernel.py` を使う（既存CLIで認証失敗の実績）。
  APIはSave Versionした出力を返すため、実行版・内容・ハッシュで結果の新しさを確認する。
- 実験の設定・結果・環境・対応重みを `experiments/<日付>_<実験名>/` に記録。
  判断理由は `docs/decision_log.md`、引き継ぎ状況は `docs/HANDOFF.md` を更新する。
- `zip_data/`・`dist/`・重み・提出zipはGit対象外。提出は必須4関数と関連ファイルを
  zip直下に置き、サイズと評価環境での完走を確認し、`submissions/log.md` に記録する。
