**2026-11-22 D2追試720 `superior`・最終 `noninferior`、N1の土台をD2に**: 固定式どおり最終は探索と追試の弱いほう。探索（+.003）より追試（+.0175）が大きく、1,260戦の重み付き平均は約+.011。W1と同じ形（探索noninferior→追試superior）で、通過として実ZIP7へ進む。N1設計案は「D2が最終superiorのときだけD2を土台」としていたが、W1（土台＝通過したP1）・D2（土台＝通過したW1）の先例は「通過（noninferior以上）した案を土台」で、案の方が厳しく先例と食い違っていた。設計は未固定だったので先例に合わせてD2を土台にする。N1の相手H（土台の提出ZIPの再現）はD2の実ZIP7の提出用ZIPを使うので、D2実ZIP7の合格を先に済ませる。

**2026-11-22 R0のNNはほぼ一様な乱択→R1の優位度の基準を変更、次の規則案の向きを記録**: 記録した入力をR0のNNに通すと全成分でエントロピーが最大値の97〜99.7%（6実験11試合8,089手番、手元torch 2.2.2で測定、本番の版との厳密一致は未確認）。R1の優位度は当初「同じseedの組の平均」を基準にする案だったが、同じseedで腕だけ違う試合は規則が違う行動を出さなければ同一の試合になり（乱数もseedで決まる）、組の平均はNNの乱択の当たり外れという学習したい信号まで消すので、同じ腕・相手・色のseedをまたいだ平均に変えた。重複413陣営を除き4,571陣営（保留448）。台帳は4,981試合・334万手番で、規則の上書きはturn 27.4%・target 3.0%・pitch 2.5%。G1は記録形式が違うので除外。次の規則案は、乱択のまま残る「侵入航跡が無い支援機」（全行の約6割、低高度で自軍護衛から離れて前進）の高度保持・位置取りを候補にする（`experiments/2026-11-22_n1-diagnostic`）。

**2026-11-22 D2探索540 `noninferior` → 独立追試720へ**: 判定は事前固定のjudge.pyの出力のみ（M +.0031 t0.32、下限−.0162、歯止め5つ成立、仕組みの確認10.75行/試合≥2）。superiorではないが設計3章の分かれ道どおり追試へ進む。追試dirは探索dirと同じコード・zip・seed binding（bytes一致、照合許容の修正を含む）で、stage.py・clock.json・README.md・plan.jsonだけが違う（release.jsonの`differs_from_exploration`）。効果がほぼ0なので、最終が通過してもW1と入れ替えるかは追試の数値と公開比較を合わせて判断する（入れ替えはユーザー判断）。

**2026-11-22 D2探索 exploration_2 のHost検査が照合の許容で停止→検査器を修正、同じ回収物を再検査して合格・再開**: 9job合格後、exploration_2（defence-ai872、36戦はKaggle上で完了）のHost独立検査が1項目だけ不一致で停止した。`max_body_conversion_error`（突破役の方位を機体基準へ変換する数値誤差の見積もり）が J02_U08 B26 Blue D2 で Host 2.398e-14、Kaggle 4.44e-16 となり、照合の許容1e-14を超えた。原因：Hostの見積もりはHostが計算し直した突破役の方位を使い、その方位はKaggleの記録と2e-12未満の差を既に許している（t=660秒で差2.398e-14）。記録の方位を使えばHostでも4.44e-16で一致する。変換そのものの誤差上限2e-11は両側とも満たし、規則の再計算・差し替え行・例外数など他の全項目は完全一致。この項目の照合の許容だけを 2e-12＋1e-14 に直した（最後の行動誤差の照合1e-14、誤差上限、seed・カード・腕・判定式は不変）。回帰検査 `test_tolerance.py` を追加し、release.json に amendment を記録。同じ回収物を再POSTなしで再検査し36/36合格。失敗票は `runs/exploration_2_01/recovery_done_tolerance_1e-14.json`、停止時のerror/stateは `live/` に保存。再開後の最初の起動はrelease.jsonのSHA固定で止まった（verify.pyを直したための想定どおりの停止）ので、amendmentでSHAを更新して再開し、exploration_10を受付。

**2026-11-21 GPU再学習の承認（ユーザー「GPU使っていいよ」）**: 見積もり（experiments/2026-11-21_next-design/design.md）で、1800以上には中盤の空戦（NN）を変える再学習しかないが過去4案は0勝・成功確率は低いと説明した上での承認。規則側の頭打ちを待つとやり直しの時間が無いので並行で進める。最終期計画のGPU新規0をこの再学習1回について解除。予算・学習設計・評価式は初回POST前に設計票で固定する。[承認票](../experiments/2026-11-21_gpu-retrain/approval.json)。

**2026-11-18 新しい案F1（射撃規律）を設計・実装、native10を起動**: S2打ち切り後、得点式の命中率（勝者0.6＋0.3×命中率＋時間点）を狙う。S1a（v1.2.0、G80戦）の勝ちは発射11.5・命中2.5・命中率.244・点.773で、時間点はほぼ満点。v1.1.0固定R0 840戦の真値（背景診断）では、相手戦闘機への発射3,279の命中率は1発目.296・重ね撃ち.092、護衛への重ね撃ちは勝ちの22%で決め手なので止めない。粗い試算で戦闘機への重ね撃ちだけ止めると命中率.254→.345（勝ちの点+.027）、護衛を落とした弾を失う勝ちは1/311。S1aの負け22戦中8戦は生存機があるのに残弾0。例外は護衛の高度判定が回避中に外れるため位置だけ（x≥90km、D0で再現率100%・適合率99.4%）。同一性は配布サンプルが射撃間隔に使う航跡の同一性を公式isSameで使う（10/29監査の整理どおり、敵内部の逆引きなし）。判定は事前固定（judge.py、SHA 0d0e19f9…）：superior／noninferior（許容0.02）／stop、命中率の差の確認と部分群の歯止め付き、最終は探索と独立追試の弱いほう。ローカル検査：実deploy 2,400通り（取り消し156はすべて実際の発射を止める場面）、旗offでS1a adapterと1,320通り一致、検査器は書き換え14通りと腕の取り違え3通りを検出、S2探索の実S1a記録でNotebook内検査を通過。評価期間は2つの高い方で決まるため、F1が悪くなければ2枠目をR0からF1へ替える案をユーザーへ提示する。[設計](../experiments/2026-11-18_f1-design/design.md)。

**2026-11-20 W1追試720 `superior`・最終 `noninferior`**: 固定式どおり最終は弱いほう。効果は対A25と直接対決に集中し、対B26は差なし（−.006、歯止め内）。P1探索の6組の診断（突破役の弾切れ）から立てた仮説と整合する。

**2026-11-20 W1探索540 `noninferior` → 独立追試720へ**: 固定式どおり（superior未達、下限−.0028≥−0.02、歯止め・仕組みの確認成立）。追試のコード・凍結ZIP・seed bindingは探索とbytes一致（違うのはstage.py・clock.json・README・plan.json）。1手2.075秒の外れ値は1戦だけでF1探索にも同程度の例があり、判定・制限の条件を変える理由にしない。

**2026-11-20 P1実ZIP7合格 → 2枠①S1a②P1を提案**: 評価期間は選んだ2つの高い方で決まる。R0は公開でS1aにはっきり負けており（勝率30.2%対52.1%）、P1は手元でS1aに非劣性以上（追試superior）なので、保険枠をR0からP1へ替えるほうが期待値が高い。①をS1aに残すのは公開実績があるため。P1を①にするのは公開比較でS1aを下回らないことを見てから（P1設計4章）。決定・投稿はユーザー。

**2026-11-20 P1追試720 `superior`・最終 `noninferior`**: 固定式どおり最終は探索と追試の弱いほう。探索で歯止めの境目だった対A25は追試で+.025に反転したので、探索時の6組の偏りは標本のばらつきと読む（W1の着想はその6組の診断だが、W1自体は独立の1因子として測る）。W1の土台は設計5章どおりP1。

**2026-11-19 P1探索540 `noninferior` → 独立追試720へ**: 固定式どおり（superior t≥2.0154は不成立、95%下限−.0031≥−0.02で非劣性、歯止め5つと差し替え≥5行の仕組み確認は全て成立）。直接対決で勝ち越す一方、対A25が−.029（t−1.95）と歯止めの境目に近いので、追試で同じ歯止めを再確認する。追試のコード・凍結ZIP・seed bindingは探索とbytes一致（違うのはstage.py・clock.json・README・plan.json）。探索標本は追試の判定に合算しない。[結果](../experiments/2026-11-19_p1-exploration/result.md)。

**2026-11-19 新しい案P1（通過阻止）を設計・実装、探索540を起動**: F1打ち切り後、期間内は改善を続ける規則に従い次の案へ。点の大部分は勝敗で決まり、S1a同士の負けは相手突破役が先に自軍護衛対象機へ届く競争負け（H負け95戦中、自軍が相手護衛40km内へ届いたのは29戦）。相手突破役は自陣で見えている（初出228秒、最寄り自軍機13km）のに狙われていない（13%）。P1は最寄りの支援機1機にtargetとturnを向けさせる。判定式はF1と同じM、仕組みの確認は差し替え行数（Kは命中率の案でないため不使用）。nativeを省き先頭jobを関門にした理由：計測・Notebook・相手S1aの経路はF1で540戦実証済みで、変わるのはadapterの判断とその検査だけ。最初は「targetだけ付け替え」で実装したが、S1aの実記録に当てると差し替える行が少ない（G 1試合6〜7行）うえ、すれ違ってすぐ見失う（1-2）ため、POST前にturnも向ける形へ改めた（設計固定前、seedは同じ予約）。[設計](../experiments/2026-11-19_p1-design/design.md)。

**2026-11-18 F1探索540の判定 `stop_F1`**: 事前固定のjudge_stageでM +.0009±.0114（t0.08）、95%下限−.0221＜−0.02、K +.0545（t7.72）、歯止め全通過。射撃規律は命中率を上げたが（発射−30%）、命中数と勝率は増えず、得点差は0。基準を緩めず打ち切り、追試720は起動しない。最大行動2.154秒（参考）。[結果](../experiments/2026-11-18_f1-exploration/result.md)。

**2026-11-18 21:09 JST 公開同時比較パッチ回収2**: S1a _8 1610.81（25勝22敗1分＝48戦、52.1%）、R0 _7 1544.84（13勝29敗1分＝43戦、30.2%）、差+66.0、勝率差+21.9pt（約2.2SE）。前回から各+5戦（どちらも2勝3敗）。掲載累計S1a 80件40勝、R0 70件19勝、error0・重複0。判定不変で2枠①S1a②R0を維持。[結果](../experiments/2026-11-18_public-compare-patch-2/result.md)。

**2026-11-18 公開同時比較の判定（両者30戦到達）**: S1a _7 1609.24（23勝19敗1分＝43戦、勝率53.5%）、R0 _6 1539.48（11勝26敗1分＝38戦、28.9%）、差+69.8、勝率差+24.6pt（約2.3SE）。掲載累計S1a 70件34勝/.486、R0 60件16勝/.350、error0・重複0。S1aはR0を下回らないので最終チェック2枠①S1a②R0を維持。相手・seed未照合で手元標本へ加算しない。[結果](../experiments/2026-11-18_public-compare-patch/result.md)。

**2026-11-18 S2探索720の判定 `stop_S2`**: 20job×36戦を全回収・Host独立検査（error0、retry0、新GPU0、最大行動1.228秒・RSS1.10GB）。固定`judge.py`でS1aとの直接対決（H）は4腕とも非有意（S2a −.0352±.0267、S2b −.0227±.0299、S2c −.0455±.0296、S2d −.0414±.0167）、経路A・Bとも不成立でS2打ち切り。高度保持は巡航を約1.25倍・最初の対護衛発射を35km→75〜90kmへ変えたが、得点に結びつかなかった（命中記録なしで原因は未区別）。強制射撃はG側で悪化方向。候補はS1a／R0のまま、事後の閾値掃引や同seedでの別案はしない。[結果](../experiments/2026-11-17_s2-exploration/result.md)。

**2026-11-17 18:39 公開パッチ追加回収**: S1a _6 1597.61（17勝15敗1分＝33戦、30戦到達）、R0 _5 1567.70（8勝19敗1分＝28戦）、差+29.9。掲載累計S1a 60件26勝/.453、R0 50件12勝/.341、error0・重複0。R0が30戦未満のため判定保留、2枠不変。

**2026-11-17 公開同時比較パッチ回収**: 4原票（S1a _4/_5、R0 _3/_4）をbytes一致で回収。最新S1a 1579.19（13勝14敗1分＝28戦）、R0 1555.96（7勝15敗1分＝23戦）、差+23.2。掲載明細は累計S1a 50件19勝/平均S .415、R0 40件10勝/.357、error0・重複0。両者30戦未満で判定保留、最終チェック2枠は不変。[結果](../experiments/2026-11-17_public-compare-patch/result.md)。

**2026-11-17 S2探索 先頭job合格（検査器の許容を修正）**: defence-ai759の36戦はKaggle上で全完了（9,668秒）。Host独立検査は1項目だけ不一致で停止：Kaggle内とHostの`max_body_conversion_error`（座標変換の数値誤差の見積もり）の差が最大1.17e-15で、照合の許容1e-15を超えた（macOSとLinuxの三角関数の丸めの数ulp差）。誤差そのものの上限2e-11は両側とも満たし、差し替え規則・pitch・射撃・turnの再計算など他の全項目は完全一致。seed・カード・腕・判定式・公式制限とは無関係な計測器の照合値なので、許容を1e-14（上限より2,000倍厳しい）に直し、回帰検査`test_tolerance.py`を追加、同じ回収物を再検査して36戦合格（error0、最大行動.866秒、RSS1.01GiB、原票631ファイル26.1MB）。失敗した判定票は`runs/exploration_0_01/recovery_done_tolerance_1e-15.json`、停止時のerror/stateは`live/`に保存。controllerを再開し、2本目defence-ai760を受付。

**2026-11-17 S2探索720を起動**: native18の判定`explore_4_arms`に従い、設計3-3どおり20job×36戦（job jはseed s_j=28091001+j・u_j=28092001+j、Gブロック20戦＝s_j×B26/A25×赤青×S1a/S2a〜S2d、Hブロック16戦＝{s_j,u_j}×S2a〜S2d×赤青で相手S1a）。Agent・計測・helpersはnative18とbytesのまま同じ（`cmp`で確認）、Host検査に`job_structure`（jobの36戦がG/Hの組と予約seedに一致）を追加。判定は`analyze.py`が受理済み720戦を`judge.py`の記録形式に並べて`judge_exploration`を呼ぶだけ（judge.pyのSHAを照合）。合成得点の検査（効果あり→A:S2b、効果なし→stop_S2、不正8種を拒否）と構造検査（不正9種を拒否）は合格。最初のcontrollerはPOST前（試行dir作成前、送信0）に、待ち用シェルの停止に巻き込まれて止まったので、独立セッションで起動し直した（`live/prepost/exploration_0_1_045059`はその時の枠確認の原票）。先頭job defence-ai759を05:03 UTCに受付。先頭job全回収・検査後に残り19jobを最大5並列、再試行2jobまで、期限11/20 23:59 JST。提出の選択は不変。

**2026-11-17 S2 native18 合格・4腕で探索へ**: defence-ai757（1戦）→758（17戦）を全回収・Host独立検査、18戦error0/再POST0/新GPU0、最大行動.740秒・RSS1.00GiB。事前固定の`analyze.py`で条件1〜3成立（高度の中央値：12km腕11,808m、9km腕8,824m）、前提(i)射程＝高度7km以上からの対護衛発射35回・中央値68.4km、(ii)速度＝同じ機体で巡航515〜518m/s対低高度420m/s（1.23倍、両高度・両色）とも成立し、判定`explore_4_arms`。高い腕は最初の対護衛発射が354〜462秒・66〜93km（基準S1aは504秒・42km）。1 seedの得点は診断のみで、高い腕は対S1aで8戦中5敗。遠い発射の成否は探索の補助集計で確認する。[結果](../experiments/2026-11-17_s2-native/result.md)。

**2026-11-17 S2 native18を起動**: 設計3-2どおり18戦（seed 28090001、S2a〜S2d×B26/S1a×赤青＋基準S1a×B26×赤青）。Notebookへ `s2_source.zip`（S1a・S2a〜S2dの候補と同一bytes）を埋め込み、相手S1aは提出用ZIP（SHA b54bfbec…）をKaggle側で同じ手順で再現・照合してから展開物だけを使う。計測はS1a実ZIP7と同じ構造で、probeに腕の定数とpitch_tableを記録し、Kaggle内とHostの検査でturn以外の差し替えを `verify_reference.check_match` で全行再計算する（回収済みS1a/R0試合で既存検査と同一結果を確認）。138 seedを監査・予約。POST前に、護衛航跡の番号が `maxEnemyNum` を超える時刻は射撃を差し替えない番人を追加し、候補4つを作り直した（相手は最大5機なので通常は起きないが、超えると既存コードの `last_action_obs` が範囲外になる）。先頭job defence-ai757 受付。新GPU0、提出の選択不変。[実行dir](../experiments/2026-11-17_s2-native/README.md)。

**2026-11-16 S2設計を固定・判断部分を実装（新対戦0）**: 既存のS1探索240＋S1a追試360の合法入力と、回収済み公開パッチ550戦を再集計。公開のTIMEUPのstep数は1800/600/720が混在し1stepの長さは相手で違う（手元は3秒）。公開の負けは350〜600秒付近に集中、S1aの勝ちは中央値567秒で競争に遅い。全機が開始180秒で高度約2.4kmへ降下し以後2km台、相手護衛への発射1,152回はすべて7km未満から（中央値31km）。同一機体の水平速度は7km以上が3km未満の1.19倍、発射距離は発射機高度0〜3kmの29kmから9〜12kmの53kmへ約1.8倍。突破役は護衛が唯一の航跡でも約半分の時刻で標的なし。S1a実ZIP7の記録では、相手のBenchMarkが高度12,000mを保って中央値546〜615m/sで飛んでおり（自軍の低高度は中央値423m/s）、自軍600戦×4機には高度6km以上を30秒以上水平に飛んだ区間が1つもない。これを根拠にS2を4腕で固定：S2a＝突破役の高度12,000m保持、S2b＝12,000m保持＋発射可能かつRNorm≤0.5のとき20秒に1回だけ射撃3項目を護衛へ向ける、S2c＝9,000m保持＋同じ射撃、S2d＝高度はNNのまま＋同じ射撃（高く飛ぶ突破役が撃たれて高度の腕が通らない場合の備え）。高度は既存記録で優劣を決められないので2値を事前に腕として固定し、ほかの値は試さない。NNが選べない射程（RNorm>0.5）では撃たない点がRcapと違う。測り方も固定：S1aはB26/A25に約8割勝ち差が出にくいので、主指標をS1a（提出ZIPの同一bytes）との直接対決にし、対B26/A25は悪化の歯止めにした。探索720（4腕のHolm、t≥2.619/2.502/2.331/2.023、df39）→独立追試540（t≥1.987、df89）→実ZIP7→公開枠でS1aと同時比較。native18に前提確認（高度7km以上からの対護衛発射の中央値50km以上、または同じ機体で高度を保った巡航が低高度の1.10倍以上）を置き、どちらも崩れたら高度の腕を外してS2dだけの探索（240戦）へ切り替える。Host検査の規則（`verify_reference.py`）とKaggle側の配線メモも用意した。`judge.py`と検査、`s2_reference.py`/拡張`s1_adapter.py`、実R0 deployでの16,440条件照合、旗なしでS1 adapterと完全一致、S1a追試180戦の開ループ再生（S1判断の不一致0）まで完了。候補ZIPは未検証でready扱いしない。提出選択・最終2枠は不変。[設計](../experiments/2026-11-16_s2-design/design.md) / [手順書](../experiments/2026-11-16_s2-design/runbook.md) / [実装](../experiments/2026-11-16_s2-source/README.md)。

**2026-11-15 S1a実ZIP7合格・提出用ZIPを複製**: 7戦（H4/BenchMark/C0赤青＋自己対戦）をKaggle側で再現した提出用ZIP（SHA b54bfbec…2943、HostのZIPと一致）の展開物だけで完走、error0/再POST0、最大行動.657秒・生成＋初回.676秒・RSS1.00GiB、S1検査全合格。得点は診断のみ（7戦とも勝ち）。`submissions/learnerr0_s1a_v120_20261115_experimental.zip`とDesktopへ複製、log.md追記。R0 ready ZIPもDesktopへ再複製（SHA一致）。提出の切替は公開枠でR0と同時比較してから。最終チェック2枠はS1aとR0を推奨（理由はHANDOFF）。競技投稿・チェック操作はユーザー。[結果](../experiments/2026-11-15_s1a-zip7/result.md)。

**2026-11-15 S1a実ZIP7を設計固定・起動**: 追試通過のS1aを提出用ZIPそのもので7戦（H4/BenchMark/C0の赤青＋自己対戦赤、R0の11/12実ZIP7と同じ7条件・先頭1戦→残り6戦）。提出用ZIPはS1aの16ファイル（探索・追試と同一bytes）をR0提出ZIPと同じ形式（無圧縮・固定時刻・flat）でまとめ直したもの：`learnerr0_s1a_v120_20261115_candidate.zip`、4551655bytes、SHA b54bfbec6a562176768a6f1d6ef79d99e62396101415c2fd66a68fb077b72943。同じ手順でR0提出ZIPがbit一致で再現できることを確認。Kaggle側で同じZIPを再現しSHA一致を確認してから展開物だけで対戦する（R0時より厳しい）。新seed 28086001〜007は全142,548ファイル/ZIP内12,350項目を監査し衝突なしで予約。合否は初回POST前に固定（ZIP一致・7戦完走error0・3秒/7.5GiB・S1検査合格・全回収とHost独立検査）。得点は診断のみ。Notebook展開部の模擬（HostのZIPと全bytes一致、改変拒否）とHost検査器の模擬（正常合格・不一致拒否）を確認。先頭job defence-ai755を08:40 UTCにPOST・受付。合格しても提出選択はR0のまま、公開枠比較へ。[設計](../experiments/2026-11-15_s1a-zip7/design.md)。

**2026-11-15 S1a独立追試360完了・経路A通過**: 45job/360戦を全回収・検査合格、error0/再POST0/新GPU0、最大行動.930秒/RSS1.02GiB、役の不一致0/K超過0/MWS優先維持。事前固定判定でS1a−R0合算+.1225±.0275（t4.45）、B26+.1426/A25+.1025、Red+.1384（t3.49）/Blue+.1066（t3.01）で全条件成立。勝利R0 100→S1a 142（各180戦）。探索の効果量+.1183を再現、探索で非有意だった青側も有意に正。次はS1a候補ZIPの実ZIP7→公開枠でR0と同時比較。それまで提出R0維持。[結果](../experiments/2026-11-15_s1-confirmation/result.md)。

**2026-11-15 公開パッチ回収**: Downloadsの2原票を無変更回収。R0 ready 1543.6626792589184（11/14回収比−12.28、11/13比−77.7）、record16勝22敗（増分2勝8敗）、掲載10件は再び0勝10敗・全ELIMINATION、自軍が相手以上の機数を残した敗戦3件。Rcap 1518.0637726647371（+5.39、45勝168敗4分1無効）。同一bytesのR0なので相手集団の変化を主因候補とし、護衛喪失型の敗戦が続く参考所見とする。標本加算0、実行中の追試条件は不変。[結果](../experiments/2026-11-15_public-patch/result.md)。

**2026-11-15 S1a独立追試360を設計固定・起動**: 探索で選ばれたS1aだけを予約済み45seed（28084001〜045）×B26/A25×赤青×R0/S1a＝360戦、45job×8戦で測る。探索標本は判定に合算しない。判定は初回POST前に固定：経路A（両色で次工程）＝合算t≥2.016（片側p≤.025、自由度44）かつB26/A25/Red/Blueの差が全て0以上。経路B（A不成立かつBlue差<0のときだけ）＝Red差t≥2.321（p≤.0125）かつRed内のB26/A25差≥0なら「赤だけS1a」版を次候補（採用ではなく別途再生検査・native要）。他は打ち切り。青は有意性を要求せず下限を−2SE超から0以上へ厳格化（青が真に−.05なら約96%で止まり、探索どおり+.045なら約95%で通る）。Agent bytes・Notebookコードは探索と同一、Hostのverify.pyは組を3戦→2戦に変更（探索原票の2腕部分集合で合格、3腕・順序違いは拒否を確認）。再POST上限4、期限11/19 23:59 JST、GPU0。先頭job defence-ai710を01:54 UTCにPOST・受付。提出R0維持。[設計](../experiments/2026-11-15_s1-confirmation/design.md)。

**2026-11-15 S1探索240完了・両腕通過→S1aを独立追試候補**: 20job/240戦を全回収・検査合格、error0/retry0/新GPU0。最大行動.808秒/RSS1.01GiB。役の不一致0/K超過0、MWS優先維持。事前固定判定でS1a−R0合算+.1183±.0344（t3.44）、S1b+.1182±.0349（t3.39）、Holm両方通過・B26/A25非負・両色−2SE超。勝利R0 49/S1a 66/S1b 66（各80戦）。改善の大半はRed側でBlueは正だが非有意。規則によりS1aを選択（S1bとは実質同等）。探索のみなので提出R0維持。次はS1aの独立追試（seed28084001〜045、戦数・判定式は起動前に固定）→実ZIP7→公開枠比較。[結果](../experiments/2026-11-15_s1-exploration/result.md)。

**2026-11-14 S1 native12合格**: defence-ai689で12戦（新seed28081001×B26/A25×赤青×R0/S1a/S1b）を全回収・Host独立検査、error0。両色8戦すべてで実turn変更・相手護衛への突撃、役の不一致0/K超過0、自機MWS中はR0回避、行動最大.653秒/RSS約1.0GiB。得点はR0 2勝2敗、S1a/S1b各4勝0敗だが1seedの診断で性能標本に入れない。新seed66個は全132,323ファイル/12,305ZIP項目で衝突なく予約。次は探索240戦（固定の採否式）。[結果](../experiments/2026-11-14_s1-native/result.md)。

**2026-11-14 S1実装・ローカル検査・合法入力再生（新対戦0）**: `s1_reference.py`（stdlib）/`s1_adapter.py`（G1 adapterから判断クラスだけ差替え）/`package.py`でS1a(K=1)/S1b(K=2)候補ZIPを作成、R0の他12ファイル（315テンソル含む）同一bytes。実R0 deploy全体のstub照合1584条件・並び順96条件・入力不正5種・参照単体26項目が合格。G1探索160戦の合法入力145073呼出しの開ループ再生で、突破役の不一致0・K超過介入0・非有限0、全160戦で相手護衛を航跡判定し突撃（中央値192秒）、判定を通る航跡は常に0か1本、速度条件で落ちた観測0（186〜317m/s）。再観測までの予測誤差は30秒以内で中央値173m。開ループなので性能の証拠ではない。native/性能未確認、提出R0維持。[結果](../experiments/2026-11-14_s1-source/result.md)。

**2026-11-14 S1設計（新対戦0）**: D0とG1探索の既存記録で確認。相手護衛は公開ルールの位置規則（x≥108km・高度10000±500m）で適合率99.95%/再現率87%、R0全80戦で初探知中央値180秒（約155km手前）。カプセル軌道モデルの300秒先予測誤差は中央値112m/90%点1.7km。突破成功機は直線の1.3倍の経路・守備側にほぼ未探知。G1の負けは護衛役が生存・残弾4発のまま40km侵入後45〜69秒で護衛喪失、攻め手減でBlueの到達33/40→24/40。色差の機構は未特定。方式：R0のNN保持、前方順の突破役K機の水平旋回だけを相手護衛の予測会合点へ。腕はK=1/K=2、新20seed×240戦、Holm補正＋両相手非負＋両色−2SE超。実装・POSTは未着手、提出R0維持。[設計](../experiments/2026-11-14_s1-design/design.md)。

**2026-11-14 G1探索160完了・不採用**: 20job/160戦を全回収・検査合格、error0/retry0/新GPU0。事前固定判定でG1−R0合算−.0587±.0451SE（t−1.30）、B26−.0554±.0524、A25−.0620±.0605、Blue−.1130±.0394（−2.87SE）。勝利R0 46/G1 37。採否条件不成立でG1打ち切り、提出R0維持。次は計画どおりS1（突破役）の設計へ。[結果](../experiments/2026-11-15_g1-exploration/result.md)。

**2026-11-14 公開パッチ回収**: Downloadsの2原票を無変更回収。R0 ready 1555.9447218935811（前回比−65.44、14勝14敗、掲載0勝10敗・9件で自軍3機以上残存・全ELIMINATION）、Rcap 1512.6728674482272（42勝161敗4分1無効）。同一bytesのR0なのでコード劣化へ帰属せず、護衛喪失型の敗戦が続く参考所見として次の構想へ渡す。標本加算0、外部操作0。

**2026-11-14 Claude Code引継ぎ・G1後半票は期限切れで未起動**: 09:18 UTCに読取り検査passed、admission launch_ready=false。元期限02:57:41 UTC経過によりCodex開始文の指示どおり新規起動せず、探索160/独立360/実ZIP7/G1採用は未実施。R0提出ZIPのSHAを再確認、Desktopコピー不在を記録。新POST/GPU/学習/競技投稿0。

**2026-11-13 元期限内のG1性能比較・全工程予算を再設計**: native/資源の全796原票を再SHA照合し、B26/A25×赤青×R0/G1の8条件を得点非使用で再予測。全case合計2646.994631秒、setup最大258.786665秒、外部最大194.857083秒、1.5倍で8戦job4650.957569秒。探索160＋独立360の仕事量だけでも理想3並列23.8965hで元期限11/14 02:57:41 UTCに入らない。追試/採否を削らず、探索160→全回収/独立監査→同一R0最終出力の17h票（準備1/探索8波12/追加受付2/障害回収.5/監査1/export.5）を固定。有望でもG1未採用、独立360/G1実ZIP7は未解放。Source655/Agent/315tensor/全160カード/既存85seed/元採否式は不変。Source/CPU retry各1消費済みで追加retry0、300秒無応答も予算条件を優先して原票回収とR0終了。設計8MiBだけ発効で全16479458033bytes、後半448MiB提案は未発効（追加後16949220081bytes/16GiB、余白230649103）。旧320MiB/492MiB精算案は変更なし。最遅準備開始11/13 09:57:41 UTC/18:57:41 JST、期限/既消費GPU73986.009秒/22hは不変。58証拠SHA・8条件raw時刻/サイズ・Decimal別計算・固定カード/予算が合格、期限1μs/保持1byte超過・N短縮・追加retry/CPU超過・偽解放等10境界検査合格。新POST/対戦/GPU/学習/競技投稿0、Notebook/監視接続・変更分seed閉鎖・fresh Input/live枠等は次工程。[正本](../experiments/2026-11-13_g1-deadline-performance/design.md)。

**2026-11-13 G1 native12＋資源20完了・全回収/独立監査/ZIP出力**: Source655/Agent/315テンソル/定数/seedを維持し主32戦error0、796 API原票27439844bytes全SHA・64NN厳密replay・別幾何/状態/Decimal得点が合格。実完走34戦の旧不揃いR0単独2戦は除外。担当不一致/複数介入0、実turn変更Red1913/Blue1692、INTERCEPT262、G1自機MWS526/guard25を全て元R0優先。最大公式行動.799682044秒/生成初回.818710321秒/RSS1092640768bytes、case1319270bytes×1.5=1978905は性能側2MiB内。663/664は相手Rule Policy型をNNと同じ形式にjoinした検査器誤り、665は完走管理グループ誤起動で試合前0秒停止/実対戦0（12原票119971bytesも回収）、666はC0 helper同梱漏れ。旧原票/コード/POST lock/親error状態を保持し、完走した同CPU対だけを別票確定、未着手分を通常継続、1retry job/4戦（重複実試合2）で揃えた。SourceAgent/比較/評価制限を緩めず、20カード不変。normal Resource旧86MiB内で精算、既存pilot320MiBと元期限内で完了。公開パッチ回収4MiBを含む全16471069425bytes/16GiB、GPU旧73986.009秒/22h・新GPU/学習/Source公開/競技投稿0。13671236bytes/435memberレビューZIP（全原票SHA一覧、コード、小票、候補/R0。原票本体は実験dir保持）SHA2cb6251719ea7043e717445a1bae3b49a1e9bddf2f4c6f3cbe4cb7941419f3fdを出力。性能/実ZIP7未確認でR0維持。全67h/492MiB案未発効、次は実資源で全予算再予測。全新監視終了、旧494/495のみ別監視。[正本](../experiments/2026-11-13_g1-native-resource/result.md)。

**2026-11-13 最新版11/12 ready公開パッチ回収**: Downloads原票2668bytes/掲載10件を無変更回収、全CSV/Decimal・float/手元4実ZIPを独立照合。公開1621.3889847419027、掲載4勝6敗/error0、先頭5勝3敗8件は別集合。赤青各2勝3敗、自軍3機以上残存敗戦2/6。前11/11公開1609.4484096477283から+11.9405750941744、前11/5から+121.8727376232593、明細semantic重複0だが相手/seed/サーバーZIP/日時/独立性は不明。手元ZIP全て同一R0でG1は未投稿、コード効果/固定CPU性能標本へ加算しない。新Source/対戦/GPU/投稿0、回収4MiBを別予約し全保持16471069425bytes/16GiB。進行中G1 native/資源のAgent/閾値/seed/ゲートは不変。原票込み9175bytesの小レビューZIPも生成。[正本](../experiments/2026-11-13_public-latest-patch/result.md)。

**2026-11-13 G1 Agent実装・Source固定・全seed監査完了**: 変更前94613b980保存後、実R0 Agentのvalidate reset/deploy turnコピーへ2hookとstdlib2モジュールだけを追加。他12ファイル/315テンソル/NN/Policy/射撃/上下/maskは同一bytes。初期1担当・自機MWS優先・body yaw/native radians変換を接続。ローカル実deploy528/両色順序48/欠測5/非bool配列を確認。Source654はCPU検査fixtureのCRS欠落で停止し全回収。凍結41ファイルを別保存、追加点検で実NumPy tableのbool判定も修正、native JSON列挙順にcacheを合わせSource655 v1でnative型528/48入力と両側128保存入力×通常/計測の行動/logits/hidden/RNG/mask/lazy reset厳密一致を確認。失敗を含む43 API原票540199bytes/実4セル/9wheel native bytes/private offlineを全SHA独立照合。新85seedを127832設定/ZIP11515項目/2506固有Python/199payloadで監査予約、全再SHAと旧監視JSON6再解析で閉鎖、559カードへbind。新対戦/GPU/学習/競技投稿0、既存R0維持。前半320MiBを新予約、全16466875121bytes/16GiB、Source retry1消費/native CPU retry1予約、旧GPU73986.009秒/22h・元期限不変。Source監視は終了し旧494/495のみ別監視。次はnative12→資源20の計測・全回収gateを別Notebookへ接続。実迎撃/飛行/公式制限のlive完走/性能は未検証、全67hと492MiB精算案は未発効。[正本](../experiments/2026-11-13_g1-source/result.md)。

**2026-11-12T13:16:48.393357+00:00 半減不採用の原因整理・次案予算・公開2原票/移行準備**: 半減160原票と候補80stream/68185呼出しをSHA再集計。両相手の改善未達を維持し有意悪化は断定せず、勝敗/命中率/時間項の算術分解を記録。敵航跡あり43600回の第3expert平均.999603、common入力67790/68185回は上流でclip10のため飽和だけを主因にしない。公開11/11 ready1609.4484096477283(掲載4勝6敗)、11/5 ready1499.5162471186434(掲載0勝10敗)の2原票5375bytes/20明細error0を無変更回収、全CSV/Decimal/手元ZIP5本同一R0を独立検査。公開の相手/seed/投稿ID/サーバーZIP/環境未照合・先頭recordと明細別・性能加算0。最新quota予約0/累計73986.009秒、元期限維持。D0保存軌跡診断6h/64MiB/GPU0を次候補、N1単一残差上限.5/実学習2hは初期とtrained双方native12・資源20・探索160・追試360・ZIP7・retry/queue込み76h40m/追加GPU14400秒/旧込み88386.009秒。現22hと元期限は不成立。全5083保持ファイルをSHA照合して未使用予約1671MiB再配分を提案、新全保持16995357425bytes/16GiB内だが未発効。N1新case2MiBは厳しい別上限で新資源gate必須、2143seedは未監査の提案のみ。新学習/対戦/Source公開/POST/投稿0。作戦backlogとClaude引き継ぎ/読取りstatusを更新し古いZIP未完/残GPU記述を訂正。正本experiments/2026-11-12_next-strategy-budget/、experiments/2026-11-12_public-ready-patches/。

**2026-11-13 護衛MWSに依存しないG1任務切替を設計・予算化**: 1機を初期から護衛周回へ残し、合法共有位置/速度/残弾と3D航跡のCV進入予測でGUARD/INTERCEPT/RETURNを切替、自機MWS時はR0、変更は将来turnのみ。旧H4中央2機守備の負差と、L50 LI1の既出CPA/1機迎撃を照合し、初期から近傍へ残す点を差分仮説とした。純粋参照式をR0 80戦68600入力/20772時刻へ適用、担当不一致/複数同時介入0。元軌跡でRETURN18400/INTERCEPT0のため、実迎撃・飛行・改善は未証明。友軍24/敵6順序・自機警報・ヒステリシス等と独立CV216条件を確認。候補1/両相手両色/20seed探索160・45seed独立360/正2SE片側p<=.025/色負2SE禁止は維持。全559戦77job（retry上限567/79）、追加GPU0、67h、Source/新seed/native/資源/全回収/ZIP/queue/retryを含む。D1と半減nativeの1287保持原本をSHA確認して492MiB精算を提案、新1466MiB/全17152643825bytes/16GiB内だが元期限不成立・未発効。前半native12＋資源20だけ32戦10job/18h/320MiBの別票は期限内設計だがSource/seed/実装未了で未解放。新85seed枠は名前だけで数値未割当/監査予約0。今回実予約は設計32MiBで全16131330801bytes、新対戦/学習/POST/投稿0、R0維持。[設計](../experiments/2026-11-13_mission-switch-design/design.md)。


**2026-11-13 D1 護衛MWS入口・射撃ゲートnative検証完了**: 新4seedを127348設定/ZIP11033項目/2481固有Python/195payloadで監査・予約し、可逆deploy ASTと射撃384条件で短絡/状態/Accessor順序回数一致。Source649全回収後650先頭2戦→資源1.5倍→651〜653残6戦、8完走error0・219原票6148101bytes全回収/独立SHA検査・16厳密NN/hidden/RNG replay合格。護衛共有6921観測すべてMWSキー欠測をnative確認（護衛内部MWSの直接取得やAgentへの内部情報補完なし）。両側通過77→実Shot70、全70を発射元/可変承認遅延で一意対応。R0通過33→31、残2は承認待ちに発射機が被弾・死亡。相手側5の未発射内訳は未解明。全8Shot140/Hit18を公式終局集計と照合、性能加算0/既存R0維持。最大行動.660491545秒/生成初回.679442393秒/RSS1101819904bytes。初回予測pair1779.91秒に全job最大1030.69秒、case最大928626bytes/予測958206内。半減完了4354原本を保持し1787MiB→256MiBの別精算＋D1 512MiBで現全予約16097776369bytes/16GiB、旧GPU73986.009秒/22h・元期限不変。事前CA接続失敗は原票保持して既存venvのcertifiへ切替、POST/新戦前。新GPU/学習/競技投稿/rePOST0。新工程監視終了、旧494/495別監視のみ継続。次は護衛MWSへ依存しない合法観測の役割切替を設計。[確定解釈](../experiments/2026-11-13_d1-native-probe/interpretation.md)。


**2026-11-13 D0全160戦・任務/射撃時系列診断完了**: 「容量気にせず、このフェーズは洗いざらい」に従い、全274202入力・1280機体系列・両側320視点83332フレーム、原票1503 SHAを再検査。別decoder全行/初期物理/味方位置/3秒時刻/指令/弾数/護衛距離を独立照合。護衛MWSは全入力0、配布C++のsensor共有がradar存在分岐内で、radarなし護衛の共有欠落候補を確認（native共有前後の直接計測は未実行、内部からの補完なし）。可変承認遅延1〜5秒で通過指令3239のうち弾数減少3008を一意対応、期待区間に減少なし205/末尾打切り26。R0 29敗中27・半減35敗全てで終盤60秒の最寄り戦闘機100km超だが、勝った全96戦も同様で防衛追加の改善は未証明。全時系列HTMLは実Chrome960画面/外部通信0/エラー0。全派生表・再現器・検査票・既存R0をレビューZIPへ。R0維持、学習/新対戦/GPU/Source/競技投稿0。次はD1合法入口/射撃ゲートのnative計測仕様をSource・fresh seed・全予算へ接続。D0保持64＋32=96MiB、現全予約17166275313bytes/16GiB、GPU旧込み73986.009秒/22h・元絶対期限不変。N1 25h変更案と76h40m工程は未発効。[診断結果](../experiments/2026-11-13_mission-trace-diagnostic/result.md)。 解析/独立検査は元6h内に完了。再開時の梱包は段階期限で停止したため、元時計と停止原票を保持し、既検証出力のSHA固定・1h以内の完了処理へ分離した。新実験の時計は延長していない。


**2026-11-12T12:28:29.951605+00:00 半減案の全工程完了・改善gate未達でR0維持**: Source615/84seed/CPU94観測/native12合格に続き、資源20・探索160・R0実ZIP7を全回収検査。計199完走error0、親287＋後続2919=3206原票139803292bytesを保持。半減−R0はB26−.05256877±.05640723SE(p=.818473)、A25−.06136148±.05256691SE(p=.871235)、色別負2SEなし。両相手正2SE/p≤.025未達で不採用、追試360未起動。旧α0.5とはseedが異なり係数差の対応因果比較にしない。実manager seed199/対応初期物理96組一致、全公式Sを60桁Decimalで別実装再計算し最大誤差1.43e-16、探索平均/SEも一致。全最大行動1.792094445秒/生成初回1.816099283秒/RSS1053515776bytes、選択ZIP7は最大.837950979秒/RSS1042395136bytes。submissions/Desktopのlearnerr0_v120_20261112_ready.zipは旧R0同一SHA62b9283d…77ee13。新GPU/学習/投稿/retry0、全新規process終了、旧494/495だけ別監視継続。元GPU22h/保持16GiB/期限を維持し全工程完了。正本experiments/2026-11-12_half-performance/result.md / completion.json / delivery_manifest.json。

**2026-11-12T05:32:55.526865+00:00 半減候補Source/seed/native合格、後続を自動接続**: Source615 v1で339テンソル不変・base315/hidden/target/mask/critic/gate/context/RNG一致・94観測で補正厳密半減を確認。新84seedは123230保存設定/ZIP10610項目と埋込payloadを監査/予約。説明schema2件で停止した失敗票を保持し、seed:intという型宣言をSHA/内容で識別、全source再SHAと変更JSON6件再解析で閉じた。native12完走error0・通常/計測replay一致、287原票12446437bytesを全SHA再検査。最大行動.877765秒/生成初回.905749秒/RSS1039204352bytes。Source/native成果ZIPを生成、R0維持/性能未確認。外出中継続指示に基づき親全回収後だけhalf-performanceへ接続。後続retry最大1/lease最大16200秒と厳しい新資源予測を採用、全44h40m/保持17032057585bytes/16GiB/元期限固定/GPU0、10回帰/73Notebook構文合格。資源先頭622 v1を05:30:47 UTC受付、全工程は未完。正常監視はscript、モデル通知は新エラー/全完了のみ。正本experiments/2026-11-12_residual-half/result.md、experiments/2026-11-12_half-performance/README.md。

**2026-11-12 JST expert集中を保存軌跡で診断し、次案の全工程予算を設計**: CPU614 v1の8軌跡×通常/計測replayで元action/NN/hidden/RNGが完全一致、全6371 forwardと層別256点を診断。50原票664,662bytesを全回収/全SHA照合、softmax/最終bias介入の別経路誤差8.58e-8未満。敵航跡ありの第3expert重みは初期.406630→epoch19 .999634、biasだけ初期へ戻しても.999603、学習済み中間層＋初期出力層では.861478。学習済み中間/出力重みの組合せで集中し、他expertへのJacobian縮小を確認。過去の実勾配/Adam更新やepoch1〜16は残らず、集中開始時点とA25成績低下の因果は未確認。均等化の勝敗改善は主張せずR0維持。次はA補正幅半減（GPU0、全55h40m）を優先する設計、B単一expert短時間再学習（GPU5100秒、全57h10m）は代替案。通常CPU80job/559戦＋retry最大2job/16戦、全保持A16,972,288,753/B17,020,786,415bytesで16GiB内、元期限11/14 11:57:41 JST固定。最遅着手A11/12 04:17:41/B02:47:41 JST。両案launch_ready=false、Source/seed/live照合未了、予算再配分未発効。今回新GPU/学習/対戦0。正本: experiments/2026-11-12_expert-cause/result.md / next_design.md / final_artifact.json。

**2026-11-11T15:10:13.156026+00:00 状況依存残差の固定探索を完了、R0維持**: 可逆圧縮後の資源20/探索160/実ZIP7を全回収・独立検査。探索エラー0、候補−R0のB26差+0.077622±0.042188 SE、A25差−0.058050±0.062159 SEで両相手改善gate未達、独立追試は未起動。160原得点から60桁Decimalで赤青seed平均とSEを独立再計算して一致。敵航跡あり43,553 forwardでは第3expert重み平均0.999462、観測フレームを性能標本へ加えず因果/最適性は主張しない。提出R0は新版実ZIP7合格、最大行動0.649881秒/RSS1,046,163,456bytes。GPU累計73,986.009秒/22h、保持16GiB内。最終成果ZIPに提出用R0/不採用学習候補/コード/診断/検証票を保存、競技投稿なし。正本: experiments/2026-11-11_context-compact/result.md / interpretation.md / final_delivery_manifest.json。直前の自動完了記録の正本リンクは旧rootを指したため、本追記とHANDOFFで現rootへ訂正。

**2026-11-11T15:05:34.025723+00:00 状況依存残差研究の全工程完了**: R0を選択、実ZIP7戦合格、競技投稿なし。GPU保守累計73986.009秒/22h。全新規原票2919ファイルを再SHA照合。正本はexperiments/2026-11-11_context-residual/result.md。

**2026-11-11T08:16:35.954971+00:00 記録容量障害への可逆圧縮対策**: 初回学習83戦11,519更新は検査合格したが、資源B26/Blue/SwitchResidualの記録3,462,527bytes×1.5がcase4MiBを超えて性能未実行。原本・初回R0実ZIP7を保持し、全20原票のcanonical行/型/dtype/buffer/action/hidden/NN/RNG一致を照合したXZへ変更。全streams30,049,644→10,717,356bytes、最大1,207,648bytes。再資源20戦の36MiBを既存additional retryへ予約、旧失敗込み67,243,403bytes/102MiB。GPU追加0・同一候補/547カード/seed/統計境界/1.5倍/case4MiB/22h/16GiB/期限を維持し、実記録時間とメモリを再検証してから未実行性能へ接続する。正本: experiments/2026-11-11_context-compact/README.md。

**2026-11-11T08:05:35.067005+00:00 状況依存残差研究の全工程完了**: R0を選択、実ZIP7戦合格、競技投稿なし。GPU保守累計73986.009秒/22h。全新規原票1875ファイルを再SHA照合。正本はexperiments/2026-11-11_context-residual/result.md。

**2026-11-11T05:18:13.084696+00:00 GPU577/CPU579検査合格・本学習580開始**: 正常8戦32更新と229原票22,832,155bytesを全回収・独立検査・精算。CPU579で実保存recipeのcritic順return,valueを維持したloss/adapter/base315不変・全rolloutを再検査し、20原票176,202bytesを全回収。580 v1を04:40 UTC受付、fresh339から7200秒の学習窓で実行。GPU/予算条件を変えず、学習後の固定CPU資源20→探索160→独立追試360→実ZIP7に状況別gate/有効候補内中心化補正の観測・RNG/通常計測replay一致検査を追加。最終原票監査/成果reviewZIP/GitHub更新は模擬試験3件で未回収拒否・pushのみ再試行・未POSTの枠競合保存を確認。実trained CPU/改善採用は未確認。正本: experiments/2026-11-11_context-residual/RESUME.md。

**2026-11-11 Sol継続・GPU疎通の終了処理修正と全後続接続**: ユーザーが残20%/15%休止指定を解除、AGENTSへ反映しquota自動再開watcherを停止。575はCPUイメージ指定ミスで19.207秒消費、576は正しいGPUイメージで8試合32更新を達成したが最後の二重snapshot待ちにより正常終了せず、全221原票22,827,283bytesを回収。published stepsで余分な保存要求を防ぐv5をstub2試験で検証し577 v1を受付・実開始。失敗累計804.598秒は既存retry1800秒へ計上、残995.402秒、成功smoke2400/main10200を含む全予約78619.225秒/22hを維持。失敗GPU約23.7MB＋bootstrap約5.35MBは追加retry102MiB、正常GPU各124MiBはtraining256MiBへ保持。資源20/探索160/条件付き追試360/実ZIP7を547カード73jobに固定し、main全回収後の候補固定→CPU3枠→1.5倍予測→統計→同一bytes actualZIP→選択ZIP/Desktopまでscriptを接続。7統計/ZIP/scheduler試験、73Notebook構文とPython3.10/3.13のstoredZIP byte一致を確認。実trained CPU/性能改善/採用は未確認。正本: experiments/2026-11-11_context-residual/RESUME.md。

**2026-11-11 CPU契約検査合格・native12接続**: 567失敗原本を全回収・保持し、比較基準のno_grad条件だけを修正。568 v1の22原票9,001,427bytesを全SHA照合し、94観測ゼロ出力/hidden/RNG一致、人工1更新でbase315不変、追加56,994パラメータ、target/mask/上限/CPU strict loadを確認。未学習Zero ZIPを取得。先頭native2戦569 v1を受付、全回収合格後に残り10戦を最大新CPU3件で進めるscriptへ接続。Source497の凍結base学習overlayを準備したがGPU runner/実loss検査は未完成、新GPU/学習0。前窓の自動モデル再開はexit1失敗で、秘密を出さないエラー分類を追加、reset後の成功は未確認。正本: experiments/2026-11-11_context-residual/cpu_contract_result.md / RESUME.md。

**2026-11-11 状況依存残差研究・使用枠省エネ運用を開始**: ユーザーの残り数日で学習/最終ZIPまで進める指示を受け、R0全重み/LSTMを凍結し、合法観測から3成分gateと上限0.5の行動logit補正を学習する単一候補を設計・実装。targetは据置。旧探索4,925ファイル439,076,236bytesを再SHA監査し、未使用追試等2762MiBを新票へ再配分、GPU疎通2400+main10200(実学習7200)+検査retry1800秒を予約。旧上限22h/16GiB/11月14日期限と旧原本・失敗を維持。新2141seed/埋込110payload/固有Python2351を監査・予約済み。CPU契約検査と4セルNotebookを準備したがnative/学習/新POSTは0、改善未確認。成果ZIPは実装checkpointで提出物ではない。ローカルCodex rateLimits/readによる残20%の協調停止とreset後同thread再開をscript化し9境界検査合格、監視起動。実resetを跨ぐ自動再開は未検証、次の再開モデルは消費抑制のgpt-6.1-sol/high、並列モデルは停止。正本: experiments/2026-11-11_context-residual/RESUME.md。

**2026-11-10 GitHub main同期完了**: 未送信916コミット＋引き継ぎ更新を12回の通常fast-forward pushで反映し、remote SHA5c78a5d4…と一致を確認。最大batchの非圧縮blob上界945,509,795bytes、force/mirror/履歴書換えなし。実行原本/旧全文/未追跡原票/既存cache変更を保持。同期原票はexperiments/2026-11-10_agent-handoff/push_receipt.json、移行手順はdocs/AGENT_TRANSFER.md。今回のKaggle新規実行/投稿0。

**2026-11-10 エージェント移行/GitHub同期の準備**: Claude Codeを含む別エージェントへ会話なしで移れるよう、HANDOFFを短い現在地へ整理し旧全文を同階層HANDOFF_HISTORY_20261110.mdへ無変更保持。移行手順・ローカル専用成果物/Input/SHA・R0維持/実ZIP7未完・192h絶対期限・GPU/保持枠・旧494/495監視を明記。読取り専用tools/handoff_status.pyで主要完了票と4成果物SHAを検証。既存submissionログ追記を保持し新版240戦結果を補足、古い運用cache3変更は取消さない。GitHubは916コミット遅延、未送信54499blob/非圧縮4763974268bytes。既知認証値/主要token/秘密鍵/JWT/署名URLのliteral監査で検出0（圧縮観測stream内は未展開）。個別100MiB超0。2GiB/push制限に対応して通常fast-forwardの小分け送信を計画し、force/mirror/履歴書換えは行わない。今後の回収原票/運用一時ファイルはgitignoreへ追加し、既存追跡原本・履歴・未追跡原票はローカルに保持する。新しいKaggle実行/投稿0。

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

**2026-11-04 新ID自動再開へ変更**: ユーザーが「あなたが別IDで自動上げ直し」「今kaggleはNo Active Events」と明示。旧494/495は既知CPU要求の原本SHAを固定して別scriptへ監視委譲し、回収済みには変換しない。検証済みSource497を正とし新IDのGPU初回2群を予約・起動する経路へ変更。開始時の一覧とGPU quota（使用/予約とも0）を `fresh_id_restart.json` へ保存、同時点の匿名行はユーザーの空き枠確認に基づく基準として記録するが旧CPUとの同一性は主張しない。新しい匿名行や版変更は免除しない。サポート回答を必須とした前回説明は、この新ID再開指示では不要。旧CPUの監視再開先は `detached_cpu_watch.pid`、新経路は `source_watch.pid`。498/Ctrain・499/Pmixを11:20 UTCに各v1で自動POST受理（kernelId 142691177 / 142691180）。499は11:20:39 UTCの実処理開始OUT行をSSEで確認。新経路の実native/初回全回収はまだ未確認。

**2026-11-02 監視後続と入力票**: 全4群gate後の全版原票・quota再精算と、本学習用Input票の生成を監視へ接続。再開時は既存Input票と再監査結果の一致を必須にし、改変を拒否する。監視順序・再開・改変拒否を合成原票で検証し、GPU台帳32件を含む関連検査は合格。本学習自動起動・CPU選抜は未接続で、その直前で要対応停止する。旧494/495の受付は不明のまま監視中、実GPU POST/新学習なし。fallback ZIPはR0既存正本と同一SHA、Desktopとsubmissionsの両方を再照合した。

**2026-11-02 Pmix GPU2 Source497回収、494/495受付不明**: 変更前6a924e06。非公開CPU版494 HTTPError/GET404、495 HTTP400/GET404。ユーザー確認では画面に表示なし。09:24 UTC時点で両status APIは「No runs found for this kernel.」、output404/pull403、存在しない対照slugとは異なる。照会原票は保存したが将来受付なし・全回収の証明とは扱わない。識別不能行と旧版を別枠計上して再POST。版270 v1からB26 SHAを照合してInput復元する約465KB方式へ変更。496はInput探索の誤りで失敗・全回収、修正版497は正常終了し全API出力・保存セル・Source全SHA独立検査合格。SHA `4795a9a72138d883ffadf16f53f6bf9be1b176caa37228a62364e841d705f767`。4群templateと段階検査に497を束縛したが起動拒否維持、494/495原本・ロックと監視も保持。GPU POST・実nativeなし、GPU22h/保持16GiBは未承認。Source関連を含む保持案17,022,303,870 bytes。[詳細](../experiments/2026-11-02_pmix-gpu2-release/README.md)。

**同日の追加点検**: 497用の初版GPUテンプレートが旧ZIP名を探索することを発見し、実出力名 `pmix_sources.zip` に修正したv2を固定。旧版は段階検査から拒否。`gpu_readiness.py` は初回2群起動器とseed/release票が未完成であることも明示する。Source監査以外の実GPU試行・native検査は行っていない。

**同日の初回2群準備**: 09:47 UTC再照会でも494/495はstatus「No runs found for this kernel.」・output404・pull403。終端・全回収扱いはせず低負荷監視を継続。Source497中のGPU両群seedと経路seedを照合し、過去2監査の6,674/6,683原本に変更欠損なし。レビュー用seed/release/初回2群候補を固定したが予約・承認・起動票ではない。初回2群起動器、先行全回収確認、2群の永続予約、未受付時のPOSTロック・回収を実装し、模擬POSTとGPU予約30検査に合格。正式seed/release/起動計画、実Kaggle統合、上限承認は残り、GPU POST・実native0。詳細は[作業記録](../experiments/2026-11-02_pmix-gpu2-release/README.md)。

**同日の上限承認と監視統合**: GPU22h・保持16 GiBへの直前質問に対するユーザー「買えてよし」を承認として `2026-11-02_pmix-live-backend/approval.json` / `budget.json` に保存。保持予約17,022,303,870 bytes、旧GPU消費39120.573秒を継承。seed監査を再実行して予約、497/270/401・C0/B26・初期ZIP・Datasetを実APIで照合。`pipeline_supervisor.py` は494/495の全回収後、凍結release作成→GPU初回2群POST→監視・全回収→独立gateを自動実行。各群回収上限128MiB、Notebook保存112MiB。模擬release・模擬API通し検査と台帳30検査に合格、実GPU POST・実native0。旧版不明のため待機中。経路・本学習自動化は未完成で初回gate後に要対応通知する。

**同日の後続接続とfallback**: 初回2群の全原票・GPU quotaを独立照合して精算し、初回release/独立gate/精算票に束縛した経路2群の起動・全4群gateまで接続。再POST系譜では旧版も検査し完了版だけを候補とする。模擬試験でroute2群・精算・改変拒否を確認、実GPU0。本学習自動接続は未完成。ユーザーの成果ZIP要望に合わせ、既存検証済みR0と同一SHAの `learnerr0_e30_20261102_fallback.zip` をsubmissions/Desktopへ作成、新学習・新試合は0。保持追加予約11,175,102 bytesを計上し全予約17,033,478,972 bytes/16GiB。Pmixは監視継続。[作業記録](../experiments/2026-11-02_pmix-gpu2-release/README.md)。

**同日のCPU検査import修正**: v2 GPU templateのCPU検査は `offset_clock.py` の保存名とimport名が不一致で失敗するため、自動起動を一時外して旧Source監視だけを継続。v4では検査script隣に正名で配置し4群の実importを検査、v3生成途中原本も保持。release/gateはv4以外を拒否。別途、本学習1群の3h/最低16完走/1000更新/epoch3・CPU strict読込・host raw監査を候補実装し合成検査。実GPU/本学習・CPU選抜なし。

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

**残り3条件の計測接続・中立性と全回収を完了（2026-10-27 13:55 UTC）**: H4青447/B26赤451/青452v1の通常/計測6完走、採用error0。観測/実NN37・hidden512/行動/報酬/RNG/初期設定/物理・イベント/旧教師値と各14moment block（計42組）のSHA・展開bytesを0許容一致。B26はepoch26/update13125の固定提出Policy1個・4機別hidden、factory/reset各1・cold1・315tensor strict一致、外側推論/抽選/追加forward0。448のfresh初回rewards未定義失敗は80原票365,872bytesとv01を保持し、未定義時だけ0.0を渡す接続補正（既存/step後報酬は維持）。同seed再実行、合格H4青は継承・再実行0。449無応答300秒で450へ同条件再POST、両版全回収。新7保存版649原票14,071,886bytes、継承込み9版843原票18,746,205bytesを独立再監査合格。最大行動0.633222秒/初回1.013871秒/RSS0.956GiB。軽量61件、修正再実行1/無応答再POST1/429 0。全監視・caffeinate終了/実行中・回収待ち0、4条件8診断完了・性能加算0。元15:57UTC期限/全工程9.047465GiB/承認10GiB/CPU再試行80/128MiB維持。R0 ZIP/重み/学習/採否変更0。次はO1学習接続・固定batch検査・GPU枠/全8h確認と疎通。[全結果・失敗対応・残課題](../experiments/2026-10-27_o1-generator-rest/result.md)。以下は履歴。

**実Generator計測・監視全回収と初回1対を検証完了（2026-10-27 12:10 UTC）**: 共通166ソースをprivate444v1へ固定して全回収後、445v1で固定R0対H4赤seed26710000の通常→計測2完走/error0。実学習env/Generator/Rewardとfixed adapterを使い、観測/NN37/hidden512/行動/報酬/乱数/物理279frame/Shot/Hit/旧教師値を0許容一致、実episode/全18moment blockもSHA・展開bytes完全一致。各R0推論956/H4 854、追加forward0。全194原票4,674,319bytes/実4セル/環境/Input/全SHAを独立再検査合格。最大行動0.441661秒/モデル構築＋初回0.852140秒/RSS0.949GiB、native失敗/再POST/429各0、軽量49件合格。13m46s、全監視・caffeinate終了/実行中・回収待ち0。全工程9.047465GiB/承認10GiB維持、残H4青/B26赤青6戦・GPU/学習/性能は未実行。R0敗戦のS0.253846/U−0.492308を独立弾数/イベントから一致計測、性能加算0。凍結設定record_hidden_in=falseを確認（対応コードの存在と有効化は区別、設定変更0）。R0 ZIP/重み/採否変更0。[完了・実測・残課題](../experiments/2026-10-27_o1-generator-native/result.md)。以下は履歴。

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

**Rcap残10戦・全14診断を全回収、ZIPまで継続許可（2026-10-24）**: 409〜413 v1で新10完走/error0/再POST0、初回407/408の4戦継承で全14診断。新885原本17,976,052bytes・初回込み1,235原本42,338,418bytesを保存4セル/実設定/実ZIP/CPU4/private/offline/image/Input/全SHA・独立検査で照合。6比較組とも初期物理/公開RNG/同CPU一致、設定差分は射程table末尾0.5→1.0だけ。初回同方策中立性0許容/拡張帯実Shot15発の証拠を継承。全14最大公式1.021936秒/cold1.042101秒/RSS0.869881GiB、全監視終了。診断スコアを性能/採否へ加算0。新50streamも全byte/行/SHA無損失。Blue得点参照・allowlist/runnerと対戦後親wallを拡張、NN/worker/計測/圧縮は初回同一。全保持API原本/inventory/ZIP2,708,424,254bytes、初回/今回のPOST/SSE/preflight等と最終票余白も保守加算して既保持2,724,590,765bytes。旧最大×1.5・全49job/520カードを下げず再計算し性能2,145,691,197bytes、全将来/ZIP/再試行込み5,138,717,418bytes＝4.78580GiB/5GiB、探索15.3175h/24・追試27.0396h/48で予測通過。他保護相手H4/C0/A25/BM×赤青8条件は未測定、全520未解放。未POST準備a01の原本を保持し版/lastRunTime一致cache継承で冗長照会を修正、失敗対戦/再POSTへ加算0。元ready ZIP保持、known metadata2不整合/C++内部RNG/Public等の未確認事項維持。ユーザーが就寝中、必要な学習・実装・監視を省エネでZIP出力まで継続するよう追加許可。次は固定R探索160戦の保護相手8条件疎通→資源/全回収ゲート→残探索、通過時だけ独立360追試→候補実ZIP7戦/選択ZIP出力。射程比較は元R0重み固定で追加学習を混ぜない。新GPU/P学習も下流全予算不成立のまま起動しない。新段階ごとの時計/原票/全回収を保存し既存時計は延長しない。公式投稿は許可範囲に含めない。
[全14結果](../experiments/2026-10-24_rcap-rest-cpu/result.md) / [完了票](../experiments/2026-10-24_rcap-rest-cpu/completion.json) / [更新資源ゲート](../experiments/2026-10-24_rcap-rest-cpu/resource_gate_final.json) / [追加実行許可](../experiments/2026-10-24_rcap-rest-cpu/overnight_authorization.json)。以下は履歴。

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

## 2026-10-20 R0/R1 CPU公平比較の準備と計時ゲートの事前固定

ユーザーは準備を指示。変更前を空コミットで保存し、既存Agent/原票/設計を変えず別cpu-prepareへ実装。294の確定重み2本をC0ベースpackageへbind、元1770カード/seed/2SE境界は不変。まず新24疎通のH4赤3者1組のみNotebook接続し、初回全API回収後に残21を接続する。後続/性能への入口は未解放。新coldゲートは公式応答と各陣営Policy factory＋初回公式応答を3秒未満、RSS7.5GiB/CPU4/warmupなし。reset/次step等の旧重複上限は診断のまま保持し、旧274を新基準で追認しない。全出力監査器・資源/段階/重み投影・境界等の軽量13件合格、native/ML/Ray/API起動0。24疎通後に固定件数が予算内へ収まるか判定してから性能実行と集計器の原票接続へ進む。監視段階でDownloads最新パッチ結果を確認する追加指示を手順へ保存、今回は未実施。[準備結果](../experiments/2026-10-20_reward-r1-cpu-prepare/result.md)。

## 2026-10-20 R0/R1本学習の完了票を確認し時計照合のみ補正

ユーザーの最小使用指示に従い反復監視を再開せず、完了票/原本だけ確認。294 v1 native合格・1526原本回収済みだが、audit_smokeのdeadline−t0 !=1800が浮動小数丸めで誤拒否していた。別finalcheck/verify.pyで当該比較のみ既存main契約と同じ2 operand ULP boundへ補正し、1ms変更拒否と全原票/API/候補/最終GPU予算を再検査して合格。凍結コード・原本・条件は不変、GPU再実行0。結果は[完了票](../experiments/2026-10-20_reward-r1-main-finalcheck/completion.json)。全監視終了、性能評価/投稿は未実施。

## 2026-10-20 294 v1のfresh8疎通・CPU検査を通過し本学習開始

ソースa59fd05e/実行固定4b25f94eでdefence-ai294 v1（kernel139735475）へ03:53 UTCにPOST一度、保存実4セル/Private/T4/Internet/image/Input照合。準備約453秒後、疎通上限1423.9秒・main/最終検査予約23700秒を表示。fresh8 GPU pair約741.9秒とCPU strict/replay検査約10.0秒を通過し、SSE OUT1205.974でmain_pair開始（約04:14 UTC）。R0→R1各3h・同T4・fresh C0・固定条件を維持。開始の観測であり、群別完走/更新/候補/全SHAの合格認定は全出力回収後に行う。連続監視/全回収を継続し、性能評価/投稿へ進めない。[実行とSSE証拠](../experiments/2026-10-20_reward-r1-main-retry2/result.md)。

## 2026-10-20 replay ObjectRef所有者を保持し、疎通上限の予約計算を整合

293失敗全287原本を373d44d5へ保存。生成worker終了時にLearner.workers.popが最後のactor handleを失い、async replay addのray.getより先にownerが消えた。report mutex/drainは欠損を検出するが所有者寿命を守れない。retry2はrelease時にtupleでactor handleを保持し、元feed/worker/ReplayBuffer/trainの順序・byteを変更しない。実AST/weakref回帰で旧handle pop後消滅と修正版生存、Learner破棄時解放を確認。

失敗実消費を含めGPU3172.483秒、残25627秒。従来の「準備後もfresh smoke最大1800秒を全枠確保」では準備67秒しか許されないが、smokeは固定8戦/各32更新と全検査を完了するゲートであり1800秒学習の要求ではない。両main/ready/drain/最終検査23700秒と最後60秒を先に確保し、既存のsmoke_deadline=min(DEADLINE−PAIR,now+1800)を実timeoutとして使う。1800秒を超えず、残枠が短い場合はより厳しい期限内に同じ全疎通条件を要求する。部分疎通の流用/各3h短縮/8h拡張/最低保存境界の変更はしない。回帰26件合格、runtime差分はhook/GPU消費票/出力先だけ。[結果・照合](../experiments/2026-10-20_reward-r1-main-retry2/result.md)。

## 2026-10-20 本学習292の参照失敗を全回収し隔離回帰を追加

292 v1はセル1でprior_inputをimportできず停止。OUT/helpersだけが検索対象で、ローカル4セル検査には親HEREが残った。全118原本/5,929,706 bytes・内側111・準備107ソース・保存実コード/metadataを独立照合し、失敗/lock保持、完走/更新0。旧全監視終了。修正前d9204965を保存し、新main-retry1へソースのみ複製、OUT検索追加1行と-I別Python回帰を追加して24件合格。旧失敗のModuleNotFoundErrorを実再現し、修正後に実prior_inputで291全ファイルSHAを確認した。学習実装・各3h・seed・保存境界・8h上限は保持し、失敗24秒控除後26288秒で再起動を準備。[失敗](../experiments/2026-10-20_reward-r1-main/failure_audit.json) / [修正](../experiments/2026-10-20_reward-r1-main-retry1/result.md)。

## 2026-10-20 R0/R1本学習を起動・全回収の範囲で実行

ユーザー指示によりlive再確認→build→stdlib/stub/AST23件合格→ef4a084b保存→preflight→a90f6d2f実行固定を行い、defence-ai292 v1（kernel139730700）へ03:24 UTCに一度だけPOST。実4セル/T4/Private/Internet/image/固定Inputを照合。各3h、fresh C0、係数のみの比較、固定seed/相手/採否境界、累計8hを保持。30秒GET/SSE/300秒無応答検出/Macスリープ防止を併用し、終了・失敗含む全回収まで継続する。実開始はSSEのOUT行で確認し、runningだけで成功と扱わない。現在の正本は[main/result.md](../experiments/2026-10-20_reward-r1-main/result.md)。CPU性能評価/投稿は範囲外。

**R0/R1本学習の接続・実行条件確認を完了（2026-10-20、未起動）**: 変更前62c972f3、範囲保存d98b156c。291の全回収449原本と検証済みGPU損失/モデル再構築/終了同期を継承し、本学習4セル/driver/native CPU検査/候補2本bind/独立API全回収監査を接続。新8疎通→CPU検査後のみfresh C0/optimizer/replayからR0→R1各10800秒・同単一T4 UUID、内部B/固定H4・C0赤青、main seed26120000〜22047/replay26124001、各16完走/期限内1000保存更新/3epoch以上、スコアを見ず期限内最大更新を維持。mainも最後のfeed同期と4×完走数replay drainを要求。旧R1全5実行terminalをlive確認、GPU予約0/残22.134h、既使用2487.720秒を累計8hから控除しNotebook26312秒。752秒以内の環境準備、新疎通1800秒と両3h/drain/CPU検査時間が確保できなければ短縮せず停止。旧版未停止時の本学習二重予算を拒否し、終端で実GPU消費も8h検査。5分無応答検出/30秒GET/SSE/Macスリープ防止を接続。軽量23件合格（実4セルは外部境界stub、main台帳は合成、native/model/Ray起動0）。Notebook/Kaggle保存版割当/POST/新GPU/本学習/CPU性能/投稿0。次は起動指示時にlive再確認→build/検査/commit→preflight/実行固定→POST一度→終了・全回収。同Notebookのnative本学習はまだ未実測。
[結果・条件・限界](../experiments/2026-10-20_reward-r1-main/result.md) / [準備完了票](../experiments/2026-10-20_reward-r1-main/readiness_report.json)。以下は履歴。

**R0/R1実GPU検証・全回収完了（2026-10-20）**: 291 v1が両群4戦32更新/エラー0、同T4 UUID、replay各16件・最後のfeed同期、初期物理4対一致、実固定batchの元コード対α1損失/勾配/clip/Adam/priority/target/RNG厳密一致・α0方策valueのみ/両Critic不変・CPU strict load/全replay再展開合格。全444出力＋API5＝449原本62,570,524bytesと実4セル/image/Input/環境/98ソースを照合・独立監査合格。旧290はR0のreportと最後のfeedが並行可能でreplay12件、全442原本保持して失敗維持。report mutexと16件drain同期だけを追加し77c430d9/fed5d4adで再実行、学習式/seed/重み/4戦32更新/16件/strict条件を保持。軽量16件＋5分無応答回帰4件合格。全5回1,179原本160,122,606bytesのSHAを再検査、全terminal・全監視/SSE/caffeinate/無応答検出器終了・回収待ち0。300秒無応答で同条件再POSTする運用もAGENTS/RULESと共通検出器へ保存。GPU予約0・残22.134h、本学習/CPU性能/投稿0・性能改善未判定。次は本dirの修正済み検査器/終了同期を使い本学習binding・予算・全回収を接続確認する。Mac常時稼働不要。
[結果・全原票・限界](../experiments/2026-10-20_reward-r1-smoke-retry4/result.md) / [全体完了票](../experiments/2026-10-20_reward-r1-smoke-retry4/overall_completion.json)。以下は履歴。

**終了時replay drainを同期して291 v1で再検証（2026-10-20、監視中）**: 290 v1は両群4戦32更新/同T4/実固定batch損失・勾配・Adam・priority・RNG検査合格だが、R0報告replay12件でCPU検査不通過。全442原本62,547,402bytes/lockを保持し内外SHA照合。PoolLearner.reportを最後のfeedと同じmutexで同期し、最大20秒で16件drainを要求・受領票追加。学習式/重み/seed/4戦32更新/16件/strict条件維持、旧12件再現と修正・欠損拒否を含む軽量16件合格。新291 v1の実4セル/Private/T4/Internet/image/Input照合、30秒GET/SSE/5分無応答検出とCodexで終了・全回収まで継続。本学習/性能/投稿0。
[修正と最新状態](../experiments/2026-10-20_reward-r1-smoke-retry4/result.md)。以下は履歴。

**5分無応答なら同条件で再アップロードする運用を追加（2026-10-20）**: ユーザー指定をAGENTS.md/RULES.mdへ保存。起動POSTまたは最後の新規保存版ログから300秒でretry_required、running/API接続成功ではタイマーを戻さない。共通response_watch.pyは30秒間隔で検出し、検出時のPOST lock/実行記録/監視bytesとSHAを一度保存。再POST自体はCodexが許可済みランチャーで実行するため、検出器のみを自動POST済みとは報告しない。旧版の手動停止を必須とせず、未停止版も監視・全回収を継続し、実行枠/利用枠/事前予算は保持。299.999/300秒境界・進捗による延長・終端優先・二重要求防止/原本保全の4回帰合格（stdlibのみ）。290 v1はsetup/environment合格・smoke実行中、無応答監視10587を追加、GPU合格/全回収は未確定。

**GPU疎通を290 v1へ再アップロード（2026-10-20、監視中）**: 289 v1の停止cancelAcknowledgedと全5原本393,014bytesのSHAを確認・旧lock保持。準備済みretry3を新規290 v1へPOST一度、実4セル/Private/T4/Internet/image/Input照合。重み/seed/係数/各4戦32更新/strict条件保持、軽量13件合格。GPU quotaは予約0/残22.656hで289停止後は起動前値へ戻り、待機中の暫定増分は確定使用へ加算しない。30秒GET/SSE・スリープ防止とCodexで終了・全回収・独立監査まで継続。実開始/合格は未確定、本学習/性能/投稿0。
[実行と最新状態](../experiments/2026-10-19_reward-r1-smoke-retry3/result.md)。以下は履歴。

**ユーザーの再実行指示を受けretry3を準備（2026-10-19、289停止確認待ち）**: 再アップロード済み289 v1は約1hでrunning/SSE0、実処理開始未確認。新規retry3は実行名/Notebook名だけ変更し軽量13件合格・コミット済み、POST0。公式Kaggle PR1173のmaintainer説明によりpush版数と停止session IDは別物で、当該IDは公開APIから取得できず版数1で停止しない。ユーザーへWebのStop Sessionを依頼済み。289の30秒GET/SSE/スリープ防止は稼働し、終端・全原本回収後に新規起動する。新旧とも本学習/性能/投稿なし。
[最新の準備状態](../experiments/2026-10-19_reward-r1-smoke-retry3/result.md) / [公式の停止API制約](https://github.com/Kaggle/kaggle-cli/pull/1173)。以下は履歴。

**ユーザー停止後、GPU疎通を289 v1へ再アップロード（2026-10-19、監視中）**: 288 v1は開始前cancelAcknowledged、Native出力0/API原本5件393,014bytesを全回収・SHA確認し旧lockを保持。新規289 v1へ同じ修正済み検査器/重み/seed/α0・1/各4戦32更新/固定相手/単一T4で一度だけPOST。保存実4セル/Private/T4/Internet/image/InputをGET照合。軽量13件合格、実処理開始とGPU合格はまだ未確定。30秒GET/SSEで終了・全回収・独立監査まで継続。本学習/性能/投稿は未開始。
[最新状態](../experiments/2026-10-19_reward-r1-smoke-retry2/result.md)。以下は履歴。

**R0/R1固定batch検査のNN構築設定を修正し再実行（2026-10-19、native検証待ち）**: 287 v1はR0の4完走32更新後、検査器のPoolStrictModel再構築でmissing Linear4/Linear2 keys。モデルの__init__がself.model_configのactor/criticへ出力層をappendするため、構築後設定を再利用すると二重追加することを実ソース/ASTで特定。strictロードや重みキーを緩めず、SHA固定C0/model_config.json（元GPU270 training_specと同一）＋captured runtime2情報から復元する検査器へ修正。失敗278原票34,218,652bytesと全batch/lockをe1ff3482で保持、GPU実使用608.651秒を予算へ残す。別retry1で修正506c7d3d・回帰込み軽量13件合格、学習train.pyのbyte/seed/α/両Critic/priority/同T4/4戦32更新を維持。288 v1/kernel139616520へPOST一度、queued/実開始未確認。8戦成功加算0・本学習/CPU性能/投稿0。最新はretry1の実行状態と結果を優先。
[修正後の状態](../experiments/2026-10-19_reward-r1-smoke-retry1/result.md) / [失敗原本と原因](../experiments/2026-10-19_reward-r1-smoke/failure_analysis.json)。

**項目別報酬分析とR0/R1の実装・設計確認（2026-10-19）**: 1e3e3b0dを基点に8e47b296で実装範囲を保存して着手。D0全392原票/26,803,273bytesと報酬コードSHAを照合し、返却25,125項目を再構成。C0敗戦2条件の1機平均総量は1.7681/1.0023、前進ピーク2.1169/1.7879、生存0.2。前進最高点の加点は後退で取消なし、生存は終局時なのでpAlive単独変更は選ばない。正の総量だけで誤学習/advantage/勾配対立を断定せず、既定R1の方策return加算α1→0を実GPU270原本の1右辺差で実装。Critic/TD-UPGO/priority/entropy/重み/報酬を保持。両群の内部armをBに保持し実相手選択でH4/C0赤青4周期確認、共通replay Python/NumPy seed追加。疎通26111000〜03/main26120000〜22047、replay26115001/26124001、初回R0→R1を固定。84ファイルの隔離payload生成、Kaggle実batch損失/勾配/Adam/priority検査と両群4戦32更新手順、固定1770カードのseed単位SE/全採否集計を実装。stdlib/stub/AST27件合格、native/GPU故障注入/学習/API/性能追加/投稿0。新規GPU全回収binding、main8h/同UUID/保存選択の実行回収接続、CPU計時/24疎通/原票監査接続は残る。今回R0と旧B26は共通乱数条件が違うため「係数だけの差」と呼ばない。Agent/重み/ZIP/旧原本/事前採否保持・実行中0。
[分析・原票と限界](../experiments/2026-10-19_reward-r1/result.md) / [公平比較の確認](../experiments/2026-10-19_reward-r1/design_review.md)。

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

# 意思決定ログ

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

## 2026-10-17 00:23 JST — adapter最初2戦を260で起動、自動回収監視を開始

実装156a0e5/実行固定915895f後、defence-ai260 v1/kernel139048325へ一度だけPOST。GETでrunning、保存実4セル/固定image/CPU/Private/offline/Input226 v1＋新版Dataset v1を照合。native回収0/4・性能0。
監視24515/caffeinate24516生存。初回全原本/API合格後に青2戦を解除・記録・起動し全回収する。異常時は原本保存後停止、GPU学習/投稿へ進まない。
[実行・最新状態の参照先](../experiments/2026-10-16_pool-runtime/result.md)。

## 2026-10-17 — CPU比較器/FrozenL50学習用adapterを実装、就寝中の4戦起動を許可

変更前eb90a52、事前計画ead37ab。完全な候補組を同CPU内の新規processへ割り当て、初回回収・段階時計・原票・容量・重み同一性を検査する比較器を実装。
固定相手は元提出CpuPolicyをそのまま1回呼び、外側ModelWrapperのNN/hidden/標本化を通さない。実Generatorの既知ASTへ接続し、独立replayは学習4機だけを保持する。
実Generator/ReplayBuffer ASTのstub実行を含む軽量10群合格、native/学習/ローカル重み読込み0。既存ZIP/報酬R0/NN/重みは不変。
ユーザーの就寝中指示により赤の最初2戦を直ちに起動し、全原本/API検査合格後に青2戦を自動起動・回収する。失敗時は原本保存して停止、性能加算なし。
実GPU生成ループ/新版GPUランチャー/各3hのA/B学習/新規重みは今回未完了。NR1固定8動作も別枝の0/8。
[実装と実行状態の参照先](../experiments/2026-10-16_pool-runtime/result.md)。

## 2026-10-16 — H4/固定L50の主比較と相手分布A/B学習を事前固定、実行は未開始

ユーザーの「比較実験と学習条件の事前設計」により513abdfを基点に設計を保存。
主相手H4/固定L50を等重み・赤青等重み、BenchMarkは探索5/追試10 seedの補助へ変更した。
NR1の元規則/支持/8動作は不変。新L50相手4動作を加え、主160＋BM20探索→主400＋BM40追試→ZIP7。
旧BM主160戦や予約seedを上書きせず、性能比較から新計画を使う。NR1の大規模追試をT1実装/学習の前提にしない。

T1は元L50からA=既存Initial/更新中自己/過去コピー生成、B=固定H4/固定L50各半分、同じT4 UUIDで各3h。
元L50実行原本を全照合し、現yamlのbatch16/replay3000を流用せずbatch4/replay64/20000を固定した。
報酬R0とAgent/NN設定も固定。個機pAlive加点はあるが、勝敗±1は別outcome経路に存在。「勝利報酬なし」と断定しない。
因子は相手生成方式全体であり、H4追加/相手固定/自己対戦排除の個別効果は分離できない。
旧NaN原因は未確定、数値診断を両群で維持。共通barrierから3hまでに保存完了した最大更新checkpointだけを選び、得点を見た重み交換を禁止。
FrozenL50 adapterの元Policyとの中立性4戦→GPU疎通8試合/各32更新→主学習→3重みCPU18疎通。
CPUはC0/A/Bで20seed主240＋BM30探索、別50seed主600＋BM60追試。
候補−C0の主正2SE/相手別非負/色・BMの負2SEなし/原票・制限・エラー0を要求し、SE0は改善確定にしない。
探索でeligible差最大1本を選ぶ（完全同値A）、追試不通過後の他候補への差替えなし。
候補改善とB−Aの効果を別判定し、学習手法自体の独立run再現性も未確認として残す。

全1598CPUカードは全後段通過時の条件付き上限、うち既存NR1動作8を含む。既存使用/予約433と新CPU145 seed重複0、GPU範囲も別。
NR1新比較2者とT1の3者blockを同CPUで完結、6順序の先行数差1以下。最初1組回収後最大4/5枠、探索24h/追試48hの起点は固定。
GPU8h=準備60m/疎通30m/主360m/終了10m/検査保存20m。出力計5GiB、予備10GiB。
原本/ZIP/NR1コード/新版InputのSHA、全カード/seed/実設定/統計境界/欠損拒否/候補差替え禁止を静的検査合格。
既存Agent/重み/ZIP/選択/失敗原本を保持。新native/モデルロード/学習/API/POST/提出/性能追加0、NR1は0/8のまま。
次は新CPU比較器/FrozenL50学習adapter/新版GPU環境とA/Bランチャー、具体実行bindingの実装。今回はその実装や起動は行わない。

[全事前計画・採否・上限](../experiments/2026-10-16_pool-and-training-plan/plan.md) / [全カード・静的検査](../experiments/2026-10-16_pool-and-training-plan/result.md)。

## 2026-10-16 — 中級セミナー全資料と15/21時Publicを確認、学習更新と相手分布の比較を優先

DesktopのセミナーZIPを32本文ファイルへ照合。画像24/24を個別原寸目視、MD全文を読んだ。
動画7本は音声なし・各3抽出フレームを確認した範囲で、全編確認とはしない。全原本SHA/画像別要点/実コードとの照合を記録。
Downloadsの新Public4原本7,731,025 bytesをbyte/SHA一致で回収し、Decimal60桁と独立float/fsum/CSVで全40明細を検査、error0。
H4は15時1459.08009897056→21時1470.3346517629955、L50は1533.3105724329935→1543.7240952627365。
15時明細H4 2勝8敗/L50 10敗、21時H4 3勝7敗/L50 3勝5敗2分。L50の15時全敗が3〜4機残存、H4の21時全敗が2機以下。
H4全20明細14,509標的判断は固定ZIP条件と一致。系列消失/残弾/推定射撃機会は事後診断で、死亡時刻/実射撃可能/因果を確定しない。
ヘッダ各バッチ+5に対し明細10。赤青2戦を平均して5組とする仮説は今回の増分と両立するが、ID/集計仕様がなく未確定。集約バグと断定せず、明細の独立合算もしない。

メモの最終相手BenchMark除外、相手/報酬/初期状態を構造より先にという知見を重視。公式本文を独立更新確認したことにはしない。
L50は既にLSTM/SetTransformer/Track2D角速度を利用、step3秒・元batch4。これらの導入を新規改良として数えない。
過去H4混合B42は160戦で対H4差−0.39 SE/不採用を保持。単なるH4追加の再提案を避け、v1.1.0で固定L50も含む学習相手分布の単独比較を設計する。
NR1は固定8動作の短期枝として保持/native0/8。旧計画の規則・カード・採否は改変せず、その後の多数戦はH4＋固定L50の主相手を含む別事前計画へ見直す案。
学習条件/報酬/入力/構造を同時変更しない。NaNは非再現でも原因未解決、既存数値診断を維持。正式レポート5軸と過去講義の軸、メモの全体0点表現を区別する。
Agent/重み/提出ZIP/両選択と過去記録を保持、新規native/API/学習/投稿/性能追加0、実行中0。今回は資料確認・解析・方向性設計まで。

[全確認・原本・独立監査](../experiments/2026-10-16_seminar-and-public-review/result.md) / [今後の比較・学習・レポート設計](../experiments/2026-10-16_seminar-and-public-review/direction.md)。

## 2026-10-16 — NR1の標的変更と固定8戦の動作診断を実装、native未実行

ユーザー指示により変更前870be59を保存し、実験用NR1フックとPhase2 Notebook2本を実装。
元NN全射撃ゲート成立時にだけraw RNormの厳密な小さい標的へ変更し、操縦・射撃条件・重みを保持。
発射時刻の書込み前へ接続し、実標的の履歴/one-hot/Fire/control指令を検査する。元ゲートのepoch挿入は保持し、変更元に実発射時刻を書かない。
Phase1全882原本のサイズ/SHAを再照合。機械的支持選択はBM赤26101214/408秒RedF1、青26101210/201秒BlueF1、H4は26101502赤青。
元L50/NR1の8カード・枝・支持原本と候補SHAをbindingへ固定し、最初1対の回収合格後だけ残3対を解除する。
実ZIP AST/スタブ/異常系を含む軽量17群合格、Phase1の20 shadow提案を独立順位計算で再現。
Kaggle 0/8戦・新規API/POST/学習/性能追加/提出0、native介入・前一致・実時間/RSSは未確認。
既存H4/L50/重み/ZIP/両選択と過去の原票を保持。次は最初2戦の実行と回収。実行中/回収待ち0。

[実装結果・固定8カード・検査と未確認事項](../experiments/2026-10-16_nr1-behavior/result.md)。

## 2026-10-16 — 初回12件/完走20戦の中立性を全確認、次の動作診断枝をNR1へ

ユーザー指示の残り初回10件＋完走20戦を253〜259各v1で直列実行し、11:52:34 JSTに全回収・独立検査完了。
前回252込み882原本/105,661,768 bytes、実4セル/環境/Input/全SHA/最新GET一覧・ログの全8版一致。
全16対の共通94,364行/物理9,285フレーム/真値289イベント/NN/hidden/公開RNG/原得点が許容誤差0で一致。
エラー0、保守最大2.680274593秒/RSS936,161,280 bytesで制限内。TIMEUP両陣営の0.5点と既知護衛喪失両陣営を実再現。

LI1提案変更19判断はあったが、必要なH4射手対応・発射前支持は0。NR1は20判断、BM赤12/青6の機械支持を満たし、固定優先規則による次の枝はNR1。
スコアやPublicで枝を選ばず、候補採用/動作/探索/追試はまだ行わない。判断件数は独立性能標本でない。
次はNR1の動作bindingと固定8戦の診断を実装する。重み/Agent/ZIP/両選択/既存成績と250/251失敗原本/lockは保持。
C++内部RNG直接取得とnative CRS独立再実行/完全無計測対照は範囲外のまま。Kaggle以外のnative/新規学習/性能追加/SIGNATE再提出0。
監視7181/caffeinate7182は正常終了・実行中/回収待ち0、Mac常時稼働不要。別件6:00 PublicのH4 NoContest1件の原因・責任側は原本に記録なしで未確定。

[全原票・全対・支持と限界・次の作業](../experiments/2026-10-16_loss-diagnostics-remaining/result.md)。

## 2026-10-16 — 6:00 Public両ログ回収、H4 NoContest1件を得点集計から除外

ユーザー報告/原本先頭ともH4 1495.5140916619762、L50 1580.722022964613。前回比+8.0964290944308/+56.0596565600854、差L50+85.2079313026368。
2原本2,785,308 bytesをDownloadsとSHA一致で保持。H4の10番目はNoContest/error=true/0step/NOTYET/両得点0/numAlives空/ログ空配列、原因・責任側未記録。
旧集計器はNoContestを拒否したため、正常明細と分ける対応を追加し、0点や敗戦へ変換しない。H4正常9件3勝4敗2分/平均0.454232 SE0.095681、L50正常10件5勝5敗/平均0.491924 SE0.103769。
ヘッダは各13件・H4無効0で不一致を保持。前回より各5件増だが明細各10件、全内容fingerprint一致0、対象期間/ユニーク対戦数はIDなしで未確定。
Decimal60桁と別float/fsum/Counter/CSV検査一致。NoContest1件だけでH4自身の不具合やL50の統計的優位を断定しない。両選択/ZIP/Agent/重み/基準性能を保持。
中立性検証の253以降は引き続き別に実行・回収し、Public回収を学習/固定seed性能追加に数えない。

[原本・全明細・独立検査](../experiments/2026-10-16_public-batch-0600-recovery/result.md)。

## 2026-10-16 — 診断処理2箇所を修正、最初の通常/記録1対の中立性を実確認

250は環境検査用SubmissionAgentの配置漏れでworker前停止、251はreference初回完了後、recordedのl50_viewがEpochをTimeと誤認してresetで停止。
失敗原本41/69ファイルとlock/元コードを保持。前者は元ZIP展開、後者は公開Epoch.origin.valueの取得へ修正し、実関数/配布C++契約を軽量20群へ含めた。
変更前b14c8aa、修正2644815、起動固定a0d1c61、252 v1/kernel138882327へ同seed/2カード/制限でPOST一度。Agent/NN/重み/提出ZIP/規則を変更せず、CPU/seedの成績選別はしていない。

252 complete、72出力＋API5原本/5,043,547 bytesと全SHA・実4セル/固定image/CPU/Private/offline/Input版/最新一覧/ログを独立照合。
L50/BM Red seed26101501の初回通常/記録2件、NN各4/構築各1/hidden512、共通15行/物理2フレーム/公開RNG/行動が厳密一致。
保守的最大1.366849611秒、RSS0.857853 GiBで制限内。LI1/NR1 shadow4判断/各変更0、適用変更0、真値イベント0。
記録側の単発時間が通常より短くても高速化効果とは扱わず、cold初回2/12件の中立性だけを確認した。
C++内部RNG/全試合/実イベント/仮説支持/勝敗改善は未確認、完走0/20・性能0。提出2候補/両選択・既存成績を維持。
01:18:23 JST監視2638/2639終了、後続未開始・実行中/回収待ち0、Mac常時稼働不要。
正本はretry2、次は残り初回10件＋完走20戦。CPU5本可能との報告は保持するが、同CPU対を別Notebookに分けない。

[修正原因・全原本・独立検査・残る範囲](../experiments/2026-10-16_loss-diagnostics-cold-retry2/result.md)。

## 2026-10-16 — Phase1最初のcold1対を固定CPUで開始

ユーザー指示によりL50/BM Red・seed26101501のreference/recordedだけをdefence-ai250 v1/kernel138875670へPOST一度。
全ページ所有一覧で未使用slugを確認し、固定Input226 v1/新版Dataset v1の状態と版、実保存4セル/image/CPU/Private/offlineをAPI照合。
起動固定a0c9ee9・受理/GET監視3b7b7af、元診断実装523938c。通常/記録を同Notebookのfresh processで順次実行する。
CPU5並列可能との報告は後続計画用に記録し、この同CPU1対を別Notebookへ分けない。
00:32 JST頃はrunningで途中ログ/出力未公開、prefix0/2検証・完走/性能追加0。監視364/caffeinate365稼働。
再POST/CPU再抽選/後続起動なし。終了版の全原本回収と独立検査まで続け、結果を更新する。

[起動・回収記録](../experiments/2026-10-16_loss-diagnostics-cold-pilot/result.md)。

## 2026-10-16 — 敗戦診断の読取り接続とLI1/NR1 shadowを実装

変更前2559af4の固定計画から、Agent/重み/提出ZIPを変更せずPhase1専用フックを追加。
LI1は既存共有観測だけで60km/120秒侵入・同時刻担当1機を選び、MWS時の担当移譲をしない。
NR1は元標的の元ゲートが全成立したときだけ、float32格納前の既存raw RNormでshadow順位を計算する。
射撃条件の元式を一度ずつtapし、短絡は未評価。真の役割/Shot/Hit/Crashは対戦側に隔離して事後照合する。
通常/記録のNN/hidden/行動/公開乱数/物理/原スコアを同CPU・固定Python3.10で厳密比較し、不一致を許容差で通さない。

実ZIPのdeploy/相対観測関数、配布C++イベント引数、担当/reset/陣営分離、異常系、回収SHA、初回セルのZIP再現を含む軽量19群合格。
8個の4セルNotebookに12初回prefix＋20完走を固定し、最初の通常/記録1対のAPI原本回収合格を後続解除条件にした。
初回モデル構築と記録費用込みの保守的3秒・7.5 GiB、2 GiB出力/空き10 GiB、各戦1800秒/各job4時間/全体24時間を検査する。
manager全体のシリアライズは管理状態を変更するため使わず、C++内部RNGの直接取得は未実装と記録する。
native CRS変換は呼出しと結果を記録し、幾何/角順位をworkerで再計算するが、保存状態からの独立native再実行ではない。
実native初回0/12・完走0/20、新規POST/学習/性能追加0。動作候補/Phase2 bindingは未実装、支持による枝選択も未実施。
次は最初のL50/BM Red初回1対をKaggle固定CPUで実行・回収し、接続と費用を確認する。

[実装・検査結果](../experiments/2026-10-15_loss-diagnostics/result.md) / [実行・回収手順](../experiments/2026-10-15_loss-diagnostics/README.md)。

## 2026-10-15 — 敗戦型別LI1/NR1の分岐と元L50対照の独立追試を事前固定

**敗戦型別の次実験を事前設計（2026-10-15、未実装/未実行）**: 第一候補LI1はL50で観測した侵入機への1機迎撃、変更はnative deployのturnのみ。半径60km/120秒窓を未検証の1組に固定、共有cacheは陣営/時刻/epoch分離・NN入力/重み/射撃/MWS/境界を保持。Phase1で許可航跡の射手を敵の護衛向け発射前に観測し実turn差が出るH4赤青各1件を要求。LI1未支持かつ既存機械条件成立時だけNR1、合成/成績での枝選択なし。H4条件付き経由点shadowはPublic既存勝ち#04に1機会のみ・7敗機会0で先行実装せず。5段階は12初回＋20診断→8動作→20seed160探索→別50seed400追試→ZIP共通4戦/LI1のみ同型1戦、最大593完走（NR1は592）。追試は元L50を全条件の対照にしL50枠の改善判定、H4置換は別。主対応差正2SE/副平均非負/相手陣営負2SEなし/エラー0。既存固定使用/予約360seedと新73重複0、2ZIP/内部SHA/17資料/行列を静的検査済み。旧13Oct規則/予約/300戦とPublic原本保持。新規POST/対戦/学習/Agent・重み・ZIP変更0。次はPhase1の読取りフック・厳密中立性・shadow・最初同CPU1対のNotebookを実装。
[5段階の計画・仮説・採否・カード](../experiments/2026-10-15_loss-driven-plan/plan.md)。

## 2026-10-15 — Public戦績の単純省略説を除外、H4/L50の敗戦型を分離

**Publicログの集約不一致と敗戦型を診断（2026-10-15）**: ヘッダ3勝に対し明細2勝のため両候補とも任意8件の全45通りで一致0、全10件を含む累計としても敗数不足。単純な2件省略説を除外、対象期間/更新時点等の原因はサーバー情報不足で未確定。21:32のリーダーボード画像に勝敗列はなく補完不能、運営への確認文案を未送信で保存。H4実ZIPの条件と全7,169射撃要求が一致。7敗中5件で中央2/3の両系列が先に消失、6件で残弾あり推定護衛射撃条件の機会なし、4件で外周1/4の片方に観測上の残弾減少なし。勝ち例にも消失/未発射はあり因果は未確定。L50は7敗すべて残存3〜4機、H4は5/7敗が0〜1機と敗戦型が異なる。両選択維持、H4の攻撃機会形成とL50の護衛喪失時配置を別仮説へ。原本/旧計画/採否/Agent/重み/ZIP不変、新規対戦0、基準300戦追加0。
[診断・図・根拠・確認文案](../experiments/2026-10-15_public-loss-diagnostics/result.md)。

## 2026-10-15 — 21時Publicログ回収、集約戦績と10明細の不一致を保持

**21時バッチ後Publicログ2本を回収（2026-10-15、ユーザー報告と原本）**: H4 1487.4176625675454（前回比−46.6274005480416）、L50 1524.6623664045276（＋16.6733519006476）、現表示L50＋37.2447038369822。各10明細を直接数えると双方2勝7敗1分・全20明細error=false。一方で先頭recordはH4 3勝5敗/L50 3勝4敗1分の各8件で不一致、原因未確定・合算禁止。H4は10件ともステップログあり、L50は全10件logs={}。原本計3,857,830 bytesをDownloadsとSHA一致で保持し、60桁Decimal/CSV/JSONへ集計。相手ID/共通seed/対戦IDなし、原票の平均はH4 0.318216(SE0.079988)/L50 0.380686(SE0.077632)だが統制比較へ流用しない。両選択を維持、次バッチの原本/Public変化と集約不一致・L50赤0勝5敗を追跡。新規実行/投稿/モデル・ZIP変更0、基準300戦への加算0。
[回収原本・全明細・不一致・次の判断](../experiments/2026-10-15_public-batch-2100-recovery/result.md)。

## 2026-10-15 — Publicスコア欄・両チェック・実行結果okを画像確認

**Publicスコアと両選択を画像確認（2026-10-15 19:27のユーザー提供画像）**: 投稿ファイルのPublicスコア欄はH4 1534.045063115587、L50 1507.98901450388（H4 +26.056048611707）。両チェック/2/2、投稿日時はH4同日18:47:16/L50 18:47:06を確認。Publicという表示は確定、参加者戦の件数/勝敗/原票は未確認。メモ画面には実行結果okのみで、この2枚に対戦ログ取得ボタンは見えない。先のREADMEに基づく取得案内を現行UIの場所確認済みとは扱わない。両選択を維持し、バッチ後のPublic変化を観測する。新規対戦/投稿/選択操作/モデル・ZIP変更0。
[画像確認と訂正](../experiments/2026-10-15_evaluation-rules-and-results/result.md#1927のスクリーンショットで確認した訂正)。

Publicの表示はユーザー訂正だけでなく実画像で確認した。初期検証由来という可能性をPublicの確認に代えて説明しない。一方でPublic表示だけから参加者戦の件数/勝率や統計的優位を推定しない。メモアイコンの画面には実行結果とメモがあり、勝敗ログのダウンロードではなかった。競技本文と画面の汎用説明の差は保留し、両選択を維持する。

## 2026-10-15 — 両候補の選択と現行評価本文を確認、初期レーティングと定性0点の解釈を訂正

**現行評価本文と両候補の選択を確認（2026-10-15、ユーザー提供）**: H4/L50両方が評価対象に選択済み。最大2本が1日3バッチ（案内6/13/21時、TZ明記なし）各約10戦、選択が対戦表へ反映された後に実行。1日6本提出と同時評価2枠を区別する。「Ok」だけでは勝敗/件数不明、1534/1508はデフォルト検証由来の初期レーティングの可能性もあり、参加者戦の優劣には未使用。配布v1.1.0 READMEとローカル文書の全bytes一致を確認し、投稿画面から取得するログのscore/record(win/loss/draw/nocontest)を確認先と特定。UIボタン位置は未確認、ログは各バッチで上書き・初期検証の詳細logsなし。評価期間は初期スコアへリセット/各約600戦/選択変更不可。MLなし2軸＋RLなし報酬軸の計60点が0で、ルールのみなら定性全体必ず0という旧解釈を訂正。主要スコア式/環境/制限は現行と一致し、本文を理由にZIP再作成しない。新規投稿/選択操作/対戦0。次はバッチ完了後の両投稿ログ取得、見当たらなければ投稿済みファイル画面から場所確認。以下は以前の履歴。

2枠が自動で両方選ばれるとは限らない規則のため、ユーザーに選択状態を確認し、両方選択済みという回答を受領。こちらからサイト操作は行っていない。先の26.06差は初期値の可能性もあり、参加者間の実測比較の根拠へ昇格させない。日次6投稿枠と2評価枠を分け、基準の蓄積を優先する。過去の講師発言を理由にレポート全体0と断定せず、最新の貼付規則が明示する3軸60点0を優先する。L50サンプル構造そのままで独自NN構造の得点を保証しない。評価点獲得のためだけの不必要な作り替えはこの作業では開始しない。

[現行ルールと結果の見方](../experiments/2026-10-15_evaluation-rules-and-results/result.md)。

## 2026-10-15 — 初回投稿後の2候補の数値と日次6回を記録

**H4/L50の投稿後レーティングと日次6回を受領（2026-10-15、ユーザー報告）**: H4 h4_20261013_candidate.zip=1534.045063115587、L50 learner50_20261014_candidate.zip=1507.98901450388、差H4−L50=26.056048611707。表示値ではH4が上、H4第一候補/L50追加比較候補を維持。投稿済みの報告として記録するが、実投稿/評価時刻・試合数・順位・無効/エラー・サーバー画面/原票は未取得で優劣確定はしない。日次上限6回をユーザー報告として採用、リセット/失敗時枠消費/今日の使用数・残枠は未確認。既存2候補を観測し、新しい有望候補1〜2本/日と修正余力を目安に運用、同一ZIP再投稿や枠消費自体を追試/目標にしない。今回新規投稿/Kaggle実行/性能標本追加0、次は両候補の消化対戦数・無効/エラー・相手別原票確認。以下は以前の履歴。

日次6回というユーザー報告は従来未確定だった上限の更新として扱う。今回のレーティング差は同じ相手/試合数の比較か不明で、ローカル固定seedの対応SEと混ぜない。H4維持とL50比較を継続し、まず実対戦原票を確認する。今日の使用枠やリセット時刻を推測して枠を使い切る計画にはしない。

[記録と今後の運用](../experiments/2026-10-15_first-submission-ratings/result.md)。

## 2026-10-14 — L50追加比較候補の最終ZIPに新版オフライン4戦合格

**L50提出ZIPの新版オフライン4戦・独立検査完了（2026-10-14）**: 248/249各v1 complete。実ZIPをFinalL50へ展開しBM/H4×赤青4戦・エラー0、全230原本/37,487,669 bytesのSHA、実4セル/固定image/CPU4/Private/Internet Off/Input226 v1＋新版Dataset v1、実4関数/reset/actualPolicy/Scope実呼出し復元を別stdlib監査で照合。初回込み行動最大0.377951547秒、RSS0.857880 GiBで3秒/7.5 GiB内。learner50_20261014_candidate.zipは4,539,323 bytes・SHAe5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994、Desktop同一。固定重み/config/NNは保持、初回短縮2ファイルだけ反映。指定torch2.7.0公開ソースのmask ASTも一致。最新GETで両保存版/4セル/Output一覧/ログ不変。submission_zip_offline_verified・未提出・性能加算0、H4を第一候補/L50を追加比較候補として保持。21:06:31 JST監視完了、92816/92817終了・実行中/待機/回収待ち0、Mac常時稼働不要。旧246/247は対戦前の検査器不備として原本/失敗/lock保持、今回4戦へ加算しない。実投稿サーバーのwheel/受理/順位は未確認。次は投稿開始後にユーザーがH4/L50を提出し受理・相手別原票を確認する。研究用L50中立性/既知TIMEUP診断は別に未実装。以下は以前の履歴。

4戦は1勝1敗2分（BM赤0.5/青0.723888889、H4赤0.341333333/青0.5）。包装/制限検査として扱い、性能標本へ加算しない。新版300戦の主+3.156SE/副−2.234SEによるH4維持を変更せず、L50は本番相手依存の比較候補として準備する。旧L50 ZIP、元モデル/設定、旧検査器の失敗2件を保持。最終提出候補の重み・NN出力規則は変えず、239/正式300戦の短縮と同bytesの2ファイルを梱包した。指定Torch公開ソースとのAST一致は確認できたが、投稿サーバーの独自変更/実受理は別確認となる。既知TensorFlow依存metadata競合2件は環境原票に保持。

[全原票の独立監査](../experiments/2026-10-14_l50-final-zip-recovery/result.md) / [最新実版GET再照合](../experiments/2026-10-14_l50-final-zip-recovery/live/verification.json)。

## 2026-10-14 — Probeの不要なpsutil依存を除去、実Probeのstub回帰を追加

**L50最終ZIPのProbe保存をstdlibへ修正し再開（2026-10-14 20:40 JST）**: 旧247 v1も対戦前のProbe importで停止。runtime.saveがCPU venvにないpsutilへ間接依存した。旧246/247の全原本/失敗/lockと実戦0を保持。Probeはjson/Pathだけで保存、実Probeをnative部分だけstubにしruntime/psutil等のimportを拒否した模擬環境で実行/4関数/保存を検査する17群へ拡充し合格。実装6935993、ZIP/重み/4カード/seed26101401/環境/制限は無変更。248最初1戦→原票合格後249残3戦を開始、監視92816/caffeinate92817稼働・旧92454/92455終了。検証0/4・未提出/性能0・H4維持。終了までMac電源/通信・蓋を開く。以下は以前の履歴。

H4のProbeはstdlib JSONで保存していた。移植したL50 Probeへruntime.saveのimportを追加したことで、親NotebookのPython3.12にはあるpsutilがCPU venvにもあると誤って仮定した。CPU依存を追加せず、検査器だけをstdlib保存へ戻した。実Probe全体をnative部分だけstubにして実行し、不要なruntime/psutil等のimportを拒否し、4関数/reset/JSON原票を検査する。対戦前の検査器エラーであり、L50の強さや3秒失敗ではない。

[失敗原本](../experiments/2026-10-14_l50-final-zip-check-resume/result.md) / [同一ZIPの修正後検査](../experiments/2026-10-14_l50-final-zip-check-resume2/result.md)。

## 2026-10-14 — Probe呼出し名の不備を保存し、同じL50 ZIPの検査を再開

**L50 ZIP検査のProbe参照を修正して再開（2026-10-14 20:29 JST）**: 旧246 v1はhelpers/probe_h4.pyという欠損参照で対戦前停止（環境復元・ZIP展開まで到達、実戦0）。全95出力＋API6原本/失敗/lockを保持。ZIP/13内部SHA/重み/seed26101401/4カード/環境/3秒/7.5 GiBは無変更、検査器の呼出し名だけ修正。欠損helper拒否を加えた軽量16群に合格、実装8c06785で247最初1戦→原票合格後248残3戦を開始。監視92454/caffeinate92455稼働、旧92081/92082終了。0/4・未提出/性能0・H4維持、終了までMac電源/通信・蓋を開く。以下は以前の履歴。

最初の報告で保存版終了を1戦完走と誤認し、原票確認後に訂正した。生成NotebookのAST/模擬原票検査だけでは子processの欠損ファイル名を検出できなかった。実際にHELPERSから参照する全literalファイル名と埋込み一覧を照合し、旧probe_h4.py参照の拒否を回帰検査へ追加した。対戦前の検査器エラーであり、L50のタイムアウト/強さの評価ではない。

[失敗原本](../experiments/2026-10-14_l50-final-zip-check/result.md) / [同じZIPの検査再開](../experiments/2026-10-14_l50-final-zip-check-resume/result.md)。

## 2026-10-14 — 追加比較候補L50の最終ZIPを作成・検査開始

**L50追加候補の最終ZIP検査を開始（2026-10-14 20:18 JST）**: 旧L50固定重み/config/NNを維持し、検査済み初回短縮の__init__.py＋static_mask.pyだけを反映した13ファイルflat、learner50_20261014_candidate.zip（4,539,323 bytes・SHAe5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994）、Desktop一致。指定torch2.7.0公式ソースの内部mask ASTも固定runtimeと一致。実装6139f53・軽量15群合格、固定Inputから実ZIPを同一bytesへ再現するNotebookで246 v1/kernel138662398のBM Red 1戦を開始。実保存4セル/image/CPU/Private/Internet Off/Input226 v1＋新版Dataset v1をGET照合。初回込み3秒/7.5 GiB・warmupなし。最初1戦全原票合格後だけ247のBM Blue/H4赤青3戦へ。検証0/4・実ZIP offline未完了・未提出/性能0、H4維持。監視92081/caffeinate92082稼働、終了までMac電源/通信・蓋を開く。追加Save/POST不要。以下は以前の履歴。

旧ZIPには初回短縮が未反映。新ZIPは旧12ファイルのうち11を無変更、検査済み2ファイルだけ反映。ZIP_STOREDの固定timestamp/属性/順序で固定Inputから全bytesを再現し、重みのbase64をGitへ入れない。未実行DEFLATED草稿はローカルdraftとして原本保持。4戦は包装/制限検査で性能へ加算せず、H4維持・L50は本番相手別比較候補として区別する。実投稿と投稿サーバー実wheelの照合は未実施。

[固定計画/ZIP静的検査/開始](../experiments/2026-10-14_l50-final-zip-check/result.md)。

## 2026-10-13 — H4最終ZIPの新版オフライン4戦に合格

**H4最終ZIPの新版オフライン4戦検査完了（2026-10-13）**: defence-ai244/245各v1 complete。実ZIPをFinalH4へ展開しBM/短縮L50×赤青の4戦・エラー0、全216原本/19,354,683 bytesのSHA、保存4セル/固定image/CPU4/Private/Internet Off/Input226 v1＋新版Dataset v1、必須4関数実呼出し/reset・actual FinalH4.H4Policyの由来を別stdlib監査で照合。初回込み両軍行動最大0.425181313秒（H4自身0.001334723秒）、RSS0.863659 GiBで3秒/7.5 GiB内。実ZIP15,433 bytes・SHA7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5、Desktop一致。08:10:03 UTCの再GETでも両実版/4セル/最新Output一覧/ログが一致。submission_zip_offline_verified、未提出・性能加算0・H4維持。08:08:57 UTC（17:08:57 JST）監視完了、86325/86326終了・実行中/待機/回収待ち0、Mac常時稼働不要。旧POST前403停止は原本保持。次は投稿開始後にこのZIPをユーザーが提出し、研究は別にL50の8初回＋12完走の中立性/既知TIMEUP診断を実装する。投稿サーバーの実wheel/受理/順位は未確認。以下は以前の履歴。

4戦は梱包・動作検査として扱い、強さの標本へ加算しない。L50との1勝1敗による候補置換は行わず、新版300戦のH4維持を継続。改善研究を待たずH4の最初の投稿準備を完了した。既知TensorFlow依存metadata競合2件は環境原票のまま保持し、実投稿サーバーの確認は実受理後の別記録にする。

[全原票・独立監査](../experiments/2026-10-13_h4-final-zip-recovery/result.md) / [最新実版GET再照合](../experiments/2026-10-13_h4-final-zip-recovery/live/verification.json)。

## 2026-10-13 — 再作成したH4 ZIPを4条件で最終検査

**H4最終ZIPの新版オフライン検査を開始（2026-10-13 16:45 JST）**: 再作成した実ZIPをNotebookに固定し、defence-ai244 v1/kernel138456066で最初のBM Red 1戦を開始。保存4セル/固定image/CPU/Private/Internet Off/Input226 v1＋新版Dataset v1をGET照合。初回込み3秒/7.5 GiB・warmupなし・方策5ファイル無変更。最初1戦の原票/ZIP/実Policy由来/4関数検査合格後だけ245のBM Blue＋短縮L50赤青3戦へ進む。現在0/4検証、未提出・性能加算0。実装d23b641と軽量14群合格。旧版の開始前403停止はPOST未到達として原本保持し、全ページ自己所有一覧＋既知private/Input直接GET方式で再開。監視86325/caffeinate86326稼働、終了までMac電源/通信・蓋を開く。追加Save/POSTは不要。以下は以前の履歴。

[固定計画と開始記録](../experiments/2026-10-13_h4-final-zip-check-resume/result.md)。

## 2026-10-13 — H4の最初の投稿準備を優先し、L50の診断と条件付き改善を別に進める

**H4提出ZIPを再作成し、投稿準備と改善計画を固定（2026-10-13）**: ユーザーの誤削除依頼に対応しH4確定版5ファイルを無変更でsubmissions/h4_20261013_candidate.zipへ再作成、15,433 bytes・SHA7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5、Desktop同一。CRC/flat/内部SHA/構文/JSON/4関数静的export合格、最終ZIPの新版offline対戦は未実施・未提出。次は実ZIPのBM/短縮L50赤青4戦を最優先に検査し、改善研究を待たず投稿準備を完了する。L50は8初回＋12完走の同CPU中立性/既知TIMEUP診断後、BM赤青各1変更機会以上がある場合だけNR1標的変更案の動作診断→20新seed160戦主BM/副H4→50別seed300戦独立確認へ。元L50からの改善とH4置換を分け、旧NR1未実装/未測定と旧不採用案を区別。新予約26101301/02・26101310〜29・26101410〜59は旧固定/予約287seedと重複0。投稿開始日/日次枠/日程差/実サーバー版は未確定、レポート・期限前固定・容量予算も計画化。新slug未割当、新規POST/対戦/学習0・実行中0、Mac常時稼働不要。

既存300戦の採否は変えずH4を維持。新候補の探索はBMに対する元L50からの対応改善を主、H4差を副とし、H4置換は別50seedの主direct/副BMで判断する。今回の新候補には副BM差の点推定非負も実務置換条件として事前追加するが、非劣性の証明とは呼ばない。target0は射撃なし、requested_index=NNtarget−1を明記。NR1進行条件はBM赤青各1件の機械的機会だけに限定し、未定義の「主体」による停止を入れない。raw RNormのfloat32格納前の記録、sampling前後のRNG、記録版の全中立性、候補介入後の自然な履歴/hidden変化を区別。旧TF/EPの結果から単純な類似案を再投入せず、NR1は実績のない仮説として検査する。

H4 ZIPは静的検査まで完了し、旧L50 ZIPの9月offline成功を新版や短縮候補へ流用しない。短縮L50はTorch内部ASTが違うと例外を出すため、バージョン文字列だけで投稿互換性を保証しない。主催公開日程12/4とSIGNATE検索本文12/18の違いを未確定として保存し、運営案内の確認までは早い日を内部目安にする。実投稿はユーザー、レポート評価・GPU再学習は別計画で扱う。

[提出準備・診断・単一仮説・採否の固定計画](../experiments/2026-10-13_submission-improvement-plan/plan.md) / [再作成ZIPの検査記録](../experiments/2026-10-13_h4-submission-restore/result.md)。

## 2026-10-13 — 新版300戦の独立検査完了、副指標の悪化でH4を維持

**新版300戦の基準評価を全回収・独立検査完了（2026-10-13）**: 227〜232/240〜243各v1 complete、正式180再利用＋新120＝300戦・エラー0。全2,478原本/87,486,560 bytesのSHA、実4セル/image/CPU/Private/offline/Input版/最新出力一覧とログ・100初期条件群を再照合。共通50seed赤青平均でH4/BM 0.615595（SE0.023546、75勝23敗2分）、L50/BM 0.541819（SE0.025147、44勝31敗25分）、L50/H4 0.601861（SE0.032272、61勝39敗）。主直接差+3.156SEだが、副BM対応差−0.073776/−2.234SEで事前条件不通過。H4維持/no_candidate_selected、独立追試候補なし。新L50初回80件0.200391〜0.489451秒、新120行動最大0.552690秒/RSS約0.870GiB、全Scope呼出し/復元を確認。旧233失敗1/15部分完走/原本/lockは除外保持。01:52:02 JST監視完了、両PID終了・実行中/未開始/回収待ち0、追加Save/POST・Mac常時稼働不要。既存提出ZIPは短縮未反映、最終提出条件は別。次は新版BM戦25TIMEUPを起点に診断計画を固定。以下は以前の履歴。

原得点の60桁二次モーメント集計を保存50桁中心化SEと再照合し、平均一致・丸め差1e-46未満・採否一致。主だけを採用根拠にしない。終端の事後診断ではL50/BMの25分が全TIMEUP、全件6〜20発発射・24件命中あり。未発射だけでは説明できず、時系列の判断は未記録なので原因未確定。新版診断計画と記録の中立性を先に固定し、単一仮説へ進む。旧NR1のInput/アンカーをそのまま新版へ流用せず、既存ZIPや重みを変更しない。今回の新規POST/対戦/学習/ローカルnative/モデル読込み0。

[独立検査・性能・制限](../experiments/2026-10-13_v110-baseline-recovery/result.md) / [次の手順](../experiments/2026-10-13_v110-baseline-recovery/next_steps.md)。

## 2026-10-13 — PCの容量整理、実験原本と進行中評価を保持

ユーザーからPC全体の不要データ・キャッシュ整理と、重要な対象の事前許可を依頼された。開始時HEAD58a36a6、追跡対象変更なし。再生成可能なキャッシュと、未使用を確認したインストール残骸・一時ファイルを削除。追加で許可を得たMySQLエラーログ2本は各末尾10MiBを保存して縮小し、元末尾とSHA一致を確認。Codex/Claudeは現行＋直前1版を保持して旧版を削除、未使用XcodeはOS管理者認証で削除しCommand Line Toolsの選択・clang存在を確認した。空き5.461→31.106 GiB、実測増25.645 GiB。ファイル割当量の削減27.040 GiBを実際の空き増加と混同しない。

実験原本・重み・提出物・配布物・API認証・Git履歴・評価venvは保持。ブラウザーのオフライン保存領域、使用中Chrome署名コピー、OS保護領域も削除しない。生成キャッシュの追跡対象と実験内候補71パスを保護し、文書追記前の追跡対象変更は0、削除エラー0。進行中監視PID71911/caffeinate71912生存・正式210/300戦、job08/09実行中、job10待機を確認。残戦の独立回収を実施したという意味ではなく、旧233の失敗・原本も保持している。

[許可範囲・削除内容・実測・未確認領域](../experiments/2026-10-13_disk-cleanup/result.md)。

## 2026-10-12 — 正式180戦を保持し、短縮版で残120戦を240から再開

**新版300戦の残120戦を240で再開（2026-10-12 22:41 JST）**: 239で約84%の初回短縮・全4条件の8完走/全行動/得点一致を確認後、変更前98d38a4/計画3349b89/実装1b7f8c8・軽量10群合格。旧227〜232の正式180戦を全原票/全SHA・live保存版/実4セル/image/CPU/Private/offline/Input版で再検査し一度だけ参照。旧233の15部分完走/失敗1件/lockと旧300戦failed_not_evaluableを保持。元予定後半120戦を同seed/順序で新240〜243各v1へ固定し、240 v1/kernel138336850へPOST一度、保存4セルSHA/固定image/CPU/Private/offline/Input226 v1＋新版Dataset v1をGET照合しrunning。239と同SHAの候補2ファイルを別workだけに配置、元Agent/L50/ZIP/nativeと初回込み3秒/7.5GiB/warmupなしを保持。通常対戦計測・原票検査とScope実呼出し/復元/entry-exit一致を確認する。正式180/300、新検証0/120・最初30実行中/残90待機、全300までnot_evaluable/no_candidate_selected。最初30原票合格後だけ最大2並列で残90開始/全回収/独立集計、異常で新規停止・他系統回収。主/副/50seed単位SE/2SE条件は元計画不変、自動採用なし。監視71911/caffeinate71912生存、追加Save/POST不要、終了までMac電源/通信・蓋を開ける。以下は以前の履歴。
[再利用180戦の由来・新120戦の条件と実行記録](../experiments/2026-10-12_v110-baseline-resume/result.md)。

## 2026-10-12 — 約84%の初回短縮と8完走の完全一致を確認、残120戦へ進む

**239の短縮・全試合同等性を回収完了（2026-10-12）**: defence-ai239 v1/kernel138316933 complete、215原本/18,549,051 bytesを全SHA/実4セル/image/CPU/Private/offline/Input版/元・候補Agent/固定L50で再照合。初回8/8成功・失敗0、元2.157854〜2.209477秒→候補0.348225〜0.360070秒（平均約83.9%短縮）、4対全7SHA一致、SymPy初期import回避・同じ整数形状検査/復元を確認。8試合完走・エラー0、4対の全2,979チーム行動/5,418 NNと勝敗/得点/診断が完全一致。候補行動最大0.397467秒/RSS0.864567 GiB、実Tensor28境界/例外復元/RNG不変も合格。Phase 2短縮・Phase 3の4条件CPU全試合確認まで完了、全seed/最終投稿条件は未確認。性能加算0/自動採用なし、Agent/L50/ZIP/旧233失敗1件/旧300戦failed_not_evaluableを保持。20:15:07 JST全回収完了、両PID終了・実行中/回収待ち0。次は正式180戦を一度だけ保持し同じ予定の残120戦を短縮版で再開、233の15部分完走は加算しない。以下は以前の履歴。
[全回収・独立検査・短縮効果と次の評価](../experiments/2026-10-12_v110-static-mask-recovery/result.md)。

## 2026-10-12 — 通常整数の形状検査だけを短縮し、初回一致後の全試合比較を開始

**整数マスク短縮案を239で開始（2026-10-12 19:47 JST）**: 変更前07cdd18/計画432a556/実装d69275e、stdlib・スタブ12群と旧Policyテスト合格。確認済みTorchのマスク検査で、通常整数の同じ検査順序/型/文言を保ちsymbolic初期importを避ける候補を別workに配置。CpuPolicy.step中だけ置換しfinally復元、特殊入力は元へ委譲、NN/重み/数値/乱数/warmup/制限は保持。defence-ai239 v1/kernel138316933 running、実4セル/image/CPU/Private/offline/Input226 v1＋新版Dataset v1をGET照合。固定seed26101242・対BM/H4赤青の元/候補8初回診断が全7SHA一致・3秒以内・全条件短縮・symbolic import回避を満たした場合のみ、同CPUの8完走比較へ自動継続。全行動の観測/NN/hidden/行動/RNG・得点と通常原票を一致検査。初回検証0/8・完走検証0/8・性能0、実短縮/全試合同等性は未確認。旧233失敗1件/旧300戦failed_not_evaluable/no_candidate_selectedとAgent/L50/ZIPを保持。監視70124/caffeinate70125がGET全回収・独立検査まで継続、追加Save/再POST不要、終了までMac電源/通信・蓋を開いた状態を維持。以下は以前の履歴。
[単一短縮案・初回/完走ゲートと実行記録](../experiments/2026-10-12_v110-static-mask/result.md)。

## 2026-10-12 — 内部診断4件超過を保持、マスク検査からのSymPy初期読込みを確認

**238内部診断を全回収、計測版4件はタイムアウト（2026-10-12）**: defence-ai238 v1/kernel138311010 complete、90原本/14,183,629 bytesの全SHA・実4セル/image/CPU/Private/offline/Input版・環境/Agent/重みを再照合。capture_onlyの4件は2.623224〜2.853621秒で成功し237同条件の観測/NN/hidden/315state/行動/乱数前後SHAすべて一致。詳細計測版4件は3.000502〜3.002388秒で超過、4成功/4失敗・diagnostic_gate_not_passed、全4対の出力中立性は未確認。最大RSS0.902195 GiB。途中cProfile/層別spanにattention→_check_key_padding_mask→torch._check_with→symbolic_shapes→SymPy初期読込み（マスク検査包含2.327537〜2.530719秒）を確認。固定runtimeのSHA/同梱Torch実コードも読取り照合し、成功サイズ検査でもsymbolic_shapesを先にimportする経路を確認。Phase 2は原因経路切分けまで、次は同じ形状検査・数値計算を保ち不要な初期importを避ける単一短縮案。短縮実装/効果/旧233解消は未確認。試合完走/性能追加0、旧233失敗1件/旧300戦failed_not_evaluableとAgent/L50/ZIP/no_candidate_selectedを保持。19:01:17 JST自動回収完了、両PID終了・実行中/回収待ち0、追加Save/POST・Mac常時稼働不要。今回POST/対戦/推論/学習/ローカルnative0。以下は以前の履歴。

重いcProfile/子層計測を3秒の同等性ゲートへ併用した設計は未合格。失敗4件を成功に換算せず、部分時間は通常版の時間へ流用しない。237との厳密一致は238のcapture_only4件でのみ確認できた。次は3秒の範囲内で、通常整数の同じ形状検査を保ってsymbolic importを避ける方法を別版に固定する。モデル/乱数/数値経路の省略、制限緩和や同seed再試行だけによる解消判定は行わない。

[回収結果・初回import経路・次の短縮候補](../experiments/2026-10-12_v110-forward-detail-recovery/result.md)。

## 2026-10-12 — 初回forward内部の計測を238で開始

**初回forward内部の8診断を238で開始（2026-10-12 18:53 JST）**: 変更前14ec28d/計画a2a6c18/実装323a709と軽量11群・旧Policyテスト合格後、defence-ai238 v1/kernel138311010へPOST一度。実保存4セル/image/CPU/Private/offline/Input226 v1＋新版Dataset v1をGET照合しrunning。237の4同CPU対厳密一致を保持し、同seed26101242・対BM/H4赤青・capture_only/phase_timingの8冷processで、子Module.forwardの包含spanと最初のroot forwardだけのcProfile（関数自己/包含時間・呼出元）を追加する。forward hook/warmupなし、初回構築/重み読込み込み3秒/RSS7.5 GiB。診断検証0/8・性能0、内部原因/短縮案の効果は未確認、既存Agent/L50/ZIP/no_candidate_selectedと旧233失敗1件/旧300戦停止を保持。監視69157/caffeinate69158がGET全回収・独立検査まで継続、追加Save/再POST不要、終了までMac電源/通信と蓋を開いた状態を維持。以下は以前の履歴。

237では初回1.858〜1.977秒に対し同チームの後続推論は約0.02〜0.04秒。初回だけの内部負担が疑われるが、ライブラリ初期化や特定の層を実測なしに原因と断定しない。数値演算/高速経路を変える前に、関数/層別の時間を測り、全4対の入出力/hidden/RNG厳密一致を確認する。短縮変更と全試合検証は計測後に別版で固定する。

[内部計測の条件・開始・回収状況](../experiments/2026-10-12_v110-forward-detail/result.md)。

## 2026-10-12 — 初回8診断を回収、重み読込みではなく初回推論を短縮対象にする

**初回8診断を全回収・独立再検査（2026-10-12）**: defence-ai237 v1/kernel138290974 complete、90原本/5,562,899 bytesの全SHA・実4セル/image/CPU/Private/offline/Input226 v1＋新版Dataset v1・環境/Agent/固定重みを照合。初回8/8成功・失敗0、2.188604〜2.346054秒、最大RSS0.900375 GiB。4同CPU対の観測/NN/hidden/315state/行動/乱数前後SHAが完全一致し、今回の計測中立性を確認。root forwardの4回合計は1.925311〜2.068784秒（全体87.97〜88.24%）、重み読込み0.109428〜0.116346秒。短縮対象は初回推論内部へ絞るが、内部原因・短縮効果は未確認。phase 1計測完了、次はphase 2の内部切分けと短縮案実装。対戦完走/性能追加0、旧233失敗1件・旧300戦failed_not_evaluable/no_candidate_selectedとAgent/L50/ZIPを保持。監視は18:31:18 JST回収完了、両PID終了・実行中/回収待ち0、追加Save/再POST・Mac常時稼働不要。今回新規対戦/推論/学習/POST/ローカルnative0。以下は以前の履歴。

同じseedの再試行成功を旧失敗の解消と扱わない。root forward内部の原因を特定する追加診断と、短縮版の行動/hidden/RNG厳密一致・CPU対戦が必要。重み形式変換の優先順位を下げ、既存Agentへの変更はまだ行わない。

[回収結果・内訳・残る段階](../experiments/2026-10-12_v110-cold-action-recovery/result.md)。

## 2026-10-12 — 初回行動の構築・読込み・推論を同CPU8診断で計測

**初回処理の8診断を237で開始（2026-10-12 16:56:47 JST）**: 変更前7d786f3、計画36db20e、実装1f0c025/軽量8群と旧Policyテスト合格後にPOST一度。237 v1/kernel138290974 running、実4セル/image/CPU/offline/Private/Input226 v1＋新Dataset v1をGET照合。失敗seed26101242/L50対BM・H4の赤青をcapture_only/phase_timing同CPU対として8冷process、最初のチーム行動だけを3秒/7.5 GiB/warmupなしで測り終了。構築/torch.load/state適用/forward/分布/sampleのspanと観測/NN/hidden/315state/行動/RNG前後SHAを比較。タイムアウトは診断失敗として保持、性能/完走0。内訳・計測中立性・短縮効果は未回収。監視65961/caffeinate65962がGET回収・独立検査まで継続、追加Save/再POST不要、終了までMac電源/通信・蓋を開ける。旧300戦停止/失敗1件/原本とAgent/L50/ZIP/no_candidate_selectedを保持。以下は以前の履歴。

通常Policyの初回lazyロードと構築時dummy forwardを確認した。初期化の乱数消費を省くと確率的行動が変わるため、短縮前に入出力/hidden/model/RNGを厳密照合する。旧開始済みL50初回130回の中央値2.276750秒、2回目以降89,891回の最大0.478564秒（中央値は観測なしの呼出しも含む）。重み読込みが大半なら値を保つ別形式への変換を候補とするが、実測前に実装方針を決めない。今回の計測は試合完走や新版性能へ加算しない。

[固定条件と実行記録](../experiments/2026-10-12_v110-cold-action/result.md)。

## 2026-10-12 — 新版基準評価の冷状態初回タイムアウトを確認、未完了の採否を保留

**新版基準評価は初回3秒超過で停止・全出力回収済み（2026-10-12 16:36 JST再確認）**: 227〜232各v1 completeの180戦を正式再検査、233 v1 errorの完走15戦は診断として再検査（性能追加0）。seed26101242/L50対BM Blueの初回行動3.000461秒でTimeOut→公式ランダム代替→無効target4→deploy例外、対戦失敗1件を確認。原票未生成なので自動confirmed_match_errors=0/all_match_errors_known=falseをエラーなしと読まない。計196開始/195完走/1失敗/104未開始、全1,557原本47,118,576 bytesのSHA・実版/4セル/image/CPU/offline/Private/Input版/helper/Agent/重みを照合。完走最大行動2.843827秒/RSS0.959 GiB。監視はjob08〜10新規停止後にjob06も回収し16:20:49 JST正常終了、両PID終了・実行中/回収待ち0、Mac常時稼働不要。全300未完了でfailed_not_evaluable/no_candidate_selected維持。次は初回構築/重み読込み/推論の内訳計測と短縮、3秒制限・cold条件は維持。今回POST/新規対戦/学習/ローカルnative0。以下は以前の履歴。

初回Blue行動の計測配列は1要素3.000461049秒、Redも1要素、RSS0.885 GiB。公式step_fowardのTimeoutError経路がaction_space.sampleへ切り替え、無効targetがdeployで拒否されGymManager.step例外となる。通常NNの標的mask不具合と断定しない。初回の構築/読込み/推論内訳は未計測。成功時最大2.844秒も3秒への余裕が小さく、同じseedを再試行して通るだけでは解決としない。

元の自動失敗記録は生成済み原票のerrorしか数えないため0/unknownで保持。summary failed_matches=1とlog/metricsを根拠に独立verificationへ失敗1件を明記し、未生成原票を成功へ換算しない。部分15戦は性能へ追加せず、180戦の途中2 SEを採用根拠にしない。モデル短縮が初期化RNG消費を変え得るため、通常行動/hidden/RNGを照合してから継承範囲を固定する。次の計測・最適化・再対戦は未実施。

[原本と独立検査・次の条件](../experiments/2026-10-12_v110-baseline-failure/result.md)。

## 2026-10-12 — 新版300戦を227 v1で開始、最初30戦合格後だけ後続へ

8a280fcに実装/10 Notebook/固定300カード/軽量8群を保存し、require_savedで全source/Notebook SHAとコミット一致を確認した。自己所有一覧で227不存在、Input226 v1 complete/固定image、Private新Dataset v1 readyを認証GET確認。11:37 JSTに227 v1/kernel138253921へPOST一度、保存4セル/固定image/CPU/offline/Private/Input参照一致とqueued→runningをGET確認した。

監視59481/caffeinate59482生存、検証済み0/300・最初30戦実行中、job02〜10の270戦は未開始。最初30戦の実マウント/seed固定後の完走/原票検査合格後だけ、残りを最大2並列で自動開始・回収する。失敗時新規停止/他系統回収/POST再送なし。追加Save不要、完了までMacの電源・通信と蓋を開けた状態を維持。今回の新Dataset/学習/Agent・重み・ZIP変更は0、no_candidate_selectedを保持。強さは全300原票からのseed単位SEで判定し、途中成績・旧版成績を採用根拠にしない。
[開始・監視・未確認事項](../experiments/2026-10-12_v110-baseline/result.md)。

## 2026-10-12 — 新版のH4・L50基準を共通50 seed/300戦で再測定

ユーザーの「次行きましょう」を受け、新版基準評価を準備。変更前eaf74d5、事前計画a258239。50 seed26101210〜59・3条件×赤青の300戦を固定し、旧版や診断7戦の成績を混ぜない。直接L50/H4のseed単位平均−0.5を主評価、共通BMへの対応差を副評価とする。赤青をまとめた独立50 seedの平均/SEを使い、全300戦・エラー0・原票/環境検査成功後の正2SEかつ副の負2SEなしでも独立追試候補まで、自動採用しない。陣営差も併記する。

Input226 v1の検証済み新版runtime/固定ZIPと新版Private Dataset v1へ固定。L50は確率選択のため、計測器だけにtorch.manual_seedを追加してrandom/numpy/シミュレータも固定する。方策/重み/ZIP・warmupなし・制限は保持。10 Notebook各30戦、最初の原票回収合格後だけ残り最大2並列、失敗時は新規停止し他系統を回収する。POST応答消失/空error/metadata変化/異常原票/seed単位統計と失敗時の他系統回収を含む軽量8群成功。実native/対戦の確認は開始・回収記録で判定する。
[事前計画・実装・実行記録](../experiments/2026-10-12_v110-baseline/result.md)。

## 2026-10-12 — 新版CPU7戦を回収、動作確認合格・多数戦評価へ

ユーザーの「回収して」を受け、GETのみでdefence-ai226 v1 completeと保存版設定/Input/123成果物一覧・ソース・ログを再確認。自動監視は03:33:34 JSTに7戦独立検査を完了して終了していた。全129原本/3,352,611,069 bytesを再SHA照合し、固定ZIP由来の実Agent12ファイルと7戦原票・公式得点を独立再計算して成功。新wheel9個の17,019ファイルは自動回収時にruntime内で全SHA照合済み。Kaggle metadata lastRunTimeはGETで変わり実行日とも不整合のため、日時証拠は受理記録・Notebook/監視ログとし、それ以外の全metadataを厳密一致で確認した。

7/7完走・エラー0、初回モデルロードを含む最大2.544887420秒/RSS0.953709 GiB、Python3.10.12/CPU4/GPUなし/offlineで制限内。L50の4戦はwarmupなし、結果2勝1敗1分は診断専用として性能標本へ追加しない。新版の動作確認は合格、H4/L50の強さや最終投稿環境の全確認は残る。既知TF metadata競合2件を継承した環境記録を保持し、提出条件を全確認済みとは扱わない。現行Agent/重み/ZIP/no_candidate_selectedと旧版原票を保持。新版の基準・SEは新版多数戦で作り直し、旧版アンカーや成績と合算しない。今回POST/新規対戦/学習0、監視両PID終了・実行中/回収待ち0、Mac常時稼働不要。
[回収結果・原票・再照合](../experiments/2026-10-12_simulator-v110-smoke-recovery/result.md)。

## 2026-10-12 — 新版Inputを別登録し、CPU7診断戦を226で開始

ユーザーの「次行きましょう」を受け、新Private Input登録と7診断戦の実開始・自動回収を進めた。変更前ae3b2ec、送信/GET回収/独立検査をa69a000へ保存、readiness JSON文字列への受取修正d499708。自己所有Notebook179件/最大225・226不存在と旧Input defence-ai4 v2 complete/固定imageを認証GETで確認した。新Private Dataset asrc-simulator-v110-20261012 v1を別作成し、ready/Private/版1とGET再取得の11ファイル全SHAを照合。Dataset全zip生成待ちの一時404はGETのみで解消、外部POST再送なし。blob開始POST1・storage PUT1・Dataset作成POST1・Notebook開始POST1、旧Inputを上書きしない。

02:41 JSTにdefence-ai226 v1/kernel138205902を受理し、保存4セルSHA/固定旧image/CPU/Internet Off/Private/Input4 v2・新Dataset v1一致とrunningをGET照合。元Notebook/カード/wheel/Agent/L50/ZIPを保持、BenchMark同士1戦の原票合格後だけ残6戦、初回cold3秒/RSS7.5GiB/CPU4・対戦とcheckerはPython3.10。実検証済み0/7、nativeロード・Inputマウント・実モデル互換性・完走・性能は未確認。監視54532/caffeinate54533の生存を確認、GETのみで成功/失敗とも原本回収・独立原票/設定/版/SHA・新runtime内wheel由来全bytes再検査まで自動継続する。追加Save/再POST不要、完了までMac電源/通信・蓋を開けた状態を維持。診断性能加算0・自動採用なし/no_candidate_selected維持、次は回収結果確認後に新版多数戦の基準再評価。

[開始結果・固定Input・監視・未確認事項](../experiments/2026-10-12_simulator-v110-cpu-smoke/result.md)。

## 2026-10-12 — 配布版1.1.0へ差分移行、固定重みのCPU疎通を準備

ユーザーの「次行きましょう」を受け、直前の推奨作業である差分移行とCPU疎通準備を実施。変更前を5aeecd6へ保存し、旧dist/linuxはgitignore対象zip_data/pre-v1.1.0-5aeecd6へ分離。監査61差分の55件を移行、Docker/HandyRL独自修正6件をSHA一致で保持、独自yaml3件は護衛条件だけ同期した。36件は配布同一bytes、18件は配布取り込み後の空白整理、fight1件は空白整理と終了後diagnostics追加。最終SHAをimport_manifestへ記録。H4/Agent/L50/ZIP/旧原票とno_candidate_selectedを維持する。

公式fightの実行ASTは診断import/終了後代入を除けば新版配布と一致する。イベント命中と全機残弾による発射数を記録し、旧診断の撃墜数近似を新版へ流用しない。run_matchesは新スキーマ/平均/SEへ対応し、版混合・非有限値を拒否。失敗や不明結果を成功平均から除外し、失敗だけは未計測。新wheel9個は同名同版でもSHA選別して再インストールし、native/Python等のinstalled bytesも照合する。

新版Input用zipと固定L50/H4のCPU7戦Notebookを生成。旧defence-ai4保存版2のruntimeを同じimageで復元して新wheelだけ入れ直す。最初BenchMark同士1戦の原票合格後にH4/L50両陣営6戦、初回coldモデルロード込み3秒/RSS7.5GiB/CPU4/offlineを確認、異常時は後続停止・原票保存。診断性能加算0、自動採用なし。全7戦合格後に新runtimeをOutput保存し、保存版の独立回収検査で実動作を判定する。旧bundleの既知TensorFlow metadata競合2件は照合して明記、新競合は拒否する。現在のKaggle image提供状況/新Inputマウント/実ロード/新対戦は未確認。

ローカル軽量7件・Notebook4セルfixture5群・既存Policy検査合格。これらは実ASRC/Ray/torchを使わず、提出互換性の証明にしない。実対戦/学習/外部POST0、Dataset作成・開始は次作業。次は新Private Inputを別slugで作り、保存image/設定/Input版/4セルSHA照合後に7戦実行・回収する。多数戦基準再評価/NR1/再学習は疎通後。

[移行・固定入力・検証・未確認事項](../experiments/2026-10-12_simulator-v1.1.0-migration/result.md)。

## 2026-10-12 — 配布版1.1.0の確認、旧環境の成績を分離して移行を優先

ユーザーが受領したsimulator_dist.zipのREADME版1.1.0と全7,187ファイルCRCを確認した。187,818,818 bytes、SHA `d6eb53468bc570fdc7675603d0151b3107d41f02c5a256fda7b371f25ec06751`、現行独自修正済み展開物と同一543/差分61/未展開等6,583。旧zipとの全量比較ではなく、未展開を新版追加と解釈しない。Linux wheel9個すべて同版・同名でSHA変更、本体はELF64 x86-64。命中判定/抗力、FREE_VECTORと航跡/観測、機体制御、護衛初期条件、イベント命中数と全機残弾による発射数へ変更するため、9月14日の「評価環境不変・既存測定有効」という判断はその更新時に限る。1.1.0では旧平均/SE/完走/アンカーを新環境へ流用しない。

新fightは独自診断項目を持たず、単純置換ではrun_matches集計が欠損/NaNになる。HandyRLのmain/train/batcher/reward設定の新配布4件は初回40531a8と同一で、現行との差は独自修正を消す差でもある。一括上書きせず差分移行する。wheel内モデルPythonは改行差のみで、既存L50を廃棄/即再学習とはせず新版で固定重みを先に検証する。ただし共有ライブラリ変更後のロード/空間/制限/性能は未確認。NR1の旧規則/計画を履歴保持し、新基準・アンカーを確認するまで新版へ直接接続しない。正式no_candidate_selectedを維持する。

開始時HEAD dc08e32・追跡変更0、既存未追跡成果物を保持。zipをgitignore対象zip_data/simulator_dist_v1.1.0.zipへ保存、manifest/全SHA/差分/検査器/結果を記録。今回は確認のみ、依存/Agent/重み/ZIP変更、pip/Ray/ASRC/torch実行、対戦/学習/外部API操作0。Python134 AST・実行設定等JSON45解析成功、Doxygenコメント付き説明JSON5件は標準JSON解析不可だが全件現行同一として区別。投稿サーバー切替日/Kaggle新版反映は未確認。次は移行前コミットと旧配布保管、新Inputを版/SHA固定し、新版CPUで疎通→両陣営→H4/L50基準再評価と提出残検査を行う。

[確認結果・独自修正への影響・次の手順](../experiments/2026-10-12_simulator-v1.1.0-audit/result.md)。

## 2026-10-08 — EP2全対診断とNR1の事前固定

**EP2全対の事後診断・次候補NR1を固定（2026-10-08）**: cf101d0で解析範囲を固定、全160性能試合/80対/191,633判断/112実変更を解析し20e396dへ保存。EP2変更は全件護衛へ接近、raw RNorm増加43/減少69、実発射通常A732→EP2772、hitCounts233→232、護衛生存へ5/喪失へ6。件数は事後説明で、主H4−0.923 SEの不採用/no_candidate_selectedを維持。次の単一仮説NR1をb6051e8へ事前保存：元NN全ゲート成立時だけ、同じ成立集合のraw RNorm最小を選ぶ。元最小同値は保持、変更時は厳密減少、敵役割/物理原票/護衛接近/TF系や入力偽装は加えない。全通常A80試合/94,095判断を独立検算し、835射撃可能中106変更機会（H4 30/BenchMark76）。実発射/性能ではない。8確認点を206/207/208 v1由来の4通常A条件に固定。消費SHA2群1,031/237、全1,714射撃指令と112幾何、106匿名ID/入力不変、境界10/異常9、176カード/最小ID/旧使用予約176seedとの非重複が合格。読取り8→動作8→新20seed26100810〜29の160比較、計176戦/28 Notebookを計画、主H4正2SE/悪化なしでも独立追試候補まで、確認seed30〜49予約。最小同値ライブ例0はfixtureのみ。実Agent/Notebook/監視器未接続、外部live再GET/新slug割当未実施、新規対戦/推論/学習/POST/性能追加0・実行中0、Mac常時稼働不要。Agent/L50/ZIP/no_candidate_selectedと旧失敗原票/lock保持。次は固定Python3.10 workerを使うNR1実験接続と最初同CPU読取り1対からの段階診断。以下は以前の履歴。
[EP2全対解析](../experiments/2026-10-08_ep2-postmortem/result.md) / [NR1規則・検証・次の実装](../experiments/2026-10-08_normalized-range-ranking/result.md)。

**EP2を225まで全回収、改善未確認で不採用（2026-10-08 11:13:29 JST GET）**: 成功193/194と196〜225の全32版v1 complete、正式184戦（診断24＋性能160）・対戦エラー0。全8,432原本/2,737,740,576 bytes・実4セル/image/CPU/Private/offline/Input6版/一覧/ログ/全SHAを照合、全211,906 NNとゲート/物理/自然な観測・弾数・履歴/hidden/RNG/元A/固定8分類を独立全再検査。新180戦の全270 worker実Python3.10.12/固定executable/affinity/要求・応答・順序拘束成功、前回算術差修正は実完走。行動合計最大1.038208秒/RSS0.900986 GiB、checker最大16.555284秒/RSS0.128929 GiB。20 seedの赤青平均対応差をDecimal50桁で原スコアから再計算し一致。主H4は通常A 0.5417535140→EP2 0.5220332674、差-0.0197202466/SE0.0213630837=-0.923099 SE。BenchMark差-0.0013297862/SE0.0297276237=-0.044732 SE、事前負2SEフラグなし。正2SEに届かずEP2不採用/独立追試対象外、有意悪化とは断定しない。性能80対の54対/target変更112回は実確認、通常A/L50・現行Agent/重み/ZIP/no_candidate_selected維持。10:55:22 JSTに監視正常終了（11時間22分57.8秒）、実行中/回収待ち/未開始0・両PID終了。追加Save・Mac常時稼働不要、今回回収POST/学習/新性能追加0。旧195 error/失敗1/原本/lockを保持し正式成功へ加えない。死亡分類は未観測guardのみ。全原票・統計・8,737消費源SHA/270 worker/CSVを封印。最終採用方策・提出条件の残検査は別、次は保存軌跡から別の単一仮説を検討（未着手）。以下は以前の履歴。
[全回収・独立統計・不採用判断](../experiments/2026-10-08_ep2-final-recovery/result.md)。

**EP2修正版196〜198の6戦を回収・固定3.10検査の実完走を確認（2026-10-08 00:06:42 JST）**: 3版complete、全447原本/113,264,417 bytes・全1,100消費源SHA/実4セル/image/CPU/Private/offline/Input版/一覧/ログを照合、原archive不変。新6戦・全4,544 NN/同CPU対/元A/固定分類成功、対戦エラー0・新失敗0。前回195同条件の196は全1,504 NN/全ストリーム/411秒入力一致、全9 worker実Python3.10.12/固定executable/affinity/厳密原票・要求/応答/ログ/SHAが合格し算術差修正を実確認。提案7・実変更0（readonly）。行動合計最大0.631134秒/RSS0.888668 GiB、checker最大6.537480秒/RSS0.128078 GiB。継承4＋新6で正式10/24（読取り10/12、動作0/12）・性能0/160/not_evaluable/no_candidate_selected。199 v1/kernel137501896 running、監視94550/caffeinate94551生存・失敗/回収待ちなし。199合格後だけ200動作最初1対単独、全24診断/8分類/死亡guard後のみ元160比較、最大2・予定最終225は全ゲート合格時。GET一覧時点200〜225未作成、既存監視は自動継続、今回回収コードPOST/性能追加0。旧195 error/失敗/原本/lockとAgent/L50/ZIP保持、195は成功へ加えない。追加Save不要、監視終了までMac電源/通信/蓋を開いた状態を維持。以下は以前の履歴。
[回収・修正確認・次の検証](../experiments/2026-10-08_ep2-progress-recovery/result.md)。

**EP2検査器を固定Python3.10へ統一・196で段階再開（2026-10-07 23:33:54 JST）**: 変更前3b654af、旧193/194 complete・195 error/原本414件/失敗/POST lockを保持。試合/対比較の全原票検査を固定PYへ渡し、3.12直接呼出しを拒否、有限JSON/Python/executable/SHA/検査時間/RSS/affinityを保存・独立照合する。probe/NN/元30helper/Agent/L50/ZIPと厳密一致・制限は不変。正式4診断を全原票再検査して継承、旧195の2戦を成功へ加えない。修正版196〜225の30 Notebookを固定、まず195と同条件の読取り1対単独→残18診断→正式24/観測8分類/死亡guard後だけ元160性能比較、各段階最初1対単独/最大2/失敗時新規停止・他系統回収。性能0/160・no_candidate_selected、独立追試は未開始。0562934保存後POST一度、196 v1/kernel137498333 running・保存4セル/image/CPU/Private/offline/Input4 v2・11/174 v1一致を独立GET照合。全196〜225不存在/173〜176版・元コードを開始前GET確認。監視94550/caffeinate94551生存、継承4/24・新規原票0/20・性能0/160、実行中は最初1対のみ。実マウント/対戦/修正検査の完走は回収後に判定、後続は全原票合格時だけ・全段階合格時の予定最終225。追加Save不要、監視終了までMacの電源/通信/蓋を開いた状態を維持する。旧記録と現行提出物は保持。以下は以前の履歴。
[修正・開始・未確認事項](../experiments/2026-10-07_ep2-checker-resumption/result.md)。

## 2026-10-07 — EP2読取り6戦を回収、Python3.12の加算差で195の検査器が停止

**EP2の193〜195を回収、195は検査器のPython算術差で停止（2026-10-07 22:58:40 JST GET）**: 193/194 v1 complete・195 v1 error。全414原本（396成果物＋API18）/115,282,249 bytesのSHA・実版/4セル/固定image/CPU/Private/offline/Input4 v2・11/173/174 v1/一覧/ログを照合、原archive不変。6戦はvalidator正常終了・対戦エラー0、指定Python3.10で全4,922 NN/ゲート/物理/元A/同CPU対/5固定分類を独立再検査成功。行動合計最大0.533752秒/RSS0.888729 GiB。193/194の正式4診断は保存報告と一致。195は対戦後check_match→independent_decisionの逐次加算対builtin sum一致assertで停止。Notebook側3.12系と対戦3.10.12の算法差を原票だけで再現し、全2,461判断で3.10不一致0/3.12は195の2レコードの距離変化率のみ末尾1bit差、標的/接近/順位など他値差0。初回630秒BlueF1、NN不一致/対戦/マウント失敗ではない。検査器の版違い呼出しを見落とした実装問題と判断、許容差追加/元規則変更なし。正式診断4/24・失敗195の2戦別記、実動作0/性能0/160/not_evaluable/no_candidate_selected。20:12:18 JST（31分23.1秒）に新規停止・他系統回収完了、両PID終了・実行中/回収待ち0、196〜224全29名未作成/18診断＋160比較未開始。195 error/summary/error1/原本/POST lockとAgent/L50/ZIP保持、今回POST/実対戦/forward/学習/性能追加0。414原本/559消費源SHA・CSV・数値比較を封印。追加Save不要・Mac常時稼働不要。次は検査を固定Python3.10 subprocessへ統一し新規最初1対から段階再開（未実装/新最終番号未確定）、旧224まで自動進行中ではない。以下は以前の履歴。

失敗counter1は対戦後のchecking_matchのチェック失敗で、validator原本は6戦ともsuccess/error=false。対戦エラー0とNotebook error1を分ける。指定3.10で195の原票/同CPU全NN/固定411秒も検査成功したが、旧キャンペーンのfailed/正式受入4を書き換えず、新計画の受入規則を固定してから再開する。3.12の再現は保存3成分の幾何計算だけで、Agent/NNや別版ライブラリの実行互換性テストではない。現場で独立検査器が逐次加算、probeがhost builtin sumを使う違いを見落としていた。しきい値・EP2/NNの変更や近似通過で解決しない。

次の修正はNotebookのmatch/pair原票チェックを指定3.10 subprocessへ移し、helperで版をassertする。旧6戦は解析根拠として保持。193/194の4正式診断を継承し、修正後の最初1対で195条件を確認してから残18診断、全24後に元160へ進む案。まだ修正/再開/新slugは未実施で、旧195にSave Versionを足さない。旧failed OutputをInputに加えず正常アンカー174を使う。CPUの引き直しや隠したNN差を通す再試行ではなく、判明した検査器の版依存を変更する段階検証。

[全回収・原票・数値再現](../experiments/2026-10-07_ep2-recovery/result.md) / [次の修正方針](../experiments/2026-10-07_ep2-recovery/next_steps.md)。

## 2026-10-07 — EP2を実験接続、24診断から160比較への段階実行を開始

**EP2を実験接続・最初同CPU1対を193で開始（2026-10-07 19:41:56 JST確認）**: 変更前f3e1255、実装01e9407保存。事前固定規則のSHA不変、読取り12→動作12→新20seed26100710〜29の160比較、32 Notebook/184戦を固定。軽量/保存原票9群合格：101接近順位/匿名ID/入力不変、32実adapter fixtureと24 guard、境界10/異常9、6保存Aの全4,789 NN/8固定点、NN capture・mask/hidden/RNG/bytes、空出力/転送再開/他系統回収/開始ゲート/全184カード/対応SE。ローカル実ASRC/Ray/torch/pickleなし。GETでInput4 v2・11 v1・173〜176 v1 complete/原コード/image/設定、193〜224全名不存在を確認後POST一度。defence-ai193 v1/kernel137472608 running・保存4セルSHA/固定image/CPU/Private/offline/TPU Off/Input4 v2・11/173 v1照合。監視91176/caffeinate91177稼働、診断0/24・性能0/160検証（最初2試合のNotebook実行中/182未開始）。runningをマウント成功/完走とは扱わない。各段階の最初1対原票合格後だけ残り、全24診断/観測8分類合格後だけ160、最大2系統で自動開始/回収/独立検査。異常で新規停止し他系統回収、POST再送/CPU再抽選/NN許容差追加なし。死亡分類は未観測でfixture/runtime guardのみ。全ゲート合格時の予定最終224 v1、追加Save/POST不要。性能/採否未確認・独立追試未開始/no_candidate_selected、現行Agent/L50/ZIPと旧124/129/151失敗保持。Macの電源・通信・蓋を開いた状態を維持する。以下は以前の履歴。

通常Aの元射撃が可能な場合だけ接近候補を選び、候補なしなら元射撃を保つ規則を変更していない。元30 helper/共通NN4 helper/修正済みcheck_nn関数は不変。TF1は内部計測形式だけで、そのfallback規則を有効化しない。全候補の実観測と元発射ゲートを原票で照合し、turn/pitch/射撃表/自然な弾数・履歴・hidden・RNGは保持する。保存A6件の8確認点を同じSHAで再現し、同CPUの新Aを旧Aの代用品にしない。主H4の正2SE・SE>0/悪化なしでも独立追試候補まで、自動採用しない。旧失敗の出力/lockを削除せず、新しい一意slugへ一度だけPOSTした。

開始ゲートや前提原票の不一致でも実行中の別系統を監視して回収する処理を追加し、実controllerのスタブで確認した。空出力はAPI6原本を保存、通信中断はGETで再開し、成功/性能へ加算しない。ローカル検査は実EP2の互換性や強さを保証しない。次はその時点の完了分を取得し、全原票を独立検査して段階進行を照合する。

[実装・固定条件・検査](../experiments/2026-10-07_ep2-execution/result.md) / [開始証拠と監視](../experiments/2026-10-07_ep2-execution/launch_result.md)。

## 2026-10-07 — EP1全対の距離変化診断、接近候補だけを選ぶEP2を固定

**EP1全80対の解析・次の単一候補EP2を事前固定（2026-10-07）**: 既存160試合/184,748判断/112実変更を全解析。護衛生存へ5/喪失へ3、実発射A706→EP1714、主H4−0.441 SEでEP1不採用維持。112変更中27は護衛との観測距離が非減少、うち10は接近中→非接近へ切替。現在の近さと接近方向を区別する動機で、悪化原因とは断定しない。be2e704に解析、534ce7bにEP2規則を事前保存。EP2は元NN全ゲート成立時だけ、観測相対位置/速度の内積<0の候補を距離/raw RNorm/indexで選ぶ。候補なしは元射撃を保持、target0/元ゲート失敗/護衛死亡も無変更、TF系/EP1を重ねない。全通常A80試合/91,205判断を別算術でも検算し、822発射可能のうち101変更機会（H4 32/BenchMark69）、242は接近候補なしで保持。実発射/勝敗/性能ではない。8確認点を173〜176 v1の6通常Aへ固定、死亡guardは保存Aに未観測で境界fixtureのみ。全原本SHA2群（1,031/246）、入力/ラベル不変、境界10/異常9、最小ID/カード/SE/対話JS合格、実ブラウザ描画未確認。24診断→新20seed26100710〜29の160比較、主H4対応2SE/悪化なしでも独立追試候補まで、確認seed30〜49予約。実Agent/Notebook/監視器は未接続、新規対戦/NN/学習/POST/性能追加0、現行Agent/L50/ZIP/no_candidate_selectedと旧124/129/151失敗保持。次はEP2の実験専用接続・最初同CPU1対から段階診断。以下は以前の履歴。

元の主指標2 SE未達という不採用は変更しない。護衛生存5対/喪失3対や命中件数差を新たな採用基準にしない。距離変化率の27非接近/10切替は単一規則を設計する動機で、敵の意図・発射済みミサイル脅威や勝敗の因果効果とは異なる。RNorm増加47、物理同標的弾54、承認待ち6、同時指令10も説明専用とし、共有弾除外・射撃しきい値・履歴偽装を一緒に変更しない。

EP2の確認点は全通常Aから勝敗を使わず最小IDで選び、通常A80軌跡/91,205判断を独立再計算した。接近候補0の242判断では元射撃を抑止しない。全候補に生存護衛が見える発射可能判断だったため、死亡guardは実測条件がなくfixtureと明記。未観測を0効果/成功へ変換せず、runtime死亡時無変更assertを要求する。事前固定の規則は同一SHAのまま、実観測8確認点/6条件・24診断/160本比較・独立追試の仕様へ進める。

[EP1解析・対話画面](../experiments/2026-10-07_ep1-postmortem/result.md) / [EP2設計・固定検証計画](../experiments/2026-10-07_escort-approach-ranking/result.md) / [次の実装](../experiments/2026-10-07_escort-approach-ranking/next_steps.md)。

## 2026-10-07 — EP1全160比較を確定、主指標2 SE未達で不採用

**EP1全176試合を回収完了・今回は不採用（2026-10-07）**: 診断16/16＋本比較160/80対/20 seed、対戦エラー0。125/126/127/128/130と172〜192全26 Notebook各v1 complete、全6,834原本（6,678成果物＋API156）/2,522,791,145 bytesのSHA・実4セル/固定image/CPU/Private/offline/Input版/環境/helper/Agent/L50/ZIPを照合。全202,688 NN/ゲート/距離順位/RNG・同CPU対の介入前一致を再検査、validator原本のDecimal50独立統計も一致。対H4 A 0.552079→EP1 0.543096、差−0.008982/SE0.020366＝−0.441 SE。BenchMark差＋0.011368＝＋0.381 SE、負の2 SE悪化フラグなし。主指標の正2 SE未達で改善未確定/no_candidate_selected、独立追試候補なし。行動合計最大2.773474秒/RSS0.893093 GiB、制限内。2026-10-07 05:01:12 JSTに監視完了、全体8時間40分34.4秒、両PID終了・実行中/待機/回収待ち0、最終192 v1。今回GETのみ/追加POST0、旧124/129/151 error/原本/lockと現行Agent/L50/ZIP保持。Input126のマウント回避から全比較まで完走。次は全80対ログに基づく別の単一仮説の事前設計（未着手）、CPU/最終提出条件全完了とは扱わない。以下は以前の履歴。

性能は事前指定seed26100610〜29の赤青平均を単位としてEP1−Aの差/標本SEで判定した。H4の負の0.441 SEもBenchMarkの正の0.381 SEも採用根拠にはならず、独立追試seed26100630〜49へ進めない。80対中49介入/112標的変更、上昇21/低下17/同点42は事後説明のみで、部分集団からの選択やしきい値調整をしない。通常AのNN/入力/履歴/操縦を固定し発射可能な対象配分だけを変える仮説は実動作まで確認できたが、性能改善は示されなかった。

継承14診断・新2診断・新160性能を分離して全原票を再検査。旧124/129/151を正式成功へ合算せず、マウント失敗102→同等原票126の修復経緯も保持する。Agent/重み/ZIPを変更せず監視は終了、新規学習/試合/POSTなし。次の単一仮説は未選定。

[最終結果・全証拠](../experiments/2026-10-07_ep1-final-recovery/result.md)。

## 2026-10-06 Input126で復旧・全16診断合格後の性能比較開始

**Input126でマウント復旧確認・全16診断合格、173/174で性能比較開始（2026-10-06 20:32:03 JST）**: 172 v1/kernel137316331 complete、全133成果物＋API6原本/40,394,641 bytes・実4セル/固定image/CPU/offline/Input4 v2・11/126 v1/環境/helper/Agent/L50/ZIPを照合。新2048 NN推論合格・対戦エラー0、288秒標的変更1・固定入力一致・介入前物理97/NN388完全一致・target-only。行動合計最大0.409840秒/RSS0.893093 GiB。継承14＋新2で読取り8/8・動作8/8、診断16/16完了。最新GETで173 v1/kernel137317447・174 v1/kernel137317486 running、保存コード/設定/image/Input4 v2・11 v1照合。監視77294/caffeinate77295生存、性能0/160検証・16試合分の2 Notebook実行中/144待機、元20 seed/順序/対応SEを最大2で自動継続。マウント回避は実結果で確認、改善/採否は未確認/no_candidate_selected。旧124/129/151 error/原本/lockと現行Agent/L50/ZIP保持、予定最終192 v1は全段階合格時のみ、追加Save/POST不要。以下は以前の履歴。
[復旧・検証結果](../experiments/2026-10-06_ep1-mount-confirmation/result.md)。

## 2026-10-06 Input126で172を開始・最初の原票確認

**Input102を126へ変更し不足2診断を172で開始（2026-10-06 20:21:21 JST確認）**: e55c772保存後、defence-ai172 v1/kernel137316331へPOST一度、running・保存4セルSHA/固定image/CPU/Private/offline/TPU Off/Input4 v2・11/126 v1をGET照合。元102と全原票/288秒入力一致の126を基準として、新Blue/H4通常A→EP1を同Notebook/CPUで実行。監視77294/caffeinate77295稼働、継承診断14/16・新規0/2・性能0/160検証。runningだけでマウント成功/完走と扱わず最初原票を確認中。新2合格後だけ元160比較を最大2系統で自動開始/回収/独立検査、全段階合格時の予定最終192 v1。旧版error/原本/lockとEP1/NN/Agent/L50/ZIP/no_candidate_selected保持、追加Save/POST不要。以下は以前の履歴。
[開始証拠](../experiments/2026-10-06_ep1-mount-resumption/launch_result.md)。

## 2026-10-06 Input102のマウント失敗を確認・同等原票126へ変更

**151の原因はInput102のマウント失敗、同等原票126へ参照修復（2026-10-06）**: ユーザー提示UI原文でERRORED_MOUNTING_DATASET・102 Output・30回retry exhaustedを確認。入力準備段階、GCS詳細/旧129の原因は未確認。元102 Aと126 v1 A_referenceは全4ストリーム/物理/観測/行動/RNG/結果/参照共有関係と288秒固定入力SHAが完全一致。Inputだけ126へ変更し、元確認点/カード/EP1/NN/全helper/run_batch/回収器/controller/Agent/L50/ZIP/image/制限/統計は保持。実run_batchの参照探索と欠損/改ざん/重複拒否を含む9群/全21 Notebook合格。新172..192：不足Blue/H4同CPU2診断の合格後だけ元160比較へ、最大2系統。172不存在/Input4 v2・11/126 v1 complete、126版/ソース/132成果物一覧一致をGET確認。継承14/16・新規0/2・性能0/160、実マウント/完走は未確認、開始は開始記録参照。旧124/129/151 error/原本/lockとno_candidate_selected保持。以下は以前の履歴。
[修復検証](../experiments/2026-10-06_ep1-mount-resumption/result.md) / [開始記録](../experiments/2026-10-06_ep1-mount-resumption/launch_result.md)。

## 2026-10-06 EP1再開151の空出力error・回収修正の実地確認

**EP1再開151も空出力error、修正した回収は正常動作（2026-10-06 19:35:07 JST）**: b6b558cの8群/14実診断継承は合格、新151 v1/kernel137310758へPOST一度・running照合後、2026-10-06 19:31:47 JSTにerror。最新GETでも出力0/ログ[]/原因欄空、API6原本319,901 bytesの全SHA・実4セル/固定image/CPU/offline/Input4 v2・11/102 v1を照合。今回は空出力をfailed_recoveredへ保存して新規開始停止・監視正常終了（controllerクラッシュなし）。両PID終了/実行中0、継承診断14/16・新規0/2・性能0/160、後続POST/再送0。実対戦開始/エラー数/原因は未確認、旧129と同じ原因とは断定しない。旧124/129/151の版/原本/lock・EP1/NN/Agent/L50/ZIP/no_candidate_selected保持。Kaggle UIの実行履歴エラー文を質問、原因切分け前の同様POST追加は行わない。以下は以前の履歴。
[回収結果](../experiments/2026-10-06_ep1-resumption-recovery/result.md)。

## 2026-10-06 EP1不足2診断の開始・継承ゲート監視

**EP1不足2診断を新規151で開始（2026-10-06 19:31:15 JST確認）**: b6b558c保存後、defence-ai151 v1/kernel137310758へPOST一度、running・保存4セルSHA/固定image/CPU/Private/offline/TPU Off/Input4 v2・11/102 v1をGET照合。確認済み14診断を全原票/NN/同CPU対再検査と全SHAで継承し、新規Blue/H4通常A→EP1を同Notebook/CPUで実行。診断14/16・新規0/2・性能0/160検証、2試合のNotebook実行中/160性能待機。監視76327/caffeinate76328生存。新2原票合格後だけ元160比較を最大2系統で自動開始/回収/独立検査。空出力API6原本の失敗保存・他系統回収・新規停止・通信時同版GET再開を8群で検査済み。旧124/129 error/原本/lock/停止原本とAgent/L50/ZIP/no_candidate_selected保持、実完走/改善は未回収。全段階合格時の予定最終171 v1、追加手動Save/POST不要。以下は以前の履歴。
[開始証拠](../experiments/2026-10-06_ep1-resumption/launch_result.md)。

## 2026-10-06 EP1の空出力回収修正・不足診断の再開準備

**EP1の空出力回収を修正・不足2診断の再開版を固定（2026-10-06）**: 変更前120a414、旧124/129 error/原本/lock/コード/停止原本を保持。確認済み14診断を全原票/NN/同CPU対で再検査し、API/版/Input/重み/helper/SHAを継承manifestへ固定。空出力でもAPI6原本を保存し失敗を明示、archive例外をjob内で扱い別系統回収/全新規停止、通信中断は同版GETのみ再開。実129空応答・取得中断/改ざん・5失敗条件・21 Notebook/176総カード/対応SE等8群合格。EP1/NN/runtime/helper/Agent/L50/ZIP/image/制限/統計条件は同じ。新151..171：不足Blue/H4同CPU2試合の合格後だけ元160比較を最大2系統で開始。151不存在/Input4 v2・11/102 v1 completeをGET確認、実開始は開始記録参照。性能未確認/no_candidate_selected維持。以下は以前の履歴。
[修正結果](../experiments/2026-10-06_ep1-resumption/result.md) / [開始記録](../experiments/2026-10-06_ep1-resumption/launch_result.md)。

## 2026-10-06 EP1修正版の14診断回収・空出力エラーを保存

**EP1修正版の診断14/16を回収・129の出力なしerrorで停止（2026-10-06 18:30:52 JST）**: 125/126/127/128/130各v1 complete、129 v1/kernel137290862 error・出力0/ログ[]/原因未確認。全765成果物＋API36原本/262,985,349 bytes・実4セル/固定image/CPU/offline/Input版/環境/helper/Agent/L50/ZIPを照合。読取り8/4対は4,558 NN対応・全原票完全一致、動作6/3対は初変更339/255/294秒・target-only/介入前一致、標的変更7。全14試合15,892推論検査合格・対戦エラー0、行動最大1.043970秒/RSS0.889599 GiB。129の対戦開始/エラー数は不明。16:58:11 JSTに監視が空出力assertで停止、保存応答で再現。旧停止原本を保持し、失敗API原本と別系統130を回収、現在failed_stopped_new_starts・実行中0・両PID終了。Blue/H4動作2と性能160未検証、今回POST0/no_candidate_selected/not_evaluable/Agent/L50/ZIP保持。次は空出力回収・他系統継続の修正後に不足2診断だけ同CPUで新規実行（未実装・未開始）。以下は以前の履歴。
[回収結果](../experiments/2026-10-06_ep1-progress-recovery/result.md) / [次の条件](../experiments/2026-10-06_ep1-progress-recovery/next_steps.md)。

## 2026-10-06 EP1修正版の最初1対を開始・段階監視

**EP1修正版の最初2診断を開始（2026-10-06 15:47:36 JST確認）**: 実原票回帰/軽量9群合格の84b8f34保存後、defence-ai125 v1/kernel137284050へPOST一度。running・実4セルSHA/固定image/CPU/Private/offline/TPU Off/Input4 v2・11/98 v1をGET照合。通常A_reference→EP1_readonlyを同Notebook/CPUで新規実行、原票検証は診断0/16・性能0/160、最初2試合実行中/174待機。監視73371/caffeinate73372生存。最初1対合格後だけ残り6読取り→全8後に8動作→全16後に160比較を最大2系統で自動開始/回収/独立検査、異常で新規停止。実完走/NN側録中立性/性能改善未確認、旧124 error/原票/lock/コードとAgent/L50/ZIP/no_candidate_selected保持。全段階合格時の予定最終150 v1、手動Save/POST追加不要。以下は以前の履歴。
[開始証拠](../experiments/2026-10-06_ep1-retry/launch_result.md)。

## 2026-10-06 EP1の検査器修正と同CPU診断の再開準備

**EP1の2検査前提を修正・実原票回帰/軽量9群合格（2026-10-06）**: 変更前722f42b、旧124のerror/failed/原票/lock/コード保持。新実行版でNN forwardと確率的行動選択後RNGを区別し、forward/warm/Policy間/deploy整合を検査。生UUIDは既存検証済み関数のラベル/参照共有関係へ修正。旧1548 NN・確率的stub6推論・NN/乱数6異常・参照5異常・全4ストリーム/診断経路・26 Notebook/176段階カード/対応SEを検査成功。EP1規則/runtime/NN側録/元30 helper/Agent/L50/ZIP/image/Input/制限/統計保持、許容誤差追加なし。読取り8→動作8→新20seed160を同CPU対・最初1対先行・最大2で再固定。125不存在/Input版をGET確認、実開始・回収数は開始記録参照。旧完走Aを新対へ合算せず、性能未確認/no_candidate_selected維持。以下は以前の履歴。
[修正根拠・回帰検査](../experiments/2026-10-06_ep1-retry/result.md) / [開始記録](../experiments/2026-10-06_ep1-retry/launch_result.md)。

## 2026-10-06 EP1の失敗原票回収・2検査前提の不備を確認

**EP1初回を回収：通常A 1戦完走、検査器の前提不備で停止（2026-10-06）**: defence-ai124 v1/kernel137257992はAPI error、105出力＋API6原本/35,838,342 bytesの全SHA・実4セル/旧image/CPU/offline/Input4 v2・11/98 v1を再照合。通常A_referenceは1161秒/387step/1548推論・対戦エラー0、行動合計最大0.505853秒/RSS0.889046 GiB。停止はNN直後と行動選択後RNGの同一要求という検査器不備。元PolicyはisDeterministic=Falseでsamplingが乱数を消費。1548全NN入力/hidden/logits/mask/bytes・forward内RNG不変とsampling後/次Policy/deployのリンクを独立検査成功。さらに生UUIDの直接比較という潜在不備を確認し、既存検証済み参照共有関係検査で全正規化4ストリーム/物理/観測/行動/RNG/結果が固定旧Aと完全一致。旧error/failed/原票/lock/実行コード保持、診断対0・元campaign検証0・175未実行・性能0・no_candidate_selected維持。11:32:31 JST異常停止、両PID終了・実行中0、今回POST0。次は2検査前提の修正と実原票回帰後に同CPU最初1対を新実行版で開始（未実装・未開始）。以下は以前の履歴。
[回収・独立検証](../experiments/2026-10-06_ep1-recovery/result.md) / [次の条件](../experiments/2026-10-06_ep1-recovery/next_steps.md)。

## 2026-10-06 EP1の最初1対を開始・段階監視

**EP1の最初2診断を開始（2026-10-06 11:22:06 JST確認）**: 接続/軽量8群をa421c34へ保存後、defence-ai124 v1/kernel137257992へPOST一度、running・実4セルSHA/旧image/CPU/Private/offline/TPU Off/Input4 v2・11/98 v1をGET照合。通常A_reference→EP1_readonlyの同CPU1対、診断0/16・性能0/160検証、2実行中/174待機。監視70735/caffeinate70736生存。最初1対原票合格後だけ残り6読取り→全8後に8動作→全16後に160比較を最大2系統で自動開始/回収/独立検査、異常で新規停止・他系統回収。実完走/NN側録中立性/改善は未回収、Agent/L50/ZIP/no_candidate_selected/旧error・原票・lock保持。予定最終149は全段階合格時のみ、手動Save/POST追加不要。以下は以前の履歴。
[開始証拠](../experiments/2026-10-06_ep1-execution/launch_result.md)。

## 2026-10-06 EP1の実験接続・段階実行を固定

**EP1を実験コードへ接続・軽量8群合格（2026-10-06）**: 変更前a0edec6、前回固定の護衛距離順位規則を同一SHAで接続。元30 helper/Agent/L50/ZIP/旧imageを保持し、全NN入力/実引数/hidden/logitsのbytes側録・ゲート/独立距離順位/物理検査を実装。26 Notebookで読取り8→動作8→未使用seed160を固定、各診断の最初1対原票合格後だけ次へ・最大2系統・異常で新規停止/他系統回収・POST一度。194入力/24接続fixture/4保存A原票/スタブ6forward/176カード/対応SE等8群と旧Policyテスト合格。ローカル実ASRC/Ray/torch/pickleなし。開始前GETでdefence-ai124不存在/Input4 v2・11/98 v1 completeを確認、実開始・回収数は下記記録を参照。性能未測定/no_candidate_selected維持。以下は以前の履歴。
[実装・検証](../experiments/2026-10-06_ep1-execution/result.md) / [開始記録](../experiments/2026-10-06_ep1-execution/launch_result.md)。

アーキテクチャ選定・環境構築方針・報酬設計など、後から「なぜそうしたか」を説明できるようにするための
記録。提出時の「創意工夫レポート」の元ネタにもなるため、都度追記する。

フォーマット: 日付 / 決定事項 / 背景・調査内容 / 選んだ理由 / 却下した選択肢とその理由

---

## 2026-09-05: ローカルでのシミュレータ実行方式をDocker(Dockerfile.cpu)に決定

**決定事項**: ローカル（Intel MacBook Pro 2019, x86_64, 8GB RAM, GPUなし）でASRCAISim1本体を
要する作業（`validate.py`実行、少数エピソードの動作確認、提出直前の最終サニティチェック）は、
`dockerfiles/Dockerfile.cpu` + `zip_data/simulator_dist.zip` 内 `dist/linux` のwhlを使う
Dockerコンテナで行う。ローカルの素のvenvには ASRCAISim1 自体はインストールしない。

**背景・調査内容**:
- `zip_data/simulator_dist.zip` の `dist/macos/asrcaisim1-2.0.1-py3-none-any.whl` を展開し、
  中の `ASRCAISim1/core/libCore.so` を `file` コマンドで確認したところ
  `Mach-O 64-bit dynamically linked shared library arm64` = **Apple Silicon専用ビルド**だった。
  README.mdにも「MacOS(Apple Silicon)用のwhlファイル」と明記されている。
- このマシンは `uname -m` → `x86_64`（Intel Core i5-8257U @ 1.40GHz）。
- 同様に `dist/linux/asrcaisim1-2.0.1-py3-none-any.whl` 内の `libCore.so` を確認すると
  `ELF 64-bit ... x86-64` で、こちらはこのMacのCPUアーキテクチャと一致する。
- `dockerfiles/Dockerfile.cpu` は Ubuntu22.04 + `dist/linux` を使う構成であり、
  Intel Mac上のDocker Desktopであればエミュレーション（Rosetta/QEMU）なしで
  ネイティブ実行できる（Apple Silicon Macだとむしろ逆にこちらがエミュレーション必須になる）。

**選んだ理由**:
- 評価環境（Linux/vCPU4/メモリ16GB/GPUなし）に最も近い実行環境を、公式に用意された
  Dockerfileでそのまま再現できる。
- アーキテクチャが一致するため、Apple Silicon MacでのDocker実行のようなエミュレーションの
  性能劣化・互換性リスクがない。

**却下した選択肢**:
- **`simulator/`以下のC++ソースをx86_64向けに自前ビルド**: Docker不要で完結するが、
  README記載のビルド手順・注意点（cmake<3.30の指定、Boost互換性など）はApple Silicon向けの
  記述のみで、Intel Mac(x86_64)でのソースビルドは未検証。非力な機種（1.4GHz Core i5/8GB RAM）
  でのビルド失敗・長時間化のリスクが高いため見送り。
- **ローカルでは非実行、Kaggle/Colabのみで動作確認**: Docker導入もビルドも不要だが、
  「ローカルで少数エピソードの動作確認を行う」という当初の開発方針（非力Mac前提の役割分担）が
  実現できなくなるため見送り。

**付随する運用上の注意**:
- Docker Desktop未導入のため、導入が別途必要（本ログ作成時点では未実施）。
- 8GB RAM機であることを踏まえ、Docker Desktopのリソース割当はCPU 2コア／メモリ3〜4GB程度に
  制限する。
- ローカルDockerは「単発〜数エピソードの動作確認」「提出直前の最終サニティチェック」専用とし、
  本番の学習（self-play等）はKaggle Notebooks（主）／Google Colab（従）で行う。

---

## 2026-09-05: torch==2.7.0 のローカル実行手段をDockerに一本化

**決定事項**: ローカルの `.venv`（pip）には `torch` をインストールしない。torchを使うコード
（HandyRLサンプル等）のローカル動作確認は、Dockerコンテナ（`Dockerfile.cpu`、`dist/linux` 由来の
`torch==2.7.0+cpu`）でのみ行う。

**背景・調査内容**:
- PyPIのJSON APIで `torch==2.7.0` の配布ファイル一覧を確認したところ、macOS向けは
  `macosx_11_0_arm64` のみで、**x86_64（Intel Mac）向けwheelが存在しない**ことを確認した
  （PyTorchは近年のバージョンでIntel Mac向けビルドの提供を終了している）。
  他の固定バージョン（tensorflow==2.13.0, pandas==2.1.4, scikit-learn==1.6.1, lightgbm==4.5.0,
  opencv-python-headless==4.11.0.86, timeout-decorator==0.5.0）はいずれもx86_64 macOS向け
  wheelが存在し、実際に `.venv` へのインストール・importに成功している。
- 代替として conda-forge には `pytorch-2.7.0` の `osx-64`（Intel Mac）向けCPUビルドが
  存在することも確認した（`cpu_generic_py310`, `cpu_mkl_py310` 等）。

**選んだ理由**:
- どのみちASRCAISim1本体の実行にはDockerが必須（前項の決定）であり、`Dockerfile.cpu` は
  torchを含む評価環境相当のライブラリ一式をLinux x86_64向けに揃えている。ここに torch専用の
  conda環境を別途追加すると、pip venv・conda venv・Dockerの3系統管理になり、初心者には
  複雑になりすぎると判断した。
- Dockerコンテナ1つを「バージョン一致を保証する唯一の環境」として扱うほうがシンプルで、
  「評価環境と異なるバージョンで動作確認しない」というルールも徹底しやすい。

**却下した選択肢**:
- **conda-forge (miniforge)を追加導入し、torch関連のみconda環境で動かす**: ネイティブに
  高速にtorchコードを試せる利点はあるが、管理する環境が増え、非力なマシン・初心者という
  前提に対して複雑さがリスクに見合わないと判断し見送った。将来的にDocker起動のオーバーヘッドが
  開発速度上の実害になった場合は再検討する。

---

## 2026-09-05: プロジェクトを `~/Desktop` から `~/dev` へ移動（iCloud同期によるファイル消失事故）

**決定事項**: プロジェクトルートを `~/Desktop/defence-ai` から、iCloud「デスクトップと
ドキュメント」同期の対象外である `~/dev/defence-ai` に移動した。以後このプロジェクトは
`~/dev/defence-ai` を正とする。

**背景・調査内容**:
- 環境構築中、`.venv`（pipのpip自体が壊れる）や `rm -rf` の部分失敗（"Directory not empty"）が
  繰り返し発生した。
- 調査の結果、このMacで **iCloud Drive「デスクトップとドキュメント」同期が有効**
  （`FXICloudDriveDesktop = 1`）であり、`brctl status` で `~/Desktop/defence-ai/.venv` 以下の
  大量の小ファイル（site-packagesの`.pyc`など数千個）が同期待ちで滞留していることを確認した。
- 最終的にiCloudが競合と判断し、`~/Desktop/defence-ai` フォルダの中身
  （`CLAUDE.md`・`.claude/`・`docs/`・`zip_data/`）が丸ごと `~/Desktop/defence-ai 2` という
  別フォルダに分離され、元の `~/Desktop/defence-ai` には `.venv` しか残らないという事故が発生した
  （データ自体は `defence-ai 2` 側に無事残っており、消失はなかった）。

**選んだ理由**:
- Python venvのような大量の小ファイルを扱う開発ディレクトリと、iCloud Desktop同期の相性が
  悪いことは広く知られている問題であり、対症療法（同期を待つ、頻繁にコミットする等）では
  再発を防げない。
- アカウント全体でiCloud「デスクトップとドキュメント」同期を無効化する案もあったが、Desktop上の
  他の個人ファイルにも影響するため見送り、プロジェクトフォルダを同期対象外の場所へ移すという
  影響範囲の小さい対処を選んだ。

**対応内容**:
- `defence-ai 2`（無事だったファイル）から `CLAUDE.md`・`.claude/`・`docs/`・`zip_data/` を
  SHA256チェックサム照合の上で `~/dev/defence-ai` にコピーし、`.venv` は作り直した
  （venvは生成物であり壊れた状態を引き継ぐ理由がないため）。
- 確認・削除の許可を得た上で、Desktop側の2つのフォルダ（`defence-ai`, `defence-ai 2`）は削除した。

**教訓**: 今後このプロジェクトに関するファイルは `~/Desktop` や `~/Documents`
（iCloud同期対象）には置かない。

---

## 2026-09-05: 開発プロトコル（Phase 0〜7）を採用

**決定事項**: `docs/implementation_protocol.md` にまとめたPhase 0〜7の開発プロトコルを採用する。
土台はゼロから自作せず、`simulator/sample/`に同梱されている公式HandyRLサンプル一式
（Agent/Reward/SetTransformer実装/学習ループ/模倣学習/MatchMaker/評価ハーネス）を使う。

**背景・調査内容**:
- `docs/第5回...攻略戦略.pdf`（deepresearch）が「サンプル同梱のHandyRL改造版を土台にする」ことを
  過去大会(第3回・第4回)の上位解法から導いていた。
- 実際に `simulator/sample/` の中身（`R8ContestTorchNNSampleForHandyRL.py`,
  `SetTransformer.py`, `main.py`+`handyrl/`, `ExpertBI`設定, `R8ContestTwoTeamCombatMatchMaker`,
  `evaluator.py`）を確認し、deepresearchの想定通りの部品が実在することを検証した。
  `R8_contest_learning_config_S.json` には密報酬3種＋勝敗報酬を合成する構成が既にサンプルとして
  含まれている。

**選んだ理由**:
- 過去3回分の大会で上位者が全員「サンプル改造」路線であり、自作は非効率と判明している。
- 手持ちの部品を検証した上で採用することで、存在しない機能を前提にした計画倒れを避けられる。

**Phase構成**（詳細は `docs/implementation_protocol.md`）:
0(完了)環境疎通確認 → 0.5ベースライン投稿 → 1模倣学習 → 2密報酬RL → 3疎報酬ファインチューン →
4自己対戦・リーグ化 → 5センサ融合強化 → 6ハイパラ探索 → 7提出2体選定・レポート執筆。

**Claude Codeモデルの使い分け**: デフォルトSonnet 5、カリキュラム設計(Phase4)・アーキ設計(Phase5)・
創意工夫レポート執筆(Phase7)など設計判断の比重が高い場面のみOpus 5に切り替える方針とした
（コストと設計品質のバランス）。

---

## 2026-09-05: HandyRL(ray)の実行はローカルで一切試みず、全てKaggleで行う方針に転換

**決定事項**: `simulator/sample/scripts/R8Contest/HandyRLSample/main.py`（ray分散処理を使う
HandyRL学習ループ）は、軽量な「スモークテスト」であってもローカルDockerでは実行しない。
Phase1以降の学習系タスクは全てKaggle Notebooksで行う。ローカルは`validate.py`等、rayを
使わない範囲の実装・動作確認に限定する。

**背景・調査内容**:
- Phase1準備として、`policy_to_imitate: ["Expert"]`等パラメータを極小化したスモークテスト用yaml
  (`R8_contest_open_sample_S_smoketest.yaml`)を作成し、ローカルDockerで`main.py --train`を
  試みた。
- 1回目: `ray._private.ray_constants.NODE_DEFAULT_IP`が存在せずcrash。原因は`rayUtility`の
  依存指定が`ray>=2.7.0`と下限のみでバージョン上限を固定しておらず、pipが最新版(2.58.0、
  非公開定数削除済み)を入れていたため。→ try/exceptでハードコード代替してパッチ。
- 2回目: `ray.init()`がタイムアウト。ログを追うと、`Dockerfile.cpu`がrayの要求に反して
  `protobuf==3.20.3`へダウングレードしている影響でrayのdashboardモジュールがクラッシュし、
  それに引きずられてray本体の起動が失敗していた。→ `include_dashboard=False`でパッチ。
- 3回目（パッチ適用後）: 試みる前にホストの空きメモリを確認すると、**ユーザーが他の
  アプリを全て閉じた状態でも空きメモリが24MB**という状況だった。内訳を調べると、
  Docker Desktop用VMに4GB(3.8GiB)を確保済み、macOS自体のwired memoryが常時2.2〜2.3GB、
  という構造的な逼迫であり、個別プロセスを閉じても解消しないことが判明した。

**選んだ理由**:
- このMac(8GB RAM)は、Docker VM(4GB)を除くと実質4GB程度しか使えず、そこにray本体の
  常駐プロセス群(GCS・raylet・object store等)を追加で起動する余地がないと判断した。
- これは当初のdeepresearch戦略が既に指摘していた「学習本番はMacでは非現実的」という
  前提と整合する。境界線は「ASRCAISim1を動かせるか」ではなく「rayを起動できるか」に
  あることが今回の実験で具体的に判明した。
- 見つけた2つのバグ修正(NODE_DEFAULT_IPパッチ、include_dashboard=False)はray自体の
  問題であり、Kaggle側でも`pip install`で最新rayが入れば再発しうるため、そのまま
  Kaggleでも活用できる。

**対応内容**:
- ローカル↔Kaggleのコード同期のため、GitHubにプライベートリポジトリ
  (`git@github.com:MasahiroTatsuta/defence-ai.git`)を作成しpush。Kaggle Notebook側は
  ここから`git clone`してコードを取得する運用とする。
- `gh` CLIの導入は試みたが、Homebrewがこの機種(Intel Mac)向けのビルド済みバイナリを
  提供しておらず依存の`go`をソースからビルドする重い処理になったため中止。既存のSSH鍵が
  GitHubに登録済みだったため、リポジトリ作成はユーザーがGitHub Web UIで行い、pushは
  SSH経由で実施した。

---

## 2026-09-05〜06: Kaggle上でのPhase1模倣学習スモークテスト、複数の環境差異を修正（進行中）

Kaggle Notebook上で`main.py`（HandyRL学習ループ）を動かす過程で、ローカルでは踏まなかった
複数の問題が判明し、都度`main.py`等にパッチを当てた。

1. **Python 3.12 vs 3.10**: Kaggleのデフォルト実行環境はPython 3.12だが、`asrcaisim1`
   wheelの`libCore.so`はPython 3.10専用ビルド。→ システムに元からあった`/usr/bin/python3.10`を
   使い、`virtualenv`（`venv`標準モジュールは`python3.10-venv`のapt取得が404で失敗したため
   使わず、ensurepip非依存の`virtualenv`パッケージを利用）でPython3.10環境を作成。
2. **tensorboard未インストール**: `handyrl/train.py`が`torch.utils.tensorboard`を使うため追加。
3. **PYTHONPATHがrayワーカープロセスに伝わらない**: `r8_contest_sample`はpipインストールされた
   パッケージではなくPYTHONPATH経由のローカルプラグインのため、rayが生成するLearner/Worker等の
   別プロセス（既に起動済みのPythonインタプリタを使い回す）には`runtime_env`経由の環境変数だけでは
   反映されない（sys.pathはインタプリタ起動時に一度だけ構築されるため）。→ `main.py`の
   `additionalInitializer`フック内で直接`sys.path`を書き換えるよう修正。
4. **configがC++版クラス名を指定**: `R8_contest_agent_ruler_reward_models.json`が
   `r8_contest_sample.R8ContestAgentSample01`等（C++版、ビルドしていない）を指定しており、
   「not registered as a class name in the Factory」エラーの真因だった。→ Python版
   （`R8ContestPyAgentSample01`等）に置き換え。

上記4点を修正後、学習ループ自体は起動し、複数エピソードが完走、Learnerも学習を開始した
（`Learner started training`）ことを確認。しかし**模倣学習(`policy_to_imitate: ["Expert"]`)を
有効にした状態で2時間経っても`epoch 0`から進まない**現象が発生。ログを見る限りExpertとの
対戦が一度も発生していなかったため、模倣学習のバッチ生成がExpertの経験データ待ちで
ハングしている可能性を疑い、切り分けのため`policy_to_imitate: []`（模倣学習オフ）で
`R8_contest_open_sample_S_kaggle.yaml`（GPU+並列4）を実行して原因を特定中。

**教訓**: `simulator_dist.zip`に同梱されたサンプル一式は、ドキュメントに書かれている
設定例（学習config等）をそのまま使うと、C++版とPython版の混在やバージョン非互換など、
提供時点から動作しない箇所が複数ある。鵜呑みにせず、エラーメッセージを都度一次情報として
突き合わせる必要がある。

---

## 2026-09-06: 「epoch 0から進まない」の真因を特定・修正 — CPU要求の合計が実コア数を超過

**決定事項**: `handyrl/train.py`・`handyrl/batcher.py`にハードコードされていた
`num_cpus=1`（ReplayBuffer, MatchMaker, Learner, BatcherWorker×num_batchers個）を
それぞれ0.25〜0.5の分数CPUに引き下げ、あわせてyaml側の`worker_options.num_cpus`も
1.0→0.25(ローカル)/0.5(Kaggle)に引き下げた。

**背景・調査内容**:
- 模倣学習を無効化した状態でも、17エピソード完走・Learner学習開始後もmodel_epochが
  0から進まない現象が継続。`ray.get([...isRunning...])`という通常のポーリング処理中に
  KeyboardInterruptで正しく止められたことで、「本当にハングしているのではなく、
  正常なポーリングループ中」であることが判明し、model_epoch不増加の原因は別プロセス
  （Learner/Trainerスレッド内部）にあると特定。
- `handyrl/train.py`のTrainer.train()は`self.batcher.batch()`(=`Batcher.batch()`=
  `self.queue.get()`)が最初の1件を返すまでブロックし続ける実装。`Batcher.batch()`の
  データは`BatcherWorker`アクター群が`replay_buffer.select_episode`から生成して
  queueに詰める。
- コードを直接確認したところ、`ReplayBuffer`(num_cpus=1)・`MatchMaker`(num_cpus=1)・
  `Learner`(num_cpus=1)・`BatcherWorker`×`num_batchers`(各num_cpus=1、ハードコード)が
  全てray上でCPUを1個ずつ占有要求する実装だった。
  - smoketest設定(num_parallel=1, num_batchers=1)でも合計5CPU要求 vs
    ローカルDocker=2CPU上限、Kaggle=4CPU(`nproc`で確認)。
  - kaggle.yaml設定(num_parallel=4, num_batchers=2)では合計9CPU要求 vs Kaggle=4CPU。
  - rayはアクターが要求するCPUを確保できない場合、**エラーを出さず該当アクターを
    無期限にpending状態にする**ため、見かけ上「進んでいるのに一部だけ進まない」
    ハングとして観測されていた。

**選んだ理由**:
- これらのアクター(ReplayBuffer/MatchMaker/BatcherWorker)はI/O待ちが主でCPU計算量は
  小さいため、フルCPU1個を占有する必要はなく、分数CPU化が妥当。Learnerも主にGPU
  (num_gpus)を使うため0.5で十分と判断。
- yaml側の`worker_options.num_cpus`も同様に引き下げ、Worker数を増やしても
  合計CPU要求が実コア数を超えないようにした。

**却下した選択肢**:
- **num_parallel/num_batchersを1に固定し続ける**: それでも固定コスト(ReplayBuffer+
  MatchMaker+Learner=3CPU程度)だけで実コア数に迫り、並列化のメリットを全く
  活かせないため見送り。

**次のアクション**: この修正を適用した状態で、模倣学習オフのままKaggleで再実行し、
model_epochが進むか確認する。進めば模倣学習(`policy_to_imitate: ["Expert"]`)を
再度有効化して同様に確認する。

**結果（2026-09-06、Kaggle GPU T4、num_parallel=4/num_batchers=2で実行）: 成功。**
epoch 0→1と正常に進み、`epochs:2`の設定通り2回のモデル更新後にワーカーが正常終了
（`Learner finished server`）。所要時間は約35分(elapsedTime 2107.0 sec)。
CPU要求超過の修正がハングを解消したことを確認。
終了直前に`ray.exceptions.OwnerDiedError`（PrioritizedReplayBuffer.add_episodes）が
出たが、これは学習完了後のシャットダウン時に既に終了したワーカーの保有データを
参照しようとした際のray側の競合エラーで、学習自体の成否には影響しない。
次は`policy_to_imitate: ["Expert"]`を再度有効化し、模倣学習込みで同様に完走するか
確認する（Phase1の本来の目的）。

**追加結果（2026-09-06、`policy_to_imitate: ["Expert"]`再有効化後）: 成功。**
epoch 0→1と正常に進み、2回のモデル更新後(`updated model(669)`→`updated model(993)`)に
`Learner finished server`で正常終了。終了直前に`OwnerDiedError`（前回と同種）と
`OSError: Writer is closed`（既に閉じたtensorboard writerへの書き込み試行）が出たが、
いずれも学習完了後のシャットダウン時競合エラーで学習の成否には影響しない。

**Phase1（模倣学習によるHandyRL学習パイプラインの疎通確認）はこれで完了とする。**
残課題（低優先度）: シャットダウン時の`OwnerDiedError`/`Writer is closed`を解消したい
場合は、ワーカーのシャットダウン順序を調整する必要があるが、学習の正常完了を妨げないため
現時点では対応しない。

---

## 2026-09-07: Phase2（密報酬RL初回本番学習）の設計

**決定事項**:
1. **報酬構成**: 密報酬3種（`MyReward01-1`, `MyRewardSample01`, `MyReward02`）のみを使用し、
   疎報酬（`MyWinLoseReward`、勝敗+2/-2/引分0相当）は除外する。deepresearch戦略が推奨する
   「密→疎の2段階学習」（Phase3で疎報酬のみに切り替えてfine-tune）に従う。
   新設定ファイル: `R8_contest_learning_config_S_phase2_dense.json`。
2. **模倣学習**: `policy_to_imitate: ["Expert"]`はPhase2でも維持する（ユーザー判断）。
   vendorサンプルの元々の仕組み上、Expertとの対戦は対戦相手プールに混ざる一種の対戦相手として
   自然に扱われるため、密報酬RLと並存させても学習を歪めるリスクは低いと判断。
3. **終了条件**: `epochs: -1`（無制限）+ `time_limit: 28800`（8時間）に変更。
   train.pyに元々`time_limit`（秒）超過で自動終了する機能があることを確認して活用。
   Kaggleの9時間セッション上限に対し1時間の安全マージンを確保。
4. **その他パラメータ**: `minimum_episodes`/`update_episodes`を5→20（診断用の極小値から、
   勾配が安定する程度に増量）、`maximum_episodes`(replay buffer)・`capacity`
   (PrioritizedReplayBuffer)をサンプル既定値(3000, 2000000)に戻す（診断用に絞る必要が
   なくなったため）。`batch_size:16`はtxfjw氏の実績値をそのまま維持。

**記録先**: `experiments/2026-09-07_phase2-dense-reward/`（config.yamlのコピー・result.md）。

**運用上の注記**: ローカルの`defence-ai-cpu` Dockerイメージ(8.93GB)は、学習が全面的にKaggle
に移った現状では使用頻度が低く、ディスク空き容量が4.2GBまで逼迫していたため削除した
（あわせて`docker system prune`でビルドキャッシュ8.9GBも削除、空き容量9.3GBまで回復）。
提出前の最終サニティチェック時に再ビルドする。

---

## 2026-09-07: Phase2（密報酬RL初回本番学習）完了・成功

Kaggle GPU T4、`R8_contest_open_sample_S_phase2.yaml`（num_gpus:1, num_parallel:4,
policy_to_imitate維持、MyWinLoseReward除外の密報酬のみ）で8時間(`time_limit:28800`)の
本番学習を実行。`Time limit reached.`で正常終了、290エピソード・12回のモデル更新完了。

**結果**: 対ルールベース(Initial)レーティングが1500→1657.21まで上昇。episode115以降で
明確にInitialへの勝率が向上しており、密報酬RLによる学習効果を実証できた。
方策損失は0.2〜0.3で安定、価値損失は一貫して小さく、エントロピーは8.25→7.64と単調減少
（方策の確信度が高まっている）。詳細は`experiments/2026-09-07_phase2-dense-reward/result.md`参照。

**副次的な確認事項**: Phase1診断時に「模倣学習(policy_to_imitate)がExpertとの対戦待ちで
ハングしているのでは」と疑ったが、模倣学習を維持したままのPhase2が問題なく機能し明確な
性能向上を示したことから、この疑いは誤りで、真因は別途特定済みのCPU要求超過だったことが
改めて裏付けられた。

**次のアクション**: Phase3（疎報酬fine-tune、`Learner-latest.pth`を`initial_weight`に指定）は、
SIGNATE主催の環境構築アドバイスミーティング（2026-09-07頃予定）の内容を確認してから
着手する方針（ユーザー判断、GPU無料枠を大きく使う前に方針転換リスクを見極めるため）。

---

## 2026-09-09: SIGNATE初級セミナー参加・Phase3着手判断の材料整理

Phase2完了時に「Phase3（疎報酬fine-tune）はSIGNATE主催ミーティングの内容を確認してから
着手する」としていた、そのミーティング（初級セミナー、講師: 中村氏／SIGNATE）に参加。
資料一式をリポジトリへ取り込んだ。要点の全文は `docs/seminar_2026-09-09/summary.md`。

**取り込んだもの**:
- `docs/seminar_2026-09-09/` … 講演スライドPDF、書き起こしPDF（質疑を含む）、スクショ6枚、`summary.md`
- `tutorial/` … 配布 `tutorial.zip` の展開物。教材が「simulator_dist直下に置く」前提のため
  リポジトリ直下に配置（`SimpleAgent/`＝最小ルールベース、`RLAgent/`＝学習可能版、
  `MyReward.py`、`seminar_config.yaml`、`setup_workspace.py`）
- `zip_data/tutorial.zip` … 配布zip本体（`.gitignore`対象）

**Phase3の判断に直結する事実**:
1. **投稿機能が未実装**。「今月中旬ごろの投稿機能実装を目指して対応中」（お詫びスライド）。
   2026-09-09時点で提出はできない。
2. **シミュレータ修正版の配布が「中旬、もしくはもう少し後」**。まとめて出す方針。
3. **講師が明言（書き起こし 59:44）**: 「強化学習をあまりこのタイミングでやってしまうと、
   修正版が来たときに役に立たない可能性もあるので、あまり詰めない方がいいかもしれない。
   アイデアベース／どう設計したら効率がいいかの検証までにして、ルールベースを詰めるとか、
   どうやったら効率よく強化学習できそうかに絞ってやるのがまずいい」
4. **索敵仕様が根本変化**（レーダ実効距離100km→60km相当・確率検出＋観測誤差、IRST新設）。
   スライド6に「重みは読込可だが索敵変化で実戦性能低下、**再学習前提**」と明記。

→ **Phase2で得た `Learner-latest.pth` は、修正版配布後に再学習が必要になる可能性が高い。**
Kaggleの週30時間GPUクォータを今このタイミングで Phase3 に投入するのは、投資が無駄になる
リスクが大きい。**Phase3の本番学習は修正版シミュレータの配布を待って着手する**方針とし、
待機期間は下記に充てる（この期間の作業はGPU不要でローカルDockerのみで完結する）。

**待機期間にやること（講師推奨のハイブリッド戦略と一致）**:
- ルールベースの作り込み。講師は「ルールベースで1〜2日頑張ればベンチマークにほぼ100%勝てる」
  「いきなり強化学習だと強い状態にならない。ルールベースで追い込みつつ徐々にRLへ置き換える」
  （49:49, 01:01:53）と述べており、これが最も効率のよい進め方とされた。
  具体案: 4機への役割分担（ディフェンス/アタッカー）と高度の使い分け、護衛対象機への
  迂回接近、対象別の射撃距離最適化（反撃してこない護衛対象には接近して確実に）、
  回避行動に必ず「降下」を入れて旋回速度を稼ぐ。
- 場外対策の実装確認。今年から範囲外は 0.01点/km/秒 の**独立ペナルティ（得点相殺不可）**、
  10km×100秒の逸脱で失格。戦域は±150km四方だが初期配置では後方の余裕が55km程度しかなく、
  被弾警報での180度反転を繰り返すと `PENALTY` で失格して負ける。
  → **場外までの余裕を Observation に必ず入れる**（教材が実測で確認した事例として明記されている）。
- `tutorial/SimpleAgent` をローカルDockerで動かし、ベースラインを実測する
  （Dockerイメージは2026-09-07に削除済みのため再ビルドが必要）。

**その他、方針の裏付けが取れた点**:
- **S方式（分散型）**は昨年の上位入賞者でほぼ主流。1試合で複数機分のデータが取れ学習効率が
  約4倍、機数増減に強い。我々の `R8_contest_learning_config_S_*` は妥当。
  ただしチーム連携の学習にはネットワーク側の工夫（Attention等）が要るとされた。
- **最終評価はランキング50%＋レポート50%**で、コンペのテーマが強化学習であるため
  「ルールベースだけで1位になってもレポートは0点」（44:33）。入賞目標である以上、
  RLの組み込みは必須であり、Phase2〜3の路線自体は正しい。

**未反映の技術的注意点**（実装時に効くもの、詳細は summary.md §7）:
- `commands` は必ず `control()` で出す。`deploy()` だけで書くと基底クラスが毎tickリセットして
  `asset.CONTROL() failed` で落ちる。`interval.step: 3.0` では確実に顕在化する。
- 学習時（`seminar_config.yaml` の `policy_config.Learner.model_config`）と推論時
  （`RLAgent/model_config.yaml`）のネットワーク構成は完全一致必須。不一致だと `.pth` 読込に失敗。
- 制限時間は 1200→**1800秒**に延長。`hit_rate` は引き分け時に0になる仕様。
- 仕様の正はドキュメントではなく**シミュレータの実動作**（Doxygenに更新漏れあり）。
- 生成AIの利用はOK（入力データが学習される設定は外すこと）。講師自身も環境構築を
  コーディングエージェントに任せたと明言。

**次のアクション**: 中級セミナー（2026年10月予定、昨年上位入賞者のアプローチ／レポートで
高得点を取るポイント／強化学習サンプルコード紹介）にも参加する。

---

## 2026-09-09: Kaggle成果物の回収と、Phase2学習環境がバージョン規定から逸脱していた件

Phase1/2 の Kaggle Notebook (`masahirotatsuta/defence-ai`, version 2) の成果物をローカルへ
回収した。あわせて `kaggle_nb/` にクラウド実行用のスクリプトを整備した。

**回収したもの**（`experiments/2026-09-07_phase2-dense-reward/` 配下）:
- `matches.csv` … 290エピソード分の全対戦記録。`Rating[Learner]`/`Rating[Initial]` を含み、
  1500→1657 の推移の一次資料。レポート用の図はここから作れる
- `tensorboard/events.out.tfevents.*` … 学習曲線の原本（2ファイル）
- `matchmaker/Learner-{5,10}.dat` … MatchMaker の状態スナップショット
- `kaggle_stdout.log` … 実行時の標準出力全文（316KB）
- `installed_packages.txt` … 実際に入ったパッケージ一覧（pip freeze 相当）
- `kaggle_nb/notebooks/defence-ai.ipynb` … Notebook 本体（4セル）と `kernel-metadata.json`

`.pth` 3ファイルはローカルの `checkpoints/` と md5 一致を確認済みのため再取得しない。

### 判明した問題: Phase2の学習環境が評価環境の指定バージョンとズレていた

`installed_packages.txt` により、Phase2 の学習が以下の環境で行われていたことが判明した。

| パッケージ | 評価環境の規定（CLAUDE.md §3） | Phase2の実際 |
|---|---|---|
| torch | 2.7.0 | **2.14.0** |
| pandas | 2.1.4 | **2.3.3** |
| lightgbm | 4.5.0 | 4.5.0 |
| numpy | （規定なし） | 2.2.6 |
| ray | （規定なし） | 2.58.0 |
| protobuf | （規定なし） | 7.36.1 |

**原因**: `dist/linux/requirements.txt` は whl のファイル名を並べているだけで依存の
バージョンを一切固定していないため、pip が全ての推移的依存を最新に解決した。Notebook 側でも
`lightgbm==4.5.0` しか固定していなかった。

**影響**: 学習済み `.pth` は state_dict なので torch 2.14→2.7 で読める可能性は高いが保証はない。
また提出物は評価環境の torch 2.7.0 上で動くため、モデル定義が 2.7 以降の API に依存していれば
そこで落ちる。CLAUDE.md §3 の「ここからズレると『ローカルは動くのに本番で動かない』事故になる
ため一切妥協しない」という方針に照らして、これは是正すべき逸脱である。

**対応**: `kaggle_nb/setup.sh` を修正した。whl を入れた**後**に評価環境の指定バージョンへ
強制的に揃える順序とし（先に torch を入れても whl のインストールで上書きされるため）、
最後に torch/pandas の実際のバージョンを表示して確認できるようにした。
Phase3 の学習はこの修正版セットアップで行う。

なお protobuf は、初級セミナー教材が 3系 + `googleapis-common-protos==1.63.0` を案内している
一方、Phase2 は 7.36.1 のまま ray が正常動作していた。したがって固定せず、
ImportError が出た場合のみ教材の案内を試す方針とした（`setup.sh` にコメントで記載）。

### 副次的な発見

- **Kaggle の新形式APIトークン（`KGAT_` 始まり）は公式 `kaggle` CLI では使えない。**
  新形式は `Authorization: Bearer` 専用だが、CLI は最新の 1.7.4.5 時点でも
  `username:key` の HTTP Basic 認証しか実装しておらず 401 になる（実測で確認）。
  そのため REST API を Bearer で直接叩く `kaggle_nb/fetch_kernel.py` を用意した。
- **Notebook の出力に `git clone` したリポジトリ全体が含まれ、65,874ファイルに膨れていた**
  （`.git/` 込み、venv も `/kaggle/working` 配下）。Save Version のたびにこれが保存される。
  `setup.sh` では venv を `/tmp/venv310` に置いて出力から外した。
- Kaggle Dataset `masahirotatsuta/asrc-simulator-dist` に `dist/` が登録済みであることを確認。
- Kaggle CPU セッションは 4コアで**評価環境の vCPU 4 と一致**し、インターネットを OFF にできる。
  ローカルDockerは8GB機の制約で2コアに絞る必要があり `--time-out 3.0` の検証が本番とズレるため、
  対戦の動作確認は Kaggle CPU セッションで行う方針とする（GPUクォータも消費しない）。
  そのためのバッチ実行スクリプトとして `kaggle_nb/run_matches.py` を用意した。

---

## 2026-09-09: 評価ループの整備（src/fight.py の計測項目を追加）

自作エージェントの強さを測れるようにするため、`src/fight.py` に診断用の出力項目を追加した。
初級セミナーで講師が「出力する項目を増やしても投稿ファイルには全く影響しない」（22:07）と
明言しているため、配布物への手入れとして許容される範囲と判断した。

**背景**: 配布版の `fight.py` は `hit_rate` / `time_bonus` / `step_count` を既に出力している
（当初「hit_rateは講師が独自に追加したもの」と誤解していたが、配布版に元から入っていた）。
実際の不足は、`hit_rate` が**勝者の分しか計算されず、引き分けや無効試合では 0.0 に潰れる**点
だけだった（`fight.py:452`。講師も 22:21 で同じ指摘をしている）。今年は評価軸に命中率が
入ったため、負け試合・引き分け試合でも自陣営の命中率を追えないと改善の方向が分からない。

**変更内容**: 得点計算に使われる `hit_rate` は一切変更せず、診断用の内訳を別キーで追加した。
- `hit_rates` … 陣営別の命中率（勝敗によらず算出）
- `launchedMissiles` / `wastedMissiles` … 陣営別の射撃弾数・非命中弾数
- `spentTime` … シミュレーション内の経過秒数（900秒が時間点の境界。既存の `finishedTime` は
  実時間、`step_count` はステップ数であり、いずれも時間点の判定には直接使えない）

算出式は公式のものと同一にして比較可能性を保った。したがって公式実装の癖もそのまま引き継ぐ:
撃墜された機体が抱えていた残弾も「射撃した」と数えられる（`remainedNumMissiles` が生存機の
分しか集計されないため）、誘導弾以外の要因で彼機が減ると命中率が 1.0 を超えうる、の2点。

**あわせて** `kaggle_nb/run_matches.py` を新項目に対応させ、自陣営命中率・平均決着時間・
「決着した試合のうち900秒以内だった割合」を集計するようにした。集計ロジックは合成データで
単体検証済み（引き分け時に公式 `hit_rate` が 0 でも自陣営の値を拾えることを確認）。
実機での検証は Kaggle CPU セッションでのベースライン実測時に行う。

---

## 2026-09-09: ベースライン初回実測と、計測系のバグ3件の修正

Kaggle CPU セッション(nproc 4)でベースラインを実測した。環境は
**torch 2.7.0+cpu / pandas 2.1.4** で評価環境の規定どおりに揃い、前回のズレは解消。
`ASRCAISim1 OK`、3組×20戦（Red/Blue 各10戦）を**エラー0件**で完走した。

### 初回の実測値（この数値は下記バグのため参考値）

| 対戦 | 結果 | 平均スコア | 終了理由 |
|---|---|---|---|
| BenchMark 対 BenchMark | 3勝6敗（+引分11） | 0.472 | ELIMINATION 9 / TIMEUP 11 |
| MyAgent 対 BenchMark | 3勝8敗（+引分9） | 0.446 | ELIMINATION 11 / TIMEUP 9 |
| SimpleAgent 対 BenchMark | 0勝16敗（+引分4） | 0.277 | ELIMINATION 16 / TIMEUP 4 |

SimpleAgent の全敗は教材の記述どおりで、**エラー0件**という健全性の要件は満たしている。

### 修正したバグ

**(1) `src/validator.py` — 引き分けが常に0と数えられていた（配布版のバグ）**

`fight.py` の `run()` は引き分け時に `winner = 'Draw'` を返すが、`validator.py:174` が
`elif winner == '':` としか比較しておらず、`num_draw` が一度も加算されていなかった。
実測で「勝敗数の合計が試合数に満たない」ことから発覚（例: Red 10戦で
ELIMINATION 4・TIMEUP 6 なのに 1勝3敗0分）。今年は TIMEUP による引き分けが半数を占めるため、
放置すると勝率の分母を誤読する。`winner in ('', 'Draw')` に修正した。

**(2) `kaggle_nb/run_matches.py` — 勝敗判定を配布版に依存させない形に変更**

上記の修正とは別に、集計側でも `validation_results.json` の `win`/`loss`/`draw` に頼らず、
`scores` の大小から自前で勝敗を判定するようにした。配布版の実装に依存しないほうが安全なため。
合成データで「勝敗数の合計が試合数に一致する」ことを検証済み。

**(3) `src/fight.py` — 命中率が実態より大幅に低く出る問題**

公式の命中率は `launchedMissiles = 初期弾数 - 生存機の残弾` で算出するため、
**撃墜された機体が抱えていた未使用の弾も「射撃した」と数えられる**。自軍が多く撃墜される
ほど分母が水増しされ、実測では BenchMark 同士でも命中率 0.033 という非現実的な値になった。
公式スコアの算出は勝者に対してのみ行われるため公式実装では問題が表面化しにくいが、
改善の方向を見る診断指標としては使えない。

→ 撃墜機の残弾も差し引いた `hit_rates_all` を追加した(`hitCounts` / `launchedMissilesAll` も
併せて出力)。公式の `hit_rate` / `hit_rates` はそのまま残してあるので混同しないこと。
`run_matches.py` は両方を表示する（`命中率 x.xxx(公式式 y.yyy)`）。

### あわせて確認できたこと

- `fight.py` を読んで、**オープン部門は機体性能がランダム化される**ことを確認した
  （`asset_spec_randomization`）。`num_missiles` が **4〜8 でランダム**、`rcs_scale`・
  `radar_range`・`radar_coverage`・`irst_range`・`maximum_speed`・`missile_thrust`・
  `shot_approval_delay` も機体ごとにランダム。護衛対象機は `rcs_scale` 6.4〜16.0。
  初級セミナーの「ランダム性増加、固定パターン最適化は不利」はこれを指す。
  **弾数が試合ごとに変わるため、命中率の比較には試行回数が要る。**
- 1試合あたりの所要時間は 4並列で約 90〜150 秒。20戦で約10分。

### 次のアクション

修正版で再実測する。BenchMark 同士（および中身が同一の MyAgent 対 BenchMark）は
理論上 50% になるはずで、初回は決着した20戦中6勝（30%）だった。二項検定で p≈0.12 と
有意ではないため、バグ修正後に試行回数を増やして確認する。ここが 50% から外れるなら
陣営そのものに有利不利があることになり、戦術設計に影響する。

---

## 2026-09-10: ベースライン実測（600戦）完了。計測系の健全性を確認し、伸びしろを特定

Kaggle CPU セッションで 3組×200戦（計600戦、約4時間、**エラー0件**）を実施。
詳細は `experiments/2026-09-10_baseline/result.md`。環境は torch 2.7.0+cpu / pandas 2.1.4 /
nproc 4 で評価環境の規定どおり。

**計測系は健全と判定した。** `Agents/MyAgent` は配布時点で `Agents/BenchMark` と同一なので、
BenchMark対BenchMark と MyAgent対BenchMark は「同一エージェント同士＝勝率50%」という
同じ仮説の独立した反復にあたる。平均スコアは 0.4931 / 0.4867（理論値0.5）、決着ベース勝率は
46.7% / 44.3% でいずれも二項検定 p>0.25。合算237戦中108勝（45.6%）。
**2026-09-09 の初回実測で見えた「30%」はサンプル不足によるノイズだった**（決着20戦、p≈0.12）。
陣営（Red/Blue）による有意な偏りも検出されなかった。

さらにスコア式の検算も一致した。勝者57戦の平均で
`0.6 + 0.3×0.1152 + 0.0852 = 0.7197` が実際の平均スコア 0.7197 と小数点以下4桁まで一致し、
`fight.py` のパッチを含む集計パイプライン全体の正しさが確認できた。

### 判明した伸びしろ（今後の設計判断の根拠）

勝者スコア 0.720 の内訳は **勝利 0.600 ＋ 命中率 0.035 ＋ 時間点 0.085**。

1. **時間点はほぼ天井**。最大0.1に対して既に0.085取れている（勝てる試合は平均919秒で決着）。
   ここを詰めても伸びは 0.015 しかない。**速攻を主目的に据える必要はない。**
2. **命中率が最大の伸びしろ**。寄与はわずか 0.035（最大0.3）で、勝者の命中率は中央値0.09・
   最大0.33。BenchMark ですら10発撃って1発当たる程度であり、**最大 +0.265 の余地がある。**
   セミナーで講師が「射撃距離の最適化」「無駄撃ちを減らす」を繰り返し挙げていたのは
   このスコア構造を踏まえたものと考えられる。
3. **引き分けが約4割**（BenchMark同士で200戦中78戦がTIMEUP、双方0.5点）。
   引き分けを勝ちに変えれば1試合あたり +0.22 で、命中率改善と同等以上のインパクトがあり、
   しかも決着を早めれば時間点も付く。

→ **改善の優先順位は「引き分けの削減 ≧ 命中率の改善 > 時間短縮」**とする。
deepresearch戦略資料およびセミナーの「速攻が有利」という表現は、時間点そのものより
「決着させること（引き分けを避けること）」の効果が大きいという形で理解するのが正確である。

### SimpleAgent の位置づけ

200戦で **0勝182敗18分**、平均スコア 0.2423。教材の記述（3戦全敗）どおりで、1勝もできない。
ただしエラー0件、場外失格（PENALTY）は200戦中2件（1%）に留まり、教材の場外対策は機能している。

→ 自作ルールベースは SimpleAgent の延長ではなく、**BenchMark（`BasicAACRuleBasedAgent01`）の
挙動を参考にして組む**方が近道と判断する。SimpleAgent は Observation/action の設計例および
「エラーなく完走する最小構成」の参照先として使う。

### 次のアクション

自作ルールベース `Agents/RuleBasedV1` の実装に着手する。

---

## 2026-09-10: 勝敗条件の解明 — 戦闘機の撃墜は1点にもならない

`Agents/RuleBasedV1` の設計に入る前に、なぜ引き分けが4割発生するのかを調べたところ、
**このコンペの勝敗条件を根本的に誤解していた**ことが判明した。

### 根拠: `r8_contest_models/config/factory/ruler.json`

```json
"modelNamesToBeConsideredForElimination": { "Red":[".*Escorted.*"], "Blue":[".*Escorted.*"] },
"terminalAtElimination": true,
"terminalAtBreak": false,
"pHit":   { "Default":0.0, ".*Escorted.*":1.0 },
"pCrash": { "Default":0.0, ".*Escorted.*":1.0 },
"pAlive": { "Default":0.0, ".*Escorted.*":0.0 },
"pAdv": 0.0,
"pBreak": 0.0,
"maxTime": 1800, "minTime": 100
```

- **ELIMINATION（試合終了かつ勝利）の判定対象は `.*Escorted.*` のみ。**
  `BasicAACRuler01.cpp:270` の `aliveCount` は `isToBeConsideredForElimination` を通った
  Asset しか数えず、その集合が空になった瞬間に `eliminatedTime` が立つ。
  **戦闘機を4機全滅させても試合は終わらないし、1点も入らない**（`pHit`/`pCrash` の
  `Default` が 0.0）。
- 前進による加点（`pAdv`）も防衛ライン突破（`pBreak`）も 0。
- したがって**得点が動くのは「敵の護衛対象機を落とす」ときだけ**である。

### 実測データとの整合

- 決着した122戦の終了理由は**全て ELIMINATION**、引き分け78戦は全て TIMEUP。
  BREAK も WITHDRAWAL も一度も発生していない。
- 勝利時の生存機数は自軍4.70／敵3.37（5機中）。最頻値は **5/4**（22戦）＝
  自軍は無傷で、敵は護衛対象機1機だけを失っている。**消耗戦では決着していない。**
- 引き分け78戦のうち69戦で自軍が4機以上生存。平均17.6発撃って命中0.60。
  **どちらも敵の護衛対象機に到達できず、戦闘機同士で撃ち合って弾を浪費している。**

### 戦略への含意（従来の想定からの転換）

これまで「命中率を上げる」「速攻で倒す」を改善方針としていたが、より上位の原則がある。

1. **敵戦闘機との交戦は勝敗に寄与しない。** 落としても加点ゼロ、試合も終わらない。
   価値は「自軍護衛対象機への脅威を減らす」という防御的なものに限られる。
2. **勝ち筋は敵の護衛対象機を落とすことのみ。** しかも今年の護衛対象機は
   `rcs_scale` 6.4〜16.0（探知距離約2倍）・速度低下・**反撃してこない**という、
   極めて狙いやすい標的になっている（セミナー「護衛機の探知性UP・防御力DOWN」）。
3. **命中率が低い真因は「無価値な標的に撃っている」こと。** 引き分け試合で17.6発撃って
   0.6命中という数字は、敵戦闘機への遠距離射撃が大半を占めていると考えられる。
   護衛対象機に絞れば、命中率と勝率が同時に改善する。

セミナーの「アタッカーの機動：敵護衛対象機に対しては、少し迂回しながら接近する」
「反撃してこない護衛対象には接近して撃つ（命中率改善）」という助言は、この構造を
踏まえたものだったと理解できる。

### 実装上の制約: 護衛対象機は航跡から直接は識別できない

`Track3D` が公開するのは **`pos` と `vel` のみ**（`simulator/src/Track.cpp:299-315`）。
機種や陣営内での役割は入っていない（セミナー「相手の機体諸元は位置と速度のみ」と一致）。
基底の `TrackBase` は `truth`(UUID) を持つが、ヘッダに「この情報を取得可能とするかどうかは
シミュレーションモデルの作成者が決めてよい」とあり、依存すべきでない。

→ **幾何的に推定する**しかない。手掛かりは `fight.py` の `initial_states` にある:

```
Fighter : pos [-20000..20000, 95000..105000, -12000..-6000], vel 260..280
Escorted: p1 [100000,120000,-10000] ↔ p2 [-100000,120000,-10000], radius 5000, vel 250
```

護衛対象機は**自陣の戦闘機よりさらに後方（奥）を、2点間で周回**している。したがって
「敵陣方向にもっとも深い位置にある彼機航跡」がほぼ護衛対象機に対応する。
速度が 250 で一定（`maximum_speed` は 0.9〜1.1 倍のみランダム）という手掛かりも使える。

### 次のアクション

この理解に基づき `Agents/RuleBasedV1` を設計・実装する。設計方針は
`docs/rulebased_v1_design.md` に記す。

---

## 2026-09-10: RuleBasedV1 初版は完敗。役割配分は原因ではなかった

`numAttackers` を 0〜4 で掃引（各100戦、計500戦、エラー0件）。詳細は
`experiments/2026-09-10_rulebasedv1-sweep/result.md`。

**結果は完敗**: 500戦で3勝482敗15分。平均スコアは 0.234〜0.276 で、SimpleAgent の
0.2423 とほぼ同じ。BenchMark 同士の 0.4931 には遠く及ばない。

### 掃引が答えたこと

役割配分はこの問題の原因ではない。最良の `numAttackers=4` でも2位との差は 1.1 SE で
有意ではなく、**`numAttackers=0`（全機ディフェンダー、誰も敵護衛対象機を狙わない）でも
0勝94敗**だった。役割の割り振りを変えても結果はほとんど動かない。

掃引は「役割配分が伸びしろか」という問いに「違う」と明確に答えたので、投資としては有効
だった。パラメータを更に振っても意味がないことも同時に分かった。

### 本当の問題: 一方的に殲滅されている

生存機数（自/敵、5機中）の最頻値が **0/5 で 77〜86%** を占める。自軍平均生存は
0.09〜0.27機、敵は4.81〜4.95機。BenchMark 同士では敗者でも3.38機残っていたのに、
RuleBasedV1 は戦闘機4機と護衛対象機の全てを失っている。決着も早い
（平均672〜847秒 対 BenchMark同士1285秒）。

つまり「戦術が拙い」のではなく、**空戦そのものが成立していない**。

`numAttackers` が増えるほど自射撃数が減る（8.9 → 1.2発）ことから、アタッカーは
敵護衛対象機に射程40km以内まで近づく前に撃墜されていると考えられる。

### 教訓

「勝敗条件は敵護衛対象機の撃破のみ」という発見自体は正しいが、**その前提として
自軍が生き残っていなければ何も始まらない**。BenchMark に対して生存できる基礎的な
空戦能力（回避・反撃）を先に確立する必要がある。セミナーで講師が「まずベンチマークに
勝てるものを作る」と言っていたのは、この基礎の部分を含んでいたと理解すべきだった。

### 次のアクション: パラメータ調整ではなく原因の切り分け

自軍が全滅する原因の候補は2つあり、区別しないと次の手が決まらない。

1. **一方的に撃墜されている** — 敵戦闘機を無視して撃たないため反撃を受け続ける、
   あるいは回避機動（180度反転＋降下）が BenchMark の誘導弾に対して無効
2. **自機が墜落している** — `control()` の高度制御を SimpleAgent の「altMin/altMax で
   挟む」方式から「目標高度へ向かう」方式に変更した影響。ここは SimpleAgent で
   実績のある書き方から離れた箇所であり、疑う価値がある

`--make-log 1` で1試合の observation を残して高度の推移を見れば区別できる。
高度が0に向かっていれば墜落、そうでなければ被撃墜。動画化（`--replay 1` → `replay.py`）は
さらに情報量が多く、セミナーでも講師が繰り返し勧めていた手段である。

---

## 2026-09-10: 全滅の原因を特定し、RuleBasedV1 を設計し直した

`--make-log 1` の1試合ログを `kaggle_nb/diagnose_match.py` で解析し、原因を特定した。

### 診断結果: 墜落ではなく、BVRで一方的に撃墜されていた

```
t=225s  4機 → 3機   直前の高度[9.0, 8.82, 8.85, 9.0]   高度を保ったまま
t=228s  3機 → 2機   直前の高度[9.0, 8.46, 8.86]
t=237s  2機 → 1機   直前の高度[8.96, 7.23]
射撃要求を出したステップ数: 15 / 405
敵護衛対象機を推定できていた割合: 25.7%   最接近距離: 30.0 km
```

- **高度9kmを保ったまま12秒間で3機が連続撃墜。** `control()` の高度制御は無実だった
  （疑っていた2候補のうち「自機が墜落している」は否定された）
- **その直前まで被弾警報は0。** t=210 の時点で警報0、その15秒後から全滅が始まる。
  回避行動は一度も発動していない。撃たれたことに気づかないまま落ちている
- **射撃要求は405ステップ中15回(3.7%)。** 撃たれる一方で撃ち返してもいない

### 設計上の誤り3点

1. **射程のしきい値が小さすぎた。** 護衛対象機40km・戦闘機60kmにしていたが、教材が
   「しきい値は大きめにして `isLaunchableAt` の判定に任せる。小さすぎると近づく前に
   撃墜されて一発も撃てない（30kmでは実測で射撃要求が0回だった）」と**明記していた罠**を
   そのまま踏んでいた（tutorial.ipynb §5）。→ 両方 80km に。
2. **役割で「撃たない」を作ってしまった。** 「得点が動くのは護衛対象機の撃破だけ」という
   発見から「敵戦闘機は無視してよい」と結論したのが飛躍だった。撃ち返すこと自体が相手を
   回避行動に追い込む防御になる。撃たない側は一方的に撃たれ続ける。
   → 役割は「何を優先して狙うか」と「どこに位置取るか」だけに留め、
   **どの役割でも撃てるものは撃つ**。
3. **警報を待ってから避けていた。** 実測で警報0のまま全滅しており、警報後の回避では遅い。
   → 撃った直後は進路を大きく振り（クランク、既定50度×6ステップ）、平時も一定周期で
   蛇行する（既定20度×8ステップ周期）。直線飛行を避ける。

あわせて `maxSimulShot` を 2→4 に上げた（教材の RLAgent と同じ）。撃ち返して相手を
回避行動に追い込むには2発では足りないと判断。

### 実装

`Agents/RuleBasedV1` を書き換えた（新しいディレクトリは作らない。初版の実測値は
`experiments/2026-09-10_rulebasedv1-sweep/` に、コードは git 履歴に残っている）。
Policy を「射撃判断」と「進路判断」に分離し、射撃は進路と独立に毎ステップ判断する。
機体ごとの状態（クランク・蛇行の位相）は `agentFullName` で引く。

単体テスト（`tests/test_rulebased_v1_policy.py`）も書き直し、22項目すべて通過。
特に「どの役割でも撃てるものは撃つ」「機体ごとに状態が独立している」を明示的に検証した。

### 中断した実験

この診断と並行して Save & Run All で回っていた `numAttackers` の再掃引は途中で止めた。
初版で既に実施済み（500戦）で、今回も `numAttackers=0` が 0勝91敗 0.243、`=1` が
0勝85敗 0.261 と前回とほぼ同じ数字が出ており、新しい情報が無いため。
同じセッションで回した200戦の評価（1勝177敗22分、平均スコア 0.256）も前回の追認だった。

---

## 2026-09-11: 設計見直しの効果を確認。有意に改善したが、まだ勝てていない

見直した RuleBasedV1 を BenchMark と200戦（エラー0件）。詳細は
`experiments/2026-09-11_rulebasedv1-redesign/result.md`。

**平均スコア 0.2579 → 0.3191（+0.061、4.6 SE）で統計的に有意な改善。**

| | 初版 | 見直し後 |
|---|---|---|
| 引分率 | 13% | **34%** |
| 自軍生存（5機中） | 0.15 | **0.58** |
| 射撃数 | 4.1 | **18.3** |
| 命中数 | 0.06 | **0.66** |
| 命中率 | 0.007 | **0.036**（BenchMark同士 0.033 を上回る） |

自軍が1機以上生き残った試合が 72/200、敵を1機以上落とした試合が 98/200。
3つの修正のうち **射程を40km→80kmに戻したことが最も効いている**と考えられる
（射撃数が4.5倍）。命中率が BenchMark 水準に並んだので、射撃の質は既に悪くない。

### 残る問題: 交換比が約6.7倍悪い

自軍は 4.42機 失い、敵には 0.66機 しか損害を与えられていない。命中率も射撃数も
BenchMark と同水準なのに損害だけが一方的である以上、原因は「撃つ回数や当たりやすさ」
ではなく、**撃たれ方**にある。候補は (1) 相手の射撃状況設定が上手い、
(2) 撃墜以外の要因で失っている機体がある、(3) 被弾回避の機動が有効でない、の3つ。

### 勝利がゼロである理由

勝利には敵の護衛対象機の撃破が必要だが、命中数 0.66 は主に敵戦闘機に対するもの。
診断ログでは護衛対象機を推定できていた時間が 30.0%、最接近距離 28km だった。
戦闘機との交戦で消耗し、護衛対象機まで到達できていない。

### 方法論についての学び

初版では `numAttackers` を 0〜4 で 500戦かけて掃引したが、全水準が 0.234〜0.276 で
ほとんど動かなかった（約3時間）。一方、1試合のログ診断（約3分）から3つの設計上の誤りを
特定し、修正したところ 4.6 SE の改善が得られた。

**負けている原因が分かっていない段階でパラメータを掃引しても情報は得られない。**
掃引は「どこが効くかの見当がついてから、その値を詰める」ための道具であって、
原因を探す道具ではない。原因を探すには1試合を詳しく見る方が桁違いに速い。
セミナーで講師が動画分析を繰り返し勧めていたのは同じ趣旨だったと理解する。

### 次のアクション

1. 新しく入れたパラメータ（`crankDeg` / `weaveDeg` / `fireRangeFighterKm`）の掃引。
   すべて根拠のない既定値なので、0 を含む水準で対照実験にする
2. **動画で確認する。** 交換比が6.7倍悪い理由は数値より映像の方が早く分かる可能性が高い。
   セミナーで繰り返し勧められていたが、まだ一度も実施していない

---

## 2026-09-11: 軌跡図で判明 — 我々は中心線すら越えていない

動画（`replay.py`）の代わりに、observation ログから戦況図を描く
`kaggle_nb/plot_match.py` を作って1試合を可視化した。図は
`experiments/2026-09-11_rulebasedv1-redesign/match_trajectory.png`。

動画ではなく図にした理由は、xvfb 等の準備が要らず、数値として読み取れて、
コーディングエージェントも直接読めるため。機体の識別は Observation の `own[8]`
（編隊内番号）で行う（ログの `data` のキーは生存機だけに毎ステップ振り直されるため、
キーの番号では追跡できない）。

### 判明したこと

| 機体 | 生存 | 最終位置 | 射撃 | 警報 |
|---|---|---|---|---|
| 1号機 | 0〜237s | **x=-42km** | 18回 | 2回 |
| 2号機 | 0〜351s | **x=-61km** | 26回 | 28回 |
| 3号機 | 0〜249s | **x=-44km** | 19回 | 5回 |
| 4号機 | 0〜501s | **x=-63km** | 43回 | 29回 |

**4機とも x=-100km 付近から出発し、x=-42〜-63km までしか進まずに全滅している。
中心線(x=0)すら越えていない。** 前進した距離は約40km。制限時間は1800秒あるのに、
最後の機体が落ちるのは501秒。

### 「敵護衛対象機の推定」は機能していなかった

軌跡図で ▲（推定した敵護衛対象機）が x=0〜+30km 付近に分布している。
**敵の護衛対象機は陣営座標系で x≈+120km を周回している**はず
（`fight.py` の `initial_states` より、自軍護衛対象機の x≈-120km と対称）。
つまり ▲ は全て敵戦闘機であり、**本物の護衛対象機は一度も探知していない。**

原因は明白で、今年のレーダは実効距離が約60kmに半減している。x=-45km から
x=+120km の護衛対象機までは165kmあり、**原理的に見えない**。

→ **「護衛対象機が見えたら狙う」という設計は成立しない。** 見える位置まで
前進しない限り、探知範囲に入らない。

### 前進できない理由: 警報時に真後ろへ逃げている

`desiredAz = threat[1] + 180.0` は誘導弾に背を向けて真後ろへ逃げる機動である。
2号機・4号機は警報を28〜29回受けており、その都度後退している。**前進を完全に
捨てているため、交戦が始まると前線が自陣側で膠着する。**

高度も問題で、回避時に `evadeAltIndex=0`(3000m)へ降下したあと長時間3kmに張り付いている
（図の右上、2号機と4号機の250s以降）。低高度は自分の誘導弾の射程も落とす。

### 次の設計変更

1. **敵護衛対象機の推定位置を事前知識として持つ。** 初期配置は `fight.py` に明記されて
   おり、陣営座標系で x≈+120km、y は ±100km を周回することが分かっている。
   見えていなくてもそこへ向かって前進し、探知範囲に入ってから実際の航跡で確認する。
2. **回避を「真後ろへ逃げる」から「横へ抜ける」に変える。** 180度反転は前進を捨てる。
   誘導弾の方位に対して概ね直角方向へ抜ければ、後退せずに回避できる。
3. **回避後に高度を戻す。** 3kmに張り付かない。

### 方法論

軌跡図は動画より速く、かつ定量的だった。作成に要したのは数分で、
`plot_match.py` は今後どの版でも使い回せる。セミナーで講師が「動画を見て仮説を立てる」
と勧めていた趣旨は達成できている。

---

## 2026-09-11: 第3版 — 目的地へ前進する設計に変更

軌跡図の発見（中心線すら越えていない）を受けて3点を実装した。

### 1. 敵護衛対象機の位置を事前知識として使う

対戦ログの実測と `fight.py` の `initial_states` を突き合わせ、陣営座標系での配置を確定した。

```
placeholder の第2成分 95..105km → 陣営座標系 x ≈ -100km (自軍戦闘機の開始位置)
placeholder の第1成分 -20..20km → 陣営座標系 y

  自軍戦闘機    x≈-100km        敵戦闘機     x≈+100km
  自軍護衛対象機 x≈-120km        敵護衛対象機  x≈+120km (y は -100..+100km を周回)
```

レーダの実効距離は今年約60kmに半減しており、自陣側から x=+120km は**原理的に見えない**。
第2版までの「見えたら狙う」設計では永遠に狙えなかった。
→ **見えていなくても x≈+100km（`pushToXKm`）へ向かって前進する。**

あわせて `agent.py` の `_estimateEscorted` に「深さ 60km 以上（`escortedMinXKm`）」を
必須条件として追加した。それまでは「今見えている中でいちばん奥の航跡」を選んでいたため、
目の前の敵戦闘機を護衛対象機と誤認していた（軌跡図で ▲ が x=0〜+30km に分布していた）。
条件を満たす航跡が無ければ「見えていない」と返す。

### 2. 回避を「真後ろへ逃げる」から「横へ抜ける」に変更

`desiredAz = threat + 180` は前進を完全に捨てる。誘導弾の方位に対して
±`evadeOffsetDeg`（既定90度）の2候補を作り、**より前進できる方（x成分が大きい方）**を選ぶ。

### 3. 回避高度を 3000m → 6000m

降下は旋回速度を稼ぐためだが、下げすぎると自分の誘導弾の射程も落ちる。
実測で3kmに長時間張り付いていたため一段上げた（`evadeAltIndex` 0→1）。

### テスト

単体テストを更新し、前進・回避・射撃・場外対策・状態の独立性で26項目すべて通過。

テスト作成時に3件失敗したが、いずれも**期待値の書き方の問題**でコードは意図どおりだった。
turnTable は30度刻みなので狙った角度ちょうどには行かず（-45度は-60度に量子化される）、
また射撃直後はクランクが乗る。→ 厳密な方位で比較するのをやめ、
「脅威に対して概ね直角（60〜120度）」「前進成分がある（cos>0）」という**意図が
満たされているか**で判定するように書き換えた。量子化幅を変えても壊れないテストになった。

---

## 2026-09-11: BenchMark のソースを読んで判明 — 誘導弾の射程包絡線を全く使っていなかった

第3版の軌跡図（`~/Downloads/match.png`）で、4機が **y=-6〜+5km の幅に密集したまま
一直線に前進し、x=-34km で12秒間に全滅**する様子が確認できた。
到達した最前線は x=-34km で、敵護衛対象機の周回域 x≈+120km には遠く及ばない。
最寄りの敵との距離は 90km→35km へ単調に縮まっており、**正面から等速で近づいている**。

3回設計を反復しても勝てないため、方針を変えて **BenchMark の実装
（`BasicAACRuleBasedAgent01.cpp`、1476行）を読んだ。** セミナーのスライド7でも
「初期行動判断モデルを参考に、ブラッシュアップを図る」と勧められていたが、
これまで一度も読んでいなかった。

### 決定的な差: 射程包絡線（Rmax）による判断

```cpp
ti.myRHead  = calcRHead(pos, vel, tpos, tvel);   // 自分が相手を撃てる射程(正面)
ti.myRTail  = calcRTail(pos, vel, tpos, tvel);   // 同(背面)
ti.hisRHead = calcRHead(tpos, tvel, pos, vel);   // 相手が自分を撃てる射程(正面)
ti.hisRTail = calcRTail(tpos, tvel, pos, vel);

// 射撃判定 (chkConditionForShoot):
r = (tgt.distance - tgt.myRTail) / (tgt.myRHead - tgt.myRTail);
ret1 = r <= kShoot;                    // kShoot = 0.25

// 離脱判定 (chkConditionForBreak):
(t.distance - t.hisRTail) <= (t.hisRHead - t.hisRTail) * kBreak
```

BenchMark は毎ステップ、**自分と相手の双方について誘導弾の射程包絡線を計算**し、

1. **RTail を0、RHead を1に正規化した距離が 0.25 以下になってから撃つ。**
   最大射程では撃たない
2. **相手の包絡線に入ったら離脱する**（`kBreak`）

一方 RuleBasedV1 は「水平距離が80km以下なら撃つ」という平坦なしきい値しか持たず、
**相手の射程を一切考慮していない**。つまり、

- ほぼ常に最大射程で撃っている（当たりにくい）
- 相手の射程に真っ直ぐ入っていく（撃たれる）

交換比が約6.7倍悪い（自軍4.42機を失い敵には0.66機の損害）ことの説明がつく。

### この計算は Python から使える

`BasicAgentUtility.util` に pybind11 で公開されている
（`BasicAgentUtility/include/util/MissileRangeUtility.h`）。

```python
from BasicAgentUtility.util import calcRNorm, calcRNormE

calcRNorm (parent, myMotion, track, shooter_head_on)  # 自分→相手の正規化射程
calcRNormE(parent, myMotion, track, shooter_head_on)  # 相手→自分の正規化射程
```

公式の Python サンプル `R8ContestPyAgentSample01.py` も
`use_Rmax_fire` フラグ経由でこれを使っており（1852行 `if r<=shotThreshold:`）、
`shotThreshold` を action の一次元として学習対象にもしている。

### 次の設計（第4版）

1. **射撃判断を距離から正規化射程に置き換える。** `calcRNorm <= shotThreshold`
   （BenchMark と同じ 0.25 付近から始め、掃引で詰める）
2. **`calcRNormE` を Observation に入れ、相手の包絡線に入ったら離脱する。**
   これが「撃たれ方が一方的」への直接の対策になる。被弾警報（MWS）が出るのは
   全ステップの3%程度しかなく、警報を待つ設計では間に合わない
3. **編隊を横に散開させる。** 現状は4機が幅10km以内に密集しており、同じ脅威に
   同時にさらされている。機体番号ごとに y 方向のオフセットを与える

### 方法論の反省

自分たちで一から戦術を発明する前に、**リポジトリに入っている強い参照実装を読むべきだった。**
3回の設計反復（合計で数時間の対戦検証を含む）で得た改善より、BenchMark のソースを
30分読んで得た情報の方が大きい。セミナーで「初期行動判断モデルを参考に」と
勧められていたのを、実行に移していなかった。

---

## 2026-09-11: 第4版の初回実装で射撃0回。射撃と離脱を結合させたのが原因

第4版（射程包絡線で判断）を1試合流したところ、**射撃要求が 0/336 ステップ**になった。

### 良くなった点

- **散開は効いている。** 軌跡図で4機が y=-22km〜+11km に展開した（第3版までは幅10km以内）
- 到達最前線 x=-31km（第3版 -34km）は横ばい

### 原因: `underThreat` で射撃を抑制していた

```python
underThreat = threat[0] > 0.5 or minRNormE <= breakThreshold
if not underThreat:      # ← これが誤り
    ... 射撃対象を選ぶ
```

相手の包絡線に入ると `underThreat` が真になり続けるため、**t≈190 で離脱モードに入って
そのまま一度も撃たずに試合が終わった**（高度が9km→6kmへ落ちたまま戻らないことで確認）。

**BenchMark は `chkConditionForShoot` と `chkConditionForBreak` を独立に評価している。**
相手の包絡線にいるときこそ撃ち返すべきで、抑制してよいのは誘導弾が実際に飛来している
とき（MWS）だけだった。射撃条件を `threat[0] < 0.5` のみに戻した。

### 教訓

参照実装から「何を計算しているか」（射程包絡線）は正しく取り込めたが、
**「それをどう使うか」の構造（射撃と離脱が独立）を取り違えた。**
値だけでなく制御構造も確認すべきだった。

### あわせて追加した計測

`shotThreshold` / `breakThreshold` の値が妥当かを判断する材料が無かったため、
`plot_match.py` に正規化射程の分布（最小・25%点・中央値）を出力するようにした。
次の実行で実際の値が分かれば、しきい値を実測に基づいて決められる。

---

## 2026-09-11: 射程包絡線の実測値が出た — 我々は「撃ちやすい標的」になっていた

射撃と離脱を分離した第4版を1試合流し、正規化射程の分布を初めて実測した。

```
自分→彼機 rNorm : 最小-0.01  25%点+0.30  中央+0.36   (shotThreshold=0.25 以下なら撃つ)
彼機→自分 rNormE: 最小-0.12  25%点+0.03  中央+0.11   (breakThreshold=0.15 以下なら離脱)
```

**相手は半分以上の時間で我々を撃てる状態にあるのに（rNormE 中央値0.11）、
我々が相手を撃てる状態はほとんど無い（rNorm 中央値0.36）。**
交換比が約6.7倍悪いことの直接的な説明である。

### 重要: これは装備の差ではなく幾何の差

`calcRNormE` の実装（`MissileRangeUtility.cpp:66-71`）を読むと、相手の射程を計算するのにも
**我々の機体の `getRmax` を使っている**（`f=dynamic_pointer_cast<FighterAccessor>(parent)`）。
つまり両者は同じ射程モデルで評価されており、非対称は純粋に位置・速度の幾何から生じている。

`getRmax(rs, vs, rt, vt, ...)` は射手と目標の位置・速度を取る。
**我々は最大速度で相手に真っ直ぐ向かっており、これは「相手にとって最も撃ちやすい標的」
（正面から接近してくる目標＝射程が最大になる）の状態である。**

### 実測に基づく較正

| パラメータ | 変更前 | 変更後 | 根拠 |
|---|---|---|---|
| `shotThreshold` | 0.25 | **0.30** | rNorm の25%点が0.30。0.25では射撃13回しか出なかった |
| `breakThreshold` | 0.15 | **0.05** | rNormE の中央値が0.11。0.15では半分以上の時間が離脱状態になり、高度6kmに張り付いたまま前進できていなかった |
| `cruiseAltIndex` | 2 (9km) | **3 (12km)** | 射程は高度に依存する。高度を上げれば自分の射程が伸びる |
| `evadeAltIndex` | 1 (6km) | **2 (9km)** | 回避で6kmに降りたまま戻らず、不利な状態が続いていた |
| `spreadKm` | 30 | **50** | 実測で最も遠くまで進み最も長く生き残ったのは、最も外側(y=-45km)へ展開した1号機だった |

### 1号機の挙動が示唆すること

散開で最も外側へ回った1号機だけが **x=-1km（ほぼ中心線）まで到達し、360秒生存、
射撃13回**と、これまでで最良の成績を出した。他の3機は x=-28〜-46km で終わっている。
**正面から押すのではなく、大きく迂回して側面から入る方が有利**である可能性が高い。

### 次のアクション

上記の較正で1試合流し、rNorm/rNormE の分布と到達最前線が改善するかを見る。
改善が確認できたら、`shotThreshold` と `breakThreshold` を掃引して詰める。
**分布が分かった今なら掃引に意味がある**（水準を実測レンジの中に置ける）。

---

## 2026-09-11: 高度を上げても「撃たれやすさ」は変わらなかった

較正後（巡航12km・`shotThreshold`0.30・`breakThreshold`0.05・散開50km）で1試合。

| | 較正前 | 較正後 |
|---|---|---|
| 巡航高度 | 9km | **12km**（1機は17kmまで上昇） |
| 射撃要求 | 13回 | **35回** |
| 自分→彼機 rNorm 中央 | +0.36 | **+0.32** |
| **彼機→自分 rNormE 中央** | +0.11 | **+0.11（変化なし）** |
| 到達最前線 | -1km | -32km |

**高度を上げると自分の射程は少し伸びた（rNorm 0.36→0.32）が、撃たれやすさ（rNormE）は
1ミリも動かなかった。** 高度は双方の射程に効くため、自分が高く飛ぶと相手の射程も伸びて
相殺されると考えられる。

### 残る仮説: 高い接近速度が「撃たれやすさ」の主因

`getRmax(rs, vs, rt, vt, ...)` は射手と目標の**速度**を取る。我々は前進中つねに
`speedIndex = numSpeed - 1`（340m/s、最大）で相手に向かっており、
**正面から高速で接近する目標は射手にとって最も射程が伸びる**。
rNormE の中央値が0.11で張り付いているのは、この幾何が試合を通じて変わらないためではないか。

BenchMark には `nominalThrottle` や `minimumV` といったパラメータがあり、
常時最大速度では飛んでいない。

### 方法論: 1試合での判断はここまで

第2版の200戦評価（平均スコア0.319）以降、第3版・第4版・較正と4回設計を変えたが、
**評価はすべて1試合で行っている。** 1試合の分散は非常に大きく
（同じ第3版で「引き分け・敵2機撃墜」と「0/5で完敗」の両方が出ている）、
到達最前線も -1km と -32km で30km振れている。

**ここから先は1試合では判断できない。** 設計変更の効果を測るには200戦の評価が要る。
次は Save & Run All で 200戦を回し、第2版の0.319と比較する。

---

## 2026-09-11: 第4版は第2版から 8.3 SE の後退。引き分けを失ったのが原因

`cruiseSpeedIndex` を 2(340m/s) と 1(280m/s) で各100戦、計200戦。詳細は
`experiments/2026-09-11_v4-speed-sweep/result.md`。

| 版 | 平均スコア | 引分率 | 自軍生存 |
|---|---|---|---|
| **第2版(200戦)** | **0.3191** | **34%** | **0.58** |
| 第4版 speed=2(100戦) | 0.2424 | 8% | 0.15 |
| 第4版 speed=1(100戦) | 0.2431 | 9% | 0.19 |

**第3版・第4版・較正の4回の設計変更は、合計で 0.319 → 0.242（8.3 SE の悪化）だった。**

### 機序: 引き分けが負けに変わった

スコアは 勝ち0.72 / 引き分け0.5 / 負け0.21。第2版は34%の引き分けでスコアを稼いでいた
（寄与 0.17）。第4版では引分率が8%に落ち、その分が負けに変わった。
**勝てるようにはならず、引き分けだけを失った。**

第2版の「被弾警報が出たら真後ろへ逃げる」という挙動を、軌跡図で
「前進を捨てている」と判断して横抜け（`evadeOffsetDeg=90`）に変えたのが、
最大の後退要因である可能性が高い。逃げることで生き延びて時間切れに持ち込んでいた。

### 接近速度の仮説: 効果なし

平均スコアの差は 0.0007（0.1 SE）。速度を落としても「撃たれやすさ」は改善しなかった。
ただし**命中率は 0.036 → 0.068 とほぼ倍**になった。命中率はスコアに0.3の重みで効くが、
勝者にしか適用されないため、勝てない限り意味がない。

### 学び: スコア構造を戦術設計に反映していなかった

「前進しないと勝てない」は正しいが、「前進すれば良くなる」ではなかった。
**BenchMark に勝てない間は、引き分けを最大化するのが最善手**である
（引き分け0.5 対 負け0.21）。勝ちに行く設計は勝てる見込みが立ってから導入すべきだった。

軌跡図という強力な道具を得たことで「前進できていない」という欠陥がよく見えたが、
**その欠陥を直すことがスコアの改善につながるかを検証せずに4回も設計を重ねた。**
1試合ずつの観察で方向を決め、200戦の評価を挟まなかったのが原因。

### 現状の最良は第2版の 0.3191（BenchMark 同士は 0.4931）

---

## 2026-09-11: `breakThreshold` の掃引が全滅。ディレクトリ名の小数点が原因

`breakThreshold` を 0.0 / 0.05 / 0.2 で掃引したところ、**300戦すべてがエラー**になった
（2.1時間を浪費）。

```
ModuleNotFoundError: No module named '_sweep.RuleBasedV1_breakThreshold_0'
```

**原因**: `run_sweep.py` が作る複製のディレクトリ名に小数点が入り、
`validate.py` がパス区切りを `.` に置き換えてモジュールとして import する際に、
Python が小数点をパッケージ区切りと解釈した。

```
_sweep/RuleBasedV1_breakThreshold_0.05
  → モジュール名 _sweep.RuleBasedV1_breakThreshold_0.05
  → "No module named '_sweep.RuleBasedV1_breakThreshold_0'"
```

これまでの掃引（`numAttackers` 0〜4、`cruiseSpeedIndex` 2/1、`evadeOffsetDeg` 90/180）は
すべて整数だったため踏まずに済んでいた。

### 修正

1. **ディレクトリ名をサニタイズする**（`.` → `p`、`-` → `m`）。
   生成後に `isidentifier()` で検証し、不正なら即座に終了する
2. **事前チェックを追加。** 本番の掃引に入る前に1戦だけ流し、複製が読み込めるかを
   確かめる。失敗したら掃引を中止する。**この2分のチェックがあれば2.1時間を失わずに済んだ**
3. **1水準が全滅したら即座に中止する。** 残りの水準も同じ結果になるため
4. **全滅した水準を比較から除外する。** 従来は nan が伝播して
   「最良: breakThreshold=0.0（平均スコア nan）／差は十分。この水準を採用してよい」という
   **誤った結論を出していた**。これが最も危険で、気づかなければ nan を根拠に設定を変えていた

### 教訓

長時間ジョブには「即死する不具合を最初の数分で捕まえる関門」が要る。
`run_matches.py` には無人実行のための例外握りつぶしを入れていたが、
**握りつぶした結果として「全滅」が「差は十分」という結論に化けた。**
エラーを飲み込む設計には、飲み込んだことを結論に反映させる仕組みが必須である。

---

## 2026-09-12: `breakThreshold` の掃引 — 現状維持。ただし包絡線離脱の有効性は確認できた

修正した `run_sweep.py` で再実行（事前チェックは2分で通過）。3水準×100戦、エラー0件。

| breakThreshold | 平均スコア | ±SE | 勝 | 敗 | 分 | 引分率 | 命中率 |
|---|---|---|---|---|---|---|---|
| 0.0（被弾警報のみ＝第2版の引き金） | 0.3294 | 0.0143 | 3 | 67 | 30 | 30% | 0.035 |
| **0.05（現状・維持）** | **0.3640** | 0.0142 | 2 | 53 | **45** | **45%** | 0.045 |
| 0.2 | 0.3541 | 0.0157 | **7** | 60 | 33 | 33% | **0.090** |

### 結論1: 現状の 0.05 を維持する

最良は 0.05 だが 0.2 との差は 0.5 SE で区別できない。変更する根拠が無い。

### 結論2: 包絡線による早期離脱は効いている

**`0.0`（被弾警報が出たときだけ離脱＝第2版と同じ引き金）は 0.3294 で、
0.05 より 0.035 低い（約1.7 SE）。** 被弾警報を待たずに `calcRNormE` で離脱する仕組みは
実際に機能している。第4版で導入した包絡線まわりの機構を残す根拠が得られた。

### 結論3: 測定は再現する

同じ設定（`breakThreshold=0.05`）で、前回の掃引が **0.3662**、今回が **0.3640**。
差 0.002 は SE(0.014) の範囲内で、**100戦の測定は再現する**ことが確認できた。
これまで「1試合ずつ見て判断していた」ことの危うさが、逆によく分かる。

### 副次的な観察: 0.2 は勝ち数と命中率が高い

`0.2` は勝ち7（0.05は2）、命中率 0.090（0.05は0.045）と、攻撃面では明確に優れている。
にもかかわらず平均スコアが伸びないのは、引き分けが45%→33%に減ったため。
**勝ち5つの上積み（+0.22×5=1.1）より、引き分け12の喪失（-0.29×12=-3.5）が大きい。**
スコア構造が「勝ちに行く」ことを罰する形になっていることが、ここでも確認できた。

### 現在地

| | 平均スコア |
|---|---|
| RuleBasedV1（現状） | **0.364** |
| BenchMark 同士 | 0.493 |

勝2% / 引分45% / 負53%。**負けが53%と最大の伸びしろ**であり、負けは自軍護衛対象機の
撃破を意味する。次は `numAttackers`（防御に回す機数）の掃引が筋が良い。
第1版でも掃引したが、当時は空戦自体が成立していなかったため結論は無効。

---

## 2026-09-12: `numAttackers` の再掃引 — やはり効かない。役割配分は2回とも否定された

4水準×100戦、計400戦、エラー0件。

| numAttackers | 平均スコア | ±SE | 勝 | 敗 | 分 | 引分率 | 命中率 |
|---|---|---|---|---|---|---|---|
| 0（全機ディフェンダー） | 0.3501 | 0.0134 | 0 | 56 | 44 | 44% | **0.095** |
| 1 | 0.3326 | 0.0131 | 1 | 65 | 34 | 34% | 0.079 |
| 2 | 0.3545 | 0.0142 | 2 | 57 | 41 | 41% | 0.063 |
| 3（現状・維持） | 0.3521 | 0.0148 | 3 | 57 | 40 | 40% | 0.052 |

**全水準が 0.333〜0.355 に収まり、最大差は 1.1 SE。役割配分は効かない。**
第1版でも同じ結論だったが、当時は「空戦が成立していないから差が出ない」と解釈していた。
空戦が成立するようになった今も差が出ないので、**役割配分は本当にレバーではない**。

`numAttackers` は現状の 3 のまま据え置く（2 との差は 0.1 SE で区別できない）。

### 攻撃と防御のきれいな単調性

`numAttackers` が増えるほど **勝ち数は単調増加**（0→1→2→3勝）し、
**命中率は単調減少**（0.095→0.079→0.063→0.052）する。
守りに寄せるほど近距離で撃てて命中率が上がり、攻めに寄せるほど勝ち筋が増える。
しかし平均スコアはどちらにも動かない。**きれいに相殺している。**

### 測定の再現性(3回目)

同一設定（`numAttackers=3`）の3回の測定: **0.3662 / 0.3640 / 0.3521**。
ばらつき 0.014 は SE(0.014) と整合する。

### これまでの掃引の総括

| 掃引したパラメータ | 効果 |
|---|---|
| `evadeOffsetDeg`（回避方向） | **0.111（6.2 SE）** ← 唯一の大きなレバー |
| `breakThreshold` | 0.035（1.7 SE、0.0 との比較のみ） |
| `numAttackers`（2回） | 効果なし |
| `cruiseSpeedIndex` | 効果なし（0.1 SE） |

**スコアを動かしたのは「退くか、出るか」という1点だけで、
細かいパラメータはいずれも動かなかった。** ルールベースのパラメータ調整は
0.35 付近で頭打ちになっている（BenchMark 同士は 0.493）。

---

## 2026-09-12: `weaveDeg` の掃引 — 効果なし。パラメータ調整はここで打ち止め

3水準×100戦、計300戦、エラー0件。

| weaveDeg | 平均スコア | ±SE | 勝 | 敗 | 分 | 引分率 | 命中率 |
|---|---|---|---|---|---|---|---|
| 0（蛇行しない） | 0.3649 | 0.0151 | 4 | 54 | 42 | 42% | 0.041 |
| 20（従来） | 0.3451 | 0.0141 | 2 | 59 | 39 | 39% | 0.050 |
| 40 | 0.3695 | 0.0144 | 3 | 53 | 44 | 44% | 0.054 |

全水準が 0.345〜0.370 に収まり最大差は 1.2 SE。しかも 0 と 40 が 20 より上という
非単調な並びで、**明らかにノイズ**。蛇行には効果がない。

→ `weaveDeg=0`（無効）に設定した。前進速度を削るだけなので、効果が無いなら切る。
コード自体は残してあるので、他の戦術と組み合わせる際に再検証できる。

### 掃引の総括: 6つ振って、効いたのは1つだけ

| パラメータ | 効果 | 判定 |
|---|---|---|
| **`evadeOffsetDeg`（退くか出るか）** | **+0.111（6.2 SE）** | **決定的** |
| `breakThreshold`（離脱の早さ） | +0.035（1.7 SE） | 効いている |
| `numAttackers`（役割配分・2回） | < 1.1 SE | 効果なし |
| `cruiseSpeedIndex`（前進速度） | 0.1 SE | 効果なし |
| `weaveDeg`（蛇行） | 1.2 SE | 効果なし |

**ルールベースのパラメータ調整は 0.35〜0.37 で頭打ちになった。**
どの軸を振ってもスコアが動かない以上、**残っているのは戦術そのものの不足**である。

同一設定の測定は4回とも 0.345〜0.370 の範囲に収まっており、測定系は信頼できる。
つまり「差が出ない」は測定の問題ではなく、本当に差が無い。

### 次の方針: 戦術の引き出しを外部から仕入れる

`docs/strategy_current.md` に現在の戦術を日本語で整理し、
`docs/deepresearch_brief.md` に BVR 空戦の戦術体系を調べるための依頼文を用意した。

自己評価した弱点は5つ。
1. 4機が独立に判断しており**連携がゼロ**（囮・射撃の分担・挟撃が一切ない）
2. 交戦を自分から仕掛ける手段がない（前進→射程に入る→離脱の繰り返し）
3. 敵護衛対象機に**一度も到達したことがない**（最遠で中心線付近）
4. 勝率2%の勝ちが戦術の結果か偶然か区別できていない
5. 制限時間1800秒に対し平均決着1200秒で、**時間を使い切っていない**

このうち 1 が最も大きいと考えている。パラメータでは表現できず、
Policy の構造を変える必要がある。

---

## 2026-09-12: deepresearch の結果を取り込み — 高度上限を自分で塞いでいたことが判明

BVR空戦の戦術体系を deepresearch で調査し、結果を `docs/deepresearch_bvr_tactics.md` に保存した。
10個の検証可能な仮説（H-1〜H-10）が優先度付きで得られた。

### 調査が「要確認」とした点をシミュレータのソースで確定させた

| 論点 | 確定した内容 |
|---|---|
| 戦域の高度上限 | **`hLim` = 20,000m**。ただし `BasicAACRuler01.cpp` でペナルティ計算に**一切使われておらず**、observables で公開されるだけ |
| 我々が指令できる高度 | **`altTable` の最大が 12,000m**、`altMax` が 15,000m |
| 護衛対象機の操作 | **不可**。`R8ContestRedEscortedAgent:Internal` として内部エージェントが制御している（対戦ログで確認）。→ 仮説 F-1（護衛機を隅へ退避させる）は**実行不可能**と確定 |
| 命中率の算出式 | 既知（`fight.py:452`。勝者のみ、`1 - 無駄弾/射撃数`） |

### 最優先仮説 H-1 の前提が、実装上の制約で塞がれていた

調査の最優先仮説は **H-1「高高度・高速射撃」**で、根拠として第4回オープン部門総合1位
Spakona_Inc の強化学習エージェントが「攻撃時に高度を獲得してから射撃する」挙動を
**自発的に発見**したこと、防衛装備庁の公式解説動画が「高度では空気抵抗が少なく、
位置エネルギーを運動エネルギーに変えられるため、より高速に遠くまで飛ばせる」と
説明していることが挙げられている。

**我々の `altTable` は 12,000m で頭打ちだった。戦域の上限は 20,000m。8km分を自分で
捨てていた。** これまでの「高度を9km→12kmに上げても撃たれやすさが変わらなかった」
という実測も、12kmが上限だったため効果が飽和していなかっただけの可能性がある。

→ `altTable` を `[3, 6, 9, 12, 15, 18]` km に拡張し、`altMax` を 19,000m へ
（`hLim` 20,000 に対し1kmの余裕）。

### 調査から得た、これまでの設計の誤りの指摘

1. **幾何的劣位（自分→相手0.32 対 相手→自分0.11）の原因は「先制・離脱の非対称」**。
   相手は先に撃ってコールド化（背を向ける）するため、相手の航跡は RTail 側で評価され、
   我々はホット（正面接近）のまま相手の RHead 側（大射程）に入り続けている
2. **現行ディフェンダーが機能しない理由**: 位置が後方すぎ（x=-60km）・静止・単機・
   迎撃開始が遅い。防御は「距離」ではなく「敵が護衛機に届く前に落とせる時間的余裕」で
   設計すべき（バリアCAP の定石）
3. **自機の損失にコストが無いことを利用していない**。スコア上、機体は片道運用してよい。
   一方で誘導弾は温存すべき（命中率0.3）。この非対称を戦術に埋め込む余地がある
4. **敵戦闘機の撃墜は0点なので深追いすべきでない**。公式解説動画の逐語として
   「青チームは残ったもう1機を追撃せず、突破を優先した」が勝因として紹介されている

### 次のアクション

H-1（高度）から検証する。理由は (a) 調査の最優先、(b) 実装が config の1行、
(c) 我々が自分で塞いでいた制約の解除であり、これまでの高度に関する実測が
飽和していなかった可能性があるため。

---

## 2026-09-13: 巡航高度18kmで勝率2%→36%。これまでで最大の改善

deepresearch の最優先仮説 H-1 の検証。3水準×100戦、エラー0件。
詳細は `experiments/2026-09-13_altitude-sweep/result.md`。

| 巡航高度 | 平均スコア | 勝 | 敗 | 分 | 勝率 |
|---|---|---|---|---|---|
| 12km（従来の上限） | 0.3461 | 2 | 58 | 40 | 2% |
| 15km | 0.4024 | 21 | 57 | 22 | 21% |
| **18km（採用）** | **0.4807** | **36** | 41 | 23 | **36%** |

**平均スコア +0.135（約5.4 SE）、勝率 2% → 36%。BenchMark 同士の 0.4931 にほぼ並んだ。**

### 教訓1: 「効かない」と結論した系統が、実は上限に張り付いていただけだった

第4版の較正で「高度を 9km → 12km に上げたが rNormE は変わらなかった」と測定し、
高度は効かないと判断していた。実際には **`altTable` の最大が 12km で、そこが上限だった**
（戦域の上限 `hLim` は 20km で、Ruler のペナルティ計算には使われていない）。

**パラメータを振って差が出ないとき、それが「効かない」のか「振れる範囲が狭すぎる」のかを
区別していなかった。** これまで「効かない」と結論した他の系統
（`numAttackers`・`cruiseSpeedIndex`・`weaveDeg`）も、同じ疑いで見直す価値がある。

### 教訓2: 外部知識は自力の反復より効率が良かった

自力では4回の設計反復と6回の掃引（十数時間の対戦検証）で 0.256 → 0.366 だった。
deepresearch の結果を取り込んだ最初の1回の掃引で 0.366 → 0.481。
**調査は前回大会の優勝チームの解説と公式動画を引いており、
「実際にこの環境で勝った方法」という一次情報に近かった**のが効いた。

### まだ飽和していない

増分は 12→15km で +0.056、15→18km で **+0.078** と**加速している**。
`altTable` を `[3,6,9,12,15,18,20]` km、`altMax` を 20,000m（`hLim` と同値）へ拡張した。
次は 15 / 18 / 20km で頂点を探す。

### 段階が変わった

引き分けが 40% → 23% に減り、その分が勝ちに変わった（負けも 58 → 41）。
これまでの「勝てないので引き分けを最大化する」段階を脱しつつある。
勝ち0.72 を取りに行く設計が成立し始めたので、
一度「効かない」とした施策（回避方向・役割配分）も再評価の対象になる。

---

## 2026-09-13: 離脱時も降下しないことで 0.528 — BenchMark を上回った

2つの掃引を実施（各3水準×100戦、計600戦、エラー0件）。

### 掃引1: `evadeAltIndex`（離脱時の高度）→ 降下しないのが最良

| 高度 | 平均スコア | 勝 | 敗 | 分 |
|---|---|---|---|---|
| 9km（従来） | 0.4825 | 41 | 45 | 14 |
| 15km | 0.4507 | 34 | 52 | 14 |
| **18km（降下しない・採用）** | **0.5281** | 43 | **29** | 28 |

**平均スコア 0.5281 で、BenchMark 同士の 0.4931 を上回った。**
差は 1.5 SE で決定的とは言えないが、負けが 45→29 と大きく減り引き分けが 14→28 に
増えており、機序としても整合する。

「回避時は降下して旋回速度を稼ぐ」はセミナーで講師が勧めていた手だが、
**高度が誘導弾の射程に与える影響の方が大きかった**。
一般に正しい助言でも、この環境のスコア構造では逆になることがある。

### 掃引2: `cruiseAltIndex` → 18km で頭打ち

15km 0.4107 / 18km 0.4777 / 20km 0.4582。18と20の差は 0.6 SE。
診断ログで**機体の実際の到達高度が 17.1km で頭打ち**になっていることを確認済みで、
18km を指令した時点で機体の上限に達している。**高度の系統はここで打ち止め。**

なお掃引2の `cruiseAltIndex=5` は 0.4777 で、前回の 0.4807 とほぼ一致。測定は再現する。

### 高度を上げたことで何が変わったか

| | 12km | 18km |
|---|---|---|
| 到達した最前線 | x=-32km | **x=+112km** |
| 敵護衛対象機まで最短 | 150〜170km | **10.8km** |
| 護衛対象機を探知できていた割合 | 0.6〜6.3% | **57.1%** |
| 彼機→自分 rNormE 中央値 | +0.11 | **+0.51** |

**数日追いかけていた「相手の射程内に居続ける」問題が、高度を上げただけで解消した。**

### 現在地

| | 平均スコア |
|---|---|
| SimpleAgent | 0.2423 |
| RuleBasedV1 第2版 | 0.3191 |
| RuleBasedV1（高度前） | 0.3521 |
| **RuleBasedV1（現在）** | **0.5281** |
| BenchMark 同士 | 0.4931 |

### 次: 「効かない」と結論した施策の再評価

局面が根本的に変わった（勝率2% → 43%）。以下はいずれも「勝てない前提」で測った結論なので、
再評価の対象になる。

- **`evadeOffsetDeg`**: 180（退く）を採用したのは勝率2%のときだった。勝てるようになった今、
  90（横へ抜けて前進を維持）が有利に転じる可能性がある
- `numAttackers`・`breakThreshold`・`shotThreshold`・`cruiseSpeedIndex`

---

## 2026-09-13: 訂正 — 0.528 は測定のばらつきの上振れだった。実力は約 0.496

`evadeOffsetDeg` と `breakThreshold` を再評価したところ、**同一設定（現行）が
3つの掃引の中で3回測定されていた**ことに気づいた。

| 測定 | 平均スコア |
|---|---|
| `evadeAltIndex` 掃引の水準5 | 0.5281 |
| `evadeOffsetDeg` 掃引の水準180 | 0.4683 |
| `breakThreshold` 掃引の水準0.05 | 0.4921 |
| **平均** | **0.4962**（標準偏差 0.0301） |

**先日「0.5281 で BenchMark 同士の 0.4931 を上回った」と報告したのは、
測定のばらつきの上振れを引いた結果だった。** 3回平均は 0.4962 で、
BenchMark 同士との差は **+0.003**。実質的に**互角**であり、上回ってはいない。

1回100戦の SE は約0.021 なので、最大-最小 0.060（約2 SE）のばらつきは想定内。
**同一設定を3回測って初めて分かった。** これまで再現性を2回の一致で確認したつもりに
なっていたが、たまたま近い値が続いただけだった。

### 掃引1: `evadeOffsetDeg`（局面変化の確認）

| 値 | 平均スコア | 勝 | 敗 | 分 |
|---|---|---|---|---|
| 90（横へ抜ける） | 0.4426 | 30 | 50 | 20 |
| 135 | 0.4856 | 38 | 40 | 22 |
| 180（現状・維持） | 0.4683 | 29 | 41 | 30 |

**局面の変化は確認できた。** 勝率2%だった頃は 180 が 90 より **+0.111（6.2 SE）**
だったが、今回は **+0.026（0.9 SE）** まで縮んでいる。ただし3水準とも約1.5 SE の
範囲に収まっており、**変更する根拠は無い**。180 を維持する。

### 掃引2: `breakThreshold`（操作点の移動を受けた再評価）

| 値 | 平均スコア | 勝 | 敗 | 分 |
|---|---|---|---|---|
| 0.05（現状） | 0.4921 | 38 | 40 | 22 |
| **0.2** | **0.5206** | 40 | **30** | 30 |
| 0.4 | 0.4943 | 32 | 32 | 36 |

0.2 が最良で 1.0 SE。決定的ではないが、(a) 負けが 40→30 と減っている、
(b) 高度を上げたことで rNormE の中央値が 0.11→0.51 へ移動しており、
しきい値 0.05 では**ほとんど発動しなくなっていた**という機序がある。

**ただし採用は保留する。** 1.0 SE で採用すると、今回訂正したのと同じ誤りを繰り返す。
2水準（0.05 と 0.2）を各200戦で測り直して確定させる。

### 教訓: 再現性の確認は2回では足りない

「同じ設定で 0.3662 / 0.3640 だったから測定は再現する」と結論していたが、
今回3回目を取ったら 0.060 の幅が出た。**掃引の各水準は1回しか測っていないので、
1.0〜1.5 SE の差は「たまたま」で説明がつく。**

今後は「最良水準と2位の差が 2 SE 未満なら採用しない」を原則とする
（`run_sweep.py` は既にこの判定を出力しているので、その表示に従う）。

---

## 2026-09-14: 確認掃引 — `breakThreshold=0.2` はノイズだった。原則が機能した

2水準×200戦（計400戦、エラー0件）で確認。

| breakThreshold | 平均スコア | ±SE | 勝 | 敗 | 分 |
|---|---|---|---|---|---|
| **0.05（現状・維持）** | **0.4712** | 0.0145 | 67 | 86 | 47 |
| 0.2 | 0.4590 | 0.0134 | 51 | 81 | 68 |

**前回 1.0 SE の優位を示した 0.2 は、試行回数を倍にすると逆に 0.6 SE 劣っていた。**
つまり前回の差はノイズだった。

**「2 SE 未満なら採用しない」という原則が、初めて実際に誤った採用を防いだ。**
前回この原則が無ければ 0.2 を採用しており、わずかに悪い設定で先へ進んでいた。

### 現在の実力: 500戦の加重平均で 0.4862

同一設定が計4回・500戦分測定されたので集計した。

| 測定 | 平均スコア | 戦数 |
|---|---|---|
| `evadeAltIndex` 掃引 水準5 | 0.5281 | 100 |
| `evadeOffsetDeg` 掃引 水準180 | 0.4683 | 100 |
| `breakThreshold` 掃引 水準0.05 | 0.4921 | 100 |
| 確認掃引 水準0.05 | 0.4712 | 200 |
| **加重平均** | **0.4862** | **500** |

BenchMark 同士の 0.4931 との差は **-0.007**。**互角、わずかに下**というのが正確な現在地。
「0.528 で上回った」という一時の報告は、やはり上振れだった。

### パラメータ調整は完全に打ち止め

これまで振った8つのパラメータのうち、2 SE を超える差が出たのは
**`cruiseAltIndex`（高度、+0.135）と `evadeOffsetDeg`（旧局面での回避方向、+0.111）の2つだけ**。
残り6つはすべてノイズの範囲だった。高度は機体の上限（17.1km）に達しており、
これ以上は伸びない。

**次の伸びしろは構造の変更にしかない。** `docs/deepresearch_bvr_tactics.md` の
未実装の仮説から選ぶ段階に入った。最有力は H-4（外側2機の片道浸透＋内側2機の囮）で、
調査によれば前回大会の上位入賞者が実装し、防衛装備庁の公式解説動画でも
観測された構成である。現在の散開（4機とも同役で50km等間隔）とは質的に異なる。

---

## 2026-09-14: 配布データが更新されていた。ただしシミュレータ本体と評価ルールは不変

新しい `simulator_dist.zip`（187MB）をダウンロードしたので、CRC-32 で全ファイルを
手元の展開物と突き合わせた（展開せずに比較）。

### 変わっていないもの（byte単位で同一）

- **`dist/linux/*.whl` 9個すべて**（asrcaisim1 本体、BasicAirToAirCombatModels01、
  r8_contest_models、MatchMaker など）
- **`common/*.json`**（ミッション設定・初期配置）
- **`Agents/BenchMark/*`・`Agents/MyAgent/*`**
- `src/validator.py`

**つまりシミュレータの挙動と評価ルールは一切変わっていない。
これまでの測定値（現行 0.4862、BenchMark 同士 0.4931 など）はすべて有効。**

### 変わったもの

| ファイル | 変更内容 |
|---|---|
| **`handyrl/envs/ASRC/ASRCAISim1.py`** | **実質的な修正。** `factoryConfigReplacer` を新設し、**学習環境でも護衛対象機の周回速度と周回方向を評価環境と同条件でランダム化**する。コメントに「評価環境側の fight.py/evaluator.py と同じ処理」と明記 |
| `R8_contest_*_sample_{S,M}.yaml` | 護衛対象機の `maximum_speed` を [0.8,1.2] → [0.9,1.1]（周回速度225〜275m/s）、`velocity: 250.0` を明示 |
| `r8_contest_scenario.dox` | 「Red は反時計回りに周回」→「**周回方向も東側とは独立にランダム**」と記述を修正 |
| `dist/linux/requirements.txt` | **`ray[default,tune,rllib]==2.46.0` を追加**（ray をピン留め） |
| `src/fight.py` | **コメントのみ**（コード変更ゼロ）。旧コメントが実装と食い違っていたのを実際の式に修正 |
| `make_agent.ipynb` | 誤字修正（`R8ContestPyAgentSamle01` → `Sample01`） |
| `R8ContestAgentSample01.cpp`, `*.dox` 2件 | サンプル/ドキュメントの更新 |

### これは「RL学習環境の修正版」だった

セミナーで予告されていた修正版はこれだと考えられる。**修正の中身はすべて
「学習環境を評価環境に合わせる」もの**であり、シミュレータ本体ではない。

学習時に護衛対象機の周回方向・速度がランダム化されていなかったため、
**学習したエージェントが評価環境とズレる**問題があった。Phase3（RL）の直前に
これが判明したのは幸運だった。旧版で学習していたら、評価環境で性能が出ない
エージェントができていた可能性が高い。

なお `src/fight.py` のコメント修正は、我々が自力でコードから読み取った得点式
（`0.6 + 0.3*hit_rate + time_bonus`）と完全に一致していた。読み取りは正しかった。

### 取り込み方

我々が修正した4ファイル（`fight.py`・`validator.py`・`main.py`・`train.py`・
`batcher.py`・`reward_models.json`）について、**向こうが変更したのは `fight.py` の
コメントのみ**であることを初回取り込み時のバージョンと比較して確認した。
競合が無いため、我々が触っていないファイルは新版で置き換え、`fight.py` は
コメント部分だけを差し替えて我々の修正を保持した。

### 未対応: Kaggle Dataset の更新が必要

`dist/linux/requirements.txt` に ray のピン留めが入ったため、Kaggle Dataset
`masahirotatsuta/asrc-simulator-dist` を更新しないと、学習時に ray 2.58.0
（ピン無しで解決される最新版）が入り続ける。**Phase3 を始める前に更新すること。**


---

## 2026-09-14: Claude CodeからCodexへ作業指示を移行

ユーザーの依頼により、リポジトリ内の指示・引き継ぎ資料・実験記録と主要コードを確認し、
Codex向けの入口を整備した。移行前の状態はコミット `b3c14b0` で保存されており、作業ツリーはクリーンだった。

- `AGENTS.md` を作業指示の正本として追加。起動時に読む資料、必須ルール、現在地、
  コードの役割、軽量テストとKaggle評価の使い分け、測定の採用基準をまとめた。
- 旧 `CLAUDE.md` の詳細は `docs/project_context.md` へ移し、`CLAUDE.md` は互換入口にした。
  `.claude/RULES.md` のルールは `docs/RULES.md` へ移し、旧パスには案内を残した。
- `docs/implementation_protocol.md` のClaude固有モデル指定を除去。
  ユーザーが選択したCodexモデルで進める方針とし、ローカルray禁止・再学習の前提を反映した。
- `docs/strategy_current.md` は9月12日の古い成績・高度・蛇行設定が残っていたため、
  過去のスナップショットと明示。現行設定と500戦平均0.4862は `docs/HANDOFF.md` を参照する。
- Dockerイメージをビルド済みとする古い説明に対し、9月7日の削除記録と現在のKaggle CPU評価方針を明示。
  ローカルのスタブテストと提出互換性の確認を区別した。

移行は文書と参照の整理のみ。Agent・学習・評価コードと実験結果は変更せず、
Kaggleでの実行、Dataset更新、投稿は行っていない。

形式の根拠: [OpenAI公式ドキュメント: AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
（2026-09-14参照）。ルートの `AGENTS.md` を使うため、今回の移行で `.codex/config.toml` の追加や
ユーザー全体の設定変更は不要と判断した。

検証: `git diff --check`、移行先のローカルMarkdownリンクの存在確認、
`AGENTS.md` のサイズ確認（8,030 bytes）、既存の
`.venv/bin/python tests/test_rulebased_v1_policy.py` がすべて通過。
PolicyテストはASRCAISim1をスタブしたロジック確認であり、対戦の再測定ではない。

---

## 2026-09-15: 次回実験H-4の最小試作とKaggle貼付用セルを準備

ユーザーから次に回すシミュレーションと貼付用セルの依頼。既存パラメータの再掃引を続けず、
引き継ぎで候補としたH-4の構造変更を2条件で比較することにした。

- Aは現行、Bは1・4号機が左右の経由点(x=-40,y=±90)kmを通って進出し、2・3号機は現行の
  アタッカー判断を維持する。BはnumAttackers=4とするが、外側組だけ経路判断を上書きする。
- 外側組は包絡線だけでの後退・クランクを進出へ置換し、MWS回避・場外対策・射撃基準・18km指定は維持。
  完全な片道投入ではない。囮効果やレーダ回避の成立は未検証で、今回の得点改善から断定しない。
- 各条件Red100＋Blue100の200戦、合計400戦。独立ランダム試合であり同一seed比較ではない。
  先に全条件・両陣営の計4戦を疎通確認し、それは集計に含めない。
- 過去の0.4862を固定対照にせず、今回のAとBの差とSEで比較。改善が2 SE以上なら独立追試へ進む。
  部分失敗・結果不足・非有限スコアがあれば採用判定を止める。
- 新規コードをセル内に含め、複製Agentを作る。元のRuleBasedV1はコミットb3c14b0の状態を保持し、
  GitHubへの新規コードのpushなしで実行可能。実行ごとの出力名・コード・環境・ハッシュを保存する。

成果物は `kaggle_nb/notebooks/h4_role_split.ipynb` / `h4_role_split_cells.md`。
試作コードと計画は `experiments/2026-09-15_h4-role-split/`。
ローカルで既存Policyテスト、新規8テスト（複数条件の分岐・集計の拒否条件）、Notebook全4セルの構文、
準備セルの複製・ハッシュ検証・manifest出力を確認した。**Kaggleでの対戦は未実行**。


## 2026-09-15: 初回Kaggle実行の疎通ログ保存エラーと修正

ユーザー提供ログ：run=h4_20260914T182524Z_a7efbb。
環境構築・AのRed/Blue疎通は通過。BのRed対戦は終了したが、ログのjson.dumpで
`TypeError: Object of type int64 is not JSON serializable` となり停止。BのBlue疎通と400戦の比較は未実行。

原因はH4Policyの外側組がDiscrete.n（NumPy整数）をそのまま使い、行動値にnp.int64を返したこと。
基底RoleBasedPolicyでは既にint(n)に変換していたが、新規分岐で省略した。
従来のローカルテストのDiscreteスタブはPython intだったため見逃した。

修正：H4のturn/speed/alt計算でint(n)を使う。シミュレータやJSONエンコーダは変更せず、
--make-log 1の疎通も維持する。np.int32/np.int64の行動空間サイズでエラーを再現した回帰テストは
修正後通過（全9テスト）。配布Notebookと貼付セルを更新し、実物のgymnasium.spaces.Discreteで
行動値のJSON化を対戦前に確認するガードを追加した。全4セルの構文確認済み。
修正後のKaggle対戦は未実行。再実行は新しいrunとして疎通4戦から行う。


---

## 2026-09-15: H4初回400戦の回収と独立確認実験の準備

ユーザー依頼でKaggleから保存版23の結果を新しい一覧で回収。先の失敗runとは別の
`h4_20260914T184301Z_60bdcb`で、Notebook/ログ/manifest/ソースの一致を検証。
生のmatchesから各200戦（両陣営100戦ずつ）、全400戦エラー0を確認し、スコアを再計算した。
A現行0.4645（64勝89敗47分）、B H4 0.5996（144勝48敗8分）。差+0.1351±0.0208 SE、6.5 SE。
両陣営で改善している。原本31ファイルと照合情報を実験ディレクトリのrecoveredへ保存。
署名付きURLを含むAPI一覧キャッシュや認証情報はリポジトリに保存しない。

次は初回の計画どおり独立追試。方策やしきい値は変更せず、各200戦、B→Aの順で回す。
完走したNotebookを元に `h4_confirmation.ipynb` と貼付用セルを作成した。
追試単独で2 SE以上改善するかを判定し、累計は別ファイルへ出す。現行Agentへはまだ反映しない。

前回のint64障害を踏まえ、実際のGymnasium 1.2.2 / NumPy 1.26.4で実観測3,800件の行動とJSON化を確認。
Notebook準備セル全体、および対戦部分をfixtureへ置換した評価セル全体を通し、
結果保存・比較・累計SE・エラー停止を確認した。新しいKaggle対戦は未実行。


## 2026-09-15: 独立追試の結果回収・H4を次の比較基準に採用

保存版24、run=h4_confirm_20260915T051504Z_c189c9。
各200戦、Red/Blue各100戦、400戦すべてエラー0。初回と方策・設定のbytes一致、
評価コードのハッシュ一致を確認。結果原本はrecovered/配下、recovery.jsonに照合情報。

| 条件 | 追試平均 | SE | 勝／敗／分 |
|---|---:|---:|---|
| 旧RuleBasedV1 | 0.4872 | 0.0140 | 66／70／64 |
| H4 | 0.6206 | 0.0141 | 155／40／5 |

差+0.1334（6.7 SE）。初回の+0.1351（6.5 SE）と同方向・同程度の改善を確認した。
初回＋追試の各400戦では、旧方策0.4759、H4 0.6101（勝率74.75%、299勝88敗13分）。
累計値とSEも800戦の生データから再計算して一致。以後の比較基準はH4とする。
既存Agents/RuleBasedV1は旧基準の再現用に残す。H4の確定実体は回収済みB_h4/の5ファイル。

次は経由点省略の2条件比較。H4の勝利試合の平均決着は追試で約877秒。
これは機序の候補であり、経路短縮で勝率が保たれる保証ではない。
方策の他要素を固定し、平均スコアを主指標、勝率・900秒以内の勝利数・決着時間を補助指標とする。


## 2026-09-15: 確認済みH4を基準に、経由点省略の比較セルを準備

H4は独立追試でも改善したため、次は旧RuleBasedV1を対照とする実験を終え、H4を対照にする。
外側2機の経由点だけを省略するBを、確定H4のAと各200戦で比較する。
射撃・MWS回避・場外対策・高度・速度・内側2機を固定。経由点省略のフラグと進路分岐だけを追加。
動機はH4の勝利試合の平均決着が追試で約877秒だったこと。ただし勝ち方の変化もあるため、
時間だけで採否を決めず平均スコア差を主指標とし、2 SE以上改善した場合のみ独立追試へ進む。

準備前の状態はf062582に保存した。生ログの末尾空行はハッシュ照合のため保持し、
差分の空白チェックは回収原本を除外して確認した。新規編集部分のdiff --checkは通過。

成果物：kaggle_nb/notebooks/h4_direct_route.ipynb と h4_direct_route_cells.md。
実観測5,238件×3方策で、フラグOFF一致・固定要素の不変・行動範囲・JSON保存を確認。
実物のGymnasium 1.2.2/NumPy 1.26.4を使用し、セル3全体と対戦fixtureによるセル4全体を実行した。
子プロセス終了後のエラーJSONやNaNも判定前に停止する。Kaggleでの新規対戦は未実行。
詳細はexperiments/2026-09-15_h4-direct-route/result.md。

## 2026-09-16: 経由点省略を棄却し、初期位置側への割当を準備

保存版25、h4_route_20260915T134005Z_3095c0。本試験400戦（各条件・陣営100戦）と
ログ付き疎通4戦が成功。生matchesから平均・SEを再計算。Aと確定H4のbytes一致、
Bと準備コードの一致、manifestの方策・評価コードSHA256を確認。原本33ファイルとrecovery.jsonを保存。

H4は0.60381±0.01476 SE（149勝48敗3分）、経由点省略は0.51073±0.01583 SE（98勝76敗26分）。
差-0.09308±0.02165 SE（-4.30 SE）。両陣営とも低下。勝利時の平均秒は862.7→755.0だが、
900秒未満の勝利数も101→89へ減った。時間だけの改善を採用理由にしない。確定H4を維持する。

次は経由点を残して左右の割当を初期位置側へ変更。回収疎通では機体番号と初期yの左右が一致せず、
反対側へ横切るケースがある。距離を減らせる可能性があるが、両機同じ側になることもあり、
この構造変更全体の効果を比較する。個別の因果は少数ログから断定しない。
変更前をc712e53に保存。既存Agents/RuleBasedV1・確定H4は変更していない。

h4_near_lane.ipynbと貼付用セルを作成。完走した実行・集計処理を再利用。
実Gymnasium1.2.2/NumPy1.26.4、実観測4,652件×3方策で行動範囲・JSON・OFF時完全一致、
中央2機と警報/場外時の一致を確認。左右保持・初回警報・y=0・時間巻戻し/doneリセット・
経由点通過後の追跡も検証。セル3全体とfixtureでセル4全体、結果内エラーとNaN停止を確認。
Kaggleでの新規対戦はユーザー実行待ち。ローカル検証は提出互換性の保証ではない。

## 保存版26回収：近い側への割当は不採用、9時間以内の夜間実験を準備

ユーザーの回収依頼により新規API一覧から取得。h4_lane_20260916T062339Z_4f635a。
400戦（各条件・陣営100戦）と疎通4戦が成功。H4は平均0.61939±0.01391 SE・勝率76.5%、
初期位置側への割当は0.56103±0.01616 SE・64.0%。差-0.05836±0.02132 SE（-2.74 SE）。
両陣営で低下したため不採用。確定H4の左右固定と経由点を維持する。
原本、方策/評価コードSHA256、Notebook構文木、平均/SEを照合し、recovery.jsonと共に保存。
API署名URL一覧は保存対象から除外。Notebook実行は12,111.8秒、各200戦は約96分。

ユーザーが最大9時間での夜間CPU実行を希望したため、セル4を小分け保存・時間予算・独立追試付きに拡張。
まずH4、全4機迂回、中央2機ディフェンダーの3条件を各200戦で比較する。
いずれも経路短縮の再掃引ではなく、中央2機の役割配分の比較。左右固定・外側2機・閾値を保持。
2比較を考慮し探索閾値を2.24 SEとし、改善候補のうち平均差最大の1案だけ独立追試各100戦へ進める。
追試は新規データのみで2 SEを判断。候補なしなら600戦で終了、最大800戦＋疎通6戦。
見積は本試験約6時間24分＋準備。カーネル起動から8時間の期限を設定し、次巡見積が収まらない場合は終了。
子の出力待ちで停止不能にならないようファイル出力＋pollで管理し、期限時はプロセス群を終了。
時間不足時は探索/追試の未完了段階の判定を保留。完了ブロックと途中JSONを保存する。

変更前は5db69ae。方策・セルの検証はexperiments/2026-09-16_h4-overnight/result.md。
実観測3,755件×5方策、セル全体のfixture処理、実子孫プロセスのタイムアウト検証が通過。
今回のNotebookは時間計測をセル1に追加したため、4セル全部の置換と新しいSave & Run Allを案内する。
新たなKaggle対戦は未実行。これでも改善しなければルールの掃引を増やさず、RL学習準備へ移る判断材料にする。

## 2026-09-17: 夜間結果回収、CPU検証の残作業を明示して相手変更を優先

保存版27、h4_overnight_20260916T121009Z_86750eを新しいAPI一覧から回収した。
600戦＋疎通6戦にエラーなし、20,682.5秒（5時間44分43秒）で正常終了。
H4平均0.61356、全4機迂回0.22371、中央2機守備0.54146。差は-26.74 SE、-3.45 SE。
両案とも不採用、改善候補なしで追試を実行しないのは事前計画通り。
原本73ファイルとrecovery.jsonを保存し、15ブロックと集約JSON、平均/標本SE、方策・評価コードhash、
Notebook構文木の一致を確認した。変更前の状態を0bf0ea0にコミット。

当初は短いGPU学習確認への移行を案内したが、ユーザーから「本当にCPUでやるべきことは完了か」と質問。
完了したのは選んだ4案の比較であり、CPU検証全体やルールの改善余地を尽くしたわけではないと訂正した。
H4固定条件の累計は1,000戦、平均0.6113855±0.0064299 SE、753勝221敗26分（75.3%）、エラー0。
全てBenchMark相手なので、別の相手への強さを保証しない。CPUで相手変更の確認を次回優先とする。

新CPUセルはH4を同一bytesで固定し、BenchMark・旧V1・H4同士を各200戦。
相手ごとの平均/SE/両陣営差を報告し、異なる相手の平均差を方策改善量にしない。
同型の0.5からのずれと陣営差に3 SEの診断フラグを付けるが、不具合や優劣の証明とは扱わない。
完走した夜間版の小分け保存・8時間期限を再利用。セル3/4全体のfixture検証と相手引数検査が通過。

GPU疎通もその後用として準備。Datasetのrequirements.txtをAPIで読むとRayピン留めがなく、
回収freezeにもRay2.58.0。配布wheel9個の一致を検証したうえで、更新版requirementsを一時領域に
組み合わせる方式にした（Ray2.46.0）。更新版周回条件を含む学習コード45ファイルをNotebookへ同梱。
2 epoch目標、学習上限45分、全体2時間、GPU1基、ワーカー2で旧重みなしから疎通。
ローカルでは設定、同梱hash、fixture処理、別process groupの孫の停止、判定ルールを検証した。
実Ray/GPU/シミュレータ/checkpoint読込みはKaggle確認待ち。本学習・CPU評価・提出条件確認は残る。
新しいCPU/GPUセルとも実対戦・実学習は未実行。残作業をdocs/CPU_VALIDATION_STATUS.mdへ記録した。

## 2026-09-18: 相手変更600戦を回収、次回をGPUの短い学習確認へ

保存版28、h4_cross_20260917T151131Z_27e676。600戦＋疎通6戦にエラーなし。
16,290.98秒（4時間31分31秒）で正常終了し、時間予算による打切りはなかった。
原本73ファイルとrecovery.jsonを保存。全ブロック/集約行、平均/標本SE、診断フラグ、
対戦相手のパス、H4全コピーのbytes、評価/旧V1のhash、Notebook構文木を照合した。

H4対BenchMark 0.620149±0.014134 SE（153勝42敗5分）、対旧V1 0.552527±0.017572 SE（116勝77敗7分）、
同型戦0.501394±0.014821 SE（64勝62敗74分）。同型戦0.5との差は0.094 SE。
陣営差と同型戦の診断フラグは全てなし。既知の相手を変える優先CPU確認を完了した。
同型戦は引分37%なので勝率32%を弱さと解釈しない。未知の相手全般への強さはまだ保証しない。
H4対BenchMark累計は1,200戦、0.612846±0.005852 SE、906勝263敗31分（75.5%）。

次回は準備済みgpu_training_smoke.ipynb。短いGPU学習で試合生成・実更新・保存・CPU読込みを確認する。
既存の検証済みセルコードは変更せず、実行順序と回収済み状況の説明を更新した。
GPU1基、2 epoch目標、学習監視45分、全体2時間予算。H4は比較基準として維持する。
CPUでの学習モデル評価と提出条件の検査は残るため、CPU作業全体の完了とは記録しない。

## 2026-09-18: GPU版セル2の入力検出assertを修正

保存版29がlen(options)==1で停止したログを受領。GPUは認識しているが、セットアップ前に停止。
metadataでasrc-simulator-dist接続、Dataset APIでLinux wheel存在を確認。旧コードは候補一覧を記録せず、
0件か複数件かの根本状況までは特定できない。候補が必ず1個と決めつけた検査を撤去する。
変更前をbe7e137に保存し、リンクを辿るos.walkと実体重複/循環防止、9ファイルのhash照合に変更。
複数の同一配布物は許容し、異OS版・不足・内容不一致は排除。検査を緩めず候補数だけに依存しない。
distribution_scan.jsonで候補・選択・不足/不一致を可視化した。
8ケースの回帰テストと、実distへ別名リンクを張った入力によるセル2〜4全体のfixture検証が通過。
生成Notebookと貼付用セルを更新。既存GPU版ではセル2のみ差替えて新規Save & Run All。
実GPU学習・シミュレータでの修正版動作はKaggle実行待ち。

## 2026-09-18: 保存版30のGPU疎通を回収

gpu_smoke_20260918T022512Z_4862d4は37分14秒で正常終了。2 epoch、更新2,533回、14試合。
全12 lossは有限、重みのCPUロード成功。Notebook AST・ソース/wheel/checkpointハッシュ照合、
TensorBoardとCSVを独立再集計して保存。GPU学習系統の疎通成功であり、強さの改善ではない。
今回のdistribution_scanはlinux/linux_aarch64/macosの3候補を記録。Linuxだけが全9 hash一致。
旧単一候補assertはこの入力構成で失敗する。修正は実Kaggleで動作した。
次は回収済み重みのCPU対戦疎通を優先する。学習時と同じPython Agent・LSTM設定を使い、
重みがないときのランダム代替を禁止する。既存tutorial/RLAgentはuse_lstm=false等が異なり流用しない。

変更前を791c913に保存し、CPU対戦疎通Notebookを作成。保存版30の埋込みソースをhash照合して再利用し、
実行済み設定とLearner-2を同梱する。生成物は約5.2 MiBでcheckpoints配下（Git対象外）。
ユーザーのInput追加やGitHub更新なしで再生できるよう、評価コード・確定H4も同梱した。
BenchMark/H4×両陣営×2の8戦、1戦10分・全体3時間監視。1戦ずつ結果とメトリクスを保存。
評価器は変更せず3秒/7.5 GiBを維持し、外側でチーム行動時間・Linux最大RSSを計測。
タイムアウトのランダム代替が発生したログも失敗として扱う。性能の採用判断はしない。
同梱・全セルfixture・途中失敗・異常結果拒否・行動型/重みチェック・計測ラッパーをローカル検証。
実torch推論とシミュレータ完走はKaggleで未確認。通過後にGPU学習を延ばす。

## 2026-09-19: CPU評価の貼付セルを縮小

旧貼付セル約5.2 MiBの大半はハッシュではなく4.36 MiB重みのBase64だった。
貼付版は保存版30のNotebook OutputからSHA256一致のLearner-2.pthとソースを読む方式へ変更し、
個別ファイルhash一覧も除去。
表示するSHA256はソースツリーと重みの2個だけ。重み欠落時はランダムへ代替せずセル1で停止する。

初版のインポート用Notebookは重み込み約5.2 MiBのため、Kaggle Save Version時に
`The kernel source must be less than 1 megabytes in size` で拒否された。
同じ `cpu_checkpoint_eval.ipynb` を貼付版と同じ外部参照方式に変更し、1MB未満を生成時と
ローカルテストで強制する。旧重み込み版は再発防止のため成果物として生成しない。

薄い版の初回実行はセル1でH4ディレクトリ欠落。保存版30 Output内のgit cloneを参照できたが、
回収済みH4はGitHub追跡対象外でcloneに存在しなかった。H4だけを薄いNotebookへ同梱し、
保存版30からは実在する学習ソース・重み・評価基盤だけを読むよう修正。Input側H4なしfixtureを追加した。
H4同梱後のNotebookは66,276 bytesで、1MB上限を十分下回る。

## 2026-09-21: defence-ai2保存版2のCPU評価を回収

既定defence-aiはGPU保存版30のまま。所有Notebook一覧から新しいdefence-ai2を見つけ、保存版2を取得。
cpu_checkpoint_20260921T131100Z_b9ec01は8戦エラー0、1,449.72秒で正常終了。
全34 payload hash・重み・source tree・wheel・Notebook ASTを照合し、結果と計測を独立再集計。
原本67ファイル＋Notebook/metadata/log、analysis.json、recovery.jsonを実験ディレクトリへ保存した。
APIの署名URL一覧は/tmpに留めた。重み本体はGit対象外。
学習モデルはBenchMark相手0勝4敗・0.269803±0.007227 SE、H4相手0勝3敗1分・0.350115±0.050316 SE。
行動最大2.428835秒、初回を除いた最大0.603067秒、評価プロセス最大RSS708,386,816 bytes（0.660 GiB）。
CPU評価経路と両陣営の完走は確認した。初回の3秒制限の余裕は約0.57秒なので今後も再測定する。
H4は基準のまま。2 epochの疎通重みで性能改善を確認したとはしない。次はGPU学習を延ばす段階。
今回の依頼は回収のため新規学習セル・外部実行は行っていない。

## 2026-09-21: CPU疎通通過後の6時間GPU試験を準備

ユーザーの続行依頼を受け、学習時間だけを延長するgpu_duration.ipynbを作成。
変更前は1f20b5c。モデル・報酬・バッチ/ワーカー・リプレイ設定を固定し、epochs=-1/time_limit=21600へ変更。
seed 0・初期重みなしで開始する。短い疎通重みからの完全再開ではなく、時間延長の効果を確認する。
疎通用の小バッチ設定が最適という判断ではない。性能が不足すれば結果を見て別実験で設定を見直す。
保存版30 Outputの検証済みソースを利用してNotebook約13KBに抑えた。H4/clone側の回収物は参照しない。
内部学習6時間、外側監視7時間、全体8時間、停止後検査用5分を予約しユーザー指定9時間枠に余裕を取る。
毎epochのcheckpointを残し、失敗を成功扱いしない。6時間正常終了後にCPUロード・実更新・有限lossを検査。
4セル全体のfixture、設定の差分、入力欠落/破損拒否、時間切れ時の保存済み重み一覧を検証済み。
実GPU長時間実行・その重みの対戦評価は未実施。次はユーザーがdefence-ai2のGPUセッションで実行する。

## 2026-09-22: 6時間GPU学習の保存版4を回収

defence-ai2保存版4、gpu_duration_20260921T141918Z_a9558cを取得。
全体22,628.10秒（6時間17分08秒）、内部学習22,072秒、50 epoch・38,126更新・生成206試合で正常終了。
6時間超の更新で終了する設計どおり。8時間監視期限に到達せず、worker/serverも正常終了した。
TensorBoardの300 lossはすべて有限。最終Learner-50のSHA256は0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d。
全番号付き重み1〜50とlatest、学習原本119ファイル、Notebook/metadata/logを実験ディレクトリへ保存。
Notebook AST・manifest記録・helper hash・設定差分を照合し、更新数/loss/CSV連番を独立再集計。
保存重みをすべてhash台帳へ記録。Gitには重みを含めず、署名URLの一覧は/tmpのみに保存した。
Initial相手79戦、自己対戦127戦。学習用の結果やratingは評価用の対戦成績として扱わない。
学習の正常終了とKaggle上CPUロード成功は確認。次はLearner-50のCPU対戦と短時間重み/H4との比較。
今回の依頼は回収のため、次回セル作成や新規外部実行は行っていない。

## 2026-09-22: 長時間GPU重みのCPU比較を準備

続行依頼によりcpu_duration_eval.ipynbを作成。開始状態は4b1a3d4・作業ツリーclean。
Learner-50と短時間Learner-2を今回同じ評価器で再測定し、BenchMark/H4各20戦（赤青各10）、合計80戦。
従来8戦は疎通だけでSEが大きかったため、探索比較として戦数を増やす。
2 SE超でも独立追試前に採用しない。学習runが違うため同一trajectoryの途中最終比較とは扱わない。
保存版2で実行済みのCPU評価payloadをツリー照合して使用。方策ロジック・モデル・報酬・依存を変更しない。
重みはInputから固定SHA256一致を選び、コード/H4は同梱。旧clone内H4欠落を再発させない。
Notebook365,392 bytes、重み/Base64埋込みなし。新規NotebookでGPU出力保存版4と30をInputにする。
80戦は約3〜5時間目安。全体8時間・1戦10分監視、各戦保存、残り11分未満で新規試合停止。
時間打切りは未完了、例外はfailedとして保持。3秒/7.5 GiB制約を維持する。
実回収重みのInput探索、リンク循環、欠落/破損拒否、4セル連結、実回収結果の80戦fixture集計、
途中エラー保存・時間打切り・ログTimeOut拒否を確認。ローカルでシミュレータ/Ray/torchは未実行。
新Notebookの実CPU対戦はユーザーのKaggle実行待ち。

## 2026-09-22: defence-ai3保存版1のCPU長短比較を回収

所有Notebook一覧で新規実行を発見。取得開始時は自動名でpullが404、再照会でdefence-ai3へ改名を確認して取得。
cpu_duration_20260922T045744Z_a27d03、80戦エラー0、12,740.81秒（3時間32分21秒）で正常終了。
Learner-50対BenchMarkは20戦0.599188±0.039496 SE、12勝3敗5分。
対H4は20戦0.559567±0.060024、11勝9敗。短時間重みはそれぞれ0.410393/0.343809。
長短差は+0.188794（3.59 SE）/+0.215758（3.12 SE）で探索では改善。
異なる学習runの比較であり、学習時間延長の効果を全seedで保証するものではない。
対H4の0.5との差は0.99 SEでH4への優位は未確定。H4維持、次は固定Learner-50のCPU独立追試。
行動最大2.312080秒（初回込み）、初回除外0.327738秒、RSS715,362,304 bytes（0.666 GiB）。
Notebook AST・全同梱ソース・生成短時間Agent・2重み・wheel記録・依存版・80戦全原本とメトリクスを照合。
平均/標本SE/長短差を独立再計算し集計と一致。原本297ファイル＋Notebook/metadata/logの4ファイルを保存、
analysis.json/recovery.jsonを追加。重みはGit対象外、API署名URLは/tmpのみ。
今回の依頼は回収のため、新しい実行セルや外部実行は行っていない。

## 2026-09-23: 固定Learner-50のCPU独立追試を準備

続行依頼によりcpu_confirmation.ipynbを作成。開始状態は4f17457・作業ツリーclean。
前回80戦では長短差の改善を確認したが、Learner-50対H4の0.5との差は0.99 SEで優位未確定。
今回はLearner-50を固定し、BenchMark/H4×赤青各40、計160戦の新規試合で再測定する。
短時間重みを再測定せず、主判定をH4直接対戦の平均と0.5との差に絞る。初回探索とは合算しない。
全予定数・エラー0・正方向2 SE以上なら対H4優位候補。負方向2 SE以上は劣位、それ未満は未確定。
両陣営差3 SE以上は診断フラグとし候補判定を保留。途中結果が良い時点で止めず、未完了は判定保留。
対BenchMarkは平均/SEの再測定とし、過去H4対BenchMarkとの差を方策改善量にしない。
候補でも回収原本・環境照合の前に採用しない。未知相手全般や別seedでの再学習の強さは検証対象外。

80戦完走済みpayload33ソースをmanifest/ツリー照合し、Agent・H4・評価器・依存を同一bytesで利用。
集計helperだけ追加し、実測済みのCPUセットアップ・固定重みhash照合・各戦の計測を維持した。
Inputはsimulator Datasetとdefence-ai2保存版4 Outputのみ。defence-ai3で4セル全置換、Secret/push不要。
Notebook368,336 bytesで1MB未満。前回Learner-50の実測から対戦約6時間41分＋準備を見込む。
全体8時間・1戦10分、期限11分前から新規試合を止める。毎戦保存しfailed/budget_exhaustedを成功にしない。

実回収重みのInput探索、別名/循環リンク、欠落/破損拒否、4セル連結、160戦均等fixture、平均/標本SE、
完走/未完了/エラー/重複/陣営差/ゼロSEの判定、時間打切り・途中失敗の結果保持、セル4再実行拒否を確認。
TimeOut・NaN・相手エラー・metrics欠落の拒否、Notebook/貼付セルの一致も通過。
fixtureは過去結果の複製であり新規実測ではない。ローカルでtorch/Ray/シミュレータは起動していない。
実CPU160戦はKaggle実行待ち。H4維持、オフライン・最終ZIP検査は引き続き残る。

## 2026-09-23: defence-ai3保存版2の固定重み160戦追試を回収

cpu_confirmation_20260922T170812Z_17c5d3は160戦エラー0、14,271.436秒（3時間57分51秒）で正常終了。
BenchMark相手80戦0.583376±0.023498 SE、45勝18敗17分。
H4相手80戦0.564218±0.028762、43勝35敗2分。両陣営各40戦、陣営差フラグなし。
対H4の0.5との差は+0.064218（2.2327 SE）で、追試単独の事前基準を満たす優位候補を確認した。
初回探索とは合算しない。今回のH4直接対戦での判断であり、未知相手全般への強さや別学習seedには一般化しない。
過去のH4対BenchMark平均と単純比較して総合的な優劣を決めない。

行動最大1.754540秒、初回除外0.114539秒、最大RSS716,410,880 bytes（約0.667 GiB）。
原本525ファイルとNotebook/metadata/log4ファイルを回収。全34同梱ソース・重み・wheel・環境・Notebook ASTを照合。
全160戦の原本結果・メトリクス・相手ログを確認し、平均/標本SE/陣営差/主判定を独立再計算した。
BenchMark/BlueのSEに約7e-18の丸め差があり、浮動小数集計のみ相対1e-12/絶対1e-14で照合。
戦数・勝敗・判定は完全一致。各試合のRed+Blueスコア合計は全て1だった。
重みはGit対象外、署名URL一覧は/tmpに留め、analysis.json/recovery.jsonと原本を実験フォルダへ保存。

次は固定Learner-50でオフライン・最終提出ZIP検査を準備する。H4は保持し、自動置換しない。
今回の依頼は回収のため、新規実行セル・追加学習・外部実行は行っていない。

## 2026-09-23: 固定Learner-50の提出候補ZIPとオフライン検査を準備

続行依頼を受け、前回の追試・回収状態を4dca79bに保存してから着手。
実測済みCpuCheckpointの11ファイル（Learner-50含む）を同一bytesで保持し、
agent_config.jsonと同じconfig.jsonを追加した12ファイルのflat ZIPを作成。
4,536,157 bytes、SHA256 a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54。
submissions/learner50_20260923_candidate.zipとDesktopへ保存、hash一致。未検証・未提出としてログへ記録。

Internet Offの新規セッションでは従来のpip setupができないため、2段階Notebookにした。
submission_runtime_prepareは新Notebook・CPU・Internet On、simulator Datasetとdefence-ai3保存版2 Outputを使用。
固定ZIPを再生成し、CPU venvを構築/実import検査後、環境tar・固定ZIP・評価基盤をOutputへ保存する。
submission_offline_checkは別Notebook・CPU・Internet Off、準備版Outputだけから環境を復元。
実ZIPから展開したSubmissionAgentでBenchMark/H4×赤青各2の8戦。旧CpuCheckpointディレクトリは置かない。
3秒/7.5 GiB/最大4 CPU、1戦10分、両Notebook各3時間上限。毎戦保存し、失敗時は停止する。
オフライン検査はpip installを呼ばず、OS/Python指紋とアーカイブhashが違えば復元を拒否する。
到達失敗だけでOffと認定せず、保存版metadata.enableInternet=Falseの回収照合まで判定を保留。

追試では省略していた指定TensorFlow 2.13.0を加えると依存metadataが矛盾することをPyPIで確認。
TFはtyping-extensions<4.6、torch2.7は>=4.10。TFのnumpy上限1.24.3も追試1.26.4と異なる。
numpy1.26.4は維持し、typing-extensions4.15.0/protobuf4.25.8を固定、既知2件だけのpip check不整合を明記する。
未知の不整合や実import/簡単な演算失敗は停止し、pip check成功・完全な主催環境再現とは報告しない。
依存併存の実挙動はKaggle準備セルで確認する。方策・モデル構造・重みは変更していない。

ローカルでZIPの再現bytes・必須4関数AST・hash/サイズ/全12ファイル・Desktop一致を確認。
実tarの復元/内部リンク・展開逸脱拒否、入力/重み/ZIP異常、2つのNotebook計8セル、過去原本8戦fixture、
既知依存矛盾のみの許容、接続可能時拒否、途中失敗と期限超過の結果保持、貼付版一致を検証した。
ローカルtorch/Ray/シミュレータは起動していない。新しい実対戦、併存環境、最終提出互換性は未確認。
submissions/READMEの旧Docker必須記述は、現行AGENTS/RULESに合わせKaggle CPUを正本に修正した。

## 2026-09-23: 準備保存版1のLightGBM importエラーを回収・修正

defence-ai4保存版1、submission_bundle_20260923T075918Z_9380e9を取得。CPU・Internet On・必要Input接続済み。
ZIP生成・環境インストール・指定版照合・既知2件の依存不整合チェックは通過したが、セル3のLightGBM importで停止。
LightGBM→Matplotlibが、ホストから継承したMPLBACKEND=module://matplotlib_inline.backend_inlineを拒否した。
演算/必須4関数の確認前、環境アーカイブ未生成・対戦0。準備成功・オフライン成功とは扱わない。

修正前を370a53cへ保存。原本49出力を回収し、全helper・評価基盤・Agent/重み・実行Notebook ASTを照合。
実生成ZIPもローカル候補と全bytes一致。ZIPは既存submissions候補を参照し、48出力＋Notebook/metadata/log4件を保存。
重みはGit対象外、API署名URLは/tmpのみ。recover_error.pyとrecovery.jsonに根拠を記録した。

準備用bootstrapとオフライン検査envにMPLBACKEND=Aggを指定。環境確認は実backendのAgg一致も検査・保存する。
ホストを同じ問題の設定にした8セルfixtureで、全venvコマンドがAggを受け取ることを検証し通過した。
Agent・重み・ZIP・依存バージョンは変更なし。実Kaggleでの修正後import/保存は未確認。
defence-ai4で修正版4セル全置換または再インポート、同じCPU・Internet On・Inputで新規Save & Run Allを行う。
保存版1 Outputではオフライン検査へ進めない。bundle_readyを確認してから別Notebookへ進む。

## 2026-09-24: defence-ai4保存版2の環境準備成功を回収

run submission_bundle_20260923T083421Z_d67ac3、18分24秒、bundle_ready。CPU・Internet On・必要Inputをmetadata照合。
Agg固定で前回のLightGBM importエラーが解消し、指定版import・TF/torch演算・必須4関数を確認した。
既知のTensorFlow依存不整合2件は記録どおり残る。pip check成功・公式環境の完全再現とは扱わない。

実行Notebook AST・全helper/評価基盤/Agent/重み・bundleソースを照合。
出力ZIP2個とローカル候補は全12ファイル・SHA256一致、提出候補のbytes変更なし。
環境アーカイブ3,337,856,788 bytesをメモリへ一括展開せず回収し、SHA256・gzip CRC・tar構造・Python hashを照合。
Git対象外のcheckpoints/2026-09-23_submission-runtimeへ保存。原本と照合台帳はsubmission-offline実験のrecoveredへ保存。
API署名URLは/tmpのみ。ローカルではLinux環境を展開・実行していない。

準備を完了とし、次は別の新Notebook（例defence-ai5）でCPU・Internet Offの8戦。
Inputはdefence-ai4保存版2 Outputだけ。準備の再実行は不要。実行セル・方策・重み・依存版は今回変更なし。
今回は対戦0であり、strict重みロード・実推論・Internet Offの保存版metadata照合・公式投稿は残る。

## 2026-09-24: defence-ai5保存版1は初期セルだけでオフライン検査未開始

回収したNotebookはコード1セルで、ASTはnumpy/pandas/os/kagglehub importとInputファイル一覧表示のみ。
Kaggleのstatusはcompleteだが、検査4セルは未収録、API出力0ファイル・対戦0。検査成功とは扱わない。
CPU・Internet Off・defence-ai4 Inputをmetadataで確認。ログには準備保存版2のbundleが見えている。
Notebook/metadata/log4原本と回収台帳をsubmission-offline/recovered/defence_ai5_v1_default_notebookへ保存。

次は既存defence-ai5へ検査Notebookをインポート、または初期セルを検査コード4セルに全置換。
現在のCPU・Internet Off・Inputを維持し、新規Save & Run Allを行う。準備版の再実行は不要。
方策・重み・ZIP・実行コードは変更せず、記録のみ更新。外部実行は開始していない。

## 2026-09-24: defence-ai5保存版2の実ZIPオフライン8戦を回収照合

submission_offline_20260923T152033Z_14d16c、8戦エラー0、1,233.439089秒（20分33秒）。
保存版metadataでCPU・Internet Off、defence-ai4 Inputを確認。原本summaryの保留状態は改変せず、
analysisでoffline_validation_passed_with_known_dependency_conflictsと判定した。
全4セルAST・準備manifest/freeze/wheel・helper/評価基盤/Agent/重み・ZIPのhashを照合。
実ZIPとローカルsubmissions/Desktopは同一。全試合SubmissionAgent.CpuPolicy、代替Agentなし。
行動最大2.538640秒、初回除外0.169574秒、最大RSS1,006,256,128 bytes（0.937 GiB）、CPU affinity4以下。
3秒/7.5 GiB制限内。既知のTensorFlow依存不整合2件は残り、pip check成功・主催環境完全再現とは扱わない。

BenchMark4戦3勝0敗1分、平均0.684376±0.063843 SE。H4は4敗、0.287055±0.012444 SE。
今回は動作検査であり、性能追試160戦と合算せず、強さや採用を再判定しない。敗戦の診断は残る。
H4は保持。次の候補は対H4敗戦診断と提出条件の最終整理。公式投稿は未実施。
bytecode除外69出力を回収し、ZIP1個は既存候補を参照、68原本＋Notebook/metadata/log4件を保存。
台帳と独立集計を実験recoveredへ保存、重みはGit対象外、署名URLは/tmpのみ。
準備・検査とも再実行不要。今回実行コード・方策・重み・依存の変更や新規実験開始はない。

## 2026-09-24: 対H4の4敗を診断し、即時の方策変更を見送る

直近4敗と過去追試の対H4 80戦を保存原本だけで比較した。
4敗は全てELIMINATION、戦闘機3〜4機が残り護衛対象機を喪失した形態。過去35敗も全て同決着で32敗は3〜4機残存。
Agent/重み/H4/評価器/ミッションのbytes、seed・初期配置を除く陣営別保存Manager設定は一致。初期配置の重複なし。
ただし環境はTensorFlowを含む19パッケージ追加・8変更・1削除。環境影響を除外しない。
CpuPolicyはstrictロード/evalだが確率的行動、全乱数は未固定。make-log=0で移動・標的選択の時系列がない。
4敗の形態までは特定できたが、具体的戦術原因やパッケージ変更の因果は断定できない。

過去80戦の非重複4戦区切り20組中2組も4敗だった。一方、過去赤青各40戦から各2戦を選ぶ608,400組で、
今回以下の平均は14,804組（2.43%）。環境影響のp値ではなく記述的再抽出割合であり、「偶然で問題なし」とも扱わない。
160戦追試と合算せず、方策・重み・H4基準を維持。次は固定乱数・時系列ログ付きの少数戦診断を準備する。
既存seedだけでは4敗を完全再現できないため、同条件2回の再現性検査から始める案を記録。診断Notebookは未作成。

解析スクリプト・全比較・提出前整理をexperiments/2026-09-24_h4-loss-diagnosisへ保存。
Kaggleオフライン動作確認済み候補ZIPとDesktopコピーは維持。初回行動最大2.539秒、3秒まで約0.461秒の余裕。
主催公開案内の開催期間・評価方式は再確認したが、SIGNATEキャンペーンは閲覧ツールで取得できず、
ログイン投稿可否・残枠・公式環境・レポート完了は未確認。外部投稿・新規対戦・学習は開始していない。

## 2026-09-24: 護衛と戦闘機の危険許容を調べる固定乱数・時系列診断を準備

ユーザーは、負ける前に戦闘機の危険をもう少し許容する余地を指摘した。
残存戦闘機数だけでは回避過剰・迎撃遅れ・標的選択不良を区別できないため、方策/報酬の即変更はせず診断する。
変更前の全回収・一次診断を782093fへ保存。固定ZIP・H4・重み・依存を維持して評価側の読取りのみ追加。
現Agentのuse_override_evasion=trueを確認し、MWS警報時の実decisionと護衛距離を記録する設計にした。
犠牲機数を増やすこと自体を目標にせず、護衛生存・スコアへの効果を後の独立多数戦で判断する。

h4_guard_diagnostics.ipynbと貼付4セルを生成。defence-ai5、CPU・Internet Off、Inputはdefence-ai4保存版2だけ。
実行済み環境復元3セルを再利用。seed24092401/24092402×赤青×2反復の8戦、最初のペア不一致ならそこで停止。
Python/NumPy/torch/シミュレータseed・PYTHONHASHSEEDを固定、元の確率的行動を維持する。
全物理機体・発射済みミサイル・MWS・行動/decisionと初期Manager/Factory・開始乱数状態を保存。
既知track UUIDを名前に変換した全trace等を比較し、時間/RSSだけ除外、浮動小数値は丸めない。
全体3時間・1戦10分・行動3秒/RSS7.5GiB・4CPUを維持。gzip逐次保存で128MiB/戦の非圧縮上限。

実gzipログ・UUID/乱数/行動非改変・wrapperの偽API・実ソース/ZIPからの4セル連結・8条件をローカルで確認。
trace不一致時2戦停止・実行失敗時1戦保持・期限不足0戦のfixture通過。本物のtorch/Ray/シミュレータは起動なし。
実APIの疎通・再現性・ログ量・時間影響はKaggle未確認。モデル変更・追加学習・公式投稿はしていない。

## 2026-09-25: 診断保存版3を回収し、CRS内部UUIDによる再現性の誤判定を修正

ユーザーの「エラー回収」に対応。変更前の診断準備を5037a61へ保存し、fetch_kernel.pyでdefence-ai5保存版3を回収。
CPU・Internet Off metadata、実Notebook AST、ソース/固定重み/ZIP/helper/環境を照合。
run=h4_trace_20260924T074141Z_9a0a3a。全体719.109秒、最初の2戦（seed24092401/Red/反復0,1）は対戦エラー0。
両方勝利・0.732、429step/430フレーム。行動最大2.882519秒、最大RSS988,254,208 bytes。
3秒まで約0.117秒の余裕で、他seed/陣営を含む全条件検査はまだ残る。

旧比較はtrace_sha256とinitial_state_sha256の差でreproducibility_failedとして停止した。
原本gzipのhash・bytes・全フレームを独立照合し、差9,088箇所は全てcrs.m/eと特定。
位置・速度・MWS/ミサイル/行動/標的・結果、開始乱数・Manager/Factory設定は一致した。
CRS内部UUIDはプロセスごとに変わる。既知track UUIDを名前にする処理だけでは不足していた。
trace_io.pyへCRS参照のmanager/entity組を初出順ラベルにする処理を追加。
ソート走査と持続する対応表で共有/区別/途中変更を保持し、座標参照以外の未知UUIDと全数値は厳密比較する。
全UUIDの一律削除や浮動小数値の許容誤差は導入せず、coordinate_ids.jsonに元ID対応を保存。

実430フレームの正規化後hash一致、参照共有/変更・物理値・行動・MWS/標的の変化検出を回帰テストへ追加。
RecorderのCRSを含むgzip出力、偽API wrapper、実ソース/ZIPからの4セル連結・8条件・異常停止/途中保存も通過。
ローカルで実torch/Ray/シミュレータは起動しない。原本statusを書き換えず2/8戦の実績を保持。
2勝は同一条件反復で、強さの独立標本にしない。護衛のための戦闘機危険許容の判断は診断待ち。
修正版Notebookを同defence-ai5へ全4セル置換、同Input/CPU/Internet Offで新規8戦を行う。
準備環境の再実行は不要。方策・重み・依存・提出ZIPは維持、外部実行・公式投稿は開始していない。
記録と原本はexperiments/2026-09-24_h4-trace/へ保存。修正版の実Kaggle完走は未確認。

## 2026-09-25: 診断保存版4の8戦を回収、再現性修正を確認し護衛配置の課題を記録

変更前のCRS修正・保存版3回収をea553ccへ保存。fetch_kernel.pyでdefence-ai5保存版4を回収。
run=h4_trace_20260924T155830Z_7bb3a2。CPU/Internet Off metadata、実Notebook全4セルAST、helper/評価基盤/
Agent/H4/固定重み/候補ZIP12ファイルとDesktopコピー、準備環境manifest/freezeを照合した。
8戦完走・エラー0、全体1825.121秒（30分25秒）、行動最大2.807819秒、RSS995,147,776 bytes（0.926804 GiB）。
全gzipを展開しbytes/hash/初期状態/設定/step/時刻を確認、4組とも全trace展開bytes・開始乱数・実時間以外の結果が一致。
原本statusはtrace_complete_pending_recoveryを保持し、独立analysisに回収照合済みを記録。
bytecode除外121出力、重複ZIPを既存候補参照として120原本＋Notebook/metadata/log4件を保存。署名URLは/tmpのみ。

全8戦4勝2敗2分、反復を除く4条件2勝1敗1分、記述平均0.572167。8独立標本とせず性能採否・SE比較・160戦合算に使わない。
敗戦seed24092401/Blueは957〜960秒に護衛喪失、戦闘機3機生存。敵RedF4は884/890秒に護衛向けミサイルを発射
（初出885/891秒の標的）。885秒の味方は護衛から205.6〜304.3 km、RedF4から142.3〜234.9 km離れ、警報0。
自軍5発の初出標的は敵F1/F2/F3のみでRedF4向け0。最後の味方警報区間は423〜429秒、以後生存3機の警報は観測されず。
全4条件で行動前MWSと直後decisionを照合し、回避上書きの切替はコード通り。死後decisionは集計しない。
距離は真値の3次元距離で認識/射程とは別。勝利条件にも遠く離れた状態の護衛向け攻撃があり、距離だけを因果と断定しない。
直前の回避だけを敗因とする根拠はなく、早期回避の影響と護衛配置/残存敵対応の問題を分けて調べる。
戦闘機の犠牲許容仮説は維持するが、犠牲増加そのものは目標にしない。追加比較前に既存Agent観測で可能な改善を絞る。

recover_complete.pyとdiagnose_recovered.pyは標準ライブラリのみ。全4条件で弾数を残弾減少と照合し、警報区間をサンプル数と照合。
result_v4.mdとdiagnosis_v4.jsonへ結果・限界を記録。診断Notebookは実行済み再現用とし再実行不要。
方策/重み/依存/ZIPは維持、既知TF依存不整合2件・公式未提出は継続。今回新規対戦/追加学習/投稿は開始していない。

## 2026-09-25: 護衛との距離拡大と射撃見送りを分離し、比較仮説を絞る

保存版4回収を8f60f0eへ保存し、4条件の反復0を標準ライブラリで再解析。124原本hashを照合。
敗戦seed24092401/Blueは180秒で全4機が護衛から100 km超、最初のMWS291秒より111秒前。
ただし勝利/引分条件も100 km超となり、距離だけを敗因や採用基準としない。
警報区間の距離変化はF1+2.52/F2−17.71/F3+1.38/F4+0.52 km。F2は回避中に護衛へ近づいていた。
429秒以降の生存3機は531行動中183回で正のtarget番号を選択したがFire=true 0・実発射0、最後の実発射413秒。
現行のaction mask/無効行動拒否から何らかの敵航跡の存在は示すが、RedF4認識や射程内だったとは断定しない。
射撃ゲートはisLaunchableAt・同時飛翔弾数・正規化距離/しきい値・射撃間隔。各判定値と対象番号の実IDが未保存。

現行実行コード/設定/通信設定で、自機1・他味方4のfriendに自軍護衛の位置/速度が入る設計を確認。
実friend配列と学習済み重みの情報利用は未検証。真値敵位置を方策入力へ追加しない。
距離差を自機/護衛の移動へ分解し、各stepと端点差の恒等式を検証。因果寄与や回避OFFの推定とは扱わない。
実軌跡の図/CSV/JSONとソースhashをexperiments/2026-09-25_h4-guard-hypothesisへ保存。実torch/Ray/シミュレータは起動なし。

次の主候補を通常時の1機帰投（護衛位置を共有情報から取得）とし、回避OFFは別条件にする。
Bの仮設定は最寄り機でも120 km超で帰投・90 km内で解除、担当固定/死亡再選出、MWS優先、turnのみ変更。
実装時の担当一意性・赤青座標・reset・欠損拒否が必要。既存4条件へのしきい値掃引はしない。
A/B/C×2seed×赤青×2反復の24診断戦を仕様案へ記録。各条件で実観測の標的対応・射撃ゲートを記録し、Aは保存版4との一致を検査。
旧H4中央2機守備の不採用（−3.45 SE）を踏まえ、守備強化が有利と先に決めず攻撃遅れも調べる。
4条件反復だけでは採用しない。未使用seedの両陣営多数戦・平均差2 SE・別相手への悪化確認が残る。
今回は仮説整理まで完了。候補Agent/Notebookは未実装、方策/重み/報酬/依存/ZIP/Notebookコードは変更なし。

## 2026-09-25: 1機帰投と回避OFFの候補を分けた24診断戦Notebookを実装

仮説整理を9eb2bd3へ保存してから着手。固定ZIPを保持し、子プロセス内adapterでA現行/B1機帰投/C回避OFFを切り替える。
Bは最寄り機でも護衛から120 km超で帰投開始、担当が90 km内で解除。担当撃墜時は再選出し、MWS時は既存回避を優先。
担当1機のturnのみを既存選択肢で上書き。自機MotionStateの水平座標を使い、pitch/target/他機/観測次元/重みを変えない。
仕様案の担当一貫性を、チームで共用するPolicy状態1つと、現在時刻の観測を持つ機体名順先頭Agentの共有情報で具体化。
各Agent独立選出を避け、呼出順に依存しない担当とする。真値の敵/味方位置を選出・操縦に追加しない。
帰投と行動保存の処理も既存Policy.stepの行動3秒計測内に入る。

makeObsは元の観測を返したまま読取りを追加。deployはASTで実式を値保存関数に包み、条件の評価順・短絡を維持する。
isLaunchableAt/calcRNorm/射撃間隔時刻取得等の呼出回数を増やさず、未評価条件は未評価として別gzipへ記録。
全戦闘機喪失後に護衛だけで継続する空行動も保存し、計測欠損とは区別する。
物理trace/観測traceは各128 MiB/戦の非圧縮上限、逐次保存。元ZIP/Agentファイル/評価器/重み/依存は維持。

guard_comparison.ipynbと貼付4セルを生成。A→B→C各8戦、2seed×赤青×2反復、全24戦・12組。
A8戦を保存版4の全物理trace/行動/設定/開始乱数/結果と照合してからB/Cへ進む。追加観測ログの同条件一致も検査。
全体3時間・1戦10分・行動3秒/7.5 GiB/最大4CPU、約90分見込み。24独立標本としてSE/採用判定に使わない。
defence-ai5、CPU・Internet Off、Inputはdefence-ai4保存版2 Outputだけ。準備環境の再実行は不要。

実deploy本体をスタブで実行し9ケースの結果・内部状態・API呼出列が計測前後で一致。
担当一意性/ヒステリシス/死亡/reset/MWS、赤青座標、観測不変、実gzip、Agent/Policy接続、実行wrapperを検証。
実Inputソース/ZIPから4セル連結・24条件fixture、A不一致1戦停止、観測反復不一致2戦停止、2戦目失敗1戦保持、予算不足0戦も通過。
実torch/Ray/ASRCAISim1はローカル起動なし。実API・Aの非干渉・候補効果はKaggle未確認。
変更・検証・残作業はexperiments/2026-09-25_guard-comparison/result.md。新規実対戦・学習・公式投稿は開始していない。


## 2026-09-26: 保存版5の24戦回収、回避上書きOFFを追試候補にする

実行前実装をbe85edbへ保存し、fetch_kernel.pyでdefence-ai5保存版5を回収。
guard_compare_20260925T094145Z_e8ae40、24戦エラー0、1時間20分37秒。
CPU・Internet Off metadata、実4セルAST、全helper/基盤/Agent/H4/重み/ZIP、準備環境manifest/freezeを照合。
A8戦は保存版4と一致。12反復組の物理・観測traceが展開bytesで一致。
全8,826 step・30,258自軍行動を対応付け、射撃条件/短絡・旋回モード・担当と行動変更を照合。
行動最大2.160984秒・RSS0.927498 GiB・最大4CPU。原本365出力から重複ZIPを参照とし、368件の原本hash台帳を保存。
原本status comparison_complete_pending_recoveryは保持し、別analysisへ照合完了を記録。署名URLは/tmpのみに保持。

反復除外の各4条件でA 2勝1敗1分/0.572167、B 2勝2敗/0.522701、C 3勝1敗/0.641427。
Cは戦闘機損失が4条件計2→8機、護衛喪失1回は同じ。402/Redは4機生存引分→1機生存勝利。
一方401/Blueは戦闘機損失1→2機で敗戦継続・スコア低下。犠牲許容仮説に整合するが、犠牲増加そのものを目標としない。
Cは強制回避上書きOFFであり、警報観測の削除や学習済み方策の回避禁止ではない。
4条件の探索なのでSE採否/24独立標本/既存160戦合算としない。Cは未使用seedで独立多数戦を行う候補として残す。

Bは774行動（反復除外387行動）でturn変更があり、帰投未発動ではない。担当/警報優先/120-90 km解除も照合。
旧敗戦は帰投しても護衛喪失、402/Blueは勝→負。現設定のBをそのまま採用しない。護衛戦術一般の否定には広げない。

Aの旧敗戦401/Blueの429秒以降は531行動、183要求全てRed/RedE。航跡/発射可/同時弾数条件を通り距離条件で全件見送り。
r_norm 0.80250〜2.35133、しきい値0〜0.5、超過幅最小0.43269。間隔は短絡未評価で、弾不足/間隔不足とは言えない。
同区間の敵航跡はRed/RedEだけで、護衛攻撃機Red/RedF4は判断ログに現れない。残存敵の捕捉・配置と接近の問題を区別する。
Fire指令と実発射には差があり別集計。実弾数は全機残弾差と照合し、指令を実発射成功と扱わない。

標準ライブラリのrecover.py/inspect_decisions.py/diagnose.pyで検証完了。実torch/Ray/ASRCローカル起動なし。
結果・限界・原本はexperiments/2026-09-25_guard-comparison/result.mdとdiagnosis_v5.json。
次は未使用seed・赤青均等でA/C比較を事前固定するNotebookを準備（未作成）。今回24戦・環境準備の再実行は不要。
固定Learner-50/重み/報酬/依存/ZIP/H4を維持。Cの組込みは追試後。既知TF依存不整合2件と公式未提出は継続。
今回新規実験・追加学習・投稿は開始していない。


## 2026-09-26: 回避上書きOFFの独立比較Notebookを準備

回収原本・診断を8632ee2へ保存して着手。evasion_confirmation.ipynbと貼付4セルを作成。
defence-ai5、CPU・Internet Off、Inputはdefence-ai4保存版2 Outputだけ、新規Save & Run All。
最初に保存版5のseed24092401×赤青×A/Cの4再現戦を全物理/観測trace・乱数・結果と照合。統計には含めない。
続いて未使用seed26092601〜26092620×赤青×A/Cの80戦、各案40戦。反復なし。seedごとに陣営順とA/C順を交互にする。
合計84戦、約4〜6時間目安、全体8時間・1戦10分。3秒/7.5 GiB/最大4CPU、試合ごと別プロセス・直列実行。
初期物理状態/開始乱数を同条件で一致確認し、設定差はAgent_0/use_override_evasionだけと確認。

主指標はseed内の赤青平均C−A差20個の平均と標本SE。赤青40標本を独立とは扱わない。
全戦完走・エラー0・再現4件・同条件40組検査を前提に、正の差2 SE以上なら改善候補、−2 SE以下なら悪化、間は保留。
片陣営の2 SE以上悪化、主SE=0、負の陣営差のSE=0も保留。途中成績による打切り採用やseed追加をしない。
護衛と戦闘機の損失も記述し、犠牲増加そのものを目標としない。前回探索/過去160戦との合算なし。

保存版5の実行helper7件をbytesのまま再使用。追加は順序制御・出力検査・統計。
新チェッカーは物理trace hash/初期設定/フレーム/終了時刻、観測と実行動/射撃ゲート/旋回モードを照合する。
summaryを各戦保存。anchor_mismatch/pair_mismatch/failedでは停止し、完了済み結果・原本を保持。判定はpending。
成功evasion_complete_pending_recovery、回収slug defence-ai5。原本照合・独立再集計前の自動採用なし。

標準ライブラリだけのverify_local.pyが通過。実A/C×赤青4戦ログ検査、実Inputで4セル84戦fixture、
再現不一致1戦/ペア不一致6戦/6戦目対戦失敗5戦保持/予算0戦/helper改変停止、全失敗のsummaryと保留判定を確認。
統計は独立数列で平均/SE/改善/悪化/不確実/陣営悪化/SE=0/欠損/NaN/重複拒否を検証。
Notebook/貼付4セル一致、元の復元セル2/3と7helperの同一性も確認。実torch/Ray/ASRC/NumPyのローカルロードなし。

実Kaggle84戦は未実行。実装と残作業はexperiments/2026-09-26_evasion-confirmation/result.md。
固定ZIP/重み/報酬/依存は維持。改善候補でもBenchMarkへの影響、提出組込み・オフライン再検査は別途必要。
既知TF依存不整合2件・公式未提出は継続。今回外部実行・追加学習・投稿は行っていない。


## 2026-09-27: 回避上書きOFFの独立比較84戦回収、悪化で不採用

実行前実装をc55956fへ保存。fetch_kernel.pyでdefence-ai5保存版6を取得し、同じ署名URL一覧から残出力を並列補完。
evasion_confirm_20260926T120911Z_cc2803、再現4＋本比較80の84戦エラー0、3時間2分51秒。
実4セルAST・全helper/Agent/H4/基盤/重み/ZIP、CPU Internet Off metadata、準備環境manifest/freezeを照合。
行動最大1.586802秒、RSS0.941982 GiB、最大4CPU。3秒/7.5 GiB制限は維持。
再現4戦は保存版5と物理/観測trace展開bytes・設定/乱数/結果が一致。本比較40組も初期状態/乱数一致、設定差は回避上書きのみ。
全26,720 step・83,746自軍行動を検査。1,149原出力の重複ZIP1件を既存候補参照とし、1,148原本＋Notebook/metadata/log4件＝1,152件hashを保存。
原本summary/analysisを改変せず、recovery_analysis.jsonへ独立再集計と照合完了を記録。署名URLは/tmpのみ。

本比較各40戦: A 17勝22敗1分、0.512582 ±0.043022 SE。C 7勝31敗2分、0.349771 ±0.025672 SE。
主指標は20seed内赤青平均の対応差C−A、−0.162810 ±0.045082 SE、差/SE −3.6114で事前の悪化基準を満たす。
Notebookの解析器とは別に得点の和/偏差平方和でSEと採否を検算し一致。再現4戦・前回探索・過去160戦を合算しない。
Red差−0.126349 ±0.075221（−1.68 SE）、Blue差−0.199272 ±0.064102（−3.11 SE）、Blue悪化フラグあり。
20seed中17でCが低下。40組のA勝→C負12に対しA負→C勝3。少数の改善例に依拠しない。

戦闘機損失16→101機、護衛喪失22→31回。一律に回避上書きをOFFにする案は不採用、現行A/固定ZIPを維持。
前回4条件で見えた改善は独立比較で再現せず。犠牲増加そのものを目標としない。
状況別の回避調整や護衛戦術一般まで否定した結果ではないが、それらは今回未実装・未検証。
現行22敗は全て護衛喪失、うち20敗で戦闘機3〜4機残存。次は保存済みログから残存敵捕捉・配置・射撃条件を分類する。
今回比較/準備環境の再実行は不要。新しい実験Notebookは未作成。

標準ライブラリのrecover.pyが完走。実torch/Ray/ASRCAISim1のローカル起動なし。
結果・原本・限界はexperiments/2026-09-26_evasion-confirmation/result.md。
Agent/重み/報酬/依存/ZIP/Desktopコピーは維持。既知TF依存不整合2件・公式未提出は継続。
今回新規対戦・追加学習・投稿は開始していない。


## 2026-09-27: 現行22敗を分類、失探と観測時の射撃見送りを分離

保存版6回収を062eeacへ保存して着手。原本1,152件のSHAを照合し、現行A本比較40戦のみを解析。
各試合の最初の護衛向け敵弾の発射者について、発射時刻以前の最後の行動観測を用いる。未来の観測を混ぜない。
22敗は全て発射直前に攻撃機の航跡なし・味方戦闘機MWSなし。9敗は発射前未観測、13敗は失探後57〜924秒（中央値261秒）。
17敗で航跡は敵護衛だけ、19敗で攻撃機への先行実発射0、発射直前にその敵へ向かう生存自軍弾0は全22敗。
最寄り護衛距離77.48〜270.64 km、中央値170.43 km。20敗で全戦闘機が100 km超。攻撃機との最寄り距離中央値133.24 km。
発射者F4が18敗/F1が2敗/F2,F3が各1敗。実行版H4ではF1/F4が外周経路担当で20/22を占めた。
これは真値名での診断であり、Policyへ敵番号や将来の攻撃者を与えてよいという意味ではない。

17勝中15勝と1分は該当敵弾なし。2勝は該当敵弾があり、同様に失探・警報なし・護衛から遠く、距離/失探だけで勝敗を断定しない。
13敗の最終観測時点では4敗に味方MWSがあり、早期回避の間接影響は未分離。一律回避OFFの不採用を維持。

過去に観測した攻撃機を選択したのは13敗中12敗、計286回。
距離見送り265/発射不可9/同時弾数2/間隔3/Fire指令7。実発射は3敗だけで、指令と実弾を区別。
shotThresholdは実行行動表で0〜0.5。距離見送りの20回・10敗は0.5で距離条件だけを通過する値、うち7敗は当該敵へ実発射0。
短絡して射撃間隔が未評価なので、追加20発/撃墜/勝利を保証しない。全40戦では682回（敗321/勝336/分25）で距離判定が変わり得る。

次の検証を、回避/移動/標的/間隔を維持して選択中標的のshotThresholdだけ0.5固定する少数戦比較に絞る。
敵種別の確実な判定を新しく仮定せず、全ての正のtargetが対象。真値名・将来の攻撃機で分岐しない。
seed26092604/26092606×赤青×現行/候補×2反復=16診断戦の仕様案。Blue2敗に距離見送り、Red2勝に悪化確認。
既存4条件は仮説選定済みなので性能採否に使わず、有望なら未使用seedへ。候補コード/Notebookは未実装。
共有航跡の記憶と再捕捉は別の構造変更候補。9敗の未観測敵を記憶だけで解決せず、失効/選出/解除/未知敵探索を先に定義する。

analyze.pyは標準ライブラリのみ、全時刻対応・初出発射区間・両陣営残弾差と実弾数・終端生存数を照合。
CSV/JSONとplot.pyによる図を保存。図はmatplotlibのみ、実torch/Ray/ASRC起動なし。
距離は真値の診断、射撃判定は実観測。初出標的と命中先を区別し、レーダー姿勢/探知判定未保存なので失探原因を断定しない。
結果と次の仕様はexperiments/2026-09-27_baseline-loss-diagnosis/result.md、comparison_plan.md。
今すぐKaggle再実行不要。方策/重み/報酬/依存/ZIPは維持。新規対戦/学習/公式投稿なし。

## 2026-09-27: 通常回避を維持する射撃しきい値16戦Notebookを準備

前段の敗因解析・仕様を439f3c2へ保存後、候補Dを実装。
元のtargetが正の場合だけshotThresholdを上限0.5（index 5）へ置換する。標的/移動/間隔/回避/観測/重み/LSTMは維持。
敵真値名・将来の攻撃者を条件に使わない。実験プロセスだけで適用し、固定ZIPとDesktopコピーは維持する。

既存seed26092604/26092606×赤青×A/D×2反復=16診断戦。
A8戦の全物理/観測trace・開始乱数・結果が保存版6に一致してからD8戦へ進む。
A/Dの初期状態/乱数/設定を一致確認、同条件反復8組を照合。失敗時も途中結果を保存し、その先を実行しない。
Fire指令/実発射/残弾/生存を分けて記録し、実発射数は両陣営の残弾差と照合。
Blue2敗の改善だけでなくRed2勝への悪影響も確認する。選定済み4条件なので記述だけ、SE/採否/過去成績との合算なし。

verify_local.py成功。全36行動組合せ、実deployの9分岐×A/D、通常回避維持、入力不変と乱数不使用、実A4戦ログを確認。
Dの1step検査用ログで正常変更を受理しturn改変を拒否。これは実D対戦ではない。
4セル16戦fixtureと6失敗経路、反復除外集計、Notebook/貼付セルの一致を確認。実torch/Ray/ASRCは起動していない。
環境復元2セルと計測/物理trace等6helperは既存版同一。実API・Aの実再現・Dの効果と所要時間はKaggle未確認。

次はshot_threshold_diagnostics.ipynbを既存defence-ai5へインポート。
CPU・Internet Off、Inputはdefence-ai4保存版2 Outputだけ、新しいSave & Run All。準備環境再実行不要。
約60〜90分目安、全体3時間・1戦10分、行動3秒/RSS7.5 GiB/最大4CPUを維持。
成功shot_complete_pending_recovery、出力shot_threshold_<実行ID>。実行後に原本/実行版を照合して回収する。
実装・検証記録はexperiments/2026-09-27_shot-threshold/result.md。
既知TensorFlow依存不整合2件・公式未提出は継続。今回新規対戦・学習・投稿は実行していない。

## 2026-09-27: 保存版7の初回行動タイムアウトを回収、二次エラーを修正

射撃診断の実行前状態を57dafd6へ保存。fetch_kernel.pyでdefence-ai5保存版7を回収。
現行Aは3戦完走し旧保存版6の物理/観測ログ展開bytesと一致。4戦目A_26092604_Blue_1で初回Blue行動が3.000495071秒に達して停止。
全体771.805秒、エラー1、候補Dは0戦。最初のPolicyが戻る前で、環境step0・判断ログ0、RSS939,098,112 bytes。
完走3戦の初回は2.020579/1.857582/1.965323秒。同条件Blue反復の初期状態・設定・乱数は一致した。
実Notebook/全helper/配布ソース/Agent/H4/重み/環境を照合し112原本SHAを保存。summary/analysisはfailed/pendingのまま保持。

src/fight.pyのstep_fowardはTimeoutErrorを捕捉して代替乱数行動を返す。その行動に診断記録がないためbegin_deployでKeyErrorが続発。
モデル構築/重みロード/推論のどこが遅れたか、ホスト負荷が関与したかは現ログでは未確定。射撃候補の性能判断はしない。
既存オフライン8戦/独立160戦の結果を撤回する事象ではないが、初回3秒以内の安定性は追加確認が必要。

action_timing.pyとcompare_validate.pyを修正し、元のTimeoutError traceback・チーム・呼出番号・実時間/CPU時間を保存。
TimeoutErrorをRuntimeErrorで再送出して代替行動を防ぎ、既存の無効試合処理を通す。評価器が戻ってもwrapperは不完了で終了。
check_outputsでも行動例外を拒否。3秒制限/初回ロード計測/重み/戦術/固定ZIPは維持、自動再試行・予熱なし。
初回遅延そのものは未解消。正常時の行動を変えず、再発時の処理位置を把握する修正である。

verify_timeout.pyは実step_fowardの旧代替行動経路を軽量再現し、修正版の抽選0回・元例外保存・実wrapper.mainの不完了保存を確認。
verify_local.pyも成功し、9deploy分岐×A/D、実4戦ログ、4セル16戦fixture、6失敗経路を再確認。実torch/Ray/ASRCは未起動。
修正版shot_threshold_diagnostics.ipynbはdiagnostic_revision=2。実Kaggle未検証。
次は既存defence-ai5へ再インポート、CPU・Internet Off、Inputはdefence-ai4保存版2 Outputだけ、新規Save & Run Allで16戦を最初から。
約60〜90分・上限3時間。再発したら元のtraceback/CPU時間を回収し初回遅延を絞る。準備環境再実行不要。
詳細はexperiments/2026-09-27_shot-threshold/error_result.md。既知依存不整合2件・公式未提出は継続。

## 2026-09-28: 保存版8の射撃診断16戦回収、上限固定Dを採用せずGPU案も検討

保存版7回収・revision 2の状態をf5b1344へ保存。fetch_kernel.pyでdefence-ai5保存版8を回収。
16戦完走、エラー0、3156.896秒。行動最大2.426585秒、RSS995,291,136 bytes、最大4CPU、Internet Off。
実Notebook/全helper/配布ソース/Agent/H4/重み/環境/ZIPを照合、270原本SHAを保存。
A8戦の旧保存版6物理/観測ログ一致、反復8組とA/D初期条件8組一致。全4,796 step/16,502自軍行動を検査。
行動例外なし。今回は時間超過がなかったが保存版7の初回遅延の原因/恒久解消を証明しない。

反復を除く4条件でA 2勝2敗・平均0.530161505、D 1勝3敗・0.409631410。
Fire指令37→50、実発射33→44、生存機終端残弾39→27、戦闘機損失3→3、護衛喪失2→3。しきい値変更1,343回。
旧2敗は敗戦のまま、26092604/Redが勝→負。既存選定条件なのでSE/一般性能差の確定/過去試合との合算なし。
Notebookと別に原本から記述値を再集計し一致。原本summary/analysisは変更せず回収結果を別保存。

追加ログ診断で26092604/Redの戦闘機への射撃6→15発、敵護衛へ3→0発。
Dは護衛攻撃直前に生存機の残弾0、攻撃者BlueF3へ先行5発も護衛喪失。弾切れ単独の因果は断定しない。
元のBlue2敗では候補でも攻撃機の航跡/MWSなし。26092606/Blueは攻撃者への先行実弾0→1になったが敗戦が継続。
全標的に上限0.5固定するDは採用せず、現行/固定ZIPを維持。今回16戦と準備環境の再実行は不要。
回収はrecover_complete.py、追加診断はdiagnose_complete.py。標準ライブラリのみ、実Ray/torch/ASRC未起動。
詳細はexperiments/2026-09-27_shot-threshold/complete_result.md。

ユーザー指定「GPUが必要な案も提案して大丈夫です」を反映。CPUのみの候補探索に限定しない。
次の第一候補はH4を混ぜるGPU追加学習。現行206学習試合はInitial79/自己対戦127で、H4接続は未実装。
同じLearner-50出発点・同GPU時間の現行相手構成を対照にし、報酬変更と同時に混ぜない。
現行報酬定義SHAは実GPU記録と一致。pAlive=0.2は終了時の帰還可能生存機への点で、毎stepの生存報酬ではない。
環境outcomeには勝者±1もあり、勝敗を学習していないとは言わない。報酬寄与を記録後、必要なら別のGPU報酬比較。
次案はnext_plan.md。新Notebook/学習は未実行。未使用seedのCPU評価・初回時間安定性は引き続き必要。

## 2026-09-28: Learner-50からH4混合GPU学習へ接続する短時間Notebookを準備

保存版8回収とGPU方針を62180c4へ保存後、gpu_h4_smoke.ipynbと貼付4セルを作成。
固定H4をHandyRLのModelWrapper経由で呼ぶ外部方策として追加。機体・試合ごとに状態を分離し、元のH4判断を維持する。
Learner-50は既知SHAの重みだけを初期値とする。optimizer/replayを含む完全再開ではない。
モデル/観測/行動表/報酬、2ワーカー/バッチ4/更新周期4は元のGPU疎通と同じ。

元のMatchMakerを継承してAgent割当だけを変更。先頭6カードはH4/Initial/自己対戦を両陣営で通し、以後H4半分・残りは元の選択。
疎通専用で、長時間性能比較の条件とはしない。対照学習と陣営配分・GPU時間・独立CPU評価は回収後に固定する。
最初にCPUで両陣営1試合ずつ完走し、H4全行動を元Policyと照合。これは提出の3秒検査ではない。
通過後に2 epochのGPU学習。初期ロードを厳密化し、開始時Learner-0とLearner-50の全テンソル一致も終了後に照合する。
学習中Learner4機以外の観測/行動/hidden等を経験データから除外したことを全生成試合で確認。
H4両陣営/Initial/自己対戦の試合生成、有限loss/重み、実更新と重み変化を確認して成功とする。
NumPy配列を含む護衛初期位置はログ保存時だけPython型へ変換し、実際の対戦カードを変えない。

verify_local.py成功。元H4との120行動一致・状態分離、元setAgent本体を含む30カード、実ModelWrapper/Generator本体のスタブ4試合を検査。
学習対象外データ除外、厳密ロード強制と欠落キー拒否、相手構成不足の拒否、NumPy初期位置のJSON保存を確認。
4セルfixtureで実重みSHA/入力選択/設定/期限/CPU・GPU呼出順/失敗保存/貼付セル一致を検査。許容差分を戻した設定は旧GPU疎通と完全一致。
PyYAML6.0.3は/tmpの検証専用先へ導入。評価依存とvenvは変更せず、実torch/Ray/ASRCはローカル未起動。

Kaggle APIでDataset保存版1、defence-ai保存版30、defence-ai2保存版4を確認。配布wheel/元ソース46ファイルは既存manifestで照合する。
次は新規Notebook（推奨名defence-ai6）、GPU T4・Internet On。Inputはsimulator Dataset、defence-ai保存版30 Output、defence-ai2保存版4 Output。
過去の準備Notebook再実行不要。新しいSave & Run All。目安60〜90分、全体3時間、接続各10分、学習内部30分/外側45分。
成功passed_pending_recovery、出力gpu_h4_smoke_<実行ID>。失敗時のログ/設定/途中重みを保存、自動再試行なし。
実シミュレータAPI/Factory登録/対戦/更新はKaggle未確認。GPU枠は実行時に画面確認。今回アップロード・実学習・公式投稿は行っていない。
固定提出ZIPを維持。疎通で強さ・提出互換性は確定せず、CPU独立評価と初回3秒の安定性確認は残る。
詳細はexperiments/2026-09-28_h4-gpu-smoke/result.md、実行条件は同plan.md。

## 2026-09-28: defence-ai6保存版2のBlue環境生成エラー回収、seed型を修正

GPU疎通の実行前状態を1fa857aへ保存。fetch_kernel.pyで保存版2を回収。
環境構築/torch2.7.0・Ray2.46.0/CUDA backward/pip checkは成功。Notebookログ末尾295.906秒。
BlueのEnvironment生成が0.125秒で失敗、対戦完走0・Red未実行・GPU学習未開始。
実Notebook4セル、全57ソース、初期Learner-50を照合。74原本のSHA台帳を保存し、原本failedを維持。
メタデータlastRunTimeは古い9月25日。実行ID/保存版/内容/hashで今回の実行を特定した。

preflightがManager.seedを指定すると、HandyRL環境のoverriderがnljsonラッパーへworker_indexを直接加算してTypeError。
SimulationManagerがRuntimeError: std::exceptionへ変換。H4対戦/モデルロードより前で、性能結果として扱わない。
固定ソース照合後の一時コピーで、nljson値は()でPython値へ展開してから元のworker+1024*vector加算を行う。
Python整数とseed未指定は従来通り。変更前後SHAを記録、対象式が不一致なら停止。配布原本は変更しない。
preflightへ実simulator_seedの照合と処理段階の記録を追加。id0ではBlue26092802/Red26092803を期待する。

回収した実Environment.__init__の旧TypeErrorをスタブで再現し、修正版18条件のseed/worker/vector/元overrider/入力不変を確認。
元H4の120行動、実Generatorスタブ4試合、30カード、学習除外/厳密ロード/4セルfixture/失敗保存の既存検証も成功。
実torch/Ray/ASRCはローカル未起動。修正版GPU接続と完走はKaggle再確認が必要。

gpu_h4_smoke.ipynbと貼付4セルをrevision 2へ更新。既存defence-ai6へ再インポート、同じInput3点・GPU T4・Internet Onで新規Save & Run All。
目安60〜90分・全体3時間、両陣営接続後に2 epoch。過去の準備Notebook再実行不要。
H4/モデル/報酬/初期重み/固定ZIPは維持。強さ・CPU制限・初回3秒の安定性は未確認のまま。
詳細はexperiments/2026-09-28_h4-gpu-smoke/error_result.md。

## 2026-09-28: defence-ai6保存版3の学習初期化エラー回収、各プロセスのH4登録呼出を修正

変更前を7ed23bfへ保存。fetch_kernel.pyで保存版3を回収。summary582.004秒、Notebookログ末尾600.584秒。
Blue492 step/182.465秒・Red378 step/115.609秒で接続試験完走、元H4との全891+755=1,646行動一致。
初期重み厳密ロードと実seedを確認。接続2試合はCPU性能/3秒の検証に数えず、過去独立評価と合算しない。
実Notebook/57ソース/初期重みを照合、79原本SHAを保存。GPU T4・Internet On、環境チェック/pip check成功。

Ray起動後、Learner.__init__→make_env→_policySetup→dummyEnv.resetのstd::exceptionでActorDiedError。
更新0・保存重み0。actor stderrはOutputになく、C++例外の詳細は断定できない。
コードではadditionalInitializerを設定してもEnvironment/GymManager経路が呼ばず、H4 Factory登録が別Rayプロセスで実行されない。
旧preflightだけは直接register()を呼ぶので成功していた。学習データ検査の導入も同じregisterに依存する。

revision 3で原本SHA照合後の一時Environmentコピーにinitializer呼出を追加。各プロセスでGym/dummy環境より先に登録する。
preflightの直接呼出を除き同じ経路を通す。seed修正・H4本体・報酬・初期重み・固定ZIPは維持。
process_initializationへ登録記録、終了時ray_logsへactor stdout/stderrとrayletログを保存。ログ保存失敗で元例外を隠さない。

回収した実Environment.__init__を独立Pythonプロセス6条件で検査し、旧actorの登録漏れ・修正後の順序・登録例外伝播を確認。
実launcherの学習初期化失敗でshutdown/actorログ保存を確認。seed18条件/元H4の120行動/実Generatorスタブ4試合/30カード/4セルfixture等も成功。
実torch/Ray/ASRCはローカル未起動。登録漏れの修正は確認したが、実GPU更新までの完走・他原因の有無はKaggle再検証が必要。
既存defence-ai6へrevision 3を再インポート、同じ3Input・GPU T4・Internet Onで新規Save & Run All。
目安60〜90分・上限3時間、過去の準備Notebook再実行不要。詳細はexperiments/2026-09-28_h4-gpu-smoke/training_error_result.md。

## 2026-09-28: defence-ai6保存版4でH4混合GPU疎通成功、同時間対照学習の準備へ

revision 3実行前を36dae11へ保存。fetch_kernel.pyで保存版4を回収し、recover_complete.pyで独立照合。
2 epoch・2,018更新・全12 loss有限、学習14戦（H4 6/Initial 3/自己対戦5）＋接続2戦、致命的エラー0。
全体1,982.623秒。3プロセスのH4登録、14試合9,049 stepの学習対象除外、元H4との全1,646行動一致を確認。
接続試験の結果/初期カード/seed/行動数は保存版3と一致。登録処理の修正が実学習まで通過した。

Kaggleで開始Learner-0と固定Learner-50の全テンソル一致、最終重みの有限値/CPUロード/変化を確認。
ローカルでは315格納ブロックの初期一致・273ブロックの更新・latestと最終の格納bytes一致を追加照合。
最終Learner-2 SHAは22e207b053ac7f38b0a89834ad987cd287ecdaf4f9cd03383aa69c9417603630。
Learner-50から追加2 epochの新規実行であり、以前の短時間Learner-2とは別物。
実Notebook4セル/57ソース/設定/初期重みを照合、TensorBoard/CSV/auditを独立集計。原本133件のSHAと保存先を記録。
7重みはcheckpoints以下へ保存、Git対象外。原本summaryはpassed_pending_recoveryを維持し別回収記録をrecovered_passedにした。
実torch/Ray/ASRC/TensorFlowはローカル未起動。署名URLキャッシュは/tmpのみ。

evaluation stats=Nan(0)は評価試合0件の表示で、loss/重みのNaNではない。1層LSTMのdropout警告は継続、モデル変更は行わない。
学習中の探索・重み変更・疎通用カードなので勝敗を最終重みの強さに換算せず、CPU独立評価とも合算しない。
固定Learner-50と提出ZIPを維持。新重みの性能・CPU3秒/7.5 GiB/オフライン・初回時間安定性は未確認。

今回の疎通と準備環境は再実行不要。次は両条件を元のLearner-50から始める同GPU時間のH4混合/既存相手比較を準備。
疎通の先頭6カードと性能比較条件を分け、陣営/乱数/時間/保存重み選定を固定、報酬/モデル/観測/行動を揃える。
同時間でも試合数が異なるので相手別生成数・更新数を記録。学習後は未使用seed・赤青でH4/BenchMarkへCPU独立評価。
比較Notebookは未作成、長時間学習未開始。詳細はexperiments/2026-09-28_h4-gpu-smoke/complete_result.md。


## 2026-09-28: 元Learner-50から各3時間の既存相手/H4混合GPU比較を準備

変更前の回収済み状態を0919164へ保存。Dataset保存版1・defence-ai6保存版4をAPIで確認。
新規defence-ai7用gpu_h4_comparison.ipynbと貼付4セルを作成。Inputはsimulator Datasetと成功したdefence-ai6保存版4 Outputだけ。
入力の57ソース・wheel・元Learner-50をSHA照合し、成功済み環境/登録/学習除外処理に6つの比較helperを追加。

両条件とも元Learner-50からoptimizer/replayを新規作成。Aは既存の相手選択、Bは4カード中0,1をH4、2,3を既存選択。
従来のBlue固定は両条件とも赤青交替へ揃える。疎通専用の先頭6カードは使わない。
同じカード番号の配置・機体性能を揃え、乱数を復元して他処理へ干渉させない。モデル/報酬/観測/行動/更新設定は維持。
開始seed26092810、カードseedは番号を加算。非同期学習の順序やGPUまで完全再現する保証はない。

CPU接続2試合後にA→Bを各3時間。更新区切りによる各15分以内の超過を記録、差5分超は比較条件の再確認フラグ。
外側上限は各3時間20分、全体8時間、目安6時間半〜7時間半。次の条件の時間が足りなければ停止、短縮学習しない。
初期値/更新/有限値/全生成試合/登録/共通初期条件を検査し、正常時間終了時の最後の番号付き重みを選ぶ。

配布wheelの実MatchMaker本体を使う160カードで赤青・H4割合・過去重み・配置/性能・乱数復元を確認。
成功済み設定との差分制限、4セルfixture、時間未達/不正カード/配置不一致/学習失敗/時間不足/不正Inputの拒否を確認。
Input別名の探索漏れをfixtureで発見し、実体ディレクトリ名の照合へ修正。
実launcher関数をスタブ実行し、各actorの初期化呼出・Python/NumPy/torch開始seed・別クラスタ・失敗時ログ保存を確認。
実torch/Ray/ASRCはローカル未起動。GPUの2条件完走は未確認。

固定Learner-50と提出ZIPは維持。勝敗/更新数の違いだけで強さを判定しない。
回収後に最後の重み2つと固定Learner-50をH4/BenchMark・赤青・未使用seedでCPU独立評価する。CPU比較Notebookは未作成。
単一学習seedなので手法全般の優位まで主張しない。詳細はexperiments/2026-09-28_h4-gpu-comparison/result.md。


## 2026-09-29: defence-ai7保存版1を回収、A完了・BのNaNで比較は保留

回収前に実行準備を5da31edへ保存。fetch_kernel.pyで保存版1を回収し、recover_run.pyで独立照合。
A_controlは26 epoch・17,580更新・110試合（Initial44/自己対戦66）、学習経過10,890.9秒で正常終了。
最終Learner-26 SHA e0218208c09383d53b2b5145a6df14faf7497f704915309b862a462f0d4ac0d8、Kaggle CPUロード/有限値検査成功。
B_h4は最後の保存30 epoch・記録更新16,714、学習経過の最終記録10,235.5秒。CSV132試合（H4 66/Initial24/自己対戦42）。
監査記録は133件で、Learner Blue対H4の382 stepの1件がCSV未反映。成功試合へ水増ししない。
途中Learner-30 SHA 3f204ad0030c5f0d17746923dce4e066d43d1e9bda932ee0c1dd43f22f1bbd75、診断用として保存。
全体23,538.485秒（6時間32分18秒）、原本summaryはfailedを維持。

Bのcompute_loss→get_action_dist→Categoricalで正規化logitsがNaN、TrainerスレッドのValueErrorが記録された。
評価0件の表示Nan(0)とは別の実異常。保存済みloss180件が有限でも、異常が起きた更新の正常性は証明できない。
親側update_queue.getに例外通知/タイムアウトがなく、時間判定も更新後なので待ち続け、外側3時間20分制限で終了。
Bのactor詳細ray_logsとcheckpoint_checkは欠損。NaNの最初の発生箇所はbatch/勾配/optimizer等が未保存で確定できない。

実Notebook/全63ソース/設定/初期値/共通110カードの配置・機体性能一致、TensorBoard/CSV/auditを独立照合。
接続2試合の元H4全2,281行動一致、各arm3プロセス登録、全監査で学習対象除外を確認。
全491原本のSHA台帳と67重みを保存。63個のLearner重みは315テンソル、4個の固定Policy重みは空state_dict。
限定メタデータ読取りとNumPyの格納値検査で全保存Learner重みが有限、初期315ブロック一致、最終各273ブロック変化。
NaN注入コピー検出/任意pickle global拒否を確認。実torch/Ray/ASRC/TensorFlowはローカル未起動。
この格納値検査はBのCPUロードや正常時間終了を代替しない。API lastRunTimeが古いため実行版/内容/hashで新しさを確認。

全体比較は未完了として保留、B途中重みを同時間条件に換算しない。Aの成功結果は保存し、固定Learner-50/提出ZIPは維持。
次は入力/合法行動/方策出力/loss/勾配/更新前後を記録する診断、スレッド異常の親への伝播、強制停止時のログ回収を実装する。
報酬や学習率を推測で変更せず、NaNを0埋めしない。修正版Notebook未作成、今の長時間Notebookをそのまま再実行しない。
原因修正が学習条件を変える場合はA/Bを揃え直す。CPU独立比較はそれ以降。
詳細はexperiments/2026-09-28_h4-gpu-comparison/error_result.md。


## 2026-09-29: Bの数値異常診断・スレッド例外伝播・停止時ログ保存を準備

回収済み状態を6c03b90へ保存。成功済みAは保持し、元Learner-50からBのみを診断するNotebookを作成。
報酬/学習率/モデル/対戦カードは維持。20,000更新を目標に、内部4時間・外側4時間20分・全体5時間30分へ診断予算を設定。
検査負荷と非同期順序の変化を伴うため、同時間性能比較や完全な実行再現には数えない。

SHA照合後の一時train.pyへbatch/隠れ状態/主要層/方策/loss/clip前後勾配/norm/更新後パラメータ・optimizerの検査を追加。
正常なマスクの−∞を許容し、NaN/正の∞/全カテゴリ無効を区別。直前重み/optimizer/乱数と失敗batch等を保存する。
NaNの0置換、学習率の推測変更、失敗batchのスキップは行わない。
スレッド例外を更新queue待ちとLearner.isRunningへ伝え、親が待ち続ける経路を修正。
ホストも完成した異常ファイルを監視し、Rayログを30秒ごとと停止前後に保存。保存失敗時も例外通知を維持する。

ローカルではNumPy Tensor代用で数値判定、実修正関数を抽出したスレッド/queue/親への伝播、保存失敗を検証。
実子プロセスの異常時停止とタイムアウトでログ保持を確認。4セルfixtureでBだけの実行/設定差/順序/予算/失敗保存/Input照合を確認。
実torch/Ray/ASRCはローカル未起動。実CUDAの正常更新一致・故障注入10条件はNotebookで最初に実行し、成功しなければ学習へ進めない。
実CUDAテスト/長時間診断はKaggle未実行。NaNの根本原因は未確定のまま。

APIでDataset保存版1・defence-ai6保存版4を再確認。既存defence-ai7へgpu_h4_diagnostics.ipynbをインポート、同じInput2点・T4/Internet On。
目安3〜5時間、全体上限5時間30分。Aと準備Notebookの再実行不要。failedでもOutputを回収する。
非再現はcompleted_without_reproduction、時間内目標未達はdiagnostic_budget_exhaustedと記録し、完治や性能改善にしない。
固定Learner-50/ZIP維持。次は診断の回収・失敗bundle解析。詳細はexperiments/2026-09-29_h4-numeric-diagnostics/result.md。


## 2026-09-29: defence-ai7保存版2を回収、NaN非再現・診断更新目標未達

実行前を47bb852へ保存。fetch_kernel.pyで保存版2を回収しrecover_diagnostic.pyで独立照合。
CUDA故障注入10条件（正常更新一致＋意図的異常9件）が通過。9件のselftest failure/bundleを本学習の失敗に数えない。
本学習はNaN非再現・致命的エラー0、174試合（H4 88/自己対戦50/Initial36）、赤青87ずつ。
174監査・80,263 stepがCSVと一致、学習対象除外と3プロセス登録を確認。接続2戦の元H4全2,281行動一致。
42 epoch・保存重み19,159更新、252 loss有限。内部経過14,558.5秒で正常時間終了、全体15,290.054秒。
診断目標20,000更新へ841不足し、原本diagnostic_budget_exhaustedを維持。終了待ちのprogressは19,443更新だが、その重みは未保存。
最終Learner-42 SHA 22da0d2b3ae24da6206f4658d2fbee7e3c94a082070be770ede5a014eeff1a33、Kaggle CPUロード/有限値/更新確認成功。

実Notebook/70ソース/学習パッチ/設定/初期値/配布wheelハッシュ、TensorBoard/CSV/auditを独立照合。
416原本のSHA台帳、49重み＋故障注入9bundleを保存。actorログ24件、保存エラー0。
初期315格納ブロック一致、最終273ブロック変化、全保存Learner重みの格納値有限をローカルで補助確認。
実torch/Ray/ASRC/TensorFlowはローカル未起動。API lastRunTimeが古いため実行版/ID/内容/hashで確認。

診断負荷と非同期処理順の変化があり、前回の最後の記録16,714更新を超えたことだけで同じ失敗条件を通過したとは言えない。
実失敗batchは得られずNaNの根本原因は未確定。今後の学習でも診断/異常停止を維持。
841更新を埋める目的だけのGPU再実行は今は準備しない。次は基準Learner-50・A Learner-26・今回B Learner-42のCPU評価を準備。
A約3時間/B診断付き約4時間なので、固定候補の性能比較とし、混合学習手法の同時間効果を確定しない。
CPUスモーク/性能/提出制限は未確認、Notebook未作成。固定Learner-50と提出ZIPを維持。
詳細はexperiments/2026-09-29_h4-numeric-diagnostics/diagnostic_result.md、次の設計は同next_plan.md。


## 2026-09-29: 固定L50/A26/B42のCPU比較Notebookを準備

変更前をf4e87abへ保存。成功したA26とB42を固定候補として、現行Learner-50とのCPU比較を実装。
A/Bは同Notebookの別保存版に分かれるため、回収済み原本からSHA/来歴付き3重み入力ZIP（約12 MB）を作成。
Private Datasetへ追加し、defence-ai4保存版2 Outputのオフライン環境と併用する。APIで同保存版2を当日再確認。
推奨名defence-ai8、CPU・Internet Off、新しいSave & Run All。Kaggle実行/アップロードは未実施。

疎通12戦を全通過後、新規seed10個×赤青×H4/BenchMark×3候補の120戦、全体上限8時間。
過去の計測variant Aを全候補に使用、同じ作業Agentのmodel.pth/checkpoint.jsonだけを交換する。
全ソース/設定/重みSHA、初期乱数/配置/設定44組を検査。3秒/7.5 GiB、初回ロードを含む計測、タイムアウト即停止を維持。
H4のA−現行/B−現行を主比較とし、赤青平均のseed単位10個で対応差とSEを計算。BenchMark/陣営別悪化を確認。
疎通を性能から除外し、欠損/重複/NaN/エラーを採用根拠にしない。改善2 SE以上でも回収照合と独立追試が必要。
A約3時間/B診断付き約4時間のためH4混合手法の同時間効果の断定はしない。

ZIP/展開Input照合、原本ログ、4セル132戦fixture、8失敗停止経路、対応SE/不正結果ゲート、生成物一致の軽量検証成功。
実torch/Ray/ASRC/TensorFlowはローカル未起動、新しい重みのCPU実対戦/提出制限はKaggle未確認。
GPUのNaN原因は未確定。固定Learner-50/提出ZIP維持。詳細はexperiments/2026-09-29_cpu-weight-comparison/result.md。


## 2026-09-29: defence-ai8保存版2の発射記録欠落を回収、33戦引継ぎを準備

回収前9ad2ce2、回収保存01cead5。全586ファイル/100,122,889 bytesの原本SHA台帳を保存。
実Notebook、helper/評価ソース/3重み/提出ZIP、全33成功ログと11初期条件組を照合した。
summaryはfailed/完了33/error_matches1、疎通12戦＋本評価21戦の検査が通過。34戦目も対戦自体は正常終了。
34戦の最大自軍行動2.747840秒、最大RSS約0.94 GiB、行動例外0。性能の採否には使わず元failedを維持する。

失敗はBenchMark/Blue/B42/seed26092911の対戦後チェック。218→219秒にBlueF1残弾4→3・墜落、発射ログ0。
旧記録はobservables.hasLaunchedを参照。Asset.kill/Missile.killが発射情報を観測dictから消すため、記録前に破壊された弾を落とせる。
記録を公開メンバーhasLaunched/launchedTへ変更し、残弾消費と記録発射数の厳密な等号検査は維持する。
元実行では破壊後の公開メンバーは未保存のため、同カード再対戦で欠落1発の記録と挙動一致を確認する。

再開用cpu_weight_resume.ipynbを作成。新規defence-ai9、CPU・Internet Off。
Inputは元の3重みDataset＋defence-ai4保存版2 Output＋defence-ai8保存版2 Output。ZIP/Dataset再作成不要。
前回Outputの固定SHA574件（pyc12除外）、実33戦、11組を再検査後に引継ぐ。失敗34戦目の元結果は集計へ混ぜない。
先頭で同カードを再実行し、初期条件・全行動/機体状態/判断/勝敗・旧ミサイル記録の一致と破壊済み1発の追加を要求する。
一致後に続行、残り99戦を含む元の132戦を完成させる。成績の重複/欠損/途中停止を成功扱いしない。

前回の132戦5〜7時間見積りは短すぎ、実測ペースは約9時間以上に相当。全戦やり直しを避け、残り99戦を目安6〜8時間・上限8時間で実行。
破壊時観測消去のRecorder代用、実失敗ログ、仮想注入での修正検査、実33戦再検査、4セル99対戦fixtureと失敗ゲートが通過。
仮想注入ログは一時テスト用で、原本修復・実測成功には使わない。実torch/Ray/ASRC/TensorFlowはローカル未起動。
実Kaggle修正確認/残り対戦は未実行。モデル・戦術・3秒/7.5 GiB・採否基準・固定提出ZIPを維持する。
詳細はexperiments/2026-09-29_cpu-weight-comparison/error_result.md、同cpu-weight-resume/result.md。


## 2026-09-29: defence-ai9保存版1の準備Input誤選択を修正

変更前6cb826e。fetch_kernel.pyで保存版1の44原本（9,246,263 bytes）と実Notebook/ログ/metadataを回収。
4セルが変更前と一致、summaryはfailed/matches0/error_matches0。環境復元・33戦引継ぎ・再対戦は未開始。
コピーされたpayload全体とB42重みがdefence-ai8保存版2の実行済みpayloadと一致し、誤選択を特定した。
旧選択条件はコピーされたbundle_manifestも通し、列挙順の先頭を採ったため、展開済みSubmissionAgentでFileExistsErrorとなった。
既存の保護を解除せず、runtime.tar.gz/提出ZIP存在、目録一致、SubmissionAgent/CpuCheckpoint不在を要求する選択器へ変更。
候補が一意でなければ理由付きで停止。選択先/除外理由をコピー前にsummaryへ保存する。既存のファイル/ZIP/runtime SHA検査は維持。
APIでdefence-ai4に本来のbundle_manifest/runtime.tar.gzが各1つあることを確認した。

旧セルでdefence-ai8を先に返すと同じFileExistsErrorを再現。修正版はどちらの探索順でも正しい準備環境を選ぶ。
欠損/展開済みAgent/候補重複の拒否、実33戦再検査、4セル99戦fixture、再現/異常停止ゲートの軽量検証成功。
実torch/Ray/ASRC/TensorFlowはローカル未起動。実Kaggle再実行、ミサイル記録修正の同カード確認はまだ未実施。
Notebookをrevision 3へ更新。既存defence-ai9へ再インポートし、同じInput3点/CPU/Internet Offで新しいSave & Run All。
新規NotebookやDataset再作成は不要。33戦引継ぎ＋残り99戦、6〜8時間目安/8時間上限、固定ZIP維持。
詳細はexperiments/2026-09-29_cpu-weight-resume/input_error_result.md。

## 2026-09-30: defence-ai9保存版2の81戦回収と初回行動タイムアウトの分離診断

fetch_kernel.pyの取得関数で保存版2の全1,333出力/実Notebook/metadata/logを回収。回収状態をbff2a30で保存。
81戦（旧33＋新48、疎通12＋本評価69）と27組を再検査。準備Input誤選択は解消。
以前の発射記録失敗カードは750フレームの行動/機体/判断/勝敗一致、破壊済み1発の追加記録を実確認した。
82戦目L50/Blue/BenchMark/26092915は最初の自軍行動で3秒違反、wall3.113291秒/CPU3.017604秒/RSS約0.91 GiB。
初回forward→MultiheadAttention→symbolic_shapes→SymPy importが停止位置。先行するモデル生成/重みロードとの時間内訳は不明。
原本failed、性能not_evaluable、残り51戦。無効試合1件を成功/敗北へ変換せず、完走81戦と分けて保存する。

長時間の単純再試行を止め、元コードとAgent初期化時の依存import候補を28回の新規プロセスで比較するNotebookを準備。
候補は一時Agentのimport一行のみ。評価器の自然なモジュール読込み段階へ依存を移し、その初期化時間も記録する。
重みとモデルは従来どおり3秒内で初ロード。事前推論なし、3秒/7.5 GiB/最大4コア/tracemallocを維持。
成功済みseed26092914の3重み×赤青と失敗カードを各方式2反復。初期条件/乱数SHAと初回行動一致を検査。
初回行動だけで環境step前に終了する診断であり、既存81戦へ加算せず、タイムアウト0でも提出適合・性能改善とは扱わない。
候補変更後の対戦を既存比較へ無条件合算しない。残り51戦の再開条件は実診断回収後に決める。
新規defence-ai10推奨、CPU/Internet Off、Inputはdefence-ai4保存版2とdefence-ai9保存版2のOutputのみ。
目安10〜20分（未実測）/上限1時間。実mainの代用検証、Output2点の入力配置、4セル28試行、改変/異常停止条件が通過。
実torch/Ray/ASRC/TensorFlowはローカル未起動。実Kaggleでの候補速度/行動一致/対戦完走は未確認。
固定提出ZIP維持。詳細: experiments/2026-09-30_cpu-startup-diagnostics/result.md。

## 2026-09-30: defence-ai10保存版1の初回行動診断28回を回収

全412出力25,130,891 bytesとAPI4原本を保存。実Notebook全4セル/コード/補助コード/固定重み/ZIPをSHAで照合。
28/28診断成功、約9分14秒。元コード14回の初回行動平均2.06683±SE0.03341秒、候補14回0.36398±0.00244秒。
最大は元2.27933秒、候補0.38328秒、両方式ともタイムアウト0。Agent初期化平均は0.32010→0.69705秒。
計測条件が異なるため、初期化側への移動だけを差分時間へ換算しない。毎回モデルは未ロードで3秒計測へ入り、全件7.5 GiB以内。
全28試行の初期状態/設定/乱数一致、過去成功6カードの24試行は元対戦の初回行動一致。
全7カードで元/候補/2反復の初回行動一致。traceの1フレーム/step0/未完了とpolicy4呼出も原本で確認した。

候補の初回行動時間の余裕は実確認できた。一方元コードも今回は全成功し、前回TimeoutErrorは非再現。
3秒違反の完全解消、提出適合、全試合の方策同値性、強さの改善は未認定。固定ZIP/81戦/無効試合を保持。
次は候補コードでseed26092914の3重み×赤青×H4/BenchMarkの12戦を再現検査し、前回失敗カード1戦を完走確認する方針。
全行動/機体/判断/勝敗と時間/メモリ制限を確認する。再現12戦は独立標本へ数えず、初回一致だけで旧81戦に無条件合算しない。
13戦用Notebookは未作成・未実行。今回の依頼は診断回収、残り51戦は未再開。診断Notebook再実行不要。
ローカルは標準ライブラリの解析のみ。詳細: experiments/2026-09-30_cpu-startup-diagnostics/diagnostic_result.md。

## 2026-09-30: 診断済みimport候補の全対戦再現12戦＋失敗カード1戦を準備

変更前23a8942。cpu_startup_replay.ipynbを作成し、初回診断と同じ候補ソース/SHAを一時Agentへ適用。
seed26092914の3重み×赤青×H4/BenchMarkの12カードを元の順番で再現し、全一致後にL50/Blue/BenchMark/26092915を完走確認する。
元の参照Outputをrun ID/summary SHAで一意に選択、必要原本のSHAを固定し、12戦の結果/トレース/判断/残弾を実行前に再検査する。
各再現戦は初期設定/乱数、全行動/機体/ミサイルのトレース、方策/制御判断、勝敗/スコア/終了条件が完全一致しなければ停止。
時間計測値だけは一致を要求しない。前回失敗カードには完走参照がないため同じ初期条件と実完走を確認する。
モデル未ロード/依存読込み済み/tracemallocを初回自軍行動前に確認し、モデル生成と重み読込みを含む3秒計測を維持。
全試合3秒/7.5 GiB/最大4コア/Internet Off、タイムアウトは無効試合として即停止、代替行動や自動リトライなし。
13戦で終了し、旧81戦へ合算せず残り51戦へ続行しない。再現12戦は独立標本ではない。固定提出ZIP維持。

既存defence-ai10へImportし、新しいSave & Run All。CPU/Internet Off、従来のdefence-ai4保存版2とdefence-ai9保存版2 OutputをInputへ。
追加済み重みDatasetは保持可、新しいDataset/defence-ai10自身のOutputは不要。目安60〜90分/全体3時間、各対戦10分上限。
元の参照12戦の実測は合計約50分。今回は環境復元と追加1戦を含む推定で、実Kaggle13戦は未実行。
実12戦ログの検査、コピーでの全経路比較、改変トレース/目録/判断/スコア/乱数の拒否、4セル13戦の代用実行を確認。
モデル既ロード/制限緩和/タイムアウト/プロセス異常/補助コード改変/予算不足の停止も確認。
失敗カードの新完走結果は代用であり実成功には使わない。実torch/Ray/ASRC/TensorFlowをローカルで起動していない。
詳細: experiments/2026-09-30_cpu-startup-replay/result.md。

## 2026-09-30: defence-ai10保存版2の全対戦再現13戦を回収、未実行50カードへ

保存版2/run cpu_startup_replay_20260930T014731Z_5cb2d8を回収。全492出力76,846,980 bytesとAPI4原本をSHA台帳に保存。
実Notebook全4セル、環境、全補助コード/環境側コード、3重み/固定ZIP、参照原本のSHAを照合。
13/13戦完走、エラー0、全体34分9秒。原本から対戦結果/トレース/判断/発射/残弾を再検査した。
成功済み12カードは全7,243フレームの行動/機体/ミサイル/判断/勝敗/終了条件が一致。時間計測値だけを比較から除外。
全自軍7,828行動、最大0.366146秒、初回最大0.257940秒、最大RSS約0.886 GiB。初回モデル未ロード確認と3秒内ロードを維持。
前回タイムアウトのL50/Blue/BenchMark/26092915も初期条件一致で597行動を完走。最大0.240816秒、結果は敗北/0.252632。
この完走は実行問題への対策確認であり、勝利や性能改善ではない。前回の3.113291秒無効試合原本を保持する。

候補のまま比較再開の準備へ進む。12カード以外も含めた全方策同値性や最終提出適合を証明したとは扱わず、固定提出ZIPは維持。
元81戦＋今回初完走1戦＝異なる完走カード82、計画132の未実行は50。再現12戦を独立標本へ追加しない。
旧集計は変更せず、回収時の自動合算も行わない。次の再開Notebookでは旧81件/新1件を出所run ID・重みSHA・コードSHA付きで再検査・引継ぎする方針。
コード変更をまたぐ引継ぎであることと全経路再現12戦の証拠を記録し、元の失敗を上書きしない。統計判定は比較全体が揃ってから行う。
50カード再開Notebookは未作成・未実行。初回診断/13戦Notebookの再実行は不要。
ローカルはログ/SHA解析のみ。実torch/Ray/ASRC/TensorFlow未起動。
詳細: experiments/2026-09-30_cpu-startup-replay/recovery_result.md。

## 2026-09-30: 出所を保持した82件引継ぎ＋50戦再開Notebookを準備

変更前eeb4204。cpu_weight_resume50.ipynbを作成。新規defence-ai11推奨、CPU/Internet Off。
Inputはdefence-ai4保存版2（環境）・defence-ai9保存版2（81戦/重み）・defence-ai10保存版2（再現証拠/追加完走1戦）のOutput3点。
新しい重みDatasetは不要。Save & Run All、目安2〜4時間/全体6時間、1試合10分上限。

両Inputの1,784ファイルSHA、旧81件と新1件の実ログ、12カードの全経路一致を再検査してから引継ぐ。
元132計画の先頭82件と一致することを確認し、A26/Blue/BenchMark/26092915から残り50件だけ元の順番で実行する。
再現12戦は独立標本へ数えず、過去のタイムアウト/発射記録失敗とともに別保存する。Input/旧集計は変更しない。
出所はdefence-ai8旧33・defence-ai9追加48・defence-ai10追加1・今回50を区別し、元run/保存版/格納元run/コードSHA/目録SHAを行ごとに記録。
今回の保存版番号は実行中に推測せず、run IDを保存し回収時のAPI metadataで照合する。origins.jsonに各版の補助コードSHAも保存。

Agent/重み/対戦用compare_validate.pyは全経路確認済み版と同じ。初回モデル未ロード検査、3秒内のモデル生成/重みロード、7.5 GiB/最大4コア/tracemallocを維持。
実行・ログ・初期条件・SHAの異常は即停止。132カード/44組/エラー0/出所整合が揃わなければ候補選定しない。
元の平均/SE、赤青をまとめたseed単位の対応差、2 SE基準を維持。コード変更前81件/変更後51件の探索比較と集計へ明記する。
12カードの全経路一致を全条件の証明とは扱わない。候補が出ても自動採用せず、独立追試は同一コード版で実施する。固定提出ZIP維持。

実82戦と再現12戦/27組の再検査、4セル50戦代用で132件/44組、出所33/48/1/50を確認。
Input改変、重複/欠損/順序/出所/コード版不整合、プロセス異常/既ロード/補助コード改変/ペア初期条件不一致/予算不足の拒否が成功。
最終埋込みソース/SHA/セル一致/構文/リンク/固定ZIPも確認。引継ぎ未完了時は再現証拠を検証済みと表示しない。
実torch/Ray/ASRC/TensorFlowはローカル未起動。残り50戦の実Kaggle実行と性能判定は未完了。
詳細: experiments/2026-09-30_cpu-weight-resume50/result.md。

## 2026-09-30: defence-ai11保存版1の132カード比較を回収、L50を維持

保存版1/run cpu_weights_resume50_20260930T030335Z_65c3d7。追加50戦完走、計画132カード（疎通12＋評価120）/44組が揃い、今回エラー0。
全体3時間53分44秒。全2,300出力368,178,848 bytesとAPI4原本をSHA台帳へ保存。
実Notebook全4セル/コード/環境/重み/固定ZIPを照合。132件の物理・行動・結果・時間/メモリ・発射/残弾、44組、再現12件を再検査。
引継ぎ82件は旧原本/集計/SHAと一致、出所33/48/1/50。今回50件の保存版番号をAPIで特定し、resolved_origins.jsonへ別記する。
元のoriginsと失敗原本は変更せず、再現12件を独立標本へ加算しない。集計再実行に加え平均/SE・対応差を別計算して照合する。

対H4平均：L50 0.61165、A26 0.49848、B42 0.68191。対BenchMark平均：0.63646、0.54149、0.61818（各20戦、10 seed×赤青）。
B42−L50のH4対応差は+0.07026±SE0.07047（1.00 SE）、BenchMark -0.01828±0.04919（-0.37 SE）。
A26−L50はH4 -0.11317±0.06248（-1.81 SE）、BenchMark -0.09497±0.09349（-1.02 SE）。
事前の2 SE改善条件を満たさずno_candidate_selected、独立追試候補なし。固定L50/提出ZIPを維持する。
B42−A26はH4で2.33 SEだが、L50に対する改善証拠とはならず、A/B学習時間差があるため同時間の手法効果にも帰属しない。
B42が劣るとの確定ではなく改善の証拠不足。次に測定を増やすならB42/L50の2候補へ絞る追加探索を事前設計する。
同一初期化コード、新seed、赤青/H4/BenchMark、試合数と停止条件を結果を見る前に固定し、候補選定後の独立追試と区別する。新Notebook未作成・未実行。

今回50戦の最大自軍行動1.101653秒、RSS約0.883 GiB。132カード全体は最大2.825295秒/約0.943 GiB。
過去のタイムアウト/発射記録失敗は保持し、今回エラー0を歴史全体エラー0に読み替えない。
比較は初期化変更前81件/変更後51件を含む探索。12カードの全経路一致は全条件の同値性の証明ではない。
今回132カード比較は完了し、再開/初回診断/再現Notebookの再実行は不要。最終提出ZIPの初期化対策反映・オフライン検査・GPU NaN原因解明は別途未完了。
ローカルは標準ライブラリによる解析のみ、実torch/Ray/ASRC/TensorFlow未起動。
詳細: experiments/2026-09-30_cpu-weight-resume50/recovery_result.md。

回収時の統計照合補足：Kaggle保存値とローカル再計算でSEの5箇所に最大約2.78e-17の丸め差があった。
統計値のみ絶対誤差1e-14を許容し差分を報告へ記録する。元の集計値、原本SHA、全経路、出所、候補選定結果の厳密一致は維持。
NaN・実質的な数値変更・件数/判定変更の拒否を確認した。対戦異常を許容する変更ではない。

## 2026-09-30: B42/L50の同一コード・新seed追加探索を固定し、4分割Notebookを準備

変更前f5950a0。前回B42−L50対H4差は約1 SEで候補を選べなかったため、2重みに絞る追加探索を準備。
学習や報酬は変更せず、既存L50/B42を共通の検査済み依存import対策コードで比較する。
本評価は未使用26093010〜29の20 seed×赤青×H4/BenchMark×2候補＝160戦。
別seed26093000の疎通8戦を先頭に追加し、全168戦を48/40/40/40の4回へ分割した。
20 seedはCPU実行時間との兼ね合いで固定し、2 SE到達を保証するサンプル数とは扱わない。
各seed/陣営/相手の2重みは連続実行、候補の先行順を交替。各陣営/相手でL50/B42先行が各10 seed。

まずcpu_b42_l50_part1.ipynbを新規defence-ai12へImport。CPU/Internet Off、Inputはdefence-ai4保存版2環境Outputとdefence-ai11保存版1重みOutput。
新規Dataset不要。最初48戦で目安3〜5時間、残り各40戦2〜4時間、各回6時間/1戦10分上限。
各回の回収後に順次実行し、前の回のOutput追加は不要。旧132カードの点数/再現戦は合算しない。
初回モデル未ロード・3秒計測内ロード/推論、7.5 GiB/最大4コアは維持。モデル事前推論なし。
Agent/環境側コード/補助コード/重みを対戦前後にSHA照合、全ペアの配置/設定/乱数を検査。
run ID・分割番号・計画SHA・AgentファイルSHA・各対戦全出力SHAを保存し、回収後にローカル固定検査器で原本を再検査する。

全4回168戦/84対の完走・原本照合前はnot_evaluable。途中成績による打切り・追加・採用なし。
異常/予算不足時だけ停止し、失敗原本を回収して再開を設計する。成功カードを成績の都合で再実行しない。
主指標は赤青平均をまとめた20 seed単位のB42−L50対H4差とSE。
正の2 SE以上かつ相手/陣営別に負の2 SE悪化がなければ独立追試候補。SE=0の正差は不確実、負差は悪化とする。
候補が出ても自動採用せず、未達ならL50維持。追加探索と候補選定後の独立追試を区別する。
固定提出ZIP/旧結果を維持し、最終提出への初期化対策反映とオフライン検査は別途行う。

軽量検証：既存実ログ8戦を再検査。4セル×4回の168戦代用で84対/重み交換/Input選択を確認。
回収器も物理ログのみ代用して4分割を検査、ファイル/ヘルパー改変を拒否。
プロセス失敗・初回既ロード・ロード計測外・SHA改変・時間不足・ペア不一致・NaNで即停止。
分割/カード欠損・重複・順序/出所改変・旧seed混入・疎通誤集計・時間/メモリ違反を拒否。
合成データで既知SEと2 SE境界、BenchMark/陣営悪化、SE=0、全4回回収前の選定禁止を確認。
実torch/Ray/ASRC/TensorFlow未起動、新seedでの実Kaggle・性能・最終提出適合は未確認。
手順と検証範囲：experiments/2026-09-30_b42-l50-fresh/result.md。


## 2026-09-30: defence-ai12保存版1のB42/L50追加探索第1回48戦を回収

保存版1/run cpu_b42_l50_p1_20260930T075955Z_3298e8。疎通8＋本評価40戦/24対、エラー0、3時間25分57秒。
fetch_kernel.pyの取得関数で全801出力151,868,492 bytes＋API4原本を取得。API保存版/実4セルは回収前後で一致。
API lastRunTimeは2026-09-27を返すため鮮度の根拠に使わず、実run ID/計画SHA/全原本SHAを照合した。
今回OutputのPythonを実行せず、検査済みローカルコードで全48カードの結果・全35,788フレーム・判断・発射/残弾・24対を再検査。
環境/補助コード/評価器/Agent/重み/固定ZIP/SHA/出所が一致。自軍35,740行動、最大行動/初回0.527867秒、最大RSS約0.883 GiB。
初回モデル未ロードと3秒内ロード、最大4コア/7.5 GiB/6時間を維持。ログ原本とバイナリを分離しinventoryへ保存先/SHAを記録した。

全4回168戦の残り120戦。第1回のみではnot_evaluable、途中スコア/対応差による採用・打切り・試合数追加をしない。
旧132カード/再現戦/疎通8戦を本評価へ合算せず、固定L50/提出ZIP維持。候補選定後の独立追試/最終提出検査/GPU NaN解明は未完了。
次は第2回cpu_b42_l50_part2.ipynb/貼付4セルを既存defence-ai12へImport、新しいSave & Run All。
CPU/Internet Off、同じdefence-ai4保存版2＋defence-ai11保存版1 Output、新規Dataset/第1回Output追加不要。
第2回はseed26093015〜19の40戦、目安2〜4時間/6時間上限。第1回再実行不要、実Kaggle第2回は未実行。
第2回Notebook/4セル/計画/構文一致を確認。ローカルは標準ライブラリ解析のみ、実torch/Ray/ASRC/TensorFlow未起動。
詳細: experiments/2026-09-30_b42-l50-fresh/part1_recovery_result.md。


## 2026-09-30: 続きの依頼を受け、B42/L50第2回40戦をKaggle APIで開始

開始前はdefence-ai12保存版1/第1回のみ、session complete。第2回の新出力はなかった。
第2回Notebook/貼付4セル/計画/全埋込みコードSHA/runner SHAを照合。第1回805原本の保存先/サイズ/SHAを再検査した。
Inputの最新保存版がdefence-ai4=2、defence-ai11=1であることを確認し、CPU/Internet Off/Private/21600秒でPOST kernels/pushを1回送信。
22:01:50 JSTに開始、保存版2/kernel ID136498243を返却。invalid各sources/errorなし。
22:02:36 JSTのAPIで保存版2、全4セルSHA、Private/CPU/Internet Off、同じInput2点とrunningを確認した。
CLIは使わず、fetch_kernel.pyのBearer認証を使用。ローカルにRayやシミュレータを起動していない。
原本request/preflight/response/metadata/status/reportをpart2_launch/へ保存。認証値はヘッダだけに渡し、記録へ含めていない。

第2回はseed26093015〜19の40戦、目安2〜4時間/6時間上限。結果/完走戦数は未回収、重複Import/Save & Run All不要。
終了後に保存版2/cpu_b42_l50_p2_接頭辞/計画SHAを確認して成功・失敗の原本を回収する。
実行中のAPIが旧第1回Outputを返しても新結果へ計上しない。第3回は第2回の回収/検査後に開始する。
全4回/168戦/84対まで性能not_evaluable、固定L50/提出ZIP維持。途中成績で停止/追加/採用しない。
詳細: experiments/2026-09-30_b42-l50-fresh/part2_launch_result.md。


## 2026-10-01: defence-ai12保存版2のB42/L50第2回40戦を回収

API session complete、保存版2/run cpu_b42_l50_p2_20260930T130629Z_9b6486。40戦/20対、エラー0、3時間4分31秒。
fetch_kernel.pyの取得関数で全681出力136,056,279 bytes＋API4原本を回収。第2回run接頭辞で旧出力との混同を防いだ。
API保存版/実Notebookは回収前後で一致し、実4セルSHAは開始時の原本・ローカル準備版と一致。
lastRunTimeは2026-09-27を返すため鮮度根拠に使わず、実run/計画/SHAで照合した。
固定ローカル検査器で全40カード/30,966フレーム/判断/発射/残弾/20対を再検査。Outputの任意Pythonは実行していない。
自軍30,926行動、最大0.528856秒、初回最大0.426484秒、最大RSS約0.885 GiB、全試合4コア/3秒/7.5 GiBを維持。
全コード/環境/重み/Agent/固定ZIP/出所を照合し、原本とバイナリを分離して保存、SHA台帳を作成した。

第1回805原本も保存整合を再検査。第1〜2回88カード（疎通8＋本評価80）/44対は固定計画先頭88件と一致、重複/欠損なし。
途中平均/対応差/候補選定を計算せず、全168戦/84対の残り80戦。性能not_evaluable、固定L50/提出ZIP維持。
次は第3回seed26093020〜24の40戦、同じdefence-ai12/Private/CPU/Internet Off/Input2点、目安2〜4時間/6時間上限。
第3回Notebook/貼付4セル/計画/構文一致を確認。今回の依頼は回収で、第3回実Kaggleは未開始、第1〜2回再実行不要。
旧132カード/再現戦/疎通を本評価へ合算せず、途中成績による停止/追加/採用なし。独立追試/最終提出検査/GPU NaN解明は未完了。
ローカルは標準ライブラリ解析のみ、実torch/Ray/ASRC/TensorFlow未起動。
詳細: experiments/2026-09-30_b42-l50-fresh/part2_recovery_result.md。


## 2026-10-01: 続きの依頼を受け、B42/L50第3回40戦をKaggle APIで開始

開始前はdefence-ai12保存版2/第2回の実4セルと一致、session complete。第3回は未実行。
第3回Notebook/貼付4セル/計画/全埋込みコードSHA/runner SHAを照合。第1〜2回1,490原本の保存先/サイズ/SHAを再検査。
88カードが固定計画先頭88件と一致。Inputの最新保存版defence-ai4=2、defence-ai11=1を送信直前にも確認。
Private/CPU/Internet Off/21600秒でPOST kernels/pushを1回送信。01:26:41 JSTに保存版3/kernel ID136498243を返却、invalid各sources/errorなし。
01:27:21 JSTに保存版3、全4セルSHA、Private/CPU/Internet Off、同じInput2点とrunningを確認した。
原本request/preflight/実行前metadata/status/response/保存metadata/status/reportの8点をpart3_launch/へ保存。
前回と同じBearer認証を使用。認証値はヘッダに渡すだけで記録へ含めない。CLI/Ray/シミュレータはローカルで起動していない。

第3回はseed26093020〜24の40戦、目安2〜4時間/6時間上限。結果/完走戦数は未回収、重複Import/Save & Run All不要。
終了後に保存版3/cpu_b42_l50_p3_接頭辞/分割3/計画SHAを確認して成功・失敗の原本を回収する。
実行中のAPIが旧第2回Outputを返しても新結果へ計上しない。第4回は第3回の回収/検査後に開始する。
確認済み88戦/44対を保持し、今回の未確認戦数を累計へ加算しない。全4回/168戦/84対まで性能not_evaluable。
固定L50/提出ZIP維持、途中成績で停止/追加/採用なし。詳細: experiments/2026-09-30_b42-l50-fresh/part3_launch_result.md。


## 2026-10-01: defence-ai12保存版3のB42/L50第3回40戦を回収

API session complete、保存版3/run cpu_b42_l50_p3_20260930T162852Z_6013d3。40戦/20対、エラー0、3時間28分14秒。
fetch_kernel.pyの取得関数で全681出力141,648,133 bytes＋API4原本を回収。第3回run接頭辞で旧出力との混同を防いだ。
API保存版/実Notebookは回収前後で一致し、実4セルSHAは開始時の原本・ローカル準備版と一致。
lastRunTimeは2026-09-28を返すため鮮度根拠に使わず、実run/計画/SHAで照合した。
固定ローカル検査器で全40カード/32,826フレーム/判断/発射/残弾/20対を再検査。Outputの任意Pythonは実行していない。
自軍32,786行動、最大行動/初回0.577387秒、最大RSS約0.887 GiB、全試合4コア/3秒/7.5 GiBを維持。
全コード/環境/重み/Agent/固定ZIP/出所を照合し、原本とバイナリを分離して保存、SHA台帳を作成した。

第1〜2回1,490原本も保存整合を再検査。第1〜3回128カード（疎通8＋本評価120）/64対は固定計画先頭128件と一致、重複/欠損なし。
途中平均/対応差/候補選定を計算せず、全168戦/84対の残り40戦。性能not_evaluable、固定L50/提出ZIP維持。
次は第4回seed26093025〜29の40戦、同じdefence-ai12/Private/CPU/Internet Off/Input2点、目安2〜4時間/6時間上限。
第4回Notebook/貼付4セル/計画/構文一致を確認。今回の依頼は回収で、第4回実Kaggleは未開始、第1〜3回再実行不要。
第4回回収後に全4回原本をinventoryでバイナリを含めて再構成し、verify_results.pyで全168戦を正式検査・集計する。
旧132カード/再現戦/疎通を本評価へ合算せず、途中成績による停止/追加/採用なし。独立追試/最終提出検査/GPU NaN解明は未完了。
ローカルは標準ライブラリ解析のみ、実torch/Ray/ASRC/TensorFlow未起動。
詳細: experiments/2026-09-30_b42-l50-fresh/part3_recovery_result.md。


## 2026-10-01: B42/L50第4回を保存版4で開始、環境切替後の回収は通信制限で未完了

第1〜3回2,175原本/128カードと第4回の固定40戦/コードSHAを照合。入力版defence-ai4=2、defence-ai11=1、直前session completeを確認。
09:32:11 JSTにPrivate/CPU/Internet Off/21600秒でPOST kernels/pushを1回送信、保存版4/kernel ID136498243を返却、invalid/errorなし。
09:32:37 JSTに実保存4セル/入力2点/Private/CPU/Internet Offとrunningを確認。開始原本8点をpart4_launch/へ保存。
直後のユーザー回収依頼とmanaged環境への切替後、kernels/statusへの通信がURLError/nodename nor servname provided, or not knownで失敗。
第4回の現在の終了状態/完走数/原本は未確認。通信不通を対戦失敗や正常完走と扱わず、開始済み版を重複実行しない。
確認済み第1〜3回128戦/64対を保持、性能not_evaluable、固定L50/ZIP維持。接続可能な環境で保存版4を回収して全4回検査・正式判定する。
現環境はGit領域読み取り専用で、記録は未コミット。認証値は記録へ含めず、ローカルRay/シミュレータ未起動。
詳細: experiments/2026-09-30_b42-l50-fresh/part4_launch_result.md。


## 2026-10-01: 保存版4の回収を再試行、接続制限が継続

2026-10-01 12:35:20 JST、ユーザーの「もう一度回収」に応じkernels/statusへtimeout25秒で再接続。URLError/nodename nor servname provided, or not knownで失敗。
現在の終了状態・第4回原本は未確認、回収・正式比較は未完了。第1〜3回128戦と開始済み保存版4を維持、重複実行なし。
ネットワーク接続可能な環境で再開が必要。記録はGit領域読み取り専用のため未コミット。詳細: experiments/2026-09-30_b42-l50-fresh/part4_recovery_retry.json。


## 2026-10-01: defence-ai12保存版4を回収、B42/L50全168戦の正式判定を完了

Kaggle接続が復旧しsession completeを確認。開始済み保存版4/run cpu_b42_l50_p4_20261001T003312Z_6c3406を回収した。
最後の40戦/20対、エラー0、2時間54分4秒。fetch_kernel.pyの取得関数で681出力123,806,777 bytes＋API4原本を取得。
API回収前後/開始原本/準備Notebookの実4セルと版/Private/CPU/Internet Off/Input2点を照合。重複Save & Run Allなし。
全40カード/27,316フレーム/発射・残弾/20対を固定ローカル検査器で再検査。最大行動0.474695秒、初回0.431961秒、RSS約0.884 GiB。
原本をログとバイナリに分離して保存、全件SHA台帳を作成。Bearer値/署名URLはGitへ保存していない。

第1〜4回の2,860原本を保存先/サイズ/SHAで再検査し、バイナリも含め一時領域へ元の相対パスで再構成。
固定verify_results.pyで全168戦/84対・126,896フレームの物理/判断ログ・全結果・コード/重み/環境/ZIP/初期配置/乱数を再検査した。
全4回API保存版/実セルも再照合。重複/欠損/エラー0、自軍126,728行動、最大行動/初回0.577387秒、最大RSS約0.887 GiB。
初回モデル未ロードと3秒内ロード、最大4コア/7.5 GiB/各回6時間を維持。任意Output Pythonや実torch/Ray/ASRC/TensorFlowはローカルで起動していない。

事前固定した本評価160戦（新20 seed×赤青×2相手×2候補）だけで正式集計。疎通8/旧132/再現戦/過去追試は合算しない。
H4平均±SEはL50 0.539522±0.039770、B42 0.517665±0.035088。対応差−0.021857±SE0.056004（−0.39 SE）。
BenchMark平均±SEはL50 0.650630±0.029935、B42 0.648033±0.031977。対応差−0.002597±SE0.033369（−0.08 SE）。
SEはseedごとの赤青平均20個から計算。H4の正の2 SE基準未達、相手/陣営別の負の2 SE悪化信号もなし。
正式判定complete_recovered/no_candidate_selected。B42の優位は未確認、劣るとの確定でもない。固定L50/提出ZIPを維持する。
途中成績による打切り/追加/採用なし。全4回の固定計画は完了し、Notebook再実行や今回の成績に合わせたseed追加は不要。

次の候補作業は固定L50の最終提出ZIPへの初期化対策反映と実ZIPでのオフライン検査準備。ZIP更新/新Notebook作成/実行は今回行っていない。
新候補選定後の独立追試、最終提出適合、GPU NaN解明は別途残る。既存ユーザー変更と過去原本を保持した。
詳細: experiments/2026-09-30_b42-l50-fresh/final_result.md。統計原本final_analysis.json、全原本検査final_verification_report.json。


## 2026-10-01: B42/L50の同条件一対を多視点3Dリプレイ・MP4へ可視化

ユーザーの動画作成と、多方向/戦闘機形状/挙動を見て効率改善を考えたいという依頼に対応。
「最高性能」は確定した順位ではなく、現在維持している固定L50と解釈し、今回B42と同条件で比較した。
第4回seed26093027/赤/H4の勝敗が分かれた一対を診断目的で選択。平均成績を代表する標本でも単発最高スコア選別でもない。
両試合の初期状態SHA一致と全出力SHAを再照合。B42 0.28500/敗北/711秒、L50 0.69458/勝利/1455秒。
正式な本評価160戦の判定no_candidate_selectedと固定L50/ZIP維持を変更しない。

2本の1280×720/H264/20fps/24倍速MP4（B42 32.65秒、L50 63.65秒）と外部通信不要の3D比較HTMLを作成。
MP4は6方向、HTMLは7視点＋自由回転/拡大/注目機変更/同期時間移動/警報/残弾/護衛距離/高度/イベント表示。
位置/速度/生死/ミサイルは保存ログ、3秒の間は線形補間。実機外観は未配布・完全姿勢は未記録のため、汎用ジェット参考形状と推定バンク（OFF可）を区別して表示。
近接は参考形状実寸、全域は見やすい倍率。敵真値・将来イベントをAgent入力に使わず、命中や架空の爆発を断定表示しない。
公式GodViewの.datではなく検査済みtraceの3D再描画。ローカルRay/ASRC/学習未起動、依存/Agent/評価基盤の変更なし。

この一対でB42は4機生存のまま護衛喪失。敵護衛向け発射0/全7発、L50は4/全10発。
敵の自軍護衛向け最初の発射初観測時に、最寄り自軍→護衛はB42 175.0km（633秒）、L50 151.0km（1002秒）。
初回自軍発射はB42 321秒/約43km、L50 290秒/約45km、いずれも敵より約15km低い。距離/高度は初観測フレームの値。
護衛役割の条件付き切替、敵戦闘機への追加射撃と突破の配分、上昇条件を仮説として整理。
以前の単純帰投/回避OFF/射撃上限固定案を今回の映像だけで再採用せず、別seed・平均/SEで検証する。新しい性能Notebookは未作成。

MP4先頭/中間/末尾の復号と形式、旋回の座標方向/補間/終了保持を確認。隔離実Chromeで7視点/2パネル/時刻・注目機・推定バンク切替/再生・リセット/2動画metadata/例外0を確認。
出所・SHA・計測・再作成手順・限界: experiments/2026-10-01_combat-visualization/result.md、manifest.json、tactical_metrics.json、browser_verification.json。
最終ZIPの初期化対策反映/オフライン検査、GPU NaN解明は引き続き未完了。


## 2026-10-01: 射撃の少なさを調べるDeep Research用ZIPをDesktopへ保存

ユーザーの「成功例だけではアイデアが浮かばない」「Redが発射しない」「Work/モデル/effortを初心者向け・省エネも含め説明」に対応。
第4回の勝敗逆転・両勝・両敗・引分・赤青・BenchMark変更の8対16試合を、固定上空/側面/自軍E付近/射撃判断の同期8動画へ再描画。
76 PNG、全160戦集計と16試合の観測・判断/軌跡/発射CSV、採点分解、過去の不採用案、4プロンプト、初心者向けガイドを同梱。
前回の参考3D HTML/多方向動画2本も収録。映像で見える敵真値とAgent観測を混同せず、未評価ゲートは不明、命中原因を断定しない。

全本評価の平均実発射はL50/H4 9.15、L50/BenchMark 10.9、B42/H4 10.225、B42/BenchMark 10.575。L50に無発射戦なし。
C01成功例のF1/2/3/4は1/2/2/5発、敵E4発はF4のみ。F2最後400秒、F3最後613秒。
1565判断の航跡なし745/target未選択304/距離491/Fire指令14/launchable7/間隔4。初接触前込みで、撃てる機会の見逃しと確定しない。
評価器はscore=.6+.3*hit_rate+time_bonus、分母に喪失機の未発射弾を含む。C01実10発だがF1残6発も入って分母16、敵機喪失3でscore .6945833。
Ruler直接の戦闘機得点0だけを根拠にF1喪失をscore無関係とは言わない。物理的命中率も別。

OpenAI Docsスキルと公式Work/models/model-selection/web-search/image-inputsを確認し、Work/Sol6.1/Mediumで観察後、Deep Research1回（選べる場合High）の運用を説明。
同名TXT/MDを二重添付せず、少量の画像・CSVから開始。MP4/ZIPの読取りを保証せず、実際に読めた資料を先に列挙するプロンプトとした。
省エネは入力/推論/重複調査を抑える提案で実電力測定ではない。ユーザーのモデルは変更していない。

元ログSHA/8対初期状態/残弾/指令を再照合し、全160戦のseed単位平均/SEと選択勝者の採点式を独立再計算して一致。
PNG構造、10動画の先頭/中間/末尾復号、HTML相対リンク、実Chromeの案内/8画像/8新MP4 metadata/例外0を確認。
ZIP全件CRC/SHAとDesktopコピー同一を検査。認証・重み・wheel・API応答・提出ZIPを含めない。
Desktop `defence_ai_deepresearch_20261001.zip`、49,853,975 bytes/202件、SHA f88c029567819df6108a26565496449e4d7b2f41e6f6115956dc1356ebde80fc。
本体はdev下のgitignore resultsに保持、ZIP単体だけ指定Desktopへコピー。新しい対戦/学習/Deep Research/Agent変更なし。
診断例を新たな性能標本にせず、正式no_candidate_selected/固定L50/提出ZIP維持。最終ZIP適合・初期化対策、GPU NaNは残る。
詳細: experiments/2026-10-01_deepresearch-package/result.md、verification.json、browser_verification.json。


## 2026-10-01: C01観察回答を受け、Deep Researchに添付する原票を8ファイル化

ユーザーが返した「原票未添付」と比較候補C02/C03/C04に対応。C01〜C04の4対8試合を識別列付きCSV/summaryへまとめ、設定/採点/過去結果/列定義を添付8ファイルへ統合した。
元CSV数値は補完/丸めず、06に元traceのstate.decisionsの方位/高度等指令と判断直前MWSを追加抽出。実機姿勢/実舵角とは区別する。
イベント207行、判断/指令各8436行、軌跡50110行、原本SHA/初期状態4対/時刻対応/MWS/Fire/実発射を照合。
「observed_time_s=633」は真値traceへのミサイル初出でAgent検知とは違うと補足。調査プロンプトへ添付名と収録箇所を追記。
同じ会話なら既存画像/要約の再添付不要、追加3条件PNGは任意。命中原因/敵追跡意図/未選択標的射撃可否は未確定。
Desktop `defence_ai_deepresearch_stage2_20261001.zip`、2985648 bytes/14件、SHA 6e910f39dfc8438410956c9575eee679d72eda926c5ef1dac67fd90a08678ffc。
CRC/全ファイルSHA/コピー同一と元ZIP不変、秘匿文字列なしを確認。対戦/学習/Agent・依存・重み変更/Deep Research開始なし。
詳細: experiments/2026-10-01_deepresearch-package/stage2_result.md、stage2_verification.json。

## 2026-10-02: Downloadsの調査HTML受領・原票照合レビュー

ユーザーの依頼で ASRCAISim1_Research_Report_20261002.html（69046 bytes）を全文確認。
原本はDownloadsに残しdev内へコピー、SHA 5b5af982666c57a81e7b2e94757e2600232f4846b02766e4cc8f22b974dcf260。
HTMLスクリプトを実行せず本文を抽出。C01〜C04のevents207/decisions8436/controls8436/trajectories50110を標準ライブラリで独立再集計、主要値一致。
8436指令/判断は一対一・Fire/MWS/target一致、全74発・32機の残弾/生存/summary一致、参照原票120件のSHA一致。
正式160戦平均/SEは保存済みfinal_analysisと照合し、本レビューで正式160戦全原票を再計算したとは扱わない。

C01 L50 F4は全485判断でMWS=0、状態486点も警報なし。BlueF2の331秒RedF4向け弾1発は存在。
MWS固定回避を繰り返したという説明は合わないが、学習方策の回避・脅威なし・敵追跡意図まで断定しない。
F2最後400秒以後351判断にFire3件あり、近接照合で実発射なし。F3最後613秒以後280判断、航跡なし/未選択/距離阻害は94/66/120。
C03ではL50 F3が敵E4発、F2実0発で勝利。F4固定役割や均等射撃を改善目標にしない。

報告のH1優先は計測候補として妥当、性能は未確認。全観測候補ゲートの測定設計/API監査から進める。
補正: range阻害は間隔未評価（全8試合2875件）、診断4条件0件で一般棄却しない、API副作用不明ならshadowでも照会しない。
実deployはlastShotTimesの初回epoch登録/Fire時刻更新があるため、別標的ごとにdeployを回す影計測は不可。
197seedは別候補分散の概算で上限でない。BenchMark許容差.02は新提案、許容差0かつ区間下限>0は正改善を要求する条件。
行動マスク/DRQN/RL統計の3一次資料掲載ページ・要旨を確認し、全10文献本文の検証とは区別。HTMLのDeep Researchコネクタ未使用の自己申告も記録。
新規対戦/学習/Agent・報酬・重み・提出ZIP変更なし。正式no_candidate_selected/固定L50を維持。
詳細: experiments/2026-10-02_research-review/review.md、audit.py、audit_results.json、receipt.json。

## 2026-10-02: 行動を変えない全標的射撃ゲートの計測Notebook準備

ユーザーの「続きお願いします」で、前段の直近成果物（計測専用Notebook・ログ項目・進行条件）を作成。
実行AgentのmakeObsは全標的のRNormを既に計算。raw-double戻り値だけを記録し、距離API追加呼出を0にした。
target action_maskは観測リスト有無のみで、射撃条件の通過を示さない。isLaunchableAtは確認ソースで残弾/WeaponController/承認待ちの読取り、各機・判断最大5回の追加照会。
deployの未登録lastShotTimes初期値はepoch、Fireで更新されるため、候補ごとにdeployを再実行せず副作用なく差を計算する。
HumanIntervention delayとWeaponControllerの再追跡確認がある。C01 RedF1/2/3/4の実設定delay=5/4/1/3秒で近接指令/実発射の差と整合するが、未発射原因の確定ではない。

cpu_shadow_gates.ipynb/貼付4セルを生成。新規Notebook・CPU/Internet Off/Private、Inputはdefence-ai4保存版2とdefence-ai11保存版1 Outputの2点。
固定L50でC01〜C04通常/計測8試合＋C01通常再現1試合、計9、目安1〜2時間（未実測）/上限3時間。相手H4、3 seedの診断例、性能追加0。
全9戦を保存原票に、各通常/計測を互いに照合。行動/物理/decision/結果/乱数/設定の一致と、履歴/RNG不変・コードSHA・3秒/7.5GiB等を検査。
全標的/判断/キューのJSONL＋3 CSVを出力。キューと現追跡は3秒サンプル、公式内部指令ID・連続受付/取消を取得したと扱わない。
0件なら選択条件で根拠なしとして観測/LSTM監査を優先、一般H1棄却なし。候補ありでも区間確認から、候補変更/採用/GPU学習へ自動続行しない。

軽量検証成功: 実deployスタブ9分岐の出力/距離呼出数一致、履歴/RNG/欠損拒否、観測raw値tap/独立正規化/キュー読取り、保存実4条件再検査。
4セル代用9戦/CSV/回収検査、基準/プロセス/再現/時間枠/helper/RNG/計画改変の拒否を確認。仮のshadow値を実測にしない。ローカルASRC/Ray/torch起動なし。
plan b4ff8fc93bedf9e717de0b99c17e3a36a4baf49bbcf557b275c854a62368b00d。
実Kaggle未実行、compiled getter副作用/全ログ一致/射撃機会の実在は未確認。Agentファイル/重み/報酬/依存/提出ZIP変更なし、固定L50維持。
詳細: experiments/2026-10-02_shadow-gates/result.md、API_AUDIT.md、DATA_DICTIONARY.md、manifest.json、verification.json。

## 2026-10-02: 計測NotebookのAPI開始依頼・DNS制限でPOST未送信

ユーザーがAPIからの操作を明示依頼。実行まで認可済み、再確認不要。11:38:49 JSTに既存Bearer方式でdefence-ai4 pullを試し、URLError/Errno 8（名前解決）で失敗。認証失敗とは扱わない。
POST未送信、Notebook未作成、9試合未実行。準備済み16成果物SHA/サイズ・4セルAST一致。Notebook/計画は変更せず、api_launch/connection_check.json、launch_spec.json、API_RESULT.mdを追加。
次は通信可能なセッションでInput期待版2/1・新規slug未存在を確認し、APIで1回開始、保存セル/設定/入力と版/状態を読み戻す。手動作業や再承認をユーザーへ要求しない。固定L50/提出ZIP維持。

## 2026-10-02: 計測結果の回収照会・DNSエラーで未回収

12:27:47 JST、ユーザーの回収依頼で候補defence-ai-shadow-gates-20261002をBearer API pullで照会。URLError/Errno 8、HTTP未到達、ダウンロード0件・POST未送信。
リモート存在/現在の実行状態/出力は未知。前回もPOST未送信のため、こちらから9試合を開始した記録はない。旧B42/L50出力を新計測結果へ代用しない。
recovery_checks/20261002T032747Z_report.json、RECOVERY_RESULT.mdに保存。接続回復時は対象特定と保存セル/計画ID確認後に回収、対象が未作成なら認可済みAPI開始へ。別名手動実行の場合は対象名/URLが必要。固定L50/提出ZIP維持。

## 2026-10-02: ユーザー指定defence-ai13の回収照会

ユーザーが回収先defence-ai13/editを指定。12:30:11 JSTにそのkernelをBearer API pullで照会したがURLError/Errno 8、HTTP未到達。Web閲覧でも編集URL取得不可。回収0件、版/状態/結果は未確認。
対象をrecovery_checks/target.jsonへ保存。以降defence-ai13を回収、仮slug新規作成や再実行をしない。こちらの未開始とdefence-ai13の実行状態を混同せず、対象の再質問も不要。原本recovery_checks/20261002T033011Z_defence-ai13_report.json。固定L50/提出ZIP維持。

## 2026-10-02: Kaggle側Internet ON後もAPI回収はDNSエラー

ユーザーのInternet ON変更後、12:33:34 JSTにdefence-ai13 pullを再試行。こちらの環境でURLError/Errno 8、HTTP未到達・回収0件。保存版/状態/結果/保存版Internet値は未知。
原本recovery_checks/20261002T033334Z_internet_on_retry.json。回収先defence-ai13維持、再実行なし。代替は完了した保存版Output ZIPをDownloadsから取り込み、準備manifestに対して検査。API再開もZIP取込みも未実施。

## 2026-10-02: defence-ai13 Output ZIP回収・9試合検査成功、削除は権限制限

ユーザーがDownloadsへ保存し回収後削除を依頼。results.zip 36375689 bytes/255件、SHA 641315fb26e0c289298d41f9082c98c2f14e4eef07f2fbb6e80ce537063b4215。results/shadow-gates-recoveryへZIP/全原票を回収、コピー同一/全CRC/展開全件SHAを照合。
run cpu_shadow_gates_20261002T024522Z_aac527、plan b4ff8fc93bedf9e717de0b99c17e3a36a4baf49bbcf557b275c854a62368b00d、9試合完了エラー0、2230.534493秒。信頼ローカルmanifestとhelper/base/Agent/重み/原票/原結果/通常計測4対/C01通常再現を検証成功。ASRC/Ray/torchローカルimportなし。
代替機会の判断39件、C01/C02/C03/C04=4/0/2/33、標的49行。C01 F2=324/435/438秒、F4=1395秒。敵Eは1395秒1標的行のみ。追加発射/性能改善/独立試合へ変換せず、次は時間区間/弾配分レビュー。最大行動0.441531秒、RSS約0.887GiB、shadow最大0.019956秒、キュー欠損0。
API未到達のため保存版番号/保存4セル/Private/Internet設定は未確認。ZIP原票は計画一致、defence-ai13由来はユーザー指定。Internet ON変更と保存版の設定を混同しない。
全検査後にDownloads/results.zipの削除を試したがPermissionError/Errno1、元ZIP残存・削除未完了。このセッションのDownloads書込み制限/追加権限申請不可。回収済み原本保持、他のDownloads未変更。
詳細RECOVERED_RESULT.md、download_recovery_inventory.json、download_verification_report.json、recovered_analysis.json、opportunities.csv。固定L50/ZIP維持、性能追加0、候補採用/学習なし。

## 2026-10-02: 39判断の区間レビューと標的再選択案TF1の設計

ユーザー「続きお願いします」に対応。回収原本255/ZIP SHAを再確認して、全39判断/49標的行と残弾/自機追跡/キュー/自機・味方飛翔弾/後続敵E発射を照合。26連続区間を含む選択3 seed・4条件、独立試合や追加発射へ変換しない。
元選択敵E22、最小RNorm別標的へ自機弾8、MWS4、全39判断で判断時追跡あり。元試合の承認待ち時間後ceilサンプルで失探4（C01 435/438、C03 303、C04 513）。未来の追跡を候補入力にしない。
C01 F2の417/456/489 Fireは420/459/492キューに同登録時刻/標的、423/462/495でキュー空・失探、追加実発射なし。内部承認瞬間/公式指令ID不在で原因未確定。F1 327 Fireは喪失330より後のdelay5待ち、C02 201 Fireと216実発射の間には213の別指令があり紐付けない。C04 F3 444 Fire無近接発射だが447追跡あり、失探だけで説明しない。
lastShotTimesはFire指令時刻。435秒elapsed18は417からで、実400からの35秒と区別。履歴基準変更はTF1と混ぜない。

最初の候補TF1を設計: 正の元標的がlaunchable/同時条件を通りrange阻害した時だけ、同じ元条件を通る別観測標的から自機生存発射済み同標的弾がある対象を除外し、raw RNorm/index順に再選択。33判断（C01/C02/C03/C04=2/0/1/30）の事後見積もり。2判断は最小指標の既交戦標的を除外しても別候補があるため39−8=31ではない。
診断の真値分類/機体名/敵E判定は方策へ入れない。自機ミサイル観測のtarget全文は前計測で保存していないので、次の実装で観測と真値を照合するまで33件をActor可視根拠の確定値にしない。NN/LSTM追加呼出/しきい値/間隔/回避/承認設定変更なしの案。原deploy1回で履歴/前回行動更新し、未来のNN/軌跡変化は実測が必要。

候補のアダプタ案では生NN行動とeffective_deploy_actionの分離が必要。従来のNN行動==deploy入力仮定の検査器を明示対応し、targetだけの変更/制御との一致/初変更前一致を検査。候補全trace一致は要求しない。候補計算を行動秒数へ含め、3秒/RSS7.5GiBを緩和しない。
診断8＋新seed26100200の赤青2相手8=16試合の動作確認、次にseed26100210〜29/赤青2相手2案=160試合4回40の比較仕様を設計。H4主指標はseed赤青平均の対応差/SE、20単位。主正2SE、相手色別負2SE信号なし、全エラー欠損0/原票照合で独立追試候補へ。旧データ/診断混入なし、途中得点による停止/seed追加なし、SE0正差は根拠不足、採用自動化なし。

追加したのはanalyze.py/read-only HTML/JSON/CSV/設計と比較仕様のみ。候補/Notebook未実装、新対戦0、Agent/重み/報酬/依存/ZIP変更なし。次Agent変更にはRULESの変更前コミットが先行。現HEAD8a410aeで未コミット準備を保存済みとは扱わない。
解析件数/キュー照合/CSV/仕様/AST/JS構文成功、Chrome DevTools起動未確認で実画面検証失敗（詳細理由未確認）。対話HTMLを実ブラウザ検査成功とは報告しない。
詳細experiments/2026-10-02_target-fallback-review/result.md、analysis.json、opportunity_context.csv、review.html、CANDIDATE_DESIGN.md、comparison_plan.json、verification.json。正式no_candidate_selected/固定L50維持、性能追加0。


## 2026-10-02: TF1実装前のコミットが権限制限で失敗

続行依頼を受け、実装前に解析・設計・文書を保存するgit addを実行。
.git/index.lockの作成がOperation not permittedで拒否（終了コード128）、ステージ済み差分なし、HEAD8a410aeのまま。
Git管理領域は読み取り専用で、承認による解除も利用不可。RULES.md第1項の事前コミットを満たせず、Agentロジック変更には着手しなかった。
TF1/比較Notebook未実装、TF1軽量試験未実行、新規対戦0。既存ユーザー変更・Agent・重み・提出ZIPは保持。
Git書込み可能な環境で変更前コミット→実装/軽量検査→Kaggle疎通/16試合診断を再開。160試合は診断合格後、既存9試合の再実行不要。
詳細: experiments/2026-10-02_target-fallback-implementation/result.md


## 2026-10-02: 権限設定の読取り確認とGit再開手順

ユーザー続行依頼を受け、ユーザーconfig.tomlの対象4項目未指定/カスタムpermissions0、プロジェクト/確認したsystem設定ファイルなし、CLI0.159.3のon-request/workspace-write対応を確認。設定の選択元は未特定。設定値以外の内容・認証情報は出力せず、設定変更/別エージェント起動なし。
公式資料に基づき権限メニューAsk for approval、または通常ターミナルのcodex -C ... --sandbox workspace-write --ask-for-approval on-requestを再開手順として記録。on-requestでも.git保護は残り、必要なGit操作を承認する。上位管理制約があれば設定切替だけで解除される保証はない。
現在セッションの制約は未変更、TF1/Notebook未実装・新規対戦0。詳細はexperiments/2026-10-02_target-fallback-implementation/result.md。


## 2026-10-02: 事前コミット後にTF1実装と16試合CPU診断を準備

続行指示でGit add/commitを承認付き実行し、前段の解析・設計・記録を0583f52へ保存。大きなgzip原票はコミット対象から除外し保持。その後、実験専用の距離阻害標的再選択TF1を実装した。元の射撃条件/NN/LSTM/重み/承認設定を維持し、自機観測の生存発射済み同標的弾を除外。raw RNormを既存makeObsから再使用、原deploy本文1回、NN出力とeffective_deploy_actionを別々に記録・targetのみ変更を検査。

軽量検証成功: 実deployスタブ18不変更/2変更、MWS/履歴/raw行動/range呼出、キャッシュ欠損/古さ/非有限値・生存弾target欠損・getter履歴/RNG変更の拒否、makeObs/NN/reset/done呼出、保存4条件原票anchor、C02仮TF1全試合/初変更前照合、checksum再計算後の改ざん拒否、Policy+adapter3秒合計、4セル/代用16プロセスの順序/相手/失敗保存、helper/base/agent/weight/plan/原票SHAの回収検査。元RuleBased軽量テスト全通過。仮観測弾targetは検査器fixtureで真値から作ったもの。実Actor観測照合/提出互換性の根拠にしない。ローカルASRC/Ray/torch起動なし。

API preflightは通常DNSエラー、承認付き通信で接続。状態照会URL誤り404を修正、入力defence-ai4保存版2/defence-ai11保存版1のcompleteを確認。新規defence-ai14 pull403を不存在と即断せず、認証付き自分の全Notebook一覧13件と空の次ページに14なしを確認。CPU/Private/Internet Off/同Input2点/3h/実4セルSHAの開始要求を準備。API fixtureでPOST1回・保存版/設定/コード照合・二重送信拒否成功。**実POST未送信、TF1実対戦0**。

途中でユーザー「全承認モードに切り替えて」。OpenAI Docsの公式Permissions/Sandboxを確認し、現在会話は入力欄下→Full accessでのユーザー操作が必要と案内。未表示ならSettings/General/Permissionsで有効化後メニュー選択。権限切替ツールはなく、ユーザーconfig.tomlの権限4項目未指定・カスタムpermissionsなしを読取り確認のみ。設定変更0、切替済みとは扱わない。モデル変更なし。

次は15分以内のAPI事前照会更新→16試合診断を1回開始→成功/失敗の原票回収/全検査。旧shadow9試合再実行不要、160試合探索Notebookは診断合格後に準備。診断は性能標本へ追加せず正式no_candidate_selected/固定L50/ZIP維持。実観測弾target・将来NN/軌跡・強さ未確認。詳細experiments/2026-10-02_target-fallback-implementation/result.md、manifest.json、verification.json、api_verification.json、api_launch/。


## 2026-10-02: Full access確認後、TF1診断16試合をAPIで1回開始

実装保存cc0e075から続行。環境指示でdanger-full-access/approval never/通信有効を確認し、ユーザー設定変更なしでAPI実行。先行POST履歴なし、保存成果物SHAを確認（latest_preflightは再照会で更新）。入力defence-ai4保存版2/defence-ai11保存版1のcompleteと自分の全一覧に新規14がないことを再確認。
2026-10-02 15:35:40 JSTにdefence-ai14へPOST1回、保存版1/kernel136744924。実保存Notebook4コードセルSHA・CPU/Private/Internet Off/TPU Off/Input2点を読み戻し一致。要求10800秒、固定各試合600秒/行動3秒/7.5GiB。15:36:09 JST時点running、API failureMessageは空、起動Outputは15:36:25時点0ファイル/ログ0 bytes、原票と完走数は未回収。
post_once.lock/launch_report.json保持、POST再送/手動再実行不要。次は同保存版1終了後にfetch_kernel.pyで成功/失敗とも回収・固定manifest/全原票を検査。診断16試合は性能標本に加算せず、160試合は診断合格後に準備。固定L50/ZIP/正式no_candidate_selected維持。実観測missile.target照合/TF1実動作/性能/最終ZIP適合は未確認。詳細experiments/2026-10-02_target-fallback-implementation/launch_result.md。


## 2026-10-02: defence-ai14保存版1のTF1診断16試合を回収・再検査成功

ユーザー「回収してください」。API complete/保存版1/kernel136744924/実4セルSHA/CPU/Private/Internet Off/Input2点を確認、fetch_kernel.pyで408出力＋API4原本を回収。__pycache__15件を除外、62,377,556 bytes。新規POST/再実行なし、開始post_once.lock保持。
固定plan a1faae023eb132ccdc4dcd5baeee419dbbd6f19fee3966886cafe122c61f9931とhelper/base/Agent/全3入力重み/全原票SHA/実勝敗とscoreを照合し、標準ライブラリ検査成功。ローカルASRC/Ray/torchなし。16完走/8対・エラー0、2391.722631秒。最大初回ロード込みPolicy+候補計算0.3280768秒/RSS0.8923149 GiB、キュー欠損0。
自機観測missile.targetと真値の事後照合成功、選択4条件Aの候補機会2/0/1/30=33判断。TF1は7/8試合でtargetのみ15判断変更、各変更で同じゲートのFire承認を検査。全8対の初変更前物理/観測/raw NN/RNG一致、C02変更0は全試合一致。変更後の別軌跡を全試合一致と扱わない。
新seed26100200対H4は赤loss→win、青win→loss。標的変更15判断を追加15発へ変換せず、選択条件/1seed診断を性能標本に合算しない。performance_samples_added=0/auto_adopt=false、正式no_candidate_selected/固定L50/ZIP維持。次は設計済み20未使用seed/160試合の比較Notebook準備（本回収で作成/開始なし）、候補選定後は独立追試。診断16試合再実行不要。最終提出ZIP適合/GPU NaN解明は残る。詳細experiments/2026-10-02_target-fallback-implementation/recovery_result.md、recovery_verification.json、diagnostic_pairs.csv。


## 2026-10-02: TF1の未使用20 seed/160試合比較を固定し、第1回40試合を開始

続行指示で変更前保存d7b724fから比較を実装。診断済みhelper30 SHA・候補/Agent/重み/射撃条件を完全保持し、設計の全160カード/交互実行順を4分割40で固定。新plan3c160ed93b58719c6af4893a74381833aeb0dc839b55f12f0e7f8f3353779d84。自己完結4Notebook、両実行順の対照合、全40試合の原票回収検査、20 seed単位の対応差SE/部分結果not_evaluable、悪化/SE=0、API各回lockと前回までの回収・保存版検査を実装。4セル×4/代用160プロセスと原票/helper/重み改ざん・process/gate/pair/budget/time異常、欠損/重複/NaN/旧seed/順序、正負2SE境界、相手/陣営別悪化、POST1回/保存版2更新の検査成功。ローカルASRC/Ray/torchなし。
実装・検証ff0aed4へ保存後、APIでInput現在版2/1・completeと認証付き自分全一覧に15がないことを確認。17:25:32 JSTに新規defence-ai15保存版1/kernel136755213へPOST1回。17:25:36 running、実保存4セルSHA/CPU/Private/Internet Off/TPU Off/Input2点を照合成功。要求21600秒、試合600秒/行動3秒/7.5GiB。seed26100210〜14の40戦/20対、目安2〜4h（診断からの見積もり）。第2〜4回未開始、完走数/結果未回収。
post_once.lock保持、再送/手動再実行不要。次は同保存版1を成功/失敗とも回収・固定plan/全SHA/全40試合を検査し、第2回へ。全160回収前は性能not_evaluable、旧結果/診断16試合を合算しない。固定L50/ZIP/正式no_candidate_selected維持。H4正の2SE/SE>0/相手陣営悪化なしなら独立追試候補、探索から正式採用しない。最終ZIP適合/GPU NaNは残る。詳細experiments/2026-10-02_tf1-fresh/result.md、launch_result.md。


## 2026-10-02: TF1比較第1回を失敗のまま回収、12完走prefix検査成功

回収依頼で23:11:37 JSTにdefence-ai15保存版1/kernel136755213のAPI errorを確認。fetch_kernel.pyで335出力＋API4原本を回収、__pycache__15除外/63,152,489 bytes。実保存4セル/設定/Input2点/plan3c160ed93b58719c6af4893a74381833aeb0dc839b55f12f0e7f8f3353779d84/helper/base/Agent/全3入力重み/全SHAを照合。予定先頭12カード/6対の実結果・targetのみ・自機観測弾・初変更前一致・合計3秒/RSSを再検査成功。最大完走行動0.707256571秒/RSS0.880626678 GiB、全体4061.672717秒。ローカルASRC/Ray/torchなし。
13試合目12_26100211_Red_BenchMark_Aでruntime.runの試合全体600秒上限が停止理由。失敗1、未着手27、第1回未完了28。全160では未完了148。trace時刻1525秒/1525step、実step1秒、判断時刻1524秒。gzip4本の終了フッターなし、最終結果/metrics/manifest欠損。中断全JSON行を診断用に読んだが、完走/勝敗/全行動3秒やRSS順守と扱わない。原票最終で自軍4機/護衛、敵F2/護衛生存。ミッションmaxTime1800、停止まで進行あり、遅延原因は未確定。
weapon_pipelineのsample_interval_s=3はラベル、BenchMark実保存間隔1秒を確認。env.step保存なので「3秒サンプル」を全相手の実間隔と扱わない。今回固定helper変更なし。完了専用verify_results.pyはfailedを拒否、成功回収part1_recovery_report.jsonは未作成。失敗prefix用inspect_failed_part1.pyでpart_integrity=incomplete_failed/verified_parts=[]/next_part_allowed=false、性能not_evaluable/auto_adopt=false。
次は同カード全試合時間・記録負荷のKaggle診断と残り148カードの再開設計（未準備・未開始）。3秒/7.5GiB/重み/候補/ミッションを維持し、外側上限や記録の改定は別の固定計画として保存する。失敗原票を成功化せず、12完走を重複加算しない。第2〜4回開始/再実行なし、固定L50/ZIP/正式no_candidate_selected維持。詳細experiments/2026-10-02_tf1-fresh/part1_recovery_result.md、part1_failure_verification.json、part1_failed_partial_analysis.json。


## 2026-10-02: 600秒停止の同カード時間診断を固定し、2試合を開始

続行依頼で失敗時原票と12完走の時間を照合。BenchMarkは実env.stepが1秒刻みで、完走4試合のtrace snapshot/write等の計測時間112〜164秒。残差にはシミュレーション/観測/別logger/起動を含むため、600秒超過を記録だけの原因と断定しない。時刻1525/step1525まで進行しているがCPU速度/全完走時間は未確定。時間レビューと診断意図をf73f947へ事前保存。
元helper30件と固定L50/Agent/NN/LSTM/ミッション/射撃ゲートを完全保持し、追加3件でPolicy/env.step/trace/adapterのwall/CPU区間を入れ子exclusiveで記録する。停止したseed26100211/Red/BenchMark/通常Aをprofiled_full→baseline_fullで2回。両方全原票保存、外側上限だけ1800秒、行動3秒/RSS7.5GiB/候補計算0.25秒/全体3h維持。30秒程度のprogress checkpointと最終profileを保存。旧中断原票全保存済みprefix/RNGを照合し、2回の全物理/観測/raw NN/ゲート/RNG/結果一致を検査する。記録を省略した因果実験ではない。
ローカルでexclusive時間/例外復元/元呼出順・行動・RNG一致、中断prefix/改ざん拒否、実4セル・代用2プロセス/異常時停止/重複実行拒否、本評価加算0、API単一POST・保存版/実セル/設定検査に成功。ASRC/Ray/torchはローカル実行なし。Notebookと検査を51f977fに保存。API事前照会でInput defence-ai4保存版2/defence-ai11保存版1のcompleteと、新規16の不存在を自分全一覧で確認。
23:37:06 JSTにdefence-ai16保存版1/kernel136793470をPOST1回開始。実保存4セルSHA/CPU/Private/Internet Off/TPU Off/Input2点照合成功。23:37:45 JST時点running、failureMessage空、Output0/ログ0。目安30〜60分は未実測の見積もり、実完走数/時間内訳/旧prefix/全再現は未回収。plan13ad316df8a25e6b70aac54aef8f6fd1ba6d9701f1c276769390458477bc6faf。lock保持、追加Save & Run All/POST再送不要。
診断2試合は性能標本0、同カード完走を本評価へ代入しない。元160カードの先頭12件を原票再検査で1回だけ取り込み、index12〜159の148件を新しい外側上限で再開する条件付き設計を記録。上限・分割・取り込み検査器/再開Notebookは診断回収後に固定し、現時点で未実装・未開始。元15保存版1の失敗判定と原票/lockを保持。性能not_evaluable/固定L50/ZIP/正式no_candidate_selected維持。次は同保存版1の成功/失敗原票回収と全検査。詳細experiments/2026-10-02_tf1-time-diagnostic/result.md、launch_result.md、RESUMPTION_DESIGN.md。


## 2026-10-03: 時間診断保存版1を回収、1試合完走と照合不備を切り分け

回収依頼で01:10:34 JSTにdefence-ai16保存版1/kernel136793470のAPI errorを確認。保存実4セル/CPU/Private/Internet Off/Input2点を照合、fetch_kernel.pyで96出力＋API4原本/30,171,962 bytesを回収（__pycache__16除外）。新規POST/再実行なし。固定plan13ad316df8a25e6b70aac54aef8f6fd1ba6d9701f1c276769390458477bc6faf/helper33/base/Agent/全3重み/ZIP/環境/全原票を検査。
計測ありseed26100211/Red/BenchMark/通常Aはsimulation1800秒/1800stepでDraw、完走原票/結果/候補計算込み3秒/RSS/観測弾/ゲート/キュー検査成功。対戦エラー0、行動最大0.372259836秒/RSS0.882171631 GiB。ノート全体764.537038秒、計測器全体547.128941秒、fightログ538.445218秒。計測器process CPU545.997734秒。
停止はchecking_diagnosticのprefix_checkで、adapter_secondsしか除外せずmeasurement_secondsを残したこちらの照合不備。通常の実時間差を不一致として拒否し、baseline_fullは未開始、state.matches=[]/error_matches=1。これは対戦エラーとは区別する。元の代用検査はadapter時間差のみを試し、measurement秒の漏れを検出しなかった。保存版1のhelper/manifest/failure/原票を変更せず、元のエラーを再現した。
別の回収解析でfallback最上位のadapter_secondsとmeasurement_secondsだけを除外。旧中断原票SHAと元の固定prefix SHAを先に照合し、trace1526/decisions1525/fallback2036/pipeline1526行と初期RNGが完全一致。fallback2036判断すべてで時間2値のみ差異。他ストリームは全項目比較、time/raw NN/decision/RNG改ざん拒否を確認。旧gzip欠損を修復原票へ置換せず、旧失敗試合を完走化しない。ローカルASRC/Ray/torchなし。元の完了専用verify_results.pyはfailedを拒否、complete_recovery_report.json未作成。
exclusive内訳trace221.935647秒(40.56%)、env.step193.851442秒(35.43%、内側adapter除外)、Policy62.363639秒、adapter55.144822秒、初期化0.005929秒、その他13.827463秒。env.stepは物理だけでなく観測等も含む。記録省略の対照試験ではなく、記録なしの因果速度差とは扱わない。今回は同カードで600秒未満完走、旧600秒超過と両立するが旧区間計測がなくホスト速度等を原因と確定しない。
次は時間値照合を修正した別の固定計画で、未実行baseline 1試合のNotebookを準備。今回計測あり完走をSHA/出所再検査で取り込んで全再現/時間差を確認する。計測あり再実行不要、新Notebook/実行は今回なし。診断全体はfailedのまま、2試合全再現/残り148再開条件は未達。本評価は12完走/残り148・not_evaluable、性能加算0/固定L50/ZIP/正式no_candidate_selected維持。詳細experiments/2026-10-02_tf1-time-diagnostic/recovery_result.md、recovery_verification.json、recovery_inventory.json、inspect_recovery.py。


## 2026-10-03: 時間値除外を修正し、不足baseline 1試合だけを開始

続行依頼で31f9e00から着手し、診断意図をf94ab0bへ事前保存。元defence-ai16保存版1の100成果物を回収inventory SHA/サイズで再確認、計測ありの完走と3秒/RSS/ゲート等を再検査し、全trace/decisions/fallback/pipelineの行数・SHA、初期RNG/設定SHA、実結果を固定。fallbackの最上位adapter_seconds/measurement_secondsだけを除外し、他ストリームは全項目比較する。比較SHAを同梱するためInputは元2点、失敗Notebookを新しいInputには追加しない。旧helper/固定計画/原票/failedは保持。
実行は新規baseline 1試合のみ、seed26100211/Red/BenchMark/通常A。元30 helperをバイト一致で保持、追加baseline_verify.pyは照合だけ。固定L50/Agent/NN/LSTM/ミッション/ゲート/全記録を保持し、元fallback_validate.pyを起動。外側1800秒/全体10800秒、行動3秒/RSS7.5GiB/adapter0.25秒を維持する。新plan d97bcbfe68a75bce8142845077f4354859ca27eff0c7c39f2c00796e201091e8。
実原票の全fallbackで時間2値を変更した回帰検査と、NN/時刻/判断/RNG変更・欠損/追加・結果/RNG SHA変更・NaN拒否に成功。4セル/代用1プロセスの設定/各異常停止/重複セル拒否、実原票を複製した回収fixtureで固定SHAと直接全試合比較・failed/原票SHA不一致拒否、API単一POST/保存版設定/実セル/二重送信拒否に成功。Notebook生成の初回fixtureで比較元run_idも文字列置換してしまう不一致を検出し、OUT代入の置換だけに限定して埋込みspec一致を追加検査。修正後検査成功。ローカルASRC/Ray/torchなし、実baseline完走とは扱わない。実装/計画/検証をec454f6へ保存。
APIで入力defence-ai4保存版2/defence-ai11保存版1のcompleteと、認証付き自分の全一覧に新規17がないことを確認。01:48:21 JSTにdefence-ai17保存版1/kernel136806144へPOST1回。保存実4セルSHA/CPU/Private/Internet Off/TPU Off/Input2点を照合。01:49:11 JST時点running、failureMessage空、Output0/ログ0、実完走数/全再現は未回収。目安15〜30分は先行計測からの見積もり。post_once.lock保持、追加Import/Save & Run All/POST再送不要。
次は同保存版1を成功/失敗とも回収してAPI実版/セル/全SHA・計測あり原票との直接全比較を検査。別ホスト1対の時間差を純粋な計測器負荷や旧600秒超過の原因と断定しない。診断の性能加算0、元本評価12完走/残り148・not_evaluable/固定L50/ZIP/正式no_candidate_selected維持。計測あり再実行なし、旧16保存版1のfailed/原票/lock保持。残り148再開は今回回収合格後に計画を固定（未固定・未実装・未開始）。詳細experiments/2026-10-03_tf1-baseline-diagnostic/result.md、launch_result.md、manifest.json、verification.json、recovery_checker_verification.json、api_verification.json。


## 2026-10-03: defence-ai17保存版1を回収、時間診断2試合の全再現検査完了

回収依頼で10:31:56 JSTにdefence-ai17保存版1/kernel136806144のAPI completeを確認。実保存4セル/版/CPU/Private/Internet Off/Input2点を照合、fetch_kernel.pyで94出力＋API4原本/31,742,835 bytesを回収（__pycache__16除外）。新規POST/再実行なし。plan d97bcbfe68a75bce8142845077f4354859ca27eff0c7c39f2c00796e201091e8/helper31/base/Agent/ZIP/全3入力重み/環境/全原票と結果を再検査。
seed26100211/Red/BenchMark/通常Aがsimulation1800秒/1800stepでDraw/score0.5、1完走・エラー0。初回ロード込みPolicy＋adapter最大0.388204073秒/RSS0.884788513 GiB、観測弾target/ゲート/キュー検査成功。Notebook全体829.543003秒、外側プロセス574.441902秒、fightログ563.844881秒。
事前固定した全4ストリームの行数/SHA・初期RNG/設定/結果と旧中断prefix一致を再検査。計測ありdefence-ai16保存版1の出所/全原票SHAと完走を再検査して直接pair_checkも成功、全1801物理フレーム/NN/観測/RNG/結果が全試合一致。両方通常Aでtarget変更0。fallback最上位adapter_seconds/measurement_secondsだけをSHAから除外し、他項目は全比較。時間診断2試合の検査完了だが旧16の照合失敗/failed/原票/lockは保持。ローカルASRC/Ray/torchなし、診断は性能加算0。
計測ありfight538.445218秒に対しbaseline563.844881秒（＋25.399663秒）。別ホスト1対であり純粋な計測器負荷や旧600秒超過の原因とは断定しない。旧13試合目600秒停止と今回の外側574.442秒の小さい余裕を踏まえ、残り148は診断で使った外側1800秒を一律に採用する方針。行動3秒/RSS7.5GiBと元30 helper/Agent/NN/固定L50/ミッション/全記録は維持。
本評価12完走/残り148・not_evaluable/固定L50/ZIP/正式no_candidate_selected維持。次は旧先頭12原票の再検査・1回だけ取り込みと、元index12〜159の148件を同順序/20seed/統計で再開する新しい固定計画/Notebook/回収検査器を準備。今回は新規実対戦開始なし、診断2試合再実行不要。詳細experiments/2026-10-03_tf1-baseline-diagnostic/recovery_result.md、recovery_verification.json、recovery_inventory.json、recovery_checks/。


## 2026-10-03: 回収合格後、元12件を保持した残り148カードの実行計画を固定

回収結果をa6dbe83へ保存後、元defence-ai15保存版1の339原本SHA/サイズを再照合。元失敗回収報告のef0c712保存時とのbyte一致、先頭12カード/6対の順序/重み/全ファイルSHAを確認した。元160カードの20 seed・相手/陣営・A/TF1・交互順・統計設計を保持し、index12〜159の148件を重複なく19分割。旧12件はローカル回収と最終集計で1回だけ取り込み、Kaggle Inputは元4保存版2/11保存版1の2点とする。旧失敗Notebookを追加Inputへ入れる案を更新。
旧外側600秒の小さい余裕と診断済み1800秒を踏まえ、148件に外側1800秒を一律適用。1回8カード/Notebook21600秒（6h）、18回×8＋最後4＝19回、対の途中で切らない。最大対戦枠4hに復元/照合/出力用約2hを確保。行動3秒/RSS7.5GiB/adapter0.25秒・元30 helper/Agent/NN/固定L50/ミッション/全記録を維持。主H4対応差を20 seed単位で平均/SE、正の2SE以上/SE>0/相手陣営の負の2SE悪化なしから独立追試候補とする条件も元のまま。全160件未完はnot_evaluable。
新plan b184a65f14c1549b62cce6196fd979942a100fc14d1792114036c9544a5e0b6a。データSHA/カードの完全一致・20seed/順序・残り148の唯一性・対を切らない19分割・診断標本0・元失敗カードからの再試行を検査成功。旧失敗試行1件は履歴として保持し、診断2件とともに性能標本へは入れない。旧15/16/17の版/原票/lock保持。
固定したのは計画のみ。自己完結Notebook/12取り込み検査器/19回の回収・統計器/前回回収APIガードは未実装、追加対戦/POST0。次はこれらの実装と軽量異常検査→保存→API入力/設定照合→最初の8試合開始。本評価12完走/残り148・not_evaluable/固定L50/ZIP/正式no_candidate_selected維持。詳細experiments/2026-10-03_tf1-resumption-plan/README.md、manifest.json、verification.json、freeze_plan.py。

## 2026-10-03 — TF1の12完走を再検査して保持、残り148件の再開実装

変更前d0c945b、固定実行計画b184a65f…を変更せず実行plan 01e2219266eb57fa22c5e73855c17e840025161451a99114147b4ea21293ed76を実装。元339原本/旧版・実セル/設定/環境/Agent/重み/各12試合・6対を元検査器で再検査。旧runのfailed/エラー1を保持し、先頭完走12件だけを元index0〜11として取り込む。診断16＋2件・旧未完走1試行は性能に追加しない。

元index12〜159を19回（18×8＋最後4）の自己完結Notebookに固定。元30 helper/Agent/NN/LSTM/重み/射撃ゲート/ミッション/ログ/160カード/20 seed/対/順序/統計は変更なし。外側1800秒、Notebook21600秒、復元2700秒。行動3秒/RSS7.5GiB/adapter0.25秒維持。Kaggle Inputは元2点、旧12件の結合はローカルのみ。

19回全4セル・代用148プロセス、最後4件、process/gate/pair/budget/helper/time異常、原票/重み/helper改ざん、回収実版/全inventoryの出所、旧12件の二重加算/カード/回/run重複・欠損/NaN/旧plan拒否を検査成功。20 seed SEは独立値と一致し、元40×4形式に別に組み立てた160件fixtureの集計と完全一致。相手/陣営別悪化・SE=0・2SE境界、前回未回収での次回開始、古い事前照会/ソース差替え、POST二重送信/応答不明後再送を拒否。ASRC/Ray/torch起動なしで提出互換性の保証ではない。

新規defence-ai18へ第1回8件を一度だけ開始する実装。以降は同kernel保存版を更新するが、前回までの成功報告だけでなく原票も再検査する。POST lockは送信前保存し、応答不明ならGET調査のみ。全160件回収前not_evaluable、探索候補に独立追試が必要。正式no_candidate_selected/固定L50/ZIP維持。実装保存/API照合前の新規POST0・実完走追加0。
[実装・検査・手順](../experiments/2026-10-03_tf1-resumption/README.md)。

## 2026-10-03 11:15 JST — TF1再開第1回8件をAPIで一度だけ開始

実装・検証を9fd52c4へ保存し、339原本/旧12件を再検査した上で、Input defence-ai4版2/defence-ai11版1のcompleteと認証済み自分の全一覧からdefence-ai18未存在をGETで確認。11:15:22 JST、POST前lockを保存して1回だけ送信、新規kernel136850673/保存版1を開始した。11:16:22 JST時点running、起動出力0/ログ0。要求SHA/Git保存/実4セルSHA/CPU/Private/Internet Off/Input2点を読戻し検査成功。

元index12〜19、seed26100211赤青BenchMarkと26100212赤青H4、各A/TF1の8件。元160カード/20 seed/対/交互順/統計を維持。外側1800秒、Notebook6h、行動3秒/RSS7.5GiB/元30 helper/Agent/固定L50/全原票維持。目安1〜2hは未実測。追加実完走・性能は未回収、本評価12件/not_evaluable、8実行中/140未開始。正式no_candidate_selected/固定L50/ZIP維持。

次は同保存版1の原票を回収し、実版/全SHA/8試合・4対/旧12件を検査。成功なら累計20/160を記録して保存版2へ進む。前回までの原票再検査合格を次回開始条件とし、未回収・不完了・エラーは成功にしない。追加POST/手動再保存は不要。旧15/16/17のfailed/原票/lockは保持。
[開始記録・検査・次の回収](../experiments/2026-10-03_tf1-resumption/launch_result.md)。

## 2026-10-03 — defence-ai18の構築失敗を回収、旧イメージ固定と2系統計画へ改訂

ユーザーがエラー回収・修正再実行と並行評価を依頼。69出力＋API4原本/22,981,071 bytesを回収して全SHA/実版/セル/CPU/Private/Internet Off/Input2点/元helper30/base/Agent/全3重み/ZIPを再検査。新規18版1は環境復元段階で/usr/bin/python3.10不在、対戦開始0・対戦エラー0・構築エラー1。元17の成功イメージdafd4ce…と新18の81b1e7…が異なる。failed/原票/lockを保持して840f810へ変更前保存。

公式APIのdocker_image/docker_image_pinning_typeを確認し、要求へ旧dockerImageとoriginal指定を追加。system_fingerprintや指定バージョン検査を緩めず旧環境へ固定する。af255a2で0対戦復元確認のコード/fixtureを保存。最初の事前照会403処理でローカルurllib importのUnboundLocalErrorを検出し、POST前に停止（送信0）。importをモジュールへ移動し、403不存在証明/ページングの実分岐fixtureを追加して合格、e87f992へ保存した。

18:33:56 JST、defence-ai19版1/kernel136890775をPOST1回開始し、実旧image/4セル/CPU/Private/Internet Off/Input2点を照合。環境復元/指定ライブラリ/固定L50の回収成功を本評価開始条件とする。診断対戦0・性能加算0。

ユーザー指示で従来の全過去回収待ちを改訂、19回の独立8件（最後4）を奇数76件/偶数72件の2系統へ分ける。148には今回8の再試行を含み、その先は140。元160カード/20 seed/対内順序/元30 helper/Agent/重み/統計を維持し、独立対の壁時計順だけを並行化する。各系統の過去原票再検査後に次を開始、片系統失敗でも全新規開始停止、実行中の別系統は保持・回収。19回/148カード一度ずつ・同時2件・不明POST再送禁止・実行中再送なし・停止/失敗ガードのfixture合格。ローカルASRC/Ray/torchなし。計画1c29ee2d6aa3617e48444a82087186f981bb31cb597efd915a9fc432a6773c5a。

監視器はローカル標準ライブラリで実状態/原票検査と順次起動を行い、Gitは変更しない。監視のMac/ネットワーク停止時は開始済みKaggleのみ継続、次回起動・回収は監視再開待ち。全160原票回収前は性能not_evaluable、正式no_candidate_selected/固定L50/ZIP維持。
[修正・並行計画・検査・運用](../experiments/2026-10-03_tf1-image-pinned-parallel/README.md)。

## 2026-10-03 18:46 JST — 旧image復元検査合格後、2系統を開始し自動回収・順次起動を継続

defence-ai19版1/kernel136890775はAPI complete。73出力＋API原本6件の版/旧実image/4セル/CPU/Private/Internet Off/Input2点/全SHA/指定ライブラリ/固定L50/元helper30を回収検査成功。対戦0・性能加算0、b2d915bへ保存してから本評価開始。

18:46:08 JSTにdefence-ai18版2/kernel136850673で元index12〜19の再試行8件、18:46:44 JSTにdefence-ai20版1/kernel136892103でindex20〜27の次8件を各POST1回で開始した。18:52:46 JST両方running、実旧image/実4セル/CPU/offline/Input2点を再検査成功。旧18版1の原票・failed・lockは別に保持。元Notebookのコード/30 helper/Agent/固定L50/160カード/20 seed/対内順序/統計は保持し、独立対の壁時計順だけを並行化。外側1800秒/全体6h/行動3秒/RSS7.5GiB維持。

監視器をPID24328で開始し、初回の未開始数表示が開始直後だけ2件多くなる不備を修正。accepted jobをattemptedへ反映するfixtureを追加、元回収検査器8ファイルのSHAも開始条件へ追加して67341c9へ保存。Kaggleの2実行を保持したままPID24467へ監視を再開し、再POST0・2running/17回未開始を確認。caffeinate -i -w 24467で監視中のみidle sleepを抑制（PID24535）、終了時解除。画面/手動sleep/蓋閉じは変更しない。

148件は再試行8を含む。16件実行中/132件未開始、旧12件のみ検証済み・性能not_evaluable。各系統の原票再検査後に次を開始、失敗検知で全新規開始停止、既に動く別系統は完了を待って回収。監視器は原票/検査報告/集計をディレクトリへ保存しGitを変更しない。Mac/通信停止時、Kaggle開始済みのみ継続する。

全体目安7〜10hは旧12完走平均H4約224秒/8件、BenchMark約349秒/4件と復元270秒/回から、奇数76件約6.9h・偶数72件約6.4hの単純予測に余裕を加えた未実測値。実完走・性能改善は未確認で、全160原票の再検査まで判定しない。正式no_candidate_selected/固定L50/ZIP維持、採用には独立追試が必要。
[開始・実検査・監視・見積もり](../experiments/2026-10-03_tf1-image-pinned-parallel/launch_result.md)。


## 2026-10-03 20:12 JST — TF1の並行第1・2回を回収・再検査、累計28/160

回収依頼で監視器PID24467の保存済み第1・2回原票を元verify.aggregate()で独立に再検査。defence-ai18版2/kernel136850673とdefence-ai20版1/kernel136892103はAPI complete。各240出力＋API6原本、計492成果物/113,243,225 bytesの全SHA/サイズ・実版/旧image/4セル/CPU/Private/Internet Off/Input2点・指定環境・元helper30/Agent/固定L50/全入力重み/ZIPを照合。16試合・8対の全原票/結果/初変更前物理/観測/NN/RNG一致が成功、自機観測弾target照合成功・キュー欠損0。検査ソースのGit保存状態・SHAも確認。ローカルASRC/Ray/torch起動なし。

各8完走・対戦エラー0。Notebook時間2671.252809秒/2752.313106秒、行動Policy＋adapter保守的合計最大0.662051099秒/0.463303793秒、RSS最大0.888076782/0.884883881 GiB。外側試合最大556.434238秒/547.449288秒、行動3秒/RSS7.5GiB/外側1800秒を維持して完走。2回の実測で今後の時間・全提出検査完了を保証しない。

旧339原本・12完走/6対も再検査して一度だけ結合。本評価28/160・14対・not_evaluable。旧未完走1試行/旧18版1構築エラー1/診断18件/環境確認0試合を加算せず、正式no_candidate_selected/固定L50/ZIP維持。全160原票を再検査して元20 seed統計へ進め、採用には独立追試が必要。途中結果で順序/seed/候補/終了条件を変えない。

監視器は系統内の原票検査後に、第3回defence-ai21版1/kernel136897145を19:39:05 JST、第4回defence-ai22版1/kernel136897246を19:40:07 JSTに各POST1回開始。20:11:24 JSTのGETで両方running・実版/旧image/4セル/設定/Inputを再確認、PID24467とcaffeinate PID24535も稼働。残り132件＝16実行中＋116未開始。今回の手動POST0、既存監視を継続。生のcontroller状態/log/aggregate/最新statusをGitへ追加せず固定snapshotを保存。gzip/重み/ZIPと重複helper/payloadは元byteをローカルに保持。
[回収結果・検査・API実状態](../experiments/2026-10-03_tf1-image-pinned-parallel/recovery_through_02.md)。


## 2026-10-03 22:59:44 JST — 依頼時点の完了分だけ回収・再検査、TF1累計76/160

「現段階で完了しているのだけ回収して」の依頼を受け、2026-10-03 22:55:48 JSTのcontroller確認で完了1〜8回を固定。監視器がfetch_kernel.py経由で回収済みの原票を再検査し、前回の1〜2回に加え3〜8回の48試合/24対を記録。第9・10回は実行中のため今回対象外、終了待ち/手動POST/再実行0。既存監視PID24467とcaffeinate PID24535を保持。

API照会2026-10-03 22:56:04 JSTで1〜8回completeと実版/旧image/4セル/CPU/Private/Internet Off/Input2点を確認。3〜8回は各240出力＋API6原本、1476成果物/313,548,440 bytes。1〜8回全体1968成果物/426,791,665 bytesの全SHA/サイズ、指定環境/元helper30/Agent/固定L50/ZIP/全入力重みを元検査器で照合。64試合/32対の全原票・結果/初変更前の物理/観測/NN/RNG一致を独立に再検査成功。観測弾target照合成功/キュー欠損0、検査ソースの保存状態/SHA合格、ローカルASRC/Ray/torchなし。

追加48試合は対戦エラー0、行動Policy＋adapter保守的合計最大0.742905389秒/RSS最大0.901958466 GiB、外側試合最大554.451077秒。行動3秒/RSS7.5GiB/外側1800秒を維持。旧339原本・12完走/6対も再検査して一度だけ結合、累計76試合/38対。全160原票までnot_evaluable、診断18件/旧未完走1試行/旧構築失敗1/環境0試合は加算しない。固定L50/ZIP/正式no_candidate_selected維持、途中結果で順序/seed/候補/終了条件を変えず、採用には独立追試が必要。

API照会時点は9回defence-ai27版1/kernel136912920と10回defence-ai28版1/kernel136910491がrunning、残り84＝16実行中＋68未開始。今回は完了分だけで終了し、既存監視の自動回収/検査後の次回開始は継続。元gzip/重み/ZIP/重複helper/payloadはbyteを変更せずローカルに保持。生controller状態/log/aggregate/latest-statusをGitへ追加せず固定snapshotを保存。
[今回の回収結果・対象固定・検査・API](../experiments/2026-10-03_tf1-image-pinned-parallel/recovery_through_08.md)。


## 2026-10-04 05:18:21 JST — TF1全160原票を回収・再検査、2 SE未達で採用しない

回収依頼時、監視器は19回すべてcomplete、追加84件を含む全148再開原票が取得済み。APIで全19回の実保存版/旧image/4セル/CPU/Private/Internet Off/Input2点/completeを確認。旧339原本/12完走/6対・環境復元確認と、19回の全SHA/サイズ/指定環境/元helper30/Agent/固定L50/全入力重み/ZIP/148試合/74対を独立に再検査成功。一度だけ旧12件を結合し、元index0〜159の160試合/80対・対戦エラー0。観測弾target/射撃ゲート/初変更前物理/観測/NN/RNG一致、変更0の全試合一致、キュー欠損0を確認。検査ソース保存状態/SHA合格、ローカルASRC/Ray/torchなし。今回追加84件は2622成果物/579,022,706 bytes、19回全体4590成果物/1,005,814,371 bytes。

全160原票の検査後に元20 seed集計を再実行し、監視器最終集計と完全一致。別算術でも赤青平均を20 seed単位で対応させた差/SEが一致。通常A対H4平均0.518727755/SE0.044848818、TF1対H4平均0.575488893/SE0.037688507、TF1−A＋0.056761138/SE0.048222585＝1.177065 SE。対BenchMarkは通常A0.570629880/SE0.030247134、TF1 0.574559270/SE0.031761099、差＋0.003929390/SE0.029342924＝0.133913 SE。事前固定した主H4正の2 SE基準に届かず、独立追試候補なし/no_candidate_selected。相手/陣営別の負の2 SE悪化フラグはない。平均上昇を効果確定とは扱わず、今回はTF1を採用しない。固定L50/ZIP/正式no_candidate_selected維持、提出物更新なし。

再開148試合の行動Policy＋adapter保守的合計最大0.742905389秒/RSS最大0.901958466 GiB/外側最大661.584138秒。行動3秒/RSS7.5GiB/外側1800秒を維持。旧600秒超の完走もあり、行動制限と試合全体の上限を区別する。旧未完走1試行/18版1構築失敗1/診断18件/環境0試合を性能へ加算せず、元failed/原票/lock保持。全20 seed/160カード/対内順序/統計を維持、途中結果による追加seed/終了変更なし。

再開2026-10-03 18:46:08 JST〜監視器最終complete 2026-10-04 03:19:00 JST、2系統/復元/API/回収検査込み8時間32分51.9秒。実行中/未開始0、監視器PID24467/caffeinate PID24535終了を確認。今回手動POST/再実行/追加試合0。生のcontroller状態/log/aggregate/latest-statusを追加せず固定snapshotを保存、gzip/重み/ZIP/重複helper/payloadは元byteでローカル保持。次は原票から不安定な条件を分析し別仮説を設計する。最終提出ZIPの残検査も必要で、全CPU検証完了とは扱わない。
[全回収結果・性能・根拠](../experiments/2026-10-03_tf1-image-pinned-parallel/final_recovery_result.md)。


## 2026-10-04 — TF1全160件の事後診断、次は共有ミサイル観測の再現診断

続行依頼を受け、変更前状態f400905の全160試合/80組を解析。新しい対戦/学習/Agent/重み/報酬/ZIP変更は0。再現可能な標準ライブラリ解析器をexperiments/2026-10-04_tf1-postmortem/へ作成し、解析で読む541ファイルのSHAを元検査報告/試合manifestと照合。各160試合の実発射数、TF1の210変更判断/初変更時刻、80組の得点差が元metrics/fallback/相手別最終集計と一致。CSVを別読込して上昇31/低下24/同点25も一致。変更なし9組はスコア/勝敗/発射数も同じ。

対H4は上昇15/低下14/同点11、勝→負4/負→勝8。主差+0.056761/SE0.048223=1.18 SEの不採用判断を維持。4つの勝→負ケースの敵護衛向け実発射は通常2/3/4/2からTF1全0へ変化。ただし護衛→戦闘機の初変更にも改善例があり、一律の切替禁止や真値E名での入力条件を採らない。標的欄はlast_action_obs、Fire指令はlastShotTimesへ戻るため、固定NNでも後続観測/操縦/軌跡が変わり得る。敵護衛射撃の喪失だけから弾不足/操縦/追跡のどれかを原因と確定しない。

210変更中、同標的の他味方の生存弾が真値で57判断、同時刻の他Actor自機弾観測合算で51判断。合算で条件を広げると50判断で代替なし/1判断で別候補だが、新TF2の勝敗に変換しない。真値と合算の弾数差10判断、そのうち真値あり・合算0は6判断。受信Actorの共有target UUIDは前回側録にない。コードのextractFriendMissileObservables()はourObservablesから既存mslsを作ることを確認でき、利用経路はあるが実共有UUIDの完全性は未測定。初変更時に味方弾のある10組は上昇2/低下3/同点5/平均差−0.024363だが、相手混合の事後小集団で性能検定にしない。勝→負4組は初変更の味方弾0/MWS0で、この仮説が全悪化を説明するとは扱わない。

同機・同標的の指令後delay+3秒以内の近接発射なし30判断、承認時刻以降の3秒サンプルで追跡なし37判断、MWS23、キュー非空0。公式指令IDがなく近接指令/実発射の因果対応を確定した値ではない。210判断を独立210試合や追加210発に変換せず、性能標本追加0。

次案TF2はTF1の自機同標的弾除外を、既存受信Actor共有mslsの生存/発射済み弾のUUIDへ拡張する単一条件。まず6条件×元TF1/同じ行動+別側録＝12試合の読取り診断を設計。悪化/改善/重複/真値差/変更0を含め、全物理/NN/観測/RNG/結果の再現・共有観測時刻・死んだ射手の弾を確認してから候補実装へ進む。次の条件付き案は6ケースA/TF2の12診断→未使用20 seed26100410〜29の160比較（20×8案）。候補Agent/Notebook/新実行計画は未実装・未実行、JSONは設計仕様。元L50/しきい値/間隔/操縦/MWS/承認待ち/履歴/3秒/7.5GiB/旧image/元Inputを維持、事後ログを反実仮想の性能へ変換せず、採用は独立追試が必要。

全80組と210判断のローカル対話HTML/CSVを生成、JSON埋込一致とJavaScript構文成功。headless Chromeの実操作検査は40秒でタイムアウト、実描画/操作未確認をbrowser_verification.jsonへ保存。元原票を書き換えず、正式no_candidate_selected/固定L50/ZIPを維持。最終提出条件とGPU NaNの残作業も維持。
[結果・全80組・原票SHA](../experiments/2026-10-04_tf1-postmortem/result.md) / [次の診断仕様](../experiments/2026-10-04_tf1-postmortem/next_plan.md)。


## 2026-10-04 — TF2を診断から160比較まで無人監視で準備

ユーザーが長時間PCを触れないため、前回同様に全試合を並行監視で一貫実行するよう明示依頼。変更前830bc74を確認し、元30helper/実Agent/固定L50/ZIP/旧image/Input/3秒/7.5GiBを維持する別計測・候補選択・検査helperと26 Notebookを作成。元計画は診断後実装だったが、無人で進むためTF2を事前に待機実装して検査・保存、実有効化は全12受信診断の回収・再現検査成功後のみ。監視中のソース変更/Git自動操作/候補自動採用は行わない。

共有受信キャッシュourObservables/mslsから生存・発射済み弾と実target UUIDを採取、独立正規化器が元ID表のcopyだけを読む。公開JSONに送信時刻は残らないため、データリンク送信時刻を計測したとはしない。キャッシュのミサイルmotion.time(TT)を実測し現在との差0〜1秒、無効/0 UUID・欠損・msls集合不一致を停止条件へ固定。死んだ射手の生存弾も読取り診断の通過条件。物理真値は回収後の照合にだけ使用。TF2は元TF1選択へ共有同標的弾除外を追加する単一変更、他のゲート/NN/制御/履歴/承認待ちを保持。TF1内部ログschemaを保持し、実variantはカード/shared_manifest.modeに区別する。

job1〜3でTF1/同じTF1+側録の12診断、job4〜6でA/TF2の12診断。各最初1対が完走・原票検査後に残り2本をCPU2系統で開始。全24診断後のみjob7〜26で新seed26100410〜29×赤青×H4/BenchMark×A/TF2の160件、20回×8件を2系統で並行。各系統の原票再検査、段階/初1対の通過、全失敗で新規開始停止・既存別系統保持、POST一度lock・応答不明再送禁止を実装。全26/184カード、UUID・鮮度・死射手/非変更、実ASTアダプタtargetだけ変更、単送信/応答不明lock、全原票fixture再現、全160/24診断必須・SE/悪化/自動採用なしの軽量8群に合格。ローカルASRC/Ray/torch起動なし。

Input defence-ai4版2とdefence-ai11版1のcomplete、defence-ai38新規不存在を認証GETで照合、開始前POST0。実Kaggle完走は未確認、性能not_evaluable・固定L50/ZIP/正式no_candidate_selected維持。原票/進捗は実験ディレクトリへ保存しGitに自動追加しない。前回8時間33分＋24診断から全体10〜14時間程度は未実測予測で、完了時刻を保証しない。Mac/通信の継続が必要、監視中idle sleepだけ抑制する。
[実装・固定仕様・検査・監視手順](../experiments/2026-10-04_tf2-unattended/README.md)。


## 2026-10-04 06:19 JST — TF2の最初の診断を開始、無人監視を継続

実装・軽量8群を2a6a4b9へ保存、Git/SHA guard成功後06:17 JSTに監視器PID33502を起動。caffeinate -i -w33502のPID33503で監視中だけidle sleepを抑制。最初のTF1/TF1+共有側録の2試合（seed26100213/Blue/BenchMark）を新規defence-ai38版1/kernel136953050へPOST一度開始。06:19:31 JSTのGETでrunning、実保存4セルSHA/旧image/CPU/Private/Internet Off/TPU Off/Input defence-ai4版2とdefence-ai11版1を照合。監視器とcaffeinateの稼働確認。実環境復元/対戦完走は未回収、検証0/184・性能0/160/not_evaluable。

最初1対の回収・原票検査後に残り10受信診断を2系統で進め、全12成功後に最初のA/TF2診断→残り10動作診断、全24成功後だけ新160比較を2系統で実行する。新規開始/回収/同系統既往原票再検査/途中・最終集計を監視器が行い、どの失敗でも全新規開始停止・既存別系統は保持して回収。POST応答不明は再送せず停止。候補自動採用/Git自動操作/提出物変更なし、固定L50/ZIP/正式no_candidate_selected維持。最終提出条件・GPU NaNの残作業も保持。手動sleep・蓋閉じ・Mac/ネット停止では未開始jobの自動開始/回収が停止、開始済みKaggleのみ継続。
[開始の固定検査記録・手順](../experiments/2026-10-04_tf2-unattended/launch_result.md)。


## 2026-10-04: TF2初回の検査器エラー回収、完走2診断を再検査して無人再開

**決定事項**: 旧failedを保持し、検査器のプロセス固有UUID文字列比較をlabel/参照共有関係比較へ修正。変更前3b31090。完走済みTF1/TF1Sの2試合だけを診断として再利用し、残り182件を新監視器で再開する。

**根拠**: API error・summary failed/error1を記録した126原本をSHA/保存版/コード/環境で検査。両対戦は1800step完走・Action failures空、全4原ストリーム一致。座標IDの文字列は新プロセスで変わり、同一パス同士だった旧fixtureで不備を検出できなかった。修正後は2実プロセス/保存TF1の全再現に加え、共有参照変更・label alias・行動改変を拒否する軽量10群で検証。

**条件**: 元30 helper/実行器/計測器/TF2方策/Agent/L50/ZIP/Input/旧image/3秒/7.5GiBを変更しない。job1の再POSTを禁止し、旧Notebook失敗を成功へ書き換えない。2診断を本比較へ加算しない。読取り12→動作12→新seed160を最大CPU2系統・原票再検査で通過し、異常で新規開始停止。正式採用なし、性能0/not_evaluable。ユーザーの長時間不在・全段階監視と再試行の指示に基づき継続、追加承認なし。

[原因・修正・監視手順](../experiments/2026-10-04_tf2-recovery/README.md)。

**再開結果（07:02:40 JST）**: 修正3566f8b保存後に監視PID34307/caffeinate34308起動。defence-ai39/40各版1へPOST一度、kernel136955815/136955837、両runningを保存実4セル/旧image/CPU/Private/offline/Input2点でGET照合。旧2診断を一度だけ取り込み、次10診断を並行開始。後続172は検査条件付き待機、性能0/not_evaluable・自動採用なし。[開始証拠と無人継続](../experiments/2026-10-04_tf2-recovery/launch_result.md)。


## 2026-10-04 16:12 JST — TF2完了分152件を回収・独立再検査、性能判定は全160比較後

ユーザーの回収依頼に対応し、監視器が取得済みの完了job1〜20・22を固定して全原票を再検査。確認中に完了したjob21の8件も追加検査。新規150試合＋再利用2診断＝152件、診断24/24・本比較128/160（64対/16 seed）・今回エラー0。新規21 Notebookの5038成果物/965,339,362 bytesと旧126原本の全SHA/版/4セル/旧image/CPU/Private/offline/Input/環境/元helper30/追加helper/Agent/L50/ZIPを照合。全物理/NN/RNG/共有UUID/targetだけ変更/初変更前一致/元診断再現を再検査合格。最大行動保守的合計0.892195954秒/RSS0.898059845 GiB、記録された外側時間最大684.594813秒。制限3秒/7.5GiB/1800秒を維持、ローカルASRC/Ray/torchなし。

全160原票までnot_evaluable、途中得点で計画/seed/順序/採否を変えない。固定L50/ZIP/正式no_candidate_selected、旧38のerror/failed/error1/原票/lockを維持。16:12:27 JSTにdefence-ai61版1/kernel137002533がrunning、残り32のうち8実行中/24開始待ち。既存監視PID34307/caffeinate34308を継続、手動POST・再実行0。次は完了分回収、全160後に固定20 seedの対応差/SE。
[回収と検査・次の状態](../experiments/2026-10-04_tf2-recovery/recovery_20261004_1558.md)。


## 2026-10-04 18:32 JST — TF2全184原票の回収・再検査完了、主指標0.975 SEで不採用

残りjob23〜26の32試合/16対を追加記録し、診断24＋本比較160件/80対/20 seedを完了。新規25 Notebookの6074成果物/1,153,202,601 bytes、再利用元126原本、全184原票を実版/4セル/旧image/CPU/Private/offline/Input2点/全SHA/環境/元30 helper/追加helper/Agent/L50/ZIPで照合。全診断対と比較80対の初期状態/物理/NN/RNG/行動/ゲート/共有UUID/初変更前一致・保存TF1/A再現を既存検査器で独立に再検査成功。比較全160の重複/欠損0、診断と旧TF1評価を性能に加算しない。

固定20 seedの陣営平均を標本とし、sum/平方偏差による別算術の平均/対応差/SE、勝敗数を元集計と1e-12許容内で照合。通常A→TF2の対H4平均0.609135788→0.634191929、対応差+0.025056140/SE0.025700087＝0.974943775 SE。対BenchMark平均0.605008474→0.614082987、差+0.009074513/SE0.023478926＝0.386496075 SE。主指標の正の2 SE基準に届かず、改善は未確定。相手/陣営の負の2 SE悪化フラグなし。今回はTF2不採用、独立追試候補なし/no_candidate_selected、固定L50/現行Agent/ZIPを維持。TF1とはseedが異なり平均の直接比較で優劣を決めない。

対戦エラー0、最大行動保守的合計0.892195954秒/RSS0.898059845 GiB/記録された外側時間684.594813秒。3秒/7.5GiB/1800秒を維持し、ローカルASRC/Ray/torchなし。旧38のAPI error/failed/error1/原票/lockは保持、旧2診断を一度だけ再利用。今回手動POST・追加対戦・新規学習0。監視は18:15:06 JSTに11時間14分42.6秒で正常終了、PID34307/caffeinate34308終了・実行中/未開始0。次は原票の事後診断と別仮説の設計、提出前確認・既知依存整合性・GPU NaN等の残課題は従来記録を維持。
[最終回収・性能・全検査とCSV](../experiments/2026-10-04_tf2-recovery/final_recovery_result.md)。

## 2026-10-04 — TF2事後診断、重複条件の追加を急がずNN射撃入力の影響を切り分ける

ユーザーの継続依頼に対応し、回収済み本比較160試合/80組の192変更を解析。元全184件の最終検証報告を固定、解析の消費1104原票とNN比較の305出所（共通を含む）をSHAで照合。実受理指令A947/TF2966・実発射計1665・全192ゲート/同時刻/Actor/UUID参照/元統計、CSV・JSONを独立再検算。20 seedの赤青平均の対応差/SEは元結果と一致。上昇39/低下23/同点18、変更なし8組の結果も一致。終端で初出した死亡弾の標的不明1発を保持し、推測しない。

全192変更で同標的生存飛翔弾は受信観測/物理とも0。承認待ち6判断・他機同時指令16判断は残るが、初変更時に同時指令の4組は上昇3/同点1/低下0。最大悪化の26100412/Blue/BenchMarkは変更1回で勝ち→負け、重複/承認待ち/MWSなし、近接発射と承認後追跡あり。重複追加除外だけを次候補へ採用する根拠は不足。MWSありや敵護衛→戦闘機の切替にも改善例が多く、一律禁止しない。保存軌跡への選択再計算の抑制機会A156/TF2117・再標的各4回を新しい発射数/勝敗へ変換しない。

評価済み20 Notebookの実agent_config/Agent/Policy/model_config SHAを確認し、前回射撃6入力がNN観測に含まれることを確認。初変更までの元NN行動/parent特徴は全組一致。変更72組のうち次判断の変更機を比較可能な71組すべてに入力差、残る1組は両方で変更機が次判断に不在。共通記録区間の後続turn/pitch分岐70組、次の3秒後から6組、最初の変更機自身の分岐53組。入力差・lastShotTimes・追加弾・戦況が同時に変化するため、これを原因確定や強さの証拠にしない。

次は6条件×元TF2/同じ行動＋推論前側録の12診断、その原票一致後にKaggle CPU別プロセスで同一実観測/hidden/Python・NumPy・torch RNGを復元し、射撃6値だけ無射撃one-hotへ変える1判断の再推論を設計固定。元行動再現と同入力の陰性対照を条件とする。方策候補/Notebook未実装・未実行、新規対戦/学習/性能標本追加0、正式no_candidate_selected/固定L50/ZIPを保持。次候補の自動採用や事後小集団からのしきい値調整なし。提出前残課題は従来どおり。

対話HTMLを生成し、JS構文・埋込み80組/192判断・絞り込み/リセット/例選択の検査成功。実ブラウザ描画は未確認。ローカルASRC/Ray/torchなし。監視終了済み・実行中/待機中0。
[診断原票・全組・検算](../experiments/2026-10-04_tf2-postmortem/result.md) / [次の固定仕様](../experiments/2026-10-04_tf2-postmortem/next_plan.md)。

## 2026-10-04 — TF2射撃履歴入力の診断を実装、元行動の完全再現を次段階条件にする

継続依頼に基づき、変更前dbaf901へ保存し、固定6条件の元TF2/推論前側録付きTF2計12診断、全12独立回収検査後の9スナップショット1判断再推論を実装。初変更機5機と変更0対照4機、対象時刻174/228/198/207/273/300秒を固定。今回のTF2保存原票6条件を実SHAでアンカー化。元30 helper/共有TF2 4 helper/Agent/L50/ZIP/旧image/依存版/3秒/7.5GiB/1800秒を保持、追加計測・検査・監視は別ディレクトリ。

全実NN観測/Agent別hidden/推論前後のPython・NumPy・torch RNG/元行動/空間・step引数をコピーし、RNG/元観測不変をその場で検査。書込みは行動時間の計測外、コピーは元Policy時間に含まれる。Kaggleの別プロセスで同一入力/hidden/RNGへ戻し、元行動・実hidden遷移・RNG advanceの完全再現と同入力再計算一致を条件に、射撃6入力のみ無射撃one-hotへ変更したlogits/行動/hiddenを記録。対照4機は同入力のみ。元原票/NN/物理/共有観測/射撃/キュー/RNG/結果の一致、保存TF2全再現を回収時再検査する。

最初1対の検査成功後だけ残り10をCPU最大2系統、全12成功後だけ再推論へ進む4 Notebookと監視器を固定。POST一度・排他lock・応答不明再送禁止・異常で新規開始停止/別系統保持回収、Git/Agent/ZIP自動変更なし。スタブ9群（captureの中立性、改変/乱数消費拒否、off/他時刻、段階ゲート、全Notebook構文/SHA）合格、実NN/対戦未確認。ローカルtorch/Ray/ASRCなし、性能追加0/正式no_candidate_selected/TF2不採用/提出前残課題を維持。

GET事前確認ではシステムPython3.13のCA不足でSSLエラー、POST0。既存venv＋certifi CAで証明書検証を維持して再照会成功。defence-ai4版2・defence-ai11版1 complete、defence-ai64不存在を完全な認証済み所有一覧で確認。実装・検査をGit保存後に無人監視を開始する。
[実装・段階監視・限界](../experiments/2026-10-04_tf2-feedback-diagnostic/README.md)。

**開始結果（2026-10-04 23:16:11 JST確認）**: 実装・9群を8e07aa5へ保存後、23:14:16 JSTに監視PID44485/caffeinate44486を起動。23:14:22 JSTに最初の元TF2/側録付きの2試合をdefence-ai64版1/kernel137046417へPOST一度開始。GETでrunning、実保存4セルSHA/旧image/CPU/Private/Internet Off/TPU Off/Input版2点を照合、両PID稼働確認。検証0/12・再推論0/9・性能0、実環境/NN/完走未回収。最初1対の原票検査後に残り10を2系統、全12検査後に9再推論を自動継続。現行Agent/L50/ZIP/no_candidate_selected維持。以後手動Save/POST追加不要。[開始証拠と回収条件](../experiments/2026-10-04_tf2-feedback-diagnostic/launch_result.md)。

## 2026-10-05 — TF2射撃入力12診断を回収・再検査、再推論のマスク-inf検査不備を記録

回収依頼に対応し、64/65/66 v1のcompleteと67 v1のerrorを最新GETで実版/4セル/実旧image/CPU/Private/offline/Input照合。監視器が回収済みの全676成果物/135494053 bytesをinventory全SHA・コード/環境/Agent/固定L50/ZIPで再検査。12試合/6対・対戦エラー0、側録なし/ありの元行動/NN/物理/射撃/キュー/RNG/共有観測/結果の一致と保存TF2全再現に合格。9状態447610 bytesをSHA照合し、失敗再推論へコピーした最初の状態も元とbyte一致。最大行動の保守的合計0.740549732秒、最大RSS0.891716003 GiB、最大試合外側612.484891123秒。制限3秒/7.5GiB/1800秒を維持、ローカルpickleロード/torch/Ray/ASRCなし。

67のcase00_00元入力の再推論で`finite(logits) and finite(hidden)`が失敗、成功0/9。凍結モデルはtarget apply_mask=trueで禁止標的のlogitsを-infにする。最初の174秒BlueF3はenemy5枠がすべて無効・target mask[1,0,0,0,0,0]のため正規の-infが5個生成される。追加検査器が全logitsへisfiniteを要求する不備を確認した。logits/hiddenのNaN/+infは別計測がなく未判定で、学習モデルのNaN発生とも全値健全とも判断しない。元行動/hidden遷移/RNG advanceの再現検査も後段なので未完了。入力差し替え/陰性対照/因果診断の結果は得られていない。

00:20:20 JSTに監視はfailed_stopped_new_startsで終了、1時間6分3.9秒、PID44485/caffeinate44486終了・実行中/待機0。旧error/failure/failed summary/原票/lockを保持し、今回POST・再実行0。次は12診断を繰返さず9状態を再利用し、hidden/NaN/+inf/合法logitsの厳密検査と禁止スロット限定-inf許容、元bytesを保つlogits保存形式、失敗時の成分別記録を修正して再推論のみやり直す（未着手）。性能追加0/TF2不採用/no_candidate_selected/Agent/L50/ZIP・提出前残課題を維持。
[回収・全検査・原票](../experiments/2026-10-05_tf2-feedback-recovery/result.md) / [次の修正手順](../experiments/2026-10-05_tf2-feedback-recovery/next_steps.md)。

## 2026-10-05 — 保存状態の正規マスク-infを区別し、最初1状態から再推論を再開する

変更前d87517f。元12診断のverify_jobを独立再実行し全3報告と完全一致、再対戦不要。新ディレクトリでマスク-aware logits検査とlossless bytes保存に修正。実Tuple/Dict順/target dummy+enemy mask/その他action mask/all-zero fallbackを再現し、NaN/+inf/合法-inf/マスク未適用/hidden非有限を拒否する。判定前に生logits/hidden/異常数を保存。元行動/hidden/RNGと陰性対照を完全再現する条件を維持し、回収時にIEEEデコード/マスク/hidden/射撃6値以外のparent bytes不変を独立検査。軽量11群合格、実NN未確認。68で最初1状態のみ、原票検査後に69で残り8を自動開始・回収する監視器を固定。旧67/元12/Agent/L50/ZIP/30 helper/環境/Input/9状態SHA維持、診断対戦/性能追加0・採用候補なし。
[実装・検査と実行](../experiments/2026-10-05_tf2-feedback-replay-retry/README.md)。

**実行・全回収結果（2026-10-05 10:10:20 JST独立再検査）**: 実装fc8fcbb保存後、68 v1/kernel137106004で最初1状態を正常終了・元行動/hidden/RNG/同入力対照と全原票を検査してから、69 v1/kernel137106548で残り8を開始。両complete、9/9元再現・陰性対照合格。射撃6値だけを変えた5状態すべてでlogits/hidden変化、操縦3/5変化（BlueF3 174s pitch7→5、RedF2 228s turn9→3、RedF2 198s turn4→0）、その他2例は取得行動同じ。取得target/shotInterval/shotThresholdは全5例同じ。変更0軌跡の4状態は入力・logits・hidden・行動・RNG全一致。27推論でNaN/+inf/合法-inf/hidden異常0、実マスク禁止-infだけ許容、元bytesのIEEE復号とfingerprint照合成功。

全281原本/47531620 bytesのSHA/実版/4セル/旧image/CPU/Private/offline/5 Input版/環境/元30 helper/Agent/L50/ZIPを検査。両verify_jobを別に再実行して報告一致、最終GETでも両版1 completeと設定コード不変。監視09:51:07→10:08:33 JST、17分26.2秒、PID49148/caffeinate49149終了・実行中/待機/失敗0。旧67 v1のerror/failed/原票/lockを保持、元12診断を再対戦せず再利用。性能/対戦/学習追加0、TF2 0.975 SE不採用・正式no_candidate_selected/現行Agent/L50/ZIP維持。結果は当該1判断の射撃入力効果であり、後続戦況や強さの改善としない。次はNNへの射撃履歴経路だけを変える単一仮説の設計、次候補未実装・未実行。
[回収・検査・9状態CSV](../experiments/2026-10-05_tf2-feedback-replay-retry/result.md) / [次の作業](../experiments/2026-10-05_tf2-feedback-replay-retry/next_steps.md)。

## 2026-10-05 — TF2追加射撃の履歴がNNへ戻る経路だけを変えるTF2Fを固定

変更前51785b2。元Agentのdeploy/親観測と保存5初変更原票を確認。6値は射撃ゲート後・発射承認前の指令を表し、TF2の発動は元標的range_ok=Falseなので元NNのゲート後履歴は無射撃になる。追加射撃後だけ親観測の返却6値をこの元履歴へ戻すTF2Fを実装。実last_action_obs/lastShotTimes/launchFlag/target/物理ゲートは一切書き換えず、他観測/NN重み/hidden/RNGへ直接変更なし。元希望標的のone-hot保持や全時刻無射撃化は採らない。物理の追加弾は他の観測に残るため学習分布との不整合は検証課題であり、改善を仮定しない。

元TF2側録対TF2Fの固定6条件12診断、元全原票/保存9状態の元・介入行動/hidden/RNG/観測との照合、変更0対照の全一致を必須にする。全NNでmask-aware finite/hidden/形を検査。副作用なしの返却配列変更、初期/死機/非対象不変、env.stepが次観測を先に作る場合の時刻対応、全23 NotebookのAST/SHA、最初1対/全12/比較160/失敗停止のゲート、seed赤青平均の対応SEと悪化フラグをスタブ12群で検査合格。Macでモデル/ASRC/Ray/保存pickleを起動しない。Kaggle実NN未確認。

全12独立原票合格後だけ新規seed26100510..29×赤青×H4/BenchMark×通常A/TF2F＝160試合を最大2系統で開始・回収。比較は事前固定・元TF2の標本を流用しない。主指標はH4相手のseed赤青平均対応差/SE、正の2 SE以上・エラー0・相手/陣営の負の2 SEなしなら独立追試候補、今回も自動採用なし。元Agent/L50/ZIP/旧RuleBasedV1/元30 helper/共有TF2/旧image/依存版/制限と正式no_candidate_selectedを保持。
[実装・根拠・段階監視](../experiments/2026-10-05_tf2-feedback-channel/README.md)。

**開始結果（2026-10-05）**: 0703c73保存後、2026-10-05T01:48:59.093968+00:00 UTCに監視PID50062/caffeinate50063を開始。最初のTF2S/TF2F 2診断を70 v1/kernel137110637へPOST一度開始。最新GETでrunning、保存4セル/実旧image/CPU/Private/offline/TPU Off/5 Input版一致、両PID稼働。検証0/12・比較0/160、残り170は段階ゲート待ち。実NN互換/完走/改善は未回収。全172件を最大2系統の段階監視で自動回収・原票検査し、異常で新規開始停止・別系統回収。元Agent/L50/ZIP/制限/no_candidate_selected維持、手動POST追加不要。[開始証拠](../experiments/2026-10-05_tf2-feedback-channel/launch_result.md)。

## 2026-10-05 — TF2F初回検査器エラーの回収とhidden差の未解決記録

**TF2F初回エラーを回収、完走基準側1件を独立検査（2026-10-05）**: defence-ai70 v1/kernel137110637はerror。全123原本/30,084,323 bytesと実版/4セル/旧image/CPU/offline/Input/環境/helper/Agent/L50/ZIPを照合。TF2S1件は実対戦エラー0で完走、全行動/観測/物理/RNG/結果が旧TF2アンカーと一致し、1,630 NN出力の検査合格。停止原因はcapture_verifyが独立検査で得たcheckedではなく入力rowのtraceを読むKeyError。入力traceなしで再現、独立原票検査からtraceを補完すると全検査成功。ただし保存hiddenの推論前/後ハッシュに旧状態との不一致もあり、原因未確認・ゲートを緩めない。診断対合格0/6・TF2F未実行・性能0/160/not_evaluable。監視10:58:49 JST停止、両PID終了・実行中0・残り171未開始。旧failed/error1/lock保持、今回POST0・正式no_candidate_selected維持。次は検査器修正とKaggleでhidden差の原因切分け、最初1対の原票確認後に段階再開。以下は以前の履歴。

旧summaryはmatches空/error_matches1だが、失敗段階は対戦後checking_match。独立にvalidator成功・行動3秒/RSS7.5GiB・全原票を確認し、基準側1完走を診断として保存する。今回の実対戦エラー0と旧summaryの検査失敗1を区別する。新規性能加算0、旧ステータス/原本は改変しない。原票を補完した検査では成功するものの、保存hidden前後の完全一致条件は未成立。Kaggleで成分差と出力監視の有無を確認するまで、原因を数値誤差と断定したり一致ゲートを緩和したりしない。今回POST0・修正版再実行未着手。

[回収結果](../experiments/2026-10-05_tf2f-recovery/result.md) / [全独立検査](../experiments/2026-10-05_tf2f-recovery/verification.json) / [具体的な次の修正](../experiments/2026-10-05_tf2f-recovery/next_steps.md)。

## 2026-10-05 — trace参照修正、hidden差を保持して新規診断対から再開

**TF2F検査器を修正・hidden診断を回収、最初1対を再開（2026-10-05）**: traceなし実行時行で1,800ステップ/1,630推論の全原票検査合格。94 v1/kernel137116037 complete、89原本/23,362,272 bytesを独立照合。旧/70両状態で同入力反復・NN出力検査の有無は完全一致。旧状態の行動/hidden/RNG再現は成功、70の遷移はhidden不一致。旧との差最大2.491474e-5、今回AVX2との計算環境差の可能性はあるが原因未確定。93は失敗Output Input拒否によりerror、83原本/23,088,567 bytesとlock保持。70完走1件を再利用せず、完全一致ゲートを維持。修正/軽量12群54a7ed8保存後、95 v1/kernel137116903 running・実4セル/旧image/CPU/Private/offline/Input版照合。監視51631/caffeinate51632稼働、診断0/12・比較0/160、2実行中/170待機。最初1対→残り10→全12後の160を最大2系統で自動開始/回収/原票検査、異常で新規停止。正式no_candidate_selected/Agent/L50/ZIP維持。以下は以前の履歴。

変更前b4e3085。出力検査の同入力中立性を実モデルで確認した一方、70の状態差の起源は未証明。旧状態は今回CPUで完全再現するため、元9状態の完全一致・全アンカー・初回物理/NN前方一致ゲートを維持して新たな最初対を再実行し、不一致なら停止する。旧1完走を新キャンペーンへ合算しない。CPUモデル環境を側録追加し、状態差を次に検証可能にする。検査器はrowを補完して隠すのではなく、関数内の独立検査結果checkedを参照する。射撃履歴ロジック/NN/L50/ZIP/統計/制限は不変。旧70/93のerror/POST lockを保持し、新規95..117へ一度ずつPOST。93の無効InputはGETで版/id/実Input3点と保存コード一致を確認し、元コードの実行後失敗も回収。94では70snapshot bytesをPrivate Notebookへ同梱、SHAで検証。Macではpickle/torch/Ray/ASRCを起動しない。

[hidden診断の全結果](../experiments/2026-10-05_tf2f-hidden-diagnostic-retry/result.md) / [修正・段階監視](../experiments/2026-10-05_tf2-feedback-channel-retry/README.md) / [実行先・開始照合](../experiments/2026-10-05_tf2-feedback-channel-retry/launch_result.md)。

## 2026-10-05 — TF2F診断の厳密ゲート通過と比較72/160の途中回収

**TF2F完了分84試合を回収・独立再検査（2026-10-05 17:01:01 JST）**: 診断12/12・6対と保存9状態の元/介入行動・hidden・RNG完全一致、比較72/160・36対、対戦エラー0。95..105/107各v1 complete、全3,726成果物/556,844,107 bytesのSHA・実4セル・旧image・CPU/Private/offline/Input5版・環境・helper・Agent/L50/ZIPを照合。行動の保守的合計最大1.039442秒/RSS0.892162 GiB。106/109 v1はrunning、残り88比較（16実行中/72待機）を最大2系統で自動継続。監視51631/caffeinate51632稼働、今回手動POST0・旧70/93失敗/lock保持。全160未回収なのでnot_evaluable/正式no_candidate_selected、Agent/L50/ZIP維持。以下は以前の履歴。

NN推論102389件のmask/hidden健全性を原票検査。最初の76試合検査中にjob13の8試合が完了したため追加検査し、合計84試合・重複0を確認した。全12 verify_jobを別プロセスで再実行して監視報告と一致。元9状態の完全一致を緩和せず全6診断対が通過。旧70の差の原因解明とは区別する。統計は全160までnot_evaluable、今回自動採用・方策/依存/Notebook変更なし、ローカルASRC/torch/Rayなし。既存監視器の後続開始は前回承認済みキャンペーンの自動継続で、今回手動POST0。提出前残検査は維持。

[回収結果と確認範囲](../experiments/2026-10-05_tf2f-progress-recovery/result.md)。

## 2026-10-05 — TF2F全172試合の回収完了、事前2 SE基準未達で不採用

**TF2F全172試合を回収完了・今回は不採用（2026-10-05 21:59:48 JST）**: 前回以降88比較を追加し、診断12/6対・保存9状態厳密一致＋本比較160/80対/20 seed、対戦エラー0。95..117全23 Notebook各v1 complete、全7,466成果物/1,135,805,427 bytesのSHA・実版/4セル/旧image/CPU/offline/指定Input版/環境/helper/Agent/L50/ZIPを照合。前回84原票は全SHA不変、新規88は独立原票再検査、全172結果をvalidator原本から再照合。対H4平均A 0.546115→TF2F 0.548061、対応差+0.001947/SE0.039953＝0.049 SE。BenchMark差+0.012930＝0.332 SE。独立Decimal計算と勝敗数照合成功、負の2 SE悪化フラグなし。主指標2 SE未満なので改善未確定・独立追試候補なし/no_candidate_selected。行動最大1.039442秒/RSS0.900642 GiB。2026-10-05 21:44:41 JSTに監視完了、全体9時間41分16.4秒、両PID終了・実行中/待機0。今回手動POST0、旧70/93のerror/原本/lockと現行Agent/L50/ZIP保持。以下は以前の履歴。

前回独立検査済み84原票は全SHA不変を確認し、新規88の原票を再検査。全172結果原本のスコア/勝敗を再照合し、Decimal精度50の別算術でseed赤青平均の対応差/SEと相手/陣営フラグを検算。診断経路の正しい動作と平均スコア改善は区別する。旧TF2とはseedが違い平均値の直接比較をしない。次は既存80対のログに基づく別仮説の検討、未着手・次候補未選定。性能追加160/診断12を分離し、独立追試/自動採用なし。Agent/重み/ZIP/環境/評価制限・旧70/93失敗保持。ローカルASRC/torch/Rayなし。

[全回収記録と根拠](../experiments/2026-10-05_tf2f-final-recovery/result.md)。

## 2026-10-05 — TF2F履歴差の解消と残弾差の確認、次は親残弾の単一入力診断

**TF2F全80対の事後診断完了（2026-10-05）**: 171標的変更・170履歴返却変更、上昇31/低下29/同点20。初変更次判断の70対/72機で射撃6値はAと一致、26対/27機で親残弾parent[17]−1だけの差、ミサイルmask28機/他機特徴3機の差も残る。直後操縦分岐1対、共通区間で味方操縦分岐69対。比較不能1機は両variantで204秒死亡サンプルを確認。既存同標的生存弾0、承認待ち9/同時7、これだけで追加禁止条件の根拠なし。実発射A783/TF2F814、護衛生存へ8/喪失へ7。全原票SHA・CSV・元統計・JS操作を検証、実ブラウザ描画未確認。次は残弾1値だけを変える3条件/6捕捉/12推論の診断仕様を固定（未実装・未開始）。追加対戦/学習/性能0、TF2F不採用/no_candidate_selected/Agent/L50/ZIP維持、実行中/待機0。以下は以前の履歴。

全80対/171変更を偏りなく解析し、次観測のparent17以外の非射撃親値差0を確認。ただしミサイルmask等も変化するので残弾を原因確定としない。唯一の直後操縦分岐はpair67/RedF1/300秒（残弾2→1、turn4→9）。対照pair0/BlueF2/243秒（5→4、操縦一致）とpair3/RedF1/519秒（5→5、観測抜粋一致）は最小pair IDで固定し、勝敗を診断条件に使わない。全6捕捉/12再推論の仕様のみ、実装/実行/新方策/性能標本なし。元snapshot/action/hidden/RNG完全再現、禁止-inf限定許容・全bytes保持のゲートを維持する。過去TF2との別seed平均比較や事後小集団からのしきい値調整をしない。

[結果と原票](../experiments/2026-10-05_tf2f-postmortem/result.md) / [次の固定仕様](../experiments/2026-10-05_tf2f-postmortem/next_plan.md)。

## 2026-10-05: TF2F残弾1値診断の実装と段階実行を開始

前回全80対の事後解析で固定した3条件を変更せず実装。変更前8126bf9へ全回収/事後解析/仕様を保存し、実装fb9f628と再推論の3秒/RSS検査536fb4fを保存。既存Agent/L50/ZIP/元30 helper/旧image/CPU/offline/制約を保持した。

実NN前の全観測/Actor hidden/Python・NumPy・torch RNG/step引数/空間/モデル設定と、実バッチ化済みモデル引数・logits・hidden・乱数advanceを読取り保存。Macはlossless JSON/SHAのみで検査する。各再推論は独立プロセスでモデルを構築・strictロード後、元hidden/RNGを復元して1forwardのみ。初期化用の追加推論は行わない。parent[0,17]だけを同時刻A値へ戻し、元コピー・他観測/マスク・バッチ化後他bytes・hidden/RNGを保持する。元行動/hidden/RNG/logits厳密再現・同入力反復・残弾5→5対照を必須とし、介入で変化なしも有効結果。正常な禁止−infのみ許可、NaN/+inf/合法−inf/非有限hidden拒否。

捕捉試合は固定A/TF2Fアンカーの物理/観測/NN/RNG/行動/結果を全比較する。既存のUUID参照関係正規化・wall-clock2除外を維持。channelの物理guardは生のtarget/lastShotTimes UUIDを含むため、2digestはプロセス内前後一致で検査し、それ以外の全channel項目と正規化済み全原票は厳密再現する。NN不一致の許容誤差は追加しない。旧70のhidden差原因未確定とerror/lockは履歴保持。

軽量/スタブ11群成功（5 Notebookの全4セルAST/元・追加helper SHA、単一float32値変更・コピー非共有・他値/mask/非有限拒否、実捕捉callbackの行動/hidden/RNG不変と非選択通過、mask−inf/hidden検査、旧実9状態のlogits/hidden独立decode、段階2系統/失敗停止/性能0/1forward）。実NN/提出互換性は未確認。

22:47:25 JST GET時点、defence-ai118版1/kernel137184324 running。Input4版2・11版1・アンカー114版1がcomplete、新slug不存在を完全所有一覧で確認後POST一度。保存4セルSHA/実旧image/CPU/Private/offline/TPU Off/Inputを照合。監視62703/caffeinate62704稼働、独立検査捕捉0/6・推論0/12。最初2捕捉→4推論の完全再現/対照後、残り4捕捉最大2系統→8推論へ自動継続、最終予定122版1。診断専用・性能加算0・自動採用なし・正式no_candidate_selectedとAgent/L50/ZIP維持。次はその時点の完了分の原票回収と元再現の確認。

[開始結果・全計画・証拠](../experiments/2026-10-05_tf2f-ammo-diagnostic/launch_result.md)。

## 2026-10-06 — 残弾1値の1判断効果を確認、別CPUの元hidden再現失敗を保持

**TF2F残弾診断の全出力回収・一部再推論失敗（2026-10-06 08:51:42 JST）**: 118〜121 v1 complete/122 v1 error、全717原本/132,874,916 bytes・版/4セル/旧image/CPU/offline/Input/環境/helper/Agent/L50/ZIP/SHAを照合。捕捉6/6・保存6状態・対戦エラー0、再推論4/12成功・1失敗・7未実行。300秒例で残弾1→2だけによりturn9→4、Aと行動一致、元/反復の行動/hidden/RNG/logits厳密再現。ただし味方ミサイル観測差を保持し、戻した入力/logits/hiddenはAと異なるので全分岐/勝敗の原因は未確定。122は243秒A元再推論のhidden一致で停止、512値中427差/最大2.31713e-06、logits25差/最大1.19209e-07、NN健全・制限内。保存/成功側Intelと失敗側AMD（両AVX2）の差を観測、原因未確定・許容誤差変更なし。2026-10-05 23:34:58 JSTに49分7.6秒で新規停止、両PID終了・実行中/待機0。原票/失敗/lock保持、今回POST0・性能追加0・no_candidate_selected/Agent/L50/ZIP維持。次は失敗側録と同CPU反復による原因切り分け、残り8推論のみ再開（未着手）。以下は以前の履歴。

全717原本/132,874,916 bytesをGET実版/保存コード/実image/Output名/最終ログ・inventory全SHAで照合し、正常4 jobを原票から独立再検査。失敗jobを成功集計へ混ぜず、環境/入力原本/生logits/hidden/例外箇所を検査。別stdlib実装で元/反復・1float32値の介入・A行動一致と全入力/hidden不一致・件数を検算した。元行動assertは通過したと凍結コード順とtracebackから推定、RNG advance/logits元一致assertは未到達で未確認。CPUはIntel→AMDだが両AVX2、同CPU反復もなく原因未確定。小数値差だからとhidden一致を通さない。519秒は捕捉入力が完全一致しているが再推論対照は未実行。全3条件/12推論完了とは扱わない。

今回の指示は回収なので、新規修正/学習/対戦/POSTは実施していない。次は失敗時も完全な側録を保存して同CPUで成功/失敗状態・反復/監視有無を切り分ける。元6捕捉は再実行せず、原因確認後に正常Outputから残り2条件/8推論を再開する。122 error/failed/原票/lock・現行Agent/L50/ZIP・正式no_candidate_selected保持。

[回収結果と解釈の限界](../experiments/2026-10-06_tf2f-ammo-recovery/result.md) / [次の作業案](../experiments/2026-10-06_tf2f-ammo-recovery/next_steps.md)。

## 2026-10-06 — 元hidden完全再現で残り8推論を完了、全3条件/12推論を確定

**TF2F残弾診断の残り8推論を回収・全12推論完了（2026-10-06 10:25:39 JST）**: defence-ai123 v1/kernel137252282 complete、全310原本/27,607,026 bytes・実4セル/旧image/CPU/Private/offline/Input4 v2・11/118/120/121 v1/環境/helper/Agent/L50/ZIP/SHAを照合。成功300秒/旧失敗243秒の証拠診断8回で全入力/実NN引数/行動/hidden/RNG/logits完全一致、同入力反復と追加mask/hidden監視も全bytes一致。ゲート合格後だけ同じIntel/AVX2 Notebookで残り8推論を成功、前回4と合計12/12（証拠診断8は別計数）。300秒の残弾1→2でturn9→4、243秒の4→5はlogits/hidden変化・行動同じ、519秒の5→5は全一致。旧AMD122とのhidden427値/logits25値の差は残り、CPU原因は未確定・許容誤差変更なし。新規対戦/学習/性能追加0、TF2F不採用/no_candidate_selected/Agent/L50/ZIP維持。2026-10-06 10:25:24 JSTに監視完了、全体10.40分、両PID終了・実行中/待機0。POSTは新slugへ一度のみ、旧122 error/failed/原本/lock保持。弾数診断の未完了8推論は解消、次は1判断効果の限界を踏まえた次の単一仮説設計（未実装・未開始）。以下は以前の履歴。

推論前後の全側録を一致assertより前に保存し、健全な不一致は診断データに留めて再開を拒否する設計。CPU選択/自動再試行をせず、1 Notebookの8診断→独立helper厳密ゲート→同じCPUで残り8へ進めた。新規16 forwardすべて成功、別Mac側stdlib実装も全原票/前後bytes/元再現/反復/監視/介入/件数を照合。旧失敗を削除・近似通過せず、低水準CPU原因は未確定のまま記録する。追加mask/hidden検査が今回結果を変えないことを確認した範囲に限定する。

243秒では弾数を4→5へ戻すとlogits/hiddenは変わるが選択行動は同じ。519秒対照はすべて一致。300秒の陽性と合わせ、弾数観測の1判断効果は状態依存であり、全分岐/軌跡/勝敗改善は未検証。TF2F主比較0.049 SEによる不採用を維持し、残弾を隠すAgent/ZIPの作成へ直結しない。弾数診断の未完了は解消、次は次の単一仮説の設計（未実装・未開始）。

[全回収結果](../experiments/2026-10-06_ammo-hidden-recovery/result.md) / [次の作業](../experiments/2026-10-06_ammo-hidden-recovery/next_steps.md)。

## 2026-10-06 — 発射可能なNN指令の配分だけを変えるEP1を事前固定

**次の単一仮説EP1を設計・既存ログ診断完了（2026-10-06 10:45:46 JST）**: NNの元標的が全発射ゲートを満たすときだけ、同ゲート成立候補の自軍護衛への3D距離/raw RNorm/indexでtargetを選び直す案をe42ca9fで事前固定。通常Aが対照、TF1/TF2/TF2F fallback・入力/残弾/履歴の偽装は加えない。全80対/160試合・198,975 Actor判断を照合、通常Aの907発射可能判断中211が複数候補・111で規則上の射撃先差（H4 24、BenchMark87）。TF2F軌跡の差83も固定軌跡再計算だけで、新射撃/勝敗/性能は未測定。全547消費ファイルSHA/1,679判断CSV/194変更入力の独立距離順位・入力不変・敵名不使用・6条件の最小ID選出を検算合格。6確認点を4試合条件に集約し、読取り8戦→動作8戦→未使用20 seed26100610..29の通常A/EP1計160戦、主H4 seed赤青対応差/SE・正の2 SE/悪化フラグ/独立追試を固定。Agent接続/Notebook/監視器未実装・新規対戦/forward/学習/POST/性能0、実行中/待機0、現行Agent/L50/ZIP/no_candidate_selected/TF2F不採用と旧失敗を保持。次はEP1の実験専用接続と段階Kaggle診断。以下は以前の履歴。

残弾の1判断効果やTF2Fの0.049 SE不採用から、履歴/残弾をさらに隠す候補へ直結しない。通常Aの既存発射指令の対象順位を、自軍護衛への観測距離で変える別仮説を採る。元NN標的も候補に含み、元ゲート失敗やtarget0なら無変更。共有弾除外・しきい値・操縦・履歴変更を混ぜない。距離が近い敵が接近中/有害とは限らず、敵護衛への攻撃低下もあり得るので改善は事前に仮定しない。

変更前1bd1eb6、規則事前保存e42ca9f。保存Actor観測/側録のみで既存160件を全解析し、読取り規則probeと別算術で全bytes/SHA/件数/距離順位/不変条件を検算した。Enemy実名を匿名へ置換しても結果不変、真値traceは使用しない。6分類は最小seed/陣営/相手/時刻/機体で選び、勝敗や最大悪化で絞らない。現在は設計と局所probeのみ、実Agentの動作・cold start込み制限・NN計測の無影響・実射撃/軌跡/勝敗を未確認として明記。

本比較は16診断の原票合格後のみ160戦、各対同Notebook/CPU、最大2系統・主H4の20 seed赤青平均対応差/SE、正の2 SEと悪化フラグなしでも独立追試候補まで。旧試合/固定軌跡再計算/診断を新性能へ合算しない。新slug未割当、新規API操作なし・実行中0。

[設計・全解析・解釈](../experiments/2026-10-06_escort-target-ranking/result.md) / [次の実装](../experiments/2026-10-06_escort-target-ranking/next_steps.md)。


## 2026-10-19 — 項目別報酬D0の最初1対を実測・全回収

C0対H4赤/seed26110100の通常/詳細2戦をdefence-ai285 v1で完走。全155原票9,201,231 bytesと実4セル/CPU/Private/offline/image/Input/環境/SHAを照合し、回収原票から独立監査合格。共通10,172行/物理253フレーム/真値36イベント/返却252行、全NN/hidden/公開RNG/行動/終局が厳密一致、5,796配賦も元順序再生と項目集約の明示丸め境界を検査。行動最大1.635314038秒、旧保守上限2.527224879秒、RSS0.862259 GiB。

初回283はPython非公開getPAlive/Hit/Crash照会で、284はルーラーのalive対象外の通常戦闘機照会で、詳細の初期化に失敗。公開_getPDownImplを元引数で使い、元C++と同じisAlive/isToBeConsideredForElimination条件へ修正。軽量15群合格。2回の全296原票と失敗/lockを保持し、旧通常2完走を新しい対に流用しない。同一カード/重み/R0/seed/制限/環境/38helperの3回一致も静的確認。全3回451原票23,931,767 bytes、計4完走・初期化失敗2と検証済み1対2戦を区別する。

これは同じR0を有効にした通常/詳細のH4赤1対の中立性であり、性能改善や一般的な無影響の証明ではない。C++内部RNG直接比較は未確認。残6戦/新学習/性能比較/提出は未開始、性能加算0。全監視/SSE/caffeinateは終了・実行中/回収待ち0。

[実測・全回収と項目CSV](../experiments/2026-10-19_reward-probe-kaggle-retry2/result.md)。


## 2026-10-19 — D0残6戦・全8戦の中立性を検証し全回収

ユーザーの残6戦実測・全回収・中立性検証の指示で、最初285の全原票/保存版/独立監査を再照合。検査済み計測byteと38helperを無変更で接続し、軽量15群＋残6接続/誤stage/欠損拒否検査を通した。286 v1/kernel139589204でH4青/固定L50赤青の通常→詳細6戦を完走、プログラムエラー0、全237原票17,602,042 bytes・実4セル/CPU/Private/offline/image/Input/環境/全SHAを照合し、独立監査3対合格。Notebook内でもInput285の全SHA・最初1対を再監査してからremainingを開始した。

全8戦・4対の共通44,124行/物理1,114フレーム/真値79イベント/返却1,110行・全NN/hidden/公開RNG/行動/物理/報酬/終局が厳密一致。25,125項目配賦を元順序再生と明示丸め境界で検査、489行の項目CSVへ集約。今回6戦の行動最大0.839628823秒/保守上限1.583880951秒/RSS0.861420 GiB、全8戦でも最大1.635314038秒/2.527224879秒/0.862259 GiB。固定seed26110100・重みZIP・R0・3秒/7.5GiB・CPU4/offline/coldを維持。

成功2保存版は392原票26,803,273 bytes。旧283/284の初期化失敗/各通常1完走/lockも保持し、全4回688原票41,533,809 bytesが不変。旧通常2完走を新対へ流用せず、計10完走と検証8戦を区別する。同一seed4条件の中立性であり、性能改善・別seed/係数/未発生イベントへの一般化・C++内部RNG直接比較は未確認。全監視/SSE/caffeinate終了、実行中/未開始/回収待ち0。学習/性能比較/提出は未開始・性能加算0。次は項目別報酬の分析とR0/R1比較の実装/公平条件確認。

[全8戦の結果・原票・CSV](../experiments/2026-10-19_reward-probe-remaining/result.md)。


## 2026-10-28 — O1教師値の単独接続とZIPまでの継続

ユーザーが就寝中のZIP出力までと公開パッチ回収を許可。12544127を変更前チェックポイントとし、元294の学習/ReplayBuffer/Generator/Environmentを変更せず専用overlayとGenerator完走後のoutcome差替えを実装。Ctrain/O1両群ともdense actor係数1、gamma.997、hidden保存false、固定相手・モデル/optimizerは維持。全10Fighter・初期/残弾・発射・Hitから公式S/Uを再計算し、元episode不変を要求する。元episode/計測票/教師値票を分離保存しreplay入口でも照合。固定batchは元実Trainer batchのepisode/player対応と、各4実episodeの終局windowを両教師値で同条件再構成し、元control損失/勾配/Adamの厳密一致とO1の密報酬系不変をGPUで要求する。実効果未確認で改善を仮定しない。

99ソース/12セル・同一群設定と軽量5テスト（終局分岐/失敗拒否/元参照不変）合格。GPU残枠30h/予約0のGET原本を保存。全試行8h（疎通最大1h/本学習7h枠で各3hと準備・drain・検査を含む）、全10GiB・既CPU再試行80/128MiBを維持。新GPU普通出力1GiBを共通Input16MiB/疎通240MiB/本学習768MiBに内配分し、既CPU失敗原本を破棄しない。全API疎通回収合格前の本学習、採否ゲート前のO1提出を拒否。監視は30秒制御/60秒GET/SSE/300秒無応答同条件再POST、枠や予算不成立時は理由と旧版回収を保持。

公開パッチはready1552.8153172157859/Rcap1551.2538335946458（ほぼ同点）、明細0勝10敗/2勝7敗1分、error0。前回原票は保持、新2件5,369bytesを独立検査。対戦条件不明でRcapの固定比較不採用やO1実装因子は変更しない。詳細はexperiments/2026-10-28_public-r0-rcap/result.md。


## 2026-10-28 — GPUキュー中の予約判定不備で新規起動を停止

共通Input453と修正版455を全回収。454キュー中にNumPy→torch変換欠落を静的発見し修正、元Trainerと同じmap_r/to_torchを両batchへ追加するAST回帰を通した。利用可能な公開Kaggle SDKにキャンセル機能は見つからず、旧版を監視継続した。300秒無応答で456へ同作業再POSTした事前票では、所有一覧が454をversion0/enableGpu=falseと表示し、quotaもtimeReserved=0。実POST原本はenableGpu=true/NvidiaTeslaT4であり、一覧/予約0をGPU枠の根拠にした検査が旧キュー版を数え損ねた。budget_guard_incident.jsonに全根拠SHAを保存。旧2版の最大7200秒と将来本学習25200秒の合計32400秒は全試行8hを超える予約となる。実使用8h超過を観測したわけではなく、投入済み2版だけなら最大2hだが、全未開始工程の先予約という規則に反するためRULESの停止指示を適用した。

STOP_NEW_POSTS.jsonによりprepareとpushを両方拒否し、制御をrecovery_only.pyへ切替。今後の起動/本学習/CPU性能/採用は停止、投入済み版は30秒制御/60秒GET/SSE/無応答原本を保持して全終端・全出力回収まで続ける。GPU上限8hを拡大せず、新しい指示を待たずに既開始版の回収を完遂する。再開にはローカルPOST台帳の未終端GPU lease、pull metadata、API quotaの重複を整理した保守的集計と、キュー一覧false/予約0でも拒否する回帰が必要。ユーザーへ問題と追加起動停止を説明済み。今回のZIPは既選択R0の全bytesを維持し、既実ZIP offline7戦を再監査して出力する。O1疎通重みを性能確認なしに採用しない。


## 2026-10-28 — 投入4版を全回収し既選択R0のZIPを出力

453/455共通Inputは成功、454/456はenvironment_check.pyが/tmpへ移したdistribution/bindingを旧OUTで読む参照不整合で失敗。両版episode/optimizer原票なし、対戦0・更新0・固定batch未到達でGPU疎通成功とは扱わない。追加起動停止を保持して全4版46原票1,437,867bytes/保存4セル・metadata・Input・全SHA・API出力coverageを独立監査合格。GPU申告使用791.355秒/8h、付帯記録36,727,830bytes/64MiB（最終追記前）、全工程予約9.047465GiB/承認10GiB、旧CPU再試行80/128MiB維持。全監視/caffeinate終了・実行中/回収待ち0。

既実ZIP CPU/offline7戦の全原票・保存版・SHAを再監査し、learnerr0_e30_20261028_ready.zipをsubmissions/Desktopへ出力。4,538,975bytes/flat13/CRC/全member SHA/必須4関数/全bytes一致、ZIP SHA62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13。10月24日・27日ready同内容、O1改善・採用ではない。新規最終ZIP検査試合0は完全同一bytesによる継承。新本学習0・新性能0・競技投稿0。O1学習接続コードをnative検証完了と混同しない。次はGPUキュー予約の台帳集計と環境検査パスの修正/回帰から。STOPは維持、自動再開なし。


## 2026-10-28 — 10月28日readyの公開点報告と次のパッチ選択

ユーザー報告1677.7301851498を原値で保存（サーバー原票未照合）。パッチ選択は10/28 readyを本命、Rcap 10/23 experimentalを異なる挙動の比較用とする。D1は固定主比較の不採用を踏まえて今回は外す。Rcapも正式採用へ変更せず、R0維持。10/24・10/27 readyは10/28 readyと手元全bytes/SHA一致を再確認したため重複枠を使わない。同一内容の公開点の差を実装改善へ帰属させず、新性能標本へ加算0。外部のチェック操作/投稿/対戦/学習は実行していない。


## 2026-10-28 — ready28/Rcapの公開パッチ原票を回収

**公開パッチ2件を回収（2026-10-28 18時台原票）**: 10/28 ready1658.6903024954247、Rcap1504.8702353336162、差ready+153.8200671618085。掲載10明細は5勝5敗/1勝9敗、全20件error=false・ELIMINATION。先頭recordは5勝3敗（8件）/7勝20敗1分（28件）で合算0。新2原票5,413bytesを無変更保存、SHA/Downloads/CSV/Decimal対float/前回原票不変を独立検査合格。R0維持、相手/seed/サーバーZIP未照合・固定比較加算0、外部操作/新規対戦/学習0。[今回の結果](../experiments/2026-10-28_public-ready28-rcap/result.md)。

readyは直前ユーザー報告1677.7301851498比-19.0398826543753、Rcapは直前回収1551.2538335946458比-46.3835982610296。新しいready28は今回が同名初回原票回収で、旧ready24投稿の戦績と混同しない。手元ZIP SHAは前回選択票と一致、サーバー実ZIPは不明。正式採用R0を継続しO1停止状態は変更しない。


## 2026-10-28 — 公開好成績の根拠と次の伸びしろを再考察

**公開好成績を再考察（2026-10-28）**: ready24/27/28は全bytes同一のため公開点上昇を新改良へ帰属しない。旧固定840独立行を再集計しR0420戦311勝99敗10分、主/追加混合でC0比約+0.146点の既存改善を確認。新公開R0明細5勝5敗、勝利平均.802259/敗戦.200438、敗戦生存数2が4件/4が1件。次は固定R0全99敗の既存時系列を読む設計とし、護衛への脅威認知/発射/迎撃/喪失を分解する。射程だけのRcap不採用・sampling/密報酬係数1を維持。Pmixによる配置経験とO1の目的整合を別仮説で検討、O1実装済みをnative成功とは扱わない。GPU予約/環境パス修正は起動前条件、既消費791.355秒を全8hへ含める。読取解析のみ・新試合/学習/POST/Agent/ZIP変更0・STOP維持。[考察と次の診断設計](../experiments/2026-10-28_public-success-review/design.md)。

今回の公開20明細は相手・seed非対応で因果比較にしない。平均差の勝ち数/条件付き得点の対称分解は記述用途に限り、公開レーティング換算は不明。全99敗診断は新性能標本ではなく既存原票の読み直し。既存4例で既に致命弾発射機へ撃っていた点から、標的変更だけで救えると仮定せず、射撃後に脅威が残る順序を測る。PmixとO1を混ぜず、Ctrainと無学習R0の両対照・既存採否/追試を維持。文献はLeagueの一次解説と有限学習run不確実性の一次論文を再確認し、別ゲームの改善量は転用しない。


## 2026-10-28 — R0全99敗の診断とO1検証条件を固定

**既存R0全99敗の時系列診断・O1条件整理を完了（2026-10-28）**: 840正規カード/73jobを照合し99敗全件の護衛Hit・致命弾Shotを特定、全99公式S再計算一致。57件は発射機へ先に射撃済み、42件は護衛喪失まで射撃なし、発射機への命中0。98件に味方戦闘機が残り、発射1〜3秒前の最寄り味方→護衛距離中央値257km（98件）、敵発射機→護衛35km（99件）。護衛MWS検出99/99・味方戦闘機MWS0/99、保存検出リード3〜23秒/中央値9秒。共有MWS入力経路があるためNN無認知とは断定しない。勝利311件中46件でも敵が自軍護衛へShotを発射（Hit0）。519stream/3300参照SHA・独立イベント検算/欠損改変拒否4テスト合格。O1の台帳予算/RUNTIME入力修正→実sampled/終局batch→両群4完走32更新→既定本学習/採否を整理、99敗を学習へ混ぜない。Agent/ZIP変更・新規対戦/GPU/学習/POST0、STOP維持。[診断結果](../experiments/2026-10-28_r0-99loss-o1-review/result.md) / [O1条件](../experiments/2026-10-28_r0-99loss-o1-review/o1_validation_conditions.md)。

相手別の射撃済み/未射撃はH4=1/16、C0=13/9、A25=24/10、B26=19/7。全ケースへ同じ射程/標的変更を入れる根拠はない。飛翔時間中央値34秒、警報後反応だけで遠方から守れるとは仮定しない。勝利46件も護衛に撃たれながら勝っており、配置の因果比較は未実施。対照全420組ではR0勝/C0負152、R0負/C0勝44。条件付き44件を切替改善の予測へ変換しない。

O1は単独教師値の検証を優先する方針を維持。現コードの旧control比較が再構成終局batchである点を明示し、元sampled batch自体のloss/gradient/Adam一致とpadding検査を未実装条件に加えた。live GPU枠は照会せず、古い消費791.355秒と旧本学習lease25200秒から疎通机上上限2808.645秒を提示するが、起動許可/完走保証とはしない。STOP解除や実行器修正は今回未実施。次はGPU要求台帳と環境検査パスの修正・オフライン回帰。


## 2026-10-28 — GPU予約台帳・環境検査パスの修正と回帰

**GPU予約台帳・環境検査パスを修正、軽量47件合格（2026-10-28）**: kaggle_nb/gpu_reservation.pyをO1 prepare/pushへ接続。GPU=false/version0/予約0でもローカルGPU要求を最大lease計上、終端+全回収+精算SHAまで解放しない。過去消費791.355秒を保持、版alias整理・受付不明/未精算/外部予約・quota更新拒否・排他・POST直前再検査・未POST取消を追加。RUNTIME/OUT/DIST/receiptの4引数へ環境検査を分離し、空OUTの旧不具合再現と実SECONDセル引数をスタブで検査。修正版Input候補100 member/旧98 member不変/12セル構文、旧4版46原票SHA不変。予約28+環境10+launcher9=47件合格。新Kaggle照会/POST/対戦/学習0、STOP/R0/旧Input/旧チェック票維持、実GPU・sampled batch・padding検査と新Input公開は未実施。夜間はmediumを提案（highとDNSの因果未確認、設定変更なし）。[修正結果](../experiments/2026-10-28_o1-gpu-path-repair/result.md)。

新旧code比較では配布物の変更を環境helper1件・追加1件に限定した。旧Source Input/チェック票のままPOSTする経路を拒否し、prepare/push両方に台帳・排他・直前再検査を接続した。未精算の終端版はfull lease、API予約との帰属不明な重複も控除しない保守計算とし、余裕を作るための過去使用量のリセットは行わない。古いquota票での新疎通机上上限2808秒は起動許可にしない。旧失敗原本を46件再SHA照合。初回の環境テスト3件はMacの/varと/private/varのfixture表記比較で失敗し、fixtureをresolveして再検査合格（本番環境条件の緩和0）。

監視effortの質問には、夜間の検証済み一括実行はmedium、単純状態確認low、設計/難修正highを提案。OpenAI公式reasoningガイドを参照し、effortは速度/トークン/品質の調整でありDNS改善の因果は未確認と説明。自動切替や設定変更は実施していない。


## 2026-10-28 O1固定batch検査v2と疎通準備

01e8ac50を保存点に、実Trainerのsampled batchを終局batchへ代入していた検査の不足を修正。
元batchの原版/Ctrain完全一致を先に検証し、同じ4実episodeの終局windowと
前16/後56padding付き末尾8実momentを別々に検査する。実moment value不変、前ゼロ、後は
probe再計算済みの各教師値、密報酬target/損失/勾配不変、有効actor行のvalue advantage差を要求。
終局教師値・実学習のsampling/episode/モデル/重み/密報酬係数1は変更しない。
v2合格票を実行側とhost全回収側へ接続し、旧形式のpassed票を拒否する。

軽量16件＋予約28/環境10/起動9/教師値5＝68件合格。新Input候補100件中、前回環境修正版から
検査3件のみ変更/97件不変、全12セル・Python3.10構文確認。旧失敗4版46原票SHA一致。
最初の未公開draftも別名で保持し、旧原票/旧Input/チェック票/ready ZIPを上書きしない。
Kaggle照会/公開/POST/新対戦/学習0、STOP維持。実GPUの固定batch一致と実時間は未確認。
比較は一時更新3→8回/群へ増えるが検査300秒/群を含む既定枠を拡大しない。
過去quota試算791.355+2808+25200=28799.355秒/8hはライブ枠の保証ではない。
次は新Input版と新チェック票の整合、ライブ枠・最大予約・容量・STOP再開条件の確認後に
各4完走32更新の実GPU疎通/全回収を行う。性能改善認定や本学習の先行起動をしない。
詳細: experiments/2026-10-28_o1-fixed-batch-ready/result.md。


## 2026-10-28 予算・Input確認とO1初回GPU458、初期重み上書きの修正

ライブGPU既消費791.355秒/予約0/実行中0、Dataset v1、固定image/T4を確認。
旧停止票を保持した別ルートgpu-firstでsources/smoke限定再開。旧＋新POST台帳を継承し、mainは実行器/制御器で拒否。
Input457v1の全API出力/100member/保存4セルを照合後、458v1へ疎通2808秒を予約。
RUNTIME環境検査、配布/依存/CUDA backward/315有限tensor/R0 SHA、CUDA数値自己検査は実成功。
しかしPoolLearner.readyのdummy_entity初期重み照合で失敗し、全出力を回収した。
PoolStrictModel生成時のR0ロード後、MatchMaker初期参照が旧C0のため元LearnerがC0を再ロードしていた。
release前のため試合0・実学習更新0、O1/実固定batch/本学習へ未到達。

初期重み検査は緩めず、4設定のLearner参照を専用R0へそろえ、起動前の純粋検査を追加した。
未公開別候補101member（4設定+run_native変更、helper1追加、元95件不変）。旧公開Input/失敗原票を保持。
元prepare/checks/run_nativeにも再生成用の同修正を追加。実Learnerの重み再ロードASTで旧上書き/修正R0保持を再現し、80軽量回帰合格。
native再実行は未実施。候補生成の一時source書込権限とmanifest差分のfixture失敗はローカルで修正・再合格、原本不変。

全2版81原票5365631bytesを独立全SHA照合。GPU今回571.421秒、全研究累計1362.776秒で精算。
最低再疎通2400+後続本学習25200を足すと28962.776秒/28800秒となり162.776秒不足。
最大再疎通予約2237秒へ最低条件を下げず、STOPで新POST停止。
全監視/回収/caffeinate終了、実行中/未精算lease/API予約0。DNSエラー/無応答再POST0。
次は各3h/4完走32更新/固定batch/回収検査を保持して全工程予算を再設計する。
新ルートは旧through-zipと今回gpu-first双方の精算/台帳を継承し、新Input/新チェック票で照合する。
記録: experiments/2026-10-28_o1-gpu-first/result.md。


## 2026-10-29 O1疎通の全検査合格と本学習〜ZIPの継続承認

予算再設計後の460/462/464は原票全回収・精算。検査器のpolicy -inf全体拒否、TD/UPGO4呼出しを2固定とする仮定、実ReplayBuffer player/turnフィルタ欠落を順に修正した。元train/ReplayBuffer/Generator/Agent/重み/seed/採否は変更せず、観測の補完や正規化はしない。
464は両群4試合32更新・normal shutdown・同学習GPUを完了。失敗したNotebookはerrorのまま保持し、8完走試合だけを全原票固定した。失敗Kernel InputがKaggleで除外される問題をCPU465で検出・全回収。private Dataset v1へlossless archive49,159,333bytesを転送し、Source466の全SHA/CRC検査後、GPU467で両群sampled/終局/padding固定batchと独立CPU検査に全合格。学習GPUと検査GPUを分けて記録し、各段階内では両群同GPU。検査段階の新対戦/学習0、旧片側試行の8戦は受理pairへ混ぜない。Ctrain/O1のTD/UPGO return全target/gradient不変、actor係数1、value目標/advantage変化を確認。
Source466/467全349原票57,680,666bytesを全SHA独立監査。GPU累計4002.933秒、本学習24400秒を加えて28402.933/28800秒。全原票精算後の実行中/未精算/API予約0から本学習へ進む。metadataを128MiBとして全保持予約9.109965GiB/10GiB、旧承認票/旧5GiB実験を保持。転送archiveはlocal/remote両方98,318,666bytesをGPU再試行data枠へ計上、完了試行は全SHAの実サイズ、未精算は最大枠で予約。
ユーザー「寝るので、そのまま本学習〜zip生成までお願いします。」により本学習468v1を起動。通常4セル/run_nativeを使い、fresh R0から各3h・同GPU・actor return係数1。固定Input270/401/466/467、T4/private/image/24400秒をGET照合。本学習全回収後に資源30診断→3者240探索→通過時540独立追試→採用候補の実ZIP7戦、選択ZIPを生成する。採否不通過時は検証済みR0を選択。性能改善認定・本学習完了・ZIP生成はまだ未了。監視は低負荷スクリプト、完了/新エラー/要対応のみ通知。
正本: experiments/2026-10-29_o1-main/。疎通詳細: experiments/2026-10-28_o1-gpu-recheck-dataset/result.md。


## 2026-10-29 本学習後の三方式CPU評価とZIPへの省エネ自動接続準備

本学習468の待機中に、O1研究の事前契約に従って資源30・探索240・独立追試540を新seedへ固定。既存台帳・明示seed・訓練区間と照合し、main26812000..26814047と疎通/Replay seedへの非重複を補助監査した。C++内部RNGや過去の不明な乱数列の未使用性は主張しない。通常/詳細計測中立性の既検証native部品を保持し、CPU対戦では新教師値を計算せず、三方式で同一configと実ZIPの重みだけを比較する。checkpoint.jsonだけは由来を正しく記載する。
探索/追試は混ぜず、O1-CtrainとO1-R0の両方で固定primary/guard判定を要求する。最初の3方式1組を全回収・独立検査してから各段階の残りを解放する。資源30の得点は採否に使わず、全780件/最終ZIPまでの容量と時計を更新する。CPU失敗枠128MiBを段階ごとにリセットせず既失敗原本を累積する。生きた旧版は300秒無応答再POST後も全回収まで監視する。
軽量6検査（欠損/重複/未検証行、同CPU/RNG/設定違い拒否、2対照判定、ZIP限定変更と改変拒否、Python3.10構文、ローカルML/native禁止）合格。CPU段階を模擬凍結し4セルの可逆展開と全将来予約も検査。実Kaggle CPU評価は本学習完了・全回収後、性能/最終ZIP合格は未確認。省エネ監視スクリプトsupervise.pyへ全工程を接続し、状態変化/新エラー/完了だけ通知する。


## 2026-10-29 本学習468の多重Hit検査停止・全GPU精算・R0 ready ZIP

正常待機中の定期モデル呼出しをユーザーが明示的に禁止したため、AGENTSへ今後の規則として記載。スクリプトの30〜60秒API/SSE/300秒検出と全回収を維持し、モデルは全工程完了か未解決要対応だけに通知する。実際にイベント待ちを継続し、本学習468のerror・全回収後の通知で原因調査へ復帰した。
468v1はCtrain117発行、教師接続まで115完了、逐次更新原票12402（最後の定期進捗12387）、8,980.644秒で停止。epoch27 checkpointは11945更新/8642.291秒だが3h完了・正常終了・最終CPU strict未合格。O1未開始、main成功pair0。generation116/seed26812116の得点計測で「命中イベント数が発射数を超えている」。全777 API原票38,296,837bytes・保存版4セル・全SHAを独立監査、旧原本/失敗重み/POST lockを保持した。失敗試合の生カウンタは旧実装に未保存で、多重命中の具体的内訳は未確定。
配布v1.1.0 Fightの得点ASTと公式Missile.cppを確認。Missile.behaveは命中後も敵機ループを継続し、公式FightはHitイベント数/発射数をそのまま使用するため、純粋計測のhits<=shots拒否に根拠がなかった。当該拒否だけを除き、S/Uをクリップせず公式演算順を維持。計測例外時の生カウンタ/全Fighter inventory/旧教師値/元例外をfailure.jsonへ排他的に保存する。正常経路の照会/NN/方策/元Generator/学習係数は不変。公式10+計測6+教師6=22軽量検査合格（配布AST3564条件と多重Hit追加4条件を含む）。
O1教師値[-1,1]と採用条件は緩めない。勝者の多重HitによりS>1/U>1なら今もO1学習は拒否し、公式raw値を保持する。この場合の教師仕様は残課題。loser側rate>1でも公式得点が範囲内なら公式計測だけで拒否しない。修正native/学習改善は未検証。Source466原本は変更せず、新Sourceと再検証が必要。
GPU累計13,338.334秒、今回9,335.401秒。ローカル未精算/GPU実行/API予約0、同じquota起点を保持。8h残15,461.666秒ではfresh2群21600秒もmain lease24400秒も不足するためSTOPし、継ぎ足しや短縮で回避しない。次回mainのみでも累計37,738.334秒（約10.483h）、追加疎通等は別途必要で、未承認の追加消費は行っていない。
事前選択規則に従い検証済みR0を選択。learnerr0_e30_20261029_ready.zipをsubmissions/Desktopへ生成、flat13/4,538,975bytes/SHA62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13。20261028 readyと同一bytesであり、強化版の生成とは扱わない。既存実ZIP CPU/offline7戦の全原票と保存版/metadata/全SHAを再監査して検査を継承。O1/Ctrain途中重み不採用、新CPU評価/新規最終7/競技・パッチ投稿0、全監視終了。下流30/240/540/7の準備は未実行で保持。正本: experiments/2026-10-29_o1-cpu-plan/result.md、failed_main_settlement.json、zip_readiness.json。


## 2026-10-29 最新公開パッチ結果を回収

ユーザー指示によりDownloadsの10:56/10:57更新2原票を無変更保存。10/28 ready1637.6401831728276（前回比−21.0501193225971）、Rcap1496.9311790167885（−7.9390563168277）、差ready＋140.7090041560391。先頭recordはready8勝5敗/Rcap8勝24敗1分、前回比は3勝2敗/1勝4敗。掲載10明細は6勝4敗/1勝8敗1分、全20明細error=false、先頭recordとの合算0。新2原票5343bytes、全SHA/Downloads/CSV/Decimal・float独立集計/前回原票SHA不変の照合合格。手元ZIPの既存SHAとready28/29全bytes一致を確認。前回明細との処理時間除外一致は両方0だが、対戦の独立性や相手/seed/投稿ID/サーバーZIPは未確認。公開点を固定CPU比較へ加算せず、R0継続・Rcap不採用を維持。投稿/チェック操作/新対戦/学習/ZIP変更0、O1 STOP状態維持。記録: experiments/2026-10-29_public-ready28-rcap/result.md。


## 2026-10-29 教師値範囲外と再学習予算・公開点差を整理

今回ユーザー報告のready29公開点1517.3464242183882を原値保存。ready28の直近原票1637.6401831728276との−120.2937589544394は、同一bytesの別提出間の点差で、コード劣化や未開始O1の評価へ帰属しない。サーバー実ZIP/対戦条件/履歴差は未照合。原票は未取得、手元全bytes一致を再確認。
実Source106のcritic最終LinearとMSE、ReplayBuffer/outcome、TD/UPGO/return経路を調査。範囲制限はモデル由来ではなくteacher接続側。新研究O1_rawでは公式生Uを保持する案を第一候補とし、finiteだけでなく原票/公式再計算/配賦/float32/損失勾配更新を検査する。clipや非線形圧縮は目的を変える別仮説として分離。CPU evaluateとcheck_resultにもSの[0,1]仮定があり、入口だけの修正では再停止リスクが残る。115完走probeの最大|U|約1は旧検査の選別によるため、範囲外頻度の小ささを示さない。旧失敗seedの診断再演や人工境界fixedbatchを先に行い、旧99敗は護衛配置・標的選択の別研究へ回す。
現在quotaを今回1回だけ照会し累計13338.334秒/API予約0を確認。8hでは不足。12hは疎通3600+main24400+限定診断1800を加えると余白61.666秒のみで、提案は13h/余白3661.666秒/完全main retryなし。20hならmain/疎通の各1回完全retry時間は入るが、全原票と転送両コピー/将来CPU等を数えると10GiBに約0.67MiBの余白だけで実行案として非推奨。暫定保持13h案8.999345GiB、20h案9.999345GiB。native資源診断/再棚卸し/Input/live枠/epochの再検査が必要。予算・教師契約の承認や適用はせず、STOP維持、新POST/学習/対戦/重み変更0。詳細と根拠: experiments/2026-10-29_o1-restart-review/。


## 2026-10-29 O1_raw教師契約・CPU評価境界を別moduleで実装

ユーザー「教師契約・CPU評価検査の改修と境界テスト」に従い、変更前をコミット保存。src/terminal_teacher_raw.py、official_raw_result.py、kaggle_nb/o1_raw_cpu_check.py・cold_gate・evaluateを追加。旧O1[-1,1]、旧CPU実装/原票/採否境界・Sourceは不変。新schemaで公式生Uを保持し、Ctrain同一episode/O1_raw outcomeだけ変更、float32有限性と型/原票/公式再計算を要求する。範囲外S/Uをクリップせず、合法な値でも損失や勾配がfiniteとは未認定。CPUの公式応答/cold初回factory込み3秒/4CPU/7.5GiB/warmupなしを保持。単独得点資源検査のscore_rowはverified=Falseで、全stream/NN/3者初期物理RNGの独立監査前に性能標本へ受理しない。統計はO1_rawの新routeと契約/SHAを要求、固定N/全相手両色完全3者を検査し2対照/2SE/片側p.025/guard/独立4票を維持。
新11+旧22=33軽量テスト合格。配布AST3564条件、保存済み115probeの新旧教師一致/Ctrain同一episode、旧native CPU5相手×両色10条件の再計算を確認。偽成功/非有限/bool/改ざん/欠損/重複/冷間時間/RSS/契約違いを拒否。float32目標1e20は有限でも二乗誤差がoverflowする例を検査し、実損失/勾配/clip/Adam検査は次のnative gateとしてfalseを維持。ローカルtorch/numpy/Ray/ASRC起動0。新Source/全stream監査/回収器への配線・新seed台帳・native固定batchは次段階、旧ランチャーへ自動差替え0。13h案未承認で旧8h/STOPを維持し、GPU/新CPU対戦/投稿/ZIP変更0。既存api_rate.json変更は保持。正本: experiments/2026-10-29_o1-raw-contract/result.md・contract.json・verification.json。


## 2026-10-29 O1_rawを新Sourceへ接続しnative固定batchを準備

日本語での説明を継続する。ユーザー指定の新Source接続とnative固定batch準備を実施。Source106の全SHAを検証し新115memberを別archiveへ生成、主要train/ReplayBuffer/Generator/モデル等94ファイル不変。Generatorのraw接続・新教師票・replay監査・実終局window・新native gate/独立CPU検証へ配線。旧hook install・旧教師/固定batch/main解放票の混同を拒否。同Source SHA/両群4完走32更新/全API回収の新解放票を要求する。
実sampledと実terminal/paddingに、公式式で作る人工の正負U範囲外・loser多重Hit・ゼロ発射・TIMEUPを両windowへ投入する実検査口を追加。実moment/密報酬/return/係数1は維持、人工教師は実対戦結果でないと記録する。value critic/actorの非ゼロgrad、各更新後315tensor strict CPUロード、NaN/Inf/float32損失overflow拒否を新報告gateへ追加。
新8＋既存33＝41軽量テスト合格。実Sourceのhook/padding関数、全member/構文、凍結ファイルSHA、旧票/改ざん/未完了拒否、起動拒否4セルをstdlib/スタブで検査。ローカルtorch/numpy/Ray/ASRC起動0、実GPU損失/勾配/Adam未検証。Source未公開、seed placeholder未割当、13h案未承認で旧8h/STOP維持。準備Sourceはguardで起動拒否し、公開/POST/新対戦/新学習0。検査matrix増で各群fixedbatch上限600秒とする候補のため、両群全工程が予約内へ入るかSource昇格前に再確認する。途中候補はrevisionsへ保存し旧原本の上書き0。既存api_rate.json変更を保持。正本: experiments/2026-10-29_o1-raw-source-ready/result.md。


## 2026-10-29 O1_raw累計13hと公開・初回疎通の承認

ユーザー「GPU上限の変更やSourceの公開・起動モヤって」を直前の13h案に対する追加実行承認として記録。approval.jsonを作り旧失敗/旧quota基準を継承。gpu_reservation.assessへ明示的な承認票がある場合だけ拡張capを渡せる機能を追加し、デフォルト旧8hを維持。新5+既存28台帳テスト合格。新seed26970000..003/26972000..26974047とreplay26976001/002を既存config/cards/台帳とSource ZIPも含めSHA照合、既知重複0で予約。未知C++乱数履歴の非重複は主張しない。
新しい境界matrixをケース削減せず完了するため、初回疎通4500秒予約（input100/setup900/env300/両selftest240/両training1200/両fixedbatch1200/CPU300/exit60/余白200）。4完走32更新は不変、wall timeoutを各training600/selftest120として失敗時は原本回収し条件を緩めない。旧13338.334+4500+将来main24400+限定検査retry1800=44038.334秒、13h余白2761.666秒。10GiB全工程予約維持。117-file新Sourceをseed/承認へ束縛し、公開前4セル/旧train不変/全SHAの軽量検査合格。新Source公開・GPU疎通を終了全回収まで監視し、定期モデル起床を行わない。正本: experiments/2026-10-29_o1-raw-live/。


## 2026-10-29 raw470のUPGO検査停止を全回収・同条件修正

Source469は公開全原票8件715564bytesを回収検証。GPU470はCtrainの4完走32更新/正常終了の後、固定batchの「terminal batch did not change value advantage on valid actor rows」で停止。教師raw Uは0.58/-0.657/0.7/-0.475で二値から差があり、U同値が原因ではない。O1_raw未開始。失敗175原票28451688bytes、合計183原票29167252bytesを独立全SHA監査し、累計GPU14038.54秒/未精算0/API予約0へ精算。
凍結losses.pyの実UPGO/TD関数をscalar演算スタブで実行し、values1.5、二値終局1とraw終局0.5では非終局の有効actor行のUPGO advantageが一致しても、TD目標は変わる反例を確認。これは検査の「必ずactor変化」の前提が過剰だったことを示す。具体的な実batchの変化有無は次の参照比較で記録する。
新Source v2では同じraw batchを凍結原版compute_lossへも投入し、candidateの全損失/勾配/clip/Adam/RNG/目標/priorityを厳密比較する。critic TD目標の有効行での変化を必須化、自然caseのactor変化有無は真値を記録。正の範囲外caseはactor変化とcritic/policyの非ゼロ勾配を引き続き必須とし、負を含む全人工caseでcritic非ゼロ勾配と厳密な原版一致を要求。schema v2と相互整合したフラグ/実測表を要求する。学習Source/訓練条件/教師係数/seed/採否2SE/p/公式制限は変更しない。
使用済みsmoke seedの同条件retryと記録し、未使用seedの新規試験とは主張しない。main seedは未実行の予約を継承。旧Source/470/4片側試合は保持し成功pairへ混ぜない。13hに旧消費+新4500+main24400+検査1800=44738.54秒で予約、余白2061.46秒。旧失敗出力も再試行保持poolへ計上。新正本: experiments/2026-10-29_o1-raw-live-v2/。
