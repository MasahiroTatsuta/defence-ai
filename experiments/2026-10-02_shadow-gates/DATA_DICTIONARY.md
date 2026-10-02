# 追加ログの読み方と判定基準

各試合は `matches/C01_baseline_r1` 等へ保存する。既存のtrace/decisions/metrics/勝敗/設定ログも保持する。追加ファイルはshadowの4試合だけ。

## CSV（ChatGPTへ渡す場合の主資料）

| ファイル | 1行の単位 | 内容 |
|---|---|---|
| shadow_targets.csv | 自機×判断×現在観測標的 | 標的ごとの全ゲート、RNorm、しきい値・間隔、元の選択との関係 |
| shadow_decisions.csv | 自機×判断 | 元の停止理由、別標的の候補の有無、計測時間、履歴/RNG不変の検査 |
| weapon_pipeline.csv | 自機×3秒サンプル | 残弾・消費番号、承認待ちキュー、機体の現追跡ID、Agent/制御側のweapon指令 |

全CSVにcase/candidate/seed/colorを付ける。candidateは全てL50。通常と計測は候補の違いではない。数値は丸めずCSVに出力する。元データは `shadow_gates.jsonl.gz` と `weapon_pipeline.jsonl.gz`。

## 全標的ゲート

| 列 | 意味 |
|---|---|
| time_s | Agentの判断時刻。実発射時刻とは異なる |
| asset | 記録対象の自機 |
| index / action_target | 元の観測リストの0始まり位置 / 行動の1始まりtarget値。固定機体番号ではない |
| target_truth | 観測Trackの既存UUIDをログ用の機体名へ正規化した照合ID。真値から未観測標的を追加していない |
| selected | L50がこの標的を選択していたか |
| track_available | この判断の現在観測リストにあるか |
| mask_ok | 元のtarget action_maskで有効か。射撃可能性全体を保証しない |
| launchable | 現在の自機のisLaunchableAtの追加読取り結果。承認待ち等も含むが、承認後の追跡継続は保証しない |
| simultaneous_ok | 元と同じ同時弾数条件 |
| range_ok | 観測生成時のraw RNorm≤元の選択しきい値 |
| interval_ok | その標的の射撃履歴と元の選択間隔の条件 |
| all_pass | 上記6条件のAND。通過しても実発射/命中/得点増を保証しない |
| history_registered | 既存のlastShotTimesにその標的が登録済みか |
| history_default | 未登録はmanager_epochを参照。ここで登録はしない |
| elapsed_since_shot | 登録済み時刻、未登録ならepochからの経過。未登録時に「前回の実発射から」と解釈しない |
| r_norm / shot_threshold / shot_interval | 距離指標 / 元の選択しきい値 / 間隔秒 |
| range_source | 元のmakeObsのcalcRNorm戻り値。float32観測からの逆算ではない |
| h1_alternative | 下記H1の元条件を満たし、元とは別のこの標的が全条件を通ったか |
| normal_stop_reason | 元の短絡判定が最初に止まった理由。未評価の条件まで阻害としない |

H1の元条件は、正のtargetが現在観測内にあり、launchableとsimultaneousを通り、rangeで停止したこと。target=0、観測なし、launchable/同時弾数の阻害は対象外。元の標的のintervalが未評価でも「通った」とは扱わず、代替の標的では間隔を含む全条件を確認する。

`h1_has_alternative` は1判断に1つでも上記候補が存在したか。判断数は追加発射数ではない。候補を実際に選べば後続状態や残弾も変わるため、このログの全件数を追加発射数へ変換しない。

ゲートはtrue/false/unknownを区別する設計。現在のこの計測で必要な観測キャッシュが欠けた場合は停止する。既存normal_gatesの未評価は欠損のまま残す。CSVの空欄やJSONのnullをfalse・0へ埋めない。

## 承認待ちログ

`queue_available=False` ならキューは不明であり、空ではない。`queue_json=[]` はその3秒サンプル時点で待ちキューが空。サンプル間の受付・承認がなかった証明ではない。

キューの `recognized_time_s` は公開される登録Timeと現在Timeとの差から換算した登録時刻、`age_s` はその経過秒。公式の内部指令IDではない。`tracked_at_sample` は記録時のFighter.trackに当該IDがあるかで、承認した瞬間の追跡状態ではない。`from_agent_weapon_json` と `controller_weapon_json` の空欄は未取得/存在しない欄として扱う。

実発射は引き続きミサイルのhasLaunchedとlaunched_time、残弾減少で照合する。3秒のキューサンプルだけで「この指令が取消された」「この警報で回避した」「この弾が撃破した」と断定しない。

## 出力と次へ進む条件

`measurement_analysis.json` は計9試合の完走と4shadow条件を確認して、次のどれかを記録する。

| next_step | 判断 |
|---|---|
| incomplete_no_conclusion | 未完了。計測不一致・エラー等を調べ、未測定を0件にしない |
| review_opportunities_before_candidate | 選択4条件で別標的への機会あり。機体別・連続区間別に確認して、候補設計を検討する |
| no_evidence_in_selected_cases_prioritize_observation_audit | 選択4条件では機会なし。H1の優先度を下げ、観測/共有経路/LSTM監査を優先する |

全て `auto_adopt=False`、`general_h1_rejected=False`、`performance_samples_added=0`。4条件は結果で選んだ診断例、C03/C04は同seed。SEや勝率の優位をこの標本から判定しない。

機会ありのケースでも、新規対戦候補へ自動変更しない。弾配分・敵Eへの実発射・自軍E生存などを診断した後、固定候補の新seed比較と独立追試の計画を別に作る。BenchMark許容差.02や197seedの概算を、この計測の採用基準へ追加しない。

回収後は検証済みhelpersをPythonの検索パスへ指定して `shadow_verify.py <回収runディレクトリ> <準備時のmanifest.json>` を実行できる。Simulator/Ray/torchは読み込まない。準備時のローカル計画と回収計画、helper/Agent/評価コード・全試合ファイルのSHA、既存ログ、全標的ログ、通常/計測の一致を照合してから解釈する。
