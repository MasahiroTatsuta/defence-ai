# EP1の接続・軽量検査

変更前 `a0edec6`、既存追跡ファイルの変更なしを確認して着手。前回の規則は同一SHAのまま実験専用helperに接続した。通常A/読取り/候補の原票・NN側録検査、段階Notebook26件と最大2系統の監視・回収を実装した。

軽量8群合格。全26 Notebook/AST接続、194保存入力の独立距離順位、6条件×4modeの24接続ケース、発射ゲート6種の不成立/欠損/曖昧/非有限/ID不一致/同距離順位、4つの保存A原票、NN bytes shape/正規-inf/NaN拒否、実側録wrapperのスタブ6推論（余分な推論0）、176カードの段階条件/最大2/停止/再POST拒否、20seed対応SE/未完了/SE0/悪化を検査した。既存RuleBasedV1の軽量テストも全通過。

Macで実ASRC/Ray/torch/pickleを起動していない。実CPUでのNN側録の中立性、完走、性能改善、提出互換性はこの軽量検査だけでは未確認。Agent/L50/提出ZIP/no_candidate_selectedを維持する。

開始前GETはInput defence-ai4 v2/11 v1/98 v1のcompleteと、新規defence-ai124の完全な所有一覧での不存在を確認済み。実開始と現在の回収数は [launch_result.md](launch_result.md) を参照。
