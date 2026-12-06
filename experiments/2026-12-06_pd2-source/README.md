# PD2 の実装（PD の候補の adapter の欠陥を直したもの）

設計：[pd2-design](../2026-12-06_pd2-design/design.md)。元の実装：[pd-source](../2026-12-06_pd-source/README.md)。新しい対戦0、POST0。

## 何を直したか

PD探索の先頭job（defence-ai-pdx1）で、PDL の行の36.8%が `invalid: 'hasLaunched'` になった（[PD探索の結果](../2026-12-06_pd-exploration/result.md)）。

- PD の adapter の `_own_missiles` は、自機の `/weapon/missiles` のどの弾でも先に `hasLaunched` を読んでいた。
- 飛び終わった弾は kill され、observables が `fullName`・`isAlive=false`・`spec` だけになる（`simulator/src/Asset.cpp` 225行、`Missile.cpp` 351行）ので、KeyError になる。

PD2 の `helpers/s1_adapter.py` は、PD の adapter と `_own_missiles` の次の部分だけが違う。

```python
        if not bool(m.at('isAlive')()):
            # PD2: a missile whose flight has ended is killed, ... count it as launched.
            launched += 1
            continue
        if not bool(m.at('hasLaunched')()):
            continue
        launched += 1
```

- 先に `isAlive` を読む。R0 の Agent が NN の入力 friend_missile を作るときと同じ順。
- 生きていない弾は発射済みに数えて飛ばす。自機が生きている間に kill されるのは、飛び終わった弾だけだから。
- Host の検査器（`verify/pd_verify.py`、PD と同一bytes）は、「発射済み＝搭載−残弾」を全行で照合する。もし数え方が違っていれば、検査で止まる。

## 候補ZIP

`package.py` が `PDL_candidate.zip`（腕の名前は PD と同じ PDL）と `candidate_manifest.json` を作る。

- 中身：PD の候補ZIP（`../2026-12-06_pd-source/PDL_candidate.zip`、SHA dde77467…）のmemberを写し、`s1_adapter.py` だけを差し替える。
- `package.py` は次を照合する。
  - adapter の違いが、`_own_missiles` の中の数行（消えた2行・足した3行と注記2行）だけであること。
  - ほかの member がすべて PD の候補ZIPと同一bytesであること。
  - L2 の提出ZIPとの違いが、PD の候補と同じであること。

## 手元検査（PD の4つの検査を写したもの＋直し）

- `test_agent.py`（`local_checks.json`）：PD の検査と同じ総当たり・実R0の deploy・変異・失敗の切り分けに、次の3点を足した。
  - **stub の kill された弾を native と同じ形にした**（`fullName`・`isAlive=false`・`spec` だけ）。PD の検査の stub は、飛び終わった弾に `hasLaunched` などを持たせたままだった。
  - **(5) 回帰の確かめ**：どの弾の組にも kill された弾を1つ足す。PD の adapter は `invalid: 'hasLaunched'` を記録して土台の turn のまま返す。PD2 の adapter は、それを発射済みに数えて正しく評価する。
  - **変異**：「PD の `_own_missiles`（先に hasLaunched）」と「生きていない弾を発射済みに数えない」を足し、どちらも検出する（検出の照合に発射済みの数・搭載の数を加えた）。
- `test_l2_base.py`（`l2_base_checks.json`）・`test_verify.py`（`verify_checks.json`）・`test_ammo.py`（`ammo_checks.json`）：PD と同じ。
- 見込み：PD探索の先頭jobの記録（PDL の24試合）で、NN の入力から作った自機の弾に PD を当てはめた。直した後に PD が当たる行は、Gブロックで1試合平均13.2行（欠陥のある候補の実際は6.85行）。
