## 現在の最優先：GPU580本学習から固定CPU比較へ（2026-11-11 14:25 JST頃）

- GPU577は正常8完走/32更新、229原票22,832,155bytesを全回収・独立検査・quota精算して合格。`gpu_smoke_gate.json`が正本。
- CPU579は実保存recipeのcritic順return,valueで実batch原版loss/adapter更新/base315不変と全8rolloutを再検査して合格。
  20原票176,202bytes、追加GPU/学習/試合0。`semantic_gate.json`が正本。578のruntime SHA参照ミスによる失敗原本も全回収して保持。
- **defence-ai580 v1**は04:40:13 UTCに受付、環境検査後にfresh初期339重みから学習を開始。学習窓7200秒、全lease10200秒。
  `resume_gpu_main.py` PID46235がSSE/API監視→全回収→独立検査→quota精算→`gpu_main_gate.json`まで担当する。
  main_resume.log冒頭のsemantic_errorは以前の停止記録。稼働process/保存版580のSSEを現在地として確認する。
- CPU handoff `continue_comparison.py` PID45881はmain gate待ち。候補の学習時critic順をconfig bytesまで固定してから資源20へ進む。
- CPU比較の将来helperへ状況別gate/補正診断を追加。観測敵航跡数/敵ミサイル観測有無/前回発射コマンドで集約し、追加NNやsamplingをしない。
  有効行動候補内の中心化補正も記録し、全logit共通の加算や無効候補の差を効果と誤認しない。通常/計測replayと集計値の厳密一致、各forwardのRNG不変を要求。
  実trained CPUでの新診断は先頭資源ブロックの全回収まで未確認。観測フレームを性能標本へ加算しない。
- `finalize_research.py`は全新規POST原本の再SHA監査→結果/CSV→提出ZIPを含むreview ZIP→引き継ぎ/GitHub更新を担当。
  未回収版を拒否し、pushのみ失敗した際は作成済みZIPを変えず再試行できる。模擬原票の2試験で確認済み。
- 学習・性能比較はまだ途中。採用/改善を断定せず、探索両相手正2SE＋独立追試の条件を維持。元の22h/16GiB/11月14日期限は変更なし。
- 以前のholdとsemantic停止は履歴として以下へ残す。完了済みsmoke/native/semanticのrunnerを再実行しない。

## 補助入力の順序確認後にmainへ進む（以下は13:25 JST頃の履歴）

- GPU577はSSEでエラーなし終端、全API回収中。最終の`gpu_runs/smoke/recovery_done.json`と`gpu_smoke_gate.json`を確認する。
- Source497のGPU configではcriticキー順がreturn,value、初期Zero ZIPのCPU configではvalue,return。
  dictの値は等しくても残差contextの末尾2列の順が変わるため、このままのexportを禁止した。
- `gpu_runs/main/PREPOST_HOLD.json`を意図的に作り、本学習の新規POSTを阻止している（POST lock/予約/実GPU起動なし）。
  既存GPU controllerはsmokeの回収/精算まで継続し、mainのbuilderで既存directoryを検出して停止する見込み。
  このholdを消して即mainを起動せず、下記CPU semantic検査を先に合格させる。
- `semantic_control.py` PID46068がsmoke回収を待つ。Source497＋GPU577保存バッチ＋CPU runtime226＋v120を使用するCPU/offline補足。
  `semantic_helpers/residual_loss_verify_cpu.py`は実保存recipeのcritic順を保持して原版/候補loss・adapter更新・base315不変を検査する。
  `training_checkpoint_check_v2.py`はInput内の実weightを元の保存パスから安全に対応付け、学習時config順でstrictロードする。
  `residual_rollout_verify_cpu.py`は元の全8試合/全moment/seed/相手/教師/replay drainを再検査する。
  合格時の`semantic_gate.json`が必要。新GPU/学習/試合0、Source private枠内4MiB上界。
- `feature_contract.py`/`bind_candidate.py`/`build_comparison.py`は、候補のmodel_config値の等価性を検査しつつ**実学習側のキー順**を維持する。
  候補ZIPのmodel_config bytesもbindingへ固定する。比較テスト8件はJSON値が等しくても順序が異なる回帰例を含め合格。
