# 最新状況: TF1診断16試合の回収・検査完了（2026-10-02）

**TF1診断16試合の回収・検査完了（2026-10-02）**: defence-ai14保存版1、実4セル/CPU/Private/Internet Off/Input2点をAPI照合。408出力＋API原本4件を回収、全SHA・固定計画・全16試合/8対を再検査成功。エラー0、39分51.7秒。
自機観測ミサイルtarget照合成功、通常Aの選択4条件の機会は2/0/1/30（計33）。TF1は7/8試合で計15判断のtargetのみ変更、同じゲートを通るFire指令を確認。全8対の初変更前一致、C02変更0は全試合一致。最大行動合計0.328077秒/最大RSS0.892315 GiB。
新seed対H4で赤loss→win、青win→loss。診断は性能標本追加0、固定L50/提出ZIP/正式no_candidate_selected維持。次は設計済み未使用20 seed/160試合比較Notebookの準備（未作成・未開始）。今回16試合の再実行不要。
[回収・検査・対別診断](recovery_result.md)。以下は回収前を含む履歴。

**TF1の16試合CPU診断を開始済み（2026-10-02）**: 実装保存コミットcc0e075から続行。現在会話のFull access（danger-full-access/承認never）を環境指示で確認し、15分以内のAPI事前照会を更新した。
2026-10-02 15:35:40 JST、新規defence-ai14保存版1をPOST1回で開始。保存実4セルSHA・CPU/Private/Internet Off・Input defence-ai4保存版2/defence-ai11保存版1を読戻し照合済み。15:36:09 JST時点running、API failureMessageは空。完走数/実観測の照合結果は未回収。
通常A/TF1の計16試合、目安1〜2時間（未実測）/全体3時間上限。**追加Import・Save & Run All・POST再送は不要**。post_once.lockを保持し、既存保存版1を回収する。
診断は性能標本へ追加せず、固定L50/提出ZIP/正式no_candidate_selected維持。160試合は診断回収・全検査合格後に準備する。
[実行先](https://www.kaggle.com/code/masahirotatsuta/defence-ai14) / [開始記録](launch_result.md)。以下は開始前を含む履歴。

---

以下は実装・開始準備時の記録。

# TF1実装・16試合CPU診断の準備完了（2026-10-02）

変更前コミット **0583f52** を承認付きGit操作で作成し、前回の書込み制限による停止を解消した。大きな原票のgzipはコミット対象から除外し、既存ファイルはそのまま保持。元のロジック・解析・設計・記録を保存してから、実験専用のTF1アダプタと検査器を実装した。

## 変更した動作

距離条件で停止する正の選択標的に限り、元の射撃条件をすべて通る別の現在観測標的を選ぶ。自機の生存・発射済み弾が向かう標的を自機観測targetから除外し、raw RNorm/index順に選択する。距離計算を追加せず観測生成時のraw-double値を使う。元のdeploy本文を1回実行して履歴・前回行動を更新する。

NNの返した行動は環境のactions/trace.actionsに保持し、effective_deploy_actionを別欄へ記録。target以外の差分、元NN行動のマスク違反、キャッシュ/観測不一致、必要な生存ミサイルtarget情報の欠損は停止する。NN/LSTMの追加呼出や重み・報酬・依存・承認待ち設定の変更はない。アダプタはKaggle実験時だけ接続し、固定L50の提出ZIPは更新しない。

## 作成した成果物

- [診断Notebook](../../kaggle_nb/notebooks/cpu_target_fallback_diagnostic.ipynb) / [貼付4セル](../../kaggle_nb/notebooks/cpu_target_fallback_diagnostic_cells.md) / [実行条件](START_HERE.md)。
- fallback_core.py / fallback_runtime.py / fallback_validate.py：標的選択、観測キャッシュ、NN/effective行動・全標的ゲート・自機観測弾・3秒キューの記録。
- inspect_decisions.py / check_outputs.py / fallback_verify.py：NN出力とdeploy入力の分離、targetのみの変更、実Fire指令・残弾/実発射/護衛結果との照合。command時刻の射撃履歴をログから独立再構成し、全標的のelapsedと登録状態も検査する。
- build_notebook.py / run_diagnostic.py / export_fallback.py：自己完結4セル・16試合・CSV。
- [固定manifest](manifest.json) / [軽量検証](verification.json) / [API処理検証](api_verification.json)。
- api_preflight.py / api_launch.py：入力と新規名の読み取り確認、POST1回のガード、保存版/設定/4セル照合。api_launch.pyの引数なし実行は要求ファイルを準備するだけでPOSTしない。

## 検証結果

`.venv/bin/python verify_local.py`（この実験ディレクトリのファイルを指定して実行）成功。実deploy本文の18不変更分岐は元出力・range呼出数が一致。変更2分岐はtargetのみ・Fire・MWS制御・履歴更新・raw行動不変を確認。欠損/古い/非有限キャッシュ、live target欠損、getterの履歴/RNG変更を拒否。makeObsのキャッシュ更新・raw値tap、NN/reset/done各1回を確認。

4条件の保存A原票/anchorを再検査し、**仮の自機観測弾側録**で検査器をテストした。C02の変更なしTF1 fixtureの全試合/変更前照合が成功。checksumを更新した上でもミサイル/乱数/標的/ゲート/時刻の改ざんと、Policy時間+アダプタ時間3秒超過を拒否。4セル/代用16プロセスの順序・相手・3秒/7.5GiB・失敗保存・二重セル実行拒否を確認。標準ライブラリ回収検査のコード/重み/計画/全ファイルSHAと不完全結果の拒否も成功。

`verify_api.py`成功。自分の全Notebook一覧による新規名確認、Notebook source文字列化、1回のPOSTと保存セル/設定照合、再開始拒否を代用通信で確認。既存 `tests/test_rulebased_v1_policy.py` も全通過。ローカルではASRC/Ray/torchを起動せず、これらの検証を提出互換性や実機観測の保証と扱わない。

## Kaggle APIの現状

通常通信はDNSエラーだったが、承認付き通信で接続できた。状態照会URLの初回404は修正し、defence-ai4保存版2 / defence-ai11保存版1と両方のcompleteを確認済み。新規名の直接pullは403（kernels.get denied）。403だけで不存在とせず、認証付き自分の全Notebook一覧（13件＋空の次ページ）を照合し、既存defence-ai4/11/13を含みdefence-ai14がないことを確認した。

[開始前照合](api_launch/latest_preflight.json) はready_to_launch。Notebook/4セル/helperのSHA一致。要求はCPU・Private・Internet Off・Input同じ2点・10800秒上限。`api_launch/request.json` は準備済みだが **POST未送信、新規Notebook未作成、TF1実対戦0**。前回shadowの9試合は再実行しない。

ユーザーが「全承認モードに切り替えて」と指定した。現在の会話の権限を変更するツールはなく、公式の入力欄下の権限メニュー→Full accessを案内した。表示されなければSettings→General→Permissionsで有効化した後、メニューで選択する。ユーザーconfig.tomlの権限4項目は未指定・カスタムpermissionsなしを読取り確認。**設定ファイル変更0、現在の権限を切替済みとは扱わない**。モデルも変更していない。

公式資料：[Permissions](https://learn.chatgpt.com/docs/permission-modes)、[Sandbox](https://learn.chatgpt.com/docs/sandboxing)。Full accessはdanger-full-access/approval_policy=never。設定の有効化だけでは現在の会話を切り替えない。

## 次の実行と未確認事項

1. api_preflight.pyを通信可能な権限で再実行し、入力/新規名/SHAを再確認する（開始時に15分以内の照会が必要）。既存defence-ai14があれば上書きしない。
2. api_launch.py --launchを1回実行し、保存版1の実4セル/CPU/Private/Internet Off/Input2点/状態を読み戻す。post_once.lockまたはlaunch_report.jsonにPOST試行があれば、**再送せず先にリモートの状態を確認**する。
3. 先頭Aの1試合完走・原票照合を疎通として、通常/TF1のC01〜C04 8試合と新seed26100200の赤青・H4/BenchMark 8試合、計16試合。目安1〜2時間は未実測、全体3時間、1試合600秒。Policy初回ロード込み時間へ同stepアダプタ計算時間を足して3秒未満、RSS7.5GiBを維持する。
4. 成功/失敗とも回収しローカル固定manifestに照合する。実環境の自機観測missile.targetと真値の一致、初変更前の物理・NN・観測・乱数一致、変更後の定義ゲート/targetのみ/実Fireの一致が未確認。変更0なら全試合一致を要求する。
5. 診断合格後に未使用20 seed/160試合の探索Notebookを準備する。160試合の仕様はmanifestに保持したが、性能比較Notebookはまだ作成していない。診断の発射数や勝敗で採用しない。固定L50/提出ZIP・正式no_candidate_selectedを維持する。

plan_id: `a1faae023eb132ccdc4dcd5baeee419dbbd6f19fee3966886cafe122c61f9931`。性能改善未確認、実対戦追加0。最終提出ZIPの初期化対策/オフライン検査とGPU NaN解明も残る。

---

以下は今回実装に進む前の停止記録。制約とHEADの記述は各記録時点の情報である。

# TF1実装開始前の保存失敗（2026-10-02）

ユーザーの「続きお願いします」を受け、TF1（選択した標的の距離条件が不成立の場合、同じ射撃条件を満たす別の観測標的を選ぶ候補）の実装と比較Notebook作成に進む予定だった。変更前の状態を保存する段階でGit書き込みが拒否され、ロジック変更には着手していない。

## 確認結果

- HEADは `8a410ae`。既存の未コミット変更は保持。
- 既存の解析・設計・引き継ぎ資料を保存するための `git add -- ...` が終了コード128で失敗。
- 実際のエラー：`fatal: Unable to create '/Users/masahiro/dev/defence-ai/.git/index.lock': Operation not permitted`。
- 失敗後の `git diff --cached --stat` は空。コミットは作成できていない。
- 作業環境のGit管理領域は読み取り専用。承認による権限拡張も利用できない。
- [RULES.md](../../docs/RULES.md) 第1項：「変更に着手する前に、その時点の状態を必ずコミットしておく。」この条件を満たせないため、TF1のロジック変更を保留。
- TF1未実装、比較Notebook未作成、TF1軽量検査未実行、新規Kaggle対戦0。性能改善の結果はない。

## 再開する作業

Gitに書き込める作業環境で、既存のユーザー変更を確認し、秘匿情報・大きな原票や重みを含めず変更前コミットを作成する。確認済みの9試合を再実行する必要はない。

1. [候補設計](../2026-10-02_target-fallback-review/CANDIDATE_DESIGN.md) に沿って、標的フィールドのみを変更するTF1を実装する。距離・間隔・残弾制限・機体制御・承認待ち条件は固定し、既に自機弾が飛翔する標的を自機の観測で除外する。
2. 元のNN出力と実際にdeployへ渡す行動を別々に記録し、標的以外の差分がないこと、履歴・乱数・距離計算を不必要に変更しないことを軽量検査する。
3. コードと実行計画のハッシュを固定し、Kaggle CPUで1試合の疎通から16試合の実装診断へ進む。行動3秒・メモリ7.5GiBを緩めない。
4. 診断合格後、未使用20 seed・両陣営・2相手の計160試合を4回に分けて比較する。これは性能探索であり、単独の成功例や発射数増加では採用しない。

[比較計画](../2026-10-02_target-fallback-review/comparison_plan.json) は設計案で、実行できるNotebookではない。診断前に160試合を開始しない。

今回更新したのは失敗記録と引き継ぎ文書のみ。既存Agent・重み・提出ZIPへの変更はない。

## 続行依頼後の再確認（2026-10-02T13:25:56+09:00）

既存の文書・解析・設計を保存する `git add` を再試行したが、同じ `.git/index.lock: Operation not permitted`（終了コード128）。HEADは `8a410ae`、ステージ済み差分は引き続き空。書き込み制限は継続しており、事前コミットの条件を満たせないため、TF1/比較Notebook未実装・新規対戦0の状態を維持。Gitへ書き込める作業環境が再開に必要。

## 権限設定の確認と変更手順（2026-10-02T13:38:09+09:00）

`~/.codex/config.toml` を読み取り専用でTOML解析し、sandbox_mode / approval_policy / approvals_reviewer / default_permissions のroot設定はいずれも未指定、カスタムpermissions定義0と確認した。プロジェクト `.codex/config.toml` と `/etc/codex/config.toml` / `requirements.toml` は存在しない。これは確認した場所の結果であり、起動引数・アプリ設定・その他の管理ポリシーがない証明ではない。現在のセッションの有効設定はworkspace-write / 承認never / .git読み取り専用。設定の選択元は未特定。

インストール済みCLIはcodex-cli 0.159.3。`codex --help` で `-C` / `--sandbox workspace-write` / `--ask-for-approval on-request` の対応を確認。バージョン・ヘルプ確認のみで、別のエージェントや対戦は起動していない。設定ファイル変更もしていない。

公式の[Sandbox資料](https://learn.chatgpt.com/docs/sandboxing)に従い、デスクトップアプリ/IDEで入力欄下の権限メニューから **Ask for approval** を選び、変更後に続行を依頼する。Git操作の承認を求められた場合は、対象コマンドを確認して承認する。管理ポリシーが変更を禁止している場合は、この操作だけでは解消しない。

メニューを利用できない場合、Macの通常のターミナルで次の起動方法を使用できる（この制限付きセッションからは起動しない）。

```bash
codex -C /Users/masahiro/dev/defence-ai --sandbox workspace-write --ask-for-approval on-request
```

起動後の依頼文：

> docs/HANDOFF.md、docs/RULES.md、docs/decision_log.mdを読み、既存変更を保持して変更前コミットを作成後、TF1の実装・軽量検査・比較Notebook作成を続けてください。

[公式の保護対象パス説明](https://learn.chatgpt.com/docs/agent-approvals-security#protected-paths-in-writable-roots)ではworkspace-writeで.gitを読み取り専用にすることが明記されている。on-requestは読み取り専用そのものを消す設定ではなく、必要なGit操作を承認する手段を有効にする。現在のセッションは承認要求不可のままなので、今回もAgent変更・新規対戦は0。
