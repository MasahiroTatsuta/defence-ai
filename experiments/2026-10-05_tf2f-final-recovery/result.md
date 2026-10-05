# TF2F全回収結果（2026-10-05 21:59:48 JST）

診断12試合と本比較160試合、合計172試合を回収・照合した。対戦エラー0。主指標の差は0.049 SEで事前基準の正の2 SEを満たさないため、TF2Fは今回は不採用とし、独立追試へ進める候補は選ばない。現行Agent/L50/ZIPと正式`no_candidate_selected`を維持する。

| 相手 | 通常A平均 | TF2F平均 | 対応差TF2F−A | 差のSE | 差/SE |
|---|---:|---:|---:|---:|---:|
| H4 | 0.546114900 | 0.548061459 | +0.001946559 | 0.039952649 | 0.048722 |
| BenchMark | 0.567628560 | 0.580558305 | +0.012929745 | 0.038899931 | 0.332385 |

各相手・各variant 40試合。20 seedそれぞれで赤青のスコアを平均してからTF2F−Aを取り、20個の対応差からSEを計算した。診断12試合と過去TF2標本を性能へ加算していない。H4/BenchMark・赤/青の負の2 SE悪化フラグはない。ただし2 SE未満を同等性の証明にはしない。以前のTF2比較とはseedが異なり、両実験の平均値からTF2とTF2Fの優劣は判定しない。

勝敗数は原本結果と照合済み。採否は勝率ではなく平均スコアと対応差/SEで判定する。

- H4 / A: 21勝19敗0分。
- H4 / TF2F: 19勝19敗2分。
- BenchMark / A: 19勝9敗12分。
- BenchMark / TF2F: 20勝8敗12分。

defence-ai95..117全23件の保存版1がlatest GETでcomplete。kernel ID、実保存4セル、実旧image、CPU・Private・Internet/GPU/TPU Off、各Notebook指定Input版を固定計画と照合。Input元defence-ai4版2・11/64/65/66版1の正常終了も確認した。元30/追加helper、環境、提出Agent、L50重み、提出ZIPは固定SHAに一致。

全7,466成果物/1,135,805,427 bytesのサイズ・SHAを確認（各NotebookのAPI原本6ファイルも含む）。[前回84試合の独立原票検査](../2026-10-05_tf2f-progress-recovery/final_verification.json)は報告/原票inventory/全ファイルのSHA不変を確認して再利用し、新規88試合をverify_jobで独立再検査した。全23報告が監視器報告と一致し、全172スコア/勝敗/資産数等をvalidation_results原本から再照合した。識別重複0・欠損0・NaN0。20 seed/赤青/2相手/A・TF2Fの160条件が揃っている。

別算術ではDecimal精度50で平均とSE=sqrt(sum((d−mean)^2)/(n(n−1)))を計算し、全主/副統計を1e−12以内で照合。全相手/陣営フラグも一致。[独立検算](independent_statistics.json)と[seed対応差CSV](seed_differences.csv)へ保存した。

診断6対と保存9状態は元TF2全アンカー、介入前の物理/NN/RNG/射撃、元・介入入力による行動/hidden/RNGの完全一致に合格。変更0対照は全試合一致。射撃6値以外のbytes、実Agent履歴/物理/RNGのその場不変、全214,341推論のmask/logits/hidden検査も合格。NaN/+inf/合法-inf/hidden異常0、禁止スロットの正規-infのみ許容。診断どおりの経路変更が動いたことは確認できたが、平均スコア改善は未確定。旧70のhidden差の原因を解明したという意味ではない。

行動時間の保守的合計最大1.039441556秒（3秒）、最大RSS0.900642395 GiB（7.5 GiB）、最大試合外側時間684.594750992秒（1,800秒）。制限は緩和していない。今回は実験モジュールの確認であり、TF2F提出ZIPを作成/検査/提出したものではない。提出前残課題も完了扱いにしない。

監視は2026-10-05 21:44:41 JSTにcomplete。開始から34876.421秒（9時間41分16.4秒）、診断/比較の全原票検査と自動回収を終え、監視51631/caffeinate51632は終了した。実行中/待機/失敗ジョブ0。今回手動POST・再Save・再対戦0。旧70/93のerror/failed/原本/POST lockは保持した。通常idle sleep抑制も終了。

[全検査の記録](verification.json) / [latest GET・実版照合](live_api_verification.json) / [終了状態](controller_snapshot.json) / [次の作業と解釈の限界](next_steps.md)。
