# 状況依存残差：可逆記録圧縮による固定比較の再接続

2026-11-11。ユーザーの「可能な限り改善・学習・最終ZIPまで」と同条件のエラー改善を継続する。
前研究`../2026-11-11_context-residual/`は83完走/11,519更新のGPU学習とR0実ZIP7戦まで完了したが、
資源20戦のB26/Blue/SwitchResidualで記録3,462,527bytesの1.5倍がcase上限4MiBを超え、性能比較は未実行だった。
この段階の「R0選択」は候補の性能不合格ではなく、性能未測定による維持である。

Agent/重み/相手/行動・観測/seed/採否基準は変更しない。元の全原本・予算票・ZIPはそのまま残す。
変更はpacked観測の保存を完全可逆のJSON/XZ形式にすることだけ。stdlibのlzmaを使い、間引き・丸め・再学習はない。
全20旧原票をcanonical JSONの全行で比較し、型・dtype・buffer・順序・action/hidden/NN/RNGを保ったことを確認する。
ローカルではML/nativeを実行しない。新しい記録処理の時間・メモリ・通常/計測replayはKaggle資源20戦で再確認する。

- GPU追加0、学習追加0。候補は580 v1から固定済みの同一ZIP。
- 同一20資源カードの技術再試行は既存additional_retryへ全36MiBを同時予約。旧失敗実額を加えて102MiB内。
- 旧R0実ZIP7戦の原票実額は精算済みtraining/export余白へ保守計上し、既存ZIP7予約30MiBを新たな選択ZIP検査に使う。
- 探索160/独立追試360の未使用予算・カード・新seed・両相手正2SE/片側p≤.025/色別悪化禁止を維持。
- 全原票回収、先頭完全ブロックgate、新CPU3＋旧不明2、case4MiB、公式3秒/7.5GiB/CPU4/offline、1.5倍再予測を維持。
- 元のGPU22h/保持16GiB/絶対期限2026-11-14 02:57:41 UTCを変更しない。
- 旧・新資源の得点は性能標本に合算しない。性能に応じたcandidate調整はしない。

正本: `origin.json`、`supplemental_budget.json`、`lossless_resource_reencoding.json`、`comparison_plan.json`。
`comparison_control.py`が資源再試行→予測→探索→通過時追試→実ZIP7→成果ZIP/GitHubを処理する。
監視は新規エラーと全工程完了だけを通知。正常進捗のモデル呼出し・定期報告はしない。
