# 現在地・再開手順

更新: 2026-11-14 JST（Claude Code引継ぎ）。

**2026-11-14 18:18 JST（09:18 UTC）にClaude Codeが引継ぎ確認。元期限11/14 02:57:41 UTCと17h票の準備開始最終時刻11/13 09:57:41 UTCは経過済みで、G1探索160は起動していない（POST0）。** `handoff_status.py --verify-local`はpassed/issues0、`admission.py`はlaunch_ready=false・selected=unchanged_R0。提出選択は同一R0 `submissions/learnerr0_v120_20261112_ready.zip`（SHA62b9283d…ee13を再確認）。ただしDesktopのコピーは今回見当たらない。旧494/495監視プロセスは稼働なし（state最終poll 11/13 14:13 UTC）。次の研究は新しい期限・予算の設定から始め、旧票の期限を取り直さない。

**2026-12-04 22時台 JST 週間リセット前の4本並列調査（新しい対戦0・POST0、ユーザーがサブエージェントの並列をこの数時間だけ承認）**: ユーザー「後数時間で週間リセットされちゃうんで、この際多くのトークンを必要とするやってみたら面白い作業や調査があればやりたい」。次の4本を並列で実行中で、各dirの result.md が出たら親が統合・commitする。(A) S3系統が公開の1秒相手・BMRに弱い機構と、G2Hへ載せる修正案 `experiments/2026-12-04_s3-weakness-diagnostic/`、(B) NNの乱択を自然実験と見なし、乱択のまま残る次元（射撃閾値・射撃間隔・待機中の支援機・標的・回避）の効果を推定 `experiments/2026-12-04_random-trial-mining/`、(C) 全機・全次元を規則で決める候補FR1の試作と手元検査 `experiments/2026-12-04_full-rule-prototype/`、(D) 公開成績と手元判定の対応づけ・レーティングの動き方 `experiments/2026-12-04_public-local-calibration/`。**L1H探索の準備は21:45に中断**（判定式の流用 `2026-12-04_l1h-design/judge.py`・`test_judge.py`、探索dir `2026-12-05_l1h-exploration/` はcommitしておらず、seed監査は未完了・POST0）。セッションが止まった場合は、各dirの途中の記録を読んで、足りない分を単一モデルで続ける。

**2026-12-04 22時台 JST 公開パッチ回収（L2／Q1、21:37 JSTまで）・提出枠は案B（①L2→G2H）へ（ユーザー判断）**: [結果](../experiments/2026-12-04_public-compare-l2q1-patch/result.md)。L2 1639.44（25勝27敗1分・53戦、①に戻した後の+10戦で2勝7敗1分）、Q1 1641.48（59勝66敗3分・128戦、+15戦で7勝8敗）。全件error0。ユーザー「最初のG2H LBが出たら案Bに変えます」→ 投稿はユーザー。次のパッチ回収で原票がG2H・Q1か確かめ、G2Hが30戦で同じ期間のQ1と比べる（1秒ごとの相手を主に）。

**2026-12-04 20:22 JST G2H実ZIP7合格・提出用ZIPをsubmissions/とDesktopへ複製**: [結果](../experiments/2026-12-04_g2h-zip7/result.md)。`learnerr0_g2h_v120_20261204_experimental.zip`（SHA a5a5dace…4e2c、4,629,901bytes/28flat）。7戦error0、1手最大.609秒/RSS 1.08GB、規則全行合格（G2H差し替え1,319行）。提出枠の案（ユーザー判断）：案A（推奨）①L2 ②Q1のまま、L1H対Q1を先に測る／案B ①L2→G2Hで公開比較。次はL1H対Q1（[設計案](../experiments/2026-12-04_l1h-design/design.md)）の実装差分・seed監査・凍結。

**2026-12-04 19時台 JST G2独立追試720完了・追試 `superior`、最終 `superior`（G2H通過）→ G2H実ZIP7へ**: [結果](../experiments/2026-12-04_g2-confirmation/result.md)。720戦全回収・Host独立検査合格（defence-ai1206〜、再試行0）。M +.0892（SE .0167、t 5.33）、下限+.0553、歯止め全成立（速攻型 +.143 t5.52、B26・A25 −.007〈探索の−.038は再現せず〉、H対S3G +.108、赤 +.115、青 +.063）、差し替え163行/試合、守り役の高度の中央値11,809m、1手最大1.097秒。回収の途切れ2件（confirmation_5・18、`lastRunTime` の食い違い）は原票を退避し同じ版を取り直してbytes一致を照合（再POST 0）。注意：HS3・HK2はS3と同じ型、土台S3GはS3の系統（公開で1秒相手に2勝14敗）。次はG2H実ZIP7（seed 28246001〜007）→提出枠の案（ユーザー判断）。並行：[L1H対Q1の設計案](../experiments/2026-12-04_l1h-design/design.md)（未固定）。

**2026-12-04 09:10 JST G2探索540完了・判定 `superior`（探索通過）→ 独立追試720へ**: [結果](../experiments/2026-12-04_g2-exploration/result.md)。540戦全回収・Host独立検査合格（失敗0、再試行1＝先頭jobのserial 2、採用はserial 1 defence-ai1190）。M +.0660（SE .0222、t 2.98）、下限+.0207、歯止め全成立（速攻型 +.124 t3.80、B26・A25 −.038 t−1.90〈基準−2SEに近い〉、H対S3G +.100、赤 +.082、青 +.050）、差し替え160行/試合、180秒以降の守り役の高度の中央値11,812m（土台2,249m）、1手最大.999秒。速攻型の相手への勝ちは120戦で45→69。注意：HS3・HK2はS3と同じ型で、公開でS3を負かす型の相手は含まない。土台S3GはS3の系統。次は独立追試720（`experiments/2026-12-04_g2-confirmation`、seed 28243001〜/28244001〜）。

**2026-12-04 00:48 JST G2探索の先頭jobを再試行（serial 2）：手元の監視がメモリ不足で止められた間の無応答による**: 12/04 00時台にClaude Codeがメモリ不足でcontroller・見張り・待機を停止（Kaggle側のdefence-ai1190〈serial 1〉は実行を継続）。ユーザーの「再開して」で00:47にcontrollerを再開したところ、serial 1の最後のログ受信（00:35:01）から300秒を超えていたため、既存の規則（300秒無応答→同条件で再アップロード）どおり、同じ条件で serial 2 をPOSTした（再試行枠2のうち1を使用）。serial 1 はその後もログが届いており、両方を監視中。採用は「全回収・検査に合格した最も早いserial」で得点では選ばない（control.py）ので、判定の条件は変わらない。無応答はKaggle側ではなく手元の監視の停止によるもの。

**2026-12-03 23:49 JST V2完了・判定 `guard_no_help`／G2探索540を凍結・起動（先頭job exploration_0 は defence-ai1190 として受付）**: [V2結果](../experiments/2026-12-03_v2-screen/result.md)。336戦全回収・Host独立検査合格（再試行0、1手最大1.137秒）。速攻型の相手HS3・HK2は2つとも公開の1秒相手と矛盾しない（S1a・Q1の勝率.33／.42、護衛が落ちる時刻495／447秒、S1a−R0 t2.47／2.27）。守り B1 L1−Q1 −.014、B2 S3G−S3 −.034、B3 S3−Q1 +.034 はどれも unclear。固定の規則で G2 の組は**土台S3G・候補G2H・相手HS3＋HK2**（`g2_config.json`）。注意：HS3・HK2はS3そのものなので、公開でS3を負かす型（V1のBMR）は入っていない。G2探索（[dir](../experiments/2026-12-04_g2-exploration/README.md)、judge SHA 52f4919f…、release.json 67ファイル）：controller（`python3 -B control.py`）が先頭job合格（候補20試合で差し替え40行/試合以上・180秒以降の守り役の高度の中央値10,000m以上）後に残り14jobを最大5並列。回収の停止は `tools/recovery_stall_watch.py` でも見張る。期限12/08 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`superior`／`noninferior`→追試720、`stop_G2`→次の案）。止まっていたら同コマンドで再開。

**2026-12-03 21時台 JST ユーザー決定：提出枠を案A（①S3→L2、2枠は ①L2 ②Q1）**。投稿はユーザー。次のパッチ回収で原票がL2・Q1になったかを確かめる（L2は12/03 02:10時点で1643.35・43戦）。README の現在地を12/03へ更新（S3の段、V1の結果、V2・G2Hの位置づけ）。

**2026-12-03 21時 JST 公開パッチ回収（S3／Q1、19:23 JSTまで、S3投稿後の2回目）**: [結果](../experiments/2026-12-03_public-compare-s3-patch-2/result.md)。S3 1507.86（2勝11敗・13戦、+5戦で1勝4敗）、Q1 1638.23（52勝58敗3分・113戦、+5戦で3勝2敗）。S3投稿以降の同じ期間はS3 2勝11敗・Q1 4勝5敗1分（p≈.16）。掲載明細の1秒ごとの相手はS3 通算2勝14敗（Q1 .400）。S3は30戦未満で判定保留。提出枠の案（ユーザー判断）：案A（推奨）①S3→L2に戻して①L2 ②Q1、案B S3を30戦まで残す。V2は screen_6〜10 実行中（完了は約1時の見込み）、その後G2Hを凍結・起動。

**2026-12-03 19時台 JST 次の案G2H（守り役を高度12,000mに保つ）を設計・実装・手元検査（未凍結・POST0）、V2の完了待ち**: [設計](../experiments/2026-12-03_g2-design/design.md)・[実装](../experiments/2026-12-03_g2-source/README.md)・[探索dir](../experiments/2026-12-04_g2-exploration/README.md)。G2H＝L1の守り役は自機MWSが無い間、pitchをS3(a)と同じ高度12,000m保持の指令に（1因子）。候補ZIP2つ：G2H（土台S3G＝V2の腕）・L1H（土台L1）。手元検査：3つの旗の組で各15,792通り一致・変異12種検出・旗offでS3 adapterと完全一致・実deployで差し替え280件が出力へ届く。Host検査器 `g2_verify`（L2の切り替え時刻を引数にした `l2_verify`・`s3_verify` を含む）：S3探索の実記録12試合で元の検査器と同じ結果、V2の実記録（S3G・L1各4試合）が通り、違反26種を拒否。判定J2（[judge.py](../experiments/2026-12-03_g2-design/judge.py)、検査114項目）：M＝.64×速攻型の相手での差＋.36×B26・A25での差、探索30 unit（540戦）→追試40 unit（720戦）、仕組みの確認＝差し替え40行/試合以上・180秒以降の守り役の高度の中央値10,000m以上（土台は2,497m）。seed 2824xxxx（147個）を288,238ファイル・ZIP内9,045項目で監査・予約。**土台・候補・速攻型の相手は、V2の完了後に `decide_config.py`（design.md 3章の規則、V2の結果を見る前に固定）で決め**、`build.py`→`make_plan.py`→`JUDGE_SHA256` 固定→`test_projection.py`→`release.json`→`control.py` で凍結・起動する（S3G/G2H・L1/L1H の両方の組で試しの組み立てと手元検査に合格済み）。参考の診断：V1の対BMRでS3の突破役が連続して落とされる（喪失2.08/試合、Q1は0.67、[V1結果](../experiments/2026-12-03_v1-screen/result.md)）。

**2026-12-03 18:42 JST V1完了・判定 `proxy_inconsistent`（BenchMark系統は公開の1秒相手の代わりにならない）／V2先頭job合格・残り11jobを実行中**: [V1結果](../experiments/2026-12-03_v1-screen/result.md)。432戦全回収・検査合格（defence-ai1166〜1177、再試行0、1手最大.864秒）。公開の並び（S1a＞R0 等）はどの相手でも再現せず、勝率は全体.79（いちばん強いBMAでも.64、公開は.36）。参考：BMR（設定の乱択）にだけS3がQ1より悪い（−.172、t −3.29、S3のこちらの戦闘機が多く落ちる）。V2の先頭job screen_0（defence-ai1178）は28戦全回収・Host独立検査に合格（467原票・15.1MB）、controllerが screen_1〜5 を起動済み（残り6jobは空き次第）。完了は `all_cases_completion.json` → `python3 -B analyze.py`（`experiments/2026-12-03_v2-screen`）。**守りの診断**（[guard_trace.py](../experiments/2026-12-03_guard-diagnostic/guard_trace.py)、判断に使わない）：相手の突破役は高度約12,000mでこちらの護衛へ来るが、守り役（L1・S3G）は高度約2,000mで、突破役が護衛の60km以内に入ったときに23〜53km離れており、突破役へ撃つのは1試合0〜2発。護衛はその約45秒後に落ちる。守り役の無い腕では、こちらの航跡に突破役が映る前に護衛が落ちる。→ 次の案 **G2H（守り役の高度12,000m保持、S3(a)と同じ指令）** を `experiments/2026-12-03_g2-source` で実装中（未凍結・POST0）。土台（S3G か L1）と判定（公開と合う相手.64＋B26/A25 .36）はV2の結果で固定する。

**2026-12-03 14時 JST V1先頭job合格・BenchMark系統は弱すぎると判明→次の案V2（S3を「公開と合う相手」にする較正＋守りの選び直し）を設計・判定式固定（未凍結・POST0）**: V1の先頭job screen_0（defence-ai1166）は36戦全回収・Host独立検査に合格（560原票・18.4MB、Notebook 5,809秒）。controllerが残り11jobを最大5並列で処理中（screen_1〜5起動済み）。先頭jobの36戦（診断のみ）で、6腕は配布BenchMark系統3種に34勝1分1敗。公開の1秒相手（勝率.36）を再現しない。[診断](../experiments/2026-12-03_strong-1s-diagnostic/README.md)：公開の1秒相手との試合の型は、手元ではS3を相手にした試合（Q2対S3の420戦：勝率.364、負けたとき残るこちらの戦闘機2.03、勝ちの時刻579秒）に近い（公開：.359、2.00、561秒）。[V2設計](../experiments/2026-12-03_v2-design/design.md)（judge SHA 5785b7f2…、初回POST前・データ0件の時点でC3を「S1a−R0の向き」だけに改めた）：7腕（R0・S1a・Q1・E1・S3・L1・S3G＝S3の `GUARD_AFTER_S` を0.0）×速攻型の相手2種（HS3＝S3の提出ZIP、HK2＝その `STRIKERS` を2）×12 seed×両色＝336戦。較正（水準.20〜.55・護衛が落ちる時刻の中央値400〜560秒・S1a＞R0）がそろった相手で、L1−Q1・S3G−S3（守り）とS3−Q1を測る。実行dir `experiments/2026-12-03_v2-screen`：14:05 JST に凍結済み（seed 28232001〜012 を282,774ファイル・ZIP内8,872項目で監査・予約、手元の検査6項目合格、release.json 37ファイル、新しい相手の検査は2つのNNが入った実記録12戦でも確認）。**V1の screen_11 の受付の後に、待機スクリプトが `python3 -B control.py` を自動で起動する**（Kaggleの同時5枠とslug番号の衝突を避けるため。V1が失敗で止まった場合は起動しない）。止まっていたら同コマンドで再開。期限12/06 23:59 JST。V1は固定どおり完了・判定する（完了は`all_cases_completion.json`→`python3 -B analyze.py`）。提出枠は①S3 ②Q1のまま。