- semantic helperの模擬4セル生成（明示的にtraining-normal gateだけをmock）は構文合格。実CPU結果はまだ未確認。
- semantic gate合格後：GPU577全回収/正常8戦32更新/精算票を再確認し、holdを記録保存してmainを新IDで起動する。
  現gpu_control.mainは既存gpu_runs等を拒否するので**最初から再実行しない**。`post('main')`＋monitor/精算を使う専用resumeを作る。
  そのresumeにもsemantic_gateと元smoke gate/releaseの固定を要求する。main7200秒/lease10200秒/初期339再ロードを維持。
- CPU pipeline handoffはmain gate待機中だが、bind_candidate/build_comparisonを更新したのでcomparison_safetyのSHAを更新してから進める。
- 577がもし全体errorで終わっても正常trainingが保存されていれば診断Inputとしてだけ使う。failedをcompleteと扱わず、補足gateの原票/範囲を明示する。

## GPU修正後の再実行と全後続接続（2026-11-11 13時台 JST）

- 使用枠20%/15%休止ルールはユーザーが解除済み。Sol単一モデルで継続、quota watcherは停止。
- native12は全回収/独立再検査に合格。現在のGPU疎通は**defence-ai577 v1**、04:04 UTC頃に実開始、GPU環境構築中。
  GPU controller PID45902、CPU handoff PID45881（実状態はliveのprocess/logを優先）。
- 575はCPU固定イメージをGPUへ使ったためnvidia-smi exit12、全回収、消費19.207秒。
- 576は正しいGPUイメージでv1.2.0/torch2.7/CUDA検査を通過、**8試合・32更新を実達成**。
  ただしsuper.feed_episodesが32更新を保存した後にsmoke最終化がもう一度snapshotを要求し待ち状態になった。
  正常終了/全replay drain検査は未達なので成功には数えない。221原票22,827,283bytesを全回収。
  `gpu_failures/575/`と`gpu_failures/576/`に原本・POST lock・旧release/safetyを保持。
- `training_overlay_v5/`はpublished stepsを記録し、新しい更新がないとき再snapshotを要求しない。
  実feedメソッドをAST抽出したstub2試験（super保存済み/未保存）が合格。報酬・seed・更新数・相手比率を維持。
- `gpu_retry_debit.json`: 失敗2版のGPU804.598秒を既存1800秒検査retryへ計上、残995.402秒。
  成功smoke将来2400秒＋main10200秒＋残retry995.402秒＋失敗804.598＋旧64219.225 =78619.225秒/79200秒。
  全失敗GPU原本約23.7MBは追加retry102MiBへ計上し、bootstrap失敗約5.35MBと合算。旧budget原本は変更しない。
  GPU正常版rawは各124MiB×2（training256MiB内）。新たな上限変更・購入はない。
- smokeの実学習窓は900秒以内に8完走32更新、Notebook/GPUlease全体2400秒。
  構築/ready/終了/実loss/CPU再読込を同leaseに含める。mainは7200秒学習/lease10200秒、最低16完走1000更新。
  `gpu_control.py`が全API回収・実batch原版loss一致・base315不変・339state CPU読込・相手/seed/教師/全rolloutを検査し、quota精算後だけmainへ進む。
- `comparison_plan.json`は全547カード/73jobをCPU得点を見る前に固定。資源20→探索160→通過時のみ独立追試360→実ZIP7。
  `continue_comparison.py`がmain全回収ゲートを待ち、候補を1つ固定してCPU pipelineを開始する。
  新CPU最大3＋旧不明2、先頭完全ブロック全回収、300秒同条件再POST、全attempt回収、最初に検査合格した版の永続固定を実装。
  `comparison_control.py`と`comparison_transport.py`が本体。資源1.5倍の容量/時間再予測と、両相手正2SE/片側p<=.025/色別悪化禁止を守る。
  統計/ZIP/schedulerの7軽量試験、73Notebook/292セルの模擬future gate構文、Python3.10/3.13でstored ZIP byte一致を確認。
  **実trained339のCPU比較/改善/採用はまだ0。** 学習候補はまだ未固定であり、架空のgateを実ファイルへ保存していない。
- canonical_package.pyで同一bytes ZIPを作り、actualZIP7が合格してからsubmissions/Desktopへ出力する。
  selected ZIPの出力名はSwitchResidualかR0、競技投稿は行わない。保存原本は消さない。
- 原票/コードの修正時は稼働中releaseが固定するファイルを変更しない。
  GPU releaseはGPU依存だけを固定するため、CPU比較コードの独立編集でmain起動を妨げない。
