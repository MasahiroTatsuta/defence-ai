# TF2F完了分の回収結果（2026-10-05 17:01:01 JST）

完了済み12 Notebookの84試合（診断12＋本比較72）を独立再検査し、対戦エラー0を確認した。全体172試合の完了ではない。本比較の残り88試合は既存監視器が自動実行・回収を続けている。

| 項目 | 検査済みの範囲 |
|---|---|
| 診断 | 12/12試合・6/6対 |
| 保存状態 | 9/9状態、元・介入行動/hidden/RNGが旧再推論と完全一致 |
| 本比較 | 72/160試合・36対・9 seed |
| 対戦エラー | 0 |
| 成果物 | 3,726ファイル、556,844,107 bytes（API原本6件/Notebookを含む） |
| 行動時間の保守的合計最大 | 1.039441556秒（制限3秒） |
| 最大RSS | 0.892162323 GiB（制限7.5 GiB） |
| 最大試合外側時間 | 676.566762514秒（制限1,800秒） |
| NN検査 | 102,389推論、NaN/+inf/合法-inf/hidden異常0 |

回収対象はjob01..11とjob13、Kaggle defence-ai95..105/107各保存版1。`fetch_kernel.py`のGET取得を使う既存監視器が保存した原本について、verify_jobを別プロセスで再実行し全12報告と完全一致を確認した。全inventoryのサイズ/SHA、実保存版/kernel ID/4セル/実旧image、CPU・Private・Internet/TPU/GPU Off、Input defence-ai4版2＋11/64/65/66版1を照合。環境、元30/追加helper、提出Agent、L50重みとZIPも固定SHAに一致。陣営・seed・相手・variant識別の重複0。

診断6対は旧TF2アンカーとの全原票一致、介入時点までの物理/NN/射撃/観測/RNG一致、保存9状態の元/介入行動・hidden・RNG完全一致に合格。変更0の対照は全試合一致。全NNのマスクとhidden、射撃6値以外の親観測bytes、実Agent履歴/射撃/物理/RNGを独立検査した。旧70のhidden差の原因を特定したという意味ではなく、新しい12診断が元の厳密条件を満たしたという結果である。旧70の1完走を新標本へ合算していない。

17:01 JSTの最終GETではdefence-ai106 v1/kernel137143971（job12）とdefence-ai109 v1/kernel137147773（job15）がrunning。kernel IDの実値は[最終API照合](final_live_api_verification.json)を正本とする。残り88試合のうち16実行中、job14/16..23の72は待機。監視PID51631/caffeinate51632は生存、診断後の固定160比較を最大2系統で自動継続している。今回の手動POST/再Save/対戦再実行0。旧70/93のerror/原本/lockを保持。

全160試合が未回収なので平均・対応差・SEの採否計算は未実施、not_evaluable・正式no_candidate_selectedを維持する。完了後にH4相手のseed赤青平均対応差/SEを主指標として検算し、正の2 SEと負の相手/陣営フラグなしでも独立追試待ちとする。Agent/L50/ZIPに変更はない。提出前残検査も完了扱いにしない。Macの電源・通信・蓋を開けた状態を維持し、手動Save/POST追加は不要。

[初回76試合の独立検査](verification.json) / [追加job13を含む最終84試合の検査](final_verification.json) / [API初回照合](live_api_verification.json) / [最終API照合](final_live_api_verification.json) / [監視稼働の確認](monitor_observation.json)。
