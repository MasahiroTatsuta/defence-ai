**2026-11-07 v1.2.0 資源30＋探索240を全回収完了・R0維持**: Source531/予約seed/固定カードで270完走error0、Policy replay540回、32版4,356原票482,686,422bytesを全SHA/完全inventory再監査。20 seed赤青対応でPmix−R0はB26−.127070±.049684SE/A25−.146777±.052664SE、Ctrain−R0もB26−.139956±.071058/A25−.144940±.059904。2候補とも4比較/Holm/正2SE/色別禁止不合格、候補なしでR0維持、追試540未起動。資源予算初版のqueue二重計上を原本保持で修正し、1.5倍/非対戦1800秒/queue8h/192h/16GiBを維持。探索予測13.296h/682MB内で実測完了、1件最大3,536,757bytes/4MiB、公式2.122565秒/生成＋初回2.167726秒/RSS約.884GiB。全将来予約17,152,643,825bytes、共有旧失敗34,905,516bytes/128MiB、新GPU/学習/投稿/再POST0。今回監視全終了・live新規0、旧494/495のみ別監視。既存ready ZIP不変、新版実ZIP7は未実行。次はR0実ZIP7か追加学習低下の読取り診断。[結果と予算](../experiments/2026-11-06_v120-resource-performance/result.md) / [独立検証](../experiments/2026-11-06_v120-resource-performance/independent_performance_verification.json)。

**2026-11-06 v1.2.0 資源30・性能接続を開始準備**: Source531/native12/完全seed予約/元192h・全保持16GiBを継承。資源30の先頭H4赤3方式を全回収後だけ残27へ進め、実測条件最大×1.5で全将来の時間/容量・1件4MiB/固定1MiB/非対戦1800秒を確認。通過時だけB26/A25各20seedの探索240へ自動接続し、各相手先頭3方式全回収と全240完備後の固定Holm/2SEを維持。NN計測はInput531から再利用、観測可逆保存/Policy replayを全件実行。軽量14件・既存native12全record復元一致、まだ新対戦/POST0。旧失敗共有34,905,516bytes/128MiB、追加GPU0、CPU新3＋旧未解決2。監視は30秒script、新エラー/完了だけモデルへ通知。[起動・回収の正本](../experiments/2026-11-06_v120-resource-performance/result.md)。

**2026-11-05 新版の性能比較・全工程予算を設計（未起動）**: v1.2.0内のR0/Ctrain/Pmix固定比較を定義。native12（最初R0通常/計測1対全回収）→資源30→B26/A25各20 seed探索240→選抜した1候補だけ別45 seed追試540→選択実ZIP7、最大829戦/試験99job＋Source1。2候補は4比較p最大値にHolm family=.025（初回.0125）、追試は候補固定/全4比較p<=.025・正2SE・色別悪化停止、旧新版/段階/診断の標本非合算。新規CPU最大3＋旧未解決2を保守予約。保持案17,152,643,825bytes/16GiB（余白27,225,359bytes）、GPU追加0/旧消費64,219.225秒継承。閉じた旧CPU/疎通5,386原本212,974,278bytesを再SHA照合し、削除せず未消化枠の再配分を提案、旧予算票/時計は不変。通常上限スケジュール168h＋再試行12h＋待機/回収8h=188h、全体192h。段階基本枠と共通時間枠の台帳を分け、最大job1再試行も段階絶対上限内と検算。84 seed候補の可視設定重複0だが完全監査/実予約は未了、新Source/native replay/lazy model・RNG中立性監査器/live枠/Input/資源最大1.5倍再予測も未了で起動不可。カード・job依存・予算・統計prototypeを固定、合成10件合格、全Kaggle POST/新対戦/学習/ZIP変更0。[設計と条件](../experiments/2026-11-05_v120-performance-design/design.md) / [全工程予算票](../experiments/2026-11-05_v120-performance-design/full_pipeline_budget.json)。

**2026-11-06 v1.2.0 Source531/native12を全回収完了**: 候補84seedを112,180設定原票/ZIP内9,962項目・圧縮payload71・固有Python2,308ソースで照合し実予約。Source531 v1固定後、532初回R0通常/計測1対の全回収から533/534へ進み12完走/error0、同一保存観測/両チーム順序/NN/hidden/全RNGの厳密replay24回合格。公式最大0.917539秒、生成＋初回0.940603秒、RSS0.8751GiB、1件最大3,069,732bytes/8MiB。526の不要psutil依存・530の原票容量超過を修正し、旧成功を含む10版398原票77,671,389bytesを全保持/再監査。全将来予約17,152,643,825bytes/16GiB、再試行共有34,905,516bytes/128MiB、追加GPU/性能加算/投稿0。今回監視全終了、旧494/495の別監視だけ維持。次は資源30接続と最大実測×1.5の予算再予測、探索/追試は未解放。[完了・失敗対応](../experiments/2026-11-06_v120-native-source/result.md) / [独立再監査](../experiments/2026-11-06_v120-native-source/final_independent_verification.json)。

**2026-11-06 v1.2.0 seed監査・native接続準備**: 設定原票112,180件/ZIP内9,962項目、圧縮payload71・Python固有2,308ソースを照合し候補84seedを既知重複0で予約。private Source/native12専用起動・全回収・同一観測/両チーム/RNG/NN/hiddenの厳密replayを接続、stdlib13検査合格。全将来予約17,152,643,825bytes/16GiBを発効、追加GPU0、192hは準備起点から不変。native上界6h20mへの追加80分を未配分4hから拘束。先頭R0通常/計測1対の全回収後だけ残10、資源30/探索/追試は未解放。実測の正本は[作業記録](../experiments/2026-11-06_v120-native-source/result.md)、完了認定はcompletion.json。

**2026-11-05 v1.2.0 CPU疎通・影響診断完了**: ready ZIP公開点1654.8624489140252をユーザー報告として保存（サーバー原票/投稿ID/版未照合）。専用Private Dataset全11SHAとinstalled native17,019ファイルを確認、521先頭1戦全回収後に523残6戦/524隔離診断へ進み、診断7戦（R0実ZIP4・基準3）error0、公式cold最大0.379831秒/生成＋初回0.422864秒/RSS0.863049GiB。旧新版同CPU/同初期物理/同seed各3fresh processで、降下左右高度差最大371.647m→6.37e−12m、IRST元方向順1→3種類/集合1種類、今回R0の行置換logits差0、getCRS/getCRSes拒否と正規経路を実確認。長期hidden・新版性能は未確認で、次は新版内の新seed固定重み比較。版ラベル不具合520とEnv再生成失敗522を全原本保持して修正・再試行、成功へ加算0。全5版213原本1,495,189bytes全回収/独立検査合格、新工程監視/SSE等終了、旧494/495だけ別監視継続。768MiBを旧追試未開始枠内へ配分、保持16GiB/GPU22h・累計64,219.225秒不変、新GPU/学習/ZIP変更/投稿0。共有distと旧Inputは変更しない。[実測と残課題](../experiments/2026-11-05_v120-cpu-impact/result.md)。

**2026-11-05 Pmix全工程完了・R0 ZIP出力**: 本学習→候補公開→資源30→B26探索120→選択ZIP/最終独立監査まで完了。Pmix−R0=−0.002076±0.065850 SE/p=.5124、Pmix−Ctrain=+.013266±.041044/p=.3750（20 seed赤青対応）。両改善gate不合格でR0維持、A25後半/追試/新候補実ZIP7は未実行。新CPU150完走/error0、新CPU/公開版5,173原本211,479,089bytes全回収・独立検査合格。submissions/learnerr0_e30_20261105_ready.zipとDesktop保存、4,538,975bytes/13flat/CRC・全SHA・全bytes一致、従来R0と完全同一SHA62b9283d…77ee13。旧実ZIP7戦を再監査継承（新7戦0）、改善版/競技投稿ではない。検証はv1.1.0限定でv1.2.0互換性未確認。GPU旧継承64,219.225秒/22h、保持16GiBを維持。新工程監視終了。旧494/495受付不明は別扱いで、HTTP502で旧監視が14:12 UTC頃停止していたことを最終確認、23:18 UTCに再接続修正で復旧。間の連続監視は主張せず原本/再開票を保持。次は新版CPU疎通・降下旋回/IRST診断と新版内比較。[完了結果](../experiments/2026-11-04_pmix-cpu-plan/result.md)。

**2026-11-05 配布v1.2.0を回収・影響を課題化（移行未実施）**: simulator_dist_v120.zipをREADME1.2.0と確認しzip_dataへ無変更保存、188,008,972bytes/SHA5dbb73bb…ff4bc。旧配布との全7,187ファイルは同一7,173/変更14/追加削除0、全CRC/SHAと更新6wheelのRECORD独立検査合格。オープン降下旋回左右差はR0/Ctrain/PmixのfromDirAndVel/dstDirに直接関係、IRST UUID順序は同seedでも実行ごとに変動、AgentのgetCRS/getCRSes経路制限、ユース旋回上限も修正。Linux2wheelは同package版・同ファイル名でもnative変更、他7wheel/requirements/mission/配布Agent/fight/学習Python同一。3実候補は角度sort・禁止getter直接呼出しなしだが影響0/新版互換性は未認定。CPU/offline疎通→左右降下旋回/IRST反復→新版内固定重み比較・必要時再学習を今後の課題に固定し、旧新版標本は混ぜない。現在のCPU比較/Input/Sourceはv1.1.0のまま完了まで監視。main全回収済み1GiB予約内をmain256MiB/新版2コピー監査512MiB/余白256MiBへ配分、全保持16GiB/GPU22hと凍結票は不変。[変更・影響・課題](../experiments/2026-11-05_simulator-v1.2.0-audit/result.md)。

**2026-11-05 朝の公開パッチ回収**: Downloads 07:55更新のfallback原票1件2,656bytesを無変更保存し独立検査合格。R0=1509.037315877336、前回比−31.4515077234386。先頭5勝8敗/13件、掲載2勝7敗1分/10件（赤1勝4敗・青1勝3敗1分）、error0、ELIMINATION9/TIMEUP1。先頭差win+1/loss+4を新規5戦とは確定せず、明細と合算0。7敗中6は自軍2機以上、機種・原因未確定。Downloads/SHA/全CSV/Decimal・float/前回原本不変/既存ZIPとDesktopの全bytes・CRC・全メンバーSHA照合合格。サーバーZIP/投稿ID/相手/seed/版は未照合、Rcap新原票なし。固定性能加算0・学習採否条件変更0。今回1MiBも既存metadata余白内（前回込み2MiB）、予算不変。研究資源30全回収・独立検査合格、CPU探索と最終ZIPまでの監視継続。[結果](../experiments/2026-11-05_public-r0-fallback-morning/result.md)。

**2026-11-05 本学習全回収・独立検査完了**: 502/Ctrain=109完走・13,765更新/Learner25、503/Pmix=127完走・14,410更新/Learner30。両群native strict CPU load・実原票/Source/時計/教師/replay/保存セル/main gate合格、全1,608原本79,510,668bytes回収。main_completion.jsonを11/4 16:11 UTC生成。新GPU累計25,098.652秒をログ下限以上で独立精算、旧消費継承64,219.225秒/22h。旧CPU494/495は別監視のまま全回収扱いにしない。固定性能加算0・改善未判定。CPU下流supervisorが受けて候補公開→資源/統計→最終ZIPへ継続。[本学習回収結果](../experiments/2026-11-02_pmix-live-backend/result_main_recovery_20261105.md)。

**2026-11-05 公開パッチ回収**: Downloads 11/4 23:59更新のfallback原票1件2,659bytesを無変更保存し独立検査合格。R0=1540.4888236007746、前回ready30参照比−20.9231872953881（別名・同一投稿未確認）。先頭4勝4敗/8件と掲載2勝8敗/10件は別集合として合算0、赤青各1勝4敗、全error=false/ELIMINATION。8敗中7は自軍2機以上残存、機種や原因は未確定。Downloads/SHA/全CSV/Decimal・float/前回2原本不変/手元ready30・fallback・Desktop全bytes・13メンバーSHA/CRC照合合格、サーバーZIP/投稿ID/相手/seed/版は未照合。Rcap新原票なし、固定性能加算0、R0維持/Pmix実行条件変更0。追加1MiBは既存metadata余白内、全保持16GiB/GPU22hの凍結票は変更せず本学習→ZIP監視継続。[結果](../experiments/2026-11-05_public-r0-fallback-recovery/result.md)。

**2026-11-04 最終ZIPまでの継続を承認・CPU下流を固定**: ユーザー「このまま、最終的なzip出力までお願いします」。新 `experiments/2026-11-04_pmix-cpu-plan/` を旧raw CPU実行器から別名で作成し、R0/Ctrain/Pmix・資源30→B26/A25各20 seedの探索240→通過時だけ別45 seedの追試540→実ZIP7→選択ZIP/submissions+Desktop保存へ接続。各相手で両対照に正の2SE/片側p<=.025を要求、赤青悪化停止、探索追試非合算。失敗時はR0、同一bytes既存実ZIP7戦を再監査継承。新CPU最大3並列として旧CPU未解決2枠を残す。カード810/seed82、8687ファイルと旧2監査・bundle JSONを再検査し既知衝突0、全段階/最終7の合成凍結検査合格。CPU実測前のコード96/データ13をSHA固定し、through-ZIP supervisorをmain全回収待ちで起動。main全検査/精算が通るまでCPU POSTしない。正常時はscript、モデルは完了・新エラーだけイベント待ち。GPU22h/保持16GiB/全工程168h/CPU150hを維持。[実行設計・再開先](../experiments/2026-11-04_pmix-cpu-plan/README.md)。

**2026-11-04 Pmix本学習2群を接続・起動**: 全4群gate/精算/Input票を正式main releaseへ束縛し、502/Ctrain・503/Pmix各v1を自動POST受理、12:50 UTCの実開始OUTを両群SSEで確認。現在GPU/private/指定image/7 InputをGET照合済み。各3h/seed27812000/fresh R0/通常教師/係数1/worker2、両群全lease25760秒をPOST前予約し将来検査1800秒を保持、事前上界69278.046秒/22h。全回収→main独立gate→精算→main_completionまで自動接続。照会中の新着progress時刻を異常扱いした監視不具合を修正し、GPUを止めず監視のみ再開。実mainの完走/独立検査は未確認、性能採用0。再開先 `main_watch.pid` / `main_supervisor.log`。[接続・実行記録](../experiments/2026-11-02_pmix-live-backend/result_main_connection_20261104.md)。

**2026-11-04 初回GPU・追加経路の全回収/独立再検査合格**: 498/Ctrain・499/Pmixの初回合格後、500/501の追加経路まで自動完了。全4群各4完走/32更新/CPU strict読込合格、16試合/128更新、707原本105,225,034 bytesを全SHA再照合。現在APIから全4群gateを再発行比較し一致。新GPU2597.473秒、旧継承込み41718.046秒、将来main25760+検査1800を含む上界69278.046秒/22h。回収中の一時ValueErrorは全回収成功で解消、旧ログは原因箇所未保存のため型のみでは特定不可、今後は秘匿本文を出さず位置を記録するよう改善。GPU監視は未実装の本学習接続で意図通り要対応終了、実行中GPU/未精算GPU0。旧CPU494/495のみ独立監視継続。本学習/性能選抜/採用は未実行。[結果](../experiments/2026-11-02_pmix-live-backend/result_initial_gpu_20261104.md)。

**2026-11-04 新ID自動再開へ変更**: ユーザーが「あなたが別IDで自動上げ直し」「今kaggleはNo Active Events」と明示。旧494/495は既知CPU要求の原本SHAを固定して別scriptへ監視委譲し、回収済みには変換しない。検証済みSource497を正とし新IDのGPU初回2群を予約・起動する経路へ変更。開始時の一覧とGPU quota（使用/予約とも0）を `fresh_id_restart.json` へ保存、同時点の匿名行はユーザーの空き枠確認に基づく基準として記録するが旧CPUとの同一性は主張しない。新しい匿名行や版変更は免除しない。サポート回答を必須とした前回説明は、この新ID再開指示では不要。旧CPUの監視再開先は `detached_cpu_watch.pid`、新経路は `source_watch.pid`。498/Ctrain・499/Pmixを11:20 UTCに各v1で自動POST受理（kernelId 142691177 / 142691180）。499は11:20:39 UTCの実処理開始OUT行をSSEで確認。両群の実開始（498 11:20:52 UTC / 499 11:20:39 UTC）をSSEで確認し、GPU有効/private/指定image/Input497・270・401とDatasetを追加GETで照合済み。新経路の実native/初回全回収はまだ未確認。

**2026-11-04 受付再調査**: 494/495は引き続きstatus 404・pull 403・output 404。対照の存在しないslugはすべて403、完了497は200。所有一覧は457行、匿名非公開2行で494/495と同定不能。status404を終端扱いする根拠は得られず、全回収条件によりGPU未起動。一覧の旧404 cacheと匿名行を空き枠に誤判定し得た不備を修正、回帰検査合格。監視スクリプトは再起動し旧版照会中。本学習自動起動・CPU選抜は未接続。[調査記録](../experiments/2026-11-02_pmix-live-backend/acceptance_inquiry_20261104.md)。本学習原票の独立検査実行器 `run_main_gate.py` を追加し、正式release/7根拠のSHA/提出原本/余分なmain実行/先行4群再監査を照合する候補を合成検査。main正式releaseは未生成で実行不可。受付解消の根拠は取得できず、[Kaggle問い合わせ原稿](../experiments/2026-11-02_pmix-live-backend/kaggle_support_draft.md)を作成（未送信）。

**2026-11-02 追加承認・自動継続**: ユーザー「買えてよし」をGPU累計22時間・保持16 GiBの上限変更として承認。旧消費39120.573秒を維持し、既存検証済みR0のfallback ZIPをsubmissions/Desktopに作成（新学習・新対戦なし）、全保持予約17,033,478,972 bytes。seedを監査・予約し、Source497/旧270/401・C0/B26重み・初期ZIP・Datasetを実APIで照合。監視 `pipeline_supervisor.py` は494/495の全回収後にrelease固定→初回2群→独立gate→精算→経路2群→全4群独立gate→原票とGPU枠の再精算→本学習Input票作成へ自動進行する。現時点で494/495は不明、正式release/初回POST/実GPU検証なし。本学習のNotebook候補・原票監査候補は作成済みだが、自動起動とCPU選抜への接続は未完成で、Input票作成後は要対応停止。各後続工程は合成原票・模擬POSTでの検査であり実GPU検査ではない。[詳細](../experiments/2026-11-02_pmix-gpu2-release/README.md)。

**同日のCPU検査import修正**: Source497用GPUテンプレートv2はCPU検査が `offset_clock` をimportできない問題を発見。自動起動を一時外して旧版監視を維持し、修正版v4を固定、4群の実importをローカル検証。v3生成途中の原本は保持。v4を条件にrelease作成・再POST・gateを更新し、模擬検査後に自動監視へ戻す。本学習1群の3h/16完走/1000更新/epoch3の候補実行器・CPU検査・host raw監査は作成したが、Notebook/正式release/CPU選抜へ未接続。[詳細](../experiments/2026-11-02_pmix-gpu2-release/README.md)。

**2026-11-02 Pmix GPU2 Source497回収、494/495受付不明**: 初回494はHTTPError/GET404、同条件495はHTTP400/GET404。ユーザーはKaggle画面に表示なしと確認。09:47 UTC時点で両status APIは「No runs found for this kernel.」、output404/pull403、存在しない対照slugとは異なる。照会時点の事実として保存し、終端・全回収には変換せず監視継続。496はInput探索誤りで失敗・全回収、修正版497は正常終了、全API出力・セル・設定・Source全SHA独立検査合格。Source SHA `4795a9a72138d883ffadf16f53f6bf9be1b176caa37228a62364e841d705f767`。497用4群template修正版と段階検査を固定。初回2群起動器と2群の中断時予約を実装し模擬検査、seed監査原本再照合と候補票・release候補を作成。正式seed/release/起動計画と実GPU統合検査は未完成、GPU POST・実native未実行。当時はGPU22h/保持16GiB未承認、Source関連を含む案17,022,303,870 bytes。[詳細](../experiments/2026-11-02_pmix-gpu2-release/README.md)。

**2026-11-02 Pmix GPU2・SSE監視backend（前段階）**: 変更前737a2c58。実SSEで旧476の59イベント受信成功、quota新週GPU使用/予約0・提供30hを1回照会。旧研究消費39120.573秒を維持して新週quotaと分離し、GPU同時2件/全leaseを保守計上。GPU2は別UUID許容・同T4/初期物理/seedを照合するsplit候補。疎通計11200秒・本学習計25760秒・検査1800秒を加え旧込み77880.573秒/22h、保持16787422846bytes/16GiB案、未承認。SSE/300秒監視・予約付き再POST/全回収を組込みmock検証。 [詳細](../experiments/2026-11-02_pmix-live-backend/result.md)。

**2026-11-02 Pmix notebook・省エネ監視の部分接続（未完成）**: 変更前b5877199。4群runner/native検査呼出し付き4セルtemplateは先頭停止、後半index4..7をnative時計で検査。30秒scriptの300秒再POST/旧版全回収と、fetch_kernel全output→archive監査を模擬APIで接続検査。実SSE/response_watch・予約POST backend・rate制御・実Kaggle検査は未接続で起動不可、モデル定期起床/実API/新GPU0。1MiB追加で条件付き16652156542bytes/16GiB、GPU72220.573秒/21h案は未承認。 [詳細](../experiments/2026-11-02_pmix-notebook-runner/result.md)。

**2026-11-02 Pmix Notebook・監査の一部接続（未完成）**: 変更前4f909856。固定相手SHAをepisodeへ出力する候補、起動拒否付き4セルpreview、300秒監視の判断関数、archive/episode原票検査の接続を準備。過去476の360原票・固定execution/specでSource参照票の構造誤認を修正し照合成功。正規Notebook実行セル・API/SSE/POST/全旧版回収・実Pmix原票/固定batch独立gateは未実装、監視/新GPU/対戦/公開0。準備32MiBを加え16651107966bytes/16GiB案、GPU72220.573秒/21h案、未承認。 [詳細](../experiments/2026-11-02_pmix-pipeline/result.md)。

**2026-11-02 Pmix native準備の継続（未完成）**: 変更前4cab385e。Pmix独立経路8戦は4件×2、通しindex0..7、別seed27810004..011の既知重複0。4群処理・全保存版一次監査・16件の予備監査を準備、合成原票で改変/重複を拒否。正規Notebook/実原票配線/監視/API回収・独立gateは未実装で起動拒否。旧消費込みGPU72220.573秒/21h案、保持16617553534bytes/16GiB案、未承認。新対戦/GPU/API/公開0。 [現状](../experiments/2026-11-02_pmix-native-prep/result.md)。

**2026-11-02 Pmix候補Sourceの部分接続**: 変更前6e54c9d9。Source475/B26の全SHAから別candidateを作り、H4/C0/B26の割当と固定Policyの動的切替を接続。stdlibで比率・両色・実setAgent・設定差・SHA・改変拒否・起動拒否を確認。4完走ではB26が出ないため別8試合native検証が必要。通常教師両群の専用起動器・API回収と独立gate・追加8試合予算/監視は未実装、候補は起動拒否。GPU/対戦/公開0。旧保持に8MiB追加し9859108403bytes/10GiB。詳細 [部分接続・未了](../experiments/2026-11-02_pmix-source-prep/result.md)。

**2026-11-02 Pmix相手/seed監査と条件付き予算再計算**: A25/B26提出ZIP各13 memberのSHA/CRCをbindingと照合合格。A25は予定上未学習guardだがC0由来で完全未知ではない。候補seed2136個を6674ファイル/ZIP内JSONに照合し既知重複0、未記録RNG非重複は未保証。候補Input128MiBを追加し旧予約込み16323952254bytes/16GiB、GPU旧消費込み69820.573秒/20h、CPU段階計150h/全工程168h案。Source実装・native疎通・実quota/配布版・再監査・新上限承認は未了で起動不可。 [監査・条件付き予算](../experiments/2026-11-02_pmix-audit/result.md)。

**2026-11-02 Pmix診断・比較・予算の設計案**: B26既存40組/120戦を対応CSV化。赤CtrainのR0勝→敗8、敗→勝2、青2/6。通常教師でH4/C0/B26=25/25/50、R0/Ctrain/Pmix、B26・未学習A25候補で探索240→追試540を提案。既存採否・赤青悪化停止・新seed・native中立性を維持。旧保持全予約を継承した新案15.08GiB/16GiB、GPU旧消費込み69820.573秒/20h、完全main再試行なし。CPU期限・相手SHA/seed/実装/実quota未確定、起動不可・未承認。詳細 [設計](../experiments/2026-11-02_pmix-design/design.md)。

**2026-11-02 公開パッチ確認・上位との差を踏まえ次作業を決定**: ready30=1561.4120108961627、Rcap=1512.01923209544、差R0+49.3927788007227。掲載各10明細は4勝6敗/2勝7敗1分、全error0。先頭38/83件と明細は合算せず、ready28→30は別名の参照値として扱う。新2原票5322bytesを無変更保存し、SHA/CSV/Decimal・float/旧原本/手元ZIPを独立照合合格。ユーザー報告の上位1900台/1位2000超に対し約339/439点以上の差。提出R0を保持し、次は追加学習でのR0保持・交戦診断仕様と全工程予算→通常教師Pmix（H4/C0/B26=25/25/50案）の一要因比較を第一候補に決定。公開点から必要学習量を換算せず、未学習相手guard/両対照/赤青禁止/独立追試を維持。GPU残7679.427秒で新3h×2群不足、新研究未起動。今回1MiB追加の保持予約9850719795bytes/10GiB、旧票不変。ready30はsubmissionsで既検査SHA一致、Desktopは今回欠落/再コピー0。新対戦/GPU/API/Agent・重み・ZIP変更/投稿/監視起動0。 [結果](../experiments/2026-11-02_public-ready30-rcap-review/result.md) / [次の具体的作業](../experiments/2026-11-02_public-ready30-rcap-review/next_work.md)。

**2026-10-30 O1不採用の原因候補・次の改善順を既存原票で分析（追加実行0）**: 新120戦と本学習262試合を読取り診断。Ctrainも赤−R0 −0.176412±0.079313SE（事後−2.22SE）、O1赤−R0 −0.229235±0.072296SE、O1−Ctrain赤−0.052823±0.087989SEで教師単独原因を確定しない。学習相手H4/C0×陣営は均等、B26未学習、実|U|>1は両群0。O1全130の終局教師絶対値は旧勝敗より小さく平均0.55950、勾配比への換算は不可。赤120秒護衛距離R0/Ctrain/O1=71.25/61.49/57.99km、初弾228.15/237.60/257.55秒、敵護衛指定Shot0は2/8/7件（各20）。護衛へ寄せる一律修正を支持せず、攻防配分/交戦成立を優先。全敗戦で護衛非生存、O1赤13敗中12で戦闘機2機以上残存。最初の護衛Hitを一律致命弾とは呼ばない。1779入力SHA・120原イベント/120秒配置・9対応差Decimalを別経路検算合格。次はR0保持診断/予算再設計→通常教師のPmix（H4/C0/B26=25/25/50案）一要因比較、低LR/O1係数は別仮説。1学習seed/事後診断で因果・汎化未確定。現GPU残7679.427秒では新3h×2組不足、新研究未起動。解析8MiB追加の保守予約9,849,671,219bytes/10GiB、旧票原本不変。新対戦/GPU/API/監視/定期モデル起床/Agent・ZIP変更0、R0維持。[分析・検証・次の設計](../experiments/2026-10-30_o1-failure-analysis/result.md)。

**2026-10-30 JST 最終ZIP完成・raw O1不採用でR0維持、全回収/独立監査/監視終了**: main477を正常完了、Ctrain132完走14653更新/O1_raw130完走14486更新・両群3h同GPU、選択epoch31各14422/14465更新のCPU strict読込合格。Input478後、資源30＋主探索120のCPU150完走/error0、同CPU/RNG/初期物理/全stream/NN/公式raw得点を独立再監査。B26各40戦の平均R0 0.54587840/Ctrain0.50034099/O1_raw0.47128900。20seed対応差O1_raw−Ctrain -0.029052±0.065737SE（p=.66824）、−R0 -0.074589±0.052501SE（p=.91420）で正の改善不合格、赤側−R0は−0.229235±0.072296SEで負2SE禁止にも不合格。未開始guard120/追試540/新O1 ZIP7を既定停止、性能加算120のみ。新17版6888原票291373365bytesを全回収・独立検査。最大公式1.832946秒/factory込み初回1.854997秒/RSS0.874321GiB。GPU旧失敗込み39120.573秒/13h、API予約/全実行中0、全監視終了、定期モデル起床0。submissions/Desktopのlearnerr0_e30_20261030_ready.zipは4538975bytes/13flat/SHA62b9283d…77ee13で旧readyと同一。既存実ZIP7戦の全原票を再監査して継承（新7戦0）、投稿0。正本experiments/2026-10-29_o1-raw-cpu-plan/result.md・completion.json・final_independent_verification.json。付帯記録256MiB/全工程保守予約9,841,282,611bytes/10GiB維持。次は新120戦の赤側差・配置/交戦/追加学習保持を読み取り診断、O1教師だけを原因確定せず、次のGPU研究は全工程予算再設計から。

**2026-10-29 23時台 最新パッチ回収**: ready28=1586.1935051842056（18時台比−8.4096987231421）、Rcap=1504.135506397918（＋10.9279033261822）、差R0＋82.0579987862876。明細各10は双方5勝5敗・全error=false/ELIMINATION。先頭11勝12敗/11勝31敗1分は別集合とし合算0。新2原票5406bytesを無変更保存し、全SHA/Downloads/CSV/Decimal・float/前回原本不変/手元ZIPを独立照合合格。相手/seed/投稿ID/サーバーZIP SHAは未照合、Rcapの1勝9敗→5勝5敗を固定条件での改善へ帰属しない。R0維持/Rcap不採用、O1_rawの条件/採否/重み変更0、固定性能加算0。正本experiments/2026-10-29_public-ready28-rcap-night/result.md。回収・考察は既予約addenda2MiB内で保持し、実行中本学習〜ZIPの予算票は変更0、低負荷監視継続。

**2026-10-29 ユーザー補足のKaggle並列枠を記録**: サービス枠はCPU最大5件、GPU最大2件との情報・必要時の並行実行を許可。今回のraw CPU工程はすでにnormal_parallel/self_live_max=5で、各段階の先頭完全3方式ブロックを全回収後に後続を最大5並列で処理する。raw学習の同GPU UUID/同時間条件、study GPU同時1、累計13h、保持10GiB、段階ゲートは変更しない。サービス上限と事前登録した実験上の同時数を区別し、新しい外部実行時にはlive枠も確認する。

**2026-10-29 外出中も最終ZIPまで継続する許可・raw CPU後続接続を準備**: ユーザー「しばらく出かけるので、可能なら最終zip作成までぶっ通しで回して下さい」を保存。新正本experiments/2026-10-29_o1-raw-cpu-plan。raw main477の全回収/独立検査後だけ候補Inputを公開し、資源30→探索240→通過時追試540→実ZIP7（1→6）→選択ZIP/Desktopへ接続。各段階先頭の同CPU3方式全回収後に残りを解放。旧未実行CPUカード810のseed/陣営/相手/順序を継承しrouteのみO1_rawへ。旧Source/STOP/計画は不変。候補checkpoint.jsonのsha256キーを実Policy読込へ合わせ、raw S/負S/1超SとHit>Shotを公式再計算＋全物理弾数差/全Shot・Hitで照合。全NN/hidden/RNG/初期物理/実設定/3秒7.5GiB/cold/4独立統計票を維持。8軽量検査、資源30/探索240/追試540/実ZIP7の凍結・4セル・全予約の模擬検査合格（nativeは未実行）。付帯記録256MiBへ再配分し全保持9,799,287,801bytes=約9.1263GiB/10GiB、旧原本/新raw全組/最終検査/2付帯addendaを保持。GPU上限13hは変更0、全旧消費継承。省エネの全工程supervisorを接続し、モデルは全ZIP完了/新未解決エラー時だけ復帰する。性能不合格は既定通りR0へ戻し、未完了・失敗を採用へ加算しない。投稿/チェック操作は0。

**2026-10-29 運営v1.1.0暫定ルールを受領・実ZIP/Sourceを静的点検**: ユーザー提示文を保存。観測外敵情報/内部参照とIRST元順序によるID照合の禁止をAGENTS/RULESへ反映。実R0 ZIPとSource475のLearner/C0 Agentは同一bytes、H4も点検。敵はセンサ/味方共有観測由来、IRSTは観測角度で再ソート、明示的な敵内部検索/元順序ID照合は見つからない。managerは時刻/Ruler公開observables、rangeEは観測Track＋自機range推定。virtualsimulatorはfalse。終局得点計測の内部参照は学習環境側にあり提出ZIP外/観測追加0、O1_rawの終局教師には使用。学習環境の報酬計算・記録器までの禁止範囲について運営解釈は未確認、適合認定とはしない。第3項はユース対象。新配布後は版固定の互換/CPU/offline/性能検査から判断し旧新版標本を合算しない。現行本学習/Source/seed/ZIP変更0・監視継続。正本experiments/2026-10-29_v110-interim-rule-audit/result.md。追加1MiB、パッチ考察分と合わせ全工程9,665,070,073bytes/10GiB（凍結予算票不変）。

**2026-10-29 18時台 最新パッチ回収・本学習監視中の別考察**: ready28=1594.6032039073477（前回−43.0369792654799）、Rcap=1493.2076030717358（−3.7235759450527）、差R0+101.3956008356119。明細各10は3勝6敗1分/1勝9敗、全error=false。先頭9勝9敗/8勝29敗1分は別集合、R0先頭draw0と明細draw1があり累計同一視しない。新2原票5339bytes/SHA/CSV/Decimal・float/前回原本不変/同一ready28・29 ZIPを独立検査。Rcap9敗中8は自軍3機以上、R0の6敗中4は残存0〜1機。残存差だけで原因・機種は確定しない。R0の5対2残存TIMEUPは勝ち切りの別診断材料。O1条件を変えず本学習完了→固定3者比較を第一優先、既存99敗と勝46例/C0勝44組の配置・脅威交戦診断を次に置く。Rcap不採用/R0維持、新投稿/チェック操作/学習条件変更/性能加算0。正本experiments/2026-10-29_public-ready28-rcap-evening/result.md。回収・考察追加1MiBを保守計上し、全工程9,664,021,497bytes/10GiB。本学習の凍結予算票は書換えず、低負荷監視を継続。

**2026-10-29 検証済みSource475からraw本学習へ接続（起動前）**: ユーザーの「検証済みSourceから本学習への接続」により、475/476をInput固定したCtrain/O1_raw各3hの本学習と全回収・独立検査を実施する。旧main468/旧STOPは不変、新正本experiments/2026-10-29_o1-raw-main。475の117-file archive bytes不変、476の全原票/両群固定batch票/同Sourceをローカルとnative起動前の両方で照合し旧ゲート・欠損・別Sourceを拒否。学習/Agent/教師/seed/採否境界変更0。24400秒本学習＋検査限定1800秒＋旧消費16892.823秒=43092.823秒/13h、余白3707.177秒。10GiB全工程予約8.999345GiB、metadata128MiB内に新protocol16MiBを保守予約。main seed26972000..26974047を同Source既監査予約から継承。接続6＋承認5軽量検査・475/476全原票と保存4セルの検査合格、ローカルML/Ray0。live枠/quota/Input版の直前再確認後にPOSTし、scriptイベント待ちで全回収まで継続。新CPU性能/ZIPはこの工程の後。

**2026-10-29 O1_raw Source475・GPU476疎通を全回収/独立監査完了**: 新private Source117を公開し、同Source/Input/T4でCtrain/O1_raw各4完走32更新正常終了。同GPU UUID/4scenario初期物理一致、実sampled/12終局paddingケースの原版raw数学・全損失/勾配/clip/Adam/RNG・密報酬不変・315tensor CPU strictに合格。NaN/Inf既存actorガードと1e20損失overflow拒否も理由付きv4schemaで検証。成功368原票60,526,756bytes、失敗470/472/474含む4組929原票148,848,818bytesを全保存4セル/全SHA/Input/metadataで独立照合。smoke_gate.json発行、採用疎通8/性能加算0。GPU累計16892.823秒、残29907.177秒/13h、将来main24400+検査retry1800込み43092.823秒・余白3707.177秒。API予約/未精算/実行中0、全監視終了、定期モデル起床0。保持保守8.999345GiB/10GiB維持。正本experiments/2026-10-29_o1-raw-live-v4/result.md。次は475/476の新rawゲートを固定して本学習へ接続。本学習/CPU性能/新O1 ZIPは未実施、強さ改善は未確認。

**2026-10-29 GPU474全回収・既存非有限ガードの拒否理由対応を準備**: Ctrain4完走/32更新正常終了、全12実/人工terminal・paddingの原版raw損失/勾配/更新比較を通過。NaN試験の既存actorガードがValueError(nonfinite advantage)を返し、検査が別文言のみを認めて停止。195原票29,959,887bytesを全回収・独立照合、GPU累計15820.043秒、予約/未精算0、O1_raw未開始。v4はNaN/Infの正確な既存actorガードまたは固定batch数値ガードのみを認め、無関係なValueError/RuntimeErrorは拒否。float32損失overflowは固定batch数値ガード必須。拒否段階も票に残しv4schemaで全回収監査する。既存actor関数そのものをMLなしで実行する境界テストを追加。正本experiments/2026-10-29_o1-raw-live-v4。学習/seed/採否/teacher変更0、上界15820.043+4500+24400+1800=46520.043/46800、余白279.957秒。失敗3組のrawも10GiB保持/検査retry poolへ計上。次はprivate Source全回収→同条件GPU疎通。

**2026-10-29 GPU472全回収・float32同値検査のSource v3を準備**: 472はCtrain4/32正常終了後、loser_multihit境界のcritic変更必須条件で停止。183原票29,194,923bytesを独立照合・精算、累計15065.989秒/予約0。人工勝者U=0.9999999999999998はfloat32で旧値1と同じ。v3は実teacher変更とcritic応答の一致、同値batchの全損失/勾配/clip/Adam/RNG一致を要求し、観測辞書をv3schemaで監査。正の範囲外actor経路等の条件は保持。同一対照batchを全tensor照合してmode別に再利用し重複計算を削減。学習/seed/採否変更0。正本experiments/2026-10-29_o1-raw-live-v3。9境界/gate＋実UPGO反例1検査・Source117/4セル検査合格。全工程上界15065.989+4500+24400+1800=45765.989/46800、余白1034.011秒、失敗原本2組も容量繰越。次はprivate Source全回収→同条件疎通。

**2026-10-29 raw初回470のUPGO検査を修正し同条件再試行を準備**: Source469公開全回収合格。GPU470はCtrain4完走/32更新後、実terminalのactor advantage変化を必須とした検査で停止（O1_raw未開始）。全183原票29,167,252bytesを独立精算、累計14038.54秒/API予約0。凍結losses.py実UPGO関数のscalarスタブで、低い終局教師値の変更が有効actor行へ伝播しない反例を検証。Source v2は同raw batchを原版compute_lossにも渡し、全損失/勾配/clip/Adam/RNGの厳密一致を要求。critic TD目標変化と正の範囲外caseのactor経路・非ゼロ勾配を必須にし、自然/負のcaseのactor変化有無は実測記録する。学習条件/seed/2SE/p/公式制限不変。正本 `experiments/2026-10-29_o1-raw-live-v2/`。再試行予約14038.54+4500+26200=44738.54/46800、2061.46秒余白。失敗原本を再試行容量へ繰越。

**2026-10-29 O1_raw公開・初回疎通を承認済み13hで準備中**: ユーザーの追加指示により累計13hへ承認変更（旧失敗13338.334秒を継承）。正本 `experiments/2026-10-29_o1-raw-live/`。新scenario seed26970000..003/26972000..26974047、replay26976001/002を全台帳・旧予約・Source ZIPと照合して予約。境界検査増のため疎通4500秒へ保守変更し、main将来24400+検査限定retry1800を同時予約、上界44038.334/46800。10GiB予約約8.999345GiB。117-file昇格Sourceと4セルの公開前検査合格、旧Source/STOP維持。次はCPU Source公開全回収→同Input版のGPU疎通。監視はスクリプトイベント待ち、完了/要対応のみモデル通知。

**2026-10-29 O1_raw新Source・native固定batch疎通の準備完了（未実行）**: Source106を全SHA照合し、別115-file候補を生成、原版/実train/ReplayBuffer/Generator/Agent等94ファイル不変。Generator→raw教師票→replay、新schema固定batch/native検証へ接続。実sampled/終局/paddingに加え正負範囲外・loser多重Hit・ゼロ発射・TIMEUPを人工教師専用として各windowへ投入し、NaN/Inf/float32損失overflowの拒否・value勾配非ゼロ・315tensor CPU strict再ロードを要求する実検査口を用意。新ゲートは旧票/異Source/片側不完了を拒否。新8+既存33=41軽量検査合格、実GPU未実行。新Source未公開、seed未割当、13h案未承認・8h/STOP維持。起動拒否付き4セルpreviewとSource guardで準備候補の誤起動を防ぐ。境界matrix増による検査時間予約を昇格前に再確認。公開/POST/新対戦/学習0。[準備結果](../experiments/2026-10-29_o1-raw-source-ready/result.md)。以下は履歴。

**2026-10-29 O1_raw教師契約・CPU境界検査を実装（native未実施）**: 旧O1/旧CPU票を保持した別moduleで生U=2S−1・負S/1超Sを公式再計算と照合。Ctrain同一episode、O1_rawはoutcomeだけ変更、float32 overflow/非有限/bool/計数/配賦不正を拒否。CPU4/3秒/cold factory込み/RSS7.5GiBを維持、得点/資源だけのscore_rowはverified=False。統計側は固定N/完全3者/両対照/2SE/p<=.025/guard/独立4票を維持。新11＋旧22=33軽量検査、保存probe115件とnative CPU10条件の再計算が合格。ローカルML/native0、実損失/勾配/Adamは未検証。次は新SourceのGenerator/replay/全stream監査/回収接続とnative固定batch準備。13h案未承認、8h/STOP/旧ランチャー維持、新POST/対戦/学習/ZIP変更0。[結果](../experiments/2026-10-29_o1-raw-contract/result.md)。以下は履歴。

**2026-10-29 教師範囲/再学習予算/パッチ再整理（提案のみ）**: 10/29 ready1517.3464242183882をユーザー報告として保存（原票/サーバーZIP未照合）。手元ready28/29は同一bytesであり、別提出間−120.2937589544394をモデル劣化/O1評価へ帰属しない。実SourceのcriticはLinear+MSEで[-1,1]制限はteacher入口。推奨新研究O1_rawは生S/U維持・検査根拠の更新、clip等は別仮説。CPU evaluate/check_resultにも[0,1]仮定が残るため、入口のみ直してGPUへ戻さない。115完走票の最大|U|約1は旧拒否条件で選別済みで尾部頻度を示さない。既存99敗は護衛配置/標的選択の別仮説へ使いO1へ混ぜない。ライブquota累計13338.334/予約0、旧8h維持。提案13h=疎通3600+main24400+検査限定再試行1800+旧消費43138.334秒、余白3661.666秒、完全main再試行なし、暫定保持8.999345GiB。20h案は完全main/疎通再試行込みで保持10GiB余白約0.67MiBしかなく非推奨。承認/STOP/既存実装/投稿/学習変更0。[検討書](../experiments/2026-10-29_o1-restart-review/review.md)。以下は履歴。

**2026-10-29 10時台 最新パッチ結果回収（投稿操作なし）**: 10/28 ready1637.6401831728276（前回比−21.0501193225971）、Rcap1496.9311790167885（−7.9390563168277）、R0が140.7090041560391点上。掲載10明細はready6勝4敗/Rcap1勝8敗1分、全20件error=false。先頭recordはready8勝5敗（13件）/Rcap8勝24敗1分（33件）で、明細と合算しない。新2原票5,343bytesのSHA/Downloads/CSV/独立集計と前回原票不変を検査合格。手元ZIPの既存SHA一致・10/28と10/29 readyの全bytes一致を確認。サーバーZIP/相手/seedは未照合。R0継続・Rcap不採用、固定CPU比較への加算/投稿/チェック変更/対戦/学習0。本学習STOPを維持。[原票・結果](../experiments/2026-10-29_public-ready28-rcap/result.md)。以下は履歴。

**O1本学習468停止・全回収/精算・選択R0 ZIP生成完了（2026-10-29 JST）**: Ctrainは117発行・教師票115完了・逐次更新原票12402、約149.7分で計測の `hits<=shots` 仮定により停止。normal_shutdown=false、O1未開始、成功main pair0、途中重み不採用。全777原票38,296,837bytes/保存4セル/全SHAを独立照合。累計GPU13,338.334秒、残15,461.666秒ではfresh2群各10800秒も登録main24400秒も入らず、8時間条件を維持してSTOP。未精算/GPU実行/API予約0、全監視終了。公式FightとC++ Missileの複数Hit許容に合わせ、純粋得点計算の不正な拒否を除き、今後の故障rawカウンタ保存を追加。軽量22件合格。O1教師[-1,1]は緩めず、勝者S>1/U>1の研究仕様は未解決。修正native/再学習は未確認、次は新Sourceと教師値仕様・全試行予算の再設計が必要。`submissions/learnerr0_e30_20261029_ready.zip` とDesktopを生成、4,538,975bytes、SHA62b9283d...77ee13、20261028 readyと同一R0。既存実ZIP CPU/offline7戦を全原票再監査して同一bytesの検査を継承。新O1の強さ改善・新規7戦・SIGNATE/パッチ投稿は行っていない。資源30/探索240/追試540/最終7の下流準備は保持したが実CPU未開始。定期モデル起床を今後の監視で禁止しAGENTSに明記、低負荷スクリプトとイベント待ちだけを使用。詳細: [今回の結果](../experiments/2026-10-29_o1-cpu-plan/result.md)、[失敗精算](../experiments/2026-10-29_o1-cpu-plan/failed_main_settlement.json)、[ZIP票](../experiments/2026-10-29_o1-cpu-plan/zip_readiness.json)。以下は履歴。

**下流CPU自動接続の準備（2026-10-29 JST）**: 本学習468は継続中。`experiments/2026-10-29_o1-cpu-plan/`に新seedの資源30・探索240・独立追試540とZIP7カードを得点を見る前に固定。三方式の同CPU/初期物理/public RNG/config一致、実ZIPのtheta+checkpoint metadataだけの変更、両対照の2SE/p≤.025、全将来容量・固定時計・先頭3戦全回収ゲートを接続。軽量6検査合格、凍結段階の4セル/全予約の模擬検査も合格（native未実行）。`supervisor_state.json`/`supervisor.log`が下流の監視再開先。本学習の全回収・独立照合が合格するまでCPU対戦をPOSTしない。3方式の優劣は未確認。

**O1疎通再検査合格・ユーザー就寝中の本学習〜ZIPを継続中（2026-10-29 JST）**: 464の両群4完走32更新を全原票固定し、Source466/private Dataset全SHA照合後、467でsampled/終局/padding全固定batch・独立CPU再ロードに合格。学習GPUと再検査GPUは別だが各段階内の両群は同UUID。追加学習試合0、旧Notebook errorは保持。Source466/467全349原票57,680,666bytesを独立監査。累計GPU4002.933秒＋本学習24400=28402.933秒/8h。metadata128MiB/全保持9.109965GiB/10GiBへ再設計、転送archive local+private Dataset98,318,666bytesは再試行data枠へ計上。policy -inf検査範囲、TD/UPGOの実4呼出し役割追跡、実ReplayBufferのplayer/turnフィルタ再構成を修正（Agent/元train/ReplayBuffer/Generator/seed/採否は維持）。本学習468v1をPOSTし、T4/private/固定image/Input270・401・466・467/24400秒をGET照合。正本[本学習](../experiments/2026-10-29_o1-main/)、controller pid22609、runs/001_main/watch_state.jsonとcontroller_state.jsonが監視再開先。各3h fresh R0/通常run_native、本学習後30資源診断→R0/Ctrain/O1の240探索→通過時540独立追試→実ZIP7→選択ZIP。ユーザーが就寝中ZIPまで許可、監視省エネ・通知は完了/新エラー/要対応のみ。main全回収前にCPU評価を開始しない。[疎通確定記録](../experiments/2026-10-28_o1-gpu-recheck-dataset/result.md)。以下は履歴。

**O1初回GPU458は初期重み上書きで失敗、全回収・修正候補・80回帰、予算で再投入停止（2026-10-28）**: 旧791.355秒＋疎通2808＋後続25200でライブ予約を確認し、新Input457全回収/100member照合後458v1を起動。T4/指定依存/RUNTIME環境/315有限tensor/CUDA自己検査は成功。Learner初期化が設定の旧C0を再ロードし、readyのdummy_entity照合で停止（release前、実試合/実学習更新0、固定batch未到達）。全2版81原票5,365,631bytes/保存4セル/全SHAを独立監査、GPU今回571.421秒・累計1362.776秒、全監視/回収終了・実行中/未精算/API予約0。4設定のLearner初期参照をR0へ統一し起動前検査を追加した未公開101member候補を別名保存、元Learner再読込ASTの再現を含め80件合格。1362.776+最低2400+後続25200=28962.776秒/8hとなり再POSTを拒否しSTOP保存。次は失敗消費を含む全工程予算再設計。各3h/4完走32更新/検査・回収/seedは緩めない。新ルートは旧through-zip＋gpu-first＋新ルートの台帳を全継承する。R0 ZIP維持・本学習0。[実測と停止理由](../experiments/2026-10-28_o1-gpu-first/result.md) / [未公開修正候補](../experiments/2026-10-28_o1-initial-weight-repair/candidate.json)。

**O1固定batch検査v2・疎通候補を整備、軽量68件合格（2026-10-28）**: 元Trainer sampled batchを置換せず原版/Ctrainの全損失・勾配・Adam更新を比較し、同じ実4episodeの終局/前16・後56padding付きwindowも追加。元value/前ゼロ/後教師値・密報酬系の完全一致と有効actor行のvalue advantage差を要求。新形式の合格票をnative実行/host全回収の両方で必須化し旧passed票を拒否。新Input候補100 member、前回環境修正版から検査3件のみ変更/97件不変、12セル構文、旧46原票SHA一致。新16＋既存52＝68件合格（純粋/スタブ、実GPU未確認）。旧quota試算28799.355秒/8h、比較8回/群の実時間は未計測、300秒検査枠/4完走32更新/後続各3hを維持。STOP/旧Input/チェック票/R0 ZIP維持、Kaggle照会/公開/POST/対戦/学習0、起動可能判定false。[結果と疎通再開先](../experiments/2026-10-28_o1-fixed-batch-ready/result.md)。

**GPU予約台帳・環境検査パスを修正、軽量47件合格（2026-10-28）**: kaggle_nb/gpu_reservation.pyをO1 prepare/pushへ接続。GPU=false/version0/予約0でもローカルGPU要求を最大lease計上、終端+全回収+精算SHAまで解放しない。過去消費791.355秒を保持、版alias整理・受付不明/未精算/外部予約・quota更新拒否・排他・POST直前再検査・未POST取消を追加。RUNTIME/OUT/DIST/receiptの4引数へ環境検査を分離し、空OUTの旧不具合再現と実SECONDセル引数をスタブで検査。修正版Input候補100 member/旧98 member不変/12セル構文、旧4版46原票SHA不変。予約28+環境10+launcher9=47件合格。新Kaggle照会/POST/対戦/学習0、STOP/R0/旧Input/旧チェック票維持、実GPU・sampled batch・padding検査と新Input公開は未実施。夜間はmediumを提案（highとDNSの因果未確認、設定変更なし）。[修正結果](../experiments/2026-10-28_o1-gpu-path-repair/result.md)。

**既存R0全99敗の時系列診断・O1条件整理を完了（2026-10-28）**: 840正規カード/73jobを照合し99敗全件の護衛Hit・致命弾Shotを特定、全99公式S再計算一致。57件は発射機へ先に射撃済み、42件は護衛喪失まで射撃なし、発射機への命中0。98件に味方戦闘機が残り、発射1〜3秒前の最寄り味方→護衛距離中央値257km（98件）、敵発射機→護衛35km（99件）。護衛MWS検出99/99・味方戦闘機MWS0/99、保存検出リード3〜23秒/中央値9秒。共有MWS入力経路があるためNN無認知とは断定しない。勝利311件中46件でも敵が自軍護衛へShotを発射（Hit0）。519stream/3300参照SHA・独立イベント検算/欠損改変拒否4テスト合格。O1の台帳予算/RUNTIME入力修正→実sampled/終局batch→両群4完走32更新→既定本学習/採否を整理、99敗を学習へ混ぜない。Agent/ZIP変更・新規対戦/GPU/学習/POST0、STOP維持。[診断結果](../experiments/2026-10-28_r0-99loss-o1-review/result.md) / [O1条件](../experiments/2026-10-28_r0-99loss-o1-review/o1_validation_conditions.md)。

**公開好成績を再考察（2026-10-28）**: ready24/27/28は全bytes同一のため公開点上昇を新改良へ帰属しない。旧固定840独立行を再集計しR0420戦311勝99敗10分、主/追加混合でC0比約+0.146点の既存改善を確認。新公開R0明細5勝5敗、勝利平均.802259/敗戦.200438、敗戦生存数2が4件/4が1件。次は固定R0全99敗の既存時系列を読む設計とし、護衛への脅威認知/発射/迎撃/喪失を分解する。射程だけのRcap不採用・sampling/密報酬係数1を維持。Pmixによる配置経験とO1の目的整合を別仮説で検討、O1実装済みをnative成功とは扱わない。GPU予約/環境パス修正は起動前条件、既消費791.355秒を全8hへ含める。読取解析のみ・新試合/学習/POST/Agent/ZIP変更0・STOP維持。[考察と次の診断設計](../experiments/2026-10-28_public-success-review/design.md)。

**公開パッチ2件を回収（2026-10-28 18時台原票）**: 10/28 ready1658.6903024954247、Rcap1504.8702353336162、差ready+153.8200671618085。掲載10明細は5勝5敗/1勝9敗、全20件error=false・ELIMINATION。先頭recordは5勝3敗（8件）/7勝20敗1分（28件）で合算0。新2原票5,413bytesを無変更保存、SHA/Downloads/CSV/Decimal対float/前回原票不変を独立検査合格。R0維持、相手/seed/サーバーZIP未照合・固定比較加算0、外部操作/新規対戦/学習0。[今回の結果](../experiments/2026-10-28_public-ready28-rcap/result.md)。

**次の公開パッチ選択（2026-10-28ユーザー報告）**: 10/28 ready1677.7301851498（原票未照合）を記録。次はlearnerr0_e30_20261028_ready.zipを本命、learnerr0_rcap1p0_e30_20261023_experimental.zipを比較用に選択。10/24・10/27 readyは同一bytes/SHAのため除外。Rcapの正式採用へ変更せずR0維持、公開点上昇を実装改善とは扱わない。選択案の提示のみで外部操作/新規対戦/GPU再開0。[報告・選択根拠](../experiments/2026-10-28_public-r0-rcap/user_report_ready28_selection.json)。

**O1実行停止・全回収とR0 ZIP出力完了（2026-10-28 JST）**: 453/455 Input完了、454/456 GPUは環境検査の旧OUT/distribution.json参照で失敗（manifestは/tmpへ移設済み）、対戦0・更新0・実固定batch未到達。キュー旧版をAPI一覧がGPU=false/version0・quota予約0と返し再POST前の最大予約検査が数え損ねたため、新規POSTをprepare/push両方で禁止。RULESに従いO1本学習/CPU性能/採用を停止、8hの拡大0。投入済み4版全46原票1,437,867bytes/実4セル・metadata・Input・全SHAを独立再監査、API GPU使用791.355秒/8h、全終端・回収/監視終了/実行中0。既実ZIP offline7戦の全原票を再監査し、既選択R0同一bytesのlearnerr0_e30_20261028_ready.zip（4,538,975bytes/SHA62b9283d…）をsubmissionsとDesktopへ出力。O1改善版ではない。純粋教師値接続と実batch検査コード/軽量5件/99ソース・設定・12セルは準備済み、NumPy変換欠落も静的補正済みだがnative成功は未認定。再開にはローカルPOST台帳/pullを含めるGPU予約集計と環境検査のRUNTIME入力/OUT出力修正・回帰が必要。STOP_NEW_POSTS.jsonを維持し自動再開0。公開パッチready1552.8153/Rcap1551.2538、全20明細error0。[全結果と未完了事項](../experiments/2026-10-28_o1-through-zip/result.md)。以下は履歴。

**O1を新規起動停止・投入済み版の全回収中（2026-10-28 JST）**: 453/455共通Inputを全回収、454旧/456修正版GPU疎通は監視中。旧キュー454を所有一覧がenableGpu=false/version0、quotaが予約0秒と返し、無応答再投入前の最大予約検査が旧版をGPUとして数え損ねた。既POST2版の最大7200秒＋将来本学習25200秒＝32400秒は全8hを超えるため、RULESに従いSTOP_NEW_POSTS.jsonでprepare/pushを禁止し、追加本学習/性能/採用を停止。実使用8h超過とは未確認で、投入済み2版だけなら最大2h。原票・POST lock・監視原本を保持しrecovery_only.pyで全終端・全回収まで継続、正本recovery_only_state.json。旧版は固定batchのNumPy→torch変換欠落があり、新Input455では元Trainerと同じ変換を両batchへ追加・AST回帰を通した。公開パッチ回収は完了。ZIPは全回収後、既選択R0と完全同一bytesを10月28日名/デスクトップへ出力予定。O1本学習・CPU性能は未実行。再開前にキュー中ローカルPOST台帳とpull情報を含むGPU予約集計の修正が必要。以下は履歴。

**O1学習接続から選択ZIPまで継続中（2026-10-28 JST、GPU未起動）**: src/terminal_teacher.pyで実計測票の全10Fighter/発射数/公式Sを再計算し、完走episodeのoutcomeだけをU=2S−1へ接続。Ctrainは元episodeそのもの、密報酬actor係数1/gamma.997/record_hidden_in=falseを維持。凍結294のtrain/ReplayBuffer/Generator/元Environmentは同SHA、fresh初回報酬補正は検証済みASTを継承。実4episode終局windowの固定batch/元control損失・勾配・Adam完全一致とO1の密報酬不変をGPUで検査する専用99ソース/4セルを準備、軽量5件/12セル・全Input/config検査合格。GPU枠GETは残30h/予約0、研究上限全8h/保持10GiBを維持。GPU疎通・学習・性能改善はまだ未確認。正本[実装と監視](../experiments/2026-10-28_o1-through-zip/)。就寝中のZIP出力までユーザー許可、採用ゲート不通過なら検証済みR0を維持。以下は履歴。

**新公開パッチ結果を回収（2026-10-28 00:46 JST更新原票）**: ready1552.8153172157859/Rcap1551.2538335946458、差ready+1.561484。先頭は8勝10敗/6勝11敗1分（各18）、掲載10件はready10敗/Rcap2勝7敗1分、全20明細error=false。新2原票5,369bytesを別保存しSHA/Downloads/CSV/Decimal対float/前回原票不変を独立検査合格。先頭と明細を合算せず、相手/seed/サーバーZIP未照合のため固定比較への加算0、R0維持。D1/10月27日readyの新原票なし。[原票と結果](../experiments/2026-10-28_public-r0-rcap/result.md)。以下は履歴。

**残り3条件の計測接続・中立性と全回収を完了（2026-10-27 13:55 UTC）**: H4青447/B26赤451/青452v1の通常/計測6完走、採用error0。観測/実NN37・hidden512/行動/報酬/RNG/初期設定/物理・イベント/旧教師値と各14moment block（計42組）のSHA・展開bytesを0許容一致。B26はepoch26/update13125の固定提出Policy1個・4機別hidden、factory/reset各1・cold1・315tensor strict一致、外側推論/抽選/追加forward0。448のfresh初回rewards未定義失敗は80原票365,872bytesとv01を保持し、未定義時だけ0.0を渡す接続補正（既存/step後報酬は維持）。同seed再実行、合格H4青は継承・再実行0。449無応答300秒で450へ同条件再POST、両版全回収。新7保存版649原票14,071,886bytes、継承込み9版843原票18,746,205bytesを独立再監査合格。最大行動0.633222秒/初回1.013871秒/RSS0.956GiB。軽量61件、修正再実行1/無応答再POST1/429 0。全監視・caffeinate終了/実行中・回収待ち0、4条件8診断完了・性能加算0。元15:57UTC期限/全工程9.047465GiB/承認10GiB/CPU再試行80/128MiB維持。R0 ZIP/重み/学習/採否変更0。次はO1学習接続・固定batch検査・GPU枠/全8h確認と疎通。[全結果・失敗対応・残課題](../experiments/2026-10-27_o1-generator-rest/result.md)。以下は履歴。

**B26 fresh初回報酬の接続不備を修正・同条件再検証中（2026-10-27）**: H4青447v1の2完走/全moment一致は合格・再実行しない。B26赤448v1は初回step前のEnvironment.rewards未定義を凍結adapterが直接参照し失敗、80原票365,872bytes/inventory・POST lock・v01ソース/束を全保持、成功加算0。Environment状態は書き換えず未定義初回だけPolicyへ0.0を渡し、既存/step後報酬は元経路を維持。エラー再現・ゼロ初期報酬参照とのepisode/RNG一致・既存報酬維持を含む軽量61件合格。変更Input memberはrest_runner1件のみ、v02束は別名保存。H4青の合格票を明示継承し、同seed26710101/重みでB26赤→青を継続。controller11562、元15:57:00.311436UTC期限/10GiB/全工程9.047465GiB/再試行128MiB維持（今回予定64MiB）。GPU/学習/性能/ZIP変更0。[状態・再開先](../experiments/2026-10-27_o1-generator-rest/controller_state.json)。以下は履歴。

**残り3条件のGenerator中立性を接続・実行中（2026-10-27、全回収待ち）**: 初回H4赤445v1の全194原票を再SHA検証して継承し再実行0。H4青26710100→B26赤26710101→B26青26710102の通常/計測3対6戦だけを固定。B26は既存epoch26/update13125の提出Policy1個/4機別hiddenへ凍結adapterで直結し、既存forward observerで追加NN・外側sampling0を要求。軽量59件/各4セル構文/ソースセル往復合格。共通168ソース446v1を全回収して447v1へH4青をPOST、各対の全回収＋episode/全moment/相手実体検査後だけ後続を解放。controller11301・30秒検知/60秒GET/SSE/300秒同条件再POST・旧版全回収を継続。元15:57:00.311436UTC期限/全工程9.047465GiB/承認10GiB/CPU再試行128MiB維持、旧64＋今回160＋学習後資源288＝診断512MiB。完了は新completion.jsonまで未認定、GPU/学習/性能/ZIP変更0。[状態・再開先](../experiments/2026-10-27_o1-generator-rest/controller_state.json)。以下は履歴。

**実Generator計測・監視全回収と初回1対を検証完了（2026-10-27 12:10 UTC）**: 共通166ソースをprivate444v1へ固定して全回収後、445v1で固定R0対H4赤seed26710000の通常→計測2完走/error0。実学習env/Generator/Rewardとfixed adapterを使い、観測/NN37/hidden512/行動/報酬/乱数/物理279frame/Shot/Hit/旧教師値を0許容一致、実episode/全18moment blockもSHA・展開bytes完全一致。各R0推論956/H4 854、追加forward0。全194原票4,674,319bytes/実4セル/環境/Input/全SHAを独立再検査合格。最大行動0.441661秒/モデル構築＋初回0.852140秒/RSS0.949GiB、native失敗/再POST/429各0、軽量49件合格。13m46s、全監視・caffeinate終了/実行中・回収待ち0。全工程9.047465GiB/承認10GiB維持、残H4青/B26赤青6戦・GPU/学習/性能は未実行。R0敗戦のS0.253846/U−0.492308を独立弾数/イベントから一致計測、性能加算0。凍結設定record_hidden_in=falseを確認（対応コードの存在と有効化は区別、設定変更0）。R0 ZIP/重み/採否変更0。[完了・実測・残課題](../experiments/2026-10-27_o1-generator-native/result.md)。以下は履歴。

**実Generator計測と初回1対を起動（2026-10-27、全回収待ち）**: 保存版294の学習Environment/Generator/固定相手adapterとR0重みを固定し、戻り値を変えないNN/hidden/行動/報酬・物理/Shot/Hit記録器を接続。軽量49件/ソース4セル往復合格。共通166ソースをprivate 444v1へ保存し全回収・全SHA検査済み、これと226/401v1をInputに445v1へH4赤seed26710000通常→計測の2ケースをPOST。未使用seed監査・CPU枠/配布Dataset版を照合、監視controller 10690で30秒検知/60秒GET/SSE/300秒同条件再POST・旧版全回収を継続。元期限2026-10-27T15:57:00.311436UTC、全工程9.047465GiB/承認10GiB、初回ソース16MiB＋対48MiBは診断512MiBの内数、CPU再試行128MiB。native中立性はcompletion.jsonまで未認定、残6戦/性能/学習/ZIP変更0。[現在地と再開先](../experiments/2026-10-27_o1-generator-native/controller_state.json)。以下は履歴。

**O1研究の10 GiB保持上限をユーザー承認・反映（2026-10-27）**: 「OK」を直前提案への承認としてSHA付き記録。新O1研究だけ10 GiB、全工程予約9.047465 GiB/余裕0.952535 GiB。旧5 GiB原本・工程/採否は維持し、承認欠落・別研究・上限不一致の引上げを拒否。固定R0対H4赤の通常→計測1対を準備票に固定し、保存版294の実学習envへ計測モジュールの静的配置/設定差分検査合格。軽量43件合格。実Generator記録器/Notebook/監視・全回収接続、共通Input固定版、未使用seed/live CPU枠確認は残り、native中立性は未実行。新POST/対戦/学習/seed予約/監視起動0。[承認と準備の詳細](../experiments/2026-10-27_o1-measurement-first/result.md)。以下は履歴。

**保存追加削減と全工程予算を確定（2026-10-27、上限変更未承認）**: 6,406原票/277,073,744bytesをAPFS COW共有化し、元パス/bytes/SHA/作成・更新日時/所有者等を維持。初回は作成日時差を置換前検出し停止、準備原本を残してns精度の補正を追加、全件適用。保持対象51,259ファイルと160 API inventoryを検証合格、原APIのpycも算入。現存論理3.018564GiB（従来R0/R1枠＋全提出ZIP/対応Desktop）、COWの論理削減0を予算から控除しない。O1全工程は計測8＋学習後資源30＋性能3者780＋実ZIP7、GPU2群各3h/全試行8h、失敗CPU128MiB/GPU1GiB・候補/最終ZIP・付帯記録込み9.047465GiB。現行5GiBは不可、10GiB案は容量/空き余白上成立するが未承認/未適用。予測探索16.51h/24・追試34.76h/48、GPU残枠/5CPU枠/Input版live確認と新seed監査/native中立性は残る。軽量41件合格、Agent/学習/重み/R0 ZIP変更・新規対戦/POST/seed予約0。[確定内訳・10GiB提案](../experiments/2026-10-27_full-pipeline-budget/result.md)。以下は履歴。

**保存方式・計測接続・中立性検査を実装（2026-10-27、native未実行）**: 共通110ソースをSHA検証付きInput参照へ束ね、旧canonical Notebook9本を原票SHA照合して別previewへ変換。1job最低882,516bytes削減、旧2者43job保守proxyは5.05740GiB（5GiBを61,629,354bytes超過、新GPU/3者化/新診断/最近付帯記録等未計上）で未解放。旧原本削除/旧case・fixed上界引下げ0。得点計測専用env・Generator接続・計測票保存・全物理/Shot/Hitからの独立S再計算・0許容stream中立性・API全回収/保存版/実4セル/Input確認を実装し、軽量37件合格（stubをnative合格へ昇格しない）。旧Env/Generator/train/Fight/教師値/重み/R0 ZIP不変。実NN/実ASRC/Ray/GPU/native中立性/Input upload/POST/seed予約0。次は全保持量と更なる無損失削減・全下流予算の確定後、固定重みの最初1対を準備し全回収する。非同期学習の保存時間/受信順への影響は別GPU疎通が必要。[実装と検証・未確認事項](../experiments/2026-10-27_source-reference-score-probe/result.md)。以下は履歴。

**公式終局得点の第1段階を実装・照合完了（2026-10-27）**: src/official_terminal_score.pyに純粋なS/U=2S−1計算と全Fighter初期弾数−残弾の部品を追加、本番Fight/Agent/学習へ未接続。配布得点分岐との3,564条件完全一致・新規9＋既存7軽量テスト合格。D1 canonical98＋Rcap96の既存194原票を固定SHA鎖で再計算し一致（主160/guard32/資源2、ELIMINATION188/TIMEUP6、PENALTY実原票0）。失敗/欠損/改変raw/重複は拒否、新性能加算0。既存原票には初期弾数/残弾個別値がなくManager実計数/native中立性は未確認。R0 ZIP/既存Fight/重み/旧教師値不変、新規対戦/学習/POST/seed予約0。次は計測接続・通常対計測native診断と、helper参照等の保存方式/全下流予算の再設計。従来proxy5.09250GiB>5GiBでnative/学習未解放。[実装・照合結果](../experiments/2026-10-27_official-terminal-score/result.md)。以下は履歴。

**改善実装に向けた再調査・考察完了（2026-10-27）**: 240既存ファイルSHAとR0/R1学習222episodeを読取り再集計。学習outcome±1/0と公式得点（命中率/時間点）のずれを確認、episode.scoreも0/1で代用不可。第一実装は公式得点の純粋計算＋通常/詳細の中立性診断、成立後にO1（U=2S−1、密報酬α1維持）の単独学習を検討。Pmix固定相手混合、R0支持再確認を要するNR1、replay hiddenの世代差診断、距離カリキュラムを別因子で順位付け。保存hidden/burn-inは既実装で0初期化バグとは言わない。既保持下限3,091,651,816bytes＋従来520カード計画の保守proxyは5.09250GiB>5GiB（不足99,323,509bytes、GPU/新診断等未計上）で未解放。helper Input参照等の新方式を実測して全下流予算が成立するまで起動しない。主催者公式は開催期間12/18まで2週間延長、新投稿締切時刻は未照合としてAGENTS/project_contextを訂正。Agent/学習コード/重み/ZIP変更・新規対戦/学習/POST/seed予約0。[考察・実装入口](../experiments/2026-10-27_improvement-research/design.md)。以下は履歴。

**新公開パッチ結果を回収（2026-10-27 17:20 JST）**: 10/24 ready1614.7791104406463（前回原票比−12.2303112589638）、Rcap1569.9921073593393（＋30.4971312449343）、差ready＋44.787003。先頭recordはready8勝5敗/Rcap5勝7敗1分（各13件）、掲載明細各10件は5勝5敗/3勝7敗、全20件error=false。先頭と明細は合算0。新2原票5,427bytesを無変更保存し、Downloads/全SHA/CSV/Decimal対float/前回原票SHA不変を照合合格。前回明細との一致は処理時間除外でも双方0だが独立数は未確定。D1/10/27 readyの新原票なし。今回の新規対戦/学習/投稿/ZIP変更/固定比較加算0、採否不変。[今回結果・原票](../experiments/2026-10-27_public-r0-rcap-batch2/result.md)。以下は履歴。

**D1と10/27 readyの公開点追加報告（2026-10-27）**: ユーザー報告D1=1500、10/27 ready=1569.9208582743374。新2件はサーバー原票/戦績/実行完了を未照合。D1の前回報告1470.0286496326376比＋29.9713503673624。10/27 readyは10/24 readyと手元全bytes/SHA一致、直近原票1627.0094216996101との差−57.0885634252727をコード変更の効果と扱わない。D1固定主80不採用/R0維持・ZIP/採否変更なし、新規対戦/学習/投稿0。[報告原値](../experiments/2026-10-27_public-r0-rcap-recovery/user_report_additional_20261027.json)。以下は履歴。

**昨日提出分の公開パッチ結果2件を回収（2026-10-27 11:22 JST）**: Downloads新原票ready1627.0094216996101（前回ユーザー報告比−41.4701552715071）、Rcap1539.494976114405（−62.2142840267632）、差ready＋87.514446。先頭recordは各8件でready5勝3敗/Rcap3勝4敗1分、掲載明細各10件はready4勝6敗/Rcap2勝7敗1分、全20明細error=false。先頭と明細は合算しない。全2原票5,318bytes/Downloads・SHA/CSV/Decimal対float独立集計/手元ZIP SHA照合合格。投稿ID/日時/サーバー実ZIP/相手/seedは不明で、昨日の対応はユーザー指定とファイル名によるもの。新規対戦/学習/投稿/ZIP変更0、固定比較の採否・標本へ加算0。[原票と結果](../experiments/2026-10-27_public-r0-rcap-recovery/result.md)。以下は履歴。

**D1主80戦を全回収・不採用、R0 ZIP出力完了（2026-10-27 00:14 UTC）**: F平均0.567871±seedSE0.036316、D1 0.472827±0.045758、20seed赤青対応差−0.095044±0.042012SE（−2.2623SE/改善片側t p0.982204）で事前主ゲート不通過。未開始guard64/独立360を停止、部分guard16の採否計算0。正式98戦（主80＋guard16＋追加診断2）error0、442/443重複8を加算せず実完走106戦/10保存版・全3,696原本128,158,776bytes/実4セル・CPU4/private/offline・全SHAを独立検査。POST先行442をcanonical、旧無応答の停止依頼は撤回済み・両版全回収。436中断原本50件も保持/再SHA、最初の保存応答のattention通知漏れを修正。全監視/attention/caffeinate終了、実行中/回収待ち/稼働予約0。選択learnerr0_e30_20261027_ready.zipをsubmissions/Desktopへ同一bytes保存、13flat/4,538,975bytes/SHA62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13、10/24 ready同一・既存実ZIP CPU/offline7戦全原票を再監査して継承、CRC/全member SHA/4関数/構文/両コピー確認。新7戦/新性能改善/新GPU/学習/正式投稿0。最大cold1.457018秒/RSS0.882309GiB、全保持＋新ZIP2コピー2.88GiB/5GiB。未確認metadata2件/C++内部RNG/別CPU・別学習seed/サーバー実ZIP等保持。公開2本選択の推奨はready1668.48＋Rcap1601.71（ユーザー報告値）。次は結果を踏まえた次の単一仮説の設計、追加実験未開始。[確定結果とZIP](../experiments/2026-10-26_d1-fair-comparison/result.md)。以下は履歴。

**旧442は23:04 UTCに実開始、停止依頼を取り下げ（2026-10-27 00:07 UTC確認）**: 保存OUT23:04:42.891460UTC、POSTから約6h55m後に開始。00:07には保存139イベント/run.log57.6分/error0で完走待ち。20:35時点のイベント0からの復旧を補助attentionが拾わず、直前説明の「応答待ち」を訂正。画面停止依頼は撤回、旧版を完走・全回収しPOST順canonicalを確定する。attentionを最初の保存応答・新SSEエラー変化にも反応するよう修正（経過やイベント数の毎回通知は追加0）、新session58205/PID5735。旧attention2103だけ終了、controller2086/watch2708/SSE2709は継続。R0 ZIP両コピーの実在/SHA/CRC再確認、D1採否保留/条件変更0。[正本](../experiments/2026-10-26_d1-fair-comparison/result.md)。以下は履歴。

**現行R0 ZIPを出力、D1主採否は旧442待ち（2026-10-27 JST）**: learnerr0_e30_20261027_ready.zipをsubmissions/Desktopへ同一bytes保存、4,538,975bytes/SHA62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13。10/24 readyと全内容一致、元実ZIP CPU/offline7戦の全原票・CRC/13flat/全SHA/4関数/Python3.10構文/両コピーを再監査。新7戦/新性能改善/公式投稿0。新コピー2本＋付帯余白11,175,102bytesを動的予約に追加、全未来/再試行込み5GiB内。D1は90受理（主72＋部分guard16＋診断2）、443の残8は回収検査済みだが先行442 running/SSE0のためcanonical/主採否は保留。公開status/pullにsession IDなし、画面API読取りも403、推測停止0。任意の画面停止連絡を依頼、未回答でも監視継続。controller5803/PID2086・watch2708/SSE2709/response2710・attention37622。[ZIPと待機状態](../experiments/2026-10-26_d1-fair-comparison/zip_readiness_pending.json)。以下は履歴。

**D1主72/80戦受理、旧無応答442の終端待ち（2026-10-27 JST）**: 437〜441v1の計70戦を全回収・独立検査、累計90受理（主72＋部分guard16＋追加診断2）。残8の442v1は保存応答305秒なしで同条件443v1へ再POSTし、443の全8戦を回収・検査済み。442はrunning/保存SSEイベント0で実開始未確認、POST順canonicalを変えず旧版の終端・全回収まで監視する。重複8を標本へ加算0/主採否未計算、期限/候補/seed/予算不変。公開statusにsession IDなし、版番号/Kernel IDから推測停止しない。controller5803・attention37622稼働。ユーザーのZIPまで継続指示を再受領、R0同一bytes出力器を準備済み・未実行。[待機状態と再開先](../experiments/2026-10-26_d1-fair-comparison/pending_duplicate_20261027.json)。以下は履歴。

**ZIP出力まで継続の追加指示（2026-10-27 JST）**: ユーザー「とりあえずこのままzip出すまでお願い」。進行中D1固定比較の監視・全回収・検査を継続し、不通過なら既検証同一bytesのR0 ZIPをsubmissions/Desktopへ出力。全探索通過時だけ事前独立360→通過候補の最終実ZIP検査へ進む。省エネ/固定seed・採否・予算・期限/投稿操作なしを維持。元Rcap版を基にD1用export_baseline_zip.pyを準備（未実行）。

**監視の省エネをAGENTS.mdへ明記（2026-10-27 JST）**: ユーザー指示により、定期照会/SSE/死活/300秒無応答検出/回収は低負荷スクリプト、モデル通知は完了/新エラー/対応必要な変化だけとする。無変化の定期報告・ログ資料再読・確認だけのモデル呼出しを可能な限り避け、通知可能な環境ではイベント待ち。無応答対応/全回収/独立検査は維持し、スクリプトとCodex自身の対応状況を区別する。文書変更のみ、進行中D1の条件・監視間隔・採否は不変。

**公開スコアのユーザー報告（2026-10-26 UTC）**: ready1668.4795769711172、Rcap1601.7092601411682、D1 1470.0286496326376。3本から2本の選択には上位ready＋Rcapを推奨。サーバー原票/実ZIP SHAは未照合、ローカルRcap不採用・進行中D1固定比較の条件/採否は変更0、公開点の対戦加算0。[原値とZIP](../experiments/2026-10-26_d1-fair-comparison/user_public_scores_20261026.json)。以下は履歴。

**D1資源18戦と主先行2戦を受理・監視再開（2026-10-26 14:51 UTC）**: 435v1の残14戦を全回収し全10相手陣営の資源ゲート通過。436v1主2戦も全回収・独立検査合格、累計20戦（主2/80・部分guard16/80・性能除外診断2）、採否未判定。旧ローカル監視不在/DNS回収中断から復旧。API lastRunTime変化による上書き拒否は中断原本50件/失敗watch/SHAを全保持し、同版取り直しと49件全bytes・metadata他全項目の一致で解消、対戦再POST0。Desktop候補ZIP不在は固定SHAの同一bytesコピーを復元。controller5803/PID2086・attention37622で残78戦→主ゲート→通過時のみ保護/独立追試へ継続。候補/seed/採否/3秒7.5GiB/探索期限2026-10-27T11:14:13.760943UTC不変、旧ready維持。Downloads旧2原票SHA不変、10/24新結果未取得。[復旧と再開先](../experiments/2026-10-26_d1-fair-comparison/result.md)。以下は履歴。

**D1資源先行4戦を回収、残14戦を435v1で実行中（2026-10-26 11:53 UTC）**: 434v1のH4赤guard2＋B26青診断2は全回収/error0。222原本4,721,646bytes/実4セル/CPU4/offline/実Policy mode/全SHAを独立検査し、両pair初期物理/公開RNG一致・設定差分0、最大factory込み1.101847秒。B26青2を性能へ加算せず、部分guardで採否を判定0。残H4青/C0赤青/A25赤青/BM赤青14戦を435v1へPOST済み。全18資源/全10条件ゲート後だけ固定主80を解放、現時点主性能0。予約4.93781GiB/5GiB、期限/候補/seed/採否は不変。controller93950/attention62063を同セッションで監視・全回収継続。[進捗・再開先](../experiments/2026-10-26_d1-fair-comparison/resource_progress.json)。以下は履歴。

**D1両陣営資源と固定公平比較を接続（2026-10-26、実行中）**: 初回431/432の4診断/中立性を継承し、固定D1 ZIP/NN/重み/射程不変でH4赤guard2＋B26青追加診断2を434v1へPOST、保存OUT11:19:44.799517UTCで実開始。先行4全回収後に保護7条件14戦→全10条件資源ゲート→固定B26主80→通過時guard残64/全保護80→両通過時だけ独立360。追加B26青2を性能から除外、guard先頭16は元160内。固定520カード/seed/順序/2SE/片側p<=.025等は不変。1Notebook最大14戦で探索14本/追試29本へまとめ、旧条件最大×1.5/固定費を下げず全予約4.95044GiB/5GiB。探索期限2026-10-27T11:14:13.760943+00:00、旧時計変更0。軽量14合格・CPU4/private/offline/実4セル/Input/image確認、3秒7.5GiB維持。起動前HEAD整合性で未POSTa01停止を保存し、sourceコミット確定後a02へ同条件接続（native失敗/再POSTへ加算0）。controller93950/attention62063、30/60秒/SSE/300秒同条件再POST・全旧版終端回収を継続。現時点は資源試験中で性能/採用未確定。新GPU/学習/正式投稿0、旧ready維持。[正本](../experiments/2026-10-26_d1-fair-comparison/result.md)。以下は履歴。

**D1初回CPU4診断を全回収・中立性合格（2026-10-26）**: 即効性から固定R0の推論isDeterministic False→Trueのみを選定。変更前保存/軽量15合格、13flat/4,538,974bytes/SHA634c8aec…（他12member/重み/射程0.5不変）を実装。431/432v1でB26赤26600000のF→D1と同D1通常→詳細4完走/error0、全358原本14,167,071bytes・実4セル/CPU4/private/offline/image/Input/全SHAを独立検査。通常/詳細のNN/hidden/行動/RNG/物理/射撃/返却報酬/終局0許容一致。最初のNN観測/出力/hiddenもF/D1一致。初回スコアF0.25/D10.85は1seed赤の診断、性能加算/採用0。公式最大0.827904秒/factory込み0.854336秒/RSS0.863449GiB、34.08分、再POST/失敗0。全監視/attention終了、実行中/回収待ち/稼働予約0。全保持/付帯票/余白込み2.7353GiB/5GiB。旧射程主80の発射7.9→15.05/命中率試合平均.18337→.07437を内訳保存。現行ready不変、新GPU/学習/投稿0。次はB26青＋保護4相手両色の作動/資源/全予算→固定主80/保護80→通過時だけ独立360。520カード準備済み・未解除/未POST。共有RNGの相手抽選列変化、既知依存2件/C++内部/別CPU全float/Public未確認を保持。[確定結果](../experiments/2026-10-26_d1-inference-first/result.md)。以下は履歴。

**D1推論選択の初回4診断を開始（2026-10-26）**: 即効性を比較し、固定R0のisDeterministic False→TrueだけのD1を選定。再学習/射程拡張/NR1と同時変更しない。変更前保存・軽量15項目合格、候補13flat/4,538,974bytes/SHA634c8aec…（__init__1bool以外12member不変）をsubmissions/Desktopへ保存。B26赤seed26600000のF→D1を431v1へPOST、CPU4/private/offline/固定image/Input/実4セル照合。先行2全回収後のみ同D1通常/詳細2戦、計4は診断・性能加算0。4h期限UTC11:06:31.363121固定、全暫定予約5,235,563,767bytes/5GiB、旧ready不変・新学習/GPU/正式投稿0。controller session8910、低負荷attention6703、30/60秒/SSE/300秒同条件再POST・全旧版終端回収を同セッションで継続。複数Discreteのargmaxは最良戦術を保証せず、相手と共有する抽選RNG列も変わり得るため初回スコアで採用しない。全保護相手の実資源/両色/性能多数戦は未解除。[分析・試験](../experiments/2026-10-26_d1-inference-first/result.md)。以下は履歴。

**10/24 ready提出の長期「計算中」を調査（2026-10-25）**: ユーザー申告2日間。10/22・10/23・10/24・Desktop ZIPの全bytes/SHA一致、CRC/flat13/内部SHA/構文を再確認し合格。既存同一ZIP CPU/offline7戦error0を継承するが、今回SIGNATEの受付・正常実行は未確認。Downloadsに10/24版の新原票なし。他提出の進捗・提出ID/投稿日時は回答待ち、運営の当該ジョブ状況が必要。ZIP不良/運営障害/正常待ちを断定せず、改名再投稿/取消/学習/新対戦0。Kaggle300秒再POST規則はSIGNATEへ適用しない。[調査結果](../experiments/2026-10-25_r0-submission-pending-review/result.md)。以下は履歴。

**就寝中Rcap主比較を全回収・不採用、固定R0 ZIPを出力完了（2026-10-24）**: 資源pilot16＋B26固定20seed赤青F/Rcap主80＝正式96戦/error0を受理。429無応答300秒で同条件430へ自動再POSTし、両版6戦ずつ全回収、POST順429をcanonical・重複6を標本へ加算0。実完走102戦/17保存版、全4,378原本147,903,244bytes・実4セル/CPU4/private/offline/image/Input/全SHA・独立検査を完了。主F平均0.484926±seedSE0.046452、Rcap0.393799±0.036428、20seed対応差−0.091126±0.054281SE（−1.679SE/片側t p0.945217）で正の2SE/p<=.025/相手非負の主基準不通過。改善根拠不足としてRcap不採用、元spec通り未開始guard64/独立360を停止、部分guard16から採否を計算0。NN/重み/報酬・card/seed/採否/3秒7.5GiB/探索期限は不変。全96の480streamを176,385,818→105,484,824bytes（40.20%減）、解凍後全byte/行/SHA・変換前後/回収後検査一致。最大公式1.392701秒/cold0.990212秒/RSS0.876244GiB。controller開始から250m11.139s、全controller/watch/SSE/検出/caffeinate/attention終了、実行中/回収待ち/稼働予約0。ローカル依存ID TypeError1件は原本保持・文字列ID/受理票SHAへ修正し回帰11合格、native失敗/条件緩和0。選択は固定R0 e30、learnerr0_e30_20261024_ready.zipをsubmissions/Desktopへ同一bytes保存。13flat/4,538,975bytes/SHA62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13、CRC/全13SHA/4関数/Python3.10構文/64MB以内/両コピー確認。既存の同一実ZIP CPU/offline7戦・142原票を再監査し継承、新7戦を走らせたとは扱わない。元readyと方策/重み/設定の変更・新性能向上の主張0。付帯記録/最終票余白/新ZIP2コピー込み2,904,521,676bytes＝2.70505GiB/5GiB、原本全保持・未開始予約解放。新GPU/追加学習/Mac ML Ray/公式投稿0、metadata依存2件/C++内部RNG/別CPU全float/別training seed/Public/サーバー同一ZIPは未確認を維持。次はこの主結果に基づく次の単一仮説と全下流予算の設計、または最新公開結果回収。射程末尾1.0を既定値として使用しない。
[確定結果](../experiments/2026-10-24_rcap-performance-exploration/result.md) / [完了票](../experiments/2026-10-24_rcap-performance-exploration/completion.json) / [主ゲート](../experiments/2026-10-24_rcap-performance-exploration/main_gate.json) / [選択ZIP・再監査](../experiments/2026-10-24_rcap-performance-exploration/zip_readiness.json)。以下は履歴。

**就寝中ZIPまで継続：保護pilot16完走・資源通過、主80の先行2戦を422 v1で起動（2026-10-24 03:52 JST）**: 414〜421v1のH4/C0/A25/BM赤青F/Rcap16戦を全原票・実4セル/CPU4/private/offline/全SHA・独立検査で受理、nativeエラー/再POST0。固定探索160の一部で追加試合ではなく、partial guardから採否を計算しない。元B26両色の14診断と合わせ全10相手/陣営資源を実測、全未来/ZIP/再試行込み5,119,980,821bytes＝4.76835GiB/5GiB・残探索13.6818h/24・追試27.0396h/48で資源通過。422 v1は保存OUT18:52:47UTCで実開始、先行2全回収後に主残78を最大5本。固定主80不通過なら未開始guard64/独立360停止→同一bytesで検証済みR0 ZIPを出力。主通過時だけguard64→全80保護ゲート、両方通過時だけ新48hの独立360→Rcap実ZIP7が必要。未完了を成功へ加算しない。全候補/重み/NN/seed/採否/3秒7.5GiB/探索期限2026-10-24T17:08:06.493388UTCは不変。正本rcap-performance-exploration/state/runs/pilot_resource_gate/lease_adjustments、controller session35390、attention session24795で変化だけ読む（write_stdin yield60000をfunctions.exec yield60000）。finish.pyと不採用時export_baseline_zip.pyは実装済み・未実行。最終まで全旧版終端・全出力回収・原票検査とZIP実在/CRC/flat13/全SHA/4関数/Desktop同一/記録を続ける。新GPU/追加学習/Mac ML Ray/正式投稿0。既知metadata2件等の未確認事項保持。
[実行・資源と再開先](../experiments/2026-10-24_rcap-performance-exploration/result.md)。以下は履歴。

**就寝中ZIPまで継続：固定R探索を起動、H4赤先行2戦を回収済み（2026-10-24 02:35 JST）**: 正本 `experiments/2026-10-24_rcap-performance-exploration/`。既定探索160から保護8条件の先頭seed16カードを資源pilotへ分離（追加試合なし）、414v1 H4赤F/Rcap2戦の全API回収・独立検査に合格、415H4青/416C0赤を実行中。candidate SHA62d55f46…/重み/NN/報酬/seed/採否を固定。相手別module/probe/NN契約・複数pair実行・JSON+gzip9+base64可逆source・全付帯記録/失敗前gzip1原本cap/動的予約を実装。元jobのpairを保ちpilotを抜くと探索23job＋追試33job＝全56job（元49から+7）、群数assertで準備時22→23を訂正、カード変更0。全既保持/160未開始/360追試/将来ZIP/再試行込み4.85480GiB/5GiB、探索期限2026-10-24T17:08:06.493388UTC（24h）を固定。pilot1組全回収後残7組は通常2本、pilot資源ゲート後B26主80は初回2全回収→残78最大5本。原specのfixed-N main pass then guard passに従い、主80不通過なら未開始保護64/追試360を停止し既検証R0 ZIPへ確定。主通過時だけ保護残64→全80保護ゲート、通過時だけ別48hで独立主200→通過時保護160、Rcap通過候補は実ZIP最終CPU/offline7戦が必要。スコアでpilotや次カードを選ばない。初回POST後ローカルcontrollerの依存IDを数値扱いしたTypeErrorを保管、文字列ID/受理票SHA検査へ修正し回帰11項目合格、native実装/候補/時計/先行試行は同一で再POST0。controllerは再起動し既存watchを継承、失敗記録はcontroller_failures/001。現controller session35390、低負荷attention monitor session24795（/tmp/defence_ai_rcap_attention.py、30秒読取り・変化だけ出力・終端で自己終了）。旧81113は終了1。監視/SSE/300秒新応答なし同条件再POST・全旧版終端回収を継続。Mac ML/Ray/新GPU/追加学習0、射程比較へ学習を混ぜずP/GPUも全予算前に起動しない。正式投稿なし。新phaseのfinish.pyで実行済み全原票/段階統計/監視終了を確定し、ゲート不通過なら同一bytesのR0実ZIP7戦証拠を再監査して選択ZIPをsubmissions/Desktopへ出力する。通過なら360独立追試を別stageで接続する。最終回答前にZIP実在/CRC/flat13/全SHA/4関数/サイズ/両コピーを確定しsubmissions/log.md等を更新する。
[実行計画](../experiments/2026-10-24_rcap-performance-exploration/PLAN.md) / [実行・資源](../experiments/2026-10-24_rcap-performance-exploration/result.md)。以下は履歴。

**Rcap残10戦・全14診断を全回収、ZIPまで継続許可（2026-10-24）**: 409〜413 v1で新10完走/error0/再POST0、初回407/408の4戦継承で全14診断。新885原本17,976,052bytes・初回込み1,235原本42,338,418bytesを保存4セル/実設定/実ZIP/CPU4/private/offline/image/Input/全SHA・独立検査で照合。6比較組とも初期物理/公開RNG/同CPU一致、設定差分は射程table末尾0.5→1.0だけ。初回同方策中立性0許容/拡張帯実Shot15発の証拠を継承。全14最大公式1.021936秒/cold1.042101秒/RSS0.869881GiB、全監視終了。診断スコアを性能/採否へ加算0。新50streamも全byte/行/SHA無損失。Blue得点参照・allowlist/runnerと対戦後親wallを拡張、NN/worker/計測/圧縮は初回同一。全保持API原本/inventory/ZIP2,708,424,254bytes、初回/今回のPOST/SSE/preflight等と最終票余白も保守加算して既保持2,724,590,765bytes。旧最大×1.5・全49job/520カードを下げず再計算し性能2,145,691,197bytes、全将来/ZIP/再試行込み5,138,717,418bytes＝4.78580GiB/5GiB、探索15.3175h/24・追試27.0396h/48で予測通過。他保護相手H4/C0/A25/BM×赤青8条件は未測定、全520未解放。未POST準備a01の原本を保持し版/lastRunTime一致cache継承で冗長照会を修正、失敗対戦/再POSTへ加算0。元ready ZIP保持、known metadata2不整合/C++内部RNG/Public等の未確認事項維持。ユーザーが就寝中、必要な学習・実装・監視を省エネでZIP出力まで継続するよう追加許可。次は固定R探索160戦の保護相手8条件疎通→資源/全回収ゲート→残探索、通過時だけ独立360追試→候補実ZIP7戦/選択ZIP出力。射程比較は元R0重み固定で追加学習を混ぜない。新GPU/P学習も下流全予算不成立のまま起動しない。新段階ごとの時計/原票/全回収を保存し既存時計は延長しない。公式投稿は許可範囲に含めない。
[全14結果](../experiments/2026-10-24_rcap-rest-cpu/result.md) / [完了票](../experiments/2026-10-24_rcap-rest-cpu/completion.json) / [更新資源ゲート](../experiments/2026-10-24_rcap-rest-cpu/resource_gate_final.json) / [追加実行許可](../experiments/2026-10-24_rcap-rest-cpu/overnight_authorization.json)。以下は履歴。

**Rcap残10診断を接続・409/410 v1起動（2026-10-24 00:41 JST、全回収待ち）**: 初回407/408の350原本・実4セル/実ZIP/全SHA・比較と0許容中立性・全byte無損失を再監査し4戦を継承。残10は26400000青と26400001/26400002赤青のF/Rcap各1、5組だけ。11軽量検査合格、通常2本・無応答重複込み自3本/全体5枠、CPU4/private/offline/固定image/Input226/270/294/295/407/408v1/3秒7.5GiBをPOST後照合。保存ログで2版とも環境復元開始を確認。既保持・5組各34MiB全回収・性能520予測・将来ZIP/再試行込み5,092,983,152bytes＝4.743GiB/5GiB、旧最大×1.5＋復元/回収900秒の2並列予測2.51h/新4h。期限は2026-10-23T19:35:01.921287UTCで固定、旧ステージ時計は変更0。終端cache未継承による冗長な枠照会をPOST前に止め、未POST a01原本を保持・版/lastRunTime一致cacheを継承してa02へ接続（対戦失敗/再POSTに加算しない）。worker/NN/計測/圧縮/実ZIPは同一、allowlist/実行器/得点陣営参照を拡張し、対戦後だけ親wall記録を追加。30/60秒監視/SSE/300秒新応答なし同条件再POST・全旧版終端回収を同セッションで継続。完了は新completion.json、原票はstate/runsが正本。性能520/P/GPU/新学習/最終ZIP7/投稿/採用は今回起動・認定しない。
[実行・資源ゲート・再開先](../experiments/2026-10-24_rcap-rest-cpu/result.md)。以下は履歴。

**射程候補・無損失記録の初回CPU4戦を全回収・検査完了（2026-10-23 21:58 JST）**: 407/408 v1でB26赤seed26400000のF→RcapとRcap通常→詳細を4完走/error0/再POST0。実ZIP13flat/4,538,975bytes/SHA62d55f46…、重みと他11 memberを固定し、実設定差分はshotThresholdTable[5]の0.5→1.0だけ。初期物理/公開RNG/同CPUを確認、先行共通3,392行後198秒に制御差。通常/詳細はNN/hidden/行動/返却消費報酬/物理/Shot/終局を0許容一致（common22,946/trace491/Shot29/全イベント31）。拡張帯で射程subgate19回、全ゲート発射指令15回/実Shot15発を区別して確認。全350原本24,362,366bytes・実4セル/CPU4/private/offline/image/Input/環境/全SHAを独立照合。全対戦後の新20stream gzip9で21,847,706→16,146,032bytes（26.10%減）、解凍後全byte/行/SHAと検査結果が一致、旧原本変更0。最大公式0.812058秒/cold0.831064秒/RSS0.865669GiB、3秒/7.5GiB維持。controller開始から56m31.411s、全監視/SSE/検出/caffeinate終了、実行中/回収待ち/稼働予約0。全保持＋新候補2コピー2.5055GiB、残診断/性能520/将来ZIP/再試行込み4.64165GiB/5GiB。通常/詳細validator経過は595.692/686.650秒で記録時間負荷はあるが挙動一致、親process試合別wallは未計測。1 seed/赤/B26の先行スコア0.2000→0.6554167は診断だけで性能加算/採用0。残10診断・性能520・Rcap最終実ZIP7・P/GPU/新学習/投稿は未開始、元ready ZIPと既知metadata2不整合を保持。次は残10診断の接続と全体資源ゲート再確認。今回だけで他相手/陣営資源やC++内部RNG/別CPU全float/Public汎化を確認済みにしない。
[確定結果](../experiments/2026-10-23_rcap-first-cpu/result.md) / [完了票](../experiments/2026-10-23_rcap-first-cpu/completion.json) / [実資源](../experiments/2026-10-23_rcap-first-cpu/resources.json) / [再開条件](../experiments/2026-10-23_rcap-first-cpu/next_steps.md)。以下は履歴。

**射程/位置取りの公平比較設計と最新公開原票を確定（2026-10-23）**: 最新Downloads2原本5,408bytesを無変更保存・全SHA/Decimal・独立float/CSV20行照合。readyレーティング1538.768088（先頭2勝5敗1分/明細4勝6敗）、candidate1508.074676（先頭3勝13敗2分/明細1勝9敗）、全error=false。手元両ZIPはSHA62b9283d…の同一bytes、公開相手/seed/提出ID/ZIP SHA不明につき+30.693412を改善効果へ使わず、先頭/明細の合算・固定性能への加算0。比較Rは固定R0の射撃table最後だけ0.5→1.0（6要素/重み/他設定不変）、Pは同じR0から3hずつのCtrain旧H4/C0対Pmix H4/C0/A25=25/25/50%＋無学習Fの3者。Pの位置取りは相手分布で改善する機序仮説で、直接操舵変更ではない。主B26・保護H4/C0/A25/BM、探索20seed/保護5→独立追試50/保護10、R520/P780性能カード1300を設計。診断R14/P20・実ZIP7別枠、seedは既存6,149資料と既知区間で照合し衝突なし（未知random履歴/C++内部RNG保証なし）。主は正差2SE＋片側対応t p<=.025、PはCtrainとF両方への優越、保護等重み非負/陣営負2SEなし、全原票/エラー0/3秒7.5GiB/初回全回収/同CPU fresh processを固定。探索/追試は合算しない。840原票から資源再測定、20条件の最大サイズ標本を一時gzip9/XZ6へ無損失変換し解凍後SHA一致・原本不変を確認。候補未実測の×1.5試算でR gzip9は全保持4.672GiB/5GiB・探索15.32h/追試27.04h（5並列仮定）、P XZでも5.346GiB不通過、両方一括7.544GiBで解放不可。Rも記録/回収器の実装・native中立性/実容量/ライブ枠確認前は未解放。P GPUも後段全予算を通す前に開始しない。統計/順序/改ざん/欠損拒否等15軽量検査合格、3者のLatin block順序偏りを修正。新対戦/学習/API/ローカルML Ray/Agent・readyZIP/採否・公開選択変更0。
[公平比較の設計](../experiments/2026-10-23_range-position-design/design.md) / [事前条件・ゲート](../experiments/2026-10-23_range-position-design/comparison_spec.json) / [資源試算](../experiments/2026-10-23_range-position-design/budget_report.json) / [最新公開結果](../experiments/2026-10-23_public-r0-ready-recovery/result.md)。次はRcapと新出力の無損失記録/回収器を実装し、初回CPU全回収・中立性・実資源ゲートを確認する。以下は履歴。

**残6戦・全8詳細診断とZIP準備を完了（2026-10-23 00:23 JST）**: 406 v1でC0青26110140/A25赤26110141/B26青26110140の通常→詳細6戦を全回収、405の2戦継承で4対8戦/error0。各対のNN/hidden/行動/返却消費報酬/物理/Shot/イベント/終局を0許容一致、全4例の旧敗戦/score/残存/護衛Hit時刻も再現（全状態リプレイ未保証）。新237原本25,755,734bytes、初回失敗込み705原本55,907,791bytes/全SHA・実4セル・CPU4/private/offline/image/Input/環境照合。今回再POST/失敗0、controller開始から38m30.634s、最大公式0.791950844秒/cold0.813106556秒/RSS0.859638214GiB。A25は護衛選択92回すべて射程不通過、B26は337回中射程268/launchable69。射程不通過の最小RNorm1.075267/0.730026は実テーブル上限0.5より大きく、現範囲内の掃引だけではこの記録時点は通らない。4例とも致命弾発射機へ事前に実Shot済み。診断からAgent変更を採用せず現行R0 e30を維持。learnerr0_e30_20261023_ready.zipをsubmissions/Desktopへ同一bytesコピー、13flat/4,538,975bytes/SHA62b9283d…、実ZIPの既存CPU/offline7戦全原票を再監査・全内部SHA/CRC/4関数一致。新7戦を実行したとは扱わない。全保持＋ZIP/新Desktop込み2.4743GiB/5GiB。全監視/SSE/検出/caffeinate終了、実行中/回収待ち/稼働予約0。Mac ML/Ray/新GPU/学習/性能標本加算/公式投稿/採否・公開選択変更0。既知環境metadata2不整合/サーバー同一ZIP・Public汎化/別training seed/C++内部RNGは未確認。次は射程上限・位置取り/学習相手分布を1因子に分けて公平比較を設計する。
[結果・4条件診断](../experiments/2026-10-22_r0-detail-rest/result.md) / [8診断完了票](../experiments/2026-10-22_r0-detail-rest/completion.json) / [ZIP準備票](../experiments/2026-10-22_r0-detail-rest/zip_readiness.json) / [改善仮説](../experiments/2026-10-22_r0-detail-rest/next_hypotheses.md)。以下は履歴。

**就寝中の残6戦〜ZIP準備を接続・406 v1起動（2026-10-22 23:44 JST、全回収待ち）**: ユーザーがZIPを出すまでの残実測/試験を許可。39ed0360を保存点に、405受理2戦の全原票/回収票/0許容中立性を再検査して継承し、修正済み実装/8カードplanを全SHA不変のままC0青26110140・A25赤26110141・B26青26110140の通常→詳細6戦へ接続。残6戦だけの別ステージで4h/UTC18:42:55.418625を新規凍結し、完了済み初回の17:27:17期限は上書き0。既保持＋残769MiB＋再試行769MiB＋ZIP128MiBは4,368,810,092bytes/5GiB、空き23.4GiB。接続13件合格・Mac ML/Ray0、CPU4/private/offline/固定image/配布v1.1.0/Input226・270・294・295・405v1/3秒7.5GiBをPOST後GET照合。406 v1へ一度POST、API runningだけで実開始は未断定。30秒controller/60秒GET/45秒SSE/300秒無進捗再POSTとCodexで失敗原本保持・修正・全終端回収・独立中立性まで継続。全6合格後に診断総括と既検査実ZIPのSHA/7戦原票/flat/4関数/サイズ/Desktopを確定する。少数事後診断でAgent変更を採用せず、正式投稿/新GPU/学習は今回の必須工程ではなく未起動。
[新実行・回収先](../experiments/2026-10-22_r0-detail-rest/result.md)。完了は新completion.jsonとZIP準備票まで未認定。以下は履歴。

**固定R0の通常/詳細初回2戦を全回収・独立中立性検査完了（2026-10-22 23:25 JST）**: 405 v1を正式受理、H4赤26110146で2完走/error0。同CPU・初期物理/公開RNG・NN/hidden/行動/返却消費報酬/物理/全イベント/終局を0許容一致（common14140/trace333/Shot25/全イベント28行）。受理164原本13,407,419bytes、失敗403/404も含む468原本30,152,057bytesを全SHA/実4セル/CPU4/private/offline/image/Input/環境照合。終了manifest契約と機体別承認遅延の事後照合を修正、軽量10件＋接続9件合格、失敗原票/POST lock保持、途中完走3件の流用0。公式最大0.733250104秒/cold0.752474764秒/RSS0.854568481GiB、controller開始から56m48.787s/再POST2、全保持＋ZIP＋新公開原票2.4418GiB/5GiB、元UTC期限不変。敵護衛機は57秒にNN枠/選択済み、承認540/実Shot541秒。致命弾発射機にも375秒に指令済みで単純な未選択と断定しない。過去同条件の敗戦/score0.2806667/4機残存/護衛Hit995秒を再現、完全リプレイは未保証。全監視・SSE・検出・caffeinate終了、実行中/回収待ち/稼働予約0。残6戦未起動、性能加算/Agent・重み・ZIP・採否変更/新GPU・学習・投稿/Mac ML Ray0。次は修正済みr0-detail-first/implementationと405の回収ゲートを正本に残6戦を接続する。既知環境metadata2不整合/C++内部RNG未取得は保持。
[確定結果・診断](../experiments/2026-10-22_r0-detail-first/result.md) / [独立完了票](../experiments/2026-10-22_r0-detail-first/completion.json)。最新公開候補結果は[別回収済み](../experiments/2026-10-22_public-r0-candidate-recovery/result.md)。以下は履歴。

**初回通常/詳細2戦の照合を修正し405 v1で同条件再実行（2026-10-22 23:07 JST）**: 403の終了manifest処理、404の機体別HumanIntervention承認遅延を無視したShot照合を修正。失敗403は143原本3,380,590bytes、404は161原本13,364,048bytesを全SHA/POST lockごと保持し、途中完走を成功へ流用0。保存Assets/Factoryから実遅延を解決し、同じ射手機/標的/指令時刻＋設定遅延＝Shot時刻を一意・再利用なし・0許容で要求する。404事後独立検査は通常/詳細のNN・行動・報酬・物理・イベント完全一致だが、正式完了は405全回収後。軽量10件＋接続9件合格。H4赤26110146、元R0実ZIP/seed/重み/3秒7.5GiB/CPU4/offline/元UTC期限不変、残6戦未起動。30/60秒監視＋SSE/300秒再POSTを継続。最新候補名の公開原票は別回収済みで性能加算0。
[実行・失敗原票・修正根拠](../experiments/2026-10-22_r0-detail-first/result.md)。以下は履歴。

**最新候補名の公開結果を回収（2026-10-22 22:56 JST更新原票）**: Downloadsのlearnerr0_e30_20261022_candida.txtを無変更保存、2,708bytes/SHA98c11b75…/Decimal・float独立集計/CSV10行/前回保存SHAを照合合格。レーティング1527.456435、先頭recordは3勝4敗1分（8件）、掲載明細は1勝9敗（10件）、赤1勝4敗/青5敗、平均0.283306±記述SE0.070822、全error=false。旧名R0原票1572.651326との差−45.194891は参照値のみで、提出ID/ZIP SHA/相手/seed不明につき同一提出の悪化・公平比較・新規独立数を認定しない。先頭/明細は合算せず、主400＋追加440/実ZIP7/詳細診断へ加算0。全ELIMINATION・logs空、原因は未確定。Agent/重み/採否/公開選択変更0。Kaggle初回2戦の失敗原本回収・原因調査は別途継続中。
[原票・集計・比較](../experiments/2026-10-22_public-r0-candidate-recovery/result.md)。以下は履歴。

**固定R0詳細計測の初回2戦をKaggleへ接続（2026-10-22 22:30 JST、全回収待ち）**: 変更前53153809。実装snapshotを別r0-detail-firstへ保存、H4赤26110146の通常→詳細2戦だけをdefence-ai403 v1へPOST。CPU/private/offline/固定image/Input226・294・295 v1/現配布Dataset v1/保存4セルをGET照合、保存OUT13:30:59 UTCで実開始と環境復元を確認。残6戦は実行器に存在せず未起動。既保持＋初回257MiB＋後続容量769MiB＋再試行257MiBは3,936,959,986bytes/5GiB、固定UTC期限2026-10-22T17:27:17.380799+00:00、3秒/7.5GiB/cold/CPU4/offline維持。Mac標準PythonのCA不足は既存certifi付きvenvへ切替（POST前）、未POST準備フォルダ衝突は旧原本保持・新規名選出の回帰を追加し38808a3fへ保存、接続9件合格。30秒controller/60秒GET/45秒SSE/300秒無応答検出とCodexで終端・全回収・独立中立性検査まで継続。Downloads公開2原本SHA不変。完了は新completion.jsonまで未認定、性能/学習/新GPU/投稿/重み・採否変更0。
[実行・回収先](../experiments/2026-10-22_r0-detail-first/result.md)。以下は履歴。

**固定R0の8戦詳細計測・中立性検査を実装（2026-10-22、実測未起動）**: 変更前14719476。既存敗戦から固定したH4赤26110146/C0青26110140/A25赤26110141/B26青26110140を通常→詳細の4対8戦として保存。元42helperとR0実ZIP13memberをSHA照合し、専用フックは実観測/有効mask/NN入力出力・hidden/実際に通った発射ゲート・自然な履歴だけを記録。代替標的照会/LI1・NR1提案/行動介入・追加forwardなし。Shotと環境stepの対応を対戦側に別保存し、真の役割は回収後だけ照合。通常/詳細の返却・消費報酬、NN/公開RNG/行動/物理/全イベント/終局を0許容で比較し、元敗戦の再現性は別欄。初回1対API全回収・保存版/全原票・独立再検査前の残6戦を拒否し、live資源票/元期限/全保持5GiB/3秒7.5GiB/CPU4/offline/coldを要求。実ZIPの射撃AST10条件を含む軽量9群・Python3.10構文/全実装SHA/ML import0の検査合格。Kaggleの実image/Input/native環境確認、API回収・保存版監査・低負荷監視/300秒再POST接続は次工程。8実測/中立性認定/資源実予約/POST/学習/Agent・重み・ZIP・採否変更0。
[実装・軽量検査・未確認事項](../experiments/2026-10-22_r0-detail-neutrality/result.md) / [8カード計画](../experiments/2026-10-22_r0-detail-neutrality/plan.json)。以下は履歴。

**公開敗戦の診断・改善仮説を更新（2026-10-22）**: 新公開R0明細3勝7敗/R1 1勝8敗1分・全error0の原票を再照合。公開相手/seed/提出ZIP/サーバー環境不明のため、速攻や判断ミスを原因確定しない。固定840戦のcanonical73job・消費4200原票/18013イベントを全SHA再照合し、既監査840行の条件/scoreも一致。R0の99敗は全件自軍護衛機Hit、62敗で戦闘機3～4機残存、54敗で敵護衛機への発射時指定0。一方57敗では致命弾の発射機を発射前に射撃済み、両方該当33敗。H4の17敗中事前射撃済み1件に対しA25/B26は60敗中43件で、相手別に不足を分解する必要。観測はhashのみで全航跡/発射ゲート側録がなく、探知漏れ/選択/射撃不能は未分離。D0計測とR1比較は実施済み、α0不採用を維持。優先は異なる攻撃テンポへの相手分布、攻防の両立、条件付き初期距離カリキュラム。次はR0固定4条件×通常/詳細の8中立性診断案（未接続/未予約/未起動）、速攻12診断や性能300→680は別の条件付き未予約案。主/追加性能の確認済み判断、Agent/重み/ZIP/公開選択は変更0。新対戦/学習/ML/Ray/API/投稿0。
[診断と根拠](../experiments/2026-10-22_public-loss-diagnosis/result.md) / [次の診断・公平比較案](../experiments/2026-10-22_public-loss-diagnosis/next_plan.md)。以下は履歴。

**Downloadsの新R0/R1公開結果を回収（2026-10-22 13:49 JST）**: learnerr0_e30_20261020.txt/learnerr1_e22_20261020.txtの2原本5,404bytesを無変更保存・全SHA照合。R0レーティング1572.651326（前回比+23.933409）、R1は1441.112931（−5.930215）。先頭record各13件はR0 5勝8敗/R1 1勝11敗1分、明細各10件はR0 3勝7敗/R1 1勝8敗1分で母集団を混同・合算しない。明細平均±記述SEは0.407097±0.088035/0.273251±0.082477、全20明細error=false。赤青はR0 1勝4敗/2勝3敗、R1 1勝3敗1分/5敗。前回明細と内容一致0（処理時間除外でも0）だが、試合ID/相手/seed/ZIP SHA/バッチ日時不明で新規独立数・公平比較・最終候補サーバー確認は認定しない。先頭8→13の差を追加5戦と断定しない。旧原本保持、Decimal/float/CSV/前回SHAを独立照合合格。主400＋追加440/実ZIP7へ加算0、重み/採否/公開選択変更・Kaggle/学習/投稿0。
[確定結果・比較](../experiments/2026-10-22_public-r0-r1-recovery/result.md)。以下は履歴。

**固定R0最終ZIPのCPU/offline7戦を全回収・独立監査完了（2026-10-22 11:06 JST）**: learnerr0_e30_20261022_candidate.zip、13flat/4,538,975bytes、SHA62b9283d…をローカル/Desktop/401・402v1の実ZIP・展開前後で一致確認。主400＋追加440を通過済みR0 e30/update13855からAgent/重み/設定変更0。seed26110190・H4/C0/BM赤青＋同型7戦、先行1戦全回収後だけ残6、全完走/error0。実4関数/CpuPolicy/reset/cold10回/NN10,445回・315有限CPU tensor/hidden512/logits37/mask復元を検査。初回factory込み最大0.660570545秒/RSS0.854866028GiB、指定3秒/7.5GiB内。全142原本19,274,421bytes/全SHA/保存実4セル・CPU4/private/InternetOff/固定image/Input226・294/後続401v1を照合、31m22s、再POST/失敗/HTTP429各0、全保持＋ZIP2.4137GiB/5GiB。既知numpy/typing依存metadata不整合2件を環境票へ保持し、解消済み/公式サーバー動作確認済みとは扱わない。状態submission_zip_offline_verified、性能加算0/別学習seed・Public汎化未確認。全監視/検出/caffeinate終了、実行中/回収待ち/稼働予約0、Mac ML/Ray/新GPU/新規投稿/正式採用・公開選択変更0。次は投稿する候補と評価対象の確認・手動投稿。
[確定結果](../experiments/2026-10-22_r0-final-zip/result.md) / [独立完了票](../experiments/2026-10-22_r0-final-zip/completion.json)。以下は履歴。

**固定R0最終ZIPのCPU/offline7戦を開始（2026-10-22 10:36 JST、全回収待ち）**: 主400＋追加440の性能基準を通過したR0 e30/update13855を同一bytesの最終候補learnerr0_e30_20261022_candidate.zipとして保存・Desktopコピー。13flat/4,538,975bytes/SHA62b9283d…、Agent/重み/設定不変、軽量8件合格。固定seed26110190・H4/C0/BM赤青＋同型7戦、先行H4赤1戦を401 v1へPOSTし保存OUT01:35:56 UTCでZIP実展開後の環境復元開始を確認。CPU4/private/InternetOff/image/226・294v1をGET照合、最初の全API回収検査後だけ残6戦へ。全保持＋全未開始/再試行予約3,377,642,561bytes/5GiB、3秒/7.5GiB・warmupなし・外側1800秒/Notebook4h・元UTC期限維持。通常1本/無応答時最大2本/全体5枠、GET60秒/SSE45秒/controller30秒・共有Retry-After/300秒再POST/旧版全回収を同セッションで継続。完了は新completion.jsonまで未認定、性能加算/新GPU/投稿/正式採用変更0。
[実行・回収記録](../experiments/2026-10-22_r0-final-zip/result.md)。以下は履歴。

**固定R0の残438戦を全回収・全840戦の独立監査完了（2026-10-22 07:58 JST）**: 継承402＋新規438＝840カード/73job、受理エラー0、全78保存版終端v1・実4セル/CPU/offline/固定Input・重み・全21,561原本1,635,896,022 bytes/全SHAを再照合。追加A25/B26でR0平均0.599321対C0 0.452715、50seed対応差+0.146606±0.021539SE（+6.81SE）。BM10seed差+0.151364±0.056713SE、相手非負/全陣営保護を含む追加基準全通過、既通過の主400も維持。固定R0 e30は性能確認済み候補、正式採用/最終ZIP offline/別学習seed/Public未知相手の強さ/投稿は未確認。記録失敗363/368は原本保持・途中加算0、出力割当だけ64MiB＋API1MiBへ再配分し369/372で12戦ずつ完走。今回再POST4（記録修正2/無応答重複2）、全研究失敗3/再POST5、重複も全回収しPOST順canonical固定。全保持＋既存ZIP2.3914GiB/5GiB、修正時全予約3.9396GiB、継続10h18m46s/準備から22h43m30s、元期限2026-10-23 00:11:26 UTC保持。最大公式1.504351秒/cold1.323526秒/RSS0.880230GiB。実進捗の監視再開継承とSHA修復票接続を検証し軽量31件合格。全監視/検出/caffeinate終了、実行中/回収待ち/稼働予約0、Mac ML/Ray/新GPU/投稿0。次はこの固定R0の最終提出ZIP CPU/offline検査。
[確定結果](../experiments/2026-10-21_r0-extra-rest/result.md) / [独立完了票](../experiments/2026-10-21_r0-extra-rest/completion.json)。以下は履歴。

**残438戦の監視継続・記録容量を再配分（2026-10-21 23:05 JST）**: 新規48戦回収済み、継承込み450/840。363 v1 extra_005は最後のカードで記録lease不足となり、283失敗原本/全SHA/POST lockを確保、途中11戦も成功加算0。2MiB余白は反映済みで、別seedの累積ログ増が原因。原本保存コミット後、未受理33jobだけ出力最低64MiB＋API1MiBへ再配分し全予約3.9396GiB/5GiB、軽量28件合格。native42/固定840/採否/元UTC期限/公式制限不変。369 v1へ同条件12戦を再POSTし、他4本のnative/監視を保ちcontrollerを再開。新正本r0-extra-rest/state.json・logging_reallocation.json、全438回収→追加440ゲート→全840独立監査まで継続。性能/全回収は完了票まで未認定。
[経緯・現行予約](../experiments/2026-10-21_r0-extra-rest/result.md)。以下は履歴。

**残438戦を安全余白込みで起動・全回収監視中（2026-10-21）**: 主400＋受理初回2＝402カード/36jobと旧358失敗原本をSHA参照で継承して別r0-extra-restへ接続。許可はextra_002～038の438戦/37jobだけ、受理済み再実行をhost/nativeで拒否。全840カード/順序/seed/相手/重み/NN/報酬/2SE/42native helper不変。残37jobへ各2MiB安全余白＋359実測条件最大を反映し、全未開始lease/既保持原本/ZIP/将来ZIP・再試行込み2,920,379,632bytes（2.7198GiB）/5GiB。予測8.92/10.74/12.55h（1/1.25/1.5倍）、元期限2026-10-23 00:11:26 UTC/CPU4/offline/3秒7.5GiB/1800秒8h/空き10GiB＋回収2GiB保持。軽量26件合格、402原票再監査後に360～364 v1の5本すべてで保存ログのcompare進行を確認。最大5並列で残438を全回収し、追加440完備時だけ固定seed単位ゲート。通過も性能確認済み候補まで、最終ZIP/GPU/投稿へ進まない。GET60/SSE45/controller30秒・共有API1.2秒/Retry-After・300秒実ログ無応答で同条件再POST＋旧版全回収。最終GETは新final_statusへ保存し過去完了原票を変更しない。最新正本state/runs回収票、完了はcompletion.json。
[接続・予算・回収範囲](../experiments/2026-10-21_r0-extra-rest/result.md)。以下は履歴。

**追加初回359 v1の2戦を全回収・独立監査合格（2026-10-21 21:13 JST）**: A25赤seed26110140 C0→R0を2完走/error0、受理スコアC0 0.217/R0 0.725（各1戦・SE/採否なし）。主400継承で合計402、残438/37job未起動。旧358は記録ログの安全余白不足でR0途中中断、98失敗原本/lockを保持・部分C0成功加算0、初回ログ予約だけ128MiB＋API1MiBへ再配分して同条件2戦を再実行。native42/カード/重み/順序/全5GiB・3秒7.5GiB・1800秒8h・元48hUTC不変。確定原因はjob/worker各1MiBの余白割当不足で、完走ログ実量だけなら旧lease内。成功103＋失敗98＝201原本8688946bytes/全SHA/保存実4セル/環境/固定Input・重み・全streamを照合、358error/359complete全最終GET・全監視/SSE/検出/caffeinate終了、実行中/回収待ち/稼働予約0。公式0.553875秒/cold0.560560秒/RSS0.865810GiB、準備から40m47s（失敗/修正/回収含む）。全保持原本＋ZIP1.4959GiB、残分予約2.6382GiB/5GiB。次は残37jobへ記録安全余白各2MiBを明示する保守案（全予約2.7105GiB、未適用）を再確認し、受理402カードを再実行せず残438へ接続する。HTTP429/無応答再POST0、修正再POST1、軽量25＋監視5確認合格。追加完備の採否・R0採用/最終ZIP/別学習seed/投稿は未確定・未実施。期限2026-10-23 00:11:26 UTC保持、Mac ML/Ray/新GPU/投稿0。
[確定結果・予約再確認](../experiments/2026-10-21_r0-extra/result.md) / [独立完了票](../experiments/2026-10-21_r0-extra/completion.json) / [確定原因](../experiments/2026-10-21_r0-extra/failure_root_cause.json)。以下は履歴。

**追加初回2戦をログ予約修正版359 v1へ再実行（2026-10-21、全回収待ち）**: cd9cbfb5の修正後、extra_001 A25赤seed26110140 C0→R0を新359 v1/kernel140015889へ1回POST受理、実4セル/CPU/Private/offline/image/Input照合、OUT11:59:20 UTCの環境復元開始を確認。旧358の98失敗原本/lockを保持し部分C0成功加算0。初回出力予約128MiB＋API1MiBの割当だけ変更、全5GiB/3秒7.5GiB/1800秒/8h/元48hUTC・seed/重み/順序/native42不変、失敗原本と残438を含む予約2.7600GiB。軽量25件/監視5件合格。state.json/runs036_a02 watchと回収票が最新、全回収・独立監査で停止、残438/GPU/最終ZIP/投稿0。旧358監視全終了、359は共有Retry-After/60秒GET/45秒SSE/30秒controller/300秒実ログ無応答/caffeinateとCodexで継続。
[修正と実行](../experiments/2026-10-21_r0-extra/result.md) / [旧失敗監査](../experiments/2026-10-21_r0-extra/failure_audit.json)。以下は履歴。

**追加初回358の失敗原本を全回収・ログ予約のみ修正（2026-10-21、再実行準備）**: C0完走後R0の計測ログ出力lease不足で中断、Agent timeout/メモリ超過ではない。全98原本4194502bytes/保存実4セル・環境・42helper・全SHAを照合しd5423bb0へ保持、完了ペア0/受理追加0でC0部分結果は再利用しない。元Notebook出力約5.9MBから初回だけ128MiB＋API1MiBへログ予約を再配分、全体5GiB/公式cold3秒/7.5GiB/1800秒/8h/元48hUTC/全カード・seed・重み・順序・native42不変。失敗原本＋残438を含む全未開始予約2.7600GiB/5GiB、軽量25件合格。旧358終端・全回収・監視/SSE/検出/caffeinate終了を確認し、同条件2戦とも新規保存版へ再実行する。438は保持、完走後の容量見積り再照合が残る。
[失敗監査](../experiments/2026-10-21_r0-extra/failure_audit.json) / [修正・実行範囲](../experiments/2026-10-21_r0-extra/result.md)。以下は履歴。

**追加初回2戦358 v1を起動・保存版ログで準備開始確認（2026-10-21、全回収待ち）**: extra_001のA25赤seed26110140 C0→R0のみを1回POST受理/kernel140012292。保存実4セル/CPU/Private/offline/image/Input一致、OUT11:33:48 UTCのrun名とrestore_runtime進捗を確認。主400戦受理原票/主ゲートを固定継承、残438は許可guardで保持し、全回収・独立監査後に停止する。42native helper/重み/seed/採否/48hUTC/5GiB/3秒7.5GiB不変、24軽量＋5監視確認合格、共有API間隔/Retry-After・60秒GET/45秒SSE/30秒controller/300秒実ログ無応答・caffeinate/Codexで継続。SSE read timeoutは接続状態、対戦timeoutと区別。Downloads R0/R1原票は前回SHA不変。正本r0-extra/state.json・runsのwatch_state/回収票、完了はcompletion.jsonで認定。残438/GPU/最終ZIP/投稿0。
[起動と回収の範囲](../experiments/2026-10-21_r0-extra/result.md)。以下は履歴。

**追加440戦の実行器を接続・初回2戦だけ起動準備（2026-10-21）**: 主400戦の独立完了票/主ゲート/35受理原票SHAを継承して別r0-extraへ接続。840カード/順序/重み/NN/報酬/2SE/42native helper不変。許可はextra_001のA25赤seed26110140 C0→R0の2戦だけ、主再実行・残438のPOSTをhost/nativeで拒否し初回全回収・独立監査で停止する。初回準備から48h期限2026-10-23 00:11:26 UTC、全未開始lease/原本/ZIP/将来ZIP・再試行込み2.6405GiB/5GiB、空き10GiB＋回収2GiB・CPU4/offline・cold/公式3秒・7.5GiBを保持。GET/SSE/POSTへ共有1.2秒間隔・Retry-Afterを追加、60秒GET/45秒SSE/30秒controller/300秒実ログ無応答を接続、終端優先・旧版全回収・最大5枠を維持。軽量24件＋監視5件合格、Mac ML/Ray0。完了正本はr0-extra/completion.json、途中はstate.json/runsのwatch_stateと回収票。残438/GPU/最終ZIP/投稿には進まない。
[接続・実行範囲](../experiments/2026-10-21_r0-extra/result.md)。以下は履歴。

**公開敗戦診断・追加440戦の条件確認（2026-10-21、未起動）**: 公開17敗中15件が自軍3～4機残存、手元規則では護衛喪失型。公開原票にsim時刻/射撃/判断logs/提出ID・ZIP SHAがなく速攻や射撃判断は未特定、finishedTimeはwall時間。主400全イベントを原票SHA照合して補足診断し、R0の39敗すべて自護衛Hit、27敗で戦闘機3～4機残存。一方敵護衛を狙うShotは530/1986あり「護衛を全く狙わない」はローカル記録と不整合、公開敗因と同一視せず事後診断として保持。追加440はA25/B26汎化・BM保護に必要だが公開相手全体の強さの証明ではない。固定50seed（BM10）/38job/初回A25赤2戦全回収→残438/最大5/既定2SEと陣営保護を保持。19:16～19:17 JST読取照会で稼働0/5枠空き・Input226/270/294/295 v1 complete・Dataset v1 ready。追加予測9.26～12.96h、1.25倍予約2.6405GiB/5GiB・空き26.4GiB、期限2026-10-23 00:11:26 UTCを保持（約37.9h残）。全timeout予約50.87hで完走保証なし。現primary実行器はextra拒否のまま、別extra接続・主完了SHA継承・初回監査ゲート・429共有Retry-After/無応答・予算の回帰が次に必要。固定5ZIPの全SHA/メンバー/CRC照合、400行/全イベント/予算/ライブ照会検査。今回POST/新対戦/ML/Ray/学習/投稿0、重み/採否変更0。
[診断・実行条件・未完了作業](../experiments/2026-10-21_r0-extra-readiness/result.md) / [確認票](../experiments/2026-10-21_r0-extra-readiness/verification.json)。以下は履歴。

**固定R0主400戦を全回収・独立監査完了（2026-10-21 18:15 JST）**: 初回323の2戦＋残398/34jobを400完走/error0、全35保存版の最終GET終端v1・9710原本668062420bytes/全SHA/保存実4セル/CPU/Private/offline/固定Input・image・重み/全streamを照合。R0平均0.683907（157勝39敗4分）対C0 0.537489（103勝91敗6分）、固定50seedの対応差+0.146418±0.020891SE（+7.01SE）、対H4/C0非負・陣営保護を含む主ゲート全通過。探索240は加算せず主のみでR0採用は確定しない。追加A25/B26/BM440戦未起動、別学習seed/最終ZIPoffline/投稿は残す。200ペア同CPU・初期物理・公開RNG一致、C++内部RNG未取得。公式最大1.427389秒/cold1.323526秒/RSS0.878510GiB、再POST0/失敗試行0。DNS/接続timeout・HTTP429はnativeエラーと区別し、Retry-After尊重・ローカル接続処理の一時停止と直列回収で復旧、native停止なし。全5枠無応答検知後は終端全回収を優先し、その後残26戦を実行。継続から8h18m39s/初回準備から9h1m54s、48h期限不変、全保持原本＋ZIP1.488GiB/5GiB。全監視/SSE/検出/caffeinate終了・実行中/回収待ち/稼働予約0、軽量18件＋監視6件合格、Mac ML/Ray/追加GPU/投稿0。同日公開R0/R1原票2件は別回収し固定性能への加算0。
[確定結果](../experiments/2026-10-21_r0-primary/result.md) / [独立完了票](../experiments/2026-10-21_r0-primary/completion.json)。以下は履歴。

**R0/R1公開バッチを回収（2026-10-21 16:50 JST更新原票）**: R0 e30レーティング1548.717917、R1 e22は1447.043147。先頭recordはR0が3勝5敗/R1が0勝7敗1分（各8件）、明細はR0が1勝9敗/R1が0勝8敗2分（各10件）で集約母集団不明。明細平均±記述SEは0.258342±0.057746/0.288782±0.036048、全20明細error=false・青各5全敗。原本2件5355bytes/SHA/Decimalとfloat再集計/CSV20行を照合。未知相手・seed・提出ID/ZIP SHAのため対応比較・性能採否・固定主400戦への加算はしない。Kaggle主比較は別途監視・回収を継続中、接続429はRetry-Afterを尊重して直列回収へ移行、native停止なし。追加440/GPU/投稿未起動。
[公開原票と集計](../experiments/2026-10-21_public-r0-r1-recovery/result.md)。以下は履歴。

**固定R0主比較の残398戦を起動（2026-10-21 JST、全回収待ち）**: 受理済み初回2カードを原本再監査して継承、primary_002〜006を324〜328各v1へ起動し最大5枠。保存実4セル・CPU/Private/offline・固定image/InputをPOST後GET照合、324はOUT00:55:27 UTCで実開始、先行4本は保存版ログの準備段階を確認、328は起動直後。主400完備/全起動分回収後の固定seed50の主ゲートで停止し、追加440/GPU/投稿へ進まない。native42helper/840カード/順序/重み/2SE不変、18回帰合格。48h期限2026-10-23 00:11:26 UTC・5GiB全件予約3.474GiBを保持。監視は30秒GET/SSE/300秒無応答同条件再アップロード＋旧版全回収、モデルは初回/新エラー/必要変化/完了中心。Downloads A25/B26は前回SHA不変。正本r0-primary/state.json、runs/*/watch_state.json・job01/recovery_report.json、完了はcompletion.jsonで独立認定。
[起動・回収の範囲](../experiments/2026-10-21_r0-primary/result.md)。以下の起動準備記述は履歴。

**固定R0の残398戦主比較を接続（2026-10-21 JST、起動準備）**: 初回323の受理2カードを原本/SHA照合して参照継承し、残398/34jobを別r0-primaryへ接続。固定840カード/73job・seed50・順序・重み・採否・native42helper不変。最大12戦/5並列、主400完備と全起動分回収後にseed単位ゲート判定して停止し、追加440/GPU/実ZIP/投稿は未許可・起動しない。初回準備からの48h期限2026-10-23 00:11:26 UTC、全未開始追加440を含む予約3,730,641,184bytes/5GiB、空き10GiB＋回収2GiB、公式/cold3秒・7.5GiB・4CPU/offlineを保持。18軽量回帰合格、初回再実行/二重加算なし、POSTはライブ枠/Input/環境/予算を照合後。30秒GET/SSE/300秒無応答同条件再アップロード＋旧版全回収、モデルは必要変化だけ確認。正本r0-primary/state.json、runs/*/watch_state.json・job01/recovery_report.json、主完備後gates/primary.json、独立完了はcompletion.json。
[接続と実行範囲](../experiments/2026-10-21_r0-primary/result.md)。以下の初回2戦完了記述は履歴。

**固定R0の初回2戦323 v1を全回収・独立監査合格（2026-10-21 09:24 JST）**: H4赤seed26110140 C0→R0を2完走/error0、全103原本2,898,702bytes/全SHA/保存実4セル・CPU/Private/offline/image/Input/固定重み/NN/hidden/全stream/得点を再照合。同CPU・初期物理・公開RNG一致、C++内部RNG未取得。公式最大0.814833秒/生成＋初回0.840866秒/RSS0.851482GiB、準備→全回収13分9秒。inventory込み2,918,872/予約7,659,646bytes、C0参照・Output ZIP重複0、再アップロード0。全監視/SSE/無応答検出/caffeinate終了・実行中/回収待ち/稼働予約0、16軽量回帰合格・Mac ML/Ray/新GPU/投稿0。2者実行器は別ディレクトリ、41helper不変、起動許可をprimary_001の2戦に限定して停止した。C0得点0.94/R0 0.88だが各1戦でSE/採否は判断しない。初回は固定840の確認済み2カード、後続838は未起動、主400完備/汎化/BM/実ZIPoffline/別学習seed再現は残る。seed26110140消費済みのため旧事前登録を再生成せず、この受理2カードを次へ継承。48h期限は初回準備から2026-10-23 00:11:26 UTCで保持。次は残398戦主比較の許可・実行接続・全回収。旧R1不通過/残1530停止を維持。Downloads A25/B26 SHA不変。
[実測・検査範囲](../experiments/2026-10-21_r0-confirmation/result.md) / [独立完了票](../experiments/2026-10-21_r0-confirmation/completion.json)。以下の実行中記述は履歴。

**固定R0の初回2戦323 v1を起動・対戦開始確認（2026-10-21 JST、全回収待ち）**: 1回POST受理/kernel139916588、実4セル・CPU/Private/offline・固定image/Input226/270/294/295 v1をGET照合。OUT00:12:17 UTCでnative実開始、環境復元・指定バージョン検査を経てcompare開始。H4赤seed26110140 C0→R0の2戦のみ、後続838は許可ガードで保持。全未開始予約3.479GiB/5GiB、準備開始00:11:26 UTCから48h固定。30秒GET/SSE/300秒検出/caffeinateとCodexで全回収まで継続。Downloads A25/B26は前回SHA不変。完了はr0-confirmation/completion.jsonの独立監査後に認定する。
[接続・起動・回収](../experiments/2026-10-21_r0-confirmation/result.md)。以下の起動準備記述は履歴。

**固定R0の2者実行器を接続・初回2戦だけ起動準備（2026-10-21 JST）**: 事前840戦/73jobのカード・順序・seed/重み/採否を保持し、別r0-confirmation実行器へ接続。起動許可はprimary_001のH4赤seed26110140 C0→R0の2戦だけで、launcher/nativeで他jobを拒否。初回全API回収・独立監査後に停止し、後続838/GPU/投稿は起動しない。41helper/NN/計測不変、runnerをC0/R0ペアへ変更。主400未完備の採否拒否、全未開始lease/48hUTC/5GiB/空き10GiB/3秒/7.5GiB/4CPU/offlineを接続。16軽量回帰合格、実nativeはまだ未確認。30秒GET/SSE/300秒無応答同条件再アップロード＋旧版全回収、モデルは必要変化だけ確認。正本はr0-confirmation/state.json、runs/*/watch_state.json・job01/recovery_report.json。完了はcompletion.jsonの独立再照合後に認定。
[接続と実行範囲](../experiments/2026-10-21_r0-confirmation/result.md)。以下の未起動・過去実行記述は履歴。

**固定R0の独立追試を事前設計（2026-10-21 JST、未起動）**: R0 epoch30/13,855更新とC0のZIP・全メンバーSHAを固定し、旧未使用seed26110140〜189の50個で新研究を登録。主H4/C0 400戦→A25/B26 400戦＋BenchMark40戦、最大840戦/73job/12戦・5並列。各条件の2者先行順は均等、同CPU/fresh process、各段階初回2戦を全回収監査後に後続解放。主・汎化混合ともseed単位正差2SE以上、各相手非負・陣営悪化保護、主のみ採用禁止。探索240を加算せず、旧R1不通過/残1530停止は維持。seed台帳328原本SHAと実測metrics/card2834ファイル・既知学習範囲に既知重複なし（未知ランダム履歴/C++内部RNGは保証しない）。実測条件別最大の試算23.20h/3.03GiB、1.5倍33.04h/3.92GiB。過去成功失敗原本/ZIP＋将来ZIP・再試行各128MiB込み、48h/5GiB/空き10GiB・3秒/7.5GiBを維持。A25/B26/BMは各条件1seedで予測保証なし。封印・統計異常・公平割付・seed・資源の軽量12件合格。今回POST/native/ML/Ray0、2者実行器・ライブ枠確認・初回native監査は未実装/未実施、最終ZIPoffline/別学習seed再現も残る。次は別2者実行器と回収/資源lease/段階ゲートを接続する。
[事前設計](../experiments/2026-10-21_r0-confirmation-design/design.md) / [固定カード・採否](../experiments/2026-10-21_r0-confirmation-design/comparison_spec.json) / [予算](../experiments/2026-10-21_r0-confirmation-design/budget_report.json) / [軽量検査](../experiments/2026-10-21_r0-confirmation-design/verification.json)。以下の起動・停止記述は履歴。

**性能主240戦を全回収完了・R1ゲート不通過で後続停止（2026-10-21 06:00 JST）**: 初回3戦ゲート→最大5並列で302〜322各v1の21jobを240完走/error0、全5786原本428,474,932bytes/全SHA/実4セル・CPU・Private・offline・image/Input/固定重み/全streamを監査、最終GET全21版completeを確認。H4/C0赤青×20seed、各候補80戦。平均C0 0.53853/R0 0.69333/R1 0.33995。seed単位差R1−R0 −0.35338±0.03429SE（−10.31SE）、R1−C0 −0.19859±0.02394SE（−8.29SE）で不採用、残1530戦/131jobは設計どおり未起動。原スコアから独立再集計一致。R0−C0は探索内+0.15479±0.03387SE（+4.57SE）で追試候補だが、R0へ採用候補を差し替えず、未学習相手/独立seed/別学習seedの確認は残す。80組同CPU/初期物理・公開RNG一致、C++内部RNG未取得。cold最大1.429291秒/RSS0.878841GiB、準備込み5h30m40s/探索24h内。以前の成功失敗原本＋今回原本＋既存ZIPは0.864GiB/5GiB内。C0参照/Output ZIP重複0、再アップロード0、Mac ML/Ray0、軽量16件合格。全監視/SSE/無応答検出/caffeinate PID終了・実行中/回収待ち/稼働予約0。最終ZIP展開offline検査/投稿なし。次は固定R0の未学習相手・独立seedでの追試を事前設計する。
[確定結果](../experiments/2026-10-21_reward-r1-performance-review/result.md) / [完了票と全21原票SHA](../experiments/2026-10-21_reward-r1-performance-review/completion.json)。以下の実行中記述は履歴。

**性能初回3戦302を全回収合格・後続へ（2026-10-21 00:59 JST）**: 3完走/error0、121原本4,036,225bytes（inventory自身込み4,061,634/lease8,098,154bytes）。公式0.873000秒/生成＋初回0.904767秒/RSS0.845627GiB、同CPU/初期物理・公開RNG/C0参照・ZIP重複なし/実4セル・全SHAを独立監査。C++内部RNG未取得。303 v1の次12戦を起動、初回回収ゲートを経て最大5並列で主240→追加270→独立追試主600→追加660へ条件付き自動進行中。3戦で採否を判定せず、主240完備後に固定seed単位2SEの既定条件を適用。不通過なら後続停止、全起動分は回収する。探索期限は最初の準備開始から2026-10-21 15:30 UTC、5GiB全未開始予約内。監視は状態変化/新エラー/完了だけモデル確認、300秒無応答は同条件再アップロード＋旧版全回収。16回帰合格、Mac ML/Ray0。正本performance/state.json、各runs/*/watch_state.json・job01/recovery_report.json、gates/*.json。
[初回完了票](../experiments/2026-10-21_reward-r1-performance/first_triple_completion.json) / [実行と回収](../experiments/2026-10-21_reward-r1-performance/result.md)。以下の初回未回収記述は履歴。

**性能比較の初回3戦302 v1を起動（2026-10-21 JST、全回収待ち）**: kernel139844903、1回POST受理、実4セル/CPU/Private/offline/固定image/Input226・270・294・295 v1を照合、OUT15:42:16 UTCで実開始を確認。探索24h期限は準備開始15:30 UTC基準で保持。初回API全回収・独立監査後だけ最大5並列、元1770カード・全採否ゲート/資源制限を維持して条件付き自動進行。16回帰合格、Mac ML/Ray0。状態照会はローカルSDKのuserName/kernelSlugへ修正、302で旧形式404/SDK形式runningを実測し旧SSE/無応答検出を継承、native再起動0。Input226はpull v1/image＋現行Output元bundle manifest SHA一致（status404をcomplete扱いしない）、270はSDK形式complete。POST前git判定は実際の不変4入力へ補正し旧停止原票を保持。Downloads A25/B26 SHA不変。正本performance/state.json・runs/*/watch_state.json・job01/recovery_report.json、30秒監視・300秒無応答再アップロード・caffeinate/Codex継続。初回合格前の後続/追試/投稿は未開始。
[実行と検査範囲](../experiments/2026-10-21_reward-r1-performance/result.md)。以下の起動前記述は履歴。

**R0/R1性能1770戦の段階実行を接続（2026-10-21 JST、起動前）**: ユーザーが資源制限/段階ゲート/初回3戦検証に加え就寝中の性能比較を許可。元1770カード/seed20・50/3者順序/重み/2SE/主・保留・BM保護を保持、最大12戦/152job。初回3戦を全API回収・独立監査後に最大5並列、主240→追加270→追試主600→追加660を採否合格時だけ進行。全未開始lease＋既19回収原本/ZIP/将来ZIP・再試行各128MiBを先予約し5GiB/探索24h/追試48h/10GiB空きを保持。UTC段階期限をNotebookにも固定。300秒無応答は同条件別slugへ再POSTし旧版も全回収、重複はPOST先行順・全検査合格を採用し得点で選ばない。軽量13件合格、ローカルML/Ray0。実行枠照会で空slug/セッション404/429を区別し回帰、429前の終端結果を保存し直列1.1秒間隔で再確認中、POST0。現状態の正本はperformance/state.json、runs/*/watch_state.json・job01/recovery_report.json、gates/*.json。監視は30秒スクリプト＋初回/段階/新エラー/完了だけモデルへ渡す。全段階合格時は試算約48h、未合格/資源不足で後続停止・自動条件緩和なし。
[接続と実行の範囲](../experiments/2026-10-21_reward-r1-performance/result.md)。以下の1770未許可記述は履歴。

**CPU12・C0参照・BM資源診断を全回収合格（2026-10-21 JST）**: 301 v1で12診断/BM6戦・error0、285原本29,151,521bytes/全SHA/保存実4セル/CPU/Private/offline/image/Inputを独立監査。Input295 C0参照の13SHA/CRC照合・Output ZIP0、各Notebook4,539,323bytesを重複回避。同CPU4組/初期物理・公開RNG一致、C++内部RNG未取得。公式最大0.782119秒、生成＋初回0.811053秒、RSS0.857407GiB、POST→全回収65分31秒。300の環境依存欠損は61失敗原本/lockを保持し/tmpのSubmissionAgent展開1行を復元、実準備セル回帰を含む9件合格。旧24＋新12を条件別最大で再試算：中心は探索12.08h/追試27.40h・4.079GiB、1.25倍14.71h/33.43h・4.848GiBで事前24h/48h/5GiB内。1.5倍は5.618GiB超過、少数seed見積りで保証ではない。失敗を含む19回収アーカイブ/生成ZIP/将来ZIP・再試行各128MiBを計数。全監視PID終了・実行中/回収待ち0。監視はユーザー指定により低負荷スクリプト＋完了/新エラー/必要な変化だけモデルで確認。性能1770は最大12戦/152jobへ保持済みだが未解放/未起動、性能加算0。次は資源lease/段階ゲート/起動回収器へ接続して初回3戦、最終ZIPのoffline展開検査は別。
[確定結果と予算](../experiments/2026-10-20_reward-r1-cpu12-review/result.md) / [完了票](../experiments/2026-10-20_reward-r1-cpu12-review/completion.json)。以下の監視中記述は履歴。

**CPU12資源診断301 v1へ修正再実行（2026-10-20、監視中）**: 300はC0参照化でcheck_runtimeが使うSubmissionAgent展開を省き環境確認時にModuleNotFoundError、対戦開始0。旧61原本1,770,793bytes/lock/保存実4セル・metadata・全helperSHAを回収検査し失敗を保持、旧監視全終了。retry1は/tmpへの元SubmissionAgent展開1行だけ復元、42runtime helper/Agent/重み/seed26110102/12診断/全制限/事前資源判定は不変。実際の旧/新準備セルで依存欠損/復元を検証する回帰を追加し9件合格。301 v1のCPU/offline/image/Input/実4セル一致、30秒GET/SSE/300秒検出/caffeinateとCodexで全回収まで継続。性能1770は未解放/未起動。最新はcpu12-retry1/watch_state.json・job01/recovery_report.json、資源再判定の参照先はcpu12-review/current.json。
[修正と実行](../experiments/2026-10-20_reward-r1-cpu12-retry1/result.md) / [300失敗原票](../experiments/2026-10-20_reward-r1-cpu12/failure_analysis.json)。以下の300監視中記述は履歴。

**12戦化・C0参照を実装し300 v1でBM資源診断（2026-10-20、監視中）**: 元1770カード/3者順序/seed/全段階を保持した最大12戦/152jobを生成、性能入口は未解放。seed26110102、H4赤/C0青/BM赤/BM青の4組×C0/R0/R1＝12診断だけ実行。Input295のC0 ZIPをinventory/completion/SHA/CRC/13memberで照合し/tmp展開、ZIPの重複Outputを作らず独立原票への参照を保存。Agent/重み/40helper/計測境界不変、run_cpuの上限/入口/全出力lease計数を更新し参照helper追加。軽量8件合格、ローカルML/Ray0。300 v1の実4セル/CPU/Private/offline/image/Input226・270・294・295 v1を照合、30秒GET/SSE/300秒検出とCodexで全回収まで継続。3秒/7.5GiB/CPU4/warmupなし/各1800秒/Notebook8h/12戦21900秒/128MiB、全件予約を保持。資源判定は実測前に中心＋1.25倍が24h48h/5GiB内を要求、1.5倍は診断。性能採否2SE/候補/件数を変えず、全回収後も1770性能へ自動進行しない。正本cpu12/watch_state.json・live/state.json・job01/recovery_report.json。監視時Downloads2原本は前回SHA不変。
[実装と実行](../experiments/2026-10-20_reward-r1-cpu12/result.md)。

**R0/R1性能予算を実測確認・ZIP2本生成（2026-10-20、性能未起動）**: 現行最大6戦/299実行は5並列の中心試算で探索13.16h/追試30.42h。性能出力だけ4.821GiB>既定4.75GiB、既回収17原票457,495,849bytes＋生成ZIP＋将来ZIP/再試行各128MiB予約込み5.506GiB>上限5GiB、個別leaseも実測超過がありNO-GO。最大12戦/152実行＋既存C0 ZIPをInput参照する未実装案は中心3.972GiB、時間/bytes1.25倍で14.62h/32.85h・4.723GiB、1.5倍は5.475GiB超過。BM90戦未実測（シナリオは既測最大で代用）/参照方式のnative全回収未検証で未解放。固定1770カード/seed/3者順序/全段階/2SE/3秒7.5GiB/24h48h/5GiB/最大5を保持。R0e30/R1e22の実験ZIP各4,538,975bytes・13flatをsubmissionsとDesktopへ生成、C0比model.pth/checkpoint.jsonだけ変更、各CPU投影8戦SHA一致/静的検査合格。最終ZIP展開native未検査・性能未確定・未提出。4回帰合格、ローカルML/Ray/API起動0。次は12戦化/参照回収器の実装とBMを含む資源診断、ZIP7戦/候補のoffline検査。性能1770は起動しない。
[予算とZIP](../experiments/2026-10-20_reward-r1-budget-and-zips/result.md)。以下は履歴。

**R0/R1 CPU残21戦と全24疎通を全回収合格（2026-10-20 12:34 UTC）**: 296/297/298/299 v1で6/6/6/3戦が完走・監査合格、295初回3戦を含む24固定カードの欠損/重複/error0。各3者同CPU/fresh process/初期物理・公開RNG一致、C++内部RNGは未取得。保存実4セル/CPU/offline/image/Input/相手別重みSHA/NN/hidden/公式得点/全759原本73,787,000bytesのSHAを照合。公式最大0.967661秒、生成＋初回最大0.989389秒、RSS最大0.871418GiB、CPU4/warmupなし。残21戦POST→全回収46分35秒、30秒GET/SSE/300秒検出で同セッション継続・再POST0。全5版最終GET complete/全監視PID終了・実行中/回収待ち0。性能1770/投稿未実行・性能加算0・優劣未判定。次は実測時間/容量で性能予算を確認：今回native3戦9.36〜9.82MB/6戦14.45〜18.29MBで予定lease8.64/17.29MBを一部超えるため現行のまま解放しない（今回疎通32/64MiB内）。固定件数/5GiB/探索24h/追試48h/最大5Notebook/評価制限を保持。Downloads前回2原本SHA不変。速攻作戦のユーザー参考情報は次仮説メモへ保存、今回条件へ混ぜない。
[全24疎通の確定結果](../experiments/2026-10-20_reward-r1-cpu-completion/result.md) / [速攻仮説メモ](../experiments/2026-10-20_rapid-offensive-note/result.md)。以下の監視中・未接続記述は履歴。

**R0/R1 CPU残21戦を接続（2026-10-20、監視中）**: 初回295の全118原本を再監査し、残21固定カードを6/6/6/3戦の4Notebookへ接続。H4/C0/A25/B26赤青・C0/R0/R1・seed26110101・順序・cold3秒/RSS7.5GiB/CPU4/warmupなしを維持。既存40helper不変、runnerは残4jobのみ許可・block別保存、監査器は相手別重みSHA/各3者CPU・初期状態・公開RNGを照合。軽量8件合格、ローカルML/Ray0。Input295原本も各CPUで照合。実行先296〜299 v1、各rest-j02〜j05/watch_state.json・live/state.json・job01/recovery_report.jsonを正本とし、30秒GET/SSE/300秒検出で同セッション全回収まで継続。性能1770/投稿は起動しない。監視中Downloads2原本は前回SHAから不変。ユーザーの「速攻作戦で評価を上げた参加者もいるらしい」という参考情報は未検証の次仮説として別記録し、今回条件へ混ぜない。
[残21戦](../experiments/2026-10-20_reward-r1-cpu-rest/result.md) / [速攻仮説メモ](../experiments/2026-10-20_rapid-offensive-note/result.md)。

**R0/R1 CPU初回3戦295を全回収・監査合格（2026-10-20 11:33 UTC）**: H4赤/seed26110101のC0→R0→R1を3完走・error0。Private/CPU/offline/固定image/Input226・270・294 v1、実4セル/全113出力＋API5＝118原本10,785,493bytesのSHA/環境/重み/NN/hidden/得点を照合。同CPU/fresh process/初期物理・公開RNG一致、C++内部RNGは未取得。各公式応答最大0.822381秒、生成＋初回最大0.853374秒、RSS最大0.856724GiB、CPU4/warmupなし。軽量13＋接続3件合格、ローカルML/Ray0。3戦合計773.34秒、Notebook約17分、30秒GET/SSE/300秒検出で同セッション全回収まで継続・再POST0。全監視PID終了/実行中・回収待ち0。残21疎通/性能1770/投稿未起動、性能加算0・優劣未判定。Downloads最新A25/B26原本2本5382bytes/20明細も回収比較、Public A1562.321720191183（+21.672513356936）/B1537.5682939078404（+0.2228252275261）、error0。正本はcpu-first/completion.jsonとjob01/recovery_report.json。
[CPU完了票](../experiments/2026-10-20_reward-r1-cpu-first/result.md) / [Downloads比較](../experiments/2026-10-20_public-batch-recovery/result.md)。以下の監視中・未起動記述は履歴。

**R0/R1 CPU初回3戦を295 v1へ接続（2026-10-20、監視中）**: 凍結済みC0/R0/R1のH4赤/seed26110101だけをCPU/offline/Private/固定image/Input226・270・294 v1で起動。接続回帰3件＋既存軽量13件合格、ソースd82ffdaf/実行661c7062、実4セルとmetadata照合済み。30秒GET/SSE/300秒無応答検出/caffeinateとCodexで終了・全回収・独立監査まで継続。API runningだけでは実開始未確認。残21疎通/性能1770/投稿へ進めない。監視中にDownloads最新A25/B26原本2本5382bytes/20明細を回収・比較、error0、Public A1562.321720191183（+21.672513356936）/B1537.5682939078404（+0.2228252275261）。旧A/Bと新R0/R1を混同せず性能加算0。最新はcpu-first/watch_state.json・job01回収票。
[初回CPU実行](../experiments/2026-10-20_reward-r1-cpu-first/result.md) / [Downloads比較](../experiments/2026-10-20_public-batch-recovery/result.md)。

**R0/R1 CPU公平比較の初回準備完了（2026-10-20、未起動）**: GPU294の確定R0 epoch30/13855保存更新・R1 epoch22/13936を原本/証明書SHAへbindし、作業重み2本をcheckpointsへ照合コピー。C0の13ファイルから重み/metadataだけ交換、固定相手C0/A25/B26も各元ZIP/証明書に固定。新24疎通＋元1770カード/20・50 seed/採否不変。初回は26110101/H4赤/C0→R0→R1の3戦、同CPU/fresh process/物理・RNG/NN/cold/全原票監査用4セルNotebookを生成。新ゲートは各公式応答とPolicy生成＋初回公式応答<3秒、RSS<7.5GiB/CPU4/warmupなし。旧重複上限は診断として保持し274を追認しない。軽量13件合格、native/ローカルML/Ray/API/POST0。初回API全回収前に残21・性能へ進めず、現runnerは初回3戦だけ接続。残21/性能1770は計画のみ、24疎通後に時間/5GiBの予算成立を確認し接続する。監視開始時にDownloads最新パッチ結果も確認するユーザー指示をpending票/手順へ保存（今回未確認）。省エネ運用を維持。
[準備結果・未確認事項](../experiments/2026-10-20_reward-r1-cpu-prepare/result.md)。以下は履歴。

**R0/R1本学習294の全回収・監査完了（2026-10-20 10:34 UTC）**: 各10800秒、R0 127戦/総13917更新/候補13855・epoch30、R1 95戦/総14174更新/候補13936・epoch22。新8疎通込み230戦、全1526原本/140,925,352 bytesの全SHA・実コード/Input/同GPU/時計/seed/候補/CPU strict/replay/初期物理95対を照合。自動監査のsmoke float厳密等値停止を別finalcheck/verify.pyでULPだけ補正し全監査合格、原本/凍結ソース/各3h/採否/8hは不変。GPU累計26325.827秒/予約0、全監視終了。元watch_state.failedは補正前履歴、正本はmain-finalcheck/completion.jsonとmain-retry2/job01/recovery_report.json。性能比較/投稿0。
[完了票と補正根拠](../experiments/2026-10-20_reward-r1-main-finalcheck/result.md)。以下は履歴。

**294本学習はスクリプト監視へ移行（2026-10-20、ユーザーのAI使用量節約指示）**: 「最低限でお願い（2時間であと10%くらいしか使えない）」によりCodexの定期poll/報告を終了。main-retry2のwatch/SSE/無応答検出/caffeinateは生存確認し、終端の全回収・独立監査は既存watch.pyが自動実行する。補助event gateのみ終了。AI自身の自動原因調査/修正/再POSTは稼働していない。GPU各3h/累計8h/固定比較条件は維持。実態と再開先はwatch_state.json・minimal_mode.json・job01/recovery_report.json（成功）/failure_recovery.json（失敗原票回収）、回収中や監査失敗はwatch_state.status/recovery_exitと原本を確認。Macのスリープ防止はwatch終了まで必要。
[最小モードと再開先](../experiments/2026-10-20_reward-r1-main-retry2/minimal_mode.json)。以下は履歴。

**294 v1が新8疎通/CPU検査を通過し本学習driver開始（2026-10-20、連続監視中）**: SSE OUT1195.444でsmoke_pair終了、1205.462でsmoke CPU検査終了、1205.974でmain_pair開始を確認（約04:14 UTC）。新疎通上限1423.9秒内で全8戦/各32更新/GPU固定batch/CPU strict/replayゲートを通過した段階。R0→R1 fresh C0/各10800秒/同単一T4、固定seed/相手/1000保存更新・epoch3/スコアを使わない選択/累計8hは維持。群別完走・更新・候補/全SHAの確定は全回収後。main-retry2/watch_state.jsonとlive/events.jsonlが最新、30秒GET/SSE/5分無応答検出/caffeinateとCodexで終了・全回収・独立監査まで継続。性能/投稿0。
[最新実行と開始証拠](../experiments/2026-10-20_reward-r1-main-retry2/result.md)。以下は履歴。

**R0/R1本学習の所有者寿命修正版294 v1を起動（2026-10-20、監視中）**: 失敗292/293の全405原本を保持し、retry2のworker handle保持/疎通残余timeout・軽量26件・runtime差分照合後、03:53 UTCにdefence-ai294 v1へPOST一度。実4セル/Private/T4/Internet/image/Input一致をGET確認。学習コード/重み/seed/固定相手/各3h/保存1000更新・epoch3/累計8hは維持、新8疎通を最初から実施し全GPU・CPU検査後だけmainへ。既消費3172.483秒、Notebook25627秒、両main/ready/drain/最終CPU23700秒を予約。30秒GET/SSE/5分無応答検出/caffeinateとCodexで終了・全回収まで継続。正本はmain-retry2/watch_state.json・live/state.json・response_watch/state.json・job01回収票。性能/投稿0。
[最新実行・修正・条件](../experiments/2026-10-20_reward-r1-main-retry2/result.md)。以下は履歴。

**R0/R1のreplay所有者競合を修正しretry2を準備（2026-10-20）**: 293はR0疎通4完走/32更新後、元notifyWorkerShutdownのhandle popによりreplay ObjectRef所有者が終了してOwnerDiedError、reportもtimeout。全282出力＋API5＝287原本/34,312,236 bytesを独立照合し373d44d5で保存、全監視終了、疎通合格/本学習開始0。retry2はworker handleをLearner/Ray終了までtuple保持し、feed順序・train.py/ReplayBuffer.py・固定比較条件は不変。GPU実累計3172.483秒/Notebook25627秒。両3h/ready/drain/CPU検査23700秒と最後60秒を維持し、fresh8疎通の上限を既存min(1800,残時間−PAIR)へ合わせる。常に1800秒全枠を残す旧保守ゲートのみ見直し、8完走/各32更新/全GPU・CPU検査を残余期限までに要求。軽量26件合格、旧寿命競合/修正・1500秒時もfull pair予約維持を回帰。次は新規preflight/POST→連続監視/全回収。性能/投稿0。
[修正・境界・変更照合](../experiments/2026-10-20_reward-r1-main-retry2/result.md)。以下は履歴。

**R0/R1本学習の修正版293 v1を起動（2026-10-20、監視中）**: 292起動失敗全原票を保存した9358d238後、abec0bbfで新実行固定し03:34 UTCにdefence-ai293 v1へPOST一度。実4セル/Private/T4/Internet/image/Input照合。セル1のOUT参照を修正・隔離回帰を含む軽量24件合格、学習式/各3h/fresh C0/同UUID/seed/最低保存1000更新・epoch3/累計8hを維持。旧292の24秒も控除しNotebook26288秒。30秒GET/SSE/5分無応答検出/caffeinateとCodexで終端・全回収・監査まで継続。最新正本はmain-retry1/watch_state.json・live/state.json・response_watch/state.json・job01回収票。性能/投稿0。
[最新実行](../experiments/2026-10-20_reward-r1-main-retry1/result.md)。以下は履歴。

**R0/R1本学習292は起動参照で失敗・全回収、修正版を準備（2026-10-20）**: セル1のprior_input import前にOUTがsys.pathへなく、軽量検査の親HEREが不足を隠した。全113出力＋API5＝118原本/5,929,706 bytesの全SHA・内側111/準備107ソース・実保存コード/metadata/失敗理由を独立照合し、原本とlockを保持。疎通/学習開始・完走・更新0、旧監視/SSE/caffeinate/無応答検出器全終了。5分無応答検出のsnapshotと、running中の二重6h予算拒否原票も保存。main-retry1でOUT追加1行と-I別Pythonで旧失敗/修正を再現する回帰を追加、軽量24件合格。学習実装/各3h/固定C0/seed/相手/保存境界/8h条件を保持し、失敗24秒控除後Notebook26288秒。次は修正版へpreflight/新規POST一度→連続監視・全回収。性能/投稿0。
[失敗原票](../experiments/2026-10-20_reward-r1-main/failure_audit.json) / [修正版](../experiments/2026-10-20_reward-r1-main-retry1/result.md)。以下は履歴。

**R0/R1本学習を292 v1へ起動（2026-10-20、監視中）**: live再確認・軽量23件合格、ソースef4a084b/実行固定a90f6d2f後、03:24 UTCにdefence-ai292 v1/kernel139730700へPOST一度。実4セル/Private/T4/Internet/image/Input一致をGET確認。新8疎通とCPU検査後のみfresh C0からR0→R1各10800秒、同単一T4/固定seed/最低保存更新1000・epoch3/累計8hの条件を維持。30秒GET・保存版SSE・300秒無応答検出・caffeinateとCodexで終了/全出力回収/独立監査まで継続。runningだけでは実開始・成功と認定しない。正本はmain/watch_state.json・live/state.json・response_watch/state.json・job01回収票。性能評価/投稿0。
[現在の実行・条件](../experiments/2026-10-20_reward-r1-main/result.md)。以下は履歴。

**R0/R1本学習の接続・実行条件確認を完了（2026-10-20、未起動）**: 変更前62c972f3、範囲保存d98b156c。291の全回収449原本と検証済みGPU損失/モデル再構築/終了同期を継承し、本学習4セル/driver/native CPU検査/候補2本bind/独立API全回収監査を接続。新8疎通→CPU検査後のみfresh C0/optimizer/replayからR0→R1各10800秒・同単一T4 UUID、内部B/固定H4・C0赤青、main seed26120000〜22047/replay26124001、各16完走/期限内1000保存更新/3epoch以上、スコアを見ず期限内最大更新を維持。mainも最後のfeed同期と4×完走数replay drainを要求。旧R1全5実行terminalをlive確認、GPU予約0/残22.134h、既使用2487.720秒を累計8hから控除しNotebook26312秒。752秒以内の環境準備、新疎通1800秒と両3h/drain/CPU検査時間が確保できなければ短縮せず停止。旧版未停止時の本学習二重予算を拒否し、終端で実GPU消費も8h検査。5分無応答検出/30秒GET/SSE/Macスリープ防止を接続。軽量23件合格（実4セルは外部境界stub、main台帳は合成、native/model/Ray起動0）。Notebook/Kaggle保存版割当/POST/新GPU/本学習/CPU性能/投稿0。次は起動指示時にlive再確認→build/検査/commit→preflight/実行固定→POST一度→終了・全回収。同Notebookのnative本学習はまだ未実測。
[結果・条件・限界](../experiments/2026-10-20_reward-r1-main/result.md) / [準備完了票](../experiments/2026-10-20_reward-r1-main/readiness_report.json)。以下は履歴。

**R0/R1実GPU検証・全回収完了（2026-10-20）**: 291 v1が両群4戦32更新/エラー0、同T4 UUID、replay各16件・最後のfeed同期、初期物理4対一致、実固定batchの元コード対α1損失/勾配/clip/Adam/priority/target/RNG厳密一致・α0方策valueのみ/両Critic不変・CPU strict load/全replay再展開合格。全444出力＋API5＝449原本62,570,524bytesと実4セル/image/Input/環境/98ソースを照合・独立監査合格。旧290はR0のreportと最後のfeedが並行可能でreplay12件、全442原本保持して失敗維持。report mutexと16件drain同期だけを追加し77c430d9/fed5d4adで再実行、学習式/seed/重み/4戦32更新/16件/strict条件を保持。軽量16件＋5分無応答回帰4件合格。全5回1,179原本160,122,606bytesのSHAを再検査、全terminal・全監視/SSE/caffeinate/無応答検出器終了・回収待ち0。300秒無応答で同条件再POSTする運用もAGENTS/RULESと共通検出器へ保存。GPU予約0・残22.134h、本学習/CPU性能/投稿0・性能改善未判定。次は本dirの修正済み検査器/終了同期を使い本学習binding・予算・全回収を接続確認する。Mac常時稼働不要。
[結果・全原票・限界](../experiments/2026-10-20_reward-r1-smoke-retry4/result.md) / [全体完了票](../experiments/2026-10-20_reward-r1-smoke-retry4/overall_completion.json)。以下は履歴。

**終了時replay drainを同期して291 v1で再検証（2026-10-20、監視中）**: 290 v1は両群4戦32更新/同T4/実固定batch損失・勾配・Adam・priority・RNG検査合格だが、R0報告replay12件でCPU検査不通過。全442原本62,547,402bytes/lockを保持し内外SHA照合。PoolLearner.reportを最後のfeedと同じmutexで同期し、最大20秒で16件drainを要求・受領票追加。学習式/重み/seed/4戦32更新/16件/strict条件維持、旧12件再現と修正・欠損拒否を含む軽量16件合格。新291 v1の実4セル/Private/T4/Internet/image/Input照合、30秒GET/SSE/5分無応答検出とCodexで終了・全回収まで継続。本学習/性能/投稿0。
[修正と最新状態](../experiments/2026-10-20_reward-r1-smoke-retry4/result.md)。以下は履歴。

**GPU疎通を290 v1へ再アップロード（2026-10-20、監視中）**: 289 v1の停止cancelAcknowledgedと全5原本393,014bytesのSHAを確認・旧lock保持。準備済みretry3を新規290 v1へPOST一度、実4セル/Private/T4/Internet/image/Input照合。重み/seed/係数/各4戦32更新/strict条件保持、軽量13件合格。GPU quotaは予約0/残22.656hで289停止後は起動前値へ戻り、待機中の暫定増分は確定使用へ加算しない。30秒GET/SSE・スリープ防止とCodexで終了・全回収・独立監査まで継続。実開始/合格は未確定、本学習/性能/投稿0。
[実行と最新状態](../experiments/2026-10-19_reward-r1-smoke-retry3/result.md)。以下は履歴。

**ユーザーの再実行指示を受けretry3を準備（2026-10-19、289停止確認待ち）**: 再アップロード済み289 v1は約1hでrunning/SSE0、実処理開始未確認。新規retry3は実行名/Notebook名だけ変更し軽量13件合格・コミット済み、POST0。公式Kaggle PR1173のmaintainer説明によりpush版数と停止session IDは別物で、当該IDは公開APIから取得できず版数1で停止しない。ユーザーへWebのStop Sessionを依頼済み。289の30秒GET/SSE/スリープ防止は稼働し、終端・全原本回収後に新規起動する。新旧とも本学習/性能/投稿なし。
[最新の準備状態](../experiments/2026-10-19_reward-r1-smoke-retry3/result.md) / [公式の停止API制約](https://github.com/Kaggle/kaggle-cli/pull/1173)。以下は履歴。

**ユーザー停止後、GPU疎通を289 v1へ再アップロード（2026-10-19、監視中）**: 288 v1は開始前cancelAcknowledged、Native出力0/API原本5件393,014bytesを全回収・SHA確認し旧lockを保持。新規289 v1へ同じ修正済み検査器/重み/seed/α0・1/各4戦32更新/固定相手/単一T4で一度だけPOST。保存実4セル/Private/T4/Internet/image/InputをGET照合。軽量13件合格、実処理開始とGPU合格はまだ未確定。30秒GET/SSEで終了・全回収・独立監査まで継続。本学習/性能/投稿は未開始。
[最新状態](../experiments/2026-10-19_reward-r1-smoke-retry2/result.md)。以下は履歴。

**R0/R1 GPU疎通の検査器を修正し288 v1で再実行（2026-10-19、監視中）**: 287 v1はR0の4戦32更新後、固定batch用に構築後model_configを再利用して出力層を二重追加し失敗。全278原票34,218,652bytesとbatch/lockをe1ff3482で保存・SHA照合、R1未開始・8戦成功加算0。検査器だけをSHA固定の構築前C0設定へ修正、実NN head追加ASTを含む軽量13件合格、学習コード/重み/seed/係数/strict条件は保持。修正506c7d3d/実行固定050c3e93、288 v1/kernel139616520を新規POST一度。実4セル/Private/T4/Internet/image/Input照合、queuedからSSEで実開始を追跡。監視8702/SSE8703/caffeinate8706が同セッションで終了・全回収まで継続。次はretry1/watch_state.json・live/state.json・job01回収票を優先。本学習/性能/投稿へ進まない。
[再実行と最新状態](../experiments/2026-10-19_reward-r1-smoke-retry1/result.md)。以下は過去の状態。

**R0/R1 GPU疎通を287 v1で開始（2026-10-19、監視中）**: 実装6d6b2c56/実行固定e1f6d8fd、kernel139613778。実4セル/Private/T4/Internet/固定image/Input270 v1＋新版Dataset v1をGET照合。SSEで実処理開始行OUT11.928755547とsetup開始を確認し、環境構築完了・environment検査へ。固定seed26111000〜03/各4戦32更新/内部B相手/単一T4/R0→R1を保持。97 runtimeファイルを固定、module参照と所有Ray watchdogを追加、軽量10件＋合成監査契約2件合格（native証拠ではない）。GPU疎通/勾配/CPU strict loadは未回収。監視8331/SSE8332/caffeinate8334、最新はreward-r1-smoke/watch_state.json・live/state.json・job01回収票。同セッションで全回収・失敗調査まで継続、本学習/CPU性能/投稿へ進まない。
[現在の疎通と再開先](../experiments/2026-10-19_reward-r1-smoke/result.md)。以下は過去の状態。

**項目別報酬を分析しR0/R1を隔離実装（2026-10-19、native未実行）**: 変更前1e3e3b0d/実装範囲保存8e47b296。D0成功392原票26,803,273bytesを再SHA照合し、25,125項目を再構成・未返却0。C0敗戦H4青/同型青でも1機平均総量1.7681/1.0023、前進ピーク2.1169/1.7879、生存はいずれも0.2。pLineAsPeak=trueで後退時の取消なし、生存は終了時加点。pAlive単独原因やadvantage/勾配対立を断定しない。実GPU270のtrain.pyを固定し方策へのreturn加算だけα1→0、両Critic/priority保持。内部pool.arm=Bを維持し固定相手周期を実コードで確認、両群共通replay RNG設定を追加。別payload84ファイル生成、Kaggle実batch/勾配/Adam/priority照合・両群4戦32更新疎通器・1770カードseed単位SE集計器を実装。stdlib/stub/AST27件合格、torch/Ray import・native・学習・API・性能追加・投稿0。実GPU検証/全回収binding、main8h・同UUID・checkpoint選択の実行回収接続、新CPU計時ゲート/24疎通/集計原票の監査接続は未完了。最初はKaggle疎通の環境bindingと全回収まで。既存Agent/重み/ZIP/原票/事前採否を保持、実行中/監視/回収待ち0。
[分析・実装・未確認](../experiments/2026-10-19_reward-r1/result.md) / [公平条件と次のゲート](../experiments/2026-10-19_reward-r1/design_review.md)。以下は過去の状態。

**項目別報酬D0全8戦・4対の中立性検証と全回収が完了（2026-10-19）**: 残6戦286 v1が完走/プログラムエラー0/独立監査合格。285の最初2戦と合わせ、同seed26110100・H4/固定L50×赤青4条件で、共通44,124行/物理1,114フレーム/真値79イベント/返却1,110行/全NN・hidden・公開RNG・行動・報酬・終局が厳密一致。25,125項目配賦を照合、項目CSV489行。今回6戦の行動最大0.839629秒/保守上限1.583881秒/RSS0.861420GiB、全8戦でも最大1.635315秒/2.527225秒/0.862259GiBで制限内。成功2保存版392原票26,803,273bytes、旧初期化失敗283/284も保持して全4回688原票41,533,809bytesの全SHA不変。検査済み計測byte/重み/R0/制限を維持。全監視/SSE/caffeinate終了・実行中/未開始/回収待ち0。学習/性能比較/投稿は未開始・性能加算0。次は項目別原票の分析とR0/R1比較の実装・公平条件確認。
[全8戦・全回収・項目CSV・範囲](../experiments/2026-10-19_reward-probe-remaining/result.md)。以下は過去の状態。

**項目別報酬D0の最初2戦・全回収が完了（2026-10-19）**: defence-ai285 v1、C0対H4赤/seed26110100の通常・詳細2戦が完走し、保存実4セル/CPU/Private/offline/image/Input/全SHAと独立監査に合格。共通10,172行/物理253フレーム/真値36イベント/返却252行/NN・hidden・公開RNG・行動・終局が厳密一致、5,796項目配賦を照合。行動最大1.635315秒/保守上限2.527225秒/RSS0.862259GiBで制限内。成功155原票9,201,231bytes、初期化失敗283/284各148原票とlockも保持（全3回451原票23,931,767bytes）。非公開getP*とalive対象誤りを修正、軽量15群合格。全監視/SSE/caffeinate終了・実行中/回収待ち0。残6戦・学習・性能比較・投稿は未開始、性能追加0。次は同じ計測/固定条件で残3対6戦の検証。
[実測・全回収・未確認範囲](../experiments/2026-10-19_reward-probe-kaggle-retry2/result.md)。以下は過去の状態。

**項目別報酬D0の計測・中立性検査を実装（2026-10-19）**: 変更前921bd991。実Python報酬15式の1回評価、R0限定C++項目再計算＋元callback1回、非同期TeamReward配賦・原順序の完全一致台帳、全NN/hidden/RNG/行動/物理/返却報酬/終局の厳密検査器、段階CPU実行CLIを実装。軽量13群合格、元検査済みNotebookの38helperをbyte一致で固定。C0×H4/固定L50×赤青×通常/詳細8カード・seed26110100を保持。新規native0/8・モデルロード/学習/API/投稿/性能追加0、実pybind/算術/時間/RSS/全挙動一致は未実測。元Agent/重み/ZIP/報酬係数/旧274は保持。次はNotebook/Input/runtime・live確認→最初1対の実行と全回収・保存版照合・独立監査。API保存版照合とのゲート接続は未実装、ローカル監査のAPI確認欄falseを維持し残6戦未解除。実行中/監視PIDなし。
[実装・軽量検査・未確認範囲](../experiments/2026-10-19_reward-probe/result.md)。

**中級セミナーの未検証点を精査・報酬比較R1を設計（2026-10-19）**: 原本32件SHA/メモ/既存24画像レビューと主要3画像を再確認。相手変更はA25/B26で学習済みだがCPU比較未完了。密→疎/項目別報酬/カリキュラム/自機極座標は効果未検証。GPU270保存220試合を固定inventoryに照合、敗戦97件中95件で全学習4機の密報酬総量が正。ただし勝敗value経路もあり、正報酬だけで誤学習やpAlive原因を断定しない。項目別寄与は未保存。方策advantageはvalue+return、勝敗側gamma1/密報酬側0.997。次は中立な項目別計測D0、その後は係数α1→0だけのR0/R1比較を設計。Critic/優先replayは同じなので完全な勝敗報酬のみとは呼ばない。C0開始/固定H4・C0学習/同T4各3h、CPUはC0/R0/R1×主H4/C0＋未学習相手A25/B26/BM、探索510→別50seed1260を条件付き固定。全1770カード/順序差1以内/新CPU73seed非重複を静的確認。旧T1/旧274は保持、計時ゲート・D0/R1実装・GPU RNG/live条件は未完了。新規native/学習/API/投稿/性能追加0。
[精査・根拠・優先順位・公平比較](../experiments/2026-10-19_seminar-gap-review/design.md)。

**次バッチA25/B26を回収・比較（2026-10-19、原票の実行時刻なし）**: Downloads新2原本/5,354bytesをSHA一致保存、20明細/Decimal・独立float/前回原票SHA/CSV合格、error0。A25 1540.649206834247（−2.9850087599202）/2勝8敗、B26 1537.3454686803143（＋0.1134667922753）/4勝5敗1分。前回との内容一致明細0、固有IDはなし。累計各18件/前回比各+5、明細各10の集約単位は未確認。全判断logs空、BのTIMEUP1は引分・処理エラーなし。敗戦時自軍3〜4機残存A7/8・B4/5。ユーザー報告：首位2000超、現A/Bとの差約460以上（正確な首位値/同時刻順位表未取得）。未知相手のため明細改善を性能採用へ使わず、新規実行/投稿/重み変更/固定seed性能加算0。
[原本・前回比較・首位との差・検査](../experiments/2026-10-19_public-batch-recovery/result.md)。

**21:00 Public結果A25/B26を回収（2026-10-18）**: Downloads原本2本/5,337bytesをSHA一致保存、全20明細・Decimal/独立float集計合格、error0。A25レーティング1543.6342155941672/1勝9敗、B26 1537.232001888039/3勝7敗。明細平均0.247760/0.364758は未知相手の記述値で優劣未確定。先頭recordはA4勝8敗1分/B5勝8敗の各13件、明細各10との集約対象は未確認・合算しない。全logs空、敗戦で自軍3〜4機残存A6/9・B5/7。候補名はファイル名、21時はユーザー指定に基づき、提出ID/ZIP SHA/日時/現在の選択状態は原票になし。旧「未提出/H4・L50選択保持」は04:08時点の履歴で、現在の選択確認へ流用しない。新規実行/投稿/モデル変更/固定seed性能加算0。
[回収原本・全明細・検査と限界](../experiments/2026-10-18_public-batch-2100/result.md)。

**提出ZIP2本完成・全起動分の回収完了（2026-10-18 04:08 JST）**: A25/B26各7戦・計14戦、実ZIP offline/全回収/独立監査合格・エラー0。初回factory込み最大A0.633614502秒/B0.769631681秒、RSS0.853GiB以下、NN18973/cold20。両ZIP各4,539,168bytes/13flat、Desktop同一SHA。別の通常/詳細計時2戦も厳密中立性合格、277未着手3戦も全回収合格（公式最大1.188898277秒/旧上限2.125325825秒）。元18戦は18完走/15合格で、旧274の不通過1組3戦は保持・追認しない。SSEにより277実開始03:28JST/POST後約3h20の開始前待機を確認、具体原因未確認。共通live loggerとAGENTS/RULESに実開始確認を追加。今回7保存版の全560原票/84,029,920bytesを保持、最終GETで全terminal/実4セル/CPU/offline/Input照合。全監視/caffeinate終了・実行中/回収待ち0、Mac常時稼働不要。性能未確定/探索270・追試660未実施/未投稿/既存H4・L50選択保持。次は計時ゲートの再開条件を事前固定して公平比較を設計する。以下の実行中記述は履歴。
[ZIP2本・検査結果](../experiments/2026-10-18_experimental-zip-recovery/result.md) / [全体完了と原票](../experiments/2026-10-18_experimental-zip-recovery/overall_completion.json) / [計時と残3戦](../experiments/2026-10-17_cpu-timing-resume/result.md)。

**277の実処理開始をSSEで確認（2026-10-18 03:28 JST）**: POST15:08UTCから約3h20後、Notebook OUT timestamp18:28:59UTCとrestore開始を現行公式CLI同様のSSEで確認。API runningだけでは実処理開始を断定できず、開始前遅延の具体原因は不明。環境復元・前提確認合格→3カード対戦処理中、同セッションで監視継続。元の4hはNotebook実開始からの予算を維持し、POST待機時間と区別。依存追加なしの共通SSE helper kaggle_nb/follow_logs.py、version vN/SSE/sentinel/replay/完了blob回帰に合格。AGENTS/RULESに併用方針を追加。共有logger27325はrecovery/shared_live/state.json（旧prototype26726は終了）、状態/回収監視1854/1856はtiming-resume/resume_watch_state.json。ZIP2本は各7戦/計14戦全回収・最終GET合格、未提出/性能未確定。
[ZIP全原票・最終照合](../experiments/2026-10-18_experimental-zip-recovery/result.md)。

**A/B実験候補ZIPは各7戦・計14戦のoffline検査完了（2026-10-18）**: 279/280/281/282各v1を全回収・独立監査合格、エラー0。初回factory込み最大A0.633614502秒/B0.769631681秒、RSS0.853GiB以下、NN計18,973/cold20。両ZIP各4,539,168bytes・13flat、Desktop一致、元C0からPTH/対応metadataだけ変更。必須4関数/reset/実Policy/315有限CPU tensor/hidden/Scope/3秒/7.5GiB確認済み。性能未確定の実験候補・未投稿、270/660未実施、既存2選択保持。ZIP監視3897/3899は完了・終了、別の未着手3戦277は1854/1856で実行中のため、同セッションの監視を継続し全回収後に全体最終記録へ進む。
[実ZIP7戦ずつの結果](../experiments/2026-10-18_experimental-zips-retry1/result.md)。

**A実験候補ZIPの7戦検査が完了（2026-10-18）**: retry1の279/280 v1を全API回収・独立監査合格、実A25 ZIPのH4/C0/BenchMark赤青＋同型7戦エラー0。初回factory/観測費用込み最大0.633614502秒、RSS0.852905GiB、NN9,994回、cold10、13SHA/実Policy/4関数/reset/315有限CPU tensor/hidden/Scope復元を確認。Desktop ZIP SHA832a92b4010239c1b0dd1804a83bfc64164627398f570e88849648f45c9132c3（4,539,168bytes）一致。Aはsubmission_zip_offline_verified、性能未確定・未投稿。B最初281も回収監査済み、残6戦282とCPU残3戦277が実行中、監視3897/1854と同セッションを継続。旧278/274の失敗は保持。
[現在の検査正本](../experiments/2026-10-18_experimental-zips-retry1/result.md)。

**実ZIP検査のmanifest保存を修正し279で再開（2026-10-18）**: 278はA/H4赤1戦完走・全NN/4関数/reset/制限合格、初回factory込み最大0.456677秒/RSS0.8346GiBだが、準備セルのmanifest再JSON保存と元byteSHAの不一致により最終検査停止。全55raw/9,461,593 bytes/失敗/lock保持、元manifestとJSON厳密一致を確認。事前記録f8d3808c、別retry1の当該1文をshutil.copy2へ修正、実失敗原票の回帰を含む9群合格、ZIP/重み/seed/14カード/3秒・7.5GiB/環境は維持。defence-ai279 v1/kernel139252500で同条件最初1戦を再起動、実4セル/CPU/Private/offline/image/Input一致。監視3897/caffeinateはretry1/watch_state.json、277残3戦は1854で継続。278部分1戦は本14戦へ流用せず、全回収・独立監査後のみ後続。ZIP2本はDesktop保持・offline未完了・性能未確定・未投稿。
[現在のZIP検査](../experiments/2026-10-18_experimental-zips-retry1/result.md) / [失敗と修正理由](../experiments/2026-10-17_experimental-zips/failure_analysis.json)。

**計時2戦全回収と実験候補ZIP検査を開始（2026-10-18 00時台）**: 276 v1 completeの通常/詳細計時2戦は完全同挙動・同CPU/RNG/全SHA合格、詳細542応答の公式最大0.700736441秒/旧上限最大1.360184203秒/重複最大0.055846051秒。reset/次step/重複streamを加算する構造を確認したが、旧274の4.389秒の原因割合は不明で元の失敗は保持。回収時のローカル生成pyc12本をAPI外キャッシュと確認し別保存、-B/書込禁止で原票無変更の再検算合格。未着手BM赤3戦は277 v1/kernel139251155、監視1854、実ZIP A最初1戦は278 v1/kernel139251221、監視2050で実行中。最初1戦全回収後のみA6/B1→B6、各ZIP7戦。固定A25/B26の13flat ZIPを各4,539,168 bytesで作成しDesktop一致、静的8群合格・実offline未完了・性能未確定・未投稿。270探索/660追試は未実施、既存H4/L50選択保持。同セッションで両系統の連続監視・全回収まで継続。
[計時](../experiments/2026-10-17_cpu-timing-resume/timing_analysis.json) / [実ZIPと検証範囲](../experiments/2026-10-17_experimental-zips/result.md)。

**初回計時の原因診断と未着手3戦を再開（2026-10-17）**: ユーザーの新指示で段階停止後の原因診断とBM赤3戦のみを再承認。変更前3d0ea8bd、実装aa437d61/起動固定d83ca8ab、軽量8群合格。defence-ai276 v1/kernel139248621に通常/項目別計時C0固定L50青2戦を起動、実4セル/CPU/Private/offline/固定image/Input226・270・272 v1を照合。全API回収・中立性・計時台帳監査後だけ未着手BM赤C0/A/B3戦へ進む。元274の失敗は保持し再抽選で成功へ置換しない。監視99121/caffeinate99122と同セッションで全回収まで継続。追加指示「提出ZIPを作るまで」により、A/B固定重みの実験候補ZIPと各実ZIP7戦の互換性確認も準備。270探索/660追試を省略した性能採用はせず、性能未確定/未投稿、既存H4/L50の2選択は保持。
[計時・再開の正本](../experiments/2026-10-17_cpu-timing-resume/result.md)。

**CPU疎通の全起動分を回収・監査し、時間検査不通過で段階停止（2026-10-17 23:13 JST）**: 272/273/275各v1 complete、274 v1 errorを最新GET/実4セル/CPU/Private/offline/image/Input/全出力/ログで再照合。予定18戦に対して15完走・12戦/4組合格、固定L50青3戦/1組はC0固定相手Red初回の保守値4.389191750秒で不通過、BM赤3戦は未着手。実行した15戦のプログラムエラー0、応答最大1.115260628秒、RSS0.859283GiB、NN23,371/cold21。公式応答と診断費用込み上限を混同せず、3秒以内は未認定。472出力＋API20＝492 raw/53,334,801 bytes、inventory4本も保存・独立検算。旧271の梱包不備は修正済みだが87 raw/6,863,054 bytes/部分C0完走1/A行動0の失敗を別途保持、最新APIも不変。両attempt実累計16完走・性能加算0。監視89518/89519・旧88148/88149終了、実行中/回収待ち0、Mac常時稼働不要。次の項目別/reset-step計時を実装・軽量5群合格だがnative未実測。元計画に従って新規起動・別CPU再抽選・270探索/660追試/投稿へ進めない。確定A25/B26/元C0/提出ZIP/現在の2選択は保持。
[結果・全原票・未確認事項](../experiments/2026-10-17_cpu-trained-smoke-recovery/result.md) / [次の計時原因診断](../experiments/2026-10-17_cpu-trained-smoke-recovery/next_timing_diagnostic.md)。

**CPU固定L50青3戦が初回の保守時間検査で停止、残る既起動1本を回収中（2026-10-17 23時台）**: 274 v1はC0/A/Bの3戦が実対戦完走・公式行動応答最大1.115260628秒/プログラムエラー0だが、C0の固定相手Red初回だけ診断/native/reset等を加算した保守値4.389191750秒で不通過。全108 raw/10,234,628 bytes/API103出力を回収、モデル/同CPU/初期状態/全SHA/有限NNを監査し、失敗を合格へ変換しない。内訳未記録のため3秒以内へ引き算して認定できず、原因を断定しない。次の分解記録を準備・軽量5群合格（native未実測）。275のBM青3戦は全回収/監査合格、現状6戦合格＋3戦不通過、273の6戦は実行中。BM赤3戦は未着手。固定計画の失敗後停止に従って新規Notebook/再抽選/探索270/投稿を開始せず、273を最後まで監視・回収する。
[失敗の全原票監査](../experiments/2026-10-17_cpu-trained-smoke-recovery/job03_failure_audit.json) / [次の原因診断](../experiments/2026-10-17_cpu-trained-smoke-recovery/next_timing_diagnostic.md)。

**CPU疎通の最初3戦を全回収・監査合格、残15戦を起動（2026-10-17 22:34 JST）**: 修正版272 v1 complete。C0/A/BのH4赤3戦は全原票/API/独立stdlib監査合格、同CPU/初期物理/公開RNG/モデル投影一致、エラー0。cold＋診断込み最大1.468335515秒、RSS最大0.858680GiBで3秒/7.5GiB内。最初の回収ゲート解除後に273/274/275各v1へ残6/6/3戦をPOST一度、実4セル/CPU/Private/offline/固定image/InputをGET照合しrunning。確定3/18、残15を3並列で連続監視・全回収中。性能0/投稿なし、旧271の失敗と部分C0は別途保持。正本retry1/watch_state.jsonと各recovery_report.json/audit.json。
[原票・条件・回収状態](../experiments/2026-10-17_cpu-trained-smoke-retry1/result.md)。

**21:00 Publicログを全回収（2026-10-17）**: Downloads原本2本/3,136,705 bytes、20明細/error0、全SHA/Decimal集計/独立float演算/H4全6,044標的判断を照合合格。H4 1463.6212695（09:00保存比−8.2177558）/2勝8敗、L50 1520.2969207（−13.7139149）/1勝9敗。L50は9敗中7件が自軍3〜4機残存、H4は8敗すべて1〜2機。H4の8敗で中央2機の観測消失・観測上の護衛射撃条件なし、ルール不一致0。観測はnative撃墜/発射/真の護衛識別の確定ではなく、L50の詳細ログは空。ヘッダ増分は各1勝4敗/+5、明細10件との集約不一致は継続（平均赤青5カード仮説はDecimal各120/120・floatではL50 96/120対応で両立するが未確定）。旧09時との内容一致明細0、固有IDなし。相手・seedが不明でA/Bの性能を示さない。固定候補/現在の2選択/報酬を保持、性能加算0。CPU18疎通の30秒監視は継続。
[原本・比較・敗戦型・限界](../experiments/2026-10-17_public-batch-2100/result.md)。

**CPU18戦の梱包照合情報を修正して272で再診断（2026-10-17 22:13 JST）**: 271はAのgetUserPolicyで旧C0のcheckpoint.json SHAを参照し戦闘前停止。87 raw/6,863,054 bytesを全回収、C0部分完走1/A行動0/完全組0。失敗とlockを保持し部分C0は流用しない。修正の事前記録33608ec7、実装62eb9dfb/起動固定bf905e30、軽量9群合格。A/Bのmodel.pthと対応checkpoint.jsonのみ変更、NN/Policy/設定/重み選定/18カードseed26101801/3秒・RSS7.5GiBは維持。defence-ai272 v1/kernel139234815 running、実4セル/CPU/Private/offline/image/Input一致。監視89518/caffeinate89519稼働、最初3戦の全API回収＋監査後だけ残15戦。旧失敗を成功へ戻さず追加18診断として実累計完走上限19、性能加算0。探索/追試/投稿へは自動進行しない。
[修正と全回収の正本](../experiments/2026-10-17_cpu-trained-smoke-retry1/result.md)。

**学習後CPU疎通18戦を起動（2026-10-17 21:52 JST）**: 変更前d39b1424/実装215485d3/起動固定9e38f607。defence-ai271 v1/kernel139232081 running、実4セル/CPU/Private/Internet Off/固定image/Input226 v1＋270 v1＋新版Dataset v1をGET照合。seed26101801のH4赤C0→A→Bを同CPUで実行、最初3戦の全API回収＋独立監査後だけ残15戦を6/6/3の3Notebookへ進める。A25/B26の確定重みだけを交換し元C0の他12ファイル・固定相手CpuPolicyは維持。軽量7群合格、初回込み3秒/RSS7.5GiB/warmupなし、性能加算0・投稿なし。監視88148/caffeinate88149稼働、同じセッションで全18戦の回収まで監視する。探索270/追試660へは自動進行しない。最新正本は新dirのwatch_state.json・各recovery_report.json/audit.json。
[条件・実装・実行と回収](../experiments/2026-10-17_cpu-trained-smoke/result.md)。

# 引き継ぎ資料（最新更新: 2026-10-18）

**GPU本学習270を全回収・独立照合合格（2026-10-17）**: 同じT4/元C0でA/B各10800秒、新疎通8＋本学習220＝228試合。A107完走/総13999更新/確定13929・epoch25、B113/13648/確定13125・epoch26。終了待ち97.85/70.19秒、107共通初期物理/シナリオ一致、replay A428/B452・固定側混入0。全315キー/有限/変更/strict CPU loadをKaggleで確認。全1756出力＋API5＝1761原本/131,084,572 bytes、実4セル/image/T4/Input/環境/全SHA/実HandyRL4patch再生成を独立照合。回収器のJSON項目順SHA誤判定とsmoke時計のULP丸めを別dirで補正、実原票回帰2群合格。元ソース/原本/実験条件保持、学習エラー/再実行0。GPU累計25831.145秒で8h内/予約0。weightsはcheckpoints/2026-10-17_gpu-pool-main/A_Learner-25.pth・B_Learner-26.pthへSHA確認コピー。prune済みtensor blobは生成時監査票による範囲で、保持blobのみ再展開。正ID過去相手の実出現0/実Torch分岐4のみ。性能0、次はC0/A/BのCPU18疎通→条件付き270探索/660追試。監視44877/44878終了・実行中/回収待ち0、Mac常時稼働不要。既存提出ZIP/2選択保持。最新正本はmain-recovery/completion.json/audit.json。以下の「実行中」は履歴。
[全回収・確定重み・検証と限界](../experiments/2026-10-17_gpu-main-recovery/result.md)。

**GPU本学習を270で起動（2026-10-17）**: ユーザーの起動・連続監視・全回収指示により実装ffec3e07/起動固定51ac5084後、defence-ai270 v1/kernel139168388へPOST一度。GETでrunning/実4セル/固定image/T4/Private/Internet On/Input264・265・269各v1＋新版Dataset v1を照合。新疎通8戦→fresh C0のA/B各10800秒、累計8h・300秒drain・保存1000更新/3epoch・全回収検査の条件を保持。監視44877/caffeinate44878、Codexも同セッションで終了・全回収・独立監査まで継続。新検証0戦/本学習未回収/性能0・既存提出ZIPと2選択保持。最新はmain/watch_state.jsonとjob01/recovery_report.jsonを優先。以下は起動前の履歴。
[実装・実行・回収状態](../experiments/2026-10-17_gpu-pool-main/result.md)。

**09:00 Public全回収とGPU本学習Notebook整備（2026-10-17）**: Downloads新2原本3,870,436 bytes/20明細error0を独立検算。H4 1471.8390252692768（+1.5043735062813、4勝6敗）、L50 1534.0108356334938（−9.7132596292427、2勝8敗）。L50の8敗中7件が自軍3〜4機残存、H4全6敗が2機以下。H4全7,216標的判断は固定ZIP規則一致。ヘッダ増分各5/明細10の不一致は継続、赤青ペア仮説は両立するがID/仕様なしで未確定。Publicを公平な優劣比較へ流用せず、固定H4/L50主相手の学習方針を維持。別main dirに4セルNotebook/終了・時計・候補保存・1GiB保持規則/全回収独立監査を実装、stdlib/stub/実ASTの25群合格（ML/native/モデル読込み0）。GPU累計8hから既使用2982.731秒を差引き、次Notebook最大25817秒、新疎通残1038秒、A/B各10800秒・drain各300秒・selected保存1000更新/3epoch以上を要求。新8戦疎通合格後にfresh C0で本学習へ進む構成。原票/ログ/故障束を保持し、pruneしたtensor cacheは独立再展開できない範囲を明記。今回Kaggle preflight/POST/新学習/性能/提出0・実行中/回収待ち0、既存ZIP/両選択保持。次はlive条件確認→起動→同セッション連続監視・全回収。以下は過去の履歴。
[Publicの原票・敗戦型](../experiments/2026-10-17_public-batch-0900/result.md) / [本学習実装・検査・未確認範囲](../experiments/2026-10-17_gpu-pool-main/result.md)。

**GPU学習ランチャー接続と8戦疎通を全回収合格（2026-10-17）**: 266/267/268のactor登録/nljson/static worker seed問題を原本保存して修正。269 v1で同じT4・C0からA/B各4戦/32更新、計8戦/64更新、NN有限・更新・strict CPUロード、CPU actor2/1thread/GPU不可、初期物理4対一致・固定側replay0、数値故障注入10+境界3を確認。全472原本/51,663,489 bytesと実4セル/環境/Input/全SHAを回収・独立patch再現合格。Notebook27分9秒/疎通12分36秒、修正後8戦完走・性能0。本学習3h×2/CPU性能/投稿なし。後続releaseに正IDコピーのログ型と32更新待ちを修正し軽量11群合格（追加GPU0/成功原票と区別）。次は本学習Notebook・bindingと長時間終了/容量の固定・実測。監視/旧全PID終了・実行中/回収待ち0、Mac常時稼働不要。Agent/H4/L50/ZIP/両選択を保持。
[全回収・検査・後続の範囲](../experiments/2026-10-17_gpu-pool-recovery/result.md)。


**GPU学習ランチャーを実装し疎通を準備（2026-10-17）**: 変更前3b11b62。元提出C0/NN/報酬R0と事前計画を保持し、同じT4上でA=旧生成/B=固定H4・L50をfresh processで順次起動する。中央index/seed/赤青、CPU actor2・GPU learner1、実圧縮replayの学習4機限定、原子的保存/期限/終了・全回収器を実装。今回の実行範囲は各4戦/32更新以上のGPU疎通、各3h本学習/性能/投稿なし。GPU起動前live残量30h/予約0と固定イメージを確認。軽量検査はstdlib/stub/ASTのみ。実行/回収の最新状態は実装dirのwatch_state/job01を優先し、起動後も同セッションで連続監視する。
[実装・疎通範囲・未確認事項](../experiments/2026-10-17_gpu-pool-launcher/result.md)。


**連続監視の約束を保存、adapter4戦の全回収・独立検査完了（2026-10-17）**: AGENTS.md/RULES.mdに今後も起動→終了→回収→検査と必要な修正/同条件再実行まで同セッションで連続監視する運用を保存。待機は低負荷スクリプト/変化時だけ詳細読込み。262の準備セル引数破損と263のcommon配置漏れは全原本を保存して修正し、retry4/軽量14群合格後264/265各v1で赤青通常/adapter4戦を実行。全189原本/16,089,776 bytesのSHA・最新API/実4セル/環境/Input/全出力・ログ照合合格。共通17,728行/物理494フレーム/イベント30件・行動/NN/hidden/公開RNG/得点が厳密一致、初回込み最大1.984136757秒/RSS0.855861664 GiB・修正後4戦エラー0/性能加算0。監視31557/caffeinate終了確認、実行中/回収待ち0、Mac常時稼働不要。次は実GPU生成/replay/CPU actorの接続疎通と新版A/Bランチャー実装（実学習/新A/B重み0）。NR1は別の0/8、既存Agent/重み/ZIP/選択保持。
[全結果・修正履歴・次工程](../experiments/2026-10-17_pool-watch/result.md) / [独立監査](../experiments/2026-10-17_pool-adapter-recovery/retry4_audit.json)。

**連続監視を恒常ルール化、264で実行継続（2026-10-17）**: AGENTS.md/RULES.mdに起動→終了→全回収→検査と必要な修正/同条件再実行まで同セッションで継続する約束を保存。省トークンのため待機はスクリプト、状態変化時だけ詳細確認。262は準備セル生成器の引数破損（全52原本/4,997,911 bytes）、263は隔離CWDのcommon配置漏れ（全71原本/5,024,230 bytes）として失敗を保存。retry4でcommonと必要資産確認を追加し、実Fightのopen/youth設定4JSON読込み/SHAを含む14群合格。264 v1で同じ赤2戦を実行、回収合格後だけ青2戦へ。既存Agent/重み/ZIP/制限/seed保持、検証0/4・性能0。
最新の実行先は [current.json](../experiments/2026-10-17_pool-watch/current.json) のruntime/watch_status_fileを優先。Codexもこのセッションを継続して監視中。

**継続監視を恒常ルール化し263で修正再実行（2026-10-17）**: ユーザー指定をAGENTS.md/RULES.mdへ保存。今後は起動だけで終了せず、低負荷30〜60秒監視→全原票回収→検査、エラーなら原本保存/原因修正/回帰検査/同条件の別版再実行まで同セッションで継続する。省トークンのため不変ログの再読を避ける。262は生成器の広域置換が準備セルのstr(Path)引数を壊し対戦前停止、52原本/4,997,911 bytesを09c33b7へ保存。別retry3で限定修正、実準備/起動/完了セルのstub実行を加え13群合格。実装520cc85/起動固定bfb440a、defence-ai263 v1/kernel139120341 running/実4セル・カーネル・CPU/offline/image/Input照合。監視30821/caffeinate30823、本セッションも継続。検証0/4・性能0、初回赤2全回収合格後だけ青2。旧260/261/262の原本/lockと既存Agent/重み/ZIPを保持。
[実行記録](../experiments/2026-10-17_pool-runtime-retry3/result.md)。

**adapter回収と既知依存の修正、自動後続を準備（2026-10-17 08:29 JST）**: 260の全5原本/214,935 bytes回収・カーネル指定漏れを確定。修正261 v1/kernel139117133はrunning/出力未公開、検証0/4。CPU比較器のホストruntime→未同梱psutil依存も静的確認し、別retry2のstdlib実行器へ修正（f968009/12群合格、Policy/NN/重み/4カード/seed/限界保持）。retry2未POST。監視28282が261を全回収。条件付き監視29393/caffeinate29395は既知psutil失敗の全原本/起動内容とnative開始0を確認した場合だけretry2を新slugへ起動し、赤2→全回収合格→青2→独立全原本/API監査へ進む。未知失敗/既にnative開始/中立性不一致は停止、重複起動なし。既知/未知/開始済みの3ゲート検査合格。最新はrecovery/continuation_state.jsonとruntime各watch/recovery_reportを優先。実行中はMac電源/通信・蓋を開く。性能加算/自動採用/GPU学習/投稿0。
[回収・監視の条件・現在地](../experiments/2026-10-17_pool-adapter-recovery/result.md) / [CPU実行管理修正](../experiments/2026-10-17_pool-runtime-retry2/result.md)。

**adapter旧260を全回収、指定漏れ修正後261で再実行（2026-10-17 08:16 JST）**: 旧260はPython kernelspec欠損によりセル実行前に停止、5原本/214,935 bytesと最新API/実4セル/CPU/offline/image/Input/ログ/出力0件を照合。開始0/検証0/4、青未起動。失敗原本c8f1d61とlockを保持。別retry1でPythonカーネル情報と欠損拒否検査を追加、軽量11群合格/native helper7本・4カード/seed/重み不変。実装0fba7c6/起動固定d9fda7e後、defence-ai261 v1/kernel139117133へPOST一度、GETでrunning/実4セル/カーネル指定/環境Input一致。監視28282/caffeinate28283が初回全回収合格後だけ残青2戦へ進む。最新正本はretry1/watch_state.jsonと各recovery_report.json。旧監視は停止、GPU学習/投稿/性能加算なし。
[失敗原因・全回収](../experiments/2026-10-17_pool-adapter-recovery/result.md) / [修正再実行](../experiments/2026-10-17_pool-runtime-retry1/result.md)。

**adapter最初2戦をKaggleで起動（2026-10-17 00:23 JST）**: defence-ai260 v1/kernel139048325 running。実装156a0e5/実行固定915895f、実4セル・CPU/Private/offline/固定image/Input226 v1＋新版Dataset v1をGET照合。赤通常/adapter2戦が実行中、回収0/4・性能0。監視24515/caffeinate24516生存、初回全回収/API合格後だけ青2戦を自動起動・全回収、異常時停止。進捗は実装dirのwatch_state.jsonと各jobのrecovery_report.jsonを優先。Macの電源/通信・蓋を開いた状態が必要。GPU学習/投稿へは進まない。
[実行と回収状態](../experiments/2026-10-16_pool-runtime/result.md)。

**CPU比較器と固定L50学習用adapterを実装（2026-10-17）**: 変更前eb90a52。事前計画ead37abを保持し、同CPUの完全2/3候補組・独立process・初回回収ゲート・段階の時計と容量・原票集計を実装。元提出CpuPolicyへ1回委譲するFrozenL50と実Generator/replay接続を追加。軽量10群合格（stdlib/stub、実固定AST、native/学習/モデル読込み0）。通常C0相手/adapter相手の赤2戦→全原本/API回収合格→青2戦の4セルNotebook2本を準備。ユーザー就寝中実行指示により直ちに最初1対を起動し、watch.pyで残1対まで自動実行・回収する。異常時停止、性能加算/採用/投稿なし。実行先と最新状態は下記実装dirのjob*/execution.json・watch_state.json・recovery_report.jsonを参照。実GPU生成ループ・新版GPUランチャー/A/B各3h・新規A/B重みは未完了。NR1既存0/8は別枝、提出ZIP/重み/両選択保持。以下の「未実装」は当時の記録。
[実装・起動・回収・接続と限界](../experiments/2026-10-16_pool-runtime/result.md)。

**比較実験と追加学習の条件を事前固定（2026-10-16、未実装/未実行）**: 513abdfを基点に、主相手H4＋固定L50/赤青を等重み、BMを補助へ変更。NR1既存8動作はそのまま→L50相手4動作→新20seed180探索→別50seed440追試→ZIP7。主開発T1は元L50からA=既存Initial/自己コピー生成、B=固定H4/L50半分ずつ、同じT4各3h・全体GPU8h。実L50のbatch4/replay64/20000とZIP設定/報酬R0を固定、現yamlのbatch16を流用しない。C0/A/Bの探索270→追試660、探索でeligible差最大1本（同値A）を固定し差替え禁止。元L50超えとB−Aの相手分布効果を別判定。seed平均正2SE/相手別非負/色とBMの負2SEなし・エラー0、SE0は通過不可。既存433予約と新CPU145 seed重複0、全1598条件付きカード/順序/設定/採否境界を静的検査。新CPUは最初1組回収後最大4/5枠、探索24h/追試48hの時計固定、出力合計5GiB・予備10GiB。NR1既存0/8・native/API/学習/投稿/性能追加0、Agent/重み/ZIP/両選択保持。新CPU比較器/FrozenL50学習adapter/新版GPUランチャーと具体実行bindingは未実装。次は既存NR1最初1対と独立に、T1の共通比較器・adapter/4戦中立性・新版GPU条件の実装。新計画のfreeze前の案は下記履歴として読む。
[事前計画・全カード・検査](../experiments/2026-10-16_pool-and-training-plan/result.md) / [採否・予算・次の実装](../experiments/2026-10-16_pool-and-training-plan/plan.md)。

**中級セミナー全資料と15/21時Publicを確認、次の方針を見直し（2026-10-16）**: Desktop ZIPのPNG24/24を個別目視・MD全文確認、MOV7本は各3抽出フレーム確認（全編ではない/音声なし）。全32原本のSHAと画像別要点を保存。Downloads新4原本7,731,025 bytesを照合。PublicはH4 15時1459.08009897056→21時1470.3346517629955、L50 1533.3105724329935→1543.7240952627365。各バッチ各10明細/計40件error0。L50は15時10敗すべて3〜4機残存、21時5敗中3件3機残存。H4は15時8敗中7件/21時7敗すべて2機以下で、20明細14,509標的判断は固定ZIPと一致。ヘッダは各バッチ+5/明細10、赤青2戦平均の仮説は両立するが組ID/仕様がなく原因未確定。メモの最終相手BenchMark除外を踏まえ、主評価を固定H4＋固定L50へ改訂する案と、v1.1.0学習の相手分布だけを変える比較を優先。既存LSTM/SetTransformer/過去B42不採用を踏まえ同じ案を新規扱いしない。NR1固定8動作は維持/native0/8、その後の旧160戦へ自動進行せず別計画を事前固定する。Agent/重み/ZIP/両選択を維持、新規API/対戦/学習/提出/性能追加0・実行中0。以下の古い「次」は履歴として読む。
[全確認・新Public・敗戦型](../experiments/2026-10-16_seminar-and-public-review/result.md) / [方針・比較と学習の設計案](../experiments/2026-10-16_seminar-and-public-review/direction.md)。

**NR1標的変更とPhase2固定8戦の診断を実装（2026-10-16、未実行）**: 変更前870be59。元NN全射撃ゲート成立時にだけraw RNormが厳密に小さい標的へ変更し、実標的の履歴/one-hot/Fire/control指令を検査する。BM赤26101214・408秒RedF1、青26101210・201秒BlueF1の機械支持とH4新seed26101502赤青を元L50/NR1の8カードへ固定。支持原本/候補SHAをbindingへ保存し、最初1対の回収合格後だけ残3対を解除する4セルNotebook2本と起動/回収器を準備。軽量17群・Phase1全882原本SHA・20 shadow提案の独立順位再生に合格。Kaggle0/8戦・新規API/POST/学習/性能追加/提出0、native動作/介入前一致/初回込み時間/RSSは未確認。既存Agent/NN/重み/ZIP/両選択を保持。次は最初2戦の実行・回収。実行中/回収待ち0、Mac常時稼働不要。
[実装・固定8戦・検査・実行手順](../experiments/2026-10-16_nr1-behavior/result.md)。

**Phase1中立性の全実行・回収完了（2026-10-16 11:52 JST）**: 252〜259各v1 complete、初回12/12・完走20/20・全16対厳密一致・エラー0。全882原本/105,661,768 bytesのサイズ/SHA/実4セル/CPU/Private/offline/image/Input/最新一覧・ログを照合。共通94,364行/物理9,285フレーム/真値289イベント・NN/hidden/公開RNG/原得点一致、適用変更0。保守最大2.680274593秒/RSS0.872 GiBで制限内。既知TIMEUP赤青と自軍護衛喪失赤青も再現。LI1提案19だが必要支持0、NR1提案20（BM赤12/青6）で事前規則の次枝NR1。性能未測定/最終採用なし、次はNR1 binding＋固定8戦の動作診断。監視7181/7182正常終了・実行中/回収待ち0、Mac常時稼働不要。C++内部RNG直接比較/native CRS独立再実行は範囲外。既存Agent/NN/重み/ZIP/両選択/成績と失敗原本を保持。別件6:00 Publicも回収済み。
[全回収・支持・範囲・次の作業](../experiments/2026-10-16_loss-diagnostics-remaining/result.md)。

**新seed中立性12完走を独立検査合格、残り既知診断8戦（2026-10-16 10:31 JST）**: 252〜257の全657原本/62,864,083 bytesを照合、初回12/12・完走12/20・エラー0・性能0。新seed6対の行動/NN/hidden/公開RNG/物理/174真値イベント/得点が厳密一致、保守最大1.739636515秒/RSS0.857853 GiB。NR1はBM赤6/青3の支持あり、LI1は現時点変更0、全完了まで枝未確定/候補動作なし。258 v1/kernel138947264 runningで既知TIMEUP赤青4戦、その回収合格後だけ既知護衛喪失4戦へ。監視7181/7182・session11573継続。正本retry2/launcher remaining/run.py、24h起点/制限/提出2候補保持。Public6:00原本も別件で回収済み。
[全回収・進捗・残る範囲](../experiments/2026-10-16_loss-diagnostics-remaining/result.md)。

**Phase1初回12/12を独立検査合格、255で最初の完走1対（2026-10-16 09:00 JST）**: 252〜254の全321原本/15,633,296 bytesを再照合。6対の共通/NN/hidden/公開RNG/行動/物理が厳密一致、保守最大1.366849611秒/RSS0.857853 GiB。LI1/NR1初回変更0・性能0。255 v1/kernel138937306 runningでL50/BM Red seed26101501の通常/記録完走2戦、完走検証0/20。以後全回収ゲート通過時だけ残り18戦へ。監視7181/7182・session11573継続、正本retry2/launcher同remaining/run.py。各版/制限/24h起点/Agent/重み/ZIP/両選択保持。6:00 Publicは別に回収済み（H4 NoContest1件）。
[回収進捗・原票](../experiments/2026-10-16_loss-diagnostics-remaining/result.md)。

**残りPhase1を253から開始（2026-10-16 08:33:59 JST）**: ユーザーの実行・回収指示によりjob02〜08の残り初回10件＋完走20戦を順次実行する。252の全回収証拠を再照合しjob02を07b4520で解除、e217892で起動固定。253 v1/kernel138934982 running、実4セル/CPU/offline/Private/image/Input226 v1＋新版Dataset v1＋252 v1照合。現時点の検証済み初回2/12/完走0/20・性能0。各前段の回収合格後だけ後続を解除し、不一致/失敗/制限超過で停止・全原本保持。監視7181/caffeinate7182、session11573、正本retry2/launcher experiments/2026-10-16_loss-diagnostics-remaining/run.py。CPU5本報告保持、全前段依存のため直列。Phase1起点の24h上限不変、候補動作/性能実験は起動しない。実行中はMac電源/通信・蓋を開く。別件6:00 Publicログは下記の通り回収済み。
[実行・回収記録](../experiments/2026-10-16_loss-diagnostics-remaining/result.md)。

**6:00 Publicログを回収（2026-10-16、ユーザー報告）**: H4 1495.5140916619762（前回比+8.0964290944308）、L50 1580.722022964613（+56.0596565600854）、差L50+85.2079313026368。H4明細は3勝4敗2分＋NoContest1（error=true/0step/NOTYET/得点両0/原因・責任側不明）、無効は平均から除外し正常9件平均0.454232(SE0.095681)。L50は5勝5敗/error0/平均0.491924(SE0.103769)。ヘッダは各13件（H4 4/7/2、L50 6/6/1）で明細10件・H4無効と不一致、対象差未確定。前回との明細内容完全一致0だがIDなしで合算不可。原本2本/2,785,308 bytesとコピー元SHA・独立算術/CSV照合合格。H4正常9件ログあり/無効空配列、L50全10件logs={}。両選択/ZIP/重み/Agent維持・性能標本0。中立性検証は別に253実行中。
[全明細・無効1件・原本・集計](../experiments/2026-10-16_public-batch-0600-recovery/result.md)。

**最初の通常/記録1対を252で全回収・独立検査合格（2026-10-16 01:18 JST）**: 250の環境検査用package配置漏れと251のEpoch型誤認を修正、失敗41/69原本は保持。252 v1/kernel138882327 complete、77原本/5,043,547 bytesの全SHA・実4セル/image/CPU/Private/offline/Input226 v1＋新版Dataset v1・最新一覧/ログを照合。L50/BM Red seed26101501のfresh process2prefix、NN4件/側・cold各1回、共通15行/物理2フレーム/公開乱数/hidden/行動厳密一致、真値イベント0。保守的最大1.366849611秒/RSS0.857853 GiB、3秒/7.5GiB内。LI1/NR1 shadow各変更0・適用変更0、初回2/12/完走0/20/性能追加0。C++内部RNG直接比較・全試合/実イベント・改善支持は未確認。監視2638/2639終了、後続未開始・実行中/回収待ち0、Mac常時稼働不要。正本retry2、次は残り初回10件＋完走20戦。CPU5本可能との報告を保持、今回1対は同Notebook順次。Agent/重み/ZIP/両選択/既存成績保持。
[修正・全回収・検査範囲・次の作業](../experiments/2026-10-16_loss-diagnostics-cold-retry2/result.md)。

**Epoch修正後の最初1対を252で開始（2026-10-16 01:09 JST頃）**: 251の失敗69原本をb14c8aaへ保存後、2644815でgetEpoch()->Epochの公開origin.valueへ取得修正。実l50_view型契約と配布C++宣言を含む軽量20群合格。defence-ai252 v1/kernel138882327 running、実4セル/image/CPU/Private/offline/Input226 v1＋新版Dataset v1をAPI照合。元250/251原本・lockとAgent/NN/shadow規則/重み/ZIP/seed26101501/2カード/制限保持。中立性合格0対・完走/性能0、後続未開始。正本experiments/2026-10-16_loss-diagnostics-retry2、launcher同cold-retry2。次はこの同版の全回収・独立検査。
[実行記録](../experiments/2026-10-16_loss-diagnostics-cold-retry2/result.md)。

**251は通常側完了・記録側resetの診断時刻取得で停止、全回収（2026-10-16 01:07 JST頃）**: SubmissionAgent配置漏れは解消、環境検査とreferenceのcold prefix完了。recordedのl50_viewがEpochをTimeと取り違えgetEpoch().toTT()を引数なしで呼びTypeError、行動前停止。69原本/4,964,190 bytesと全SHA/実4セル/image/CPU/Private/offline/Inputを独立照合。通常側の保守最大1.269342160秒/RSS917,409,792 bytes、中立性合格0対/完走・性能0。元251/250原本/lockを保持、監視1395/1396終了・後続なし。次は別retry2へorigin.value取得と実型を模したl50_view回帰検査を追加して同じ2カードを確認する。
[原因・回収証拠](../experiments/2026-10-16_loss-diagnostics-cold-retry1/result.md)。

**配置修正後の最初1対を251で開始（2026-10-16 00:43:18 JST）**: 元250の全回収/原因確認f6a0066後、実装dbd012eで環境検査用SubmissionAgentを元ZIPから/tmpへ展開。実際のFinalL50/NN/shadow/重み/2カード/seed26101501/制限は不変、実ASTから環境検査の参照3packageを検査する回帰確認を追加し軽量19群合格。旧版のcampaign/Notebook/失敗41原本/lockを保持し、別retry1の8 Notebookへ固定行列をコピーした。今回の起動は最初1対だけ。defence-ai251 v1/kernel138878748 running、実4セル/image/CPU/Private/offline/Input226 v1＋新版Dataset v1をAPI照合。prefix0/2検証・完走/性能追加0、監視1395/caffeinate1396がGET回収まで稼働。再POST/後続起動なし。現在の正本はexperiments/2026-10-16_loss-diagnostics-retry1、launcherは同cold-retry1。次はこの同版の全原本回収と独立検査。
[修正内容・実行記録](../experiments/2026-10-16_loss-diagnostics-cold-retry1/result.md)。

**250は対戦前の環境検査で停止・全回収済み（2026-10-16 00:37 JST頃）**: `check_runtime.py`が参照するSubmissionAgentを準備セルに展開していなかった。FinalL50だけを配置しており、ModuleNotFoundErrorで停止。runtime復元完了、prefix開始0/2・完走/性能追加0。全36出力＋API5原本=41ファイル/4,868,163 bytesのSHA・保存版1/実4セル/image/CPU/Private/offline/Inputを独立照合、失敗原本/lock/Notebookを保持。監視364/caffeinate365終了、後続未開始。次は別のretryディレクトリで環境検査用の元SubmissionAgentを配置し、同じseed/2カード/制限で未開始分を実行する。Agent/重み/提出ZIPは変更しない。
[失敗原因と回収証拠](../experiments/2026-10-16_loss-diagnostics-cold-pilot/result.md)。

**Phase1の最初のcold通常/記録1対を開始（2026-10-16 00:20:37 JST）**: defence-ai250 v1/kernel138875670 running、実4セル/指定image/Private/CPU/Internet Off/Input226 v1＋新版Dataset v1をAPI照合。L50/BM Red・seed26101501の隣接fresh process2prefixだけ。CPU5並列可能とのユーザー報告は記録し、同CPU厳密照合のため今回は1 Notebook内で順次。0/2 prefix検証・完走/性能追加0、途中ログ/保存版出力は未公開。監視364/caffeinate365がGET回収まで稼働、再POST/再開始/後続起動なし。元実装523938cとカード/ZIP/重みを保持。次は同版の終了出力を回収し、中立性/保守的3秒/7.5GiBと全SHAを独立確認する。
[起動条件・実行記録](../experiments/2026-10-16_loss-diagnostics-cold-pilot/result.md)。

**Phase1の診断ログ・中立性・shadowを実装（2026-10-16、native未実行）**: 変更前2559af4。実験専用nativeフックで元NN入力/行動を保持し、LI1の同時刻1機迎撃とNR1のraw RNorm全成立順位をshadow保存。短絡ゲートは未評価と区別、真値/Shot/Hit/Crashは対戦側に分離。実ZIPのdeploy/相対観測関数を含むstdlib・ASRCスタブ19群合格、ZIP2本と内部SHA不変。8個の4セルNotebookに12初回prefix＋20完走を固定し、最初1対のAPI原本/CPU/offline/全SHA回収検査後だけ後続を解除。3秒に初回構築/記録費用を保守加算、7.5GiB・2GiB出力・空き10GiB・各戦1800秒/各job4h/全体24h。C++内部RNG直接比較とnative CRSの独立再実行は未実装で検査範囲を明記。native初回0/12・完走0/20・新規POST/学習/性能追加0、動作候補/枝選択/Phase2 binding未実施。次は最初L50/BM Redの初回1対をKaggle固定CPUで実行・回収する。H4/L50両選択・既存戦績・Agent/重み/提出ZIPを維持。
[実装結果・検査と回収手順](../experiments/2026-10-15_loss-diagnostics/result.md)。

**敗戦型別の次実験を事前設計（2026-10-15、未実装/未実行）**: 第一候補LI1はL50で観測した侵入機への1機迎撃、変更はnative deployのturnのみ。半径60km/120秒窓を未検証の1組に固定、共有cacheは陣営/時刻/epoch分離・NN入力/重み/射撃/MWS/境界を保持。Phase1で許可航跡の射手を敵の護衛向け発射前に観測し実turn差が出るH4赤青各1件を要求。LI1未支持かつ既存機械条件成立時だけNR1、合成/成績での枝選択なし。H4条件付き経由点shadowはPublic既存勝ち#04に1機会のみ・7敗機会0で先行実装せず。5段階は12初回＋20診断→8動作→20seed160探索→別50seed400追試→ZIP共通4戦/LI1のみ同型1戦、最大593完走（NR1は592）。追試は元L50を全条件の対照にしL50枠の改善判定、H4置換は別。主対応差正2SE/副平均非負/相手陣営負2SEなし/エラー0。既存固定使用/予約360seedと新73重複0、2ZIP/内部SHA/17資料/行列を静的検査済み。旧13Oct規則/予約/300戦とPublic原本保持。新規POST/対戦/学習/Agent・重み・ZIP変更0。次はPhase1の読取りフック・厳密中立性・shadow・最初同CPU1対のNotebookを実装。
[5段階の計画・仮説・採否・カード](../experiments/2026-10-15_loss-driven-plan/plan.md)。

**Publicログの集約不一致と敗戦型を診断（2026-10-15）**: ヘッダ3勝に対し明細2勝のため両候補とも任意8件の全45通りで一致0、全10件を含む累計としても敗数不足。単純な2件省略説を除外、対象期間/更新時点等の原因はサーバー情報不足で未確定。21:32のリーダーボード画像に勝敗列はなく補完不能、運営への確認文案を未送信で保存。H4実ZIPの条件と全7,169射撃要求が一致。7敗中5件で中央2/3の両系列が先に消失、6件で残弾あり推定護衛射撃条件の機会なし、4件で外周1/4の片方に観測上の残弾減少なし。勝ち例にも消失/未発射はあり因果は未確定。L50は7敗すべて残存3〜4機、H4は5/7敗が0〜1機と敗戦型が異なる。両選択維持、H4の攻撃機会形成とL50の護衛喪失時配置を別仮説へ。原本/旧計画/採否/Agent/重み/ZIP不変、新規対戦0、基準300戦追加0。
[診断・図・根拠・確認文案](../experiments/2026-10-15_public-loss-diagnostics/result.md)。

**21時バッチ後Publicログ2本を回収（2026-10-15、ユーザー報告と原本）**: H4 1487.4176625675454（前回比−46.6274005480416）、L50 1524.6623664045276（＋16.6733519006476）、現表示L50＋37.2447038369822。各10明細を直接数えると双方2勝7敗1分・全20明細error=false。一方で先頭recordはH4 3勝5敗/L50 3勝4敗1分の各8件で不一致、原因未確定・合算禁止。H4は10件ともステップログあり、L50は全10件logs={}。原本計3,857,830 bytesをDownloadsとSHA一致で保持し、60桁Decimal/CSV/JSONへ集計。相手ID/共通seed/対戦IDなし、原票の平均はH4 0.318216(SE0.079988)/L50 0.380686(SE0.077632)だが統制比較へ流用しない。両選択を維持、次バッチの原本/Public変化と集約不一致・L50赤0勝5敗を追跡。新規実行/投稿/モデル・ZIP変更0、基準300戦への加算0。
[回収原本・全明細・不一致・次の判断](../experiments/2026-10-15_public-batch-2100-recovery/result.md)。

**Publicスコアと両選択を画像確認（2026-10-15 19:27のユーザー提供画像）**: 投稿ファイルのPublicスコア欄はH4 1534.045063115587、L50 1507.98901450388（H4 +26.056048611707）。両チェック/2/2、投稿日時はH4同日18:47:16/L50 18:47:06を確認。Publicという表示は確定、参加者戦の件数/勝敗/原票は未確認。メモ画面には実行結果okのみで、この2枚に対戦ログ取得ボタンは見えない。先のREADMEに基づく取得案内を現行UIの場所確認済みとは扱わない。両選択を維持し、バッチ後のPublic変化を観測する。新規対戦/投稿/選択操作/モデル・ZIP変更0。
[画像確認と訂正](../experiments/2026-10-15_evaluation-rules-and-results/result.md#1927のスクリーンショットで確認した訂正)。

**現行評価本文と両候補の選択を確認（2026-10-15、ユーザー提供）**: H4/L50両方が評価対象に選択済み。最大2本が1日3バッチ（案内6/13/21時、TZ明記なし）各約10戦、選択が対戦表へ反映された後に実行。1日6本提出と同時評価2枠を区別する。「Ok」だけでは勝敗/件数不明、1534/1508はデフォルト検証由来の初期レーティングの可能性もあり、参加者戦の優劣には未使用。配布v1.1.0 READMEとローカル文書の全bytes一致を確認し、投稿画面から取得するログのscore/record(win/loss/draw/nocontest)を確認先と特定。UIボタン位置は未確認、ログは各バッチで上書き・初期検証の詳細logsなし。評価期間は初期スコアへリセット/各約600戦/選択変更不可。MLなし2軸＋RLなし報酬軸の計60点が0で、ルールのみなら定性全体必ず0という旧解釈を訂正。主要スコア式/環境/制限は現行と一致し、本文を理由にZIP再作成しない。新規投稿/選択操作/対戦0。次はバッチ完了後の両投稿ログ取得、見当たらなければ投稿済みファイル画面から場所確認。以下は以前の履歴。
[結果の確認手順・現行ルール・訂正点](../experiments/2026-10-15_evaluation-rules-and-results/result.md)。

**H4/L50の投稿後レーティングと日次6回を受領（2026-10-15、ユーザー報告）**: H4 h4_20261013_candidate.zip=1534.045063115587、L50 learner50_20261014_candidate.zip=1507.98901450388、差H4−L50=26.056048611707。表示値ではH4が上、H4第一候補/L50追加比較候補を維持。投稿済みの報告として記録するが、実投稿/評価時刻・試合数・順位・無効/エラー・サーバー画面/原票は未取得で優劣確定はしない。日次上限6回をユーザー報告として採用、リセット/失敗時枠消費/今日の使用数・残枠は未確認。既存2候補を観測し、新しい有望候補1〜2本/日と修正余力を目安に運用、同一ZIP再投稿や枠消費自体を追試/目標にしない。今回新規投稿/Kaggle実行/性能標本追加0、次は両候補の消化対戦数・無効/エラー・相手別原票確認。以下は以前の履歴。
[報告値・出所・日次枠の使い方](../experiments/2026-10-15_first-submission-ratings/result.md)。

**L50提出ZIPの新版オフライン4戦・独立検査完了（2026-10-14）**: 248/249各v1 complete。実ZIPをFinalL50へ展開しBM/H4×赤青4戦・エラー0、全230原本/37,487,669 bytesのSHA、実4セル/固定image/CPU4/Private/Internet Off/Input226 v1＋新版Dataset v1、実4関数/reset/actualPolicy/Scope実呼出し復元を別stdlib監査で照合。初回込み行動最大0.377951547秒、RSS0.857880 GiBで3秒/7.5 GiB内。learner50_20261014_candidate.zipは4,539,323 bytes・SHAe5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994、Desktop同一。固定重み/config/NNは保持、初回短縮2ファイルだけ反映。指定torch2.7.0公開ソースのmask ASTも一致。最新GETで両保存版/4セル/Output一覧/ログ不変。submission_zip_offline_verified・未提出・性能加算0、H4を第一候補/L50を追加比較候補として保持。21:06:31 JST監視完了、92816/92817終了・実行中/待機/回収待ち0、Mac常時稼働不要。旧246/247は対戦前の検査器不備として原本/失敗/lock保持、今回4戦へ加算しない。実投稿サーバーのwheel/受理/順位は未確認。次は投稿開始後にユーザーがH4/L50を提出し受理・相手別原票を確認する。研究用L50中立性/既知TIMEUP診断は別に未実装。以下は以前の履歴。
[実ZIPと全原票・独立検査・制限確認](../experiments/2026-10-14_l50-final-zip-recovery/result.md)。

**L50実ZIPの最初1戦を独立検査合格、残3戦実行中（2026-10-14）**: 248 v1 complete、109原本/18,701,994 bytesの全SHA・実ZIP/13内部SHA/4関数/actualPolicy/Scope復元・得点を別stdlibコードで照合合格。初回/最大0.330732763秒・RSS0.857880 GiB、CPU4/3秒/7.5 GiB内・エラー0。最初合格後249 v1/kernel138666228へ残3戦をPOST一度、実4セル/固定image/CPU/Private/Internet Off/Input226 v1＋新版Dataset v1をGET照合。1/4検証、実ZIP最終offlineは未確定・未提出/性能0・H4維持。92816/92817稼働、終了までMac電源/通信・蓋を開く。旧246/247は対戦前検査器エラーの原本として保持。以下は以前の履歴。
[最初1戦と残3戦の記録](../experiments/2026-10-14_l50-final-zip-check-resume2/result.md)。

**L50最終ZIPのProbe保存をstdlibへ修正し再開（2026-10-14 20:40 JST）**: 旧247 v1も対戦前のProbe importで停止。runtime.saveがCPU venvにないpsutilへ間接依存した。旧246/247の全原本/失敗/lockと実戦0を保持。Probeはjson/Pathだけで保存、実Probeをnative部分だけstubにしruntime/psutil等のimportを拒否した模擬環境で実行/4関数/保存を検査する17群へ拡充し合格。実装6935993、ZIP/重み/4カード/seed26101401/環境/制限は無変更。248最初1戦→原票合格後249残3戦を開始、監視92816/caffeinate92817稼働・旧92454/92455終了。検証0/4・未提出/性能0・H4維持。終了までMac電源/通信・蓋を開く。以下は以前の履歴。
[検査器依存の修正と再開](../experiments/2026-10-14_l50-final-zip-check-resume2/result.md)。

**L50 ZIP検査のProbe参照を修正して再開（2026-10-14 20:29 JST）**: 旧246 v1はhelpers/probe_h4.pyという欠損参照で対戦前停止（環境復元・ZIP展開まで到達、実戦0）。全95出力＋API6原本/失敗/lockを保持。ZIP/13内部SHA/重み/seed26101401/4カード/環境/3秒/7.5 GiBは無変更、検査器の呼出し名だけ修正。欠損helper拒否を加えた軽量16群に合格、実装8c06785で247最初1戦→原票合格後248残3戦を開始。監視92454/caffeinate92455稼働、旧92081/92082終了。0/4・未提出/性能0・H4維持、終了までMac電源/通信・蓋を開く。以下は以前の履歴。
[検査器の修正と再開](../experiments/2026-10-14_l50-final-zip-check-resume/result.md)。

**L50追加候補の最終ZIP検査を開始（2026-10-14 20:18 JST）**: 旧L50固定重み/config/NNを維持し、検査済み初回短縮の__init__.py＋static_mask.pyだけを反映した13ファイルflat、learner50_20261014_candidate.zip（4,539,323 bytes・SHAe5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994）、Desktop一致。指定torch2.7.0公式ソースの内部mask ASTも固定runtimeと一致。実装6139f53・軽量15群合格、固定Inputから実ZIPを同一bytesへ再現するNotebookで246 v1/kernel138662398のBM Red 1戦を開始。実保存4セル/image/CPU/Private/Internet Off/Input226 v1＋新版Dataset v1をGET照合。初回込み3秒/7.5 GiB・warmupなし。最初1戦全原票合格後だけ247のBM Blue/H4赤青3戦へ。検証0/4・実ZIP offline未完了・未提出/性能0、H4維持。監視92081/caffeinate92082稼働、終了までMac電源/通信・蓋を開く。追加Save/POST不要。以下は以前の履歴。
[固定4カードと開始記録](../experiments/2026-10-14_l50-final-zip-check/result.md)。

**H4最終ZIPの新版オフライン4戦検査完了（2026-10-13）**: defence-ai244/245各v1 complete。実ZIPをFinalH4へ展開しBM/短縮L50×赤青の4戦・エラー0、全216原本/19,354,683 bytesのSHA、保存4セル/固定image/CPU4/Private/Internet Off/Input226 v1＋新版Dataset v1、必須4関数実呼出し/reset・actual FinalH4.H4Policyの由来を別stdlib監査で照合。初回込み両軍行動最大0.425181313秒（H4自身0.001334723秒）、RSS0.863659 GiBで3秒/7.5 GiB内。実ZIP15,433 bytes・SHA7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5、Desktop一致。08:10:03 UTCの再GETでも両実版/4セル/最新Output一覧/ログが一致。submission_zip_offline_verified、未提出・性能加算0・H4維持。08:08:57 UTC（17:08:57 JST）監視完了、86325/86326終了・実行中/待機/回収待ち0、Mac常時稼働不要。旧POST前403停止は原本保持。次は投稿開始後にこのZIPをユーザーが提出し、研究は別にL50の8初回＋12完走の中立性/既知TIMEUP診断を実装する。投稿サーバーの実wheel/受理/順位は未確認。以下は以前の履歴。
[全回収・独立検査・ZIPと制限の確認](../experiments/2026-10-13_h4-final-zip-recovery/result.md)。

**H4最終ZIPの新版オフライン検査を開始（2026-10-13 16:45 JST）**: 再作成した実ZIPをNotebookに固定し、defence-ai244 v1/kernel138456066で最初のBM Red 1戦を開始。保存4セル/固定image/CPU/Private/Internet Off/Input226 v1＋新版Dataset v1をGET照合。初回込み3秒/7.5 GiB・warmupなし・方策5ファイル無変更。最初1戦の原票/ZIP/実Policy由来/4関数検査合格後だけ245のBM Blue＋短縮L50赤青3戦へ進む。現在0/4検証、未提出・性能加算0。実装d23b641と軽量14群合格。旧版の開始前403停止はPOST未到達として原本保持し、全ページ自己所有一覧＋既知private/Input直接GET方式で再開。監視86325/caffeinate86326稼働、終了までMac電源/通信・蓋を開く。追加Save/POSTは不要。以下は以前の履歴。
[固定4カード・実装・開始確認](../experiments/2026-10-13_h4-final-zip-check-resume/result.md)。

**H4提出ZIPを再作成し、投稿準備と改善計画を固定（2026-10-13）**: ユーザーの誤削除依頼に対応しH4確定版5ファイルを無変更でsubmissions/h4_20261013_candidate.zipへ再作成、15,433 bytes・SHA7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5、Desktop同一。CRC/flat/内部SHA/構文/JSON/4関数静的export合格、最終ZIPの新版offline対戦は未実施・未提出。次は実ZIPのBM/短縮L50赤青4戦を最優先に検査し、改善研究を待たず投稿準備を完了する。L50は8初回＋12完走の同CPU中立性/既知TIMEUP診断後、BM赤青各1変更機会以上がある場合だけNR1標的変更案の動作診断→20新seed160戦主BM/副H4→50別seed300戦独立確認へ。元L50からの改善とH4置換を分け、旧NR1未実装/未測定と旧不採用案を区別。新予約26101301/02・26101310〜29・26101410〜59は旧固定/予約287seedと重複0。投稿開始日/日次枠/日程差/実サーバー版は未確定、レポート・期限前固定・容量予算も計画化。新slug未割当、新規POST/対戦/学習0・実行中0、Mac常時稼働不要。
[固定計画・仮説・次の実装](../experiments/2026-10-13_submission-improvement-plan/plan.md)。H4専用の最終ZIP検査Notebookはまだ未作成。

**新版300戦の基準評価を全回収・独立検査完了（2026-10-13）**: 227〜232/240〜243各v1 complete、正式180再利用＋新120＝300戦・エラー0。全2,478原本/87,486,560 bytesのSHA、実4セル/image/CPU/Private/offline/Input版/最新出力一覧とログ・100初期条件群を再照合。共通50seed赤青平均でH4/BM 0.615595（SE0.023546、75勝23敗2分）、L50/BM 0.541819（SE0.025147、44勝31敗25分）、L50/H4 0.601861（SE0.032272、61勝39敗）。主直接差+3.156SEだが、副BM対応差−0.073776/−2.234SEで事前条件不通過。H4維持/no_candidate_selected、独立追試候補なし。新L50初回80件0.200391〜0.489451秒、新120行動最大0.552690秒/RSS約0.870GiB、全Scope呼出し/復元を確認。旧233失敗1/15部分完走/原本/lockは除外保持。01:52:02 JST監視完了、両PID終了・実行中/未開始/回収待ち0、追加Save/POST・Mac常時稼働不要。既存提出ZIPは短縮未反映、最終提出条件は別。次は新版BM戦25TIMEUPを起点に診断計画を固定。以下は以前の履歴。
[全回収・原票と統計・判断・次の作業](../experiments/2026-10-13_v110-baseline-recovery/result.md)。

**PC容量整理完了（2026-10-13）**: 空き5.461→31.106 GiB、実測25.645 GiB増。再生成キャッシュと未使用インストール残骸を削除し、ユーザー許可後にMySQLエラーログ2本を各末尾10MiBへ縮小、古いCodex/Claude実行ファイルと未使用Xcode本体を削除。現行＋直前のツール版、会話・設定、Command Line Tools、MySQL本体、Agent/重み/ZIP/配布物/実験原本/Git/評価用venvは保持。使用中Chrome署名コピーとOS保護領域は保持。監視71911/caffeinate71912生存、整理後は正式210/300戦、job08/09実行中・job10待機。残試合の独立回収は未実施、旧233失敗も保持。Mac電源/通信・蓋を開ける継続条件は不変。
[削除内容・許可・容量実測](../experiments/2026-10-13_disk-cleanup/result.md)。

**新版300戦の残120戦を240で再開（2026-10-12 22:41 JST）**: 239で約84%の初回短縮・全4条件の8完走/全行動/得点一致を確認後、変更前98d38a4/計画3349b89/実装1b7f8c8・軽量10群合格。旧227〜232の正式180戦を全原票/全SHA・live保存版/実4セル/image/CPU/Private/offline/Input版で再検査し一度だけ参照。旧233の15部分完走/失敗1件/lockと旧300戦failed_not_evaluableを保持。元予定後半120戦を同seed/順序で新240〜243各v1へ固定し、240 v1/kernel138336850へPOST一度、保存4セルSHA/固定image/CPU/Private/offline/Input226 v1＋新版Dataset v1をGET照合しrunning。239と同SHAの候補2ファイルを別workだけに配置、元Agent/L50/ZIP/nativeと初回込み3秒/7.5GiB/warmupなしを保持。通常対戦計測・原票検査とScope実呼出し/復元/entry-exit一致を確認する。正式180/300、新検証0/120・最初30実行中/残90待機、全300までnot_evaluable/no_candidate_selected。最初30原票合格後だけ最大2並列で残90開始/全回収/独立集計、異常で新規停止・他系統回収。主/副/50seed単位SE/2SE条件は元計画不変、自動採用なし。監視71911/caffeinate71912生存、追加Save/POST不要、終了までMac電源/通信・蓋を開ける。以下は以前の履歴。
[再利用180戦の由来・新120戦の条件と実行記録](../experiments/2026-10-12_v110-baseline-resume/result.md)。

**239の短縮・全試合同等性を回収完了（2026-10-12）**: defence-ai239 v1/kernel138316933 complete、215原本/18,549,051 bytesを全SHA/実4セル/image/CPU/Private/offline/Input版/元・候補Agent/固定L50で再照合。初回8/8成功・失敗0、元2.157854〜2.209477秒→候補0.348225〜0.360070秒（平均約83.9%短縮）、4対全7SHA一致、SymPy初期import回避・同じ整数形状検査/復元を確認。8試合完走・エラー0、4対の全2,979チーム行動/5,418 NNと勝敗/得点/診断が完全一致。候補行動最大0.397467秒/RSS0.864567 GiB、実Tensor28境界/例外復元/RNG不変も合格。Phase 2短縮・Phase 3の4条件CPU全試合確認まで完了、全seed/最終投稿条件は未確認。性能加算0/自動採用なし、Agent/L50/ZIP/旧233失敗1件/旧300戦failed_not_evaluableを保持。20:15:07 JST全回収完了、両PID終了・実行中/回収待ち0。次は正式180戦を一度だけ保持し同じ予定の残120戦を短縮版で再開、233の15部分完走は加算しない。以下は以前の履歴。
[全回収・独立検査・短縮効果と次の評価](../experiments/2026-10-12_v110-static-mask-recovery/result.md)。

**整数マスク短縮案を239で開始（2026-10-12 19:47 JST）**: 変更前07cdd18/計画432a556/実装d69275e、stdlib・スタブ12群と旧Policyテスト合格。確認済みTorchのマスク検査で、通常整数の同じ検査順序/型/文言を保ちsymbolic初期importを避ける候補を別workに配置。CpuPolicy.step中だけ置換しfinally復元、特殊入力は元へ委譲、NN/重み/数値/乱数/warmup/制限は保持。defence-ai239 v1/kernel138316933 running、実4セル/image/CPU/Private/offline/Input226 v1＋新版Dataset v1をGET照合。固定seed26101242・対BM/H4赤青の元/候補8初回診断が全7SHA一致・3秒以内・全条件短縮・symbolic import回避を満たした場合のみ、同CPUの8完走比較へ自動継続。全行動の観測/NN/hidden/行動/RNG・得点と通常原票を一致検査。初回検証0/8・完走検証0/8・性能0、実短縮/全試合同等性は未確認。旧233失敗1件/旧300戦failed_not_evaluable/no_candidate_selectedとAgent/L50/ZIPを保持。監視70124/caffeinate70125がGET全回収・独立検査まで継続、追加Save/再POST不要、終了までMac電源/通信・蓋を開いた状態を維持。以下は以前の履歴。
[単一短縮案・初回/完走ゲートと実行記録](../experiments/2026-10-12_v110-static-mask/result.md)。

**238内部診断を全回収、計測版4件はタイムアウト（2026-10-12）**: defence-ai238 v1/kernel138311010 complete、90原本/14,183,629 bytesの全SHA・実4セル/image/CPU/Private/offline/Input版・環境/Agent/重みを再照合。capture_onlyの4件は2.623224〜2.853621秒で成功し237同条件の観測/NN/hidden/315state/行動/乱数前後SHAすべて一致。詳細計測版4件は3.000502〜3.002388秒で超過、4成功/4失敗・diagnostic_gate_not_passed、全4対の出力中立性は未確認。最大RSS0.902195 GiB。途中cProfile/層別spanにattention→_check_key_padding_mask→torch._check_with→symbolic_shapes→SymPy初期読込み（マスク検査包含2.327537〜2.530719秒）を確認。固定runtimeのSHA/同梱Torch実コードも読取り照合し、成功サイズ検査でもsymbolic_shapesを先にimportする経路を確認。Phase 2は原因経路切分けまで、次は同じ形状検査・数値計算を保ち不要な初期importを避ける単一短縮案。短縮実装/効果/旧233解消は未確認。試合完走/性能追加0、旧233失敗1件/旧300戦failed_not_evaluableとAgent/L50/ZIP/no_candidate_selectedを保持。19:01:17 JST自動回収完了、両PID終了・実行中/回収待ち0、追加Save/POST・Mac常時稼働不要。今回POST/対戦/推論/学習/ローカルnative0。以下は以前の履歴。
[回収結果・初回import経路・次の短縮候補](../experiments/2026-10-12_v110-forward-detail-recovery/result.md)。

**初回forward内部の8診断を238で開始（2026-10-12 18:53 JST）**: 変更前14ec28d/計画a2a6c18/実装323a709と軽量11群・旧Policyテスト合格後、defence-ai238 v1/kernel138311010へPOST一度。実保存4セル/image/CPU/Private/offline/Input226 v1＋新版Dataset v1をGET照合しrunning。237の4同CPU対厳密一致を保持し、同seed26101242・対BM/H4赤青・capture_only/phase_timingの8冷processで、子Module.forwardの包含spanと最初のroot forwardだけのcProfile（関数自己/包含時間・呼出元）を追加する。forward hook/warmupなし、初回構築/重み読込み込み3秒/RSS7.5 GiB。診断検証0/8・性能0、内部原因/短縮案の効果は未確認、既存Agent/L50/ZIP/no_candidate_selectedと旧233失敗1件/旧300戦停止を保持。監視69157/caffeinate69158がGET全回収・独立検査まで継続、追加Save/再POST不要、終了までMac電源/通信と蓋を開いた状態を維持。以下は以前の履歴。
[内部計測の条件・開始・回収状況](../experiments/2026-10-12_v110-forward-detail/result.md)。

**初回8診断を全回収・独立再検査（2026-10-12）**: defence-ai237 v1/kernel138290974 complete、90原本/5,562,899 bytesの全SHA・実4セル/image/CPU/Private/offline/Input226 v1＋新版Dataset v1・環境/Agent/固定重みを照合。初回8/8成功・失敗0、2.188604〜2.346054秒、最大RSS0.900375 GiB。4同CPU対の観測/NN/hidden/315state/行動/乱数前後SHAが完全一致し、今回の計測中立性を確認。root forwardの4回合計は1.925311〜2.068784秒（全体87.97〜88.24%）、重み読込み0.109428〜0.116346秒。短縮対象は初回推論内部へ絞るが、内部原因・短縮効果は未確認。phase 1計測完了、次はphase 2の内部切分けと短縮案実装。対戦完走/性能追加0、旧233失敗1件・旧300戦failed_not_evaluable/no_candidate_selectedとAgent/L50/ZIPを保持。監視は18:31:18 JST回収完了、両PID終了・実行中/回収待ち0、追加Save/再POST・Mac常時稼働不要。今回新規対戦/推論/学習/POST/ローカルnative0。以下は以前の履歴。
[回収結果・内訳・残る段階](../experiments/2026-10-12_v110-cold-action-recovery/result.md)。

**初回処理の8診断を237で開始（2026-10-12 16:56:47 JST）**: 変更前7d786f3、計画36db20e、実装1f0c025/軽量8群と旧Policyテスト合格後にPOST一度。237 v1/kernel138290974 running、実4セル/image/CPU/offline/Private/Input226 v1＋新Dataset v1をGET照合。失敗seed26101242/L50対BM・H4の赤青をcapture_only/phase_timing同CPU対として8冷process、最初のチーム行動だけを3秒/7.5 GiB/warmupなしで測り終了。構築/torch.load/state適用/forward/分布/sampleのspanと観測/NN/hidden/315state/行動/RNG前後SHAを比較。タイムアウトは診断失敗として保持、性能/完走0。内訳・計測中立性・短縮効果は未回収。監視65961/caffeinate65962がGET回収・独立検査まで継続、追加Save/再POST不要、終了までMac電源/通信・蓋を開ける。旧300戦停止/失敗1件/原本とAgent/L50/ZIP/no_candidate_selectedを保持。以下は以前の履歴。
[診断条件・実行・回収](../experiments/2026-10-12_v110-cold-action/result.md)。

**新版基準評価は初回3秒超過で停止・全出力回収済み（2026-10-12 16:36 JST再確認）**: 227〜232各v1 completeの180戦を正式再検査、233 v1 errorの完走15戦は診断として再検査（性能追加0）。seed26101242/L50対BM Blueの初回行動3.000461秒でTimeOut→公式ランダム代替→無効target4→deploy例外、対戦失敗1件を確認。原票未生成なので自動confirmed_match_errors=0/all_match_errors_known=falseをエラーなしと読まない。計196開始/195完走/1失敗/104未開始、全1,557原本47,118,576 bytesのSHA・実版/4セル/image/CPU/offline/Private/Input版/helper/Agent/重みを照合。完走最大行動2.843827秒/RSS0.959 GiB。監視はjob08〜10新規停止後にjob06も回収し16:20:49 JST正常終了、両PID終了・実行中/回収待ち0、Mac常時稼働不要。全300未完了でfailed_not_evaluable/no_candidate_selected維持。次は初回構築/重み読込み/推論の内訳計測と短縮、3秒制限・cold条件は維持。今回POST/新規対戦/学習/ローカルnative0。以下は以前の履歴。
[停止原因・回収結果・次の作業](../experiments/2026-10-12_v110-baseline-failure/result.md)。

**新版基準評価300戦を227で段階開始（2026-10-12 11:37 JST）**: 実装8a280fc/軽量8群合格後にPOST一度、227 v1/kernel138253921 running。実4セル/image/CPU/offline/Private/Input226 v1＋新Dataset v1をGET照合。共通50 seed・H4/BM、L50/BM、L50/H4の赤青各100/計300戦、検証0/300・最初30戦実行中・残270未開始。最初30戦原票合格後だけ最大2並列で後続開始/回収/独立検査、失敗時新規停止・他系統回収。監視59481/caffeinate59482生存、追加Save/POST不要、完了までMac電源/通信・蓋を開いた状態を維持。半日程度見込/監視上限24時間。torchを含む全乱数seed固定後の実native/完走は未回収、性能/最終投稿条件は未確認。旧版/診断7戦を合算せずAgent/L50/ZIP/no_candidate_selected保持。以下は以前の履歴。
[開始・固定条件・監視・未確認事項](../experiments/2026-10-12_v110-baseline/result.md)。

**新版300戦の基準評価を準備（2026-10-12）**: 変更前eaf74d5、事前計画a258239。H4/BM・L50/BM・L50/H4を共通50 seedの赤青で各100/計300戦、10 Notebook各30戦。主は直接L50/H4のseed単位赤青平均−0.5、副は共通BMへの対応差、独立50 seedのSE。全300原票合格後だけ正2SE/副の負2SEなしなら独立追試候補まで、自動採用なし。Input226版1の検証済み新版runtime/固定ZIPと新版Private Dataset版1、固定image/CPU4/Python3.10/offline/初回3秒/RSS7.5GiB。random/numpy/torch/シミュレータseed固定、Agent/重み/ZIP保持。最初30戦の全回収合格後に残9 Notebook最大2並列、失敗時新規停止・他系統回収、POST再送なし。軽量8群合格、実行/検証数は実行記録を参照。旧版/診断7戦を加算しない。以下は以前の履歴。
[計画・条件・実行記録](../experiments/2026-10-12_v110-baseline/result.md)。

**新版CPU7診断戦を回収・独立確認、7/7合格（2026-10-12）**: defence-ai226保存版1/kernel138205902はcomplete、全7戦完走・エラー0。初回モデルロード込み行動最大2.544887420秒/RSS0.953709 GiB、Python3.10.12/CPU4/offlineで制限内。新9wheel由来17,019ファイルをruntime内で自動独立照合、今回も全129原本/3,352,611,069 bytes・実Agent12ファイル・保存版/設定/Input/一覧/原票と得点を再検査した。Notebook処理38分49秒、自動回収は03:33:34 JST完了。FREE_VECTOR・有限315テンソル・L50のwarmupなし4戦を実確認。診断性能加算0・採用変更なし/no_candidate_selected維持、旧版成績へ合算しない。強さの統計評価・最終投稿環境の全確認は残る。監視両PID終了・実行中/回収待ち0、追加Save/再開始・Mac常時稼働不要。今回の新規対戦/学習/外部POST0。次は新版の両陣営多数戦によるH4/L50基準再評価。以下は以前の履歴。
[回収結果・検証範囲・残作業](../experiments/2026-10-12_simulator-v110-smoke-recovery/result.md)。

**新版Private Inputを登録・CPU7診断戦を226で開始（2026-10-12 02:41 JST）**: 実装a69a000/受取形式修正d499708を保存、新Private Dataset masahirotatsuta/asrc-simulator-v110-20261012版1 ready、GET再取得で9wheel＋requirements＋manifestの全11SHA合格。旧Datasetを上書きしない。開始前自己所有179件/最大225・226不存在、旧Input defence-ai4 v2 complete/固定imageをGET確認後、新defence-ai226 v1/kernel138205902へPOST一度。保存4セルSHA/固定image/CPU/GPU・TPU Off/Internet Off/Private/Input4 v2＋新Dataset v1を照合しrunning。Notebook内でBenchMark同士1戦の原票合格後だけH4/L50両陣営6戦、初回モデルロード込み3秒/RSS7.5GiB/CPU4・対戦と原票検査はPython3.10。実検証済み0/7、新版nativeロード・マウント・モデル互換性・完走は未確認。監視54532/caffeinate54533生存、GETのみで成功/失敗の原本回収と独立検査（新runtime内wheel由来bytesも再照合）まで自動継続。診断性能加算0・自動採用なし、Agent/L50/ZIP/no_candidate_selectedと旧原票を保持。追加Save/再POST不要、回収終了までMac電源/通信・蓋を開けた状態を維持。次は保存版の全回収結果と7戦原票を確認し、その後に新版多数戦の基準再評価。以下は以前の履歴。
[開始・固定Input・監視・未確認事項](../experiments/2026-10-12_simulator-v110-cpu-smoke/result.md)。

**配布版1.1.0へ差分移行・新版CPU疎通7戦を準備（2026-10-12）**: 移行前5aeecd6と旧Linux配布を保存し、61差分の55件を取り込み/独自修正6件を保持。新wheel9個・本体/ヘッダ/シナリオ/公式fight・validatorを更新、HandyRL独自学習yaml3件の護衛条件を同期。fightの公式ロジックは保持し、終了後の独自diagnosticsと新版対応集計を追加、旧版混合/非有限値/失敗の成功計上を拒否する。新InputはSHA固定のzip_data/simulator_v1.1.0_kaggle_input.zip（50,627,462 bytes）、旧Datasetは上書きしない。Notebook simulator_v110_cpu_smoke.ipynbと貼付4セルを生成：defence-ai4保存版2 Output＋新版専用Private Dataset、固定旧image/CPU/Internet Off/Private、旧runtime復元後に新9wheelをforce-reinstallしてinstalled native bytesも照合。BenchMark同士1戦の原票合格後だけH4/L50の両陣営6戦へ進み、初回モデルロード込み3秒/RSS7.5GiB/affinity4を確認。全7戦合格後のみ新版runtime bundle保存。軽量7件/Notebook fixture5群/旧Policy検査合格、実ASRC/torch/Ray/モデルロード/対戦/学習/外部POST0。新版の動作・性能・提出互換性は未確認、診断7戦は性能へ加算しない。現行Agent/L50/ZIP/no_candidate_selectedと旧原票を保持。次は新Private Inputを作成し、実image/Input版/保存4セルを照合して7戦実行→保存版回収・独立原票検査。新版多数戦の基準再評価とNR1接続はその後。実行中/回収待ち0、Mac常時稼働不要。以下はこれまでの履歴。
[移行結果・実行条件・未確認事項](../experiments/2026-10-12_simulator-v1.1.0-migration/result.md) /
[新版CPU疎通Notebook](../kaggle_nb/notebooks/simulator_v110_cpu_smoke.ipynb)。

**配布版1.1.0を確認・次は新環境への移行と基準再評価（2026-10-12）**: Downloadsのsimulator_dist.zipはREADME版1.1.0、187,818,818 bytes、SHA `d6eb53468bc570fdc7675603d0151b3107d41f02c5a256fda7b371f25ec06751`。全7,187ファイルCRC成功、現行展開物と同一543/差分61/未展開等6,583。Linux wheel9個すべて同じファイル名・版でSHA変更。命中判定・抗力・航跡/観測速度・機体direct制御・護衛初期条件・Hitイベントによる公式得点集計が変わるため、以下の成績・完走・旧アンカーは旧環境の記録であり、新版の基準や提出互換性の証明に流用しない。配布BenchMark6ファイル等は同一でも再測定が必要。既存L50は保持し、まず新版CPUロード/疎通/制限/性能を確認する。fightの独自診断項目と集計、HandyRL独自修正、Notebook埋込設定を保持して差分移行する。zipはgitignore対象zip_data/simulator_dist_v1.1.0.zipに保存。今回は検査/記録のみ、依存/Agent/重み/ZIP変更・対戦/学習/外部API操作0。Kaggleの新配布反映・投稿サーバー切替日は未確認。NR1旧規則/計画とno_candidate_selectedは履歴保持、新版で旧アンカーのまま開始しない。次の優先作業は移行前コミット、旧配布分離、新Inputの版/SHA固定、Kaggle CPU疎通とH4/L50基準再評価。以下は旧環境の履歴。
[検査結果・差分・移行手順](../experiments/2026-10-12_simulator-v1.1.0-audit/result.md)。

**EP2全対の事後診断・次候補NR1を固定（2026-10-08）**: cf101d0で解析範囲を固定、全160性能試合/80対/191,633判断/112実変更を解析し20e396dへ保存。EP2変更は全件護衛へ接近、raw RNorm増加43/減少69、実発射通常A732→EP2772、hitCounts233→232、護衛生存へ5/喪失へ6。件数は事後説明で、主H4−0.923 SEの不採用/no_candidate_selectedを維持。次の単一仮説NR1をb6051e8へ事前保存：元NN全ゲート成立時だけ、同じ成立集合のraw RNorm最小を選ぶ。元最小同値は保持、変更時は厳密減少、敵役割/物理原票/護衛接近/TF系や入力偽装は加えない。全通常A80試合/94,095判断を独立検算し、835射撃可能中106変更機会（H4 30/BenchMark76）。実発射/性能ではない。8確認点を206/207/208 v1由来の4通常A条件に固定。消費SHA2群1,031/237、全1,714射撃指令と112幾何、106匿名ID/入力不変、境界10/異常9、176カード/最小ID/旧使用予約176seedとの非重複が合格。読取り8→動作8→新20seed26100810〜29の160比較、計176戦/28 Notebookを計画、主H4正2SE/悪化なしでも独立追試候補まで、確認seed30〜49予約。最小同値ライブ例0はfixtureのみ。実Agent/Notebook/監視器未接続、外部live再GET/新slug割当未実施、新規対戦/推論/学習/POST/性能追加0・実行中0、Mac常時稼働不要。Agent/L50/ZIP/no_candidate_selectedと旧失敗原票/lock保持。次は固定Python3.10 workerを使うNR1実験接続と最初同CPU読取り1対からの段階診断。以下は以前の履歴。
[EP2全対解析](../experiments/2026-10-08_ep2-postmortem/result.md) / [NR1規則・検証・次の実装](../experiments/2026-10-08_normalized-range-ranking/result.md)。

**EP2を225まで全回収、改善未確認で不採用（2026-10-08 11:13:29 JST GET）**: 成功193/194と196〜225の全32版v1 complete、正式184戦（診断24＋性能160）・対戦エラー0。全8,432原本/2,737,740,576 bytes・実4セル/image/CPU/Private/offline/Input6版/一覧/ログ/全SHAを照合、全211,906 NNとゲート/物理/自然な観測・弾数・履歴/hidden/RNG/元A/固定8分類を独立全再検査。新180戦の全270 worker実Python3.10.12/固定executable/affinity/要求・応答・順序拘束成功、前回算術差修正は実完走。行動合計最大1.038208秒/RSS0.900986 GiB、checker最大16.555284秒/RSS0.128929 GiB。20 seedの赤青平均対応差をDecimal50桁で原スコアから再計算し一致。主H4は通常A 0.5417535140→EP2 0.5220332674、差-0.0197202466/SE0.0213630837=-0.923099 SE。BenchMark差-0.0013297862/SE0.0297276237=-0.044732 SE、事前負2SEフラグなし。正2SEに届かずEP2不採用/独立追試対象外、有意悪化とは断定しない。性能80対の54対/target変更112回は実確認、通常A/L50・現行Agent/重み/ZIP/no_candidate_selected維持。10:55:22 JSTに監視正常終了（11時間22分57.8秒）、実行中/回収待ち/未開始0・両PID終了。追加Save・Mac常時稼働不要、今回回収POST/学習/新性能追加0。旧195 error/失敗1/原本/lockを保持し正式成功へ加えない。死亡分類は未観測guardのみ。全原票・統計・8,737消費源SHA/270 worker/CSVを封印。最終採用方策・提出条件の残検査は別、次は保存軌跡から別の単一仮説を検討（未着手）。以下は以前の履歴。
[全回収・独立統計・不採用判断](../experiments/2026-10-08_ep2-final-recovery/result.md)。

**EP2修正版196〜198の6戦を回収・固定3.10検査の実完走を確認（2026-10-08 00:06:42 JST）**: 3版complete、全447原本/113,264,417 bytes・全1,100消費源SHA/実4セル/image/CPU/Private/offline/Input版/一覧/ログを照合、原archive不変。新6戦・全4,544 NN/同CPU対/元A/固定分類成功、対戦エラー0・新失敗0。前回195同条件の196は全1,504 NN/全ストリーム/411秒入力一致、全9 worker実Python3.10.12/固定executable/affinity/厳密原票・要求/応答/ログ/SHAが合格し算術差修正を実確認。提案7・実変更0（readonly）。行動合計最大0.631134秒/RSS0.888668 GiB、checker最大6.537480秒/RSS0.128078 GiB。継承4＋新6で正式10/24（読取り10/12、動作0/12）・性能0/160/not_evaluable/no_candidate_selected。199 v1/kernel137501896 running、監視94550/caffeinate94551生存・失敗/回収待ちなし。199合格後だけ200動作最初1対単独、全24診断/8分類/死亡guard後のみ元160比較、最大2・予定最終225は全ゲート合格時。GET一覧時点200〜225未作成、既存監視は自動継続、今回回収コードPOST/性能追加0。旧195 error/失敗/原本/lockとAgent/L50/ZIP保持、195は成功へ加えない。追加Save不要、監視終了までMac電源/通信/蓋を開いた状態を維持。以下は以前の履歴。
[回収・修正確認・次の検証](../experiments/2026-10-08_ep2-progress-recovery/result.md)。

**EP2検査器を固定Python3.10へ統一・196で段階再開（2026-10-07 23:33:54 JST）**: 変更前3b654af、旧193/194 complete・195 error/原本414件/失敗/POST lockを保持。試合/対比較の全原票検査を固定PYへ渡し、3.12直接呼出しを拒否、有限JSON/Python/executable/SHA/検査時間/RSS/affinityを保存・独立照合する。probe/NN/元30helper/Agent/L50/ZIPと厳密一致・制限は不変。正式4診断を全原票再検査して継承、旧195の2戦を成功へ加えない。修正版196〜225の30 Notebookを固定、まず195と同条件の読取り1対単独→残18診断→正式24/観測8分類/死亡guard後だけ元160性能比較、各段階最初1対単独/最大2/失敗時新規停止・他系統回収。性能0/160・no_candidate_selected、独立追試は未開始。0562934保存後POST一度、196 v1/kernel137498333 running・保存4セル/image/CPU/Private/offline/Input4 v2・11/174 v1一致を独立GET照合。全196〜225不存在/173〜176版・元コードを開始前GET確認。監視94550/caffeinate94551生存、継承4/24・新規原票0/20・性能0/160、実行中は最初1対のみ。実マウント/対戦/修正検査の完走は回収後に判定、後続は全原票合格時だけ・全段階合格時の予定最終225。追加Save不要、監視終了までMacの電源/通信/蓋を開いた状態を維持する。旧記録と現行提出物は保持。以下は以前の履歴。
[修正・開始・未確認事項](../experiments/2026-10-07_ep2-checker-resumption/launch_result.md)。

**EP2の193〜195を回収、195は検査器のPython算術差で停止（2026-10-07 22:58:40 JST GET）**: 193/194 v1 complete・195 v1 error。全414原本（396成果物＋API18）/115,282,249 bytesのSHA・実版/4セル/固定image/CPU/Private/offline/Input4 v2・11/173/174 v1/一覧/ログを照合、原archive不変。6戦はvalidator正常終了・対戦エラー0、指定Python3.10で全4,922 NN/ゲート/物理/元A/同CPU対/5固定分類を独立再検査成功。行動合計最大0.533752秒/RSS0.888729 GiB。193/194の正式4診断は保存報告と一致。195は対戦後check_match→independent_decisionの逐次加算対builtin sum一致assertで停止。Notebook側3.12系と対戦3.10.12の算法差を原票だけで再現し、全2,461判断で3.10不一致0/3.12は195の2レコードの距離変化率のみ末尾1bit差、標的/接近/順位など他値差0。初回630秒BlueF1、NN不一致/対戦/マウント失敗ではない。検査器の版違い呼出しを見落とした実装問題と判断、許容差追加/元規則変更なし。正式診断4/24・失敗195の2戦別記、実動作0/性能0/160/not_evaluable/no_candidate_selected。20:12:18 JST（31分23.1秒）に新規停止・他系統回収完了、両PID終了・実行中/回収待ち0、196〜224全29名未作成/18診断＋160比較未開始。195 error/summary/error1/原本/POST lockとAgent/L50/ZIP保持、今回POST/実対戦/forward/学習/性能追加0。414原本/559消費源SHA・CSV・数値比較を封印。追加Save不要・Mac常時稼働不要。次は検査を固定Python3.10 subprocessへ統一し新規最初1対から段階再開（未実装/新最終番号未確定）、旧224まで自動進行中ではない。以下は以前の履歴。
[EP2回収・原因・未確認事項](../experiments/2026-10-07_ep2-recovery/result.md) / [再開前の修正](../experiments/2026-10-07_ep2-recovery/next_steps.md)。

**EP2を実験接続・最初同CPU1対を193で開始（2026-10-07 19:41:56 JST確認）**: 変更前f3e1255、実装01e9407保存。事前固定規則のSHA不変、読取り12→動作12→新20seed26100710〜29の160比較、32 Notebook/184戦を固定。軽量/保存原票9群合格：101接近順位/匿名ID/入力不変、32実adapter fixtureと24 guard、境界10/異常9、6保存Aの全4,789 NN/8固定点、NN capture・mask/hidden/RNG/bytes、空出力/転送再開/他系統回収/開始ゲート/全184カード/対応SE。ローカル実ASRC/Ray/torch/pickleなし。GETでInput4 v2・11 v1・173〜176 v1 complete/原コード/image/設定、193〜224全名不存在を確認後POST一度。defence-ai193 v1/kernel137472608 running・保存4セルSHA/固定image/CPU/Private/offline/TPU Off/Input4 v2・11/173 v1照合。監視91176/caffeinate91177稼働、診断0/24・性能0/160検証（最初2試合のNotebook実行中/182未開始）。runningをマウント成功/完走とは扱わない。各段階の最初1対原票合格後だけ残り、全24診断/観測8分類合格後だけ160、最大2系統で自動開始/回収/独立検査。異常で新規停止し他系統回収、POST再送/CPU再抽選/NN許容差追加なし。死亡分類は未観測でfixture/runtime guardのみ。全ゲート合格時の予定最終224 v1、追加Save/POST不要。性能/採否未確認・独立追試未開始/no_candidate_selected、現行Agent/L50/ZIPと旧124/129/151失敗保持。Macの電源・通信・蓋を開いた状態を維持する。以下は以前の履歴。
[EP2の開始・固定計画・次の回収](../experiments/2026-10-07_ep2-execution/launch_result.md)。

**EP1全80対の解析・次の単一候補EP2を事前固定（2026-10-07）**: 既存160試合/184,748判断/112実変更を全解析。護衛生存へ5/喪失へ3、実発射A706→EP1714、主H4−0.441 SEでEP1不採用維持。112変更中27は護衛との観測距離が非減少、うち10は接近中→非接近へ切替。現在の近さと接近方向を区別する動機で、悪化原因とは断定しない。be2e704に解析、534ce7bにEP2規則を事前保存。EP2は元NN全ゲート成立時だけ、観測相対位置/速度の内積<0の候補を距離/raw RNorm/indexで選ぶ。候補なしは元射撃を保持、target0/元ゲート失敗/護衛死亡も無変更、TF系/EP1を重ねない。全通常A80試合/91,205判断を別算術でも検算し、822発射可能のうち101変更機会（H4 32/BenchMark69）、242は接近候補なしで保持。実発射/勝敗/性能ではない。8確認点を173〜176 v1の6通常Aへ固定、死亡guardは保存Aに未観測で境界fixtureのみ。全原本SHA2群（1,031/246）、入力/ラベル不変、境界10/異常9、最小ID/カード/SE/対話JS合格、実ブラウザ描画未確認。24診断→新20seed26100710〜29の160比較、主H4対応2SE/悪化なしでも独立追試候補まで、確認seed30〜49予約。実Agent/Notebook/監視器は未接続、新規対戦/NN/学習/POST/性能追加0、現行Agent/L50/ZIP/no_candidate_selectedと旧124/129/151失敗保持。次はEP2の実験専用接続・最初同CPU1対から段階診断。以下は以前の履歴。
[EP1全対解析](../experiments/2026-10-07_ep1-postmortem/result.md) / [EP2規則・診断・次の実装](../experiments/2026-10-07_escort-approach-ranking/result.md)。

**EP1全176試合を回収完了・今回は不採用（2026-10-07）**: 診断16/16＋本比較160/80対/20 seed、対戦エラー0。125/126/127/128/130と172〜192全26 Notebook各v1 complete、全6,834原本（6,678成果物＋API156）/2,522,791,145 bytesのSHA・実4セル/固定image/CPU/Private/offline/Input版/環境/helper/Agent/L50/ZIPを照合。全202,688 NN/ゲート/距離順位/RNG・同CPU対の介入前一致を再検査、validator原本のDecimal50独立統計も一致。対H4 A 0.552079→EP1 0.543096、差−0.008982/SE0.020366＝−0.441 SE。BenchMark差＋0.011368＝＋0.381 SE、負の2 SE悪化フラグなし。主指標の正2 SE未達で改善未確定/no_candidate_selected、独立追試候補なし。行動合計最大2.773474秒/RSS0.893093 GiB、制限内。2026-10-07 05:01:12 JSTに監視完了、全体8時間40分34.4秒、両PID終了・実行中/待機/回収待ち0、最終192 v1。今回GETのみ/追加POST0、旧124/129/151 error/原本/lockと現行Agent/L50/ZIP保持。Input126のマウント回避から全比較まで完走。次は全80対ログに基づく別の単一仮説の事前設計（未着手）、CPU/最終提出条件全完了とは扱わない。以下は以前の履歴。
[全回収・独立統計・判断](../experiments/2026-10-07_ep1-final-recovery/result.md)。

**Input126でマウント復旧確認・全16診断合格、173/174で性能比較開始（2026-10-06 20:32:03 JST）**: 172 v1/kernel137316331 complete、全133成果物＋API6原本/40,394,641 bytes・実4セル/固定image/CPU/offline/Input4 v2・11/126 v1/環境/helper/Agent/L50/ZIPを照合。新2048 NN推論合格・対戦エラー0、288秒標的変更1・固定入力一致・介入前物理97/NN388完全一致・target-only。行動合計最大0.409840秒/RSS0.893093 GiB。継承14＋新2で読取り8/8・動作8/8、診断16/16完了。最新GETで173 v1/kernel137317447・174 v1/kernel137317486 running、保存コード/設定/image/Input4 v2・11 v1照合。監視77294/caffeinate77295生存、性能0/160検証・16試合分の2 Notebook実行中/144待機、元20 seed/順序/対応SEを最大2で自動継続。マウント回避は実結果で確認、改善/採否は未確認/no_candidate_selected。旧124/129/151 error/原本/lockと現行Agent/L50/ZIP保持、予定最終192 v1は全段階合格時のみ、追加Save/POST不要。以下は以前の履歴。
[マウント復旧・全診断・比較開始](../experiments/2026-10-06_ep1-mount-confirmation/result.md)。

**Input102を126へ変更し不足2診断を172で開始（2026-10-06 20:21:21 JST確認）**: e55c772保存後、defence-ai172 v1/kernel137316331へPOST一度、running・保存4セルSHA/固定image/CPU/Private/offline/TPU Off/Input4 v2・11/126 v1をGET照合。元102と全原票/288秒入力一致の126を基準として、新Blue/H4通常A→EP1を同Notebook/CPUで実行。監視77294/caffeinate77295稼働、継承診断14/16・新規0/2・性能0/160検証。runningだけでマウント成功/完走と扱わず最初原票を確認中。新2合格後だけ元160比較を最大2系統で自動開始/回収/独立検査、全段階合格時の予定最終192 v1。旧版error/原本/lockとEP1/NN/Agent/L50/ZIP/no_candidate_selected保持、追加Save/POST不要。以下は以前の履歴。
[参照修復後の開始・自動回収](../experiments/2026-10-06_ep1-mount-resumption/launch_result.md)。

**151の原因はInput102のマウント失敗、同等原票126へ参照修復（2026-10-06）**: ユーザー提示UI原文でERRORED_MOUNTING_DATASET・102 Output・30回retry exhaustedを確認。入力準備段階、GCS詳細/旧129の原因は未確認。元102 Aと126 v1 A_referenceは全4ストリーム/物理/観測/行動/RNG/結果/参照共有関係と288秒固定入力SHAが完全一致。Inputだけ126へ変更し、元確認点/カード/EP1/NN/全helper/run_batch/回収器/controller/Agent/L50/ZIP/image/制限/統計は保持。実run_batchの参照探索と欠損/改ざん/重複拒否を含む9群/全21 Notebook合格。新172..192：不足Blue/H4同CPU2診断の合格後だけ元160比較へ、最大2系統。172不存在/Input4 v2・11/126 v1 complete、126版/ソース/132成果物一覧一致をGET確認。継承14/16・新規0/2・性能0/160、実マウント/完走は未確認、開始は開始記録参照。旧124/129/151 error/原本/lockとno_candidate_selected保持。以下は以前の履歴。
[マウント原因・参照修復・再開](../experiments/2026-10-06_ep1-mount-resumption/launch_result.md)。

**EP1再開151も空出力error、修正した回収は正常動作（2026-10-06 19:35:07 JST）**: b6b558cの8群/14実診断継承は合格、新151 v1/kernel137310758へPOST一度・running照合後、2026-10-06 19:31:47 JSTにerror。最新GETでも出力0/ログ[]/原因欄空、API6原本319,901 bytesの全SHA・実4セル/固定image/CPU/offline/Input4 v2・11/102 v1を照合。今回は空出力をfailed_recoveredへ保存して新規開始停止・監視正常終了（controllerクラッシュなし）。両PID終了/実行中0、継承診断14/16・新規0/2・性能0/160、後続POST/再送0。実対戦開始/エラー数/原因は未確認、旧129と同じ原因とは断定しない。旧124/129/151の版/原本/lock・EP1/NN/Agent/L50/ZIP/no_candidate_selected保持。Kaggle UIの実行履歴エラー文を質問、原因切分け前の同様POST追加は行わない。以下は以前の履歴。
[再開の失敗回収・次の確認](../experiments/2026-10-06_ep1-resumption-recovery/result.md)。

**EP1不足2診断を新規151で開始（2026-10-06 19:31:15 JST確認）**: b6b558c保存後、defence-ai151 v1/kernel137310758へPOST一度、running・保存4セルSHA/固定image/CPU/Private/offline/TPU Off/Input4 v2・11/102 v1をGET照合。確認済み14診断を全原票/NN/同CPU対再検査と全SHAで継承し、新規Blue/H4通常A→EP1を同Notebook/CPUで実行。診断14/16・新規0/2・性能0/160検証、2試合のNotebook実行中/160性能待機。監視76327/caffeinate76328生存。新2原票合格後だけ元160比較を最大2系統で自動開始/回収/独立検査。空出力API6原本の失敗保存・他系統回収・新規停止・通信時同版GET再開を8群で検査済み。旧124/129 error/原本/lock/停止原本とAgent/L50/ZIP/no_candidate_selected保持、実完走/改善は未回収。全段階合格時の予定最終171 v1、追加手動Save/POST不要。以下は以前の履歴。
[不足診断の開始・自動回収](../experiments/2026-10-06_ep1-resumption/launch_result.md)。

**EP1の空出力回収を修正・不足2診断の再開版を固定（2026-10-06）**: 変更前120a414、旧124/129 error/原本/lock/コード/停止原本を保持。確認済み14診断を全原票/NN/同CPU対で再検査し、API/版/Input/重み/helper/SHAを継承manifestへ固定。空出力でもAPI6原本を保存し失敗を明示、archive例外をjob内で扱い別系統回収/全新規停止、通信中断は同版GETのみ再開。実129空応答・取得中断/改ざん・5失敗条件・21 Notebook/176総カード/対応SE等8群合格。EP1/NN/runtime/helper/Agent/L50/ZIP/image/制限/統計条件は同じ。新151..171：不足Blue/H4同CPU2試合の合格後だけ元160比較を最大2系統で開始。151不存在/Input4 v2・11/102 v1 completeをGET確認、実開始は開始記録参照。性能未確認/no_candidate_selected維持。以下は以前の履歴。
[空出力修正・継承・段階再開](../experiments/2026-10-06_ep1-resumption/launch_result.md)。

**EP1修正版の診断14/16を回収・129の出力なしerrorで停止（2026-10-06 18:30:52 JST）**: 125/126/127/128/130各v1 complete、129 v1/kernel137290862 error・出力0/ログ[]/原因未確認。全765成果物＋API36原本/262,985,349 bytes・実4セル/固定image/CPU/offline/Input版/環境/helper/Agent/L50/ZIPを照合。読取り8/4対は4,558 NN対応・全原票完全一致、動作6/3対は初変更339/255/294秒・target-only/介入前一致、標的変更7。全14試合15,892推論検査合格・対戦エラー0、行動最大1.043970秒/RSS0.889599 GiB。129の対戦開始/エラー数は不明。16:58:11 JSTに監視が空出力assertで停止、保存応答で再現。旧停止原本を保持し、失敗API原本と別系統130を回収、現在failed_stopped_new_starts・実行中0・両PID終了。Blue/H4動作2と性能160未検証、今回POST0/no_candidate_selected/not_evaluable/Agent/L50/ZIP保持。次は空出力回収・他系統継続の修正後に不足2診断だけ同CPUで新規実行（未実装・未開始）。以下は以前の履歴。
[完了分回収・停止原因・次の条件](../experiments/2026-10-06_ep1-progress-recovery/result.md)。

**EP1修正版の最初2診断を開始（2026-10-06 15:47:36 JST確認）**: 実原票回帰/軽量9群合格の84b8f34保存後、defence-ai125 v1/kernel137284050へPOST一度。running・実4セルSHA/固定image/CPU/Private/offline/TPU Off/Input4 v2・11/98 v1をGET照合。通常A_reference→EP1_readonlyを同Notebook/CPUで新規実行、原票検証は診断0/16・性能0/160、最初2試合実行中/174待機。監視73371/caffeinate73372生存。最初1対合格後だけ残り6読取り→全8後に8動作→全16後に160比較を最大2系統で自動開始/回収/独立検査、異常で新規停止。実完走/NN側録中立性/性能改善未確認、旧124 error/原票/lock/コードとAgent/L50/ZIP/no_candidate_selected保持。全段階合格時の予定最終150 v1、手動Save/POST追加不要。以下は以前の履歴。
[修正版の開始・自動回収](../experiments/2026-10-06_ep1-retry/launch_result.md)。

**EP1の2検査前提を修正・実原票回帰/軽量9群合格（2026-10-06）**: 変更前722f42b、旧124のerror/failed/原票/lock/コード保持。新実行版でNN forwardと確率的行動選択後RNGを区別し、forward/warm/Policy間/deploy整合を検査。生UUIDは既存検証済み関数のラベル/参照共有関係へ修正。旧1548 NN・確率的stub6推論・NN/乱数6異常・参照5異常・全4ストリーム/診断経路・26 Notebook/176段階カード/対応SEを検査成功。EP1規則/runtime/NN側録/元30 helper/Agent/L50/ZIP/image/Input/制限/統計保持、許容誤差追加なし。読取り8→動作8→新20seed160を同CPU対・最初1対先行・最大2で再固定。125不存在/Input版をGET確認、実開始・回収数は開始記録参照。旧完走Aを新対へ合算せず、性能未確認/no_candidate_selected維持。以下は以前の履歴。
[修正・回帰・段階再開](../experiments/2026-10-06_ep1-retry/launch_result.md)。

**EP1初回を回収：通常A 1戦完走、検査器の前提不備で停止（2026-10-06）**: defence-ai124 v1/kernel137257992はAPI error、105出力＋API6原本/35,838,342 bytesの全SHA・実4セル/旧image/CPU/offline/Input4 v2・11/98 v1を再照合。通常A_referenceは1161秒/387step/1548推論・対戦エラー0、行動合計最大0.505853秒/RSS0.889046 GiB。停止はNN直後と行動選択後RNGの同一要求という検査器不備。元PolicyはisDeterministic=Falseでsamplingが乱数を消費。1548全NN入力/hidden/logits/mask/bytes・forward内RNG不変とsampling後/次Policy/deployのリンクを独立検査成功。さらに生UUIDの直接比較という潜在不備を確認し、既存検証済み参照共有関係検査で全正規化4ストリーム/物理/観測/行動/RNG/結果が固定旧Aと完全一致。旧error/failed/原票/lock/実行コード保持、診断対0・元campaign検証0・175未実行・性能0・no_candidate_selected維持。11:32:31 JST異常停止、両PID終了・実行中0、今回POST0。次は2検査前提の修正と実原票回帰後に同CPU最初1対を新実行版で開始（未実装・未開始）。以下は以前の履歴。
[全回収・停止原因・次の修正](../experiments/2026-10-06_ep1-recovery/result.md)。

**EP1の最初2診断を開始（2026-10-06 11:22:06 JST確認）**: 接続/軽量8群をa421c34へ保存後、defence-ai124 v1/kernel137257992へPOST一度、running・実4セルSHA/旧image/CPU/Private/offline/TPU Off/Input4 v2・11/98 v1をGET照合。通常A_reference→EP1_readonlyの同CPU1対、診断0/16・性能0/160検証、2実行中/174待機。監視70735/caffeinate70736生存。最初1対原票合格後だけ残り6読取り→全8後に8動作→全16後に160比較を最大2系統で自動開始/回収/独立検査、異常で新規停止・他系統回収。実完走/NN側録中立性/改善は未回収、Agent/L50/ZIP/no_candidate_selected/旧error・原票・lock保持。予定最終149は全段階合格時のみ、手動Save/POST追加不要。以下は以前の履歴。
[EP1の開始・自動回収手順](../experiments/2026-10-06_ep1-execution/launch_result.md)。

**EP1を実験コードへ接続・軽量8群合格（2026-10-06）**: 変更前a0edec6、前回固定の護衛距離順位規則を同一SHAで接続。元30 helper/Agent/L50/ZIP/旧imageを保持し、全NN入力/実引数/hidden/logitsのbytes側録・ゲート/独立距離順位/物理検査を実装。26 Notebookで読取り8→動作8→未使用seed160を固定、各診断の最初1対原票合格後だけ次へ・最大2系統・異常で新規停止/他系統回収・POST一度。194入力/24接続fixture/4保存A原票/スタブ6forward/176カード/対応SE等8群と旧Policyテスト合格。ローカル実ASRC/Ray/torch/pickleなし。開始前GETでdefence-ai124不存在/Input4 v2・11/98 v1 completeを確認、実開始・回収数は下記記録を参照。性能未測定/no_candidate_selected維持。以下は以前の履歴。
[EP1接続・段階実行・開始記録](../experiments/2026-10-06_ep1-execution/launch_result.md)。

**次の単一仮説EP1を設計・既存ログ診断完了（2026-10-06 10:45:46 JST）**: NNの元標的が全発射ゲートを満たすときだけ、同ゲート成立候補の自軍護衛への3D距離/raw RNorm/indexでtargetを選び直す案をe42ca9fで事前固定。通常Aが対照、TF1/TF2/TF2F fallback・入力/残弾/履歴の偽装は加えない。全80対/160試合・198,975 Actor判断を照合、通常Aの907発射可能判断中211が複数候補・111で規則上の射撃先差（H4 24、BenchMark87）。TF2F軌跡の差83も固定軌跡再計算だけで、新射撃/勝敗/性能は未測定。全547消費ファイルSHA/1,679判断CSV/194変更入力の独立距離順位・入力不変・敵名不使用・6条件の最小ID選出を検算合格。6確認点を4試合条件に集約し、読取り8戦→動作8戦→未使用20 seed26100610..29の通常A/EP1計160戦、主H4 seed赤青対応差/SE・正の2 SE/悪化フラグ/独立追試を固定。Agent接続/Notebook/監視器未実装・新規対戦/forward/学習/POST/性能0、実行中/待機0、現行Agent/L50/ZIP/no_candidate_selected/TF2F不採用と旧失敗を保持。次はEP1の実験専用接続と段階Kaggle診断。以下は以前の履歴。
[EP1の根拠・未確認事項・固定計画](../experiments/2026-10-06_escort-target-ranking/result.md)。

**TF2F残弾診断の残り8推論を回収・全12推論完了（2026-10-06 10:25:39 JST）**: defence-ai123 v1/kernel137252282 complete、全310原本/27,607,026 bytes・実4セル/旧image/CPU/Private/offline/Input4 v2・11/118/120/121 v1/環境/helper/Agent/L50/ZIP/SHAを照合。成功300秒/旧失敗243秒の証拠診断8回で全入力/実NN引数/行動/hidden/RNG/logits完全一致、同入力反復と追加mask/hidden監視も全bytes一致。ゲート合格後だけ同じIntel/AVX2 Notebookで残り8推論を成功、前回4と合計12/12（証拠診断8は別計数）。300秒の残弾1→2でturn9→4、243秒の4→5はlogits/hidden変化・行動同じ、519秒の5→5は全一致。旧AMD122とのhidden427値/logits25値の差は残り、CPU原因は未確定・許容誤差変更なし。新規対戦/学習/性能追加0、TF2F不採用/no_candidate_selected/Agent/L50/ZIP維持。2026-10-06 10:25:24 JSTに監視完了、全体10.40分、両PID終了・実行中/待機0。POSTは新slugへ一度のみ、旧122 error/failed/原本/lock保持。弾数診断の未完了8推論は解消、次は1判断効果の限界を踏まえた次の単一仮説設計（未実装・未開始）。以下は以前の履歴。
[全回収結果・診断の限界・次の作業](../experiments/2026-10-06_ammo-hidden-recovery/result.md)。

**TF2F残弾診断の全出力回収・一部再推論失敗（2026-10-06 08:51:42 JST）**: 118〜121 v1 complete/122 v1 error、全717原本/132,874,916 bytes・版/4セル/旧image/CPU/offline/Input/環境/helper/Agent/L50/ZIP/SHAを照合。捕捉6/6・保存6状態・対戦エラー0、再推論4/12成功・1失敗・7未実行。300秒例で残弾1→2だけによりturn9→4、Aと行動一致、元/反復の行動/hidden/RNG/logits厳密再現。ただし味方ミサイル観測差を保持し、戻した入力/logits/hiddenはAと異なるので全分岐/勝敗の原因は未確定。122は243秒A元再推論のhidden一致で停止、512値中427差/最大2.31713e-06、logits25差/最大1.19209e-07、NN健全・制限内。保存/成功側Intelと失敗側AMD（両AVX2）の差を観測、原因未確定・許容誤差変更なし。2026-10-05 23:34:58 JSTに49分7.6秒で新規停止、両PID終了・実行中/待機0。原票/失敗/lock保持、今回POST0・性能追加0・no_candidate_selected/Agent/L50/ZIP維持。次は失敗側録と同CPU反復による原因切り分け、残り8推論のみ再開（未着手）。以下は以前の履歴。
[全回収結果・失敗証拠・次の切り分け](../experiments/2026-10-06_tf2f-ammo-recovery/result.md)。

**TF2F残弾1値診断を実装・最初2試合を開始（2026-10-05 22:47:25 JST確認）**: 変更前8126bf9・実行版536fb4f、軽量/スタブ11群成功。固定3条件・通常A/TF2F捕捉6試合・別CPUプロセス各1forwardの12推論を5 Notebookへ固定。最初のdefence-ai118 v1/kernel137184324がrunning、保存4セル/実旧image/CPU/Private/offline/Input4 v2・11 v1・114 v1をGET照合、POST一度/lock。監視62703/caffeinate62704生存。捕捉0/6・推論0/12検証、実NN元再現未確認。最初捕捉2→元行動/hidden/RNG/logits厳密再現と反復4推論→残り4捕捉を最大2系統→8推論、全成功時の最終予定は122 v1。介入陽性を進行条件にしない。3秒/7.5GiB/1800秒・失敗で新規停止・別系統回収・追加性能0/自動採用なし/no_candidate_selected/Agent/L50/ZIP維持。Mac電源/通信・蓋を開けた状態で自動回収/検査を継続する。以下は以前の履歴。
[実装・開始証拠・自動回収手順](../experiments/2026-10-05_tf2f-ammo-diagnostic/launch_result.md)。

**TF2F全80対の事後診断完了（2026-10-05）**: 171標的変更・170履歴返却変更、上昇31/低下29/同点20。初変更次判断の70対/72機で射撃6値はAと一致、26対/27機で親残弾parent[17]−1だけの差、ミサイルmask28機/他機特徴3機の差も残る。直後操縦分岐1対、共通区間で味方操縦分岐69対。比較不能1機は両variantで204秒死亡サンプルを確認。既存同標的生存弾0、承認待ち9/同時7、これだけで追加禁止条件の根拠なし。実発射A783/TF2F814、護衛生存へ8/喪失へ7。全原票SHA・CSV・元統計・JS操作を検証、実ブラウザ描画未確認。次は残弾1値だけを変える3条件/6捕捉/12推論の診断仕様を固定（未実装・未開始）。追加対戦/学習/性能0、TF2F不採用/no_candidate_selected/Agent/L50/ZIP維持、実行中/待機0。以下は以前の履歴。
[事後診断・全80対・次の診断](../experiments/2026-10-05_tf2f-postmortem/result.md)。

**TF2F全172試合を回収完了・今回は不採用（2026-10-05 21:59:48 JST）**: 前回以降88比較を追加し、診断12/6対・保存9状態厳密一致＋本比較160/80対/20 seed、対戦エラー0。95..117全23 Notebook各v1 complete、全7,466成果物/1,135,805,427 bytesのSHA・実版/4セル/旧image/CPU/offline/指定Input版/環境/helper/Agent/L50/ZIPを照合。前回84原票は全SHA不変、新規88は独立原票再検査、全172結果をvalidator原本から再照合。対H4平均A 0.546115→TF2F 0.548061、対応差+0.001947/SE0.039953＝0.049 SE。BenchMark差+0.012930＝0.332 SE。独立Decimal計算と勝敗数照合成功、負の2 SE悪化フラグなし。主指標2 SE未満なので改善未確定・独立追試候補なし/no_candidate_selected。行動最大1.039442秒/RSS0.900642 GiB。2026-10-05 21:44:41 JSTに監視完了、全体9時間41分16.4秒、両PID終了・実行中/待機0。今回手動POST0、旧70/93のerror/原本/lockと現行Agent/L50/ZIP保持。以下は以前の履歴。
[全回収結果・採否・独立検算](../experiments/2026-10-05_tf2f-final-recovery/result.md)。

**TF2F完了分84試合を回収・独立再検査（2026-10-05 17:01:01 JST）**: 診断12/12・6対と保存9状態の元/介入行動・hidden・RNG完全一致、比較72/160・36対、対戦エラー0。95..105/107各v1 complete、全3,726成果物/556,844,107 bytesのSHA・実4セル・旧image・CPU/Private/offline/Input5版・環境・helper・Agent/L50/ZIPを照合。行動の保守的合計最大1.039442秒/RSS0.892162 GiB。106/109 v1はrunning、残り88比較（16実行中/72待機）を最大2系統で自動継続。監視51631/caffeinate51632稼働、今回手動POST0・旧70/93失敗/lock保持。全160未回収なのでnot_evaluable/正式no_candidate_selected、Agent/L50/ZIP維持。以下は以前の履歴。
[完了分の回収・原票検査・継続状況](../experiments/2026-10-05_tf2f-progress-recovery/result.md)。

**TF2F検査器を修正・hidden診断を回収、最初1対を再開（2026-10-05）**: traceなし実行時行で1,800ステップ/1,630推論の全原票検査合格。94 v1/kernel137116037 complete、89原本/23,362,272 bytesを独立照合。旧/70両状態で同入力反復・NN出力検査の有無は完全一致。旧状態の行動/hidden/RNG再現は成功、70の遷移はhidden不一致。旧との差最大2.491474e-5、今回AVX2との計算環境差の可能性はあるが原因未確定。93は失敗Output Input拒否によりerror、83原本/23,088,567 bytesとlock保持。70完走1件を再利用せず、完全一致ゲートを維持。修正/軽量12群54a7ed8保存後、95 v1/kernel137116903 running・実4セル/旧image/CPU/Private/offline/Input版照合。監視51631/caffeinate51632稼働、診断0/12・比較0/160、2実行中/170待機。最初1対→残り10→全12後の160を最大2系統で自動開始/回収/原票検査、異常で新規停止。正式no_candidate_selected/Agent/L50/ZIP維持。以下は以前の履歴。
[修正後の実行・自動回収](../experiments/2026-10-05_tf2-feedback-channel-retry/launch_result.md)。

**TF2F初回エラーを回収、完走基準側1件を独立検査（2026-10-05）**: defence-ai70 v1/kernel137110637はerror。全123原本/30,084,323 bytesと実版/4セル/旧image/CPU/offline/Input/環境/helper/Agent/L50/ZIPを照合。TF2S1件は実対戦エラー0で完走、全行動/観測/物理/RNG/結果が旧TF2アンカーと一致し、1,630 NN出力の検査合格。停止原因はcapture_verifyが独立検査で得たcheckedではなく入力rowのtraceを読むKeyError。入力traceなしで再現、独立原票検査からtraceを補完すると全検査成功。ただし保存hiddenの推論前/後ハッシュに旧状態との不一致もあり、原因未確認・ゲートを緩めない。診断対合格0/6・TF2F未実行・性能0/160/not_evaluable。監視10:58:49 JST停止、両PID終了・実行中0・残り171未開始。旧failed/error1/lock保持、今回POST0・正式no_candidate_selected維持。次は検査器修正とKaggleでhidden差の原因切分け、最初1対の原票確認後に段階再開。以下は以前の履歴。
[回収結果・次の修正](../experiments/2026-10-05_tf2f-recovery/result.md)。

**TF2Fの最初2診断を開始・段階監視中（2026-10-05）**: 実装/軽量12群0703c73保存後、defence-ai70 v1/kernel137110637へPOST一度、最新GET running・4セル/実旧image/CPU/Private/offline/TPU Off/Input版を照合。監視50062/caffeinate50063稼働。検証0/12・比較0/160、最初2実行中・残り170待機、実NN/完走/改善は未回収。最初1対の原票/保存9状態一致後に残り10、全12合格後に新規160比較を最大2系統で自動開始・回収・原票検査。異常で新規停止/別系統回収、手動Save/POST追加不要。現行Agent/L50/ZIP/正式no_candidate_selected維持。以下は準備段階を含む履歴。
[開始・自動継続・回収](../experiments/2026-10-05_tf2-feedback-channel/launch_result.md)。

**TF2F射撃履歴経路の単一変更を実装、開始準備（2026-10-05）**: 変更前51785b2、Agent/L50/ZIP/元30 helper/共有TF2/image/制限保持。元6値は射撃ゲート後・発射承認前の履歴と確認。TF2追加射撃後だけNNへ返す親観測6値を元NNのゲート後無射撃one-hotへ戻し、実Agent履歴/射撃/lastShotTimesは変更しない。全NNのmask/NaN/hidden、6値以外のbytes/物理状態/RNG不変を検査。軽量12群合格・実NN未確認。最初2→原票成功後の残り10→全12成功後の新規20 seed×赤青×2相手×A/TF2F計160比較を最大2系統で自動監視する23 Notebookを固定。主指標対H4のseed赤青平均対応差/SE、正の2 SEと負の悪化フラグなしでも独立追試待ち・自動採用なし。現行no_candidate_selected維持。以下は履歴。
[仮説・実装・段階監視](../experiments/2026-10-05_tf2-feedback-channel/README.md)。

**保存9状態の再推論修正・回収完了（2026-10-05 10:10:20 JST独立再検査）**: defence-ai68/69 v1 complete、最初1状態の回収原票検査後だけ残り8を開始、9/9元行動/LSTM遷移/RNG advanceと同入力再計算が完全一致。介入5状態のlogits/hiddenは全変化、3/5で操縦変更（pitch 7→5、turn 9→3/4→0）、取得target/shotInterval/shotThresholdは同じ。同入力の軌跡対照4状態は全一致。27推論でNaN/+inf/合法-inf/hidden異常0、禁止スロットの正規-infだけ許容・全bytes保存。全281原本/47531620 bytesと実版/4セル/旧image/CPU/offline/Input/環境/元helper/Agent/L50/ZIP/SHAを独立照合。監視09:51:07→10:08:33 JST、17分26.2秒、PID49148/caffeinate49149終了・実行中/待機0。旧67の失敗を保持、対戦/学習/性能追加0・TF2不採用/no_candidate_selected維持。1判断の入力効果の確認で、勝敗・改善は未確認。次は射撃履歴の経路だけを変える単一仮説の設計（次候補未実装）。以下は履歴。
[全結果と限界](../experiments/2026-10-05_tf2-feedback-replay-retry/result.md) / [次の作業](../experiments/2026-10-05_tf2-feedback-replay-retry/next_steps.md)。

**保存9状態の再推論検査器を修正、Kaggle開始準備完了（2026-10-05）**: 変更前d87517fへ保存、旧67の失敗原本/lockを保持。元12診断を原票から独立再検査し再対戦不要を確認。実行動空間と凍結モデルのマスクを対応づけ、禁止スロットだけ-infを許容しNaN/+inf/合法-inf/hidden異常は拒否。logits/hiddenは元bytesで保存、成分別検査を判定前に記録。軽量11群合格、実NN再現は未確認。新規68で最初1状態→回収独立検査後に69で残り8、異常で新規停止の監視を実装。元Agent/L50/ZIP/旧image/CPU/offline/Inputと9状態SHA保持、性能追加0/no_candidate_selected維持。実行・回収状態を次の記録で確認。
[修正内容・実行と回収](../experiments/2026-10-05_tf2-feedback-replay-retry/README.md)。

**TF2射撃入力診断12件を回収・独立再検査、再推論は検査器エラーで停止（2026-10-05）**: defence-ai64/65/66各v1 complete、12試合/6対・対戦エラー0、側録なし/ありの元行動/NN/物理/射撃/キュー/RNG/共有観測/結果と保存TF2全再現に合格。9状態447610 bytesをSHA照合。67 v1はerror、最初の元入力再推論でfinite(logits) and finite(hidden) assert失敗、成功0/9。実モデルが禁止標的を-infにするのに追加検査器が全有限を要求した不備を確認。NaN/+inf/hidden健全性と元行動/hidden/RNG再現は別計測がなく未判定。全676原本/135494053 bytes、版/4セル/旧image/CPU/Private/offline/Input/全SHA/環境/元helper/Agent/L50/ZIPを再検査。最大行動0.740550秒/RSS0.891716 GiB。00:20:20 JSTに監視1時間6分3.9秒で停止、PID44485/caffeinate44486終了・実行中/待機0。失敗原票/lock保持、今回POST0。次は診断を繰返さず、合法/禁止マスクと-inf保存形式を修正して9状態の再推論のみ再実行（未着手）。性能追加0/TF2不採用/no_candidate_selected維持。以下は以前の履歴。
[回収結果・全検査・原因](../experiments/2026-10-05_tf2-feedback-recovery/result.md) / [次の修正と再推論](../experiments/2026-10-05_tf2-feedback-recovery/next_steps.md)。

**TF2射撃入力の診断を開始、段階監視中（2026-10-04 23:16:11 JST確認）**: 実装・スタブ9群を8e07aa5へ保存後、最初2試合をdefence-ai64版1/kernel137046417へPOST一度で開始、running。保存4セルSHA/実旧image/CPU/Private/Internet Off/TPU Off/Input defence-ai4版2＋defence-ai11版1をGET照合。監視PID44485/caffeinate44486稼働。検証0/12・再推論0/9・新規性能0、実NN/完走は未回収。最初1対の原票/保存TF2再現検査後に残り10を65/66の2系統へ、全12検査後に67へ再推論を自動開始・回収する。異常で新規開始停止・別系統回収。Agent/L50/ZIP/正式no_candidate_selected/TF2不採用を維持。Mac電源/通信・蓋を開けた状態が必要。以下は開始前を含む履歴。
[開始証拠・自動継続・回収手順](../experiments/2026-10-04_tf2-feedback-diagnostic/launch_result.md)。

**TF2射撃履歴の診断を実装、開始準備完了（2026-10-04）**: 変更前dbaf901、元30 helper/共有TF2の4 helper/Agent/L50/ZIP/旧image/制限を保持。6条件×元TF2/行動を変えない推論前側録の12診断と、全12の独立回収検査後に9スナップショットをKaggle CPU別プロセスで再推論する4 Notebook/2系統監視器を実装。最初1対は単系統・原票成功後に残り10、失敗で新規停止/別系統回収。観測/hidden/RNGの保存・元行動再現・同入力対照・射撃6入力のみ差し替えを検査する。スタブ9群/Notebook構文/SHA検査合格、Kaggle実NN未確認。診断12/再推論9は未開始・新規性能標本0、正式no_candidate_selected/TF2不採用を維持。以下は以前の履歴。
[実装・段階監視と回収手順](../experiments/2026-10-04_tf2-feedback-diagnostic/README.md)。

**TF2の事後診断完了、次は前回射撃入力の影響の切り分け（2026-10-04）**: 回収済み本比較160試合/80組・192変更を消費原票SHA付きで解析、CSV/元統計/実発射1665件/受理指令1913件を独立照合。上昇39/低下23/同点18、変更0の8組は結果一致。192変更で同標的生存飛翔弾は受信/物理とも0。承認待ち6判断・他機同時指令16判断は残るが、初変更で同時指令の4組は悪化0、最大悪化1変更例にも重複はなく、単純な重複除外追加は根拠不足。変更72組のうち次の判断で比較可能な71組すべてに射撃入力差、共通区間の後続操縦差70組（次の判断から6組）。未観測1組を差なしへ補わず、終端死亡弾の不明標的1発も保持。これだけでは入力差/射撃時刻/戦況の因果を分離できない。
次は6条件×元TF2/同じ行動＋側録の12診断と、Kaggle別プロセスで同一観測/hidden/RNGの射撃6入力だけを変える1判断診断を設計固定。Agent/Notebook未実装・新規対戦0・実行中/待機0、L50/ZIP/no_candidate_selectedと0.975 SE不採用を維持。JS構文/埋込み/絞込み/選択検査合格、実ブラウザ描画は未確認。以下は以前の履歴。
[診断結果・全80組](../experiments/2026-10-04_tf2-postmortem/result.md) / [次の固定診断仕様](../experiments/2026-10-04_tf2-postmortem/next_plan.md)。

**TF2全184試合を回収完了、今回は不採用（2026-10-04 18:32:20 JST再検査完了）**: 前回以降32試合を追加し、診断24＋本比較160/80対/20 seed、対戦エラー0。新規25 Notebookの6074成果物/1,153,202,601 bytesと旧126原本を全SHA/実版/4セル/旧image/CPU/offline/Input/環境/元30 helper/Agent/L50/ZIPで照合し、全184原票と各対を独立に再検査。別算術の平均/対応差/SE・勝敗数も一致。通常A→TF2の対H4平均0.609136→0.634192、差+0.025056/SE0.025700＝0.975 SE。対BenchMark差+0.009075/SE0.023479＝0.386 SE。主指標が2 SE未満なので改善未確定、独立追試候補なし/no_candidate_selected。相手/陣営の負の2 SE悪化フラグなし。固定L50/ZIP/正式no_candidate_selectedを維持。行動合計最大0.892196秒/RSS0.898060 GiB。18:15:06 JSTに全回収検査終了、再開監視11時間14分42.6秒、実行中/未開始0・監視/idle sleep抑制終了。旧38のfailed/原票/lock保持、今回手動POST0。次はTF2の事後診断と別仮説の設計。以下は以前の履歴。
[全回収結果・最終性能・独立検算](../experiments/2026-10-04_tf2-recovery/final_recovery_result.md).

**TF2の完了分152試合を回収・独立再検査（2026-10-04 16:12:27 JST）**: 前回から150試合を新記録し、旧完走2診断を一度だけ結合。読取り12/12・動作12/12・本比較128/160（64対/16 seed）、今回対戦エラー0。新規21 Notebookの5038成果物/965,339,362 bytesと旧126原本を全SHA/実版/保存4セル/旧image/CPU/offline/Input/環境/元30 helper/Agent/固定L50/ZIPで照合。全152原票と診断/比較対を再検査合格、行動保守的合計最大0.892196秒/RSS0.898060 GiB。残り32比較、全160原票までnot_evaluable・正式no_candidate_selected/固定L50/ZIP維持。16:12:27 JSTにdefence-ai61版1/kernel137002533がrunning（8件）、job23・25・26の24件は監視器の原票再検査後に順次開始待ち。PID34307/caffeinate34308稼働、手動POST0、旧38のfailed/原票/lock保持。以下は以前の履歴。
[完了分の回収結果・原票検査・継続状況](../experiments/2026-10-04_tf2-recovery/recovery_20261004_1558.md)。

**TF2の検査器エラーを修正して2系統で再開（2026-10-04 07:02:40 JST確認）**: 修正・軽量10群保存3566f8b。旧defence-ai38のerror/failed/error1/原票/lockは保持、完走済み2診断だけ全再現を検査して再利用。新規defence-ai39版1/kernel136955815に6診断、defence-ai40版1/kernel136955837に4診断をPOST各一度開始。両running、保存4セルSHA/実旧image/CPU/Private/Internet Off/TPU Off/Input2点をGET照合。監視PID34307/caffeinate34308稼働。検証2/184・新規10診断実行中・後続172待機・性能0/160/not_evaluable。全読取り12→全動作12→160比較を最大2系統で自動回収・原票検査、異常で新規停止。固定L50/ZIP/正式no_candidate_selected維持。Mac電源/通信・蓋を開けた状態を継続。以下は以前の履歴。
[実行先・修正後開始証拠・自動監視](../experiments/2026-10-04_tf2-recovery/launch_result.md).

**TF2のエラー回収・ID検査を修正、再開準備完了（2026-10-04）**: defence-ai38版1はAPI error。126原本/35,582,660 bytesを回収照合し、2試合の実対戦完走を確認。停止原因はプロセス固有座標UUIDを直接比較した追加検査器の不備。旧failed/error1/原票/POST lockは保持し、変更前3b31090へ保存。IDの連番label・参照共有関係を比較する修正で両実プロセス/保存TF1の全物理・NN・RNG・行動・結果一致を再検証。軽量10群合格、元30 helper/Agent/L50/ZIP/制限は保持。完走2診断だけ再利用し、性能標本0。残り182新規試合（読取り10→動作12→比較160）をCPU最大2系統の段階監視で再開する。現在2/184検証・性能0/160/not_evaluable。以下は以前の履歴。
[原因・修正・再開と監視手順](../experiments/2026-10-04_tf2-recovery/README.md)。

**TF2の無人監視を開始（2026-10-04 06:19:31 JST確認）**: 実装・軽量検査保存2a6a4b9。最初の共有観測診断2試合を新規defence-ai38版1/kernel136953050にPOST一度開始、running・保存4セルSHA/旧image/CPU/Private/Internet Off/Input defence-ai4版2＋defence-ai11版1をGET再照合。監視PID33502/caffeinate33503稼働。最初1対の原票検査後に残り読取り診断→全12成功後にA/TF2動作診断→全24診断成功後に160比較、計184件をCPU最大2系統で自動開始・回収・原票検査・集計する。異常で全新規開始停止、実行中別系統は保持して回収。完走検証0/184・性能0/160/not_evaluable、固定L50/ZIP/正式no_candidate_selected維持。Mac/通信・蓋を開けた状態の継続が必要、通常idle sleepだけ監視中に抑制。以下は開始前を含む履歴。
[開始・自動実行・回収手順](../experiments/2026-10-04_tf2-unattended/launch_result.md)。

**TF2の無人一貫実行を準備、開始前（2026-10-04）**: ユーザーの長時間不在・前回同様の並行監視指示に対応。変更前830bc74、元30 helper/Agent/固定L50/ZIP/旧image/Input/3秒/7.5GiBを保持し、別helperと26 Notebookを作成。共有弾の読取り12診断→A/TF2の動作12診断→新20 seedの160比較、計184件を監視器で段階通過後にCPU2系統で順次開始・回収・原票検査する。最初の診断1対は単系統、異常で全新規開始停止・別系統の実行は保持。後段TF2は事前保存した待機コードで、全受信診断合格後のみ有効化。実対戦0/性能not_evaluable、自動採用なし。軽量検査8群成功、Input版と新規defence-ai38不存在をGET照合。以下は以前の履歴。
[一貫実行・制約・監視手順](../experiments/2026-10-04_tf2-unattended/README.md)。

**TF1の事後診断完了、次は共有観測の読取り診断（2026-10-04）**: 全160試合/80組を解析、読み込んだ541原本SHA/実発射数/変更210判断/初変更時刻/元集計と照合。上昇31/低下24/同点25、変更なし9組は結果も一致。H4の勝ち→負け4組では敵護衛向け発射が2〜4→0となるが、改善例もあり一律に切替を禁止しない。210変更中57判断に同標的の味方弾、他Actor観測の合算では51判断。受信Actorの共有UUIDは未測定で、真値を方策入力に使わない。
次案TF2はTF1の自機弾除外を共有味方弾へ拡張する単一条件。まず6条件×元TF1/同じ行動＋側録＝12診断を設計固定し、共有UUID/元物理・NN・RNG/結果の一致を確認してから変更実装へ進む。候補Agent/Notebook未実装・新規対戦0・新規学習0、固定L50/ZIP/正式no_candidate_selected維持。事後小集団を採用根拠にせず、元TF1の1.18 SE不採用を維持。対話画面生成・JS構文/データ検査成功、headless Chromeタイムアウトで実描画/操作確認は未完了。以下は以前の履歴。
[診断結果・全80組](../experiments/2026-10-04_tf1-postmortem/result.md) / [次の固定仕様](../experiments/2026-10-04_tf1-postmortem/next_plan.md)。

**TF1全160試合を回収・原票検査完了、今回は採用しない（2026-10-04 05:18:21 JST）**: 前回以降84完走/42対を追加記録、旧12件を一度だけ結合して全160件/80対・対戦エラー0。全19回の実版/旧image/4セル/CPU/offline/Inputと全SHA/環境/元helper30/Agent/固定L50/ZIPを照合。全原票/各対を独立に再検査し、元20 seed集計と別算術の対応差/SEも一致。
通常A→TF1の対H4平均0.518728→0.575489、対応差＋0.056761/SE0.048223＝1.18 SE。対BenchMark差＋0.003929/SE0.029343＝0.13 SE。主指標が正の2 SE未満なので改善は未確定、独立追試候補なし/no_candidate_selected。相手/陣営の負の2 SE悪化フラグなし。固定L50/ZIP/正式no_candidate_selected維持。
再開148試合の行動保守的合計最大0.742905秒/RSS最大0.901958 GiB/外側最大661.584138秒。元失敗・診断は加算せず履歴保持。2026-10-04 03:19:00 JSTに全回収検査を終了、再開から8時間32分51.9秒。実行中/未開始0、監視器とidle sleep抑制は終了、今回手動POST0。次は安定しない条件の分析と別仮説の設計。最終提出ZIPの残検査は別途必要。以下は以前の履歴。
[全回収結果・性能・検査](../experiments/2026-10-03_tf1-image-pinned-parallel/final_recovery_result.md)。

**完了済み第1〜8回を回収・再検査、累計76/160（2026-10-03 22:59:44 JST）**: 依頼時点の完了分に対象を固定し、実行中第9・10回の終了は待たない。前回以降の第3〜8回は48完走/24対/対戦エラー0、1476成果物/313,548,440 bytesの全SHA・実版・旧image・4セル・CPU/offline/Input・指定環境・元helper30/Agent/固定L50/ZIPを照合。行動保守的合計最大0.742905秒/RSS最大0.901958 GiB。第1〜8回64試合/32対と旧339原本・12試合/6対を元検査器で独立に再検査し、一度だけ結合。全160原票までnot_evaluable、固定L50/ZIP/正式no_candidate_selected維持。
API照会2026-10-03 22:56:04 JST時点、第9回defence-ai27版1/kernel136912920・第10回defence-ai28版1/kernel136910491がrunning。残り84件＝16実行中＋68未開始。手動POST0、既存監視PID24467を継続。生の状態ファイルはGitへ追加せず固定snapshotを保存。次はその時点の完了jobの回収・原票検査。以下は以前の履歴。
[完了分の回収結果・検査](../experiments/2026-10-03_tf1-image-pinned-parallel/recovery_through_08.md)。

**TF1第1・2回を回収・再検査、16完走/エラー0（2026-10-03 20:12 JST）**: defence-ai18版2とdefence-ai20版1の各240出力＋API6原本、計492成果物/113,243,225 bytesを全SHA・実版・旧image・4セル・CPU/offline/Input・環境・元helper30・固定L50/Agent/ZIPで照合。16試合・8対の全記録/初変更前一致を元検査器で再検査成功。行動保守的合計最大0.662051秒、最大RSS0.888077 GiB。各Notebook44分31.3秒/45分52.3秒、今回対戦エラー0。
旧339原本・12完走/6対も再検査し一度だけ結合、本評価28/160・not_evaluable。残り132件のうち16実行中/116未開始。診断・旧中断試行・旧構築エラーを加算せず、固定L50/ZIP/正式no_candidate_selectedを維持。性能判定は全160原票後、採用には独立追試が必要。
監視器PID24467が第3回defence-ai21版1/kernel136897145を19:39:05、第4回defence-ai22版1/kernel136897246を19:40:07 JST開始。20:11:24 JSTに両方runningと実版/旧image/4セル/設定/Inputを再確認。自動回収・検査後の次回開始を継続、今回の手動POST0。Mac/通信の稼働が必要。次は各回の原票検査・全160件までの進捗確認。以下は回収前を含む履歴。
[回収結果・検査・次の状態](../experiments/2026-10-03_tf1-image-pinned-parallel/recovery_through_02.md)。

**エラー修正済み、TF1本評価をCPU2系統で再実行・並行開始（2026-10-03）**: 18版1は新Kaggle imageのPython3.10不在で対戦開始前に停止。全73原本を検査しfailed/lockを保存。正常完走した旧imageへAPI指定を固定し、19版1の環境復元確認はcomplete。73出力＋API6原本、指定ライブラリ/固定L50/元helper30/全SHA/旧image/CPU/Private/Internet Off/Input2点の検査成功、対戦0・性能加算0（確認保存b2d915b）。
第1回8件をdefence-ai18版2/kernel136850673（18:46:08 JST）、第2回8件をdefence-ai20版1/kernel136892103（18:46:44 JST）に各POST1回で開始。18:52:46 JST両方running、実旧image/4セル/設定/Inputを再照合。元コード/148カード/対内順序/重み/統計を保持、外側1800秒/全体6h/行動3秒/RSS7.5GiB維持。148は再試行8を含み、現在16実行中/132未開始。本評価は旧12件のみ検証済み・not_evaluable、固定L50/ZIP/正式no_candidate_selected維持。
監視実装67341c9、PID24467がバックグラウンドで2系統を監視。以後17回を、系統内の過去原票再検査後に順次開始する。どこかの失敗で全新規開始停止、実行中の別系統は保持して回収。通常idle sleepは監視中だけ抑制。Mac/通信の稼働が必要。動く状態/原票/検査報告は実験ディレクトリへ保存し、Gitを自動変更しない。手動再保存/追加POST不要。目安7〜10hは旧時間からの未実測予測。
次は監視状態と各jobの回収報告を確認し、全160原票の集計まで進める。監視中の--watch二重起動は排他lockで拒否。従来の単一kernel/全過去回収待ちCLIへ戻さない。
[実行先1](https://www.kaggle.com/code/masahirotatsuta/defence-ai18) / [実行先2](https://www.kaggle.com/code/masahirotatsuta/defence-ai20) / [修正・開始・自動回収手順](../experiments/2026-10-03_tf1-image-pinned-parallel/launch_result.md)。以下は回収前を含む履歴。

**defence-ai18版1をエラー回収・イメージ修正中（2026-10-03）**: 69出力＋API4原本/22,981,071 bytesを回収検査成功。新規Kaggleイメージに/usr/bin/python3.10がなく、環境復元で停止。追加対戦0・対戦エラー0・構築エラー1、本評価12完走/残り148・not_evaluable。
元failed/原票/lockを840f810へ保存。環境一致検査を緩めず、APIで完走済み旧dockerImageへ固定。defence-ai19版1/kernel136890775に0対戦の環境復元確認を18:33:56 JST開始し、実image/CPU/Private/Internet Off/Input2点を照合済み。実復元の回収確認後に本評価を再試行する。
ユーザーの並行指示で、同時2件の独立CPU系統へ計画改訂。元19回のコード/148カード/重み/対/統計を維持し、系統内の原票再検査を次回条件にする。148には第1回8件の再試行を含み、その先は140件。並行本評価はまだ未開始。固定L50/ZIP/正式no_candidate_selected維持。
[原因・修正・並行計画・監視手順](../experiments/2026-10-03_tf1-image-pinned-parallel/README.md)。以下は回収前を含む履歴。

**TF1再開の第1回8試合を開始（2026-10-03 11:15 JST）**: 実装・軽量検査保存9fd52c4。新規defence-ai18保存版1/kernel136850673をPOST1回で開始し、11:16:22 JST時点running。実保存4セルSHA/CPU/Private/Internet Off/Input defence-ai4保存版2＋defence-ai11保存版1を照合済み。起動Output0/ログ0、追加完走・性能は未回収。
元index12〜19、seed26100211赤青BenchMark＋26100212赤青H4、各A/TF1、元順序の8件。目安1〜2h（未実測）/全体6h、外側1800秒、行動3秒/RSS7.5GiB維持。本評価の検証済みは旧12件・not_evaluable、残り148のうち8実行中/140未開始。固定L50/ZIP/正式no_candidate_selected維持。
次は同保存版1の成功/失敗原票をfetch_kernel経由で回収し、実版/全SHA/8試合・4対と旧12件を再検査する。成功なら累計20/160を記録して第2回を開始。前回までの未回収/失敗で次回を許可しない。追加Import/Save & Run All/POST再送は不要、旧failed/原票/lock保持。
[実行先](https://www.kaggle.com/code/masahirotatsuta/defence-ai18) / [開始記録・次の回収](../experiments/2026-10-03_tf1-resumption/launch_result.md)。以下は開始前を含む履歴。

**TF1比較の再開実装・軽量検査完了（2026-10-03）**: 変更前保存d0c945b。固定実行計画b184a65f…を維持し、旧12完走/6対を元339原本・match/pair検査器で再検査して一度だけ取り込む検査器を実装。残り148件の自己完結Notebook19回（18×8＋最後4）と出所付き回収/集計器を用意した。実行plan 01e2219266eb57fa22c5e73855c17e840025161451a99114147b4ea21293ed76。
元30 helper/Agent/固定L50/全記録/160カード/20 seed/順序/統計を維持。代用148プロセス・最後4件・異常停止/改ざん/二重取り込み/20 seed SE/元集計との完全一致/前回未回収拒否/POST応答不明後の再送拒否に合格。ローカルASRC/Ray/torchなし。実対戦の追加完走は未確認で本評価12件・not_evaluable、固定L50/ZIP/正式no_candidate_selected維持。
次は実装を保存し、Input版/CPU/Private/Internet Off・新規defence-ai18の空きをAPI照合して第1回8件を開始する。外側1800秒/全体6h、行動3秒/RSS7.5GiB維持。旧15/16/17のfailed/原票/lockを保持し、診断18件・旧未完走1試行を合算しない。
[実装・検査・Notebook・開始回収手順](../experiments/2026-10-03_tf1-resumption/README.md)。以下は実装前を含む履歴。

**残り148試合の再開計画を固定（2026-10-03）**: 診断回収合格をa6dbe83へ保存後、元339原本のSHA/サイズと先頭12カード/6対のキー・ファイルSHAを再照合。元160カード/20 seed/対/順序/統計を維持し、残りindex12〜159を一度ずつ実行する。新plan b184a65f14c1549b62cce6196fd979942a100fc14d1792114036c9544a5e0b6a。
外側1800秒、1回8カード/Notebook6時間、18回×8＋最後4の計19回。行動3秒/RSS7.5GiB/元30 helper/固定L50/全記録を維持。旧12件はローカル回収・最終集計で1回だけ取り込み、Kaggle Inputは元2点。診断2件・旧中断試行1件を性能へ加算しない。
計画とデータ/順序の検査は保存済み。再開Notebook/取り込み・回収集計器は未実装、追加実対戦0。次は実装・軽量検査・開始前保存/API照合後に最初の8試合を開始する。本評価12完走/残り148・not_evaluable/固定L50/ZIP/正式no_candidate_selected維持。
[固定計画・根拠・実装前の残作業](../experiments/2026-10-03_tf1-resumption-plan/README.md)。以下は診断回収までを含む履歴。

**時間診断2試合の回収・全一致検査完了（2026-10-03）**: defence-ai17保存版1はAPI complete。94出力＋API4原本/31,742,835 bytesを回収し、実版/4セル/設定/Input2点/固定計画/コード・重み・原票SHAを再検査成功。今回1完走・エラー0、simulation1800秒/1800stepでDraw。行動最大0.388204秒/RSS0.884789 GiB。
事前固定した全4ストリームのSHA/初期RNG/設定/結果と旧中断prefixが一致。計測あり原票との直接比較も全1801物理フレーム/NN/観測/RNG/結果が全試合一致。fallback時間値2項目だけを除外。旧16保存版1の照合失敗・failedは保持。診断は2試合の検査完了、性能標本0。
対戦本体は今回563.845秒（9分23.8秒）、計測あり538.445秒。別ホスト1対なので25.400秒差を計測器負荷と断定しない。今回ノート全体829.543秒（13分49.5秒）、外側プロセス574.442秒。旧600秒には余裕が小さく、残り148は外側1800秒を一律に使う方針。行動3秒/RSS7.5GiBを維持し、記録/Agent/NN/重み/ミッションを変えない。
本評価12完走/残り148・not_evaluable、固定L50/ZIP/正式no_candidate_selected維持。次は12件を重複加算しない再開計画とNotebook/取り込み検査器を準備（未実装・未開始）。診断2試合の再実行・追加POSTなし。
[回収結果・全再現・時間差・次の再開条件](../experiments/2026-10-03_tf1-baseline-diagnostic/recovery_result.md)。以下は回収前を含む履歴。

**不足baseline 1試合を開始（2026-10-03 01:48 JST）**: 照合の時間除外をadapter_seconds/measurement_secondsの2項目へ修正した追加helperを作成。元30 helper/固定L50/Agent/NN/ミッション/ゲート/全原票記録を保持。計測あり原票100成果物のSHA・完走検査を再確認して全4ストリーム/初期RNG/設定/結果の比較ハッシュを固定した。変更前f94ab0b、実装・検証保存ec454f6。
新規defence-ai17保存版1/kernel136806144をPOST1回で開始。01:49:11 JST時点running、保存実4セルSHA/CPU/Private/Internet Off/Input defence-ai4保存版2＋defence-ai11保存版1を照合済み。起動Output0/ログ0、今回の実完走数・全再現一致は未回収。seed26100211/Red/BenchMark/通常A、元fallback_validate.pyで追加区間計測なしの1試合だけ。目安15〜30分（未実測）、外側30分/全体3h、行動3秒/RSS7.5GiB維持。
時間2値変更を含む実原票の全ストリーム検査、改ざん/欠損/追加/NaN拒否、4セル/代用1プロセス/異常停止、回収fixtureの直接全試合比較・failed/原票SHA拒否、API二重送信拒否に成功。ローカルASRC/Ray/torchなし。実Kaggle完走は未確認。
次は同保存版1の成功/失敗原票をfetch_kernel.pyで回収・版/セル/全SHAと計測あり原票の直接全比較を検査し、残り148の再開計画を固定する。新旧ホストでの1対時間差を純粋な計測器負荷とは断定しない。計測あり1試合の再実行不要、旧16保存版1のfailed/原票/lock保持。診断性能標本0、本評価12完走/残り148・not_evaluable、固定L50/ZIP/正式no_candidate_selected維持。追加Import/Save & Run All/POST再送不要。
[実行先](https://www.kaggle.com/code/masahirotatsuta/defence-ai17) / [固定計画と検査](../experiments/2026-10-03_tf1-baseline-diagnostic/result.md) / [開始記録](../experiments/2026-10-03_tf1-baseline-diagnostic/launch_result.md)。以下は開始前を含む履歴。

**時間診断を回収：1試合完走、時間値の照合不備で停止（2026-10-03）**: defence-ai16保存版1はAPI error。96出力＋API4原本/30,171,962 bytesを回収し、実版/4セル/設定/Input2点/固定計画/全コード・重み・原票SHAを検査。計測あり通常Aは1800秒/1800stepまで完走、対戦エラー0、行動最大0.372260秒/RSS0.882172 GiB。ノート全体12分44.5秒、計測器全体9分7.1秒。
checking_diagnostic段階で、実時間measurement_secondsを比較対象へ残したこちらの検査器不備により停止。計測なし2試合目は未実行。元コード・原票・failedを保持し、独立した回収検査でadapter_seconds/measurement_secondsの2値だけを除外すると、旧中断原票4本の保存済み全prefix/初期RNGが完全一致。成功専用検査器はfailedを拒否。
exclusive内訳はtrace約222秒（40.56%）、env.step約194秒、Policy約62秒、adapter等約55秒。旧600秒停止の原因は未確定。次は時間値照合を修正した固定計画で不足baseline 1試合を準備し、今回完走原票を取り込んで全再現/時間差を確認する（未準備・未開始）。計測あり1試合の再実行不要。
診断は性能標本0、本評価12完走/残り148・not_evaluable。再開条件未達、固定L50/ZIP/正式no_candidate_selected維持。追加POSTなし、旧lock/失敗記録保持。
[回収・停止理由・時間内訳・未確認事項](../experiments/2026-10-02_tf1-time-diagnostic/recovery_result.md)。以下は回収前を含む履歴。

**全試合時間診断2試合を開始（2026-10-02 23:37 JST）**: 変更前保存f73f947、実装/検証保存51f977f。停止したseed26100211/Red/BenchMark/通常Aを、区間計測あり→元コードの順に全記録付きで実行する。元helper30件・固定L50/NN/ミッション/射撃条件を維持。追加3件は区間計測と検査。外側上限のみ診断用1800秒、行動3秒/RSS7.5GiB/全体3時間。
新規defence-ai16保存版1/kernel136793470をPOST1回で開始、23:37:45 JST時点running。保存実4セルSHA/CPU/Private/Internet Off/Input defence-ai4保存版2＋defence-ai11保存版1を照合済み。起動Output0/ログ0、完走数・時間内訳・旧中断prefix/2試合全再現の一致は未回収。目安30〜60分（未実測）。
診断2試合は性能標本0。元160戦は12完走/残り148、性能not_evaluable、固定L50/ZIP/正式no_candidate_selected維持。12件を重複加算しない条件付き再開設計を記録したが、再開Notebookは未実装・未開始。次は同保存版1の成功/失敗原票を回収・全検査し、全試合上限と残り148の再開計画を固定する。
追加Import/Save & Run All/POST再送不要。旧defence-ai15保存版1の失敗判定・原票・lockを保持する。
[実行先](https://www.kaggle.com/code/masahirotatsuta/defence-ai16) / [診断・検証](../experiments/2026-10-02_tf1-time-diagnostic/result.md) / [開始記録](../experiments/2026-10-02_tf1-time-diagnostic/launch_result.md)。以下は診断準備前を含む履歴。

**TF1比較第1回の回収：12完走、13試合目で全試合時間上限停止（2026-10-02）**: defence-ai15保存版1はAPI error。335出力＋API4原本を回収、保存版/実4セル/CPU/Private/Internet Off/Input2点/固定計画/全SHAと12試合・6対を再検査成功。全体1時間7分41.7秒。
13試合目seed26100211/Red/BenchMark/通常Aが外側の試合全体600秒上限で停止。時刻1525秒まで物理進行、gzip4本の終了フッター・最終結果/metrics/manifest欠損。行動3秒制限とは別で、失敗試合の全時間/RSSは未検証。完走12戦の最大行動0.707257秒/RSS0.880627 GiB。
第1回残り28（失敗1＋未着手27）、全160の残り148。性能not_evaluable/part_integrity=incomplete_failed、次回開始条件未達。第2〜4回未開始、固定L50/ZIP/正式no_candidate_selected維持。
次は同カードの全試合時間・記録負荷の診断と、12完走を重複加算しない再開設計（Notebook未作成・未開始）。試合全体上限と行動3秒/RSS7.5GiBを区別する。原票は保持し、POST再送/単純な再実行不要。
[回収・停止地点・検査・再開候補](../experiments/2026-10-02_tf1-fresh/part1_recovery_result.md)。以下は回収前を含む履歴。

**TF1比較160試合を準備、第1回40試合を開始（2026-10-02）**: 変更前保存d7b724f、実装・検証保存ff0aed4。診断済みhelper30件は全SHA一致。4セル×4回/代用160プロセス・両実行順・異常停止/原票改ざん・20 seed単位SE/悪化/SE=0・API二重開始防止/同kernel版更新の検査成功。
17:25:32 JST、新規defence-ai15保存版1をAPIで1回開始、17:25:36時点running。実保存4セル/CPU/Private/Internet Off/Input defence-ai4保存版2＋defence-ai11保存版1を照合済み。
第1回seed26100210〜14、40試合、目安2〜4時間/全体6時間上限。追加Import/Save & Run All/POST再送不要。完走数/性能は未回収、第2〜4回未開始。終了後に同保存版1の成功/失敗原票を回収・全検査してから第2回へ進む。
未使用20 seed/160試合の全回収前はnot_evaluable。旧結果/診断16試合を合算せず、固定L50/ZIP/正式no_candidate_selectedを維持。独立追試が採用前に必要。
[実行先](https://www.kaggle.com/code/masahirotatsuta/defence-ai15) / [比較計画・検証](../experiments/2026-10-02_tf1-fresh/result.md) / [開始記録](../experiments/2026-10-02_tf1-fresh/launch_result.md)。以下は開始前を含む履歴。

**TF1診断16試合の回収・検査完了（2026-10-02）**: defence-ai14保存版1、実4セル/CPU/Private/Internet Off/Input2点をAPI照合。408出力＋API原本4件を回収、全SHA・固定計画・全16試合/8対を再検査成功。エラー0、39分51.7秒。
自機観測ミサイルtarget照合成功、通常Aの選択4条件の機会は2/0/1/30（計33）。TF1は7/8試合で計15判断のtargetのみ変更、同じゲートを通るFire指令を確認。全8対の初変更前一致、C02変更0は全試合一致。最大行動合計0.328077秒/最大RSS0.892315 GiB。
新seed対H4で赤loss→win、青win→loss。診断は性能標本追加0、固定L50/提出ZIP/正式no_candidate_selected維持。次は設計済み未使用20 seed/160試合比較Notebookの準備（未作成・未開始）。今回16試合の再実行不要。
[回収・検査・対別診断](../experiments/2026-10-02_target-fallback-implementation/recovery_result.md)。以下は回収前を含む履歴。

**TF1の16試合CPU診断を開始済み（2026-10-02）**: 実装保存コミットcc0e075から続行。現在会話のFull access（danger-full-access/承認never）を環境指示で確認し、15分以内のAPI事前照会を更新した。
2026-10-02 15:35:40 JST、新規defence-ai14保存版1をPOST1回で開始。保存実4セルSHA・CPU/Private/Internet Off・Input defence-ai4保存版2/defence-ai11保存版1を読戻し照合済み。15:36:09 JST時点running、API failureMessageは空。完走数/実観測の照合結果は未回収。
通常A/TF1の計16試合、目安1〜2時間（未実測）/全体3時間上限。**追加Import・Save & Run All・POST再送は不要**。post_once.lockを保持し、既存保存版1を回収する。
診断は性能標本へ追加せず、固定L50/提出ZIP/正式no_candidate_selected維持。160試合は診断回収・全検査合格後に準備する。
[実行先](https://www.kaggle.com/code/masahirotatsuta/defence-ai14) / [開始記録](../experiments/2026-10-02_target-fallback-implementation/launch_result.md)。以下は開始前を含む履歴。

**TF1実装・16試合診断準備完了（2026-10-02）**: 書込み承認により変更前コミット0583f52を作成、前回の事前保存での停止を解消。実験専用の標的再選択TF1とNN/effective行動分離の検査器、[CPU診断Notebook](../kaggle_nb/notebooks/cpu_target_fallback_diagnostic.ipynb)を実装した。
実deployスタブ18不変更/2変更・4原票anchor・4セル/代用16プロセス・回収/改ざん/3秒合計・API二重開始拒否の軽量検査成功。自機観測target照合はfixtureであり実Kaggle未確認。
APIは承認付き通信で入力defence-ai4保存版2/defence-ai11保存版1・完了と、新規defence-ai14が自分の全一覧にないことを確認。要求準備済みだが **POST未送信・TF1実対戦0**。
ユーザーが全承認モードを指定。現在会話の権限をこちらで切替えるツールはなく、入力欄下→Full access（未表示ならSettings/General/Permissionsで有効化）を案内。設定ファイル変更0、切替済みとは扱わない。
次はAPI開始前照会を更新→16試合を1回開始→原票回収/診断検査。旧9試合の再実行不要、160試合は診断合格後に準備。固定L50/提出ZIP/正式no_candidate_selected維持。
[実装・検証・開始手順・未確認事項](../experiments/2026-10-02_target-fallback-implementation/result.md)。以下は実装前を含む履歴。

**TF1実装の前提保存で停止（2026-10-02）**: 続行指示を受け、変更前コミットのため `git add` を実行したが、`.git/index.lock: Operation not permitted`（終了コード128）で失敗。現在の環境ではGit管理領域が読み取り専用で、承認による解除も利用不可。
`docs/RULES.md` 第1項の「変更に着手する前に、その時点の状態を必ずコミットしておく」に従い、**TF1ロジック・比較Notebookは未実装、新規対戦0**。ステージ済み差分なし、HEAD8a410aeのまま。解析・設計済みの状態をコミット済みと扱わない。
Gitに書き込める環境で既存変更を確認・変更前コミット→TF1実装と軽量検査→Kaggle疎通/16試合の診断、の順で再開する。160試合の性能比較は診断合格後。
[失敗記録・再開条件](../experiments/2026-10-02_target-fallback-implementation/result.md)。前回の9試合は回収・検査済みで再実行不要。以下は設計時の記録。

**39判断の追加解析・TF1設計（2026-10-02）**: 原票255 SHAを再確認して残弾/追跡/承認待ち/飛翔弾を照合。39判断は26連続区間、22判断で元標的は敵E。最小RNorm別標的へ自機弾が既に飛ぶ判断8、元試合の待ち時間後サンプルで失探4。
C01 F2の417/456/489秒Fireは待ちキュー→空/失探→追加発射なし。3秒サンプルで内部原因は未確定。標的選択だけで全無発射を説明しない。
TF1は距離阻害の正の標的選択に限定し、同条件を通る他標的から自機同標的弾のある対象を除外。真値の事後見積もり33判断（2/0/1/30）、自機ミサイル観測targetとの一致は次段階で検査する。
[確認画面](../experiments/2026-10-02_target-fallback-review/review.html) / [結果・検証](../experiments/2026-10-02_target-fallback-review/result.md) / [候補設計](../experiments/2026-10-02_target-fallback-review/CANDIDATE_DESIGN.md)。
16試合の実装診断→未使用20 seed/160試合の比較を設計。**候補/Notebook未実装・新規対戦0、変更前コミットと軽量試験が先行**。現HEAD8a410aeで未コミット作業を保存済みとは扱わない。
解析/CSV/仕様/JS構文検査成功、Chrome起動確認が取れず実画面検証は未完了。正式候補採用なし、固定L50/ZIP維持。以下は前段までの履歴。

**defence-ai13のOutput ZIP回収・検査（2026-10-02）**: Downloads results.zipを受領、36.38MB/255ファイル、CRC/SHA/コピー一致、固定manifestと元ログ/全9試合/通常-計測/再現一致検査成功。9完走・エラー0、37分10.5秒。
別観測標的が同条件の全射撃ゲートを通る判断39件（C01/C02/C03/C04=4/0/2/33、標的49行）。追加39発/性能改善/独立39試合とは扱わず、次は区間と弾配分のレビュー。
保存版番号/実保存Notebook/Private/Internet設定はZIPに含まれずAPI未検証。固定L50/提出ZIP維持、性能追加0。
元ZIPの削除をコピー検証後に試したがDownloads書込み制限で拒否。**元results.zipは残存、削除未完了**。
[回収先・集計・検査・削除結果](../experiments/2026-10-02_shadow-gates/RECOVERED_RESULT.md)。今回の9試合は再実行不要。以下は回収前の履歴。

**Internet ON後の回収再試行（2026-10-02 12:33 JST）**: ユーザーがKaggle側InternetをONにしたと報告、defence-ai13のAPI回収を再試行したが、こちらの作業環境でDNSエラー（Errno 8）。
回収0件、保存版/状態/結果/保存版Internet設定は未確認。回収先はdefence-ai13のまま、再実行なし。
[再試行原本・代替回収](../experiments/2026-10-02_shadow-gates/RECOVERY_RESULT.md)。API通信可能な環境、またはDownloadsに保存されたOutput ZIPから回収・検査する。以下は過去の確認。

**回収先指定（2026-10-02 12:30 JST）**: ユーザー指定の `masahirotatsuta/defence-ai13` が今回の回収先。新規作成/重複実行をせず既存出力を回収する。
指定先API pullもDNSエラー（Errno 8）、Web編集URLも取得不可。版/現在の状態/結果は未確認、回収0件。defence-ai13を未実行とは断定しない。
[指定先・照会原本・再開条件](../experiments/2026-10-02_shadow-gates/RECOVERY_RESULT.md)。回収先の再質問は不要。以下は指定前の履歴。

**計測回収の再照会（2026-10-02 12:27 JST）**: 計測候補NotebookをAPIで照会したがDNSエラー（Errno 8）、ダウンロード0件・POST未送信。
前回も実行開始しておらず、こちらから9試合を開始した記録なし。リモートの存在/実行状態/出力は未確認、旧結果を今回の計測へ代用しない。
[照会原本・回収状況・次の対応](../experiments/2026-10-02_shadow-gates/RECOVERY_RESULT.md)。別名で実行済みなら対象名/URLの特定が必要。以下は前回までの履歴。

**API実行依頼後の接続確認（2026-10-02 11:38 JST）**: 新規計測Notebookの作成/設定/実行をAPIで行う指示を受領、再承認不要。
Kaggleの読み取りAPIがDNSエラー（Errno 8）。POST未送信、新規Notebook未作成、9試合未実行。準備済み16ファイルSHA/4セル構文一致を確認。
接続可能なセッションでInputの現在版/作成slug空きを確認し、こちらがAPI開始まで続ける。手動操作の依頼へ切り替えない。
[接続原本・実行仕様・再開条件](../experiments/2026-10-02_shadow-gates/API_RESULT.md)。以下は準備時の履歴。

**次の診断準備（2026-10-02、実Kaggle未実行）**: [射撃ゲート計測Notebook](../kaggle_nb/notebooks/cpu_shadow_gates.ipynb) / [手順・検証](../experiments/2026-10-02_shadow-gates/result.md)。
新規Notebook、CPU/Internet Off/Private、Inputはdefence-ai4保存版2 Output＋defence-ai11保存版1 Outputの同じ2点。目安1〜2時間（未実測）、上限3時間。
固定L50でC01〜C04の通常/追加計測8試合＋C01通常の再現1試合。元の観測距離計算を記録して追加RNorm計算0、各観測標的の発射可否/間隔等と3秒の承認待ちキューをCSVへ出力する。
全試合の保存原票/通常/計測一致を検査し、不一致/エラーで停止。代替候補の実在は未測定。4条件0件で一般棄却しない、追加発射数/性能標本へ変換しない、GPU学習/候補採用へ自動続行しない。
実deploy9分岐スタブ・保存実4条件・4セル代用9戦・回収再検査・異常停止の軽量検証成功。Agentファイル/重み/報酬/提出ZIP変更なし、固定L50維持。

**調査HTML受領・レビュー（2026-10-02）**: Downloadsの `ASRCAISim1_Research_Report_20261002.html` を受領し原本コピー/SHAを保存。C01〜C04の全CSVと元ファイル120 SHAを独立照合、主要集計一致。
C01 L50 F4は485判断すべてMWS=0、BlueF2から331秒の対象弾1発はある。固定MWS回避の説明と脅威の有無を区別する。F2は最後の実発射後にも3 Fire指令、内部未発射理由は不明。
H1はまず行動を変えない全観測標的ゲート測定の設計/API監査。別標的へ実際に撃てるかは未知。距離阻害では間隔未評価、4診断条件0件で一般棄却しない、副作用不明APIをshadowでも呼ばない、戦数/非劣性幅は新提案として補正。
[レビュー・次の診断](../experiments/2026-10-02_research-review/review.md) / [再計算](../experiments/2026-10-02_research-review/audit_results.json)。新規対戦/学習/Agent変更なし、固定L50と正式no_candidate_selected維持。

**観察後の調査添付（2026-10-01）**: 返されたC01観察の不足に合わせ、C01〜C04の原票を8添付へまとめたstage2 ZIP（約2.99MB）をDesktopへ保存。
観測/発射/軌跡に保存済み方位等指令・判断直前MWSを追加。初観測時刻は真値ログ初出でAgent検知とは区別する。添付対応付き調査プロンプトも同梱。
[添付8ファイル・出所と検証](../experiments/2026-10-01_deepresearch-package/stage2_result.md)。新規対戦/学習/Agent変更/Deep Research実行なし。

**Deep Research引き渡し資料（2026-10-01）**: 成功例だけでなく逆転/両勝/両敗/引分/赤青/相手変更の8条件16試合を、8本の同期比較MP4・76 PNG・観測/射撃ゲートCSVへまとめた。
前回多方向動画2本/3Dも同梱。4段階プロンプトと初心者向けWork/モデル/effort手順を作成し、Desktopへ研究資料ZIP単体をコピー済み（49.85MB/202件）。
推奨はWork/Sol6.1/Mediumで観察→Deep Researchを1回（設定できればHigh）。PNG/CSVを主資料にし、動画を読んだと仮定しない。
成功例のRedF1/2/3/4実発射は1/2/2/5。採点分母には喪失機未発射弾も入るため、F1喪失をscore無関係と扱わない。真値・観測・未評価ゲートを区別する。
16試合は結果後の診断選択であり性能標本ではない。正式no_candidate_selected/固定L50/提出ZIPを維持。新規対戦・学習・Deep Research実行・Agent変更なし。
[資料・検証・Desktop保存先](../experiments/2026-10-01_deepresearch-package/result.md)。最終ZIP検査/初期化対策とGPU NaNは未完了のまま。

**可視化作成（2026-10-01）**: 今回B42と維持候補L50の同条件一対（第4回/seed26093027/赤/H4）を、2本のMP4＋自由操作3D HTMLにした。
全域/上空/後方/側方/正面/護衛付近/周囲、同期再生/時間移動/残弾/高度/護衛距離を表示。
位置・速度・ミサイルは実ログ、外観とバンクは参考/推定。公式GodViewではなく保存traceの3D再描画、診断例だけで採否を変更しない。
この一対はB42 4機生存で護衛喪失、L50は敵護衛機へ4発。護衛との距離/攻撃先/高度の切替を仮説として検討する。
[比較画面](../experiments/2026-10-01_combat-visualization/comparison.html) / [動画・出所・検証・観察](../experiments/2026-10-01_combat-visualization/result.md)。
新しい試合/学習/Agent変更なし。固定L50/ZIP維持、最終ZIPの初期化対策/オフライン検査とGPU NaN解明は残る。以下は正式回収と過去の履歴。

**最新回収・正式判定（2026-10-01、defence-ai12保存版4）**:
最後の第4回40戦/20対、エラー0、2時間54分4秒。681出力＋API4原本を回収し版/実セル/コード/重み/計画/SHAを照合。
全4回168戦（疎通8＋本評価160）/84対、2,860原本、重複/欠損/エラー0。全ログを固定検査器で再検査した。
本評価の対H4平均はL50 0.539522、B42 0.517665。B42−L50対応差−0.021857±SE0.056004（−0.39 SE）。
対BenchMarkはL50 0.650630、B42 0.648033、対応差−0.002597±SE0.033369。20 seed単位、旧結果/疎通を合算しない。
正の2 SE基準未達で **no_candidate_selected、固定L50/提出ZIP維持**。相手/陣営別の負の2 SE悪化信号なし。
全体最大行動/初回0.577387秒、RSS約0.887 GiB。通信制限は解消、重複実行なし。今回の4回Notebook再実行不要。
次の候補は最終提出ZIPへの初期化対策反映と実ZIPのオフライン検査準備（未作成・未実行）。GPU NaN解明も残る。
[回収・正式統計・次の候補](../experiments/2026-09-30_b42-l50-fresh/final_result.md)。以下は回収前を含む履歴。

**再回収確認（2026-10-01 12:35:20 JST）**: Kaggle APIへの再接続もDNSエラー。保存版4の終了状態・結果は未確認、原本未回収。重複実行不要。ネットワーク接続可能な環境で回収を再開する。

**最新状況（2026-10-01、defence-ai12保存版4：第4回開始済み、通信制限で未回収）**:
09:32:11 JSTにAPI開始、09:32:37時点running。保存版4/実4セル/入力2点/Private/CPU/Internet Offを照合済み。
最後の40戦、seed26093025〜29、目安2〜4時間/全体6時間上限。**重複Import・Save & Run All不要。**
回収依頼時にmanaged環境へ切替後、Kaggle API通信がDNSエラー。現在の終了状態/完走数/結果は未確認、原本未回収。
ネットワーク接続可能な環境で保存版4/cpu_b42_l50_p4_接頭辞/分割4/計画SHAを確認して回収する。旧第3回Outputを新結果にしない。
確認済み第1〜3回128戦/64対を保持。全4回168戦/84対の原本照合後にのみ正式判定、固定L50/提出ZIP維持。
開始原本8点とこの引継ぎはローカルに保存。現環境のGit領域は読み取り専用のため未コミット。
[開始記録・回収条件](../experiments/2026-09-30_b42-l50-fresh/part4_launch_result.md)。以下は開始前の履歴。

**最新回収（2026-10-01、defence-ai12保存版3）**:
B42/L50第3回40戦/20対が完走、エラー0、3時間28分14秒。全681出力＋API4原本を回収・再検査。
保存版3/実4セル/開始原本/計画SHA/重み/コード/全ログ/20対を照合。最大行動/初回0.577387秒、RSS約0.887 GiB。
第1〜3回128戦（疎通8＋本評価120）/64対は固定計画の先頭128件と一致、重複/欠損なし。旧結果は合算しない。
**次は準備済み[第4回Notebook](../kaggle_nb/notebooks/cpu_b42_l50_part4.ipynb) / [貼付4セル](../kaggle_nb/notebooks/cpu_b42_l50_part4_cells.md)、最後の40戦。**
既存defence-ai12、Private/CPU/Internet Off、Inputは同じdefence-ai4保存版2＋defence-ai11保存版1 Output。追加Dataset/過去回Output不要。
第4回seed26093025〜29、目安2〜4時間/全体6時間上限、実Kaggle未実行。第1〜3回再実行不要。
残り40戦。全168戦/84対の原本照合前はnot_evaluable、途中成績で停止/追加/採用なし。固定L50/提出ZIP維持。
第4回回収後、各inventoryでバイナリも含む4runを一時領域に再構成し、固定verify_results.pyで全4回を検査して正式判定する。
[回収結果・検証・次の条件](../experiments/2026-09-30_b42-l50-fresh/part3_recovery_result.md)。以下は回収前の履歴。

**最新状況（2026-10-01、defence-ai12保存版3：第3回40戦を開始済み）**:
01:26:41 JSTにAPI開始、01:27:21時点running。実保存4セル/計画SHA/Private/CPU/Internet Off/Input2点を照合。
Inputは同じdefence-ai4保存版2＋defence-ai11保存版1 Output。seed26093020〜24の40戦、目安2〜4時間/全体6時間上限。
**重複Import・Save & Run Allは不要。次は保存版3の終了後にdefence-ai12を回収。**
run IDのcpu_b42_l50_p3_接頭辞/分割3/計画SHAを確認し、旧第2回Outputを新しい結果へ計上しない。
成功/失敗とも回収・検査し、第4回は第3回の原本照合後に開始する。完走戦数/結果は未回収。
第1〜2回の確認済み88戦/44対と1,490原本を保持。第3回の未確認戦数を累計へ加算しない。
全168戦/84対の回収照合まで性能not_evaluable、途中成績で停止/追加/採用なし。固定L50/提出ZIP維持。
[実行記録・次の回収条件](../experiments/2026-09-30_b42-l50-fresh/part3_launch_result.md)。以下は開始前の履歴。

**最新回収（2026-10-01、defence-ai12保存版2）**:
B42/L50第2回40戦/20対が完走、エラー0、3時間4分31秒。全681出力＋API4原本を回収・再検査。
保存版2/実4セル/開始原本/計画SHA/重み/コード/全ログ/20対を照合。最大行動0.528856秒、初回0.426484秒、RSS約0.885 GiB。
第1〜2回88戦（疎通8＋本評価80）/44対は固定計画の先頭88件と一致、重複/欠損なし。旧結果は合算しない。
**次は準備済み[第3回Notebook](../kaggle_nb/notebooks/cpu_b42_l50_part3.ipynb) / [貼付4セル](../kaggle_nb/notebooks/cpu_b42_l50_part3_cells.md)、40戦。**
既存defence-ai12、Private/CPU/Internet Off、Inputは同じdefence-ai4保存版2＋defence-ai11保存版1 Output。追加Dataset/過去回Output不要。
第3回seed26093020〜24、目安2〜4時間/全体6時間上限、実Kaggle未実行。第1〜2回再実行不要。
残り第3〜4回80戦。全168戦/84対の原本照合前はnot_evaluable、途中成績で停止/追加/採用なし。固定L50/提出ZIP維持。
[回収結果・検証・次の条件](../experiments/2026-09-30_b42-l50-fresh/part2_recovery_result.md)。以下は回収前の履歴。

**最新状況（2026-09-30、defence-ai12保存版2：第2回40戦を開始済み）**:
22:01 JST、準備済みB42/L50第2回をKaggle APIから開始。22:02時点running、完走戦数/結果は未回収。
実保存4セル/計画SHA/Private/CPU/Internet Off/Input2点を照合。Inputはdefence-ai4保存版2＋defence-ai11保存版1 Output。
seed26093015〜19の40戦、目安2〜4時間/全体6時間上限。**Import・Save & Run Allの重複実行は不要。**
次は保存版2の終了後にdefence-ai12を回収。run IDはcpu_b42_l50_p2_接頭辞と計画SHAを必ず確認する。
実行中のAPI出力が旧第1回を返しても第2回の結果にしない。成功/失敗の両方を回収し、第3回は原本照合後に開始。
第1回48戦/24対の805原本を再検査して保持。第2回の成功戦数を未確認のまま累計へ加算しない。
全168戦/84対の回収照合まで性能not_evaluable。途中成績で停止/追加/採用なし、固定L50/提出ZIP維持。
[実行記録・次の回収条件](../experiments/2026-09-30_b42-l50-fresh/part2_launch_result.md)。以下は開始前の履歴。

**最新回収・次の実行（2026-09-30、defence-ai12保存版1）**:
B42/L50追加探索の第1回48戦（疎通8＋本評価40）/24対が完走し、エラー0。3時間25分57秒。
全801出力＋API4原本を回収、実4セル/計画/コード/重み/SHA/全ログ/24対を再検査。最大行動0.527867秒/RSS約0.883 GiB。
**次は[第2回Notebook](../kaggle_nb/notebooks/cpu_b42_l50_part2.ipynb) / [貼付4セル](../kaggle_nb/notebooks/cpu_b42_l50_part2_cells.md)を既存defence-ai12へImport、新しいSave & Run All。**
CPU/Internet Off、Inputは同じdefence-ai4保存版2＋defence-ai11保存版1 Output。新規Dataset/第1回Output追加不要。
第2回40戦、seed26093015〜19、目安2〜4時間/全体6時間。実Kaggle第2回は未実行、第1回再実行不要。
全168戦の残り120戦（第2〜4回）。全4回/84対の回収照合前はnot_evaluable、途中成績による停止/追加/採用なし。
固定L50/提出ZIP維持、旧132カード/再現戦/疎通8戦は本評価へ加算しない。
[回収・検証・次の手順](../experiments/2026-09-30_b42-l50-fresh/part1_recovery_result.md)。以下は回収前の履歴。

**次の実行を準備済み（2026-09-30、B42/L50追加探索、実Kaggle未実行）**:
[第1回Notebook](../kaggle_nb/notebooks/cpu_b42_l50_part1.ipynb) / [貼付4セル](../kaggle_nb/notebooks/cpu_b42_l50_part1_cells.md)。
**新規defence-ai12推奨、CPU/Internet Off、Inputはdefence-ai4保存版2＋defence-ai11保存版1のOutput2点。**
新しいDataset不要。Save & Run All、最初は疎通8＋本評価40＝48戦、目安3〜5時間/全体6時間上限。
同一の初期化対策コードでB42/L50を、新seed・赤青・H4/BenchMarkで比較する。本評価20 seed＝160戦＋疎通8、4分割48/40/40/40を事前固定。
第2〜4回も生成済み。各回回収後に順次実行、各回のInputは同じ2点。前回までの比較132件は集計へ混ぜない。
全4回/168戦/84対の原本照合まで候補を選ばず、途中成績で停止/追加しない。異常/時間不足のみ停止、原本を回収して再開を設計。
主指標はseed単位のB42−L50対H4対応差。正の2 SE以上かつ相手/陣営の悪化信号なしなら独立追試候補、自動採用なし。
実ログ8戦再検査、4セル×4回168戦代用、回収/異常停止/統計の軽量検証成功。新seedの実対戦・性能は未確認。
3秒/7.5 GiB/最大4コア、初回計測内モデルロードを維持。固定L50/提出ZIP維持。
[手順・実装・検証範囲](../experiments/2026-09-30_b42-l50-fresh/result.md)。以下は準備前の履歴。

**最新回収・判定（2026-09-30、defence-ai11保存版1）**:
残り50戦完走、132カード（疎通12＋本評価120）/44組が揃い、今回エラー0。3時間53分44秒、全2,300出力＋API4原本を回収。
出所33/48/1/50・原本/SHA・全ログ・12再現証拠・統計を再検査。過去の失敗原本は保持し、再現12戦を追加標本へ数えていない。
対H4平均：L50 0.61165、A26 0.49848、B42 0.68191。対BenchMark：0.63646、0.54149、0.61818（各20戦）。
B42−L50のH4対応差＋0.07026±SE0.07047（約1 SE）、BenchMark −0.01828±0.04919。2 SE基準未達、判定no_candidate_selected。
**固定L50/提出ZIPを維持。今回の132カード比較は完了し、再開Notebookの再実行は不要。**
今回50戦の最大行動1.101653秒/RSS約0.883 GiB。132カード全体は2.825295秒/約0.943 GiB以内。
**次の候補作業はB42対L50に絞る追加探索の設計**。同一初期化コード・新seed・赤青/2相手、試合数/停止条件を先に固定する。Notebook未作成・未実行。
今回の差でB42へ更新しない。候補選定後の独立追試、最終提出ZIPの初期化対策反映/オフライン検査、GPU NaN解明は別途未完了。
[回収・SE・判定・限界](../experiments/2026-09-30_cpu-weight-resume50/recovery_result.md)。以下は回収前の履歴。

**次の実行：82戦引継ぎ＋残り50戦を準備（2026-09-30、実Kaggle未実行）**:
[再開Notebook](../kaggle_nb/notebooks/cpu_weight_resume50.ipynb) / [貼付4セル](../kaggle_nb/notebooks/cpu_weight_resume50_cells.md)。
**新規defence-ai11推奨、CPU/Internet Off、Inputはdefence-ai4保存版2＋defence-ai9保存版2＋defence-ai10保存版2のOutput3点。**
新しい重みDatasetは不要。Save & Run All、目安2〜4時間/全体6時間上限。
旧81戦＋今回初完走1戦を原本/出所/コードSHAで再検査して引継ぎ、未実行50カードのみ元の計画順に実行。
再現12戦と過去の失敗は別保存。既存33件の元実行defence-ai8まで記録し、重複加算しない。
3秒/7.5 GiB/最大4コアを維持、モデルロードも初回計測内。異常は即停止し、132カード/44組/出所が揃わなければ候補選定しない。
実82戦/再現12戦の再検査、4セル50戦代用、出所/重複/異常停止の検証成功。実Kaggleの残り50戦は未実行。
初期化コード変更前81件/変更後51件の探索比較と明示し、独立追試は同一コード版で行う。自動採用・固定提出ZIP更新なし。
[実装・検証範囲](../experiments/2026-09-30_cpu-weight-resume50/result.md)。以下は準備前の履歴。

**最新回収（2026-09-30、defence-ai10保存版2）**:
CPU完走・再現確認13/13戦完走、エラー0、34分9秒。全492出力＋API4原本を回収しコード/重み/各試合を再検査。
元の12戦は7,243フレームの全行動/機体/ミサイル/判断/勝敗が一致。以前のタイムアウト1戦も同じ初期条件で正常完走。
自軍7,828行動を検査、全13戦最大0.366146秒、初回最大0.257940秒、最大RSS約0.886 GiB。モデルロードは3秒計測内。
前回失敗カードの結果は敗北/スコア0.252632、実行エラー解消と性能改善を区別する。以前の無効試合原本は保持。
**次は残り50カードの比較再開Notebookを準備（未作成・未実行）**。
元81＋今回初完走1＝異なる完走カード82、未実行50。今回の再現12戦は重複なので独立標本へ加算しない。
旧81件と新1件を出所run ID/重み/コードSHA付きで再検査・引継ぎする方針。回収時の自動合算はせず、変更コードをまたぐ引継ぎを明示する。
初回診断と13戦Notebookの再実行は不要。固定提出ZIP維持、比較全体の性能/最終提出適合は未判定。
[回収結果・残数・再開条件](../experiments/2026-09-30_cpu-startup-replay/recovery_result.md)。以下は回収前の履歴。

**次の実行を準備済み（2026-09-30、実Kaggle未実行）**:
[CPU完走・再現確認Notebook](../kaggle_nb/notebooks/cpu_startup_replay.ipynb) / [貼付4セル](../kaggle_nb/notebooks/cpu_startup_replay_cells.md)。
**既存defence-ai10へImport、CPU/Internet Off、Inputは同じdefence-ai4保存版2 Output＋defence-ai9保存版2 Output。**
追加済み3重みDatasetは残してよい。新しいDatasetやdefence-ai10自身のOutputは不要。新しいSave & Run All。
診断済みimport候補で、seed26092914の3重み×赤青×2相手の12戦を全経路照合後、前回失敗カード1戦を完走確認。
13戦で停止。目安60〜90分/全体3時間上限。モデルロードを含む3秒/7.5 GiB/最大4コアを維持し、不一致・エラーは即停止。
実ログ12戦の再検査・4セル13戦の代用実行・改変/異常停止テスト通過。実Kaggleでの完走・同値性は未確認。
既存81戦/無効試合/固定提出ZIPを保持、残り51戦へ自動続行せず、13戦を81戦へ自動合算しない。
変更前23a8942。[手順・実装・検証範囲](../experiments/2026-09-30_cpu-startup-replay/result.md)。以下は準備前の履歴。

**最新回収（2026-09-30、defence-ai10保存版1）**:
初回行動診断28/28正常終了、9分14秒。全412出力＋API4原本を回収し、実Notebook/コード/重み/SHA/28試行を照合。
元コード14回の初回行動平均2.06683秒（最大2.27933）、依存import候補14回は平均0.36398秒（最大0.38328）。両者タイムアウト0。
Agent初期化平均は0.32010→0.69705秒。モデルロードは全28回とも3秒計測内。今回の初回行動は全方式/反復で一致。
過去成功カードの24試行は元対戦の初回行動も一致、全28試行の初期状態/設定/乱数も一致。
元コードも成功したため以前の3.113291秒エラーは非再現。候補の初回時間余裕は確認できたが、完全解消/提出適合/全対戦の挙動一致は未確定。
**次は候補のCPU実対戦を準備**：成功済みseed26092914の3重み×赤青×2相手の12カードで全経路再現検査＋前回失敗カード1戦、計13戦を候補とする。
13戦Notebookは未作成・未実行。診断Notebookの再実行は不要。12再現戦を独立標本へ数えない。
既存81戦と無効試合は保持、残り51戦は未再開。固定提出ZIP維持。初回一致だけで変更コードの対戦結果を旧81戦へ合算しない。
[診断回収・数値・次の条件](../experiments/2026-09-30_cpu-startup-diagnostics/diagnostic_result.md)。以下は回収前の履歴。

**最新回収・次の実行（2026-09-30、defence-ai9保存版2）**:
全1,333出力を回収、81/132戦（旧33＋新48、疎通12＋本評価69）と27組を再検査して保存。
準備Input選択は正常、前回失敗カードの750フレーム/行動/勝敗一致と破壊済みミサイル1発の記録修正を実確認。
82戦目L50/Blue/BenchMark/seed26092915で最初の自軍行動が3.113291秒となりTimeoutError。RSS約0.91 GiB。
停止位置は初回forwardからのsymbolic_shapes/SymPy import。ただしモデルロード等との時間内訳は未分離。
原本failed・性能not_evaluable・残り51戦。完走81戦と無効試合1件を保持し、そのまま長時間再開しない。
**次は[CPU初回行動診断Notebook](../kaggle_nb/notebooks/cpu_startup_diagnostics.ipynb) / [貼付4セル](../kaggle_nb/notebooks/cpu_startup_diagnostics_cells.md)**。
**新規defence-ai10推奨、CPU/Internet Off、Inputはdefence-ai4保存版2 Output＋defence-ai9保存版2 Outputの2点。**
元コードと初期化時の依存import候補を新規プロセス28回で比較。目安10〜20分（未実測）、上限1時間、Save & Run All。
重みロードと初回4機行動を3秒計測内に保持、初期化時間は別記。事前推論なし、7.5 GiB/最大4コアを維持。
ローカル代用検証成功、実Kaggle未実行。初回診断は対戦完走・提出適合の認定ではなく、既存81戦と合算しない。
固定提出ZIP維持、回収保存bff2a30。[回収・原因・検証](../experiments/2026-09-30_cpu-startup-diagnostics/result.md)。以下は過去の履歴。

**最新エラー回収・修正（2026-09-29、defence-ai9保存版1）**:
再開Notebookは準備Inputの誤選択でセル1のFileExistsError、環境復元/新規対戦/33戦引継ぎは未開始。
コピー済み目録を持つdefence-ai8 Outputを先に選んだことをpayload全体/重みSHAで確認。保存済み33戦は無傷。
全44原本を回収。選択処理をrevision 3へ修正：runtimeアーカイブの存在と展開済みAgent不在を確認し、適合候補を一意に選ぶ。
[更新Notebook](../kaggle_nb/notebooks/cpu_weight_resume.ipynb) / [貼付4セル](../kaggle_nb/notebooks/cpu_weight_resume_cells.md)を**既存defence-ai9へ再インポート**。
Inputは同じ3点（3重みDataset・defence-ai4保存版2 Output・defence-ai8保存版2 Output）、CPU・Internet Off、新しいSave & Run All。
旧セルの同一エラー再現、探索順反転、33戦再検査、4セル99戦fixtureと停止条件の軽量検証成功。実Kaggle再実行待ち。
33戦引継ぎ＋残り99戦、先頭で発射記録の実修正確認、目安6〜8時間/上限8時間を維持。固定ZIP維持、変更前6cb826e。
[回収・原因・検証](../experiments/2026-09-29_cpu-weight-resume/input_error_result.md)。以下は今回の修正前の履歴。

**最新回収・再開準備（2026-09-29、defence-ai8保存版2）**:
CPU比較は疎通12戦＋本評価21戦の検査通過、34戦目の対戦後の残弾/発射数検査で停止。原本failed、性能比較未完了。
34戦の対戦自体は正常・行動エラー0、最大自軍行動2.747840秒、最大RSS約0.94 GiB。全586原本とSHAを保存。
破壊で消える観測dictに依存した発射記録を修正。残弾との等号検査は維持する。実Kaggleでの修正確認は未実施。
[再開Notebook](../kaggle_nb/notebooks/cpu_weight_resume.ipynb) / [貼付4セル](../kaggle_nb/notebooks/cpu_weight_resume_cells.md)。
**新規defence-ai9推奨、CPU・Internet Off、Inputは前回の3重みDataset＋defence-ai4保存版2 Output＋defence-ai8保存版2 Outputの3点。**
同じZIP/Datasetを再使用。検証済み33戦を再検査して引継ぎ、失敗カードの同条件再対戦を先頭に残り99戦。
初期条件/全行動/機体状態/判断/勝敗の一致と欠落1発の記録が確認できなければ停止する。
軽量検証成功。目安6〜8時間・全体8時間、新しいSave & Run All。以前の132戦5〜7時間は実測から短すぎたため訂正。
性能未判定、固定L50/提出ZIP維持。回収保存01cead5。
[回収詳細](../experiments/2026-09-29_cpu-weight-comparison/error_result.md) / [再開の手順と検証](../experiments/2026-09-29_cpu-weight-resume/result.md)。以下は回収前の履歴。

**次回実行（2026-09-29、CPU比較を準備済み・Kaggle未実行）**:
[CPU固定重み比較Notebook](../kaggle_nb/notebooks/cpu_weight_comparison.ipynb) / [貼付4セル](../kaggle_nb/notebooks/cpu_weight_comparison_cells.md)。
固定Learner-50・A Learner-26・B Learner-42を疎通12戦→本評価120戦、H4/BenchMark・赤青・同一新規seedで比較する。
重み入力ZIPは `checkpoints/2026-09-29_cpu-weight-comparison/cpu_weight_candidates_20260929.zip`（約12 MB）。
ZIPを新しいPrivate Datasetへアップロードし、**新規defence-ai8推奨、CPU・Internet Off**。
InputはそのDatasetと**defence-ai4保存版2 Outputの2点**。目安5〜7時間・全体8時間、新しいSave & Run All。
軽量検証成功。実対戦と新重みの3秒/7.5 GiB制限は未確認。2 SE以上の改善でも独立追試前に採用しない。
A/Bの学習時間差があるため固定候補の比較であり、混合手法の同時間効果ではない。固定Learner-50/提出ZIP維持。
変更前f4e87ab。[手順](../experiments/2026-09-29_cpu-weight-comparison/plan.md) / [実装・検証・限界](../experiments/2026-09-29_cpu-weight-comparison/result.md)。以下は準備前の履歴。

**最新回収（2026-09-29、defence-ai7保存版2）**:
数値診断は本学習NaN非再現・正常時間終了、ただし20,000更新未達（原本diagnostic_budget_exhausted）。全体4時間14分50秒。
最後の保存Learner-42は19,159更新・174試合（H4 88/自己対戦50/Initial36）、252 loss有限、CPUロード成功。
終了待ち中の進捗は19,443更新だが、その重みは未保存。今回の42 epochは元Learner-50からの追加学習カウンタ。
実CUDA故障注入10条件通過。意図的な9異常bundleと、本学習の異常0を区別する。実失敗batchは得られず根本原因は未確定。
70ソース/設定/初期値/全174監査を照合、actorログ24件回収。416原本のSHA台帳と49重み＋9注入bundleを保存。
**次は固定Learner-50・前回A Learner-26・今回B Learner-42のCPU評価を準備。Notebookは未作成。今のGPU診断の再実行は不要。**
A約3時間/B診断付き約4時間なので固定重みの比較とし、H4混合手法の同時間優位とは扱わない。
NaN未解消、今後の学習でも診断/即停止処理を維持。固定Learner-50/提出ZIP維持。回収前47bb852。
[回収・重み・限界](../experiments/2026-09-29_h4-numeric-diagnostics/diagnostic_result.md) / [次の評価方針](../experiments/2026-09-29_h4-numeric-diagnostics/next_plan.md)。以下は保存版2回収前の履歴。

**次回実行（2026-09-29準備済み、Kaggle未実行）**:
[H4混合Bの数値診断Notebook](../kaggle_nb/notebooks/gpu_h4_diagnostics.ipynb) /
[貼付4セル](../kaggle_nb/notebooks/gpu_h4_diagnostics_cells.md)を既存defence-ai7へインポートし、新しいSave & Run All。
GPU T4・Internet On、Inputはsimulator Datasetとdefence-ai6保存版4 Outputの2点で従来通り。GPU残枠は画面確認。
元Learner-50からBだけを診断。20,000更新目標、内部4時間/外側4時間20分、全体5時間30分、目安3〜5時間。
最初に実CUDA故障注入10条件→両陣営接続2戦。Aの成功結果は保持、Aの学習と古い準備Notebookの再実行不要。
入力/方策/勾配/更新後の数値を検査し、最初の異常のbatch・直前重み/optimizer/乱数を保存。スレッド異常を親へ伝えて停止、ホストもログを回収。
軽量検証（実スレッド/実子プロセス/4セルfixture等）成功。実CUDAテストと長時間診断は未実行。NaNの発生源自体は未解消。
failedでも診断結果を回収する。非再現/時間内更新目標未達を完治や性能改善にしない。報酬・学習率・モデルは維持。
変更前6c03b90。固定Learner-50/ZIP維持。[実装・検証・限界](../experiments/2026-09-29_h4-numeric-diagnostics/result.md)。以下は診断準備前の履歴。

**最新回収（2026-09-29、defence-ai7保存版1）**:
各3時間GPU比較は**A正常終了、BのNaNで全体未完了**。全体6時間32分18秒。
Aは26 epoch・17,580更新・110試合、最終重みのKaggle CPUロード/有限値検査成功。
Bは最後の保存30 epoch・記録更新16,714・CSV132試合。NaNでTrainerスレッドが停止し、外側3時間20分制限で終了。
Bの監査記録は133件で1件CSV未反映。途中重みは診断用、同時間比較や採用根拠にしない。
実Notebook/63ソース/初期値/共通110カードを照合。491原本のSHA台帳、67重みを保存。全保存Learner重みの格納値は有限。
NaNの発生源は未確定。スレッド例外が親へ伝わらず待ち続ける構造と、Bのactor詳細ログ欠損も確認。
**次は最初の数値異常を記録する診断と、異常時の即停止・ログ保存を実装。修正版Notebookは未作成、そのままの長時間再実行は不要。**
A成功結果は保持。CPU比較は保留、固定Learner-50/提出ZIP維持。回収前5da31ed。
[回収・重み・原因の限界・次の作業](../experiments/2026-09-28_h4-gpu-comparison/error_result.md)。以下は保存版1回収以前の履歴。

**次回実行（2026-09-28準備済み、Kaggle未実行）**:
[3時間×2条件のGPU比較Notebook](../kaggle_nb/notebooks/gpu_h4_comparison.ipynb) /
[貼付4セル](../kaggle_nb/notebooks/gpu_h4_comparison_cells.md)。新規Notebook（推奨名defence-ai7）、GPU T4・Internet On。
Inputはsimulator Datasetと**defence-ai6保存版4 Outputの2点だけ**。GPU残枠は画面確認、新しいSave & Run All。
両方とも元のLearner-50から、A既存相手構成→B半数H4の順に各3時間。モデル/報酬/更新設定は同じ、陣営は赤青交替。
同じカード番号の配置・機体性能を揃え、時間・全試合・重みを検査。正常終了時の最後の番号付き重みを採る。
目安6時間半〜7時間半、上限8時間。途中停止を成功にせず、A完了後の時間不足ではBを短縮しない。
配布wheelの160カード・設定差・4セルfixture・実起動関数の初期化/失敗ログ保存の軽量検証成功。実GPU未検証。
変更前を0919164へ保存。固定Learner-50/提出ZIP維持。回収後にCPU独立比較Notebookを準備する（未作成）。
[実装・検証・未確認事項](../experiments/2026-09-28_h4-gpu-comparison/result.md)。以下は比較準備前の履歴。

このファイルが**最初に読む1枚**。詳細は各所へのリンクをたどること。

**最新回収完了（2026-09-28、defence-ai6保存版4）**:
H4混合GPU疎通revision 3は2 epoch・2,018更新・学習14戦＋接続2戦、致命的エラー0、33分2.623秒で正常終了。
H4 6戦/Initial 3戦/自己対戦5戦。学習14戦・9,049 stepでH4等のデータ除外、3プロセスの登録を確認。
元H4との接続全1,646行動一致。開始時Learner-0=固定Learner-50、更新後の有限値/CPUロード/重み変化を確認。
最終Learner-2のSHAは22e207b053ac7f38b0a89834ad987cd287ecdaf4f9cd03383aa69c9417603630。これはLearner-50から追加2 epochした新しい実行の重み。
実Notebook/57ソース/設定/初期重み照合、TensorBoard/CSV/audit独立集計、重みを含む133原本台帳を保存。
**この疎通の再実行は不要。次はH4混合と既存相手構成の同時間GPU追加学習、続いてCPU独立評価の比較Notebookを準備。未実装。**
両条件とも元のLearner-50から開始し、報酬/モデル等を揃える。今回の疎通重みを片方だけの初期値にはしない。
強さとCPU提出制限は未評価、固定Learner-50/提出ZIP維持。変更前36dae11。[回収結果・重み・残作業](../experiments/2026-09-28_h4-gpu-smoke/complete_result.md)。
以下の再実行/学習未確認は保存版4回収以前の履歴。

**最新回収・修正（2026-09-28、defence-ai6保存版3）**:
両陣営接続試験は完走、元H4の全1,646行動一致。seed修正を実環境で確認。GPU学習はLearner環境初期化で停止、更新0・重み保存0。
summary582.004秒、全体ログ約10分。実Notebook/57ソース/初期重み照合、79原本SHAを保存。
別プロセスでadditionalInitializerを呼んでいないためH4登録が実行されない不具合を修正。C++例外詳細は未保存で他原因の有無は再確認が必要。
[Notebook](../kaggle_nb/notebooks/gpu_h4_smoke.ipynb) / [貼付4セル](../kaggle_nb/notebooks/gpu_h4_smoke_cells.md)はrevision 3。
環境生成前に各プロセスで登録し、preflightも同じ経路を使う。登録記録process_initialization/とactor詳細ray_logs/を保存。
独立Pythonプロセス6条件、実launcher失敗経路、既存seed/Policy/Generator/4セルfixtureの軽量検証成功。修正版Kaggle未実行。
**次は既存defence-ai6へ再インポートし、同じInput3点・GPU T4・Internet Onで新しいSave & Run All。**
目安60〜90分・上限3時間、過去の準備Notebook再実行不要。変更前7ed23bf、固定ZIP/報酬/重み維持。
[回収と修正・未確認事項](../experiments/2026-09-28_h4-gpu-smoke/training_error_result.md)。以下は保存版3回収以前の履歴。

**最新エラー回収・修正（2026-09-28、defence-ai6保存版2）**:
preflight_Blueは環境生成時にseedのnljson値と整数を加算できず停止。完走0・GPU学習未開始、全体ログ約4分56秒。
環境構築/torch2.7.0・Ray2.46.0/CUDA backward/pip checkは成功。実Notebook/57ソース/初期重み一致、74原本SHAを保存。
[修正版Notebook](../kaggle_nb/notebooks/gpu_h4_smoke.ipynb) / [貼付4セル](../kaggle_nb/notebooks/gpu_h4_smoke_cells.md)はrevision 2。
原本SHA照合後の一時コピーでseed値をPython整数へ展開し、元のworker/vector加算を維持。実seed照合・処理段階の記録を追加。
回収した実Environmentの旧TypeError再現と修正版18条件、既存Policy/Generator/4セルfixtureの軽量検証が成功。実Kaggleの修正版は未確認。
**次は既存defence-ai6へ再インポート、同じ3Input・GPU T4・Internet Onで新しいSave & Run All。**
目安60〜90分・上限3時間。過去の準備Notebook再実行不要。両陣営接続試験から2 epoch学習へ進む。
変更前を1fa857aへ保存、固定ZIP/重み/報酬維持。[回収と修正の詳細](../experiments/2026-09-28_h4-gpu-smoke/error_result.md)。
以下のKaggle未実行は初回準備時の履歴。

**次回実行（2026-09-28準備済み、Kaggle未実行）**:
[H4混合GPU疎通Notebook](../kaggle_nb/notebooks/gpu_h4_smoke.ipynb) / [貼付4セル](../kaggle_nb/notebooks/gpu_h4_smoke_cells.md)。
新規Notebook（推奨名defence-ai6）、GPU T4・Internet On。Inputはsimulator Dataset、defence-ai保存版30 Output、defence-ai2保存版4 Outputの3点。
過去の準備Notebook再実行不要。新しいSave & Run All。GPU枠は実行時に画面確認。
Learner-50の重みを初期値に使用し、両陣営のH4全行動照合2試合→2 epochのGPU学習→初期/更新重み・有限loss・相手構成の検査。
H4は固定相手、H4側データを学習から除外。モデル/観測/行動表/報酬/2ワーカー/バッチ4を維持。optimizer/replayの完全再開ではない。
先頭6カードはH4/Initial/自己対戦を両陣営へ。その後H4半分・残り元の選択。今回は疎通専用、長時間性能比較ではない。
目安60〜90分・全体3時間。接続試合各10分、学習内部30分/外側45分。失敗時のログ/途中重み保存、自動再試行なし。
軽量テストで元H4の120行動、実ModelWrapper/Generator本体、30カード、学習除外、厳密ロード、4セルfixture/失敗保存を確認。
実API/Factory登録/対戦/更新は未確認。成功passed_pending_recovery、出力gpu_h4_smoke_<実行ID>、回収slugはdefence-ai6（推奨名使用時）。
実装前を62180c4へ保存。固定ZIP維持。[実装・検証・残作業](../experiments/2026-09-28_h4-gpu-smoke/result.md)。
以下の未実装/新Notebookなしは疎通準備前の履歴。

**ユーザー方針（2026-09-28）**: GPUが必要な案も提案してよい。CPUの手修正だけに候補を限定しない。
[次の改善案](../experiments/2026-09-27_shot-threshold/next_plan.md)では、H4を学習相手に混ぜるGPU追加学習を第一候補とする。
対照は現行の相手構成で同時間学習。報酬の寄与確認・調整は別比較。学習後は未使用seedのCPU評価が必要。
実装/新Notebook/学習開始はまだ。今すぐ今回の診断NotebookやGPU準備を再実行する必要はない。

**最新回収完了（2026-09-28、defence-ai5保存版8）**:
射撃しきい値の16診断戦を完走、エラー0、52分36.896秒。実Notebook/全ソース/環境/重み/ZIPを照合、270原本SHAを保存。
A8戦は保存版6の物理/観測ログに一致。反復8組、A/D初期状態・乱数・設定8組も一致。
全4,796 step/16,502自軍行動を検査。行動最大2.426585秒、RSS0.927 GiB、4CPU・Internet Off。

反復除外の各4条件はA 2勝2敗/平均0.530162、D 1勝3敗/0.409631。実発射33→44発、生存機残弾39→27発。
戦闘機損失は3→3機、護衛喪失2→3回。候補の行動変更1,343回。旧2敗は敗戦のまま、26092604/Redが勝→負。
同条件では戦闘機への射撃6→15発、敵護衛へ3→0発。自軍護衛攻撃直前に生存機の残弾0。弾切れ単独の因果とは断定しない。
元のBlue2敗では候補も護衛攻撃前に攻撃機の航跡/MWSなし。射撃増だけでは失探の問題を解決できなかった。
**上限0.5固定の今回のDは採用せず、現行と固定ZIPを維持。** 選定済み4条件の診断なのでSE/一般性能差の確定/他実験との合算なし。

次は再捕捉と標的別の射撃配分を別仮説として設計する。次の候補/Notebookは未実装、今回の16戦と準備環境の再実行不要。
今回は時間超過なし。ただし保存版7の初回遅延の原因・恒久解消は未確認。既知依存不整合2件・公式未提出は継続。
[回収・条件別結果・診断](../experiments/2026-09-27_shot-threshold/complete_result.md)。実行前状態をf5b1344へ保存。
以下の再実行/未実行は保存版8回収以前の履歴。

**最新エラー回収・修正（2026-09-27、defence-ai5保存版7）**:
射撃しきい値診断は現行3戦完走・旧ログ一致、4戦目A_26092604_Blue_1の初回行動が3.000495秒で時間超過。
全体12分51.805秒、エラー1、候補Dは0戦。実Notebook/全ソース/環境/重みを照合、112原本SHAを保存。
タイムアウト後の代替乱数行動に判断記録がなくKeyErrorが続発した。元の処理が遅れた箇所は未確定。
修正版[Notebook](../kaggle_nb/notebooks/shot_threshold_diagnostics.ipynb) / [貼付4セル](../kaggle_nb/notebooks/shot_threshold_diagnostics_cells.md)はrevision 2。
代替行動を停止して元の例外位置とCPU時間を保存、行動例外があれば不完了で終了する。軽量回帰テスト通過。
**初回遅延自体は未解消・Kaggle再実行未確認**。3秒制限/初回ロードの計測は維持、自動再試行なし。
次は既存defence-ai5へ修正版を再インポートし、新しいSave & Run All。CPU・Internet Off、Inputはdefence-ai4保存版2 Outputだけ。
16戦を最初から再実行（約60〜90分、上限3時間）。再発時は元例外とCPU時間を回収し原因を絞る。環境準備再実行不要。
[回収・修正・限界](../experiments/2026-09-27_shot-threshold/error_result.md)。実行前を57dafd6へ保存、固定ZIP維持。
以下の未実行/6helper同一は保存版7以前の準備履歴。

**次回実行（2026-09-27準備済み、Kaggle未実行）**:
[通常回避を維持した射撃しきい値16戦Notebook](../kaggle_nb/notebooks/shot_threshold_diagnostics.ipynb) /
[貼付4セル](../kaggle_nb/notebooks/shot_threshold_diagnostics_cells.md)を既存defence-ai5へインポートまたはコード4セル全置換。
CPU・Internet Off、Inputはdefence-ai4保存版2 Outputだけ、新規Save & Run All。準備環境の再実行不要。
元から標的を選んだ場合だけshotThresholdを上限0.5（index 5）にするDと現行Aを比較。通常回避・移動・標的・間隔を維持。
seed26092604/26092606×赤青×A/D×2反復、計16戦。A8戦の保存版6一致を確認してからD8戦へ進む。
約60〜90分目安、全体3時間・1戦10分、3秒/7.5 GiB/最大4CPU。成功shot_complete_pending_recovery、出力shot_threshold_<実行ID>。
射撃指令/実発射/残弾/護衛・戦闘機生存を別々に検査。反復一致・A/D初期状態/乱数/設定一致も必要。
既存Blue2敗/Red2勝の4条件を選んだ診断なのでSE・性能採否を出さない。反復を独立標本にせず、他の成績と合算しない。
ローカルで実deployの9分岐×A/D、変更1項目、回避維持、実4戦ログ、16戦の4セルfixture、6失敗経路を検証済み。
実API・現行A再現・Dの効果/時間はKaggle未確認。次は実行版/ソース/原本hashを照合して回収する。
実装前を439f3c2へ保存。固定ZIP/重みは維持、既知TensorFlow依存不整合2件・公式未提出は継続。
[実装・検証と残作業](../experiments/2026-09-27_shot-threshold/result.md)。以下の未実装/再実行不要は準備前の履歴。

**最新解析完了（2026-09-27、保存版6の現行A40戦）**:
22敗すべて、最初の護衛向け敵弾の発射直前に攻撃機の航跡なし・味方MWSなし。
9敗は発射前未観測、13敗は以前の観測を失い57〜924秒（中央値261秒）経過。20敗はH4外周担当F1/F4からの攻撃。
17敗で現在の敵航跡は敵護衛だけ、19敗で攻撃機への先行実発射0。最寄りの護衛距離中央値170.43 km、20敗で100 km超。
ただし護衛向け敵弾があった2勝も失探・警報なし・遠距離。15勝と1分には該当敵弾がなく、距離/失探だけで因果を断定しない。
以前観測した攻撃機への選択286回のうち265回は距離条件で見送り。上限0.5で距離条件だけ変わり得るのは20回/10敗、うち7敗は実発射0。
後続の射撃間隔は未評価で、追加20発や勝利への変換を保証しない。全40戦では同種の距離見送り682回で勝ち条件にも影響する。
[診断結果・図・全40戦の記録](../experiments/2026-09-27_baseline-loss-diagnosis/result.md) /
[次の比較仕様案](../experiments/2026-09-27_baseline-loss-diagnosis/comparison_plan.md)。原本1,152件hash、時刻対応・残弾差・終端生存を照合。

**次の作業**: 現行回避を維持し、元から選択している標的のshotThresholdだけ0.5へ固定する実験adapter/Notebookを準備。
seed26092604/26092606×赤青×現行/候補×2反復の16診断戦を想定。現行再現一致/発射・残弾/勝ち条件への影響を確認し、性能採否には使わない。
敵真値名/将来の攻撃機を条件に使わない。再捕捉の構造変更は別案として残す。過去の単純1機帰投・一律回避OFFは不採用のまま。
候補/新Notebookは未実装。今すぐKaggle再実行不要。方策/重み/報酬/依存/ZIPは維持、変更前を062eeacへ保存。
以下の「次は22敗を分類」は解析前の履歴。

**最新回収完了（2026-09-27、defence-ai5保存版6）**:
再現4戦＋本比較80戦の計84戦完走・エラー0、全体3時間2分51秒。
全原本/実Notebook/全ソース/重み/環境/ZIPを照合。再現4戦は保存版5の物理・観測trace展開bytesと一致。
本比較40組の初期状態/開始乱数一致、設定差は回避上書きのみ。全26,720 step・83,746自軍行動を検査。
行動最大1.586802秒、RSS0.941982 GiB、最大4CPU、Internet Off。原本1,152件のhash台帳を保存。

本比較は各40戦。A現行17勝22敗1分・平均0.512582 ±0.043022 SE、C回避上書きOFF 7勝31敗2分・0.349771 ±0.025672 SE。
20seed内の赤青平均によるC−A差は−0.162810 ±0.045082 SE（−3.6114 SE）。事前の悪化基準を満たし、**一律OFFは不採用**。
戦闘機損失16→101機、護衛喪失22→31回。前回4条件の改善は再現せず、現行Aと固定提出ZIPを維持。
再現4戦/前回探索/過去160戦は合算しない。原本summary/analysisは保持、別recovery_analysisで独立再集計一致を記録。
詳細・原本は[独立比較の回収結果](../experiments/2026-09-26_evasion-confirmation/result.md)。

**次の作業**: 現行Aの22敗を保存ログで分類し、残存敵の捕捉・護衛配置・射撃見送りの問題を絞る。
22敗全て護衛喪失、うち20敗は戦闘機3〜4機残存。局面に応じた回避調整は未実装・未検証で、今回否定したのは一律OFF。
今回の比較・環境準備の再実行は不要。次のNotebookは未作成、追加学習/投稿は開始していない。
既知TensorFlow依存不整合2件・公式未提出は継続。実行前実装をc55956fへ保存済み。
以下の次回実行/未実行/追試候補は保存版6回収以前の履歴。

**次回実行（2026-09-26準備済み、Kaggle未実行）**:
[現行・回避OFF独立比較Notebook](../kaggle_nb/notebooks/evasion_confirmation.ipynb) /
[貼付4セル](../kaggle_nb/notebooks/evasion_confirmation_cells.md)を既存defence-ai5へインポートまたは4セル全置換。
CPU・Internet Off、Inputはdefence-ai4保存版2 Outputだけ、新規Save & Run All。準備環境の再実行不要。
保存版5と一致を確認する4再現戦の後、新seed26092601〜26092620×赤青×現行A/回避上書きOFF Cの80戦。
計84戦、各案の本比較40戦。約4〜6時間目安、全体8時間・1戦10分、3秒/7.5 GiB/最大4CPUを維持。
同条件の初期状態/開始乱数を一致確認し、設定差は回避上書き1項目のみ。実行順はseedごとに交互。
主指標はseed内赤青平均のC−A差20個の平均と標本SE。正の差2 SE以上で改善候補、負の差−2 SE以下で悪化。
陣営別悪化/SE=0/欠損/エラー/未完了は採用保留。護衛と戦闘機の損失も併記。4再現戦は成績から除外。
実行helperは保存版5と同一。新検査器を実4戦ログで検証、4セル84戦fixture・途中失敗保存・SE検算を通過。
実対戦は未実行。成功はevasion_complete_pending_recovery、回収slugはdefence-ai5。
固定ZIPは維持、改善候補でも回収照合/BenchMarkへの影響/組込み・再検査が残る。変更前を8632ee2へ保存。
[実装・検証と残作業](../experiments/2026-09-26_evasion-confirmation/result.md)。以下の「未作成」は準備前の履歴。

**最新回収完了（2026-09-26、defence-ai5保存版5）**:
A現行/B通常時1機帰投/C回避上書きOFFの24診断戦が完走、エラー0、1時間20分37秒。
A8戦は保存版4の全物理trace/行動/初期設定/乱数/結果に一致。物理・観測ログの同条件12組も展開bytes一致。
行動最大2.160984秒、RSS0.927498 GiB、最大4CPU、Internet Off。実Notebook/全ソース/重み/環境/ZIP照合済み。
原本365出力のうち重複ZIPを既存候補参照とし、364原本＋Notebook/metadata/log4件を保存。原本statusは保持。

反復を除く各4条件はA 2勝1敗1分・平均0.572167、B 2勝2敗・0.522701、C 3勝1敗・0.641427。
Cは戦闘機損失が2→8機に増え、402/Redが引分→勝利（生存4→1機）。一方401/Blueの敗戦は継続・スコア低下。
戦闘機の犠牲許容仮説に整合する条件があるが、4条件の探索であり採用は保留。24独立標本/160戦合算としない。
Bは実行動変更774回（反復除外387回）、帰投は働いたが402/Blueが勝→負。現設定のBは採用しない。
Aの401/Blueで429秒以降の183射撃要求は全て敵護衛Red/RedEで、全て正規化距離条件により見送り。
攻撃してきたRed/RedF4は同区間の判断ログの敵航跡に現れない。射撃間隔条件は未評価で、残弾不足が原因ではない。
詳細・原本・独立再集計は[保存版5の回収記録](../experiments/2026-09-25_guard-comparison/result.md)。

**次の作業**: 現行Aと回避上書きOFFのCを、未使用seed・赤青均等で独立多数戦比較するNotebookを準備する。
平均スコア差/SEを主判定にし、護衛と戦闘機の損失・エラーも確認。次のNotebookは未作成。
今回の24戦Notebookと準備環境の再実行は不要。現行Learner-50/重み/ZIP/H4を維持し、Cの採用・組込みは追試後。
既知TensorFlow依存不整合2件・公式未提出は継続。今回新規対戦/学習/投稿は開始していない。
実行前実装をbe85edbに保存済み。以下の次回実行/未実装/未確認は2026-09-25以前の履歴。

**次回実行（2026-09-25実装済み、実Kaggle未実行）**:
[護衛帰投・回避OFF比較Notebook](../kaggle_nb/notebooks/guard_comparison.ipynb) /
[貼付4セル](../kaggle_nb/notebooks/guard_comparison_cells.md)を既存defence-ai5へインポートまたは4セル全置換。
CPU・Internet Off、Inputはdefence-ai4保存版2 Outputだけ、新しいSave & Run All。環境準備の再実行不要。
A現行/B通常時1機帰投/C回避OFF × 2seed × 赤青 × 2反復の24診断戦。約90分目安、全体3時間・1戦10分。
Aの8戦で保存版4の全物理trace/行動/初期設定/乱数/結果に一致するまでB/Cへ進まない。各反復は観測ログも比較。
Bはチームで共有する担当1つ、最寄りでも120 km超で発動・担当が90 km内で解除、MWS優先、turnだけ変更。
Cは回避OFFだけ。既存ZIP/重み/ソース/観測次元を維持し、実験子プロセス内のadapterで適用する。
射撃条件は実式を一度評価して記録、短絡した条件は未評価扱い。全戦闘機喪失後も空の自軍行動を保存。
行動3秒/7.5 GiB/最大4CPUは維持。物理/観測ログそれぞれ圧縮前128 MiB/戦。24戦を独立標本として採用しない。
9射撃分岐の本体同等性・API呼出数、担当一意性/MWS/赤青、実行wrapper、4セル24戦と失敗保存のスタブ検証に通過。
Notebook約111KB。実API・Aの非干渉・候補の効果/性能はKaggle未確認。変更前を9eb2bd3へ保存。
詳細は[実装と検証](../experiments/2026-09-25_guard-comparison/result.md)。以下の未実装/再実行不要は以前の履歴。

**最新解析（2026-09-25、保存版4の既存4条件を再解析）**:
[護衛配置の解析](../experiments/2026-09-25_h4-guard-hypothesis/result.md)と
[次回比較の仕様案](../experiments/2026-09-25_h4-guard-hypothesis/comparison_plan.md)を保存。
敗戦は180秒で全4機が護衛から100 km超、最初の自軍MWS291秒より111秒前。勝ち条件も100 km超となるため距離だけで採否は決めない。
429秒以降はtarget番号の正の選択183回に対しFire=trueは0、実発射も0。少なくとも敵航跡の存在は示すが、番号と敵ID・発射見送り理由は未保存。
回避区間の護衛距離はF2では17.71 km縮まり、全回避が護衛を離れる動きではない。早期回避の間接影響は未分離。
護衛位置/速度は共有情報→friendへ入る設計（自機1・他味方4）で、真値追加なしの改善候補を検討できる。

**次の作業**: A現行/B通常時の1機帰投/C回避OFFを分けた比較を実装する。
Bは仮の120 km発動/90 km解除、MWS時は現行回避優先、変更は担当1機のturnのみ。担当一意性・死亡/reset・観測欠損を先に検証。
各条件で観測した敵ID/target対応と射撃条件を追加記録し、現行Aが保存版4の行動・物理traceと一致することを確認する。
仕様案は24診断戦（3案×2seed×赤青×2反復）。候補Agent/Notebookは**未実装**、今すぐKaggleを再実行する必要はない。
採用には未使用seedの独立多数戦が必要。今回方策/重み/報酬/依存/ZIPは維持、変更前を8f60f0eへ保存。
以下は回収時点の履歴。

**最新回収完了（2026-09-25、defence-ai5保存版4）**:
修正版の8戦が完走・エラー0、4組の同条件対戦は全trace展開bytes/初期設定/開始乱数/結果が一致。
全体30分25秒、行動最大2.807819秒、RSS0.926804 GiB、最大4CPU、Internet Off metadata照合済み。
実Notebook全4セルAST・全helper/評価基盤/Agent/H4/重み/ZIP・準備環境も一致した。
全8戦は4勝2敗2分だが反復を除く4条件は2勝1敗1分。性能採否や160戦追試との合算に使わない。
原本121出力のうち重複ZIP1個を既存候補参照とし、120原本＋Notebook/metadata/log4件を保存。
原本statusはtrace_complete_pending_recoveryを保持し、別analysisで回収照合済みを記録。
保存先はexperiments/2026-09-24_h4-trace/recovered/h4_trace_20260924T155830Z_7bb3a2/。
詳細は[保存版4の回収・診断](../experiments/2026-09-24_h4-trace/result_v4.md)。

敗戦1条件は護衛喪失時に戦闘機3機生存。護衛向け敵弾を観測した885秒で3機は護衛から206〜304 km、
発射元RedF4から142〜235 km離れ、MWS警報0。RedF4を初出標的とする自軍弾は0だった。
429秒以降の戦闘機警報は観測されず、直前の回避上書きだけを敗因とする根拠はない。
早期回避の影響は未分離。勝利条件でも護衛から離れた状態の敵攻撃があり、距離だけで原因を断定しない。

**次の作業**: 診断Notebookの再実行は不要。既存4条件ログで護衛から離れる過程と残存脅威への対応を掘り下げ、
実際のAgent観測で実装できる改善仮説を絞る。回避弱化案とは分けて比較条件を決める。
方策・重み・依存・ZIPを維持。既知TensorFlow依存不整合2件、公式未提出は継続。
変更前の修正・保存版3回収はea553ccへ保存。新規対戦/学習/投稿は今回開始していない。
以下の「次回実行」「未確認」等は保存版3回収時点以前の履歴。

**最新回収・修正（2026-09-25、defence-ai5保存版3）**:
診断8戦のうち最初の同条件2戦は完走、対戦エラー0、両方勝利・0.732。全体11分59秒。
再現性検査が毎回変わる座標系参照UUID（crs.m/e）を比較して停止した。
430フレームの差9,088箇所は全てこのIDで、物理値・行動・結果・開始乱数・初期設定は一致。
CRS参照の共有/区別/途中変更を保ってラベル化する修正と実ログ回帰テストが通過。
原本のreproducibility_failedを維持し、8戦完了とは扱わない。危険許容と護衛の関係は診断待ち。
行動最大2.882519秒・RSS約0.920 GiB。3秒制限まで約0.117秒で、全条件の確認は残る。
変更前は5037a61へ保存。詳細・原本は [回収と修正記録](../experiments/2026-09-24_h4-trace/result.md)。

**次回実行**: 修正版[護衛・回避の診断Notebook](../kaggle_nb/notebooks/h4_guard_diagnostics.ipynb) /
[貼付4セル](../kaggle_nb/notebooks/h4_guard_diagnostics_cells.md)を既存defence-ai5へ再インポートまたは4セル全置換。
CPU・Internet Off・Inputはdefence-ai4保存版2 Outputだけ、新規Save & Run All。
2seed×赤青×同条件2回の8戦を新しく実行。環境準備・従来オフライン検査の再実行は不要。
方策・重み・報酬・依存・ZIPを維持。全体3時間・1戦10分・3秒/7.5 GiB・最大4CPU。
旧版2戦で実API疎通済み。修正版Kaggle実行と全8戦の再現性・時系列診断は未完了。
以下の「診断Notebook未作成」「次回」等は以前の履歴。

**最新診断（2026-09-24）**: 対H4の4敗はすべて護衛対象機喪失、戦闘機3〜4機が残存。
160戦追試の対H4 35敗中32敗も同じ形態。Agent/重み/評価基盤と、seed・初期配置を除く保存Manager設定は一致。
4戦の初期配置に追試との重複なし。ただし環境全体はTF関連19追加・8変更・1削除で同一ではない。
過去80戦の4戦区切り20組中2組も4敗。赤青各2の全組合せでは今回以下の平均が2.43%で、単なるばらつきと断定しない。
確率的方策の全乱数状態・移動/標的選択の時系列がなく、環境影響や具体的戦術原因は未特定。
**方策・重み・ZIPは維持。次は固定乱数・時系列ログ付きの少数戦診断Notebookを準備する段階（未作成）。**
既存4敗の完全再現を約束せず、同条件再実行で再現性から確認する。追加学習・公式投稿は今回未実施。
[診断結果](../experiments/2026-09-24_h4-loss-diagnosis/result.md) /
[提出前確認](../experiments/2026-09-24_h4-loss-diagnosis/submission_readiness.md)。
Kaggleオフライン動作検査は完了済み。公式投稿可否・残枠・公式環境完走・最終レポートは未確認または未完了。

**最新回収（2026-09-24、defence-ai5保存版2）**: 実ZIPからのオフライン8戦はエラー0、20分33秒で完走。
CPU・Internet Offの保存版metadata、2つの接続不可プローブ、全4セルASTと全結果を回収照合した。
行動最大2.538640秒（初回除外0.169574秒）、最大RSS約0.937 GiB、CPU affinity最大4。制限内。
準備保存版2の環境manifest/freeze・全ソース/重み・ZIP12ファイルとhashが一致。Desktopコピーも同一。
提出候補 `submissions/learner50_20260923_candidate.zip`（4,536,157 bytes）はKaggleオフライン動作確認済み・未提出。
TensorFlow依存不整合2件は残る。pip check成功や主催評価イメージの完全再現とは扱わない。

診断成績はBenchMark4戦3勝0敗1分、平均0.684376±0.063843 SE。
H4は4戦全敗、平均0.287055±0.012444 SE。強さを再判定する試験ではなく、160戦追試とは合算しない。
H4を保持。保存結果による一次診断と提出前整理は上記に記録。公式投稿は未実施。
原本69出力（bytecode除外）を取得。ZIPはsubmissionsの同一候補を参照し、68原本＋Notebook/metadata/log4件を保存。
台帳・analysisは `experiments/2026-09-23_submission-offline/recovered/submission_offline_20260923T152033Z_14d16c/`。
詳細は [実験記録](../experiments/2026-09-23_submission-offline/result.md)。

[準備Notebook](../kaggle_nb/notebooks/submission_runtime_prepare.ipynb)（defence-ai4保存版2）と
[オフライン検査Notebook](../kaggle_nb/notebooks/submission_offline_check.ipynb)（defence-ai5保存版2）は完了済みの再現用。
準備18分24秒、環境3.34GBはGit対象外の `checkpoints/2026-09-23_submission-runtime/` に保存・照合済み。
defence-ai5保存版1の初期セルのみ・検査未開始は過去の履歴。準備・検査とも再実行は不要。
以下の「次回」「未確認」等は各回収当時の履歴。

**最新回収（2026-09-23、defence-ai3保存版2）**: 固定Learner-50のCPU独立追試160戦、エラー0、3時間57分51秒。
BenchMark相手80戦0.583376±0.023498 SE（45勝18敗17分）、H4相手80戦0.564218±0.028762（43勝35敗2分）。
対H4の0.5との差は+0.064218（2.2327 SE）で、追試単独の事前基準を満たす優位候補。
両陣営各40戦、陣営差フラグなし。初回探索とは合算せず、H4は比較基準として保持する。
行動最大1.754540秒（初回除外0.114539秒）、最大RSS約0.667 GiB。全原本・ソース・重み・環境・Notebook ASTを照合済み。
原本525ファイル＋Notebook/metadata/log4ファイル、analysis/recoveryは
`experiments/2026-09-23_cpu-confirmation/recovered/cpu_confirmation_20260922T170812Z_17c5d3/`。
詳細は [追試回収結果](../experiments/2026-09-23_cpu-confirmation/result.md)。
次は固定Learner-50のオフライン・最終提出ZIP検査の準備。今回の回収では新規セル未作成・追加学習なし。
以下の「実対戦未実行」「次回160戦」は準備当時の履歴で、160戦は完了済み。

**次回（2026-09-23準備）**: [固定Learner-50のCPU独立追試](../kaggle_nb/notebooks/cpu_confirmation.ipynb) /
[貼付4セル](../kaggle_nb/notebooks/cpu_confirmation_cells.md)。defence-ai3でインポートまたはコード4セル全置換。
CPU・Internet On、Inputはsimulator Datasetとdefence-ai2保存版4 Output。保存版30 Outputは今回は不要。
BenchMark/H4×赤青各40、計160戦。実測目安約6〜7時間、全体8時間・1戦10分、毎戦保存。
主判定は今回の対H4平均と0.5との差。完走・エラー0・正方向2 SE以上で優位候補、陣営差フラグ時は保留。
初回探索の成績と合算しない。回収原本の照合前にH4を置換しない。
Notebook368,336 bytes、Secret/push不要。実行済み方策・評価器・依存を維持し、重みは固定hashで照合。
4セル連結・160戦fixture・時間切れ/失敗保存・入力異常拒否・判定条件のローカル検証に通過。
**新規実対戦は未実行**。詳細は [実験記録](../experiments/2026-09-23_cpu-confirmation/result.md)。
回収先slugは `defence-ai3`。以下は回収済み結果と過去の準備履歴。

**最新回収（2026-09-22、defence-ai3保存版1）**: CPU長短比較80戦・エラー0、3時間32分21秒。
Learner-50はBenchMark相手0.599188±0.039496 SE（12勝3敗5分）、H4相手0.559567±0.060024（11勝9敗）。
短時間Learner-2はそれぞれ0.410393、0.343809。長短差は3.59 SE/3.12 SEで探索上の改善を確認。
ただしH4に対する優位は未確定（対H4の0.5との差0.99 SE）。次は固定Learner-50のCPU独立追試。
全体行動最大2.312秒、初回除外0.328秒、RSS約0.666 GiB。両重み・全ソース・全結果・Notebook ASTを照合済み。
原本/analysis/recoveryは `experiments/2026-09-22_cpu-duration/recovered/`、詳細は同実験result.md。
今回の回収では新規セル未作成。今後の回収先slugは `defence-ai3`。以下の「次回80戦」は完了済み。

**次回（2026-09-22準備）**: `kaggle_nb/notebooks/cpu_duration_eval.ipynb` / `cpu_duration_eval_cells.md`。
新規Notebook、CPU・Internet On。Inputはsimulator Dataset、defence-ai2保存版4 Output、defence-ai保存版30 Output。
最終Learner-50と短時間Learner-2をBenchMark/H4×赤青各10戦、合計80戦で探索比較する。
約3〜5時間目安、全体8時間監視・1戦10分、毎戦保存。期限前の打切りはbudget_exhaustedとして判定保留。
評価ソース/H4を同梱し、重みだけInputから照合。365KBで1MB未満、Secret/push不要。
実回収物によるセル連結・欠落/破損/時間切れ/途中失敗fixtureは通過。新規実対戦は未実行。
詳細は `experiments/2026-09-22_cpu-duration/`。H4採用維持、2 SE超でも独立追試が必要。
以下の「新CPU評価セルは未作成」は回収直後の履歴。

**最新（2026-09-22回収、defence-ai2保存版4）**: 6時間GPU学習が正常終了。
`gpu_duration_20260921T141918Z_a9558c`、全体6時間17分08秒、内部学習6時間07分52秒。
50 epoch、38,126更新、206試合、全300 loss有限。最終Learner-50のCPU読込み成功。
番号付き重み50個＋latest、全119原本ファイルとNotebook/metadata/logを回収、独立照合して保存。
原本とanalysis/recoveryは `experiments/2026-09-21_gpu-duration/recovered/`。重みはGit対象外。
次はLearner-50をCPUでBenchMark/H4相手に評価し、短い疎通重みとの改善を測る。
まだ学習時間延長による対戦性能改善は未確認。新CPU評価セルは未作成。以下のGPU準備・実行前は過去の記録。

**次回（2026-09-21準備）**: `kaggle_nb/notebooks/gpu_duration.ipynb` / `gpu_duration_cells.md`。
defence-ai2でGPUへ変更、4セル全置換またはインポート。Inputはsimulator Datasetとdefence-ai保存版30 Output。
GitHub Secret/push不要。約13KB。学習6時間、外側監視7時間、全体8時間上限（ユーザーの9時間枠内）。
疎通設定からepochs/time_limitだけ変更し初期から学習。小バッチ等を維持して時間の効果を見る試験。
各epochで重み保存、正常終了・有限loss・CPU重み読込みまで確認。性能はその後のCPU対戦で評価する。
入力/セル連結/時間切れのローカルfixtureは通過、実6時間GPU実行は未確認。詳細はexperiments/2026-09-21_gpu-duration/。

**最新（2026-09-21、defence-ai2保存版2）**: CPU重み評価 `cpu_checkpoint_20260921T131100Z_b9ec01` を回収。
8戦エラー0、24分10秒。BenchMark相手4敗・平均0.269803±0.007227 SE、H4相手3敗1分・0.350115±0.050316 SE。
行動最大2.428835秒（初回含む）、初回除外最大0.603067秒、プロセス最大RSS約0.660 GiB。
保存版30重み、34同梱ファイル、ソースツリー、wheel一覧、Notebook ASTと全結果・メトリクスを照合済み。
CPUでモデル構築・実推論・両陣営完走を確認した。H4は比較基準のまま。次はGPU学習時間を延ばす段階。
オフライン・最終ZIP検査と性能評価は残る。新規学習セルはこの回収では作成していない。
原本・analysis.json・recovery.jsonは `experiments/2026-09-18_cpu-checkpoint/recovered/`。
今後CPU結果を回収する際はfetch_kernel.pyに `--slug defence-ai2` を指定する。
以下の「CPU未確認・再実行待ち」は過去の履歴。

**最新（2026-09-18、保存版30）**: GPU疎通 `gpu_smoke_20260918T022512Z_4862d4` 成功。
37分14秒、2 epoch、更新2,533回、生成14試合、有限loss12件、保存重みCPU読込み成功。
Notebook・ソース・wheel・checkpointのhashとTensorBoard/CSVを照合して回収した。
入力にはlinux/linux_aarch64/macosの3候補があり、修正版がLinuxの一致wheelを選択できた。
次は学習重みのCPU評価用エージェント疎通。まだ性能向上や提出互換性を確認したわけではない。
`checkpoints/2026-09-18_cpu-checkpoint/cpu_checkpoint_eval.ipynb` と同名 `_cells.md` を生成済み。
CPU・Internet On・既存simulator Datasetで4セル全置換またはNotebookインポート。
BenchMark/H4×赤青×2の8戦、全体3時間・1戦10分上限。Secret/push不要。保存版30 OutputのInputは必要。
重みを含む生成物はGit対象外。追跡する生成コード・計画・テストは `experiments/2026-09-18_cpu-checkpoint/`。
セル連結・異常拒否のローカルfixtureは通過。実CPU推論は次回Kaggleで確認する。
貼付版はソース・重み埋込みをやめ、保存版30のNotebook Outputを追加Inputにする。
セルに残るSHA256はソースツリーと重みの2個だけ。Notebook版も同じ外部参照方式。
旧5.2MB版はKaggleのkernel source 1MB上限でSaveできなかったため廃止した。
2026-09-19初回の薄い版は、保存版30のgit cloneに回収済みH4がなくセル1で停止。
H4の5ファイルだけNotebookへ同梱するよう修正。Input側にH4がないfixtureで再検証済み。実Kaggle再実行待ち。
修正版Notebookは66,276 bytes（約67KB）で1MB上限を下回る。
以下の「未実行」「次回GPU疎通」は過去の記録。

**GPU疎通の初回停止と修正（保存版29）**: セル2のwheel候補数assertで学習開始前に停止。
Dataset接続はmetadataで確認済み。旧ログは候補数を出さず、0件/複数件の区別は不明。
入力リンク探索・実体重複除去・Linux wheel9個のhash一致で選択するよう修正し、
候補と不一致理由をdistribution_scan.jsonへ記録する。8ケース＋セル全体のfixture検証が通過。
修正版のgpu_training_smoke.ipynb / gpu_training_smoke_cells.mdへ更新済み。
今回はセル2だけ差替え、GPUで新規Save & Run All。修正版の実GPU学習は未確認。

**最新（2026-09-18、保存版28回収）**: h4_cross_20260917T151131Z_27e676。
相手変更600戦＋疎通6戦、エラー0、4時間31分31秒で正常終了。
H4対BenchMark平均0.62015・勝率76.5%、対旧V1平均0.55253・58.0%、同型戦平均0.50139。
同型戦0.5との差と両陣営差の診断フラグは全てなし。相手変更の優先確認を完了した。
H4対BenchMark累計1,200戦平均0.61285・75.5%。未知の相手全般への強さやCPU作業全完了を意味しない。
次回は `kaggle_nb/notebooks/gpu_training_smoke.ipynb` / `gpu_training_smoke_cells.md`。
GPUを選び、4セル全置換して新規Save & Run All。2 epoch目標、学習監視45分、全体2時間予算。
学習コード・依存指定は同梱済みでpush不要。実GPU/学習はまだ未実行。H4は引き続き比較基準。
学習後のCPU対戦評価、オフライン・時間/メモリ・提出zipの最終確認は残る。
原本と照合情報は `experiments/2026-09-17_h4-cross-opponents/recovered/`。以下は以前の記録。

**最新（2026-09-17、保存版27回収）**: 夜間600戦＋疎通6戦、エラー0。5時間45分で正常終了。
H4 0.61356（152勝45敗3分）、全機迂回0.22371（1勝198敗1分）、中央守備0.54146（111勝60敗29分）。
2案とも不採用、改善候補がなく追試なし。H4対BenchMarkは累計1,000戦平均0.61139・勝率75.3%。
ユーザーの「本当にCPU作業は完了か」という指摘を受け、選定案の比較完了とCPU検証全体を区別した。
残作業は `docs/CPU_VALIDATION_STATUS.md`。次回優先は相手変更のCPU確認。
`kaggle_nb/notebooks/h4_cross_opponents.ipynb` / `h4_cross_opponents_cells.md`、4セル全置換。
H4を固定しBenchMark・旧V1・H4同士を各200戦。8時間期限と途中保存あり。実対戦未実行。
その後のGPU短時間疎通セル `gpu_training_smoke.ipynb` も準備済み。実GPU/シミュレータ/Rayは未検証。
Datasetのrequirementsは旧版でRayピン留めなしとAPI確認済み。GPU版は一致wheelと更新版requirementsを
一時領域で組み合わせ、更新版学習ソースを同梱する。DatasetやGitHubへの手動更新は不要。
以下は過去の記録で、以前の「次回」は実施済み。

**最新（保存版26回収・夜間版準備）**: h4_lane_20260916T062339Z_4f635aは400戦と疎通4戦にエラーなし。
H4平均0.61939（153勝40敗7分）、初期位置側の割当0.56103（128勝66敗6分）。差-2.74 SEで不採用。
Notebookは約3時間22分、各200戦は約96分。確定H4を維持する。
ユーザーの9時間以内の夜間実行要望に合わせ、`kaggle_nb/notebooks/h4_overnight.ipynb` /
`h4_overnight_cells.md`を作成。4セル全部を差し替え、新しいSave & Run AllでCPU実行する。
H4、全4機迂回、中央2機守備を各200戦。2.24 SE以上の改善候補から1案を選び、H4と各100戦の独立追試。
最大800戦＋疎通6戦、実測換算で約6時間半＋準備。カーネル起動から8時間の期限で子孫プロセスまで停止。
40戦単位で保存し、予定戦数に届かない段階は判定保留。候補なしなら600戦で終了する。
ローカル実観測3,755件×5方策、セル3/4のfixture検査、実プロセスの時間切れ終了を検証済み。
新規対戦は未実行。詳細は `experiments/2026-09-16_h4-overnight/`。以下は以前の記録。

**最新（2026-09-16回収）**: 保存版25、h4_route_20260915T134005Z_3095c0を回収。
H4は200戦平均0.60381・勝率74.5%、経由点省略は0.51073・49.0%。本試験400戦と疎通4戦にエラーなし。
差-0.09308（-4.30 SE）につき経由点省略は不採用。確定H4を維持する。
次回は `kaggle_nb/notebooks/h4_near_lane_cells.md` / `h4_near_lane.ipynb`。
経由点を残して1・4号機の進出先を初期位置側へ固定。2機が同じ側を選ぶ可能性も含めて比較する。
セル3・4を両方置換。各200戦。実観測4,652件×3方策、状態リセット、JSON保存、
セル3全体・対戦fixtureでセル4全体を確認済み。新規対戦は未実行。
原本・結果は `experiments/2026-09-15_h4-direct-route/`、次の計画は `experiments/2026-09-16_h4-near-lane/`。
以下は過去の記録で、以前の「次回」は実施済み。

**最新（2026-09-15追試回収）**: 保存版24の400戦はエラー0。H4平均0.6206・勝率77.5%、
旧方策0.4872・勝率33%。差+0.1334（6.7 SE）で改善を再現した。
初回＋追試のH4は400戦平均0.6101・勝率74.75%。**H4を次の比較基準に採用**。
次回は `kaggle_nb/notebooks/h4_direct_route_cells.md` / `h4_direct_route.ipynb`。
H4対H4経由点省略の各200戦。実観測5,238件の方策・JSON化とセル全体の保存/集計を検証済み、対戦未実行。
確定H4の実体は `experiments/2026-09-15_h4-confirmation/recovered/h4_confirm_20260915T051504Z_c189c9/B_h4/`。
旧 `Agents/RuleBasedV1` は再現用に保持。以下は過去の経緯。

**最新（2026-09-15回収）**: H4最小試作が初回200戦で平均0.5996・勝率72%、
同時に測った現行200戦は0.4645・勝率32%。400戦すべてエラー0、差+0.1351（6.5 SE）。
Kaggle保存版23、run=`h4_20260914T184301Z_60bdcb`。**まだ採用せず、方策固定の独立追試を各200戦**。
次回セルは `kaggle_nb/notebooks/h4_confirmation_cells.md` / `h4_confirmation.ipynb`。
詳細・原本は `experiments/2026-09-15_h4-role-split/result.md` と `recovered/`。
以下の9月14日時点の現行Agentと成績は、H4を採用済みという意味ではない。


**2026-09-15追記**: 次回のH-4最小試作を準備済み。現行と各200戦（合計400戦）で比較予定。
実行用は `kaggle_nb/notebooks/h4_role_split.ipynb`、貼付用は `h4_role_split_cells.md`（同ディレクトリ）。
方策・集計テストとセル準備処理はローカル確認済み。**初回はBのRed疎通のログ保存で停止。int64のJSON化を修正済み、再実行待ち・現行Agent未変更**。
詳細は `experiments/2026-09-15_h4-role-split/result.md`。以下の実測現在地はそのまま有効。

2026-09-14にCodexへ引き継ぎ。共通作業指示は [`AGENTS.md`](../AGENTS.md)、
必須ルールは [`docs/RULES.md`](RULES.md) に移行した。以下の成績は既存の測定記録で、
移行時に再測定したものではない。外部サービスの状態は利用時に再確認する。

---

## 1. いま何をしているか

第5回 空戦AIチャレンジ オープン部門（締切 2026-12-04）。
**ルールベースの対戦AI `Agents/RuleBasedV1` を BenchMark と同等まで仕上げた段階。**
次は (a) 戦術の構造変更でさらに伸ばす、(b) 強化学習へ移行する、のどちらか。

### 現在地（実測値）

| エージェント | 平均スコア | 測定戦数 |
|---|---|---|
| SimpleAgent（教材の最小実装） | 0.2423 | 200 |
| RuleBasedV1 第2版 | 0.3191 | 200 |
| **RuleBasedV1 現行** | **0.4862** | **500** |
| **BenchMark 同士**（＝目標ライン） | **0.4931** | 200 |

**BenchMark と実質互角、わずかに下。** 勝率は約33%、引分率約24%。

---

## 2. まず理解すべき「この競技の構造」

ここを外すと的外れな最適化をする。すべてソースまたは実測で確認済み。

1. **得点源は敵の護衛対象機（Escorted）だけ。**
   敵戦闘機を4機全滅させても **0点**で、試合も終わらない
   （`simulator/user_plugins/r8_contest_models/.../ruler.json` の
   `modelNamesToBeConsideredForElimination` が `.*Escorted.*` のみ）。
2. **スコアは 勝ち 0.72 / 引き分け 0.5 / 負け 0.21。**
   正確には勝者 `0.6 + 0.3*hit_rate + time_bonus`、敗者 `1 - 勝者`。
   引き分けは双方0.5。**勝てないうちは引き分けを取るのが期待値最大。**
3. **命中率は勝者にしか適用されない。** 勝率が低い間、命中率の改善はスコアにほぼ寄与しない。
4. **戦域は ±150km 四方、高度上限 20km。**
   自軍戦闘機 x≈-100km / 自軍護衛対象機 x≈-120km /
   敵護衛対象機 **x≈+120km**（y=-100〜+100km を周回、周回方向はランダム）。
   x は敵陣方向（陣営座標系）。
5. **レーダの実効距離は約60km。** 敵護衛対象機は自陣側からは原理的に見えない。
   **見えるのを待つ設計は成立しない**（事前知識として位置を持ち、そこへ前進する）。
6. **被弾警報(MWS)はあてにならない。** 出るのは全ステップの3〜9%で、
   警報が出ないまま撃墜されるのが普通。**警報を待つ回避設計は間に合わない。**
7. **場外は失格につながる。** 0.01点/km/秒の独立ペナルティ（得点で相殺不可）、
   10km×100秒の逸脱で失格。生き残っていても負ける。

詳細: `docs/strategy_current.md`

---

## 3. 最重要: 測定の作法（ここを守らないと必ず遠回りする）

このプロジェクトで最も高くついた失敗は、すべて**測定を軽んじたこと**が原因だった。

### 3-1. 1試合で判断しない

1試合の分散は極めて大きい。同じ設定で「引き分け・敵2機撃墜」と「0/5で完敗」の
両方が出る。**第3版〜第4版では1試合ずつの観察で4回設計を変え、合計 8.3 SE の後退を招いた。**

### 3-2. 100戦で SE ≈ 0.021、200戦で ≈ 0.014

`kaggle_nb/run_sweep.py` が各水準の平均スコアと SE、最良と2位の差を SE 単位で表示する。

### 3-3. **2 SE 未満の差では採用しない**

`breakThreshold=0.2` は 1.0 SE の優位を示したが、試行回数を倍にすると逆に 0.6 SE 劣った。
**この原則が実際に誤採用を防いだ実績がある。** `run_sweep.py` は
「差が小さい。この2水準は --num を増やさないと区別できない」と表示するので、その指示に従う。

### 3-4. 同一設定でも 3回測ると 0.06 の幅が出る

「0.3662 と 0.3640 で一致したから再現する」と結論したが、3回目で 0.06 の幅が出た。
**一度「BenchMark を上回った(0.528)」と報告したが、500戦の加重平均は 0.4862 で互角だった。**
単発の良い数字を信じない。

### 3-5. 「効かない」と「振れる範囲が狭すぎる」を区別する

**高度は「効かない」と一度結論したが、実際は `altTable` の上限12kmに張り付いていただけだった。**
上限を18kmに広げたら +0.135（勝率2%→36%）というプロジェクト最大の改善になった。
差が出ないときは、水準の置き方が実測の分布に対して適切かを必ず確認する。

---

## 4. 何が効いて、何が効かなかったか

8つのパラメータを掃引し、**2 SE を超えたのは2つだけ**。

| パラメータ | 効果 | 判定 |
|---|---|---|
| **`cruiseAltIndex`（巡航高度 12→18km）** | **+0.135** | **決定的**。機体の実上限17.1kmに到達済みで打ち止め |
| **`evadeOffsetDeg`（回避方向 90→180）** | **+0.111** | 決定的（ただし勝率2%だった旧局面での話。現局面では 0.9 SE まで縮小） |
| `breakThreshold` | 1.0 SE → 追試で逆転 | 効果なし |
| `numAttackers`（2回） | < 1.1 SE | 効果なし |
| `cruiseSpeedIndex` | 0.1 SE | 効果なし |
| `weaveDeg` | 1.2 SE | 効果なし（0に設定済み） |
| `evadeAltIndex`（離脱時 9→18km） | 1.5 SE | 採用済み（高度を捨てない） |
| `shotThreshold` | 未検証 | — |

**高度が支配的なレバーだった。** 誘導弾の射程は高度に強く依存する
（空気が薄く、位置エネルギーを運動エネルギーに変換できる）。
これは deepresearch が前回大会の優勝チームの解説から拾ってきた仮説で、
**自力の4回の設計反復より、外部調査1回の方が効果が大きかった。**

---

## 5. コードの構成

```
Agents/RuleBasedV1/
├── __init__.py    RoleBasedPolicy（戦術の判断）＋ 提出必須の4関数
├── agent.py       RuleBasedV1Agent（Observation と action の定義）
├── config.json    modelConfig（turnTable/speedTable/altTable/射程包絡線の設定）
└── args.json      Policy のしきい値（掃引はここを差し替える）
```

**戦術を変える＝`__init__.py`、観測や行動の種類を変える＝`agent.py`**（教材 §4 の分担に従う）。

### 現在の設定（`args.json`）

```json
{"numAttackers": 3, "fireRangeEscortedKm": 80.0, "fireRangeFighterKm": 80.0,
 "marginKm": 30.0, "defendLineKm": -60.0, "interceptKm": 80.0,
 "crankDeg": 50.0, "crankSteps": 6, "weaveDeg": 0.0, "weavePeriod": 8,
 "cruiseAltIndex": 5, "evadeAltIndex": 5, "pushToXKm": 100.0, "pushToYKm": 0.0,
 "evadeOffsetDeg": 180.0, "shotThreshold": 0.3, "breakThreshold": 0.05,
 "spreadKm": 50.0, "cruiseSpeedIndex": -1}
```

`cruiseAltIndex=5` / `evadeAltIndex=5` はどちらも `altTable[5]`=18,000m。
**新しい戦術は、可能な限り「既存の分岐 + `args.json` のパラメータ」として足す。**
そうすれば `run_sweep.py` でそのまま検証できる。

### 単体テスト

```bash
.venv/bin/python tests/test_rulebased_v1_policy.py
```

`StandalonePolicy` だけをスタブするので **ASRCAISim1 無しでローカル実行できる**（数秒）。
射撃・離脱・場外対策・機体別の状態などを確認する。**Kaggle で対戦を回す前に必ず通すこと**（1回の検証に数十分かかるため）。

---

## 6. 実行環境と道具

### ローカル（Intel MacBook Pro, 8GB, GPUなし）

**ASRCAISim1 は動かない**（配布 whl は macOS版が arm64専用、このマシンは x86_64）。
ローカルでできるのは Policy の単体テスト、ログ解析、図の作成、git 操作まで。

### Kaggle Notebooks（対戦・学習はすべてここ）

`masahirotatsuta/defence-ai`。手順は **`kaggle_nb/notebooks/notebook_cells.md` が正本**。

| 道具 | 用途 |
|---|---|
| `kaggle_nb/setup.sh` | Python3.10 venv 構築。`validate`/`train` の2モード |
| `kaggle_nb/run_matches.py` | 対戦を並列で回して集計 |
| `kaggle_nb/run_sweep.py` | `args.json` を振って掃引。**事前チェック付き** |
| `kaggle_nb/diagnose_match.py` | 1試合のログから撃墜/墜落・射撃回数を切り分け |
| `kaggle_nb/plot_match.py` | 軌跡図と数値サマリ。**matplotlib が無くても数値は出る** |
| `kaggle_nb/fetch_kernel.py` | 結果をローカルへ回収（**公式CLIは使えない**。下記参照） |

**CPU セッションで回すこと。** GPU は不要で、評価環境（vCPU 4）と一致し、
週30時間の GPU クォータも消費しない。

---

## 7. 踏んだ罠（同じ穴に落ちないこと）

| 罠 | 内容 |
|---|---|
| **Kaggle API と対話実行** | API は **Save Version した版の出力しか返さない**。対話実行のファイルは取れず、**1つ前の版の古いファイルが返る**。回収したファイルが新しいか md5 で確認すること |
| **掃引のディレクトリ名** | 値に小数点が入るとモジュール名として解決できず**300戦が全滅**した。`sanitize()` で対処済みだが、`run_sweep.py` を触るときは注意 |
| **エラーを握りつぶす設計** | `run_matches.py` は無人実行のため例外を握りつぶす。結果「全滅」が `nan` 経由で「差は十分。採用してよい」に化けた。**握りつぶすなら結論に反映させる仕組みを必ず付ける** |
| **Kaggle API トークン** | `KGAT_` で始まる新形式は **Bearer 専用**で、公式 `kaggle` CLI（1.7.4.5）は Basic 認証しか実装しておらず 401 になる。`fetch_kernel.py` が REST を直接叩く |
| **`matplotlib` / `MPLBACKEND`** | Kaggle の Jupyter が `MPLBACKEND` を壊れた値に設定しており import 時に `ValueError`。`plot_match.py` で対処済み |
| **module path** | `--myagent-module-path` は**実行時のCWDからの相対パス**。絶対パスは不可。必ずリポジトリのルートから実行する |
| **`commands` は `control()` で出す** | `deploy()` だけで書くと基底クラスが毎tickリセットして落ちる |
| **射程しきい値を小さくしない** | 教材が「小さすぎると近づく前に撃墜されて一発も撃てない」と明記しているのに40kmにして踏んだ |
| **iCloud 同期** | リポジトリは `~/dev/defence-ai`。Desktop/Documents に置かない（`docs/RULES.md` 参照） |

---

## 8. 次にやること（優先順）

### A. 戦術の構造変更（パラメータ調整は打ち止め）

`docs/deepresearch_bvr_tactics.md` に BVR空戦の戦術体系と**10個の検証可能な仮説**がある。
未実装で最有力は:

- **H-4: 外側2機の片道浸透 ＋ 内側2機の囮。**
  前回大会の上位入賞者が実装し、公式解説動画でも観測された構成。
  現在の「4機とも同役で50km等間隔散開」とは質的に異なる。
  **自機の損失にコストが無い**（スコアに響かない）ことを利用する、この競技固有の戦術。
- H-2: 自軍護衛対象機の前方に動的な防御ライン（バリアCAP）。
  現行ディフェンダーは「x=-60km・静止・単機・迎撃開始が遅い」で機能していない。
- H-5: 敵戦闘機を深追いしない（0点なので）。

### B. 強化学習（Phase3）

セミナーでは「ルールベースで確実に勝てる状態を作ってから一部を強化学習へ」と勧められている。
**レポートが最終評価の50%を占め、コンペの主題が強化学習**なので、RLの組み込みは必須。

**着手前に必ず**: Kaggle Dataset `masahirotatsuta/asrc-simulator-dist` を
新しい `dist/linux/` で更新すること。2026-09-14 の配布更新で
`requirements.txt` に `ray[default,tune,rllib]==2.46.0` のピン留めが入った。
更新しないと ray 2.58.0 が入り続ける。

Phase1/Phase2（模倣学習・密報酬RL）は実施済みで、成果物は
`experiments/2026-09-07_phase2-dense-reward/` にある。ただし**学習環境の修正版が出たため
学習はやり直しが必要**（下記）。

---

## 9. 直近の重要な事実

### 配布データが更新された（2026-09-14 に確認）

全7,162ファイルを CRC-32 で突き合わせた結果:

- **シミュレータ本体（`.whl` 9個）・`common/*.json`・`Agents/BenchMark/*` は byte単位で同一。**
  → **これまでの測定値はすべて有効。**
- 変わったのは**学習環境を評価環境に合わせる修正**。
  `handyrl/envs/ASRC/ASRCAISim1.py` に `factoryConfigReplacer` が追加され、
  学習時も護衛対象機の**周回速度と周回方向**をランダム化するようになった。
  → **旧版で学習した重みは評価環境とズレている。Phase2 の成果は作り直し前提。**

### 投稿はまだできない

セミナー（2026-09-09）で「今月中旬ごろの投稿機能実装を目指す」と説明。
2026-09-14 時点で未開放。開いたら**現行エージェントを保険として提出**しておくとよい
（数千戦でエラー0件の実績がある）。

---

## 10. 読む順番

1. このファイル
2. `docs/strategy_current.md` — 2026-09-12の戦術スナップショット。現在の設定・成績は本書と実コードを優先
3. `docs/decision_log.md` — **すべての意思決定と実測の記録**（最重要。時系列で読める）
4. `docs/deepresearch_bvr_tactics.md` — 次にやることの候補
5. `kaggle_nb/notebooks/notebook_cells.md` — Kaggle での実行手順
6. `AGENTS.md` / `docs/RULES.md` — Codexの作業指示と絶対厳守のルール。詳しい背景は `docs/project_context.md`
7. `experiments/*/result.md` — 各実験の生の結果

`docs/decision_log.md` は失敗も含めて全部書いてある。
**同じ失敗を繰り返さないために書いてあるので、着手前に一読すること。**
創意工夫レポート（最終評価の50%）の元ネタでもある。