- まだ調査する点: GPU577の正常終了/実loss/rollout/CPU reload gate、main実行、実trained CPU初回、資源予測、性能判定と最終ZIP。

## 使用枠休止ルールの解除（2026-11-11）

ユーザーの最新指示により、Sol作業中の残20%/15%による休止とreset後の自動再開を解除。
quota watcher PID44407は停止し、checkpointをrevoked_by_user_continue_on_solへ変更。実験監視は別管理。
native12は全回収・独立検査完了。次はGPU専用runner/real loss検査/起動・全回収を実装する。
単一モデル、22h/16GiB/11月14日期限、全seed・独立検査条件は維持する。

## native12回収完了（2026-11-11 ユーザーの「回収」への対応）

569〜574相当の6ブロック/12戦はscriptが全回収し、今回ホストで全原票・SHA・公式制限・replay票を再照合して合格。
正本は`native_completion.json`と`native_independent_recheck.json`。294原票19,660,811bytes、12完走/error0。
最大行動0.798227354秒、生成＋初回0.811291298秒、最大RSS940,916,736bytes。
R0/Zero交差replayで行動・NN・hidden・RNGが厳密一致。学習/性能改善を確認した試験ではなく、新GPU/学習0。
native監視は全工程完了済み。旧494/495とquota watcherは別管理。次はGPU専用runner/real loss検査の接続。
回収時の実残12%につき、新しい研究実装は開始せず、結果保存後checkpointして休止。

# 再開と省エネ運用

2026-11-11 JST。基準保存`debc3dd82`以降、rootが以下を実装。初回CPU POST・全回収を実施し、native対戦へ接続。新学習0。
前回の3並行担当は利用制限で停止したため、以後はユーザーの消費抑制指示に従い並列モデルを起動しない。

## 使用枠による停止（2026-11-11 11:10 JST頃）

実取得で残20%を確認し、新しいモデル作業を停止。観測時刻unix=1794362995.160379。
reset予定は2026-11-11T06:45:19+00:00（JST 15:45:19）。checkpoint後、watcherが新窓を実確認してから同threadへ一度再開を試みる。
前回の再開はexit1で失敗、今回の成功は未確認。次の設定はgpt-6.1-sol/high・並列モデルなし。
直近確認: native controller PID44585、quota watcher PID44407、旧494/495監視PID22016は生存。
569 v1はv1.2.0環境検査に合格し02:09 UTC頃の`開始: match.log`を受信。12戦の完走・採否はまだ未確認。
`live/native_state.json`、各`native_runs/*/recovery_done.json`、`native_completion.json`を最初に読む。
nativeはスクリプトが継続する。GPU起動器は未完成なので、この待機中にGPU学習が自動開始するわけではない。
実装/原票/中間ZIP票は9e34b5968までGitHub mainへpush済み。ZIP正本は`cpu_verified_artifact_manifest.json`（提出用ではない）。
再開後はnativeエラーがあれば原本回収のうえ修正し、GPU専用runner・実loss/凍結検査・全回収を接続する。

## 最新の実行状態（2026-11-11 11時台 JST）

- 初回567はCPU契約検査で失敗、全回収。比較基準側のno_grad条件を修正し、568 v1は合格。
  `bootstrap_completion.json`と`cpu_contract_result.md`が正本。22ファイル9,001,427bytes。
  94観測、base315テンソル不変、339state/追加56,994パラメータ、初期Zero ZIPを取得。新学習/性能標本0。
- 567原本は`bootstrap_failures/567/`、POST前CA失敗は`preflight_failures/001_CA_lookup/`。
  原本を消さず移動して保持した。567の5,351,741bytesは追加retry102MiBから消費。
- `continue_native.py`が568全回収ゲート後に`native_control.py`を起動。
  現時点controller PID44585、先頭B26赤R0/Zeroの2戦は**defence-ai569 v1受付済み**。
  `live/native_state.json`/`native_runs/01_01/`で実状態を読む。実戦の開始/完走は受付だけでは断定しない。
  先頭2戦の全回収・交差replay成功後、残り5ブロックを新CPU最大3件で自動処理する。
  300秒の保存版ログ無応答、同条件retry、全旧attempt回収をscriptが担当する。