**2026-12-03 公開パッチ回収（S3／Q1、11:24 JSTまで）・次の案V1（1秒ごとの相手で測り直す）を設計**: [回収](../experiments/2026-12-03_public-compare-s3-patch/result.md)・[V1設計](../experiments/2026-12-03_v1-design/design.md)・[実行dir](../experiments/2026-12-03_v1-screen/README.md)。S3 1500.95（1勝7敗・8戦、掲載明細の1秒ごとの相手に0勝6敗）、Q1 1639.98（49勝56敗3分・108戦）。**診断**：公開の約64%は1秒ごとに行動する相手（配布の提出サンプル MyAgent＝BenchMark の系統と自作のルールベース）で、そこへの勝率は S1a以降 .32〜.40 のまま動いていない（E1 .200、S3 0/6）。手元の判定の相手B26・A25はR0と同じ型の3秒ごとの学習Agent（ほぼ一様な乱択）で、公開でこの型にはすでに .50〜.76 勝っている。手元の判定は公開の負けの主な相手を測っていない。**V1**：凍結済みの6腕（R0・S1a・Q1・E1・S3は公開に出した提出ZIPそのもの、L1は候補ZIP）を、配布BenchMarkを設定だけ変えた1秒ごとの相手3種（BMF＝配布のまま、BMR＝Random、BMA＝常に前進）と、12 seed×両色で戦わせる（432戦、新しいAgentのコードは0）。判断（judge SHA ad4f287c…68da）：(A) 公開の並び（S1a＞R0、Q1≧E1、Q1≧S3）を再現するか、(B) L1（開始からの守り）とS3が1秒相手に効くか。再現すれば以後の判定に1秒相手を入れ、公開の割合（64:36）で重みづける。**12/03 11:53 JST 凍結・起動**：seed 28231001〜012（282,128ファイル・ZIP内8,798項目で衝突0、予約）、手元の検査6項目合格（6腕が凍結bytesに一致、公開に出した5腕は提出ZIPのSHAまで再現、相手3種の設定）、先頭job screen_0 は defence-ai1166 として受付。controller（`python3 -B control.py`、`experiments/2026-12-03_v1-screen`）が先頭jobの全回収・Host独立検査の合格後に残り11jobを最大5並列。期限12/05 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`。止まっていたら同コマンドで再開（POST済みは再POSTしない）。回収の停止は `tools/recovery_stall_watch.py` でも見張る。

**2026-12-03 公開パッチ回収（L2／Q1、02:10 JSTまで）・S3を投稿（ユーザー）・S3の公開初回値**: [結果](../experiments/2026-12-03_public-compare-s3/result.md)。S3初回値 1435.49（戦数・入れ替えた枠は未照合、投稿直後の値は判定に使わない）。L2 1643.35（23勝20敗・43戦、+10戦で5勝5敗）、Q1 1636.27（48勝53敗2分・103戦、+10戦で0勝9敗1分）、差+7.1（L2がはじめて上回る）。同じ期間の勝ちはL2 5・Q1 0（p≈.016）。S3と組む残り1枠は案A ②Q1（前回の案）／案B ②L2（直近の公開で上）で、ユーザー判断。次のパッチ回収で原票の組を確かめ、S3が30戦たまったら同じ期間の相手枠と比べる。

**2026-12-02 19:12 JST S3実ZIP7合格・提出用ZIPをsubmissions/とDesktopへ複製**: [結果](../experiments/2026-12-02_s3-zip7/result.md)。`learnerr0_s3_v120_20261202_experimental.zip`（SHA f8150fcb…2880、4,623,024bytes/27flat）。7戦error0、1手最大.647秒/RSS 1.07GB、規則全行合格（S3高度保持1,293行）。提出枠の案（ユーザー判断）：①L2→S3に替え、2枠を①S3 ②Q1にする（S3ははじめて探索・追試ともsuperior、Q1は93戦の保険）。投稿後、S3が30戦たまったらパッチ回収で同じ期間のQ1と比べる。次は次の改善案の診断・設計（凍結12/15まで改善を続ける）。

**2026-12-02 18:41 JST S3実ZIP7を凍結・起動（先頭job actual_ZIP_0 は defence-ai1164 として受付）**: [設計・合否](../experiments/2026-12-02_s3-zip7/design.md)。提出用ZIP `experiments/2026-12-02_s3-zip7/learnerr0_s3_v120_20261202_candidate.zip`（SHA f8150fcb…2880、4,623,024bytes/27flat、Git対象外。Q2提出ZIPとの差は s1_adapter・s1_arm と s3_reference の追加）。s3_source.zipは探索・追試とbytes一致。7条件、seed 28226001〜007、1戦→6戦、期限12/06 23:59 JST。手元検査 test_projection・test_analyze（26項目）合格、release.json 61ファイル。完了は`all_cases_completion.json`→`python3 -B analyze.py`→合格なら`python3 -B export.py`→①L2→S3の案（ユーザー判断）。止まっていたら`python3 -B control.py`。最初の起動は終了済みkernelの記録（`terminal_cache.json`）を写し忘れて空き枠の確認が約25分かかる状態だったので、POST前に止めて追試dirの記録を写して再開した（POST・凍結commitの前、条件は不変）。

**2026-12-02 18:28 JST S3独立追試720完了・追試 `superior`、最終 `superior`（S3通過）→ S3実ZIP7へ**: [結果](../experiments/2026-12-02_s3-confirmation/result.md)。720戦全回収・検査合格・再試行0・回収の停止0（defence-ai1144〜1163。途中の空き容量による起動停止はPOST前で、ユーザーが容量を空けて再開）。M +.0337（SE .0108、t 3.13）、下限+.0121、歯止め全成立（B26 +.012、A25 +.019〈探索の−.023は再現せず〉、H対Q2 +.052 t2.86、赤 +.024、青 +.043 t3.27）、高度保持157.5行/試合、180秒以降の突破役の高度の中央値11,762m、例外0、1手最大.976秒。勝ちの終了時刻は約65秒早く（B26 570→504秒）、命中率は下がり（K −.066）、勝ちはB26・A25とも+6。次はS3実ZIP7（seed 28226001〜007、Q2実ZIP7の作法）→合格なら①L2→S3の案（ユーザー判断）。手元の原票の削除（`experiments/2026-12-02_local-prune`、dry run合格・63,600ファイル2.51GB）はユーザーの指示待ちで未実行。

**2026-12-02 公開同時比較パッチ回収（L2／Q1、10:05 JSTまで、①をE1→L2へ戻した後の初回）**: [結果](../experiments/2026-12-02_public-compare-l2-reslot/result.md)。原票がL2・Q1になり、ユーザーの決定どおり①L2 ②Q1と確認（L2は以前の投稿を戻したもので record が続く）。L2 1625.98（18勝15敗・33戦、11/30 01:48から+5戦で5勝0敗）、Q1 1649.41（48勝44敗1分・93戦、+5戦で3勝2敗）、差−23.4。掲載明細はL2 10勝0敗（1秒相手3勝0敗）。戻した後の試合が少なく判定保留。

**2026-12-02 08:02 JST S3追試 先頭job合格（defence-ai1144）**: 36戦全回収（631原票・22.1MB）・Host独立検査合格（全規則の例外0）。高度保持154.3行/試合（基準40）、180秒以降の突破役の高度の中央値11,773m（基準10,000m）、1手最大.843秒、RSS 1.08GB、Notebook 7,737秒。controllerが残り19jobを最大5並列で自動処理中。空き容量は12.1〜12.8GiBで揺れている（起動時の確認12GiB、足りなければ起動前で止まり post_error.json）。

**2026-12-02 05:40 JST S3探索540完了・判定 `superior`（探索通過）→ 独立追試720を凍結・起動**: [結果](../experiments/2026-12-01_s3-exploration/result.md) / [追試dir](../experiments/2026-12-02_s3-confirmation/README.md)。540戦全回収・検査合格・再試行0・回収の停止0。M +.0371（SE .0138、t 2.69）、下限+.0093、歯止め全成立（B26 +.026、A25 −.023、H対Q2 +.073 t3.52、赤 +.009、青 +.065）、高度保持158.6行/試合、180秒以降の突破役の高度の中央値11,763m、例外0、1手最大.904秒。勝ちの終了時刻が約70秒早まり（B26 568.5→489秒）、命中率は下がった（K −.057）。追試は探索dirと同一コード・同一凍結ZIP、違うのは stage.py・clock.json（12/09 23:59 JST）・README・plan。seed 28223001〜/28224001〜。controller（`python3 -B control.py`）が先頭job合格後に残り19jobを最大5並列。先頭job confirmation_0 は defence-ai1144 として 12/02 05:46 JST に受付。回収の停止は `tools/recovery_stall_watch.py` でも見張る。空きは約12.7GiB（起動時の確認12GiB）。完了は`all_cases_completion.json`→`python3 -B analyze.py`（最終＝探索と追試の弱いほう。`superior`／`noninferior`→S3実ZIP7［seed 28226001〜007］→①L2→S3の案、`stop_S3`→次の案）。

**2026-12-02 公開同時比較パッチ回収（E1／Q1、01:54 JSTまで、E1が30戦到達）**: [結果](../experiments/2026-12-02_public-compare-e1-patch-4/result.md)。E1 1579.04（14勝19敗・33戦）、Q1 1644.09（45勝42敗1分・88戦）、差−65.1。同じ期間（11/30 07:36以降25戦ずつ）はE1 10勝15敗・Q1 12勝12敗1分（約−0.7SE、p≈.34）。掲載明細の1秒相手（累計60件ずつ）はE1 6勝22敗2分・Q1 17勝23敗（p≈.06、前回.018から弱まる、診断のみ）。E1は下回る向きだがはっきりしない。案A（推奨）：枠①E1 ②Q1のまま、S3が実ZIP7まで通れば①をS3へ。案B：①E1→L2。ユーザー判断。**ユーザー決定：S3ができるまでは①L2 ②Q1で回す（①E1→L2、投稿はユーザー）。** 次のパッチ回収で原票がL2・Q1か確かめる。S3が実ZIP7まで通れば①をS3へ替える案。

**2026-12-01 22:26 JST S3探索 先頭job合格（defence-ai1129）**: 36戦全回収（631原票・22.3MB）・Host独立検査合格（36戦すべてpassed、全規則の例外0）。S3の24試合で高度保持の差し替え157.5行/試合（最小82、基準40、見込み191.6）、180秒以降の突破役の高度の中央値11,730m（基準10,000m、Q2の腕は約2,200m）。(b)で上限60kmになった行3,089、40km超でも残した相手護衛の航跡82行（うち突破役72）。Q2の腕はs3の記録0・上限60kmの行0。1手最大.685秒、RSS 1.07GB、Notebook 6,900秒。controllerが残り14jobを最大5並列で自動処理中（exploration_1起動）。

**2026-12-01 公開同時比較パッチ回収（E1／Q1、20:48 JSTまで、E1投稿後の5回目）**: [結果](../experiments/2026-12-01_public-compare-e1-patch-3/result.md)。E1 1571.91（12勝16敗・28戦）、Q1 1643.46（41勝41敗1分・83戦）、差−71.6。前回以降はE1・Q1とも1勝4敗、E1投稿後の20戦ずつは8勝ずつで同じ。掲載明細（50件ずつ）の1秒相手との試合はE1 3勝19敗2分・Q1 17勝23敗（片側p≈.018、診断のみ・record とは別集合）。E1は30戦未満で判定保留、枠は①E1 ②Q1のまま。次の回収（E1が30戦以上）でrecordでも下回れば①をQ1の系統へ戻す案。

**2026-12-01 20:25 JST S3（高く速い突破役）を実装し、探索540を凍結・起動（先頭job exploration_0 は defence-ai1129 として受付）**: [実装](../experiments/2026-12-01_s3-source/README.md)・[探索dir](../experiments/2026-12-01_s3-exploration/README.md)。S3＝土台Q2＋(a) S1が介入中の突破役のpitchを高度12,000m保持＋(b) 相手護衛への距離の上限を高度10,000m以上で60km（未満40km）。候補ZIP SHA 2672bacae8…f966（Q2提出ZIPとの差は s1_adapter・s1_arm・s3_reference）、s3_source.zip SHA b1121b07…5d4c。手元検査：adapter 95,424通り一致・変異19種検出・旗offでQ2と一致、Host検査器 `s3_verify` はQ2実記録の変換で合格・違反18種拒否（見込み191.6行/試合）。seed 28221001〜/28222001〜（217個、265,886ファイル・ZIP内8,604項目で監査・予約）。release.json 61ファイル。controller（`python3 -B control.py`）が先頭job合格（規則の全行再計算・例外0、S3の24試合で高度保持40行/試合以上かつ180秒以降の突破役の高度の中央値10,000m以上）後に残り14jobを最大5並列。回収の停止は `tools/recovery_stall_watch.py` でも見張る。期限12/07 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`superior`／`noninferior`→独立追試720［seed 28223001〜/28224001〜］、`stop_S3`→次の案）。止まっていたら同コマンドで再開。

**2026-12-01 次の案S3（高く速い突破役）の診断・設計・判定式を固定（新しい対戦0、POST0）**: [診断](../experiments/2026-12-01_public-opponent-diagnostic/README.md)・[設計（固定）](../experiments/2026-12-01_s3-design/design.md)。**公開明細の step の単位を訂正**：1秒ごとに行動する相手との試合は1 step＝1秒、3秒ごとの相手は1 step＝3秒（11/23のK1診断の「約900秒を越える試合は44勝152敗」は「1秒相手との300〜650秒の試合」で、L1・L2の前提は成り立たない）。公開の試合の約64%が1秒相手で、S1a以降164勝288敗10分（35%）、3秒相手には142勝113敗2分（55%）。1秒相手との試合は護衛の撃ち合いの競争（こちらの護衛が落ちる時刻の中央値460秒、こちらが落とす563秒、600秒を越えれば66勝27敗）。手元の相手B26・A25は3秒ごとで競争をしない。S2の記録の読み直し：高い突破役は60km圏に約65秒早く着き、12kmから40〜60kmで.76〜.80当たるが、S2では遠くから撃ち切って弾が無かった（当時W1・E1なし）。**S3＝土台Q2＋(a) 突破役の介入中のpitchを高度12,000m保持（S2aと同じ指令）＋(b) 相手護衛へ撃てる距離を高度10,000m以上なら60km（未満はE1の40km）**。judge SHA 067d823c…1b97（検査37項目）、仕組みの確認は高度保持40行/試合以上（見込み170〜184）かつ突破役の高度の中央値（180秒以降）10,000m以上（Q2は2,235m）。H＝S3対Q2（Q2提出ZIPを再現）。seed予定 28221001〜/28222001〜（追試28223001〜/28224001〜、実ZIP7 28226001〜007）。期限：探索 12/07 23:59 JST。次：実装（`s3_reference`・adapterの(a)(b)・`s3_verify`・手元検査）→seed監査→探索540の凍結・起動。

**2026-12-01 公開同時比較パッチ回収（E1／Q1、10:17 JSTまで、E1投稿後の2〜4回目）**: [結果](../experiments/2026-12-01_public-compare-e1-patch-2/result.md)。未回収の3組（11/30 20:03・12/01 02:09・10:17）を回収。E1 1578.90（11勝12敗・23戦）、Q1 1653.17（40勝37敗1分・78戦）、差−74.3（前回−122.8、縮小中）。同じ期間（11/30 07:36以降）はE1 7勝8敗・Q1 7勝7敗1分で同じ。掲載明細40件ずつの300 step以上はE1 2勝13敗1分・Q1 15勝17敗（診断のみ、片側p≈.025）。E1は30戦未満で判定保留、枠は①E1 ②Q1のまま。長い試合でのE1の規則（相手護衛へ40km超で撃たない）の影響を次の案の診断で見る。

**2026-12-01 02:00 JST Q2実ZIP7合格・提出用ZIPをsubmissions/とDesktopへ複製**: [結果](../experiments/2026-11-30_q2-zip7/result.md)。`learnerr0_q2_v120_20261130_experimental.zip`（SHA adb786d8…1c36、4,612,191bytes/26flat）。7戦error0、1手最大.641秒/RSS 1.09GB、規則全行合格（Q2差し替え156行）。提出枠の案（ユーザー判断）：①E1 ②Q1のまま、Q2は控え（手元ではQ1・L2・E1・Q2の差はどれもほぼ0）。E1が30戦たまったらパッチ回収でQ1と比べ、明らかに弱いほうがあればQ2へ替える。次は次の改善案の診断・設計（凍結12/15まで改善を続ける）。

**2026-12-01 01時台 JST Q2実ZIP7を凍結・起動**: [設計・合否](../experiments/2026-11-30_q2-zip7/design.md)。提出用ZIP `experiments/2026-11-30_q2-zip7/learnerr0_q2_v120_20261130_candidate.zip`（SHA adb786d8…1c36、4,612,191bytes/26flat、Git対象外。E1提出ZIPとの差は s1_adapter・s1_arm と q2_reference の追加）。q2_source.zipは探索・追試とbytes一致。7条件、seed 28216001〜007、1戦→6戦、期限12/06 23:59 JST。手元検査 test_projection・test_analyze（24項目）合格、release.json 59ファイル。先頭job actual_ZIP_0 は defence-ai1127 として 12/01 01:31 JST に受付。完了は`all_cases_completion.json`→`python3 -B analyze.py`→合格なら`python3 -B export.py`→提出枠の案（ユーザー判断）。止まっていたら`python3 -B control.py`。

**2026-12-01 01:09 JST Q2独立追試720完了・追試 `noninferior`、最終 `noninferior`（Q2通過）→ Q2実ZIP7へ**: [結果](../experiments/2026-11-30_q2-confirmation/result.md)。720戦全回収・検査合格・再試行0・回収の停止0。M −.0033（SE .0066、t −0.49）、下限−.0166、歯止め全成立（B26 −.012、A25 +.005、H対E1 −.003、赤 −.004、青 −.002）、Q2差し替え23.1行/試合、例外0、1手最大1.083秒。発射−.6〜−.8発/試合・命中率+.02（K +.0195 t5.45）だが命中・勝ちの数は増えず、探索と合わせて効果はほぼ0。次はQ2実ZIP7（seed 28216001〜007）。

**2026-11-30 13時台 JST Q2探索540完了・判定 `noninferior`（探索通過）→ 独立追試720を凍結・起動**: [結果](../experiments/2026-11-30_q2-exploration/result.md) / [追試dir](../experiments/2026-11-30_q2-confirmation/README.md)。540戦全回収・検査合格・再試行0（exploration_11は回収が lastRunTime の食い違いで止まり、原票を退避して同じ版を取り直し・照合、再POST0）。M +.0031（SE .0069、t 0.46）、下限−.0107、歯止め全成立（B26 −.005、A25 +.019、H対E1 −.001、赤 −.006、青 +.012）、Q2差し替え24.4行/試合、例外0、1手最大1.188秒。発射−.5〜−.6発/試合・命中+.09〜+.14（K +.018 t4.47）、効果はほぼ0。追試は探索dirと同一コード・同一凍結ZIP、違うのは stage.py・clock.json（12/08 23:59 JST）・README・plan。seed 28213001〜/28214001〜。controller（`python3 -B control.py`）が先頭job合格後に残り19jobを最大5並列。回収の停止は `tools/recovery_stall_watch.py` でも見張る。先頭job confirmation_0 は defence-ai1107 として 11/30 13:34 JST に受付。完了は`all_cases_completion.json`→`python3 -B analyze.py`（最終＝探索と追試の弱いほう。`superior`／`noninferior`→Q2実ZIP7［seed 28216001〜007］、`stop_Q2`→次の案）。

**2026-11-30 公開同時比較パッチ回収（E1／Q1、07:36 JSTまで、E1投稿後の初回）**: [結果](../experiments/2026-11-30_public-compare-e1-patch/result.md)。原票がE1・Q1なので2枠は①E1 ②Q1と確認（投稿時刻未照合）。E1 1519.16（4勝4敗・8戦）、Q1 1642.00（33勝30敗・63戦）、差−122.8。前回以降のQ1は+5戦で3勝2敗。掲載明細の300 step以上はE1 0勝4敗・Q1 5勝5敗。E1は30戦未満で判定保留（投稿直後の揺れの範囲）。

**2026-11-30 06:05 JST Q2探索 先頭job合格（defence-ai1092）**: 36戦全回収（631原票）・Host独立検査合格。Q2差し替え24.2行/試合（Q2の24試合、基準5、見込み19.9〜21.5）、q2_invalid 0、1手最大.711秒、RSS 1.08GB、Notebook 8,121秒。controllerが残り14jobを最大5並列で自動処理中（exploration_1〜5受付済み）。 11/30 12:09 JST に exploration_11 の回収が `lastRunTime` の食い違いで止まった（E1 exploration_4 と同じ）。原票を退避して同じ版を取り直し、退避分75ファイルのbytes一致・snapshotは lastRunTime 以外一致を照合（再POST0）。12:46 JST時点で13/15job合格。

**2026-11-30 Q2（突破役の接近速度の射撃規律）を設計・実装し、探索540を凍結・起動**: [設計（固定）](../experiments/2026-11-30_q2-design/design.md)・[実装](../experiments/2026-11-30_q2-source/README.md)・[探索dir](../experiments/2026-11-30_q2-exploration/README.md)。Q2＝土台E1＋突破役は、相手護衛でない航跡への接近速度が300m/s未満なら target を0（Q1の規則を突破役へ）。judge SHA bb0bc3c6…（検査31項目）、仕組みの確認は差し替え5行/試合以上（E1の記録への見込み19.9行）。候補ZIP SHA abca4d29…（E1提出ZIPとの差は s1_adapter・s1_arm・q2_reference）。手元検査：adapter 27,264通り×2一致・変異7種検出・旗offでE1と一致、Host検査器はE1実記録の変換で合格・違反12種拒否（見込み21.5行/試合）。seed 28211001〜/28212001〜（217個、249,593ファイル・ZIP内8,395項目で衝突0、監査・予約）。release.json 59ファイル。controller（`python3 -B control.py`）が先頭job合格後に残り14jobを最大5並列。期限12/06 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`superior`／`noninferior`→独立追試720［seed 28213001〜/28214001〜］、`stop_Q2`→次の案）。止まっていたら同コマンドで再開。

**2026-11-30 次の案の診断（E1の記録、新しい対戦0）・公開資料の読み取り**: [診断](../experiments/2026-11-30_e1-shot-diagnostic/README.md) / [資料](../experiments/2026-11-30_public-research/README.md)。大会固有の公開資料に上位の手法は無かった。E1探索・追試1,130陣営試合で、護衛でない航跡への突破役の発射は、離れていく航跡で推定命中.000（.36発/試合）、接近300m/s未満で.091（.51発/試合）。Q1が突破役を除いた根拠（8〜12%当たる）は護衛の当たりの混入だった。次の候補 **Q2＝E1＋Q1の規則を突破役にも当てる**（見込み−.9発/試合、失う命中約.05/試合、効果は小さい見込み）。次：Q2の設計・判定式の固定→実装→seed監査→探索540。

**2026-11-30 E1を投稿（ユーザー）・公開初回値**: [記録](../experiments/2026-11-30_public-compare-e1/result.md)。E1 1568.48（戦数・入れ替えた枠は未照合、案どおりなら①E1 ②Q1）。投稿直後の値は判定に使わない。E1が30戦以上たまったらパッチ回収で同じ期間のQ1と比べる。並行して、(1) 大会固有の公開資料（ATLA技術シンポジウム2023〜2025・JAXA年次報告）の読み取り、(2) E1を土台にした次の規則案の診断・設計を進める（max effort の deep research は行わない判断、9/12の調査の案はほぼ手元で試し済みのため）。

**2026-11-30 公開同時比較パッチ回収（L2／Q1、01:48 JSTまで、L2投稿後の3・4回目）**: [結果](../experiments/2026-11-30_public-compare-l2-patch/result.md)。L2 1600.61（13勝15敗・28戦）、Q1 1641.52（30勝28敗・58戦）、差−40.9（前回−72.3）。同じ期間（11/29 10:25→11/30 01:48）はL2 4勝6敗・Q1 3勝7敗、L2投稿以降の20戦ずつではL2 8勝12敗・Q1 9勝11敗でほぼ同じ。掲載明細の300 step以上はL2 4勝12敗（長い試合の負けは減っていない）。L2は30戦まであと2戦で判定保留。E1はまだ未投稿と読む。枠の案は不変（①L2→E1、②Q1、ユーザー判断）。

**2026-11-30 00:26 JST E1実ZIP7合格・提出用ZIPをsubmissions/とDesktopへ複製**: [結果](../experiments/2026-11-29_e1-zip7/result.md)。`learnerr0_e1_v120_20261129_experimental.zip`（SHA e1dc7aa3…2c9c、4,605,776bytes/25flat）。7戦error0、1手最大.865秒/RSS 1.10GB、規則全行合格（E1差し替え591行）。提出枠の案（ユーザー判断）：①L2をE1に替え、2枠をE1とQ1にする（E1はL2＋1規則で手元ではL2以上、L2は公開18戦でQ1を上回る兆候なし）。次は次の改善案の診断・設計（凍結12/15まで改善を続ける）。

**2026-11-30 00時台 JST E1実ZIP7を凍結・起動**: [設計・合否](../experiments/2026-11-29_e1-zip7/design.md)。提出用ZIP `experiments/2026-11-29_e1-zip7/learnerr0_e1_v120_20261129_candidate.zip`（SHA e1dc7aa3…2c9c、4,605,776bytes/25flat、Git対象外。L2提出ZIPとの差は s1_adapter・s1_arm と e1_reference の追加）。e1_source.zipは探索・追試とbytes一致。7条件、seed 28206001〜007、1戦→6戦、期限12/04 23:59 JST。手元検査 test_projection・test_analyze（22項目）合格、release.json 57ファイル。先頭job actual_ZIP_0 は defence-ai1090 として 11/29 23:49 JST に受付。完了は`all_cases_completion.json`→`python3 -B analyze.py`→合格なら`python3 -B export.py`→提出枠の案（ユーザー判断）。止まっていたら`python3 -B control.py`。

**2026-11-29 23:29 JST E1独立追試720完了・追試 `noninferior`、最終 `noninferior`（E1通過）→ E1実ZIP7へ**: [結果](../experiments/2026-11-29_e1-confirmation/result.md)。720戦全回収・検査合格・再試行0・回収の停止0。M +.0045（SE .0027、t 1.66）、下限−.0009、歯止め全成立（B26 −.003、A25 +.004、H対L2 +.009、赤 +.012、青 −.003）、E1差し替え76.2行/試合、例外0、1手最大1.213秒。40km超の相手護衛への発射はL2 .52発/試合→E1 0。探索と追試で色の向きは再現せず、安定しているのは直接対決（H対L2 +.009前後）。次はE1実ZIP7（seed 28206001〜007）。

**2026-11-29 10時台 JST E1探索540完了・判定 `superior`（探索通過）→ 独立追試720を凍結・起動**: [結果](../experiments/2026-11-28_e1-exploration/result.md) / [追試dir](../experiments/2026-11-29_e1-confirmation/README.md)。540戦全回収・検査合格（exploration_4は回収が lastRunTime の食い違いで止まっていたのを、原票を退避して同じ版を取り直し、退避分425原票のbytes一致を照合。再POST0）。M +.0096（SE .0040、t 2.38）、下限+.0015、歯止め全成立（B26 +.007、A25 +.013、H対L2 +.009、赤 −.005、青 +.024）、E1差し替え74.4行/試合、例外0、1手最大1.143秒。40km超の相手護衛への発射はL2 .57発/試合→E1 0、40km以内は+.11発/試合。追試は探索dirと同一コード・同一凍結ZIP、違うのは stage.py・clock.json（12/07 23:59 JST）・README・plan。seed 28203001〜/28204001〜。controller（`python3 -B control.py`）が先頭job合格後に残り19jobを最大5並列。回収の停止は凍結外の `tools/recovery_stall_watch.py` でも見張る。先頭job confirmation_0 は defence-ai1070 として 11/29 10:52 JST に受付。完了は`all_cases_completion.json`→`python3 -B analyze.py`（最終＝探索と追試の弱いほう。`superior`／`noninferior`→E1実ZIP7［seed 28206001〜007］、`stop_E1`→次の案）。

**2026-11-29 公開同時比較パッチ回収（L2／Q1、10:25 JSTまで、L2投稿後の初回）**: [結果](../experiments/2026-11-29_public-compare-l2/result.md)。原票がL2・Q1になったので、ユーザーが①S1aをL2へ替えたと読む（投稿時刻未照合）。L2 1595.67（9勝9敗・18戦）、Q1 1668.00（27勝21敗・48戦）、差−72.3（L2−Q1）。同じ期間（11/28 22:17→11/29 10:25）はL2 4勝6敗・Q1 6勝4敗。掲載明細の300 step以上はL2 6勝11敗1分・Q1 5勝5敗で、L2の狙った長い試合の負けは公開では減っていない。L2は30戦未満で判定保留。

**2026-11-28 次の案E1（相手護衛への遠距離射撃の禁止）を診断・設計・実装し、探索540を凍結・起動**: [診断](../experiments/2026-11-28_escort-shot-diagnostic/README.md)・[設計（固定）](../experiments/2026-11-28_e1-design/design.md)・[実装](../experiments/2026-11-28_e1-source/README.md)・[探索dir](../experiments/2026-11-28_e1-exploration/README.md)。相手護衛は逃げないので、相手護衛への発射は30km以内で.93〜1.00当たり、40〜50kmで.16、50km以上で.006。40km超の発射は1試合0.51発で、まだ弾のある前半（中央値354秒）に撃たれる。E1＝土台L2＋相手護衛と識別できる航跡を狙う行で3次元距離40km超なら target を0（突破役・支援機の両方）。judge SHA bea219ea…（検査31項目）、仕組みの確認は差し替え20行/試合以上（見込み79.7）。候補ZIP SHA 701a6ac9…（L2提出ZIPとの差は s1_adapter・s1_arm・e1_reference）。手元検査：adapter 42,240通り一致・変異6種、Host検査器は実記録変換で合格・違反10種検出。seed 28201001〜/28202001〜（217個、233,076ファイルで監査・予約）。controller（`python3 -B control.py`）が先頭job合格後に残り14jobを最大5並列。期限12/05 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`superior`／`noninferior`→独立追試720［seed 28203001〜/28204001〜］、`stop_E1`→次の案）。

**2026-11-28 公開同時比較パッチ回収（Q1／S1a、11:21 JSTまで、Q1が30戦到達）**: [結果](../experiments/2026-11-28_public-compare-q1-patch-2/result.md)。Q1 1660.76（18勝15敗・33戦）、S1a 1592.57（74勝112敗2分・188戦）、差+68.2。同じ期間（Q1投稿以降）の勝率はQ1 54.5%（33戦）・S1a 30.0%（11/26 09:04以降30戦）、差+24.5pt（約2.0SE）。Q1はS1aを下回らず上回ったので②Q1を残す。提出枠の案（ユーザー判断）：①S1a→L2に替え、2枠をQ1とL2にする。Q1の長い試合（300 step以上）は15勝17敗1分で、L2の狙いは残る。

**2026-11-28 公開同時比較パッチ回収（Q1／S1a、01:54 JSTまで、Q1投稿後の2回目）**: [結果](../experiments/2026-11-28_public-compare-q1-patch/result.md)。Q1 1659.77（15勝13敗・28戦）、S1a 1592.50（72勝109敗2分・183戦）、差+67.3（前回+107.0）。前回以降の同じ期間はQ1 7勝8敗・S1a 5勝10敗。掲載明細の300 step以上は今回Q1 6勝11敗1分・S1a 6勝11敗（長い試合の負け越しは続く）。Q1は30戦まであと2戦で判定保留、S1aを下回る兆候なし。

**2026-11-28 03:11 JST L2実ZIP7合格・提出用ZIPをsubmissions/とDesktopへ複製**: [結果](../experiments/2026-11-28_l2-zip7/result.md)。`learnerr0_l2_v120_20261128_experimental.zip`（SHA 42157d50…97bc4、4,600,358bytes/24flat）。7戦error0、1手最大.700秒/RSS 1.10GB、規則全行合格（L2差し替え10行、630秒より前0）。提出枠の案（ユーザー判断）：①S1aをL2に替えて2枠をQ1とL2にし、同じ期間に比べる（L2＝Q1＋終盤の守りなので、差が長い試合の勝敗に出るかを直接見られる）。次は次の改善案の診断・設計（凍結12/15まで改善を続ける）。

**2026-11-28 02時台 JST L2独立追試720完了・追試 `noninferior`、最終 `noninferior`（L2通過）→ L2実ZIP7を凍結・起動**: [結果](../experiments/2026-11-27_l2-confirmation/result.md) / [実ZIP7](../experiments/2026-11-28_l2-zip7/design.md)。720戦全回収・検査合格・再試行0。M −.0029（SE .0022）、下限−.0072、歯止め全成立、守りが働く88試合で差し替え24.8行・90秒の戻り+29.9km、切り替え前の一致。手元ではQ1とほぼ同じ試合（Gの240組で勝敗が変わったのは2組）。提出用ZIP `experiments/2026-11-28_l2-zip7/learnerr0_l2_v120_20261128_candidate.zip`（SHA 42157d50…、4,600,358bytes/24flat、Q1提出ZIPとの差は s1_adapter・s1_arm・l1_reference・l2_reference）。seed 28196001〜007、1戦→6戦、期限12/02 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`→合格なら`python3 -B export.py`→公開比較・提出枠の候補（ユーザー判断）。止まっていたら`python3 -B control.py`。

