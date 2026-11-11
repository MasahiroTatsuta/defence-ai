# 初回CPUモデル検査（2026-11-11 JST）

**defence-ai568 v1のCPU契約検査に合格。改善効果はまだ未測定。**
保存版の全22ファイル9,001,427bytesを回収し、一覧・SHA・4セル・Input・CPU/offline条件を照合した。
正本は`bootstrap_completion.json`と、その`output_root`にある`contract/model_contract.json`。

- 固定94観測で、ゼロ初期化した追加モデルとR0のlogits・hidden・乱数が厳密一致。
- 人工的な1更新で追加部分の勾配が有限かつ非ゼロ、R0の315テンソルと勾配なしを確認。
- 標的選択・無効行動maskを維持し、行動logit補正上限0.5、CPU strict再読込みに合格。
- 追加学習対象56,994パラメータ。保存stateはbaseを含め339テンソル。
- 初期重みは人工更新**前**に保存。SHA `722bc38b10189751bbb0a0873150a4017c8fad153a2196a1ad927e2cd1ce739d`。
- `SwitchResidual_zero.zip`は14 flat / 4,201,896bytes、SHA `8fe74d6bcb2c38f23afb4a83eb6b94a7d5e0a59df9abeadddcac7cbb28e29f57`。
  未学習の検査用パッケージで、提出推奨・強化済み成果ではない。

先行567 v1は人工更新後の標的logits比較で失敗した。比較側だけ勾配計算が有効だったため、
両側を提出Policyと同じ`no_grad`条件に揃え、更新前の厳密一致も追加して568を実行した。
許容誤差は導入せず、同じ更新後検査が合格した。567の全原本とPOST lockは
`bootstrap_failures/567/`に保持し、失敗分5,351,741bytesを追加retry枠へ計上する。
それ以前のローカルCA探索失敗はPOST前で、`preflight_failures/001_CA_lookup/`に保持する。

実Policyのsamplingと連続hiddenの同値性、実学習loss、GPU更新、性能向上はこの検査では保証しない。
次段はB26/H4/C0×赤青×R0/Zeroの12戦。各実観測列を両パッケージで再生して行動・NN・hidden・乱数を比較する。
v1.2.0のIRST順序が別実行で変わるため、別試合の軌跡一致を同値性の証拠にしない。
先頭2戦の全回収合格後のみ、新CPU最大3件で残りへ進む。GPU新規使用は0。

省エネ監視は`tools/codex_eco.py`。実取得残20%以下でモデル作業を止め、監視・回収scriptを継続する。
前窓の自動再開はexit1で失敗。今回、エラーを固定カテゴリだけ保存する診断を追加したが、
reset後の本番再開成功は未確認。正常な待機に定期モデル呼出しは使わない。
