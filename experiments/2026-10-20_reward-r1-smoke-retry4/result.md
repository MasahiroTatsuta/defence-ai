# R0/R1 GPU疎通・全回収完了

2026-10-20。defence-ai291 v1（kernel139695449）が正常終了し、保存実4セル・Private/T4/Internet・固定image・Input270 v1/新版Dataset v1・全ソース98件を照合。全444出力＋API原本5件＝449原本62,570,524bytesを回収し、内外inventoryの全SHAと独立監査が合格した。

| 項目 | R0 | R1 |
|---|---:|---:|
| 完走・エラー | 4戦・0 | 4戦・0 |
| GPU更新 | 32 | 32 |
| 学習機のみのreplay | 16 | 16 |
| 学習区間の実測秒 | 268.461 | 267.221 |
| 全replay再展開・保存重みの有限値/更新・厳密CPU読込み | 合格 | 合格 |

両群は同じT4 UUID `ca0bfe5c-994d-5fb0-b56f-e4bb2fd26388`。C0からfresh optimizer/replay、CPU actor2・各1thread・actor GPU不可、固定H4/C0×赤青、seed26111000〜03/replay26115001、R0→R1を維持。初期物理4対一致。Notebook内の実処理930.199秒、起動に対応する確定GPU枠消費947.687秒。GPU予約0・残22.134時間。

実固定batchを使い、元コード対α1の損失・勾配・clip・Adam・priority・target・RNGが完全一致。α0では方策へのreturn加算だけを除外し、両Critic・priority・target・RNGの一致とvalueだけの方策損失を確認。α0/1各NaN故障を拒否。今回の捕捉batchの勾配cosは両群0.933089、advantageの符号反対49/256要素であり、全体の勾配対立やR1の性能改善は示していない。

前版290は8戦64更新・GPU検査合格後、R0の終了報告replay12件でCPU検査不通過。全442原本62,547,402bytesを保持して失敗認定を維持。完走数の更新と最後のfeedが並行可能だったため、reportを同じmutexで同期し最大20秒で16件drainを確認する受領票を追加した（修正77c430d9・起動固定fed5d4ad）。学習式・重み・seed・各4戦32更新・16件・strict条件は維持。旧12件の再現・修正・欠損/過剰拒否など軽量16件合格。検査器のモデル再構築修正も継承する。

初期失敗287・停止288/289・失敗290・成功291の全5回、1,179原本160,122,606bytesを再SHA照合。失敗・停止のPOST lock/原票を保持し成功8戦へ加算しない。最新APIで全5回terminal、全監視/SSE/caffeinate/無応答検出器の終了、実行中・回収待ち0を確認。Mac常時稼働は不要。

ユーザー指定の「5分以上無応答なら同条件で再アップロード」をAGENTS.md/RULES.mdに保存し、共通response_watch.pyを実装・回帰4件合格（3eaa29a7）。新しい保存版ログから300秒で検出、API runningだけではタイマーを戻さない。旧原本を残し、Codexが同条件で再POSTする。検出器単体はPOSTしない。旧版の手動停止を必須条件にせず、実行枠/GPU枠/事前予算は維持する。今回も併用し、正常終端で再POSTせず回収へ進んだ。

本学習・CPU性能比較・投稿は未開始、性能サンプル加算0。次はR0/R1本学習のbinding・実行予算・全回収の接続確認。既存Agent・提出重み・ZIPを保持する。次工程では本dirのgpu_verify.py/model_recipe.pyと修正済みhelpers/pool_hooks.pyを継承し、旧generic実装の未修正検査器/終了報告をそのまま使わない。

原本対応・完了票: [overall_completion.json](overall_completion.json) / [全回収票](job01/recovery_report.json) / [独立監査](job01/saved_version_audit.json) / [GPU Notebook](../../kaggle_nb/notebooks/reward_r1_smoke_retry4.ipynb)。
