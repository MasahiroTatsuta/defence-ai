# S2 実行手順書（引継ぎ用、2026-11-16）

[設計・判定式](design.md)は固定済み。この手順書は、設計どおりに実行するための順番と、分かれ道での決め方をまとめたもの。判定式・閾値・戦数・腕は変えない。迷ったら設計の文面を優先し、設計に無い判断が要る場合は止めてユーザーに確認する。

競技への投稿・チェック操作はユーザーが行う。Kaggleの実行は起動から全回収・検査まで一組で行い、待機はscriptに任せる（AGENTS.mdの監視規則）。

腕：S2a＝高度12,000m保持、S2b＝12,000m保持＋護衛への射撃、S2c＝9,000m保持＋護衛への射撃、S2d＝高度はNNのまま＋護衛への射撃。基準はS1a。

## 0. 始める前

1. `git status --short` と `python3 tools/handoff_status.py --verify-local`。
2. `cd experiments/2026-11-16_s2-source && ../../.venv/bin/python -B test_agent.py`、`cd ../2026-11-16_s2-design && python3 -B test_judge.py` が通ること。
3. 公開パッチが届いていたら先に回収する（S1a対R0の同時比較）。S2の工程とは独立。

## 1. Sourceとnative18（期限 11/18）

派生元：`experiments/2026-11-14_s1-native/`（native12）と `experiments/2026-11-15_s1-confirmation/`（controller・検査・回収）。

1. 新しい実行dirを作る（例 `experiments/2026-11-17_s2-native/`）。S1のSource作成手順で `s2_source.zip` を作る。中身はS2a・S2b・S2c・S2dのagent一式（`../2026-11-16_s2-source/` の候補と同じbytes）と、基準のS1a（`s1_source.zip` SHA 74d36505… のS1aをそのまま）。
2. 相手にS1aを使えるようにする。提出用ZIP `submissions/learnerr0_s1a_v120_20261115_experimental.zip`（SHA b54bfbec6a562176768a6f1d6ef79d99e62396101415c2fd66a68fb077b72943）を展開した16ファイルを相手モジュールとして置き、job内でSHAを確認する。S1a実ZIP7の「自己対戦」の置き方を流用する。
3. 計測の記録（`s1_legal.jsonl.xz`）へ、`decision['s2_altitude']` と `decision['s2_shot']`（adapterが既に作る）、`pitchTable` を足す。
4. Host検査（`verify.py`）を直す：S2の規則は `../2026-11-16_s2-source/verify_reference.py` の `check_match(rows, arm)` をそのまま呼ぶ（高度の腕は介入時刻のpitchが参照と一致、S2dはpitchがNNと一致、S2aの射撃3項目はNNと一致、S2b・S2c・S2dの差し替えは (a)〜(d) がすべて成立した時刻だけ、非介入時刻はNN行動と厳密一致）。turnの検査は既存のS1検査のまま。基準のS1aは `check_match(rows, 'S1a')`。
5. seedを監査して予約する（設計4章の案：native 28090001、探索 28091001〜020 と 28092001〜020、追試 28093001〜045 と 28094001〜045、実ZIP7 28096001〜007）。S1a実ZIP7の `seed_audit.py` を流用。
6. native18を実行：{S2a, S2b, S2c, S2d}×{B26, S1a}×{赤, 青} の16戦と、基準の S1a×B26×{赤, 青} の2戦（全部同じseed）。先頭1戦の全回収・検査のあと残り。
7. 合格条件は設計3-2の1〜3。4番（前提の確認）は、(i) 射程（高度7,000m以上からの対護衛発射が5回以上・中央値50km以上）か (ii) 速度（同じ機体で、高度を保った巡航が低高度のS1aの1.10倍以上。両色）のどちらかを満たせば4腕で探索へ。**どちらも満たさなければ高度の腕を外し、S2dだけの探索（240戦、設計3-3の末尾）へ切り替えてユーザーへ報告する。** 巡航速度・高度・最初の対護衛発射の距離は必ず結果に書く。
8. nativeで実装を直した場合：ローカル検査をやり直し、候補ZIPを作り直してSHAを記録し、native18を新しいseedでやり直す（直す前の原票は残す）。規則そのもの（高度12,000m／9,000m・区切り・20秒・RNorm0.5）と腕の構成は変えない。

