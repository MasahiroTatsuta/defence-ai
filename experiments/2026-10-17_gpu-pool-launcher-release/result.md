# 本学習への後続準備コード（未POST）

基点はdefence-ai269 v1の実GPU8戦/64更新・全回収合格版。
record_weightで正の過去コピーIDのキャッシュ型を処理し、疎通4戦先行時の32更新待ちを追加。
NN/重み/報酬/行動/相手生成は維持。軽量11群合格、外部POST/GPU再実行0。
GPU実測とこの準備版の検査範囲は区別する。
[成功原票・独立検査・次の作業](../2026-10-17_gpu-pool-recovery/result.md)。

本学習用Notebook/実行bindingと3h/300秒drain/1GiB保全の実測は次工程。
今回のgpu_pool_smoke_release.ipynbは疎通の再現用であり、本学習Notebookではない。