**2026-11-27 13時台 JST L2探索540完了・判定 `noninferior`（探索通過）→ 独立追試720を凍結・起動**: [結果](../experiments/2026-11-27_l2-exploration/result.md) / [追試dir](../experiments/2026-11-27_l2-confirmation/README.md)。540戦全回収・検査合格（exploration_5は1回再投稿）。M +.0001（SE .0021）、下限−.0041、歯止め全成立、守りが働く試合72で差し替え21.0行・90秒の戻り+28.9km（土台−26.6km）、切り替え前の一致（差し替え0・Gの組の食い違い0）。630秒より前は土台と同じ試合（Gの180組で得点が違ったのは8組、Hの90組中85組で2色の和がちょうど1.0）なので、手元の効果はほぼ0で、ぶれも小さい。追試は探索dirと同一コード・同一凍結ZIP、違うのは stage.py・clock.json（12/06 23:59 JST）・README・plan。seed 28193001〜/28194001〜。controller（`python3 -B control.py`）が先頭job合格後に残り19jobを最大5並列。完了は`all_cases_completion.json`→`python3 -B analyze.py`（最終＝探索と追試の弱いほう。`superior`／`noninferior`→L2実ZIP7［seed 28196001〜007］、`stop_L2`→次の案）。

**2026-11-27 07:48 JST L2探索：exploration_5 がKaggle側の1手の遅れ（3.0005秒、通常0.17秒）で失敗→同条件で再投稿（defence-ai1023）・controller再開**: 公式の3秒を越えた手を `fight.py` が乱択で置き換え、計測probeのJSON化で落ちた。t=27秒までQ1と同一の記録で、L2の規則とは無関係。コード・seed・制限は不変、再試行枠2のうち1を使用（[記録](../experiments/2026-11-27_l2-exploration/retry_exploration_5.json)）。受理は exploration_0〜4（5/15）、Gの組の切り替え前の食い違い0。controller（pid は `live/state.json`）が残りを最大5並列で処理中。止まっていたら `python3 -B control.py`。