- native用`measurement_context.py`はbaseでなくwrapper最終logitsを捕捉。
  原本stage_worker/replayを分離し、BaseR0/BaseZero双方を同一保存観測で厳密比較する。
  2件のstubテストと6Notebook/24セルの構文・12カードseed照合済み。**実native合格は未確認**。
- `prepare_training.py`でSource497 SHA固定の`training_overlay/`を作成済み。
  凍結base・trainableのみAdam・smoke8戦32更新・main7200秒、新seedへ接続。GPU constructorのCUDA乱数を保護。
  learner/replay/adapter初期化は予約済み27909000を意図的に共用（overlay_manifest参照）。
  **GPU専用Notebook/環境検査・real loss/base不変検査・予約起動/全回収はまだ未実装**。
  `training_checkpoint_check.py`は339state/base315完全不変・追加パラメータだけのoptimizer・最終適格checkpoint/CPUロード検査を実装（native未実行、selector軽量検査のみ）。次はnative12結果を回収しつつこれらを接続。旧GPU verifyの315/Ctrain/Pmix/10800s合格票を流用しない。
- quota watcherはPID44407へ更新。前の自動再開はexit1で失敗しており成功と扱わない。
  次回はCLI出力を破棄せず、秘密を残さない固定エラーカテゴリだけ保存する。現在同threadの別モデルを起動しない。
  正常待機はscriptのみ、現在のモデル作業は残20%でcheckpoint終了する。
- 旧494/495のCPU2予約と監視は継続。残GPU14980.775秒/新予約14400秒、期限11/14 02:57:41 UTCを維持。

## 初期実装時の記録（上の最新状態を優先）

- `budget.json`/`protocol.json`/`clock.json`/`authorization.json`: 再配分を作成。旧探索28attempt/4,925ファイル439,076,236bytesを独立SHA再照合、原票は`prior_exploration_inventory.json.gz`。
- `seed_binding.json`: 2,141seed予約済み。初回監査は型説明2件のみ失敗原票保持、`close_seed_audit.py`と`seed_range_supplement.py`が照合を完了。`live/seed_completion.json`はall_seed_audits_passed。これらは**再実行しない**。
- `residual_model.py`: 三成分gate/幅32、base315tensor凍結/eval/no_grad、上限0.5残差、target据置、parentの前回標的slotをcontext内で集約、relative射程の自己/味方集合も対称集約。
- `native_contract.py`: 固定94観測によるゼロNN/hidden/RNG一致、人工1更新、base不変、mask/target/上限/CPUロードの検査。**未実行**。`model_fixture.json.gz`は既存v120 R0から抽出、性能教師ではない。
- `build_bootstrap.py`と`prepared_bootstrap/`: Source531/既存CPU runtime/Inputを使う4セル。CPU契約検査→初期wrapper state→14flatの`SwitchResidual_zero.zip`を生成する仕様。
- `bootstrap_control.py`: CPU起動/同条件300秒新ID/全API回収の実装草案。安全検査票`bootstrap_safety.json`がないので今はPOST不可。
  **最優先はこのcontrollerの未試験部分をレビュー・必要なstubテスト→安全票のSHA固定→初回CPU起動**。
  `post()`の途中エラー/応答不明/旧job監視継続/再回収/自動再開時adoptを特に確認。自動adoptは未実装で、既存attemptがあれば新POSTを拒否する。
  現時点で`bootstrap_runs/`もPOST lockもなし。入力から実R0/Source SHAを照合し、新旧予算/seedを緩めない。
- `local_checks.json`: quota境界9テスト・全Python構文・予算算術・4セル生成のみ。native合格票ではない。
- GPU学習overlay/runner、native12の実対戦比較、探索/追試/ZIP7runnerは未実装。後述の接続方針を使う。
- initializer/replay/optimizerの乱数seedを旧269...へ放置しない。新予約のadapter_initialization=27909000をアルゴリズム乱数へ共用する場合は、その意図を票に追記する。新規seedを勝手に範囲外へ増やさない。

## 使用量の制御

`tools/codex_eco.py`が公式`account/rateLimits/read`でCodex 300分枠を取得する。
実取得2026-11-10 20:03 UTC頃は残97%、次回reset 2026-11-11 01:02:23 UTC。
これはローカルCodex認証での取得結果。モデル使用量の推定値ではない。

