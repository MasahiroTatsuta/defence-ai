# 固定batchのモデル再構築を修正して同条件で再実行

2026-10-19。変更前e1ff3482に287 v1の失敗278原票/34,218,652bytesとPOST lockを保存済み。R0の4戦32更新は完了したが、gpu_verify.pyがNN構築後のmodel.model_configを再利用して出力層を二重追加した。厳密ロードで停止し、R1は未開始。元8戦成功へは加算しない。

修正は診断用のモデル再構築だけ。SHA固定のC0/model_config.json（GPU270 training_specの構築前設定と同一）を使い、capturedからcustom_classes/auxiliary_task_truth_spaceだけを戻す。元のmodelclass・batch・hidden・重み・optimizer・RNGとstrictロードは保持し、不足キーの無視/削除はしない。実NN constructorのhead追加ASTをstdlib stubで再生して二重追加の再現と修正を検査する。

別retry1 Notebookと新slugで、同seed26111000〜03、R0→R1、各4戦32更新、内部B・固定H4/C0・単一T4・同じ係数/有限/勾配/priority条件を再実行する。旧runtime/原本を変更せず、全8戦を新Notebookで完了・全回収する。本学習/性能比較/投稿には進まない。先行失敗のGPU実使用608.651秒も累計予算に残す。
