# EP1回収：通常Aは1戦完走、検査器の前提不備で停止

defence-ai124 v1/kernel137257992はAPI error。実保存4セル・旧image・CPU/Private/Internet Off/TPU Off・Input defence-ai4 v2/11 v1/98 v1を最新GETと保存原本で照合した。実験出力105件＋API原本6件、計111件/35,838,342 bytesのサイズ・全SHAを再検査。API出力123件のうち18件は__pycache__で、既存回収規則に従い除外している。

最初の通常A_reference（seed26100510/Red/H4）は1161 simulation秒・387 step・1548 NN推論で実対戦完走、対戦エラー0、結果loss、スコア0.3147142857。Notebook全体8分33.25秒。cold startと全NN側録を含むPolicy時間＋adapterの最大0.505853秒、最大RSS0.889046 GiBで3秒/7.5 GiB以内。EP1_readonlyは未実行なので、診断1対の合格は0、元campaign検証済み試合0、全176予定の未実行175、性能追加0。

停止原因は、こちらのep1_verify.check_nnがNN forward直後とPolicyの行動選択後のRNG SHAを同一と要求した不備。固定・SHA照合済みのgetUserPolicyはisDeterministic=Falseで、配布StandalonePolicyはdist.sample(self.isDeterministic)を呼ぶ。NN計算後の確率的な行動選択で乱数を消費するため、この2時点の同一要求は成立しない。元の誤ったassert位置で失敗することをローカルの標準ライブラリ解析で再現した。

全1548推論のbyte/shape/入力前後/hidden遷移/初期zero hidden/37 logits・512 hidden/mask/正規-inf検査は独立再検査に合格。forward前後のRNGは全1548一致、warm推論前は1547一致、cold model構築1回を区別。行動選択後は全1548でRNGが変化し、同フレーム内1161リンクとPolicy後→deployの1548リンクは完全一致した。RNG SHAやNN bytesの一致基準に許容誤差を追加していない。

さらに、EP1のequal_fullが別プロセスの生UUID文字列まで直接比較する潜在不備を確認した。座標3表とtrack_idsの生UUIDは別プロセスで変わる。2026-10-04に修正・検証済みの比較器をSHA照合して再利用したところ、識別子ラベル・共有関係は一致し、全388物理フレーム、387判断フレーム、weapon_pipeline、fallbackの全正規化記録・観測・行動・deploy RNG・結果が固定された旧通常Aと完全一致した。除外した時間値は既存規則のadapter_seconds/measurement_secondsだけ。元の誤った検査器と原票は変更していない。

監視は2026-10-06 11:32:31 JSTに異常停止し、PID70735/caffeinate70736は終了、実行中0、後続25 Notebook未開始。今回の回収でPOST0。Agent/L50/提出ZIP/no_candidate_selectedと旧失敗を維持する。性能改善・読取り側録の対比較は未確認。次は上記2検査前提の修正と実原票を使う回帰検査、その後に新しい実行版を保存して最初1対を同CPUで開始する。