- 各まとまった編集・外部起動前に`live/eco/status.json`を読む。180秒より古ければ`probe`を実行。
- 残20%以下は新しいモデル作業を止め、残15%以下は至急引き継ぐ。取得不能でも新しい重い作業を始めない。
- `RESUME.md`へ実状態を更新し、`python3 tools/codex_eco.py checkpoint --config experiments/2026-11-11_context-residual/live/eco/config.json`を実行してターンを終了。
- 実験の監視・SSE・300秒無応答・全回収scriptはそのまま継続。待機のためのモデル呼出しはしない。
- watcherが**サービスから新しい枠を確認**し、残25%以上・checkpoint後120秒・全体期限内なら、同じthread IDをCLIで1度だけ再開する。
  消費抑制のため、次回はローカルモデル一覧で確認した`gpt-6.1-sol/high`を使用する設定（現在の会話モデルは変更していない）。
- checkpointなしに別のモデル作業を起動しない。`--last`や別アカウントを使わない。credit購入/手動reset消費はしない。
- 協調停止方式なので、既に進行中のモデル推論を厳密20%の瞬間で強制停止するものではない。
- 待機ループとRPCはモデル推論0。再開後の実作業は通常どおり使用枠を消費する。
- 起動/プロセス生存と残量取得は実確認するが、resetを跨いだ初回の自動再開はexit1で失敗。原因カテゴリ記録を追加したが、成功は未確認。

## 次の実装

1. 【完了】予算再配分票と統計設計を確定。旧探索28attemptの全ファイル439,076,236bytesを独立再計測。
   旧探索988→448MiBの540MiBと、旧未実行追試2222MiBを新台帳上で再配分。旧原本/旧票は無変更。
   新2762MiB = native102/資源84/探索668/独立追試1502/学習256/Source16/metadata32/追加retry102。
   旧実ZIP7の30MiB、ZIP2コピー16MiB、旧128MiB失敗枠/既消費34,905,516bytesを維持。
2. GPU残14980.775秒に対し、smoke2400/main10200（実学習7200＋準備等3000）/検査限定retry1800=14400を予約する案。
   mainを丸ごと再実行できる予備はない。旧jobと新jobのlease両方が入らなければ無応答再POSTしない。
3. 【実装済み・native未確認】`residual_model.py`。ModelBase wrapper、baseは全315tensorを凍結/eval/no_grad、LSTM hidden継承。
   合法観測のparent/commonとmask付きentity集合の平均/最大/件数＋base logits/criticからcontext。
   enemy/IRST順序を新たに識別に使わない（baseのtarget敵slotもcontextでは対称集約）。
   gate3成分/小さなexpert heads、actor末尾ゼロ初期化、delta=0.5*tanh、targetを据置。
   gym空間からturn/pitch/shotInterval/shotThresholdのsliceを取得、-inf/mask維持、死者の勾配なし。
   critic value/returnも小さな0初期残差。adapter構築はfork_rngで既存乱数列を保存、forward追加乱数0。
   train overrideでbase.evalを維持。新checkpointはwrapper全stateをstrict load、base315不変を独立検査。
4. Source497正本`bundles/pmix_sources_input.zip`の既存UPGO/rolloutを別rootへ展開して再利用。
   固定batch検査はtrainableのみautograd、base.grad=Noneと全tensor不変を別監査。旧315/Ctrain/Pmix/10800sのhardcodeは新版検査票で置換し、旧成功を継承したと偽らない。
   報酬・相手Pmix25/25/50・学習率1e-4を維持する案。新v1.2.0学習環境は未検証。
5. native12/初期R0同入力logits-hidden-RNG-action一致→3相手両色を含むGPU疎通→7200秒学習→資源20。
6. 候補1つを探索前に固定し、新探索160（20seed×2相手×両色×2方式）→別45seedの追試360。
   両相手で正2SE・片側Student p<=.025、色別負2SE禁止。候補すり替え/旧標本合算なし。
7. 新版実ZIP7を全回収して、採択ZIP/不採用候補と理由/研究結果/引き継ぎを成果物にする。

全て設計案で、native合格・seed予約・live枠照合・予算発効前にはPOSTしない。
期限2026-11-14 02:57:41.860551 UTC、GPU累計22h/保持16GiB、CPU新3＋旧不明2を保持する。
NR1はnative0/8の未実行枝で、性能不採用と記載しない。現在R0も追加学習候補も状況認識の機能自体は既存。
