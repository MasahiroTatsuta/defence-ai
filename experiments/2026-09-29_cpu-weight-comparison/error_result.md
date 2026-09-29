# defence-ai8保存版2の回収（2026-09-29）

**比較は未完了。対戦34戦は正常終了、33戦がログ検査まで通過し、34戦目の発射数検査で停止した。**
原本summaryのfailed・完了33・error_matches=1と、実対戦のエラー0を区別する。
疎通12戦はすべて通過。本評価は21戦検査通過＋1戦の検査失敗で、性能の採否判断は行わない。

実行ID `cpu_weights_20260929T063448Z_a7bf8a`、summary経過8,746.831秒（約2時間26分）。
APIの保存版番号は2、CPU・Internet Off。ユーザー提示の実行ID/エラーと一致する。
実Notebookの4セル、全helper、評価ソース、3重み、提出ZIP、33戦の結果/全物理/判断ログ、11組の初期条件を照合した。
34戦の最大自軍行動時間2.747840秒、最大RSS1,004,593,152 bytes（約0.94 GiB）。各対戦の行動例外/時間制限違反なし。
これは予定132戦全体の制限検査・性能比較が完了したという意味ではない。

## 停止した検査と原因の範囲

カードは `evaluation_BenchMark_26092911_Blue_B42`。
validation結果は正常・Blue敗戦（score 0.2333333）、749 step。エラーは対戦後のcheck_outputsで発生した。

- シミュレーション218→219秒にBlue/BlueF1の残弾が4→3になり、生存true→false。
  高度は約291 mから地表より約76 m下へ移った。
- Redは残弾消費18と観測された発射18が一致。Blueは消費1に対し発射記録0だった。
- 旧trace_ioは `asset.observables()['hasLaunched']` がtrueのミサイルだけを保存する。
  ソースのAsset.killは観測dictをfullName/isAliveに置換し、Missile.killはspecだけを戻す。
  発射から次の記録までに破壊されたミサイルは旧処理で取りこぼせる。
- Munitionの公開メンバーhasLaunched/launchedTは破壊処理で消されない。
  WeaponController→MissileのCONTROL依存とBEHAVE中の破壊をソースで確認した。

根拠コード: `simulator/src/Asset.cpp:207`、`Missile.cpp:351`、`Fighter.cpp:391,1082`、
公開メンバーのPythonバインドは `Missile.cpp:674`、Time.toTT/valueは `TimeSystem.cpp:291`以降。
元の実行では破壊後の公開メンバー自体を保存していないため、その1発の状態の実確認は修正版での同カード再対戦で行う。
残弾差を0埋めしたり、失敗した34戦目を今回の集計へ追加したりしない。

## 原本保存と次の作業

fetch_kernel.pyで回収し、全586ファイル（100,122,889 bytes）のSHA台帳を保存した。
テキスト・圧縮ログは `recovered/cpu_weights_20260929T063448Z_a7bf8a/`、重み/ZIP/pycは対応するcheckpoints配下。
[全台帳](recovery_inventory.json) / [回収集計](recovery_report.json)。原本ログの空白・改行も含め改変しない。
回収前9ad2ce2、回収保存01cead5。元の提出ZIP/3重み入力ZIPは変更なし。

[記録修正・再開Notebook](../2026-09-29_cpu-weight-resume/result.md)を別実験として準備する。
前回5〜7時間の132戦見積りは短く、今回の実測ペースは全戦で約9時間以上に相当する。
検証済み33戦を引き継ぎ、失敗カードの再現確認を含む残り99戦を新規Notebookで実行する。
