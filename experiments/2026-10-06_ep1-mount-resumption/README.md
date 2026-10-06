# EP1：102のマウント失敗を避けて不足診断を再開

変更前保存はafd3ff6。151のKaggle UIエラー文で、defence-ai102 Outputをマウントする処理のERRORED_MOUNTING_DATASET/30回retry exhaustedを確認。[原文](mount_failure.txt)。旧129のUI原因は未確認。旧124/129/151のerror・原本・POST lockと既存実行版は保持する。

不足Blue/H4の基準Inputを102から126 v1へ置き換える。126のA_referenceは元102 Aと全正規化4ストリーム・物理/観測/行動/RNG/結果・参照共有関係が完全一致し、固定288秒Blue/BlueF2の入力SHAも一致した。[検証原票](anchor_repair.json)。元の科学的確認点とカードは保持し、保存原票の参照先だけ変更する。実行中の通常AとEP1は新しい同Notebook/CPU対であり、126の過去試合と別CPUの候補を対にしない。

確認済み14診断は全原票SHAと独立検査済み報告を継承。不足2診断の原票合格後だけ、元のseed26100610..29・赤青・H4/BenchMark・交互順序の160比較を最大2系統で開始する。21 Notebook、172..192 v1予定。192は全段階合格時の探索最終予定。初回Input4 v2/11 v1/126 v1、性能比較は4 v2/11 v1のみ。全ジョブのInputに102を指定しない。

Agent/L50/ZIP・EP1規則/NN計算/側録・元30＋追加8 helper・run_batch・回収器/controller・image・3秒/7.5GiB/1800秒・20 seed対応差/SE・独立追試条件は元版と同じ。CPU選別・許容誤差追加・POSTの自動再送・自動採用を加えない。空出力の失敗保存と別系統回収、通信中断の同版GET再開は保持する。

9群の軽量検査に合格。元102/代替126全原票一致、288秒確認点、実run_batchのマウント後参照検索、欠損/改ざん/重複の拒否、21 Notebook、14継承、空出力/途中取得/別系統回収/段階順序/対応SEを検査した。ローカルASRC/Ray/torch/pickleなし。Kaggleでの新Inputのマウントと実完走は原票回収後に判断する。

```bash
.venv/bin/python experiments/2026-10-06_ep1-mount-resumption/verify.py
.venv/bin/python experiments/2026-10-06_ep1-mount-resumption/start_watcher.py --launch
.venv/bin/python experiments/2026-10-06_ep1-mount-resumption/controller.py --status
```

開始は保存コミット後に一度だけ。追加の手動Save/POSTは不要。Macの電源・通信・蓋を開けた状態を維持する。現在地は [開始記録](launch_result.md)、検証結果は [結果](result.md)。