**2026-11-27 02:25 JST L2探索540を凍結・起動（先頭job defence-ai1017 受付済み）**: [実装](../experiments/2026-11-27_l2-source/README.md)・[探索dir](../experiments/2026-11-27_l2-exploration/README.md)。候補ZIP SHA baaa58f0…（Q1提出ZIPとの差は s1_adapter・s1_arm・l1_reference〈L1と同一bytes〉・l2_reference）。手元検査：adapterは630秒より前はQ1 adapter、以降はL1 adapterと266,112通り一致・時刻の変異6種検出、Host検査器は実記録（Q1・L1）の変換で合格・違反20種検出。seed 28191001〜/28192001〜（217個、216,675ファイルで監査・予約）。release.json 55ファイル。controller（`python3 -B control.py`）が先頭job合格（規則の全行再計算・例外0・630秒より前の差し替え0・Gの組の切り替え前の一致）後に残り14jobを最大5並列。期限12/04 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`superior`／`noninferior`→独立追試720［seed 28193001〜/28194001〜］、`stop_L2`→次の案）。止まっていたら同コマンドで再開。

**2026-11-27 公開同時比較パッチ回収（Q1／S1a、01:32 JSTまで、Q1投稿後の初回）**: [結果](../experiments/2026-11-27_public-compare-q1-patch/result.md)。Q1 1709.91（8勝5敗・13戦）、S1a 1602.92（67勝99敗2分・168戦）、差+107.0。掲載明細の300 step以上はQ1 9勝4敗・S1a 3勝12敗1分。Q1は30戦未満で判定保留。

**2026-11-26 L2の設計・判定式を固定（新対戦0、POST0）**: [設計](../experiments/2026-11-26_l2-design/design.md)（judge SHA 26fdaac8…3fc8、検査53項目）。L2＝土台Q1＋L1の規則（bytes不変）を試合の時刻630秒以降だけ使う。630秒は「公開の約1,050秒以上の負けの95%以上で守り役が着く中で、いちばん遅い時刻」（間に合う95.5%、手元の攻めが届く前の勝ち7.9%、L1は100%）。「最初の相手護衛への発射の後」は手元の負けの52%で起きないので取らない。切り替え前は土台と同じ試合（G 420組で例外0）なので、630秒より前に終わる約74%の試合は差0。判定はL1と同じ式（探索540→追試720→実ZIP7、noninferior以上）＋仕組みの確認（守りが働く試合で差し替え8行以上、630秒からの90秒で守りの位置へ10km以上近づく）＋切り替え前の一致。次：実装（`experiments/2026-11-27_l2-source`、l2_reference・旗GUARD_AFTER_S・l2_verify・手元検査）→seed 2819xxxx監査→凍結→探索540（期限12/04）。

**2026-11-26 L1の攻めの遅れの診断（新対戦0）・実行データのRelease退避**: [診断](../experiments/2026-11-26_l1-diagnostic/README.md)。Q1勝ち→L1負けの16組では、相手護衛への最初の発射が中央値+228秒遅れ、9組でL1の突破役が一度も撃てなかった（Q1は16組とも突破役が撃って勝ち）。支援機の相手護衛への発射も半減（53→25行）。開始から1機を後ろに留めると突破役の援護が減る。次の案L2の候補：守りを攻めが届いた後（自軍の最初の相手護衛への発射の後、中央値約525秒、または一定時刻の後）に限る。Q1探索・追試・実ZIP7・L1探索の原票等を非公開Release `runs-2026-11-26`（2ZIP、1.16GB、取り直し照合済み、手元は保持）へ退避（[台帳](../experiments/2026-11-26_run-archive/README.md)）。

**2026-11-26 22:02 JST L1探索540完了・判定 `stop_L1`（L1打ち切り）**: [結果](../experiments/2026-11-26_l1-exploration/result.md)。540戦全回収・検査合格・再試行0。M −.0247（t −2.12）、下限−.0482（基準−0.02に届かず）、歯止めは5つとも成立（B26 −.040、H対Q1 −.031）。仕組みは働いた（差し替え79.6行/試合、守りの位置への最寄り距離の中央値112km→14.5km、負け試合の相手の命中率.35〜.40→.28〜.30）が、攻めが遅れた（Q1勝ち→L1負け16組・逆8組、勝ちの終了時刻+20〜30秒）。追試・実ZIP7は行わない。提出は①S1a ②Q1のまま。次：攻めを減らさない終盤の守り（例：突破役が撃墜・撃ち切りの後だけ守る）を、L1の記録で攻めの遅れを診断してから設計。

**2026-11-26 13:46 JST L1探索 先頭job合格（defence-ai1002）**: 36戦全回収（631原票・24.9MB）・Host独立検査合格（36戦の規則検査すべてpassed）。L1差し替え85.4行/試合（基準10）、300秒以降の守りの位置への最寄り距離の中央値15.3km（基準30km、Q1は105.5km）、30km以内83%。l1_invalid・boundary 0（全規則の例外0）、守り役の入れ替わり22回/24試合。1手最大1.98秒（3秒内、いつもの.6〜1.1秒より長い）、RSS 1.09GB、Notebook 8,013秒。得点（診断のみ）：G Q1 .702・L1 .701、H L1対Q1 .554。controllerが残り14jobを最大5並列で自動処理中。

**2026-11-26 L1探索540を凍結・起動（土台Q1）**: [設計（固定）](../experiments/2026-11-25_l1-design/design.md)・[実装](../experiments/2026-11-26_l1-source/README.md)・[探索dir](../experiments/2026-11-26_l1-exploration/README.md)。L1＝Q1＋弾のある支援機のうち自軍護衛＋(40km,0)に最も近い1機（守り役）は、そこから15km超ならturnをそこへ向ける（D2担当・自機MWS中は変えない）。judge SHA 841c2527…（検査38項目）、仕組みの確認は差し替え10行/試合以上と300秒以降の最寄り距離の中央値30km以下（土台107km）。seed 28181001〜/28182001〜（217個、209,819ファイルで監査・予約）。手元検査：deploy 16,632通り×2・変異10種検出、実記録の検査器照合（違反12種拒否、見込み150行/試合）、projection合格、release.json 54ファイル。controller（`python3 -B control.py`）が先頭job exploration_0 合格後に残り14jobを最大5並列。期限12/02 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`superior`／`noninferior`→独立追試720［seed 28183001〜/28184001〜］、`stop_L1`→次の案）。止まっていたら同コマンドで再開。

**2026-11-26 提出枠②をW2→Q1へ入れ替え（ユーザー投稿）・Q1の公開初回値**: [記録](../experiments/2026-11-26_public-compare-q1/result.md)。Q1の最初のLB 1709.73（戦数未照合、投稿直後の値は±100程度揺れるので判定に使わない）。②をQ1にする根拠は手元の探索・追試（W2に対しnoninferior）。Q1が30戦以上たまったらパッチ回収で同期間のS1aと比べる。

**2026-11-26 公開同時比較パッチ回収（W2／S1a、09:04 JSTまで、W2投稿後の3回目）**: [結果](../experiments/2026-11-26_public-compare-w2-patch/result.md)。W2 1625.06（11勝17敗・28戦）、S1a 1605.24（65勝91敗2分・158戦）、差+19.8（前回+26.1）。前回以降の10戦はW2 2勝8敗・S1a 1勝9敗（両方とも負け越し）。掲載明細の長い試合（≥300 step、5回分50件）はW2・S1aとも12勝26敗。W2は30戦まであと2戦で判定保留、下回る兆候なし。

**2026-11-25 22時 JST 次の案L1（自軍護衛の前方に1機を留める）の設計案（新対戦0、未固定・POST0）**: [設計案](../experiments/2026-11-25_l1-design/design.md)。L1＝土台Q1＋弾のある支援機のうち「自軍護衛＋(40km,0)」に最も近い1機（守り役）は、そこから15km超ならturnをそこへ向ける（D2担当・自機MWS中は変えない、target・pitchは不変、開始から常時）。根拠：脅威は護衛の前方±60°から来る（30〜60kmで97%）、突破役は相手護衛を中央値31kmで撃つ、負け577の36%は最後の120秒に弾のある支援機なし。代償：勝ちの決め手は突破役だけ78.5%・支援機だけ6.0%。G1（R0土台・護衛の周り10km、−.059）との違いを3章に記録。手元に長い試合を起こす相手は無い（実ZIP7最長876秒）ので、判定はQ1と同じ探索540（noninferior以上）＋仕組みの確認2つ（差し替え10行/試合以上、300秒以降の守りの位置への最寄り距離の中央値30km以下。土台は95〜116km）で、長い試合の効果は公開で確かめる。次：実装（l1_reference・adapter・l1_verify・手元検査）→judge.py→seed 2818xxxx監査→凍結→探索540。

**2026-11-25 公開同時比較パッチ回収（W2／S1a、08:50 JSTまで、W2投稿後の2回目）**: [結果](../experiments/2026-11-25_public-compare-w2-patch/result.md)。W2 1634.33（9勝9敗・18戦）、S1a 1608.24（64勝82敗2分・148戦）、差+26.1（前回+69.5）。前回以降の10戦はW2 3勝7敗・S1a 4勝5敗1分。W2の掲載明細の長い試合（≥300 step、3回分30件）は8勝14敗で、長い試合で負け越す型は続く。W2は30戦未満で判定保留。

**2026-11-25 14:15 JST Q1実ZIP7合格・提出用ZIPをsubmissions/とDesktopへ複製**: [結果](../experiments/2026-11-25_q1-zip7/result.md)。`learnerr0_q1_v120_20261125_experimental.zip`（SHA 5a4cd865…00a1、4,589,913bytes/22flat）。7戦error0、1手最大.609秒/RSS 1.09GB、規則全行合格（Q1差し替え448行）。提出枠の案（ユーザー判断）：②W2→Q1（W2の公開30戦を待つ案Aか、すぐ替える案B）。

**2026-11-25 14時 JST 次の案の診断：負け試合で自軍護衛の周りに誰もいない（新対戦0）**: [診断](../experiments/2026-11-25_late-defense-diagnostic/README.md)。2,520陣営試合。支援機は時間とともに前へ出る（護衛から最寄り85km→208km（600〜900秒）、x≈+98km、残弾2）。600秒以上の負け233のうち65%は最後の180秒に護衛近くの相手を一度も観測せず、弾のある支援機が護衛60km以内にいたのは11%。勝ち試合でも5〜7%。戻すのでは間に合わない（200km≈11分）ので、1機を護衛の前方に留める守りを設計する。手元は900秒以上が約4%なので、規則を絞るか長い試合の相手を加えるかを設計で決める。

**2026-11-25 13:43 JST Q1実ZIP7を起動（先頭job defence-ai1000 受付済み）**: [設計・合否](../experiments/2026-11-25_q1-zip7/design.md)。提出用ZIP `experiments/2026-11-25_q1-zip7/learnerr0_q1_v120_20261125_candidate.zip`（SHA 5a4cd865…、4,589,913bytes/22flat、Git対象外。W2提出ZIPとの差は s1_adapter/s1_arm と q1_reference の追加）。q1_source.zipは探索・追試とbytes一致。7条件、seed 28176001〜007、1戦→6戦、期限11/28 23:59 JST。手元検査 test_projection・test_analyze（17項目）合格、release.json 52ファイル。完了は`all_cases_completion.json`→`python3 -B analyze.py`→合格なら`python3 -B export.py`→公開比較・提出枠の候補（ユーザー判断）。止まっていたら`python3 -B control.py`で再開。

**2026-11-25 13:30 JST Q1独立追試720完了・追試 `noninferior`、最終 `noninferior`（Q1通過）→ Q1実ZIP7へ**: [結果](../experiments/2026-11-24_q1-confirmation/result.md)。720戦全回収・検査合格・再試行0。M +.0034（t0.46）、下限−.0116、歯止め全成立（B26 +.009、A25 −.007、H対W2 +.006）、Q1差し替え65.4行/試合、例外0、1手最大1.034秒。発射−1.9発/試合、命中率+.03〜.04（K +.0365 t9.36）、勝ちの数はほぼ同じ（A25 −4）。長い試合は少なく効果は手元で見えない。次はQ1実ZIP7（seed 28176001〜007）。

**2026-11-25 03:05 JST Q1追試 先頭job合格（defence-ai980）**: 36戦全回収（631原票・25.5MB）・Host独立検査合格（36戦・36規則検査すべてpassed）。Q1差し替え83.6行/試合（Q1の24試合、基準15、最小15、探索の先頭jobは61.2）、うちD2担当37.6・離れていく航跡40.9・自機MWS中6.9、護衛で残した48.1行/試合。invalid・boundary 0（全規則）、1手最大.625秒、RSS 1.09GB、Notebook 5,342秒。controllerが残り19jobを最大5並列で自動処理中（confirmation_1受付待ち）。

**2026-11-25 01時台 JST Q1探索540完了・判定 `noninferior`（探索通過）→ 独立追試720を凍結・起動**: [結果](../experiments/2026-11-24_q1-exploration/result.md) / [追試dir](../experiments/2026-11-24_q1-confirmation/README.md)。540戦全回収・検査合格・再試行0。M +.0063（t0.66）、下限−.0129、歯止め全成立（B26 +.021、A25 −.006、H対W2 +.005）、Q1差し替え61.6行/試合、例外0、1手最大1.166秒。発射−1.5発/試合、命中率+.03（K +.0253 t5.09）、勝ちの数は同じ。追試は探索dirと同一コード・同一凍結ZIP（46ファイルをcmp）、違うのは stage.py（confirmation、60unit、20job）・clock.json（12/01 23:59 JST）・README・plan だけ。seed 28173001〜/28174001〜。controller（`python3 -B control.py`）が先頭job confirmation_0 合格後に残り19jobを最大5並列、約14時間。完了は`all_cases_completion.json`→`python3 -B analyze.py`（最終＝探索と追試の弱いほう。`superior`／`noninferior`→Q1実ZIP7［seed 28176001〜007］、`stop_Q1`→次の案）。止まっていたら同コマンドで再開。

**2026-11-24 19:15 公開同時比較パッチ回収（W2／S1a、W2投稿後の初回）**: [結果](../experiments/2026-11-24_public-compare-w2-patch/result.md)。W2 1677.16（6勝2敗・8戦）、S1a 1607.70（60勝77敗1分・138戦）、差+69.5。前回以降のS1aは+5戦で2勝3敗。W2の掲載明細の長い試合（≥300 step）は5勝3敗（D2期は8勝12敗）。W2は30戦未満で判定保留、下回る兆候なし。

