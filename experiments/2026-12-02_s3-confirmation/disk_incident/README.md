# 空き容量不足での起動停止と再開（2026-12-02）

- 14:42 JST（05:42:57 UTC）、confirmation_16 のPOST前の確認（launch.py：空き12GiB以上）が空き約11.6GiBで不成立 → `live/post_error.json`。POSTは0（runs dirも作られていない）。controllerは起動済みの4job（12〜15）を回収・検査してから止まった（16/20 job合格）。原因はメモリ不足によるスワップの増加（3.1GB使用）と読む。
- ユーザーが別の場所で容量を空け（空き16.8GiB）、「Dry runと並行してjobの続きを」の指示で、`post_error.json` をここへ退避し、同じ `python3 -B control.py` で再開した。コード・seed・判定・12GiBの確認は不変。
- 並行して、ユーザー承認（「退避済みの原票を消す」）により、Release退避・照合済みの原票の削除の dry run を `experiments/2026-12-02_local-prune` で実行中。
- 再開前のcontrollerが4jobを回収して止まったときの `live/error.json`（RuntimeError、15:13 JST）も `error_drained_20261202T061358Z.json` としてここへ退避した。
