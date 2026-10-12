# 整数マスク検査の初回短縮とCPU動作検証（事前固定）

変更前は07cdd18。238の4タイムアウトと旧233の失敗を保持する。短縮対象は
固定runtimeで確認したtorch.nn.functional._check_key_padding_maskの通常整数検査だけ。

- 候補は別helperとして保存。元Agent/ZIP/L50/native wheelを上書きしない。各冷processの直前だけ、同じSubmissionAgentパスへ元版または候補を配置し、全原本とSHAを残す。
- CpuPolicy.stepの間だけ検査関数を置換し、finallyで復元。Tensorの通常整数サイズのみ、元と同じ順序でbatch/widthを検査し、同じAssertionErrorと文言を返す。特殊なTensor/整数型/記号形状は元関数へ戻す。
- 実runtimeの元関数ASTを照合し、未知の実装を短縮対象にしない。NN、重み、数値演算、行動分布、乱数初期化・消費を変えない。SymPyの事前import、モデルwarmup、時間制限の移動・緩和をしない。
- 境界条件・例外復元をstdlibのスタブで検査。実Tensorの元/候補の正常・不正形状、エラー順序/型/文言、RNG不変は別Kaggle processで検査し、冷推論へ初期importを持ち込まない。
- Input226 v1・新版Dataset v1・固定image、Python3.10/torch2.7.0+cpu/CPU4/offline/Private、行動3秒/RSS7.5GiBを継承。学習しない。
- 固定seed26101242のL50対BenchMark/H4赤青で、元→候補を別冷processで計8初回診断。重いcProfile/層別計測を使わず、双方同じ軽量捕捉で観測/NN/hidden/315state/行動/Python・numpy・torch RNG前後の7SHAを厳密比較。
- 全8成功、全4対SHA一致、候補で短縮関数が実際に呼ばれ復元され、元より全4条件の初回時間が短い場合のみ、同CPUで計8完走診断へ進む。元→候補、対BenchMark/H4赤青を同seed・別冷processで各1試合。最初1対の原票合格後に残3対。
- 完走では全チーム行動の観測/NN入出力/hidden/行動/RNG前後を制限計測後にSHAで保存・比較し、全順序/件数/得点を一致検査。生UUIDを直接比較しない。全試合は通常validatorの原票・時間/RSS検査を通す。強さの標本へ加算しない。
- タイムアウト・不一致は保存してゲート未合格、後段を止める。CPU選別、再試行で成功への置換、許容誤差追加をしない。初回ゲート失敗時も8原本を回収する。
- GETで全回収・実保存版/4セル/image/設定/Input版・全SHAを独立再検査。自己所有一覧で不存在を確認した新slug239 v1へPOST一度、旧234〜238とlockを再利用しない。Notebook上限2時間、GET監視4時間。

性能追加0、自動採用なし/no_candidate_selected。8完走成功でも300戦評価の未完了と
最終投稿環境の確認は残る。短縮効果は実測前には確定しない。