**2026-11-24 18時 JST 回避の診断（新対戦0）**: [診断](../experiments/2026-11-24_evasion-diagnostic/README.md)。自機MWS中のNNの旋回・pitch（ほぼ一様な乱択）ごとの撃墜率は .30〜.41 で一貫した傾向なし。撃墜はMWSから10秒以内が多く（短い区間.54）、決まった回避の規則は候補から外す。手元の試験では300 step以上の試合が約6%（公開は52%・44勝152敗）で、公開の負け方が手元の測り方にほとんど入らない。次の案は「長い試合の終盤の守り」か「長い試合が起きる相手を手元の試験に加える」方向で設計する。

**2026-11-24 17:29 JST Q1探索 先頭job合格（defence-ai965）**: 36戦全回収（631原票）・Host独立検査合格。Q1差し替え61.2行/試合（基準15、見込み59.9〜65.5）、うちD2担当19.5・離れていく航跡28.8・自機MWS中6.1、護衛で残した42.7行/試合。q1_invalid・boundary 0、1手最大.932秒、RSS 1.08GB。1job約2.55時間（Notebook 9,183秒）なので残り14jobは最大5並列で約8時間。controller（pid 88552）が自動処理中。

**2026-11-24 15時 JST Q1探索540を凍結・起動（土台W2）**: [設計（固定）](../experiments/2026-11-24_q1-design/design.md)・[実装](../experiments/2026-11-24_q1-source/README.md)・[探索dir](../experiments/2026-11-24_q1-exploration/README.md)。Q1＝W2＋支援機は、護衛でない航跡への接近速度（3次元）が300m/s未満なら target を0（D2担当でも）。根拠：支援機のその区分の弾は命中.000〜.002（4,195発）、40km未満でも.020対.254。護衛の航跡は遅くても.35当たるので例外。見込み差し替え59.9行/試合・直後の弾2.4発/試合。judge SHA 9af41679…（検査31項目）、仕組みの確認15行/試合。seed 28171001〜/28172001〜（217個、193,641ファイルで監査・予約）。手元検査：deploy 8,480通り×2・変異6種検出、実記録の検査器照合（違反8種拒否、見込み65.5行/試合）、projection合格、release.json 53ファイル。controller（`python3 -B control.py`）が先頭job exploration_0 合格後に残り14jobを最大5並列。期限11/29 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`superior`／`noninferior`→独立追試720［seed 28173001〜/28174001〜］、`stop_Q1`→次の案）。止まっていたら同コマンドで再開。

**2026-11-24 13:50 JST 提出枠②をD2→W2へ入れ替え（ユーザー投稿）**: [記録](../experiments/2026-11-24_public-compare-w2/result.md)。公開2枠は①S1a ②W2。W2が30戦以上たまったらパッチ回収で同期間のS1aと比べる。

**2026-11-24 公開同時比較パッチ回収（D2／S1a、ユーザーが②をW1→D2へ入れ替え後の初回）**: [結果](../experiments/2026-11-24_public-compare-patch/result.md)。D2 1619.94（8勝9敗1分・18戦）、S1a 1612.82（58勝74敗1分・133戦）、差+7.1。同期間の勝率はD2 44.4%・S1a 66.7%（S1aは前回以降+15戦、−1.3SE）。D2は30戦未満で判定保留。掲載明細のD2長い試合（≥300step）8勝12敗はW2の狙いと同じ型。②をD2→W2へ替える時期はユーザー判断。

**2026-11-24 12時 JST 次の案の診断（新対戦0）・実行データのRelease退避**: [診断](../experiments/2026-11-24_shot-diagnostic/README.md)。既存1,624陣営試合・20,309発で、試合の命中数を発射ごとの命中確率の和とみなした推定：支援機が「離れていく／接近300m/s未満」の航跡へ撃った弾はほぼ当たらない（.000〜.011、担当の有無によらず）、1試合2.65発。突破役は.301、支援機は.081。次の案の候補 Q1＝土台W2＋支援機は接近300m/s未満の航跡へ撃たない（設計・判定式・seed監査はこれから）。N1/W2の回収原票・凍結ZIP・W2提出ZIPを非公開Release `runs-2026-11-24`（2ZIP、1.14GB、取り直し照合済み、手元は保持）へ退避（[台帳](../experiments/2026-11-24_run-archive/README.md)）。

**2026-11-24 11時 JST W2実ZIP7合格・提出用ZIPをsubmissions/とDesktopへ複製**: [結果](../experiments/2026-11-24_w2-zip7/result.md)。`learnerr0_w2_v120_20261124_experimental.zip`（SHA dd6683f4…05ec、4,583,799bytes/21flat）。7戦error0、1手最大.638秒/RSS 1.10GB、規則全行合格。提出枠の案：①S1a ②W2（いまのW1から入れ替え、ユーザー判断）。次は次の案の診断・設計（発射時の距離・高度と命中率、既存記録のみ）。

**2026-11-24 10時台 JST W2実ZIP7を起動（先頭job defence-ai963 受付済み）**: [設計・合否](../experiments/2026-11-24_w2-zip7/design.md)。提出用ZIP `experiments/2026-11-24_w2-zip7/learnerr0_w2_v120_20261124_candidate.zip`（SHA dd6683f4…、4,583,799bytes/21flat、Git対象外。D2提出ZIPとの差は s1_adapter/s1_arm と n1_reference（旗off）・w2_reference の追加）。7条件、seed 28166001〜007、1戦→6戦、期限11/27 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`→合格なら`python3 -B export.py`→公開比較・提出枠の候補（ユーザー判断）。止まっていたら`python3 -B control.py`で再開。

**2026-11-24 10時台 JST W2独立追試720完了・追試 `noninferior`、最終 `noninferior`（W2通過）**: [結果](../experiments/2026-11-23_w2-confirmation/result.md)。720戦全回収・検査合格・再試行0。M +.0065（t1.32）、下限−.0034、歯止め全成立（H対D2 +.015）、温存16.7行/試合、1手最大1.135秒。次はW2実ZIP7（seed 28166001〜007）。

**2026-11-23 21時台 JST W2独立追試720を凍結・起動**: [追試dir](../experiments/2026-11-23_w2-confirmation/README.md)。探索dirと同一コード・同一凍結ZIP（cmpで確認）、違うのは stage.py（confirmation、60unit、20job）・clock.json（11/30 23:59 JST）・README・plan だけ。seed 28163001〜/28164001〜。controller（`python3 -B control.py`）が先頭job confirmation_0 合格後に残り19jobを最大5並列、約13時間。完了は`all_cases_completion.json`→`python3 -B analyze.py`（最終＝探索と追試の弱いほう。`superior`／`noninferior`→W2実ZIP7［seed 28166001〜007］、`stop_W2`→次の案）。止まっていたら同コマンドで再開。

**2026-11-23 21時台 JST W2探索540完了・判定 `noninferior`（探索通過）→ 独立追試720へ**: [結果](../experiments/2026-11-23_w2-exploration/result.md)。540戦全回収・検査合格・再試行0。M +.0040（t0.58）、下限−.0100、歯止め全成立、温存17.2行/試合、例外0、1手最大1.157秒。手元の得点はほぼ不変（見込みどおり）、発射−0.9発/試合。次は独立追試720（seed 28163001〜/28164001〜）。

**2026-11-23 10時台 JST W2探索540を凍結・起動（土台D2）**: [設計（固定）](../experiments/2026-11-23_w2-design/design.md)・[探索dir](../experiments/2026-11-23_w2-exploration/README.md)。judge SHA 4563f34c…、release.json で全51ファイルを固定、test_projection合格（D2・W2Dが候補ZIPと一致、相手D2は提出用ZIPと同一bytes）。controller（`python3 -B control.py`）が先頭job exploration_0 の全回収・検査（W2の24試合で温存5行/試合以上）後に残り14jobを最大5並列。期限11/28 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`superior`／`noninferior`→独立追試720［seed 28163001〜/28164001〜］、`stop_W2`→次の案）。止まっていたら同コマンドで再開（POST済みは再POSTしない）。

**2026-11-23 10時台 JST N1探索540完了・判定 `stop_N1`（N1打ち切り）**: [結果](../experiments/2026-11-23_n1-exploration/result.md)。540戦全回収・検査合格・再試行0。M −.0468（t −3.06）、下限−.0776、歯止めA25 −.112（t −3.64）・Red・Blueが不成立。仕組みは働いた（保持420行/試合、300秒の支援機高度8,911m）が、高い支援機は遠くから多く撃って当たらず（発射11.7→16.4/試合、命中率.216→.118）、撃たれやすくもなった。analyze.pyの照合パスは全job回収後・初回analyze前に直しrelease.jsonにamendmentを記録。追試は行わない。次：W2を土台D2で凍結・探索540起動。

**2026-11-23 07:47 公開同時比較パッチ回収（W1／S1a、W1が30戦到達）**: [結果](../experiments/2026-11-23_public-compare-patch/result.md)。W1 1602.97（13勝23敗2分・38戦）、S1a 1593.74（48勝69敗1分・118戦）、差+9.2（前回+14.0）。同期間はW1 2勝8敗・S1a 6勝4敗、W1投稿以降の勝率はW1 34.2%・S1a 40.0%（−0.5SE）。差は判定できる大きさではなく、W1がS1aを明らかに下回るとも上回るとも言えない。①S1a維持、②W1→D2の入れ替えを妨げる材料なし（ユーザー判断）。

**2026-11-23 07時台 JST W2の実装・探索の準備（土台D2版）・N1の判定スクリプトの不具合（POST前の照合で止まる側）**: [W2 source](../experiments/2026-11-23_w2-source/README.md)（手元検査合格）/ [W2探索dir](../experiments/2026-11-23_w2-exploration/README.md)（土台D2版、seed 2816xxxx 217個を監査・予約、判定式 `experiments/2026-11-23_w2-design/judge.py` 検査31項目、実記録での検査器の照合に合格、見込み17.4行/試合）。未凍結・POST0。N1が `stop_N1` ならこの版で凍結→起動、通過なら土台N1で作り直す。
- **N1の `analyze.py` の不具合**：判定式の照合が `experiments/2026-11-21_d2-design/judge.py`（D2の判定式）のSHAを、N1の判定式のSHA（bbdc2ffa…）と比べているので、N1完了時に照合で止まる（呼ぶ判定式はN1のもので正しい。誤った判定は出ない）。release.jsonがanalyze.pyのSHAを固定しており、今直すと残りjobの起動が止まるので、**全15jobの起動後・analyze実行前に、照合のパスだけ `2026-11-22_n1-design/judge.py` に直し、release.jsonにamendmentを記録する**。

**2026-11-23 06時台 JST 次の案W2（支援機の弾温存）の設計案（新対戦0、未固定）**: [診断](../experiments/2026-11-23_k1-diagnostic/README.md) / [設計案](../experiments/2026-11-23_w2-design/design.md)。公開明細380試合（v1.2.0期）で約900秒を越える試合は44勝152敗（短い試合は67勝74敗）。手元の長い試合では自軍の残弾が22→10（300秒）→5（600秒）→1（900秒）で、D2の迎撃担当が出た行の37%（300〜600秒）・86%（600秒以降）で担当機の弾が0。W2＝突破役でない機体はD2の担当でない間、残弾2発以下なら護衛でも侵入航跡でもない航跡へ撃たない（W1の支援機版）。見込み20.8行/試合。土台はN1の最終判定（noninferior以上→N1、stop→D2）。位置取り（候補2）は記録に根拠が無く保留。次：W2の実装・手元検査・seed監査（土台の旗だけ後で決める）。

**2026-11-23 06時 JST R1 GPU学習完了・判定 `stop_R1`（R1打ち切り）**: [結果](../experiments/2026-11-23_r1-train/result.md)。serial 3（defence-ai913）を全回収・検査。保留分 P −2.6e-6（t −0.94）、KL 0.0004/手（下限0.005に届かず）で関門7-2の1・2が不成立、評価の対戦は行わない。学習率1e-5・616更新（2 epoch目は事前の時間打ち切りで100更新目まで）ではほぼ一様な乱択から動かず、動いた向きも保留分で良くなっていない。GPU消費は計約5.6時間。N1探索540は5/15job合格、controller（pid 55920）が残りを自動処理中。完了は`all_cases_completion.json`→`python3 -B analyze.py`。次の規則案は支援機の既定の位置取り（診断の候補2）をN1判定と並行して設計。D2の提出（②W1→D2）はユーザー判断。

**2026-11-23 00時40分 JST 更新**: N1探索の先頭job（defence-ai909）実行中。R1は (a) CPU通し確認に合格し、(b) GPU学習 `gpu_train_0` を serial 1・2 の2本で実行中（[dir](../experiments/2026-11-23_r1-train/README.md)、serial 2 は30秒進捗行つき）。完了は`all_cases_completion.json`→`python3 -B gate.py`（設計7-2：`evaluate`ならR1探索540の準備、`stop_R1`なら打ち切り）。止まっていたら`python3 -B control.py`（再試行枠は使い切り）。D2の提出（②W1→D2）はユーザー判断。

**2026-11-23 00時台 JST 実行中の2本（再開手順）**:
- N1探索540（[dir](../experiments/2026-11-23_n1-exploration/README.md)、土台D2、judge SHA bbdc2ffa…、seed 28151001〜/28152001〜を167,916ファイルで監査・予約）：先頭job POST前。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`superior`／`noninferior`→追試720、`stop_N1`→次の案）。止まっていたら`python3 -B control.py`。judgeは初版が土台W1のままだったのを、POST前の手元検査で見つけてD2へ直した（式・閾値は不変）。
- R1 (a) CPU通し確認（[dir](../experiments/2026-11-23_r1-train/README.md)）：Kaggle CPUで train_r1 を32試合・1 epoch通し、出来た重みを提出Policyとして読込。合格・時間を見てGPU学習（b）のjobを作る（[設計7章](../experiments/2026-11-21_gpu-retrain/design.md)で設定・関門・予算を固定済み）。
- R1一致検査：完了（[結果](../experiments/2026-11-23_r1-kaggle-check/result.md)、Intel記録は全行bit一致、AMD記録はCPU機種の丸め差と特定し条件を書き直し）。

**2026-11-23 D2実ZIP7合格・提出用ZIPをsubmissions/とDesktopへ複製**: [結果](../experiments/2026-11-22_d2-zip7/result.md)。`learnerr0_d2_v120_20261122_experimental.zip`（SHA 6e06408b…83a7、4,571,494bytes/19flat）。7戦error0、1手最大.680秒/RSS 1.08GB、規則全行合格。提出枠の案：①S1a ②W1→D2（ユーザー判断、W1の公開比較は28戦で保留）。次はN1探索540（seed監査→凍結→起動）。

**2026-11-22 23時台 JST 実行中の3本（再開手順）**:
- D2実ZIP7（[dir](../experiments/2026-11-22_d2-zip7/README.md)、提出用ZIP `learnerr0_d2_v120_20261122_candidate.zip` SHA 6e06408b…83a7、19flat）：先頭1戦合格、残り6戦実行中。完了は`all_cases_completion.json`→`python3 -B analyze.py`→合格なら`python3 -B export.py`。止まっていたら`python3 -B control.py`。
- R1一致検査（[dir](../experiments/2026-11-23_r1-kaggle-check/README.md)）：非公開Dataset `masahirotatsuta/defence-ai-r1-data` を作成済み（ready、2ZIPをKaggleが展開）。Kaggle CPUで全member SHA・B=1のNN出力SHA一致・バッチのlog π一致を検査中。合格したらGPU学習の判定式・予算を固定。
- N1（[設計・判定式固定](../experiments/2026-11-22_n1-design/design.md)、土台D2、judge SHA d909be67…）：実装・手元検査済み（[source](../experiments/2026-11-22_n1-source/)、[探索dir](../experiments/2026-11-23_n1-exploration/README.md)）。残り：D2実ZIP7合格→`python3 -B seed_audit.py`（新seed 2815xxxx）→`python3 -B build.py`→`python3 -B make_plan.py`→`test_local.py`・`test_check_local.py`・`test_projection.py`→release.json→`python3 -B control.py`。

**2026-11-22 22時 JST D2独立追試720完了・追試 `superior`、最終 `noninferior`（D2通過）**: [結果](../experiments/2026-11-21_d2-confirmation/result.md)。720戦すべて合格・再試行0。M +.0175（t2.31）、下限+.0023、歯止め全成立（H対W1 +.025、Red +.032、Blue +.003）、D2で増えた担当8.57行/試合、例外0。1手最大1.007秒/RSS 1.10GB。次はD2実ZIP7→合格なら提出枠②をW1→D2に替える案（ユーザー判断、W1の公開比較と合わせて）。N1の土台はD2に決定（通過した案を土台にする先例どおり）。

**2026-11-22 20時 公開同時比較パッチ回収（W1／S1a）**: [結果](../experiments/2026-11-22_public-compare-patch/result.md)。W1 1599.79（11勝15敗2分・28戦）、S1a 1585.75（42勝65敗1分・108戦）、差+14.0（前回+47.4から縮小）。前回以降の同期間はW1 6勝8敗1分・S1a 5勝10敗。W1は30戦未満で判定保留、下回る兆候なし。

**2026-11-22 R1データをGitHub Releaseへ・次の規則案N1の設計案**: R1の学習データ（4,981試合、ZIP 2つ・計2.44GB）を非公開Release `r1-data-v1` へ上げ、取り直してSHAを照合（[台帳](../experiments/2026-11-22_r1-data/README.md)）。次の規則案 [N1設計案](../experiments/2026-11-22_n1-design/design.md)（未固定）：突破役以外の機体のpitchだけを、自機MWSが無い間、高度9,000m保持に差し替える（S2の高度保持の部品を流用）。土台はD2追試の最終判定で決める。D2独立追試720は実行中（defence-ai885〜）。

**2026-11-22 R1の実装開始・R0のNNはほぼ一様な乱択と判明（新しい対戦0）**: [データ台帳と診断](../experiments/2026-11-22_r1-data/README.md) / [支援機の飛び方の診断](../experiments/2026-11-22_n1-diagnostic/README.md)。記録した入力をR0のNNに通すと、turn・pitch・target・射撃設定のどれもエントロピーが最大値の97〜99.7%で、提出の方策（確率どおりに乱択）は**ほぼ一様な乱択**だった。これまで効いた規則（S1・P1・W1）は乱択を目的のある選択に置き換えたものと読める。乱択のまま残る最大の部分は「侵入航跡が無い支援機」（全行の約6割）で、開始2分で高度約2.2kmへ下がり、自軍護衛から離れて前へ進む（600秒で約230km）。次の規則案の候補：支援機の既定の高度保持・位置取り。R1は台帳（4,981試合、SHA照合・規則の上書き成分つき）、学習コード（優位度の基準をseedをまたいだ同じ腕・相手・色の平均に変更、同じ試合の重複を除外）、手元の小さな検査まで。次はZIP化→非公開Dataset・Release→Kaggleでの一致検査→判定式・予算を固定してGPU。

**2026-11-22 09時 JST D2探索540完了・判定 `noninferior`（探索通過）→ 独立追試720を起動**: [結果](../experiments/2026-11-21_d2-exploration/result.md) / [追試dir](../experiments/2026-11-21_d2-confirmation/README.md)。540戦すべて合格・再試行0。M +.0031（t0.32）、95%下限−.0162（≥−0.02で非劣性）、歯止め全成立（B26 −.011、A25 +.012、H対W1 +.006）、D2で増えた担当10.75行/試合、例外0。効果はほぼ0（2機目を迎撃に回して失う仕事と相殺と読む）。追試720は20job、seed 28143001〜/28144001〜、期限11/25 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`（最終＝探索と追試の弱いほう。`superior`／`noninferior`→実ZIP7、`stop_D2`→次の案）。止まっていたら`python3 -B control.py`で再開。並行：R1（オフライン微調整）の実装。

