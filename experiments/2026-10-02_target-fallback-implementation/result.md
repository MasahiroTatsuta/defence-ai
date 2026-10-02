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
