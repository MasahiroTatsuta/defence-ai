# PD探索：先頭jobの関門で不合格（候補の実装の欠陥）・探索は終了

2026-12-06 08:42 JST。新しいPOSTは0（先頭job defence-ai-pdx1 の1件だけ）。得点は読んでいない・集計しない。

## 判定

- **先頭job（exploration_0、44戦）は Host の独立検査で不合格**。設計4章の「どの規則も評価の例外0」を満たさない。
- 設計4章のとおり（「満たさなければ止めて原因を調べ、条件は緩めません」）、PD探索はここで終える。判定（superior／noninferior／stop_PDL）は出さない。
- 同じ凍結bytesで再試行しても同じ所で止まるので、再試行の枠は使わない。controller も再開しない。
- 記録：[first_job_gate.json](first_job_gate.json)（PDLの24試合の行の数・理由の内訳。得点は含まない）。

## 何が起きたか

- 44戦はKaggleで完走し、全原票を回収した。L2の20試合は規則の全行再計算に合格した。
- PDLの24試合はすべて不合格だった。PDの記録16,684行のうち **6,135行（36.8%）が `invalid: 'hasLaunched'`**（評価の例外）で、ほかの理由の invalid は0。
- invalid の行では、PD は働かず土台（L2）の turn のままだった（検査器もそれを確かめている）。それ以外の行（10,549行）は、純粋な参照の再計算・NN の入力 friend_missile との照合・「発射済み＝搭載−残弾」の照合に、すべて合格した。
- GブロックのPDLの20試合で PD が当たった行は計137行（平均6.85、関門の基準5.0）。欠陥があっても基準の数は越えたが、例外0の条件で不合格になった。

## 原因

- adapter の `_own_missiles`（`experiments/2026-12-06_pd-source/helpers/s1_adapter.py`）は、自機の `/weapon/missiles` の**どの弾でも先に `hasLaunched` を読む**。
- 飛び終わった（命中・外れ）弾は kill される。`Asset::kill`（`simulator/src/Asset.cpp` 225行）は observables を `fullName`・`isAlive=false` だけに置き換え、`Missile::kill`（`simulator/src/Missile.cpp` 351行）は `spec` を戻す。そのため `hasLaunched` が無く、読むと KeyError になる。
- 機体の最初の弾が飛び終わった後は、その機体の行がすべて invalid になる。PD は、各支援機の最初の弾が飛んでいる間しか働いていなかった。
- R0 の Agent は先に `isAlive` を読み、生きていない弾には触れない。そのため NN の入力 friend_missile は影響を受けない（照合した10,549行で一致）。

## 手元検査で見逃した理由

- stub の飛び終わった弾（`test_agent.py` の MSETS `dead_recent`）は、`hasLaunched`・`launchedT`・`target` を持ったままだった。kill された弾の native の形を写していなかった。
- Host検査器の検査（`test_verify.py`）は、実記録の NN の入力から PD の記録を作って当てはめたもので、adapter が native の observables を読む経路は通らない。
- 設計4章は「PD は adapter が自機の弾の observables を読む初めての規則」として、先頭jobを native の代わりの関門にしていた。その関門がこの欠陥を捕まえた。

## 影響の範囲

- **RCL（RC探索）**：adapter に同じ関数があるが、PD の旗（`POST_LAUNCH_DRAG`）が off なので呼ばれない（`experiments/2026-12-06_rc-source/helpers/s1_adapter.py` 707行）。RC探索の凍結はそのままでよい。
- **E2L・LF（EVF）・L2**：PD の段を持たないか、旗が off。
- **LC（組み合わせの候補）**：adapter が RCL と同一bytesなので、PD を含める場合は直した adapter が要る（PD2 の後に LC の手順を直す）。

## seed

- 使ったのは 28311001〜002（先頭jobの2 unit）だけ。28311003〜030・追試 28312001〜040・実ZIP7 28316001〜007 は未使用のまま残し、流用しない。

## 次

- **PD2**：PDL の adapter の `_own_missiles` だけを直した候補で、PD と同じ設計・同じ判定式（`experiments/2026-12-06_pd-design/judge.py`、同一bytes）・新しい seed で探索する。
  - 直し方：先に `isAlive` を読み、生きていない弾は「発射済み」に数えて飛ばす（飛び終わった弾だけが kill されるため。搭載−残弾との照合は検査器がそのまま確かめる）。
  - stub の飛び終わった弾を native と同じ形（`fullName`・`isAlive=false`・`spec` だけ）に直し、元の adapter がこの形で invalid になることも確かめる。