**2026-11-22 06:05 JST D2探索：exploration_2のHost検査が照合の許容で停止→直して再開**: 変換誤差の見積もりの照合が、Hostで再計算した方位の許容差（2e-12）を含めていなかった。許容を2e-12＋1e-14に直し、同じ回収物を再検査して36/36合格。controllerを再開し、10/15job合格・exploration_10受付。[判断ログ](decision_log.md)。完了は`all_cases_completion.json`→`python3 -B analyze.py`。

**2026-11-22 9〜10月の生データをGitHub Releaseへ退避（ユーザー指示）**: [台帳・seed索引](../experiments/2026-11-21_cold-archive/README.md)。Git対象外の9月160・10月52,662ファイル（旧v1.1.0配布ZIP含む、計14.4GiB）を12分割で非公開Release `archive-2026-09`/`archive-2026-10` へ上げ、取り直して全memberのSHAを照合してから手元を削除。空きは33GiB。消したファイルの設定seedは `archived_seed_index.json` に残し、以後のseed監査が自動で読む（10月の338区間はD2監査の既知範囲と一致）。以後は一区切りごとにcommit＋push、大きいデータは2GB未満ZIPでRelease（AGENTS.md）。

**2026-11-21 再学習R1の設計案**: [設計案](../experiments/2026-11-21_gpu-retrain/design.md)（未固定）。過去のオンライン学習は1回で83〜236試合しか使えなかった。手元の探索・追試4,601試合（約2.3GB）にはNNの入力・行動・勝敗が全部残っているので、これを使うオフラインの微調整（勝ちの手を強め負けの手を弱める、R0からの距離に上限）をGPU 1回で行い、W1のmodel.pthだけを差し替えた候補を同じ作法で評価する。ディスク空き13.5GiB（投入チェック12GiB）に注意。次は実装（データ抽出・学習コード・ローカル検査）。

**2026-11-21 GPU再学習を承認（ユーザー）・D2探索540を起動**: [承認票](../experiments/2026-11-21_gpu-retrain/approval.json)。規則側はD2（W1＋通過阻止の担当を侵入航跡ごとに近い順2機）：[設計・判定式](../experiments/2026-11-21_d2-design/design.md)（judge.py SHA 39383b42…）/ [実装](../experiments/2026-11-21_d2-source/) / [探索dir](../experiments/2026-11-21_d2-exploration/README.md)。G＝{W1,D2}×B26/A25×赤青、H＝D2対W1（W1提出ZIPを再現）。seed 217個を191,457ファイル・ZIP内12,819項目で監査・予約（28141001〜）。仕組みの確認はD2で増えた担当2行/試合以上（W1実記録で5.1行）。並行して再学習の設計を `experiments/2026-11-21_gpu-retrain/` に作る。

**2026-11-21 次の案の見積もり（規則改良と再学習、新対戦0）**: [見積もり](../experiments/2026-11-21_next-design/design.md)。公開上位（1位2226、25位以上1900台、82位以上1800台、162位以上1700台）に対しW1は約1626。負けの7割は最初の突破役が中盤（約231秒・中央線付近）の空戦で撃墜された試合で、突破役を守る規則は勝ちを増やすとは言えない（前に味方がいる場面は撃墜↓だが勝率も↓）。規則だけでは1段+15〜30点、上限1700前後と見積もり。1800以上は中盤の空戦（NN）を変える再学習しかないが、過去4案は0勝で確率は低い。推奨：規則側はD2（二重の迎撃）へ、再学習はユーザー判断（GPU承認が要る）。

**2026-11-21 19:02 公開同時比較パッチ回収（W1／S1a）**: [結果](../experiments/2026-11-21_public-compare-patch-2/result.md)。公開2枠はユーザーがP1→W1に入れ替え。W1 1626.50（5勝7敗1分・13戦）、S1a 1579.12（37勝55敗1分・93戦）、差+47.4。同期間はW1 1勝4敗・S1a 0勝5敗。W1は30戦未満で判定保留、下回る兆候なし。

**2026-11-21 公開同時比較パッチ回収（P1／S1a）**: [結果](../experiments/2026-11-21_public-compare-patch/result.md)。P1 1658.37（7勝10敗1分・18戦）、S1a 1575.61（34勝48敗1分・83戦）、差+82.8。同期間（11/20 10:18〜11/21 00:54）はP1 4勝6敗・S1a 3勝7敗。P1は30戦未満で判定保留、下回る兆候なし。

**2026-11-21 W1実ZIP7合格・提出用ZIPをsubmissions/とDesktopへ複製**: [結果](../experiments/2026-11-20_w1-zip7/result.md)。`learnerr0_w1_v120_20261121_experimental.zip`（SHA 54d7eebd…6679、4,565,467bytes/18flat）。7戦error0、1手最大.700秒/RSS1.10GB、P1・W1規則全行合格。提出枠の案：①S1a②W1（P1から入れ替え、ユーザー判断）。次は突破役の撃墜による負けの分析から次の案。

**2026-11-20 23:35 JST W1実ZIP7を起動（先頭job defence-ai868 受付済み）**: [設計・合否](../experiments/2026-11-20_w1-zip7/design.md)。提出用ZIP `experiments/2026-11-20_w1-zip7/learnerr0_w1_v120_20261121_candidate.zip`（SHA 54d7eebd…6679、4,565,467bytes/18flat、Git対象外）。7条件、seed 28136001〜007、1戦→6戦、40〜60分。完了は`all_cases_completion.json`→`python3 -B analyze.py`→合格なら`python3 -B export.py`→提出枠②をP1→W1に替える案。

**2026-11-20 23:3x JST W1独立追試720完了・追試 `superior`、最終 `noninferior`（W1通過）**: [結果](../experiments/2026-11-20_w1-confirmation/result.md)。720戦error0・retry0。M +.0246（t3.44）、下限+.0103、歯止め全成立（A25 +.054 t3.2、H対P1 +.025 t2.95、B26 −.006）、差し替え14.3行/試合。次はW1実ZIP7→合格なら提出枠②をP1→W1に替える案（ユーザー判断）。

**2026-11-20 11:23 JST W1探索540完了・判定 `noninferior`（探索通過）→ 独立追試720を起動**: [結果](../experiments/2026-11-20_w1-exploration/result.md) / [追試dir](../experiments/2026-11-20_w1-confirmation/README.md)。540戦error0・retry0。M +.0112（t1.62）、下限−.0028、歯止め全成立（全部の部分群で正だが小さい）、差し替え13.4行/試合、例外0。1手最大2.075秒は1戦だけの外れ値（Kaggle側の遅れと読む、3秒内）。追試720は20job、新seed 28133001〜/28134001〜、約13時間、期限11/24。完了は`all_cases_completion.json`→`python3 -B analyze.py`。

**2026-11-20 公開P1／S1a同時比較の初期値（ユーザー報告）**: [記録](../experiments/2026-11-20_public-compare-p1/result.md)。P1 1595.79、S1a 1583.99（S1aは11/15からの累積）。戦数未照合のため判定せず、P1投稿以降で各30戦以上たまったらパッチ回収で比べる。

**2026-11-20 W1探索540を起動**: [設計・判定式](../experiments/2026-11-19_w1-design/design.md)（7章で固定、judge.py SHA 2fea700f…）/ [実装・ローカル検査](../experiments/2026-11-20_w1-source/) / [探索dir](../experiments/2026-11-20_w1-exploration/README.md)。W1＝P1＋突破役の弾温存（残り2発以下なら護衛と識別できない航跡へのtargetを0）。G＝{P1,W1}×B26/A25×赤青、H＝W1対P1（P1提出ZIPをKaggle側で再現）。seed 217個を175,360ファイル・ZIP内12,703項目で監査・予約（探索28131001〜/28132001〜）。仕組みの確認はW1の差し替え3行/試合以上（P1実記録での見込み11.0行）。先頭job合格後に残り14jobを最大5並列、約10時間。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`superior`／`noninferior`→追試720、`stop_W1`→次の案）。公開ではP1・S1aの同時比較を、両者30戦以上たまったらパッチ回収で行う。

**2026-11-20 00:52 JST P1実ZIP7合格・提出用ZIPをsubmissions/とDesktopへ複製**: [結果](../experiments/2026-11-20_p1-zip7/result.md)。`learnerr0_p1_v120_20261120_experimental.zip`（SHA 082d7788…b61d、4,560,350bytes/17flat）。7戦error0、1手最大.660秒/RSS1.08GB、P1規則全行合格。提出2枠の案：①S1a②P1（R0と入れ替え、ユーザー判断・投稿もユーザー）。ユーザーが切り替えるまで2枠は①S1a②R0のまま。次はW1（土台P1）の実装・seed監査・探索540。

**2026-11-20 00:15 JST P1実ZIP7を起動（先頭job defence-ai831 受付済み）**: [設計・合否](../experiments/2026-11-20_p1-zip7/design.md)。提出用ZIP `experiments/2026-11-20_p1-zip7/learnerr0_p1_v120_20261120_candidate.zip`（SHA 082d7788…b61d、4,560,350bytes/17flat、Git対象外）。7条件（H4/BenchMark/C0×赤青＋自己対戦）、seed 28126001〜007（予約済み）、1戦→6戦、40〜60分見込み。完了は`all_cases_completion.json`→`python3 -B analyze.py`→合格なら`python3 -B export.py`（submissions/・Desktopへ複製）→提出2枠①S1a②P1の提案。止まっていたら`python3 -B control.py`で再開。

**2026-11-20 00:02 JST P1独立追試720完了・追試 `superior`、最終 `noninferior`（P1通過）**: [結果](../experiments/2026-11-19_p1-confirmation/result.md)。720戦error0・retry0、全20job全回収・独立検査。M +.0258（t2.97）、下限+.0084、歯止め全成立（A25 +.025、Blue +.032で探索の懸念は再現せず）、差し替え23.3行/試合。次はP1実ZIP7→合格なら提出2枠①S1a②P1の提案（ユーザー判断）。W1の土台はP1に決定。

**2026-11-19 次の案W1（突破役の弾温存）を設計（新対戦0）**: [設計](../experiments/2026-11-19_w1-design/design.md)。P1探索で対A25青だけ負けに変わった6組は、突破役が中盤に相手戦闘機へ撃ち切り、護衛40km圏で弾が無かった。全540戦でも突破役の発射の約3/4は戦闘機向け、到達前の弾切れは対A25 P1負けの9/11・引き分け9/15。W1＝突破役は残り2発以下なら護衛と識別できない航跡へのtargetを0にする（撃たない方向だけ）。土台はP1追試の最終判定で決める（通過→P1、stop→S1a）。測り方はP1と同じ（仕組みの確認は差し替え3行/試合以上）。次は追試判定→W1実装（`experiments/2026-11-20_w1-source`）・seed監査→探索540。

**2026-11-19 10:31 JST P1探索540完了・判定 `noninferior`（探索通過）→ 独立追試720を起動**: [結果](../experiments/2026-11-19_p1-exploration/result.md) / [追試dir](../experiments/2026-11-19_p1-confirmation/README.md)。540戦error0・retry0、全15job全回収・独立検査。M +.0164（t1.70、superior未達）、95%下限−.0031（≥−0.02で非劣性）。対S1a直接対決+.045（t2.80、104勝71敗5分）、対B26+.004、対A25−.029（t−1.95、歯止め内だが余裕小）、Red+.040/Blue−.007。差し替え25.1行/試合、評価の例外0。追試720は20job×36戦・新seed28123001〜/28124001〜、先頭job合格後に残り19jobを最大5並列、約13時間、期限11/23 23:59 JST。完了は`all_cases_completion.json`→`python3 -B analyze.py`（最終＝探索と追試の弱いほう。`superior`／`noninferior`→実ZIP7→2枠①S1a②P1の提案、`stop_P1`→次の案）。止まっていたら`python3 -B control.py`で再開。提出の選択は不変。

**2026-11-19 00:02 JST 新しい案P1（通過阻止）を設計・実装し、探索540を起動（先頭job defence-ai796 受付済み）**: [設計・判定式](../experiments/2026-11-19_p1-design/design.md) / [実装・ローカル検査](../experiments/2026-11-19_p1-source/) / [探索dir](../experiments/2026-11-19_p1-exploration/README.md)。F1探索の合法記録の再集計で、S1a同士の勝負は「どちらの突破役が先に相手護衛へ届くか」の競争で、負けた95戦では相手の突破役が約230秒に自陣へ入り支援機の13〜30km横を通るのに、支援機はその航跡を13%の行でしか狙っていなかった。P1＝S1aに「自陣側（x<0）で自軍護衛対象機へ近づく相手機の航跡ごとに最寄りの支援機1機（50km以内）を担当にし、自機MWSが無い間、targetをその航跡に・turnを見越し点へ向ける」を足した1因子。判定はF1と同じ単位・同じM（superior／noninferior／stop_P1）、仕組みの確認は差し替え行がP1の1試合あたり5行以上（Kは不使用）。nativeは行わず先頭job（36戦）の全回収・検査（P1規則の全行再計算・例外0・差し替え5行以上）を関門にした。seed 217個を監査・予約（探索28121001〜/28122001〜）。controller（`python3 -B control.py`）が先頭job合格後に残り14jobを最大5並列、約10時間。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`superior`／`noninferior`→独立追試720［`experiments/2026-11-19_p1-confirmation`］、`stop_P1`→次の案）。提出の選択は不変。

