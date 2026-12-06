# PD2：PD の候補の欠陥を直して測り直す（設計）

2026-12-06 作成。新しい対戦0。初回POSTの前に、この文書のSHAを探索dirの `source_manifest.json`・`release.json` で固定する。

## 1. なぜ PD2 か

- PD探索の先頭job（defence-ai-pdx1、44戦）は、Host独立検査の「どの規則も評価の例外0」（PDの設計4章）で不合格だった（[結果](../2026-12-06_pd-exploration/result.md)）。
  PDL の行の36.8%（16,684行中6,135行）が `invalid: 'hasLaunched'` だった。
- 原因は候補の adapter の欠陥で、PD の規則（何をするか）や判定式の問題ではない。
  - adapter は自機の `/weapon/missiles` のどの弾でも先に `hasLaunched` を読んでいた。
  - 飛び終わった弾は kill され、observables が `fullName`・`isAlive=false`・`spec` だけになる（`simulator/src/Asset.cpp` 225行、`Missile.cpp` 351行）。
- 欠陥のある候補では、PD は各支援機の最初の弾が飛んでいる間しか働かず、PD を測ったことにならない。
  - 記録の NN の入力から作った自機の弾で PD を当てはめると、直した後に PD が当たる行は、Gブロックで1試合平均13.2行の見込み。
  - 欠陥のある候補の実際は6.85行で、PDの設計の見込みは約12.5行。
- PD探索の先頭jobの44戦は使わない（得点は読んでいない）。

## 2. 変えること（PDの設計との違いはこれだけ）

1. **候補 PDL の adapter**（[pd2-source](../2026-12-06_pd2-source/README.md)）：`_own_missiles` で先に `isAlive` を読み、生きていない弾は発射済みに数えて飛ばす。
   - PD の候補ZIPとの違いは `s1_adapter.py` だけで、その中の違いは `_own_missiles` の数行だけ（`package.py` が照合する）。
   - 「発射済み＝搭載−残弾」の照合は、Host の検査器（pd_verify、同一bytes）がそのまま全行で確かめる。
2. **手元検査**：stub の kill された弾を native と同じ形（`fullName`・`isAlive=false`・`spec` だけ）にした。PD の adapter がこの形で invalid になることも確かめる（回帰の確かめ）。
3. **seed**：探索 28341001〜030、追試 28342001〜040、実ZIP7 28346001〜007。PD と同じ方法で新しく監査・予約する。PD の seed（2831xxxx）は使わない。
4. **実行dir**：`experiments/2026-12-06_pd2-exploration`。
   - slug：探索 `defence-ai-pdy<番号>`、追試 `defence-ai-pdw<番号>`。
   - lock：`controller_pd2.lock`。Notebook の出力名の接頭辞：`pd2e_`／`pd2c_`。
5. **枠の譲り方**：E2L・EVF・RC（と PD）の controller が動いていて未起動の job がある実行dirの数を k として、空き枠が 1＋k 以上のときだけ起動する。
   - 優先は E2L → EVF → RC → PD2。
   - E2L の追試（E2C、未凍結）は、探索に譲る決まりなので PD2 にも譲る。E2C の起動が数える lock に `controller_pd2.lock` を足す。
6. **起動**：見張り（`tools/controller_supervisor.py`）が、E2L・EVF が全jobを起動し終えた後に controller を起動する（RC と同じ）。
   一覧を取る controller を同時に2つ程度に保つため（12/06 の 429、[記録](../2026-12-06_api-429/README.md)）。
7. **期限**：探索の判定 12/12 23:59 JST（`clock.json`）。
8. **入力の確認の通信の失敗**（`launch.py`、測るものには関わらない）：attempt dir を作った後・POSTの前の入力の確認（データセット・kernel の入力）が通信の失敗で落ちたとき。
   - POSTしていない attempt dir を `live/unposted_<attempt>_<UTC>/` へ移し（消さない）、次の周回にやり直す。
   - 20回続いたら止まる。入力が ready でない等の失敗は、これまでどおりすぐ止まる。
   - 12/06 08:37 JST に E2・EVF の controller がデータセットの確認の429で止まり、実行中の job の回収が終わるまで新しい起動が止まったことへの対処。
   - 検査は `test_launch_retry.py`（6項目）。POST前のfreezeコミットの文言は「Freeze PD2 …」にした（git log で PD の記録と区別するため）。

## 3. 変えないこと

- PD の設計 [design.md](../2026-12-06_pd-design/design.md) の1〜6章をそのまま使う。中身は次のとおり。
  - 規則 PD。
  - 腕：L2 と PDL。
  - 相手：HS3・HK2・BMR・B26・A25 と H（PDL対L2）。
  - 1 unit＝22戦、探索30 unit・追試40 unit。
- **判定式 J3**：`experiments/2026-12-06_pd-design/judge.py` を同一bytesで使う（SHA 3efb8c24…89ce）。
- **先頭jobの関門**：44戦すべてが検査に合格し、どの規則も評価の例外0。GブロックのPDLの20試合で、PD が当たった行が平均5.0行以上。
- **Host の検査器**（`pd_verify`・`s1_check` ほか）は同一bytes。
- **結果ごとの次の作業**：PD の設計5章のとおり。追試880 は seed 28342001〜、実ZIP7 は 28346001〜007。

## 4. LC（組み合わせ）への影響

- LC の事前登録（[lc-design](../2026-12-06_lc-design/design.md)）の「PD」は、PD2 の探索の判定で読む。
  - PD探索は判定なしで終わったため。
  - この直しは、4つの探索（E2L・EVF・PD→PD2・RC）のどの判定も出る前に行う。
- LC に PD を含めるときは、adapter を PD2 の直しを入れたもの（RCL の adapter＋同じ直し）にする。
