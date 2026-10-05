# TF2F残弾診断の回収結果（2026-10-06 08:51:42 JST）

全5 Notebookの出力を回収・独立検査した。捕捉6試合/6状態は成功・対戦エラー0。再推論は12予定のうち4成功・1失敗・7未実行で、3条件すべての診断は完了していない。失敗したdefence-ai122版1の原本・error/failed状態・POST lockを保持し、今回はGETのみで確認した。新規開始・再Save・再対戦・学習・性能標本追加0。

| Notebook | 保存版 | API状態 | 独立検査結果 |
|---|---:|---|---|
| defence-ai118 | 1 | complete | 捕捉2試合・全原票再現成功 |
| defence-ai119 | 1 | complete | 元/反復/残弾介入4推論成功 |
| defence-ai120 | 1 | complete | 捕捉2試合・全原票再現成功 |
| defence-ai121 | 1 | complete | 捕捉2試合・全原票再現成功 |
| defence-ai122 | 1 | error | 元入力1推論でhidden不一致、後続7未実行 |

最初の条件（seed26100526/Red/H4、Red/RedF1の300秒）では、A元入力・TF2F元入力・TF2F同入力反復が保存済みの行動/hidden/RNG advance/logitsを完全再現した。TF2Fの親残弾1値だけを1→2へ戻すと、旋回選択turnは9→4へ変わり、行動全体が同時刻Aと一致した。pitch/射撃間隔/射撃しきい値/標的の選択は同じ。元観測の他bytes/マスク、推論前hiddenとRNG、実Agent残弾/発射状態は変更していない。

したがって、この保存状態・同じ他入力/hidden/RNGに限って、残弾1値が旋回選択へ影響することを確認できた。ただし、残弾を戻した後も観測全体・logits・hiddenはAと一致しない。A/TF2F間には味方ミサイル特徴18値・マスク1値の差が残り、それらを保持したままの介入だからである。全後続操縦分岐・勝敗・平均性能の原因を残弾だけと断定しない。事後選択1例の1判断診断で、新しい方策の性能検証ではない。

243秒の条件も、捕捉したA/TF2Fの推論前hidden/RNGは同じで、親残弾5→4と味方ミサイル特徴18値/マスク1値に差がある。519秒の陰性対照は、捕捉時の全観測・推論前hidden/RNGがA/TF2Fで一致した。両条件の再推論は未完了で、519秒の介入対照を成功扱いにはしていない。[全入力の比較](captured_input_comparison.json)へ元bytesに基づく差を保存した。

defence-ai122は、243秒条件の最初のA元入力1forwardで`original hidden mismatch`となった。保存hiddenと再計算hiddenの512値中427値が異なり、最大絶対差2.31713056564e-06。logitsも25値が異なり、有限値の最大差1.19209289551e-07。合法logits/hiddenは健全で、禁止マスクに対応する正常な−infのみを含み、NaN/+inf/合法−inf/非有限hiddenはない。元行動のassertは通過したと凍結コードの順序とtracebackから推定できるが、乱数advanceとlogitsの元一致assertには未到達。失敗時のresult.jsonは保存されておらず、推論後RNGなどの完全な側録は残っていない。

捕捉と成功した4推論のCPUはIntel Xeon @2.20GHz、失敗推論はAMD EPYC 7B12だった。どちらもtorch CPU capability AVX2・torch thread1・interop2・deterministic algorithms有効。torch設定文字列と指定ライブラリ/Agent/重み/ZIP/入力原本は照合済み。CPUのvendor/model差は観測したが、同一CPUでの反復・完全な失敗側録がないので原因をCPU差と確定しない。小さな数値差を許容して通過させたり、hidden一致ゲートを緩めたりしていない。[失敗の成分差・実行環境・限界](failed_replay_analysis.json) / [全CPU記録](cpu_comparison.json)。

全717原本/132,874,916 bytesのサイズとSHAを確認（各NotebookのAPI原本6点を含む）。最新GETで118〜121各v1 complete・122 v1 error、kernel ID・保存4セル・実旧image・CPU/Private/offline/Input実版を照合し、fetch_kernel.pyの読取りで全出力名と最終ログSHAが保存inventoryと同じことを確認した。Input4 v2・11/98/114 v1はcomplete。新たなダウンロードが必要な欠損はなく、監視器が回収済みの原本を保持した。

正常4 jobはverify_jobで全原票/保存6状態/捕捉前後不変/固定A・TF2Fアンカー/各推論を独立再検査し、監視器報告と一致。失敗jobも全inventory、版/設定/環境/元30・追加helper/固定Agent/L50/ZIP、元入力snapshot SHA、健全な生logits/hidden、停止箇所を別途検査した。独立のstdlib再検算でも、元入力・同入力反復の完全一致、残弾17列だけの変更、A行動一致とA入力/hidden不一致の区別、5実行=4成功+1失敗、12予定=4成功+1失敗+7未実行を確認した。Macでtorch/Ray/ASRCAISim1を起動せず、pickleをロードしていない。

捕捉の保守的行動合計最大0.661920788秒、RSS最大0.888500214 GiB。成功再推論は最大0.016872454秒/RSS0.775203705 GiB、失敗推論も0.009766968秒/RSS0.774822235 GiBで制限内。3秒/7.5 GiB/試合1,800秒の制限は維持した。

監視器は2026-10-05 23:34:58 JSTに新規開始停止、開始から2947.575秒（49分7.6秒）。監視62703・idle sleep抑制62704は終了済み、実行中/待機0。原本と失敗状態は改変せず、現行Agent/L50/ZIP・正式`no_candidate_selected`を維持する。TF2F不採用と提出前残検査も完了扱いにしない。

[全検査記録](verification.json) / [独立再検算](independent_verification.json) / [最新API照合](live_api_verification.json) / [停止時状態](controller_snapshot.json) / [次の切り分け](next_steps.md)。