**2026-11-18 22:57 JST F1探索540完了・判定 `stop_F1`（F1打ち切り）**: [結果](../experiments/2026-11-18_f1-exploration/result.md)。540戦error0・retry0、全15job全回収・独立検査。M +.0009（t0.08）、95%下限−.0221（基準−0.02にわずかに届かず）。命中率の差Kは+.0545（t7.7）で、発射は約30%減ったが命中数・勝率は増えなかった。独立追試720は起動しない。controller/監視は終了済み。提出は①S1a②R0のまま。凍結12/15まで改善を続ける（AGENTS.md「期間内は性能改善を止めない」）。次はF1の結果（命中率↑・命中数／勝率→）を踏まえた次の案の設計。レポートは並行。

**2026-11-18 21:09 JST 公開同時比較パッチ回収2**: [結果](../experiments/2026-11-18_public-compare-patch-2/result.md)。S1a 1610.81（48戦・勝率52.1%）、R0 1544.84（43戦・30.2%）、差+66.0（勝率差約2.2SE）。2枠①S1a②R0を維持。F1探索540は実行中。

**2026-11-18 12:24 JST F1 native10合格（`explore`）・探索540を起動（先頭job defence-ai781 受付済み）**: [native結果](../experiments/2026-11-18_f1-native/result.md) / [探索dir](../experiments/2026-11-18_f1-exploration/README.md)。10戦error0、取り消し126回（突破役50・支援機76）、評価の例外0、1手最大0.857秒。探索は15job×36戦、先頭job全回収・検査後に残り14jobを最大5並列、約10時間の見込み。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`superior`／`noninferior`→独立追試720［`experiments/2026-11-18_f1-confirmation` 準備済み、plan未作成］、`stop_F1`→打ち切り）。異常は`live/error.json`/`post_error.json`。止まっていたら同コマンドで再開（POST済みは再POSTしない）。提出の選択は不変。

**2026-11-18 11:31 JST 新しい案F1（射撃規律）を設計・実装し、native10を起動（先頭job defence-ai779 受付済み）**: [設計・判定式](../experiments/2026-11-18_f1-design/design.md) / [実装・ローカル検査](../experiments/2026-11-18_f1-source/) / [native実行dir](../experiments/2026-11-18_f1-native/README.md)。S1aは勝った試合で11.5発撃って2.5発しか当たらず（命中率.244、勝ちの点.773）、外れの多くは味方の弾がすでに向かっている相手戦闘機への重ね撃ち（v1.1.0真値で命中.092、1発目は.296）。F1＝S1aに「相手戦闘機の航跡に味方の誘導弾が飛んでいる間は撃たない（targetを0）、自チーム座標x≥90kmの航跡は相手護衛かもしれないので例外」を足した1因子。判定は1単位＝G4組（対B26/A25、F1−S1a）＋H4戦（F1対S1a、−0.5）の平均Mで、superior（t≥2.015）／noninferior（95%下限≥−0.02）／stop、どちらも命中率の差K>0（t≥2.015）と部分群の歯止めが必要。native10→探索540（45単位、`experiments/2026-11-18_f1-exploration` は準備済み・plan未作成）→独立追試720→実ZIP7→公開でS1aと同時比較。seed 218個を監査・予約。controller（`python3 -B control.py`）が先頭1戦の全回収・検査後に残り9戦を自動処理。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`explore`／`review_required`）。提出枠の提案（ユーザー判断）：評価期間は選んだ2つの高い方で決まるので、F1がnoninferior以上なら2枠を①S1a②F1（R0と入れ替え）。提出の選択は今は不変。

**2026-11-18 創意工夫レポートの骨子を5軸に組み直し**: [骨子](report_outline.md)。説明資料p.5〜6で様式（A4・5ページ以下、個人特定情報なし）と採点（5軸×20点、MLなしで軸1・2、RLなしで軸3が0点）を確認し、章を軸に対応させた。薄いのは軸2（NN本体はサンプル構成）と軸3（新報酬での勝ち実績なし）。次は骨子末尾の「執筆前に埋めるもの」1〜5（既存記録の再集計のみ、新対戦0）→下書きの並べ替え。

**2026-11-18 公開同時比較の判定**: [結果](../experiments/2026-11-18_public-compare-patch/result.md)。両者30戦到達。S1a 1609.24（43戦・勝率53.5%）、R0 1539.48（38戦・28.9%）、差+69.8（勝率差約2.3SE）。S1aはR0を下回らず、最終チェック2枠①S1a②R0を維持。

**2026-11-18 05:19 JST S2探索720完了・判定 `stop_S2`（S2打ち切り）**: [結果](../experiments/2026-11-17_s2-exploration/result.md)。720戦error0・retry0、全20job全回収・独立検査。S1aとの直接対決は4腕とも有意に正ではない（S2a −.035 t−1.32、S2b −.023 t−0.76、S2c −.046 t−1.54、S2d −.041 t−2.48）。高度保持で最初の対護衛発射は早く遠く（35km→75〜90km）なったが、得点は上がらなかった。controller/監視は終了済み。提出候補はS1a／R0のまま。次は手順書6章：最終チェック2枠はS1a対R0の公開比較で決め、残り時間は創意工夫レポートへ（凍結12/15）。新しい案は新しい設計票・新seedが必要。

**2026-11-17 23:38 JST S2探索を再開**: 空き容量不足（起動前チェック12GiB）で新しいjobの起動が止まっていたが、macOS 15.8.3を適用してOS更新スナップショットが消え、空きが21GiBに戻った。exploration_0〜11の12jobは全回収・検査済み。controllerを再開し、exploration_12（defence-ai771）から残り8jobを進めている。記録は[disk_incident](../experiments/2026-11-17_s2-exploration/disk_incident/README.md)。期限は11/20 23:59 JST。

**2026-11-17 公開同時比較パッチ回収（18:39まで）**: [結果](../experiments/2026-11-17_public-compare-patch/result.md)。S1a 1597.61（33戦・勝率52%）、R0 1567.70（28戦・29%）、差+29.9。S1aは30戦到達、R0は未到達で判定保留。

**2026-11-17 17:00 JST S2探索 先頭job合格・残り19jobを起動中**: 先頭job（defence-ai759、36戦error0）はHost検査の照合許容（数値誤差の見積もりのmacOS/Linux差1.17e-15＞1e-15）だけで止まったため、許容を1e-14に直して再検査し合格（[判断ログ](decision_log.md)）。controllerを再開し残り19jobを最大5並列で進行中（2本目defence-ai760）。

**2026-11-17 14:03 JST S2探索720を起動（先頭job defence-ai759 受付済み）**: [実行dir](../experiments/2026-11-17_s2-exploration/README.md)。20job×36戦（G＝s_j×B26/A25×赤青×S1a/S2a〜S2d、H＝{s_j,u_j}×S2a〜S2d×赤青で相手S1a）。先頭job全回収・検査→残り19jobを最大5並列、controller（`python3 -B control.py`、独立セッションで起動）が自動処理。所要は約13時間の見込み。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`A:<腕>`／`B:<腕>`→追試540、`stop_S2`→打ち切り）。異常は`live/error.json` / `post_error.json`。止まっていたら同コマンドで再開（POST済みは再POSTしない）。提出の選択は不変。

**2026-11-17 05:22 JST S2 native18 合格・判定 `explore_4_arms`**: [結果](../experiments/2026-11-17_s2-native/result.md)。18戦error0・再POST0、最大行動.740秒/RSS1.00GiB。高度保持は実際に11,808m（12km腕）・8,824m（9km腕）で飛び、巡航は約516m/s（低高度の基準420m/sの1.23倍）。高度7km以上からの対護衛発射35回の距離中央値68km（基準50km）。前提(i)(ii)とも成立で4腕すべて探索へ。1 seedの得点は診断のみ（高い腕は対S1aで8戦中5敗、遠い発射の成否は未確認）。controller/監視は終了済み。次は手順書の2（探索720の実行dir作成・起動）。提出の選択は不変。

**2026-11-17 03:57 JST S2 native18を起動（先頭job defence-ai757 受付済み）**: [実行dir](../experiments/2026-11-17_s2-native/README.md)。seed 28090001×{S2a,S2b,S2c,S2d}×{B26,S1a}×赤青＋基準S1a×B26×赤青＝18戦。先頭1戦（S2b×相手S1a×赤）→全回収・検査→残り17戦をcontroller（`python3 -B control.py`）が自動処理。相手S1aは提出用ZIPと同一bytesをKaggle側で再現して使う（Hostで再現一致を確認済み、`test_projection.py`）。S2の138 seedを全142,809ファイル・ZIP内12,459項目で衝突なしと確認し予約（`s2_seed_binding.json`）。POST前に、護衛航跡の番号がtarget行動の範囲を超える時刻は差し替えない番人をadapterへ追加し候補を作り直した（設計2章に注記）。完了は`all_cases_completion.json`→`python3 -B analyze.py`（`explore_4_arms` / `explore_S2d_only` / `review_required`）。異常は`live/error.json` / `post_error.json`。止まっていたら同コマンドで再開（POST済みは再POSTしない）。提出の選択は不変。

**2026-11-16 23時 JST S2の設計票を固定・判断部分を実装（新対戦0、POST0）**: [設計・判定式](../experiments/2026-11-16_s2-design/design.md) / [実行手順書](../experiments/2026-11-16_s2-design/runbook.md) / [実装とローカル検査](../experiments/2026-11-16_s2-source/README.md)。
- 診断（既存600戦・実ZIP7・公開550戦の再集計）：公開の相手は350〜600秒で自軍の護衛対象機を落とす。S1aの公開明細30件は、300step以下の試合5勝0敗・350step以上の試合6勝19敗で、負けは372〜588stepに集中。S1aの勝ちは中央値567秒。戦闘機は開始3分で高度2kmへ降りて低く飛び続ける（低高度の速度は中央値423m/s）。配布のBenchMarkは高度12kmを保って中央値546〜615m/sで飛んでいる。高い位置からは約1.8倍遠くから撃てる。NNは撃てる距離でも約半分の時刻で標的を選ばない。
- S2：S1aを土台に、突破役の介入時刻だけpitchを「決めた高度を保つ」指令に差し替える。腕は4つ：S2a＝12,000m保持、S2b＝12,000m保持＋護衛への射撃（発射可能かつRNorm≤0.5のとき20秒に1回だけ射撃3項目を護衛へ向ける）、S2c＝9,000m保持＋護衛への射撃、S2d＝高度はNNのまま＋護衛への射撃（高度の腕が通らなかった場合の備え）。hook追加なし、agent本体はS1aと同一bytes。
- 測り方（固定済み、`judge.py`）：native18（同じ機体で低高度と高高度の速度・発射距離を比べる前提確認つき）→探索720（主指標はS1aとの直接対決、対B26/A25は悪化の歯止め）→独立追試540→実ZIP7→公開枠でS1aと同時比較。
- 次の作業：手順書の1（Source作成・seed監査・native18）。Fableは11/16で使えなくなるので、以後は設計を変えずOpusで進める。提出の選択と最終チェック2枠（S1a／R0）は変更なし。

**2026-11-16 公開同時比較パッチ回収**: [結果](../experiments/2026-11-16_public-compare-patch/result.md)。S1a 1574.48（9勝9敗）、R0再投稿 1547.95（5勝8敗）、差+26.5。両者30戦未満で判定保留。

**2026-11-15 19:14 JST 公開同時比較の初期値（パッチ前・ユーザー報告）**: [記録](../experiments/2026-11-15_public-compare/result.md)。S1a 1673.77、同日投稿R0 1437.98。戦数未照合のため判定せず、各30戦以上でパッチ回収して比較。

**2026-11-15 18:30 JST S1a実ZIP7合格・提出用ZIPをsubmissions/とDesktopへ複製**: [結果](../experiments/2026-11-15_s1a-zip7/result.md)。`learnerr0_s1a_v120_20261115_experimental.zip`（SHA b54bfbec…2943）。7戦error0、3秒/7.5GiB内。R0 ready（SHA62b9283d…ee13）もDesktopへ複製済み。
- 公開比較（ユーザー操作）：S1aと、比較用のR0の新しい投稿（`learnerr0_v120_20261112_ready.zip`の同一bytesで可）を同じ日に投稿し、同じ期間の勝率・点を比べる。既存R0の点は過去の相手で積み上がった値なので直接比べない。数日（各30戦以上）たまったら公開パッチ回収で照合する。
- 最終チェック2枠の推奨：①S1a（`learnerr0_s1a_v120_20261115_experimental.zip`）②R0（`learnerr0_v120_20261112_ready.zip`）。手元では両相手・両色でS1aが有意に上だが、公開の相手は未確認なので、実績のあるR0を保険として残す。公開比較でS1aがR0を明らかに下回った場合だけ、この組を見直す。今後より良い案が通過した場合はR0枠と入れ替えを検討する。

**2026-11-15 17:41 JST S1a実ZIP7を起動（先頭job defence-ai755受付済み）**: [設計・合否](../experiments/2026-11-15_s1a-zip7/design.md) / [実行dir](../experiments/2026-11-15_s1a-zip7/README.md)。提出用ZIP `experiments/2026-11-15_s1a-zip7/learnerr0_s1a_v120_20261115_candidate.zip`（SHA b54bfbec…2943、Git対象外）。2job（1戦→6戦）、40〜60分見込み。controller（`python3 -B control.py`）が全回収・検査まで自動処理。完了は`all_cases_completion.json`→`python3 -B analyze.py`→合格なら`python3 -B export.py`（submissions/とDesktopへ複製、log.md追記）。異常は`live/error.json`/`post_error.json`。合格しても提出選択はR0のまま、公開枠でR0と同時比較（投稿はユーザー）。

**2026-11-15 17:22 JST S1a独立追試360完了・経路A通過**: [結果](../experiments/2026-11-15_s1-confirmation/result.md)。360戦error0、S1a−R0 +.1225±.0275（t4.45）、両相手・両色とも有意に正（青+.1066 t3.01）。勝利R0 100/S1a 142。controller/監視は終了済み。次はS1a候補ZIP（`experiments/2026-11-14_s1-source/S1a_candidate.zip`）の実ZIP7→公開枠でR0と同時比較（投稿はユーザー）。それまで提出はR0。

**2026-11-15 公開パッチ回収**: [結果](../experiments/2026-11-15_public-patch/result.md)。R0 ready 1543.66（前日比−12.28）、16勝22敗、掲載10件は全敗。Rcap 1518.06。標本加算0。

**2026-11-15 10:54 JST S1a独立追試360を起動（先頭job defence-ai710受付済み）**: [設計・判定式](../experiments/2026-11-15_s1-confirmation/design.md) / [実行dir](../experiments/2026-11-15_s1-confirmation/README.md)。45job×8戦、先頭job全回収・検査後に残り44jobを最大5並列、所要6〜7時間見込み。controller（`python3 -B control.py`）が全回収・検査まで自動処理。完了は`all_cases_completion.json`→`python3 -B analyze.py`（経路A＝両色で実ZIP7へ／経路B＝赤だけ版を次候補／打ち切り）。異常は`live/error.json`/`post_error.json`。止まっていたら同コマンドで再開（POST済みは再POSTしない）。どの結果でも提出はR0のまま。

**2026-11-15 05:51 JST S1探索240完了・S1a/S1bとも事前固定条件を通過**: [結果](../experiments/2026-11-15_s1-exploration/result.md)。240戦error0。S1a−R0 +.1183±.0344（t3.44）、S1b +.1182±.0349（t3.39）、勝利R0 49/S1a 66/S1b 66。規則でS1aを追試候補に選択。Blue側は非有意。controller/監視は終了済み。提出はR0のまま。次はS1a独立追試の設計固定（seed28084001〜045は予約済み・未使用、戦数・判定式は未固定）→起動。

**2026-11-15 00:53 JST S1探索240を起動（先頭job defence-ai690受付済み）**: [実行dir](../experiments/2026-11-15_s1-exploration/README.md)。native12と同一bytesの仕組み。controllerが先頭job全回収後に残り19jobを最大5並列で起動し全回収・検査まで自動処理。完了は`all_cases_completion.json`→`python3 -B analyze.py`（設計3章の固定式）。止まっていたら同コマンドで再開。ユーザー指示「寝るので最後までぶっ通しで」により判定・記録まで続行。

