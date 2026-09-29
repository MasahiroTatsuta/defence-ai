# GPU比較Notebookの準備結果（2026-09-28）

**2026-09-29回収追記**: A正常・BのNaNで比較未完了。[回収結果と次の作業](error_result.md)。以下は実行前の準備記録。

既存相手構成とH4混合を各3時間学習するNotebookを作成し、ローカル軽量検証を完了した。
**Kaggleへのアップロード・実行はまだ。学習成功や性能改善の結果ではない。**
変更前はコミット0919164へ保存。実行条件は[plan.md](plan.md)。

## 実行するもの

[gpu_h4_comparison.ipynb](../../kaggle_nb/notebooks/gpu_h4_comparison.ipynb) /
[貼付4セル](../../kaggle_nb/notebooks/gpu_h4_comparison_cells.md)。
新規Notebook（推奨名defence-ai7）、GPU T4・Internet Onで、新しいSave & Run All。
Inputはsimulator Datasetとdefence-ai6保存版4 Outputの2点。目安6時間半〜7時間半、全体上限8時間。
保存版4の成功ソース57ファイルと配布wheelをSHA照合し、6つの比較helperを追加する。
Inputの不足・別版・重み不一致は学習前に停止する。過去の準備Notebookを再実行する必要はない。

両条件は同じ固定Learner-50から開始し、optimizer/replayは新規作成する。
A_controlは既存相手構成、B_h4は半数H4。赤青交替、同じカード番号の配置・機体性能を両条件で揃える。
モデル・報酬・観測・行動・2ワーカー・バッチ4などは成功済み疎通の設定を維持する。
同じ学習時間目標でも、処理試合数・更新数・停止時刻は異なり得るため実績を記録する。
正常時間終了時の最後の番号付き重みを選び、途中の勝率による選別はしない。

## ローカルで確認したこと

- 配布wheelの実MatchMaker本体による160カードで、赤青交替、H4割合、過去重みの陣営名、同番号の配置・性能一致、NumPy乱数状態の復元を検査。
- 生成設定を成功済み保存版4と比較し、意図した時間・seed・対戦生成・出力先以外の変更がないことを確認。
- Notebook全4セルを外部処理のスタブで実行し、Input照合、接続試験→A→B→結果照合の順序、CPU検査時のGPU非使用指定、成功結果保存を確認。
- 実際の記録検査関数で時間未達、不正な学習側重み、配置不一致を拒否。学習失敗・残り時間不足を成功にしないことと、不正Input拒否も確認。
- 実launcher関数をスタブ実行し、各actorの初期化、Python/NumPy/torch開始seed、条件ごとの別クラスタ、正常時と学習失敗時のshutdown・actorログ保存を確認。
- Notebookと貼付セルの一致、既存RuleBasedV1の軽量Policyテストが通過。

Inputの別名リンクを先に探索すると本来の実行ディレクトリを見落とすケースをfixtureで検出し、実体名の照合へ修正した。
軽量検証にはNumPy/PyYAMLとスタブを使用。実torch/Ray/ASRCはローカルで起動していない。

再実行コマンド（PyYAMLは既存の一時検証先を使用）:

```bash
PYTHONPATH=/tmp/defence-ai-h4-verify-deps .venv/bin/python experiments/2026-09-28_h4-gpu-comparison/verify_local.py
.venv/bin/python tests/test_rulebased_v1_policy.py
```

## 回収時とその後

出力はgpu_h4_compare_<実行ID>、完了状態はpassed_pending_recovery。
保存版・実Notebook・全ソース・重み・全試合記録を回収時に独立照合する。
学習時間差が5分を超える場合はtiming_review_requiredを確認し、比較条件を再検討する。
非同期処理やGPU計算の完全再現を保証する設計ではなく、単一学習seedの比較である。

性能はその後、最後の重み2つと固定Learner-50を未使用seed・赤青・H4/BenchMarkでCPU独立評価して判断する。
そのCPU評価Notebookは未作成。新重みの3秒・7.5 GiB・オフライン・初回時間の安定性も未確認。
既存の固定Learner-50と提出ZIPは変更していない。

- 初期重みSHA256: `0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d`
- 固定ZIP SHA256: `a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54`
