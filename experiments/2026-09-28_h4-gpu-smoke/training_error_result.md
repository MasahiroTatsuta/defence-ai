# 保存版3の学習起動エラー回収・revision 3（2026-09-28）

**seed修正後の両陣営接続試験は成功。GPU学習はLearnerの環境初期化中に停止し、更新0・保存重み0。**
変更前を7ed23bfへ保存。修正版は軽量回帰検証済み、Kaggleでは未実行。

## 回収した内容

fetch_kernel.pyでmasahirotatsuta/defence-ai6保存版3を取得。
実行IDはgpu_h4_smoke_20260928T075428Z_f0d6d1。原本summaryの状態はfailed、計測時間582.004秒（9分42秒）。
Notebook全体ログ末尾は600.584秒。GPU T4・Internet On、torch2.7.0・Ray2.46.0、環境チェック/pip check成功。
実Notebook4セルの一致、全57ソースと初期Learner-50のSHAを照合。
ログ・設定・ソース等79原本のSHAを[台帳](recovered/error_v3_recovery.json)へ保存した。
署名付きURLのキャッシュは/tmpだけに保持。回収原本のfailedは書き換えていない。

| 接続試験 | 所要時間 | step | Learner行動 | H4行動照合 | 実simulator seed |
|---|---:|---:|---:|---:|---:|
| Learner Blue | 182.465秒 | 492 | 1,968 | 891/891一致 | 26092802 |
| Learner Red | 115.609秒 | 378 | 1,235 | 755/755一致 | 26092803 |

両方ともpassed、初期重みの厳密ロードと元H4 Policyとの全行動一致を確認。
今回の2試合は接続試験であり、CPUの性能比較・3秒制限の合格・過去独立評価への合算には用いない。

## 学習が停止した箇所と修正

[training.log原本](recovered/gpu_h4_smoke_20260928T075428Z_f0d6d1/training.log)では、
Rayのローカルクラスタ起動後、Learner.__init__→make_env→Environment._policySetup→dummyEnv.resetでRuntimeError: std::exception。
このためActorDiedErrorで終了。重みロード・学習更新より前の停止である。
モデル更新回数0、新チェックポイント0。環境確認用CUDA backwardの成功とは区別する。

実コードを照合するとlaunch_training.pyはadditionalInitializerへH4登録関数を渡しているが、
HandyRL Environment/GymManagerの経路にはそれを呼び出す処理がなかった。
旧preflightは同一プロセスでregister()を直接呼ぶため成功し、別RayプロセスにはFactoryの登録状態が引き継がれない。
Generatorの学習データ検査もこのregister()に含まれるため、学習側で確実に実行する必要がある。

revision 3では、原本ハッシュ照合後のEnvironment一時コピーへ追加初期化処理の呼出を加えた。
環境生成・policy用dummy環境生成より前に、Learnerと各Workerが自プロセスでH4を登録する。
preflightの直接register()は外し、同じ環境初期化経路を検査する。
設定に追加初期化処理がなければ従来通り。登録例外は握り潰さず停止する。
seedの互換修正は維持。原本配布ソース・H4本体・モデル・重み・報酬・提出ZIPは変更していない。

今回のOutputにRay actorのstderr詳細はなく、C++が返したstd::exceptionの内訳は断定できない。
登録漏れはコードで確認できる不具合として修正したが、これだけで実学習まで完走するかは次回確認する。
次回はprocess_initialization/<pid>.jsonへ登録と学習データ検査の導入記録を保存。
Ray終了後にも残る専用クラスタのworker stdout/stderrとrayletログをray_logs/へ回収する。
ログ回収の失敗は元の学習エラーを隠さず表示する。

## 検証・次回手順

`PYTHONPATH=/tmp/defence-ai-h4-verify-deps .venv/bin/python experiments/2026-09-28_h4-gpu-smoke/verify_local.py` 成功。

- 回収した実Environment.__init__を6つの独立Pythonプロセスで検査。
  旧preflightの手動登録成功/旧actorの登録漏れ、修正後Learner/Workerの登録順序、登録指定なし、登録例外の伝播を確認。
  Factory利用部分はスタブであり、実C++動作を保証する検査ではない。
- 実launch_training.mainをRayスタブで実行し、学習初期化例外の伝播・shutdown・終了時actorログ保存を確認。
- seed18条件、元H4の120行動、実Generatorスタブ4試合、30カード、厳密ロード/学習除外/Notebook4セルfixture/失敗保存等も通過。
- 実torch/Ray/ASRCはローカル未起動。H4の学習プロセス登録とGPU更新の実動作は未確認。

既存defence-ai6へ[revision 3 Notebook](../../kaggle_nb/notebooks/gpu_h4_smoke.ipynb)を再インポート、または[貼付4セル](../../kaggle_nb/notebooks/gpu_h4_smoke_cells.md)で全置換。
同じInput3点（simulator Dataset、defence-ai保存版30 Output、defence-ai2保存版4 Output）、GPU T4・Internet Onで新しいSave & Run All。
目安60〜90分、上限3時間。接続2試合を再確認してから2 epoch学習へ進む。過去の環境準備Notebook再実行不要。