**2026-11-15 00:19 JST S1 native12合格**: [結果](../experiments/2026-11-14_s1-native/result.md)。12戦error0、両色で実turn変更・突撃・MWS優先を確認、公式制限内。1seedの得点は診断のみ。次は探索240戦（新seed 28083001〜28083020、20job×12戦、先頭job全回収後に残り、設計3章の固定式で判定）。controller/監視は終了済み。

**2026-11-14 23:32 JST S1 native12を起動（defence-ai689、POST受付済み）**: [実行dir](../experiments/2026-11-14_s1-native/README.md)。S1のAgentはNotebookへ埋め込み（新Source kernel POSTなし）、計測はG1探索と同構造。新seed 66個（native1/探索20/追試45）を全保持ファイル132,323件・ZIP内12,305項目で衝突なしと確認し予約（`seed_binding.json`）。controller（`python3 -B control.py`）が回収・検査まで自動処理し、完了は`all_cases_completion.json`、異常は`live/error.json`/`post_error.json`。止まっていたら同コマンドで再開（POST済みは再POSTしない）。

**2026-11-14 S1実装・ローカル検査・合法入力再生まで完了（POST未着手）**: [結果](../experiments/2026-11-14_s1-source/result.md)。候補S1a/S1bのZIPは`experiments/2026-11-14_s1-source/`（Git対象外、SHAは`candidate_manifest.json`）。次はKaggle用Source作成とnative疎通→新20seed監査→探索240戦。採否式は設計3章で固定。

**2026-11-14 S1設計を固定（実装・POST未着手）**: [設計](../experiments/2026-11-14_s1-design/design.md)。相手護衛は公開ルール＋観測航跡の位置・高度で合法に識別でき（適合率99.95%）、周回軌道モデルで数分先を予測できる。R0のNNを保持し、突破役（前方順のK機、K=1と2の2腕）の水平旋回だけを予測会合点へ差し替える。G1のhookを流用。次は変更前コミット→`s1_reference.py`/`s1_adapter.py`実装→既存160戦の合法入力再生→新Source・新20seed監査→探索240戦（20job×12戦、先頭job全回収後に残り）。採否式は設計3章で固定済み、変更しない。

**2026-11-14 22:27 JST G1探索160完了・不採用**: [結果](../experiments/2026-11-15_g1-exploration/result.md)。160戦error0、G1−R0合算−.0587±.0451SE、B26/A25とも負、Blue側−2.87SE。採否条件不成立でG1打ち切り、提出はR0維持。controller/監視は終了済み。次はS1（相手護衛への到達を速める突破役）の設計（Fable推奨）。

**2026-11-14 S1診断（新対戦0）**: [結果](../experiments/2026-11-14_s1-reach-diagnostic/result.md)。R0 80戦で片側だけが相手護衛40km圏に入った50戦は全て到達側が勝利（自軍のみ34勝、相手のみ16敗）。相手のみ到達の16敗では侵入は概ね1機、自軍機は両護衛から100km以上の中間域。G1の狙いと整合。S1は相手護衛を合法観測で見分けられるかの確認が先。レポート骨子は[docs/report_outline.md](report_outline.md)。

**2026-11-14 G1探索160を起動**: [実行dir](../experiments/2026-11-15_g1-exploration/README.md)。先頭job=defence-ai669を18:38 JSTにPOST・受付済み。controller（`control.py`、PIDは`live/state.json`）が先頭8戦の全回収・検査合格後に残り19jobを最大5並列で起動し、全回収・検査まで自動処理する。完了は`all_cases_completion.json`、異常は`live/error.json`/`post_error.json`。完了後に`python3 -B analyze.py`で事前固定の判定。Kaggle APIが既定のPython-urllib User-Agentへ404を返すようになったため、このdirの`common.py`で明示UAを付けた（旧dirのscriptは未修正）。controllerが止まっていたら同コマンドで再開できる（POST済みattemptは再POSTしない）。

**2026-11-14 最終期の計画（同日ユーザー承認、[承認票](../experiments/2026-11-14_final-phase-plan/approval.json)。締切12/18 23:59・投稿6回/日・2チェック、GPU枠30h復活の報告あり・GPU使用は別提案まで0、494/495予約解除）**: [計画](../experiments/2026-11-14_final-phase-plan/plan.md)。G1探索160→S1（相手護衛への到達を速める突破役、まず既存D0で診断）→公開枠でR0と同時比較→レポート。期限案P1 11/19・P2 11/30・P3 12/10・凍結12/15。CPUのみ、GPU新規0、保持24GiB案、494/495予約解除案。承認まで実行0。

**2026-11-14 公開パッチ回収**: [結果](../experiments/2026-11-14_public-patch/result.md)。R0 ready=1555.9447218935811（11/13の1621.3889847419027から−65.44）、record14勝14敗、掲載10明細は0勝10敗/error0で9件が自軍3機以上残存の敗戦。Rcap実験版=1512.6728674482272、42勝161敗4分1無効。手元R0は同一bytes。相手/seed/サーバーZIP未照合、性能標本へ加算0。

**G1の期限内性能比較を17hへ再設計。実行/POSTは未開始、最終選択はR0。** [新正本](../experiments/2026-11-13_g1-deadline-performance/design.md) / [全工程票](../experiments/2026-11-13_g1-deadline-performance/full_pipeline_budget.json)。探索160＋独立360は新資源実測×1.5でも理想3並列/固定費0で23.8965h、元期限へ入らない。追試を削って採用せず、探索160と全回収/独立監査・同一R0最終出力だけを行う。有望でもG1は未確認/未採用、独立360とG1実ZIP7は未解放。

新票は準備1h＋探索8波12h＋追加受付待ち2h＋異常原票回収.5h＋最終監査1h＋出力.5h＝17h。元期限11/14 02:57:41 UTC（11:57:41 JST）は不変。準備開始の最終時刻11/13 09:57:41 UTC（18:57:41 JST）を過ぎたらこの票で起動しない。最初に`python3 experiments/2026-11-13_g1-deadline-performance/admission.py`を実行する。これは準備前の全17hを読取り照合するだけで、起動解放しない。

後続は新しい凍結探索Notebook/統計/全回収controller/最小監視を接続→変更分seed閉鎖・fresh Input/live3枠と保持/残時計確認→先頭8戦全回収→残19job最大3並列。Source655/Agent/315tensor/閾値/全160カード/既存85seed予約/元採否式は不変。先頭結果の得点で固定Nを短縮しない。正常待機はscriptのみ。旧完了controllerを再起動しない。

設計8MiBだけ発効し現在16479458033bytes/16GiB。後半448MiBは未発効提案、追加後16949220081bytes（余白230649103bytes）、旧予算の精算なし。Source/CPU retryは各1消費済みで追加retry0。無応答/エラー時は予算を超えて再POSTせず原票回収とR0終了。新GPU/学習/競技投稿0。以下のnative完了時点の額/次工程記述は履歴であり、この更新を優先する。

**G1 native12＋資源20の主32戦を全回収・独立検査・成果ZIP出力まで完了。提出選択は同一R0。** [結果](../experiments/2026-11-13_g1-native-resource/result.md) / [レビューZIP](../experiments/2026-11-13_g1-native-resource/artifacts/G1_native12_resource20_20261113_review.zip)。796原票27439844bytes、実完走34戦のうち不揃いだった旧R0単独2戦を主集計から除外、主32戦/全実試合error0。Source655/Agent/315テンソル/閾値/seedは不変。

別幾何/状態計算・64厳密NN replay・全SHA/公式S Decimal照合が合格。担当不一致/同時複数介入0、実turn変更Red1913/Blue1692、INTERCEPT262呼出し、G1自機MWS526（guard25）は全て元NNturnを維持。最大行動.799682秒/生成初回.818710秒/RSS1092640768bytes。最大case1319270bytes×1.5=1978905bytesは性能側2MiB内だが余裕は小さい。

663/664はpost-match検査器の相手Policy型誤認、665は管理グループ誤起動による試合前0秒停止（実対戦0）、666はC0 helper同梱漏れ。各失敗原票/旧コード/POST lockを保持。完走した同CPUの対だけを別票で確定し、未着手分を継続、H4赤/BM赤の2対4戦だけを1retry jobで揃えた（重複実試合は2戦）。665全12原票も回収。Root error履歴を現在の新エラーと扱わずcompletion.json/watch_final_state.jsonを優先する。

新Source公開/GPU/学習/競技投稿0。既存前半320MiBを再配分内で完了し、最新公開パッチ回収4MiBを含む全保持16471069425bytes/16GiB。GPU73986.009秒/22h/元絶対期限は不変。新controller/SSE/caffeinateは終了、旧494/495のみ別監視/CPU2予約。

次は新資源実測で性能比較の全工程票を再予測する。全67hは元期限に収まらず、探索160/独立360/実ZIP7/採用は未解放。実迎撃の成立を強さの改善と読まない。完了controllerを再起動せず、G1候補をready扱いしない。

**D1 native8戦・全回収/独立検査/成果物出力まで完了。D0も完了、半減案は不採用、提出選択は同一R0。**

**Source固定時点の履歴：G1 Agent実装・Source固定・新85seed監査まで完了。後段native/資源は上記で完了、性能比較は未実行。** [今回の結果](../experiments/2026-11-13_g1-source/result.md)。確定Source655 v1、extension SHA368c054d394c7324f3352eb0132b6b62697425ae857676c0efb87eb23d1dfa8d。R0のAgentへvalidate resetとdeploy turnコピーの2hookだけを追加、他12ファイルと315テンソル/Policy/NNは同一bytes。G1候補15flatのSHA3a7f3a4dcb1b9b085c6fccdefe74ca4e594ee4e4f6f0acdaac85e9c1dff79de0、live未検証なのでready扱いしない。

ローカル実deploy528条件/両色順序48、Kaggle指定CPU/native型528条件/48入力、両側128保存入力×通常/計測の行動・logits・hidden・RNG・mask厳密再生が合格。654は検査fixtureのCRS欠落で停止し、実配列bool判定も修正して655で合格。失敗を含む43原票540199bytesを全回収・独立SHA照合。新対戦/GPU/学習/競技投稿0。

127832設定ファイル/ZIP11515項目、2506固有Python/199埋込payload、閉鎖再SHAで新85seedの衝突なし。native3/資源10/探索20/独立45/実ZIP7を559カードへbind済み。未解放のseedも他案へ使い回さない。前半320MiBを発効し、全保持16466875121bytes/16GiB。Source retry1を消費、native CPU retry1は未使用予約。元全体期限は不変、前半期限は11/13 21:35:31 UTC。

Source時点の[接続条件](../experiments/2026-11-13_g1-source/native_next.md)は後段で履行した。以下は起動前履歴：残時計/予算の再予測とInput/live枠確認後、R0先頭1対の全回収→G1先頭1対→残りへ進む。実担当一致・両色の実turn変更・自機MWS優先・実INTERCEPTを確認するまで探索を解放しない。今回のSource用controllerは完了済みなので再起動しない。

[設計正本](../experiments/2026-11-13_mission-switch-design/design.md)の閾値は不変。元R0全80戦/68600入力の参照ではINTERCEPT0であり、実飛行や強さの証拠ではない。[全559戦/77job・67h票](../experiments/2026-11-13_mission-switch-design/full_pipeline_budget.json)と492MiB精算案は未発効、元期限には入らない。追試360を削って採用しない。前半予約を全工程へ二重加算しない。

今回の正本: [D1 native結果](../experiments/2026-11-13_d1-native-probe/interpretation.md)。Source649/650〜653 v1、8戦error0・219原票全SHA再検査、16厳密replay合格。護衛共有6921観測すべてでMWSキー自体が欠測。R0の通過33→実Shot31、未発射2は承認待ちの発射機被弾・死亡。両側77→70は全Shotを一意に対応し、相手側の未発射5件は内訳未解明。最大行動.660492秒/生成初回.679442秒/RSS1101819904bytes。新GPU/学習/競技投稿0。

G1実装/Source/seed/native/資源は上記で完了。次は性能工程の全予算再予測。護衛MWS依存の切替は候補から外す。単一防衛役の効果は未証明なので、CPU比較の新Source/seed/全予算を固定してから試す。R0射程ゲートやNNの射撃なしを変更する根拠にはしない。

今回の正本: [D0結果](../experiments/2026-11-13_mission-trace-diagnostic/result.md)、[全160戦の閲覧HTML](../experiments/2026-11-13_mission-trace-diagnostic/mission_viewer.html)、[次のnative計測仕様](../experiments/2026-11-13_mission-trace-diagnostic/next_probe_spec.md)。全27万4,202入力・1,280機体系列・320視点83,332フレーム、原票1503 SHAと別decoder独立検査合格。

- D0では護衛位置からのMWSは全入力0。配布C++のsensor共有コピーはradar存在分岐内、護衛にはradarなし。続くD1で合法共有入口のキー欠測をnative確認した。護衛内部センサは未計測。警報0を脅威なしと読まず、内部オブジェクトから補完しない。
- 通過指令3239のうち弾数減少3008を1〜5秒の承認遅延で一意対応。期待区間に減少なし205、末尾打切り26。NN要求・通過指令・実Shotを分ける。個別の追尾消失/武器ゲートは未記録。
- R0の29敗中27、半減35敗全てで、終盤60秒の最寄り戦闘機が護衛から100km超。勝った全96戦も同様なので、近接防衛の改善は未証明。

半減−R0はB26 −.052569±.056407SE、A25 −.061361±.052567SE。Source615/native12→資源20→探索160→R0実ZIP7は199完走error0、3206原票全回収・独立検査済み。追試360未開始。D0の再解析を新しい性能標本へ加算しない。完了済みrunnerを再起動しない。

提出用: `submissions/learnerr0_v120_20261112_ready.zip` とDesktop、4538975bytes/13flat/SHA62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13。11/5・11/11と同一bytes、新版実ZIP7合格済み。[半減工程](../experiments/2026-11-12_half-performance/result.md)。D0レビューZIPは引き継ぎ用で、外側を競技投稿しない。

[最新版公開パッチ](../experiments/2026-11-13_public-latest-patch/result.md)を追加回収。11/12 ready=1621.3889847419027、掲載4勝6敗/10明細error0、先頭recordは5勝3敗/8件で別集合。自軍3機以上残存の敗戦2/6。前11/11 readyから+11.9405750941744だが、手元4ZIPは同一R0でサーバーZIP/相手/seed/日時は未確認、G1未投稿/性能標本加算0。回収4MiBを別予約し、現在の全保持16471069425bytes/16GiB（native既存予算票はその時点の原本として維持）。

[公開2原票](../experiments/2026-11-12_public-ready-patches/result.md)も回収済み。11/11 ready=1609.4484096477283・掲載4勝6敗、11/5 ready=1499.5162471186434・掲載0勝10敗。全20件error0、手元は同一R0。相手/seed/サーバーZIP/環境未照合、先頭recordと明細は別集合。

**D1は完了。** 観測入口と射撃ゲートを計測してから、R0保持＋単一防衛役等の一仮説を選ぶ。[作戦一覧](STRATEGY_BACKLOG.md)。単一残差N1は全76h40m/追加GPU4h、旧込み88386.009秒。現22h/元期限では不可、25h変更案・保持再配分案は未発効。

GPU累計73986.009秒/79200秒、残5213.991秒。直近quota GETは11/12予約0、現在のlive枠確認の代用にしない。
元絶対期限2026-11-14 02:57:41 UTC（11:57:41 JST）は不変。
現保持予約はD1後16097776369bytes＋G1設計32MiB＋G1前半320MiB＝16466875121bytes/16GiB。G1全工程と492MiB精算案は未発効、前半はSource/native/資源まで完了、性能は未解放。半減完了の4354原本を再SHA検査し、既存1787MiB予約を256MiBへ別台帳で精算。原本・旧予算票・旧seedは保持。D0の96MiBは不変。D1段階期限は11/13 18:06:27 UTC、元全体期限を変更しない。未発効N1再配分案を流用していない。

監視はscriptの新エラー/全完了通知のみ。単一モデル、Solの20%/15%自主休止は解除済み。D1/G1 Source/native/資源のcontrol/SSE/caffeinateは終了。旧494/495も受付不明の別監視/CPU2予約を継続。
`python3 tools/handoff_status.py --verify-local` は旧完了票・主要ZIP・D0レビュー/派生表・G1 Source完了票/候補/レビューZIPのSHAと監視stateを読取り確認する。全原票の再検査やnative互換性試験ではない。[移行手順](AGENT_TRANSFER.md)。
