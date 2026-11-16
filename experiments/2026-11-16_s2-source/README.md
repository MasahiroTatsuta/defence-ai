# S2 判断部分の実装・ローカル検査（2026-11-16、Claude Code / Fable 5.2）

[設計・判定式](../2026-11-16_s2-design/design.md)の2章を実装した。新対戦・POST・GPU・競技投稿0。**native・live・性能は未確認で、候補ZIPはready扱いしない。** 提出の選択は変えない。

## 作ったもの

| ファイル | 内容 |
|---|---|
| `helpers/s1_reference.py` | S1のものと同一bytes（SHA 18e59b80…）。突破役の選定・相手護衛の判定と予測・会合点 |
| `helpers/s2_reference.py` | 新規・stdlibのみ。高度保持のpitch番号（目標高度は9,000mか12,000mだけ受け付ける）、護衛航跡の番号（並び順に依らない）、20秒間隔、射撃表の番号、RNorm条件 |
| `helpers/s1_adapter.py` | S1 adapterを拡張。観測取得・turn変換はS1と同じ。S1が介入した時刻だけ、行動の写しのpitchと（条件成立時の）射撃3項目を変える。失敗したS2部分はNNの値へ戻す |
| `helpers/s1_arm.py` | 腕の定数（`STRIKERS`・`ALTITUDE_HOLD`・`HOLD_ALTITUDE_M`・`FORCE_ESCORT_SHOT`）。`package.py` が候補ごとに書き出す |
| `package.py` | 実R0 ZIP（SHA 62b9283d…ee13）へS1と同じ2hookと上のモジュールを追加。agent本体と `s1_reference.py` がS1aと同一bytesであることを確認してから書き出す |
| `S2a_candidate.zip` 〜 `S2d_candidate.zip` | Git対象外。SHAは `candidate_manifest.json`。S1aと違うのは `s1_adapter.py`・`s1_arm.py`・`s2_reference.py` の3つだけ |

| 腕 | 保つ高度 | 護衛への射撃 | 候補ZIPのSHA |
|---|---|---|---|
| S2a | 12,000m | なし | 7436656a9927a70c0c55e4d3639932a8d93b765d15b32bd61e2be953ba32f072 |
| S2b | 12,000m | あり | 8433ac64fb5bc34ce3682337b9d8e33f8a0baeeaffc9fa83dc94115e76713764 |
| S2c | 9,000m | あり | 60fc7ffb846aebbc6e1e46fefe5f71e6ba3bd818e86b1224b561f889703d3c6b |
| S2d | 変えない（NNのまま） | あり | d404dcd67cd4e4b2df00e8ca3ba9ead1225034f620f562d9a118df63475f241e |

2026-11-17（POST前）：護衛航跡の番号が target 行動の範囲（`maxEnemyNum`=5、番号0〜4）を超える時刻は差し替えない、という番人を adapter と `verify_reference.py` に追加して候補を作り直した（相手は最大5機なので通常は起きない。超えると既存コードの `last_action_obs` が範囲外になるため）。上の SHA は作り直した後の値。

nativeで直す必要が出たら、どのPOSTよりも前に候補ZIPを作り直してSHAを記録し直す（POST後は変えない）。作り直すときは既存の候補ZIPと `candidate_manifest.json` を消してから `.venv/bin/python -B package.py`。

## ローカル検査（`test_agent.py` → `local_checks.json`、`.venv/bin/python -B test_agent.py`、約1分）

- 実R0のdeploy関数全体を境界stubで実行し、「元のS1 adapter（S1 sourceの実bytes）の行動に、検査内で独立に書いたS2の規則を重ねた行動」を元のdeployへ渡した結果と、パッチ版の結果を16,440条件で照合。腕5種（旗なし・S2a・S2b・S2c・S2d）×高度7種×機体3×有効/無効×MWS有無×turn×pitch×航跡4種×RNorm3種×発射可否。
- 旗を両方falseにすると、元のS1 adapterと返す行動・判断が352条件で完全一致。
- 20秒の間隔（0秒で差し替え→3・18秒は差し替えなし→21秒で再び差し替え）、射程計算・発射可否の例外やNaNでは射撃3項目をNNへ戻して間隔の記録も戻すこと、pitch表に値が無ければpitchだけNNのままにすること、突破役の交代、自機MWS・支援機・無効時は元の行動オブジェクトをそのまま返すこと、resetを確認。
- 参照の単体検査63項目（高度の境界値を両方の目標高度で、表の番号、設計に無い目標高度は拒否、並び順を入れ替えても同じ航跡を選ぶこと等）。
- importは `math` と `sys` だけ。`track.truth` を参照していない。
- ローカルの合格はnative互換性の保証ではない。

## Host検査の規則（`verify_reference.py`、`.venv/bin/python -B test_verify_reference.py`）

Kaggleで記録した1試合ぶんの行から、差し替えが設計どおりにだけ起きたかを再計算で確かめる純粋関数 `check_match(rows, arm)`。Kaggle用の `verify.py` へ組み込んで使う（turnの検査は既存のS1検査のまま）。

- 非介入時刻はNN行動と完全一致。介入時刻のpitchは高度保持の参照と一致（表に値が無い時刻はNNのまま）。射撃なしの腕は射撃3項目がNNと一致。
- 射撃ありの腕は、(a) 護衛航跡の番号を参照で再計算して一致、(d) 20秒の間隔を検査側の状態で再計算して一致、(b)(c) は記録された発射可否とRNormを使い、「(a)〜(d)がすべて成立」と「差し替えた」がちょうど一致すること、差し替えた値が（護衛の番号・最小間隔・最大閾値）であること。
- 検査の検査：stubでadapterを時系列に動かした記録は基準S1aと4腕すべて通り、記録を1か所書き換えた11通りと腕の取り違え4通りはすべて違反として検出。
- 記録に足す項目は `pitch_table`（既存の `turn_table` と同じ形）だけ。`s2_altitude`・`s2_shot` はadapterが `decision` に入れている。

## 既存記録の開ループ再生（`replay_legal.py` → `legal_replay.json`、約2分半）

S1a追試180戦の自軍側の合法入力へ当てた。元の軌跡はS2に従っていないので性能の証拠にはしない。

- 突破役の介入時刻 33,069。S1の判断を再生した結果は記録と全時刻一致（不一致0）。pitch番号が決まらなかった時刻0。
- 介入時刻の高度は中央値2,378m（10〜90%点 2,017〜7,754m）。「+10°で上昇」の指令になる時刻は目標9,000mで89%、12,000mで97%（今の突破役は低く飛んでいるため）。
- 護衛航跡が見えている時刻 15,491。(a)と(d)だけで数えた差し替え候補は2,856回（全180戦で1回以上）。(b)発射可否と(c)RNormはnativeの関数が要るので、これは上限。

## nativeで確かめること（未実施）

- 実MotionStateの高度（自チーム系の位置のz）と `pitchTable` の実値で番号が決まること。
- `parent.isLaunchableAt` と agentモジュールの `calcRNorm` をadapterから呼べること（計測用にagentクラスを継承する場合も、継承元のモジュールから見つかる）。
- 高度保持で実際に目標高度付近を飛ぶこと、既存の高度制限（2,000〜15,000m）と干渉しないこと、12,000mへの上昇中に失速回復（150m/s未満）へ入らないこと。
- 差し替えた時刻に、既存コードの発射ゲートを通って実際に発射されること。
- 3秒/7.5GiB。