### 配線メモ（S1のコードのどこを変えるか。2026-11-16に既存コードを読んで確認）

派生元のファイルは `experiments/2026-11-15_s1-confirmation/` と `experiments/2026-11-15_s1a-zip7/`。行番号は目安。

| 変える場所 | 今の形 | S2での形 |
|---|---|---|
| Sourceのzip（`s1_source.zip`） | `agent/` に agent本体・`s1_adapter.py`・`s1_reference.py`、`arms/<腕>/s1_arm.py` | agent本体と `s1_reference.py` は同じbytes。腕ごとに違うファイルを `arms/<腕>/` へ置く：S1aは元の `s1_adapter.py` と `s1_arm.py`（S1のSourceのまま）、S2a〜S2dは新しい `s1_adapter.py`・`s1_arm.py`・`s2_reference.py` |
| Notebookの `project(arm)`（`build.py` 72行付近） | `('R0','S1a','S1b')` を受け、R0の13ファイル＋agent 2ファイル＋腕の `s1_arm.py` を置いてSHAを照合 | `('S1a','S2a','S2b','S2c','S2d')` を受ける。置く前に `SubmissionAgent` を空にする（S1aに `s2_reference.py` が残らないように）。照合するSHAは、S1aが `2026-11-14_s1-source/candidate_manifest.json`、S2の腕が `2026-11-16_s2-source/candidate_manifest.json` の `members_sha256` |
| 相手の用意 `select_opponent(card)`（`s1a-zip7/build.py` 106行付近） | `'self'` なら `SubmissionAgent` を `OpponentAgent` へ複製、それ以外は `projection.opponent(...)` | `'S1a'` を足す。job開始時にS1aの16ファイルから提出用ZIPを作ってSHA（b54bfbec…2943）を照合し、展開した一式を別の場所へ置いておく（実ZIP7の `make_actual` と同じ手順）。`'S1a'` のcardでは、それを `OpponentAgent` へ複製して `'OpponentAgent'` を返す |
| 計測の記録（`helpers/s1_probe.py` 65行付近） | `turn_table` などを行へ足している | `pitch_table=[float(x) for x in agent.pitchTable]` を足す。`decision` はそのまま複製されるので `s2_altitude`・`s2_shot` は自動で入る。manifestの `modules` に腕の定数（`ALTITUDE_HOLD`・`HOLD_ALTITUDE_M`・`FORCE_ESCORT_SHOT`）も記録する |
| Kaggle内の検査（`helpers/s1_check.py` 40行付近） | 「turn以外はNNと同じ」を全行で要求 | turnの再計算はそのまま。「turn以外」の検査を `verify_reference.check_match(その試合の行, 腕)` に置き換える（`verify_reference.py`・`s2_reference.py` をhelpersへ同梱。`s1_reference.py` は既にある）。要約に `pitch_changed`・`shot_forced`・`forced_max_rnorm` を出す |
| Hostの検査（`verify.py` 30行・70行付近） | 腕は `strikers` で照合。同条件の組は `['R0','S1a']` の2戦 | 腕の定数を照合。Gブロックは同seed・同相手・同色の `['S1a','S2a','S2b','S2c','S2d']` の5戦組、Hブロックは同seed・同色の `['S2a','S2b','S2c','S2d']` の4戦組（相手はS1a）。追試ではそれぞれ `['S1a',X]` と `[X]` |
| 計画（`plan.json` / `make_plan.py`） | 1jobに1seed | 1jobに2seed（s_j と u_j）。cardに `block`（G/H）を持たせ、`judge.py` の記録形式へそのまま渡せるようにする |

