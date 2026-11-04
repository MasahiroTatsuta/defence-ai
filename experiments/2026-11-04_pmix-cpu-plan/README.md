# Pmix 本学習から最終ZIPまで

ユーザーの「このまま、最終的なzip出力までお願いします」に基づく新しい下流工程。既存のO1_raw CPU実行器からコードを複製して適応し、旧実験のカード・結果・原本は書き換えていない。コピー元SHAは `source_lineage.json`。コード・カード・seed監査はCPU実測前に `preparation_manifest.json` へ固定した。

本学習502/Ctrain・503/Pmixの全回収、main独立検査、GPU精算が完了するまでCPU候補の公開や対戦を開始しない。完了後、2つの保存版のnative票・選択重みを再照合し、固定R0 ZIPからmodel.pthとcheckpoint.jsonだけを変えたR0/Ctrain/Pmixの3候補をprivate CPU/offline Inputへ生成する。競技投稿は行わない。

| 段階 | 固定件数 | 条件 |
|---|---:|---|
| 資源検査 | 30 | 5相手×赤青×3方式、cold load込み3秒・7.5 GiB・CPU4/offline |
| 探索 | 240 | B26/A25各20 seed×赤青×3方式 |
| 独立追試 | 540 | 探索通過時だけ、両相手各45個の別seed×赤青×3方式 |
| 実ZIP | 7 | 全4統計ゲート通過時だけ、実ZIPを使った公式制限での最終検査 |

各相手でPmix−R0とPmix−Ctrainの両方が正、2 SE以上、片側p≤0.025を要求する。各相手・色・対照で−2 SE以下の悪化があれば停止する。探索と追試を合算しない。失敗・欠損・非有限・条件不一致を成功へ加算しない。A25はC0由来であり、未知集団全般を代表すると主張しない。資源検査の得点で相手・seed・採否境界を変更しない。

CPUの新規同時数は最大3。旧CPU494/495の未解決分に2枠を保守予約し、サービス全体5枠を維持する。同じ色・seed・相手の完全3方式ブロックを最初に全回収・独立検査してから残りを開始する。事前固定したカード・重み・実装・配布/Input版と、全将来容量を毎POST前に確認する。

CPU資源12h、探索30h、追試60h、実ZIP8h、候補公開12hを上限とし、CPU全体150h・Pmix最初のPOST（2026-11-02 08:36 UTC頃）から168hの全工程期限でも制限する。待機・再POST・回収で時計を戻さない。保持16 GiB、GPU累計22h、既存保守予約17,033,478,972 bytesを継承し、旧原本を削除しない。資源30件を回収後に時間・容量を最大値×1.5で再予測し、収まらなければPmixを採用しない。

全条件通過時はPmix、それ以外の既定ゲート不合格時はR0を選び、同一SHAのZIPをsubmissions/Desktopへ保存する。R0の場合は既存同一bytesのCPU/offline実ZIP7戦原票を再監査して継承し、新しい7戦を行ったとは記録しない。Pmixの場合は新しい実ZIP7戦を必須とする。選択後は全新CPU原票・統計・ZIPの独立最終監査を実施する。

通常監視は30秒スクリプト、300秒無応答検出と同条件再POST、全旧版の終端・全API回収を継続する。正常待機のためにモデルを定期起床しない。新しい未解決エラーまたは全工程完了だけを `wait_for_attention.py` が通知する。コード修正や判断が必要なエラーはモデルが対応し、エラー試合を成功に変換しない。

再開先は `supervisor_state.json` / `supervisor.log`。最終成果は `zip_readiness.json` / `final_independent_verification.json`。準備検査は `preparation_checks.json`（合成データ、local ML/POSTなし）。実CPU結果は各 `2026-11-04_pmix-cpu-{resource,exploration,confirmation}/` と、通過時の `2026-11-04_pmix-final-zip/` に保持する。
