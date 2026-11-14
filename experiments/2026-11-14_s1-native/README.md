# S1 native疎通12戦（2026-11-14）

[設計](../2026-11-14_s1-design/design.md) / [実装](../2026-11-14_s1-source/result.md)のS1a(K=1)/S1b(K=2)を、実simulator（Kaggle CPU・v1.2.0）で初めて動かす。性能判定には使わない。

- Agent: `s1_source.zip`（S1候補ZIPと同一bytesのAgent 3ファイル＋arm定数2つ）をNotebookへ埋め込む。新Source kernelのPOSTはしない（G1はSource655を別kernelで公開したが、今回は計測Notebookと同じ埋め込み方式で済ませる）。
- 計測: G1探索と同じNotebook構造・同じ検査（全原票SHA、公式制限、NN厳密replay、同seed初期物理一致）。G1用のprobe/checkをS1用に置換（`helpers/s1_probe.py`、`s1_check.py`、`s1_worker.py`）。`test_check.py`で合成記録による自己検査（16件合格・改ざん2種検出）。
- カード: 新seed 28081001 × B26/A25 × Red/Blue × R0/S1a/S1b ＝12戦、1job。
- seed: `seed_audit.py`で全保持ファイル132,323件・ZIP内12,305項目を検査し、native1・探索20・追試45の計66 seedに衝突なし（`seed_binding.json`）。G1の未解放seedは使わない。
- 合格条件: 12戦error0、両色でS1の実turn変更とSTRIKEあり、役の不一致0・K超過介入0、自機MWS時はR0、行動3秒/7.5GiB内。
- 起動: `python3 -B control.py`（完了済みなら起動しない）。通知: `wait_event.py`。