注意：probeのmanifestにある `extra_shot_gate_evaluations=0` は「計測が余分に射程判定を呼んでいない」という意味。S2b・S2c・S2dではadapter自身（Agentの判断の一部）が `isLaunchableAt` と `calcRNorm` を呼ぶので、これは計測の余分な呼び出しには数えない。その区別をmanifestの説明に書く。

## 2. 探索720（判定の期限 11/20）

1. `plan.json`：20job×36戦。job j は G 20戦（s_j × B26/A25 × 赤青 × S1a/S2a/S2b/S2c/S2d）と H 16戦（{s_j, u_j} × S2a/S2b/S2c/S2d × 赤青、相手S1a）。1jobは約2時間20分。先頭job→全回収・検査→残り19jobを最大5並列。再試行は2jobまで。
2. `analyze.py` は、受理済みの720戦を `judge.py` の記録形式（block・job・seed・opponent・color・variant・score）へ並べて `judge_exploration` を呼ぶだけにする（S2dだけの探索なら `arms=('S2d',)` を渡す）。判定の計算を書き直さない。
3. 結果の分かれ道：
   - `A:<腕>` / `B:<腕>` → その腕と経路を記録して3へ。
   - `stop_S2` → S2は打ち切り。候補はS1a／R0のまま。補助集計（設計3-6）を結果に残し、6へ。
4. 補助集計を必ず残す：勝ちの終局時刻、最初の対護衛発射の時刻・距離・高度、突破役の巡航速度と喪失率、Hの色別、腕どうしの差（S2b−S2a、S2b−S2c、S2b−S2d、S2d−S1a）。

## 3. 独立追試540（判定の期限 11/22）

1. 選ばれた1腕だけ。45job×12戦（G 8戦＋H 4戦）。探索の標本は合算しない。再試行は4jobまで。
2. `judge_confirmation(records, arm, path)` に、探索で選ばれた腕と経路をそのまま渡す。
3. `to_actual_ZIP7:…` → 4へ。`stop_S2` → 打ち切り、6へ。

## 4. 実ZIP7（期限 11/23）

S1aのとき（`experiments/2026-11-15_s1a-zip7/`）と同じ作り方・同じ7条件。合格したら `submissions/` とDesktopへ複製し、`submissions/log.md` に記録。ファイル名の案：`learnerr0_s2a_v120_<日付>_experimental.zip`（腕に合わせて `s2b`・`s2c`・`s2d`）。

## 5. 公開枠の同時比較（ユーザー操作）

- S2のZIPと、比較用にS1aのZIPの新しい投稿を同じ日に出してもらう。各30戦以上たまったら公開パッチを回収して、同じ期間の勝率と点を比べる。
- 最終チェック2枠の目安：公開でS2がS1aを下回らなければ「S2＋S1a」。下回れば「S1a＋（S1a対R0の公開比較で良かった方の残り）」。決めるのはユーザー。

## 6. S2が打ち切りになった場合

- 最終チェック2枠はS1a対R0の公開比較で決める（今の推奨はS1a＋R0）。
- 新しい案を足す場合は、補助集計でどこが外れたかを見てから一因子だけ決める。例：到達は早まったが当たらない→差し替えの射程条件を見直す案。高度の腕だけ突破役が多く失われた→自機MWSのあと上り直さない案（「高度を変えずに射撃だけ」はS2dとして今回の探索に入っている）。候補の一覧は `docs/STRATEGY_BACKLOG.md`。**どれも新しい設計票と新しいseedが要る。同じseedで別案を試さない。閾値の事後掃引をしない。**
- 残りの時間は創意工夫レポート（`docs/report_outline.md`）に使う。凍結は12/15。

## 記録するもの（各段階）

実験dirの `result.md`、`docs/decision_log.md` の先頭へ1段落、`docs/HANDOFF.md` の先頭の現在地。コミットは段階ごと。秘匿値はログ・コミットに入れない。
