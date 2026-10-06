# EP1修正版：診断14/16を回収、性能比較は未開始

2026-10-06 18:30:52 JSTに完了分すべての回収・独立原票検査を完了。全765成果物＋API36原本（801ファイル、262,985,349 bytes）のSHA、保存版1・実4セル・固定image・CPU/Private/offline・指定Input版・環境/helper/Agent/L50/ZIPを照合した。

| Notebook | 結果 | 回収した診断 |
|---|---|---|
| defence-ai125 v1 | complete・原票合格 | 読取り2試合：Red/H4 |
| defence-ai126 v1 | complete・原票合格 | 読取り2試合：Blue/H4 |
| defence-ai127 v1 | complete・原票合格 | 読取り4試合：Red/Blue BenchMark |
| defence-ai128 v1 | complete・原票合格 | 動作2試合：Red/H4 |
| defence-ai129 v1 | error・出力0・ログ空 | 動作2試合は未検証、実対戦の開始/原因とも未確認 |
| defence-ai130 v1 | complete・原票合格 | 動作4試合：Red/Blue BenchMark |

読取り8試合/4対は元4ストリーム、NN入力/実引数/hidden/logits/RNG、物理/行動/結果が完全一致。4対で片側4,558推論を全bytes照合し、固定通常Aアンカーと6確認点も合格した。NN側録とEP1読取りの中立性はこれら4条件で確認できた。

動作6試合/3対は介入前の同CPU原票一致、独立距離順位、元発射ゲート、target以外の値の保持を検査成功。初変更はRed/H4 339秒、Red/BenchMark 255秒、Blue/BenchMark 294秒。候補側で計7回の標的変更を確認した。介入後は別の軌跡となるため、将来のNN出力/勝敗を元Aと同一とは要求しない。診断seedは事前の挙動確認用で、性能の採否根拠へ合算しない。

全14試合の15,892 NN推論でforward前後RNG、sampling後/次Policy/deployのリンク、入力/hidden/logits/mask/bytes検査が合格。対戦エラー0、行動の保守的合計最大1.043970秒、最大RSS0.889599 GiB。提出環境全体の最終確認を完了したとは扱わない。

`129`（kernel137290862）は保存版1・保存コード/設定の照合に合格しているが、最新APIはerror、failureMessage空、出力一覧0、ログ[]。対戦原票がないため対戦エラー数は不明、環境起動/対戦/コードのどの段階で失敗したかも不明。Kaggleエラーの原因をCPU等に断定しない。

監視は2026-10-06 16:58:11 JSTにAssertionErrorで停止した。旧回収処理が非空出力を要求し、空の一覧でAPI原本保存と失敗報告の前に停止することを保存応答で再現。archive呼出しがcontrollerの検査用try節の外にあるため、別系統回収も途切れていた。今回は129のAPI6原本を失敗として保存し、別系統130を最後まで回収。controller_failureの原本は変更していない。

現在 `failed_stopped_new_starts`、完了job1/2/3/4/6、失敗job5、実行中0。監視73371/caffeinate73372は終了。未検証のBlue/H4動作2試合と性能160試合が残る。今回POST0・自動採用なし、`no_candidate_selected` / `not_evaluable`。旧124/129のerror・原票・lock、現行Agent/L50/ZIPを保持する。

次は [空出力回収の修正と不足2試合の再開条件](next_steps.md)。
