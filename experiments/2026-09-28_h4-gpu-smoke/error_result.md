# 保存版2のBlue接続エラー回収・revision 2修正（2026-09-28）

**原因はHandyRL環境生成時のseed型の不一致。初回対戦前に停止し、GPU学習は未開始。**
実行前を1fa857aへコミットした。修正版Notebookは軽量検証を通過したが、実Kaggleでの完走は未確認。

## 回収結果

- 対象: masahirotatsuta/defence-ai6 保存版2。fetch_kernel.pyでソースとOutputを取得。
- 実行ID: gpu_h4_smoke_20260928T065825Z_130291。summaryはfailedを維持。
- Notebookログ末尾295.906秒（約4分56秒）。preflight_Blueの処理開始から失敗まで0.125秒。
- 完走0試合、Red接続試験未実行、学習更新・新しい保存重みなし。
- GPU T4・Internet On。環境チェック成功、torch2.7.0/Ray2.46.0、CUDA backward成功、pip check成功。
- 実Notebookのコード4セルは実行前版に一致。Outputの全57ソースと初期Learner-50のSHAを照合。
  ソース・ログ・設定等74原本のSHAを[台帳](recovered/error_v2_recovery.json)へ保存。原本summary/logは変更していない。
- APIメタデータのlastRunTimeは9月25日という古い値だった。保存版番号だけでなく実行ID、内容、コードとハッシュで今回の実行を特定した。

[原本Blueログ](recovered/gpu_h4_smoke_20260928T065825Z_130291/preflight_Blue.log)。
署名付きダウンロードURLのキャッシュは/tmpだけに置き、回収記録へ含めない。
初期重みはcheckpoints/2026-09-28_h4-gpu-smoke/Learner-50.pthへ保存し、Git対象外。

## 原因と修正

preflightはManager.seedへ26092801を設定する。
配布HandyRL環境のoverriderはconfig["Manager"]["seed"]にworker_indexを加えるが、
C++境界から来る値はPython整数ではなくnljsonのラッパーで、加算できずTypeErrorとなった。
SimulationManagerがこれをRuntimeError: std::exceptionとして返す。実エラー位置はEnvironmentの75行目。
モデルのロード・H4との対戦・GPU学習に到達する前の失敗で、性能比較の結果ではない。
従来GPU学習にはこのpreflight固有のManager.seed追加がなく、過去のGPU成功と矛盾しない。

Notebookは固定ソースの原本SHA確認後、一時コピーの該当式だけ修正する。
nljsonの場合は()でPython値を取り出し、その後に元と同じworker_index+1024*vector_indexを加える。
元からPython整数なら従来の計算を維持。seed未指定時は追加しない。
原本ハッシュと修正後ハッシュを分けて記録し、対象式の不一致・重複時は停止する。
リポジトリの配布ソース・H4方策・Learner重み・報酬・提出ZIPは変更していない。

preflightには実際のsimulator_seed照合と処理段階の記録も追加した。
id=0の接続試験はworker_index=1なので、実seedはBlue26092802/Red26092803となる。
この値を検査する。試合の初期条件を変えて成功扱いにする修正ではなく、既存のseed加算意図を実行可能にする修正。

## 検証と次回

`PYTHONPATH=/tmp/defence-ai-h4-verify-deps .venv/bin/python experiments/2026-09-28_h4-gpu-smoke/verify_local.py` 成功。

- 回収した実Environment.__init__を抽出し、nljson相当のスタブで旧版のTypeErrorを再現。
- 修正版は整数/nljson、seedなし/赤青seed、worker番号3条件の18組に通過。
  worker/vectorの加算、元overrider呼出、入力不変を確認。
- Notebook4セルfixtureで、原本照合後の互換修正・更新SHA・revision 2を確認。
- 元H4との120行動一致、実Generatorのスタブ4試合、30対戦カード、学習データ除外、厳密ロード、失敗保存等の既存検証も通過。
- 実torch/Ray/ASRCはローカル未起動。実C++環境との接続・H4の行動一致・学習更新は再実行で確認する。

既存defence-ai6へ[修正版Notebook](../../kaggle_nb/notebooks/gpu_h4_smoke.ipynb)を再インポート、または[貼付4セル](../../kaggle_nb/notebooks/gpu_h4_smoke_cells.md)で全置換。
GPU T4・Internet On、Inputはsimulator Dataset、defence-ai保存版30 Output、defence-ai2保存版4 Outputのまま。
新しいSave & Run Allで最初から実行する。過去の環境準備Notebookは再実行しない。
目安60〜90分、全体3時間。両陣営接続試験→2 epoch学習→検査の順。失敗時停止・ログ保存。
GPU枠は画面で確認。強さの改善と提出互換性、初回3秒の安定性は別途検証が必要。
