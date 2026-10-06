# 修正と回帰検査

固定L50のPolicyはisDeterministic=Falseで、NN forward後のdist.sample(False)が乱数を消費する。旧検査器の「forward後＝行動選択後」を、時点ごとのforward不変・warm入力不変・Policy間/Policy後→deploy整合の検査へ修正した。NNやsamplingを変更していない。

生UUID比較は、2026-10-04の検証済みreference_structure/track_structureを関数本体のAST一致と出所SHAで照合して使用。生UUIDを一斉に置換してもラベル/参照共有関係が同じなら一致し、参照/ラベルの破損5種は拒否する。数値の許容誤差を追加しない。

旧124の1548推論を修正したcheck_match全体で再検査成功。全NN bytes/mask/hidden/RNGの整合、旧通常Aとの全4ストリーム/388物理フレーム/結果一致、固定339秒RedF3入力照合、診断/変更なし対の比較経路にも合格。原票・旧error/failedは変更せず、新しい診断標本へ合算しない。

確率的行動stubはcold model構築と6回のsamplingでRNGが進み、実側録wrapperとcheck_nn全体を通過。forward/warm/後続RNG・観測・hidden・合法logitの-infなど6種の改ざんを拒否した。従来のスタブが検査器全体とsamplingの乱数消費を扱っていなかった点を補った。

軽量9群は26 Notebook/AST、194幾何入力/24接続fixture、6発射ゲート/不正幾何、4旧A原票、byte/mask/NaN、確率的側録、実124回帰、176段階カード/最大2/異常停止/再POST拒否、20seed対応SE/未完了/SE0/悪化を含む。実Kaggle同CPU対の中立性とEP1性能改善は未確認。no_candidate_selectedを維持する。
