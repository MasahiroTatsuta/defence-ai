"""検証済み14診断・保守的資源更新のレビュー用記録。"""
from common import HERE,ROOT,read


def main():
    c=read(HERE/'completion.json');g=read(HERE/'resource_gate_final.json')
    prior=read(ROOT/'experiments/2026-10-23_rcap-first-cpu/completion.json')
    rows=['|seed|陣営|実行順|Fスコア|Rcapスコア|','|---|---|---|---:|---:|',
          '|26400000|Red|F→Rcap（初回継承）|0.200000|0.655417|']
    for r in c['comparisons']:rows.append(f"|{r['seed']}|{r['color']}|{'→'.join(r['execution_order'])}|{r['focal_scores']['F']:.6f}|{r['focal_scores']['Rcap']:.6f}|")
    table=['|カード|親wall秒|validator秒|cold最大秒|RSS GiB|gzip9記録bytes|','|---|---:|---:|---:|---:|---:|']
    for r in c['cases']:
        v=r['card'];table.append(f"|{v['seed']} {v['color']} {v['variant']}|{r['parent_process_wall_seconds']:.3f}|{r['validator_elapsed_seconds']:.3f}|{r['max_factory_plus_first_seconds']:.6f}|{r['peak_rss_gib']:.6f}|{r['gzip9_bytes']:,}|")
    before=c['new_compression_before_bytes'];after=c['new_compression_after_bytes']
    text=f'''# Rcap残10診断の全回収・全14診断と資源ゲート

**残10戦の実測・全回収・独立検査完了。初回4戦継承で全14診断を検証済み。** 新規10完走/error0、先行受理カードの再実行0。新{c['new_raw_files']:,}原本{c['new_raw_bytes']:,}bytes、初回込み{c['combined_diagnostic_raw_files']:,}原本{c['combined_diagnostic_raw_bytes']:,}bytesを保存4セル/実設定/実ZIP/CPU4/private/offline/image/Input/全SHAで照合した。全試行は終端・全回収済み、全監視/SSE/300秒検出/caffeinate終了、実行中・回収待ち0。

変更前5009b997。407/408 v1の350原本を再監査し、比較とRcap同方策通常/詳細の0許容中立性・gzip解凍後全byteを継承した。元原本/完了票/時計は変更0。未POST準備a01は冗長な枠照会中に停止し、版/更新日時一致の終端cacheを継承してa02へ接続、準備原本を保持した。未POSTを対戦失敗や再アップロードへ加算していない。新規POST後の再アップロード{c['reuploads']}、失敗保存版{c['failed_posted_attempts']}。

## 固定した条件と診断

残10は26400000青と26400001/26400002赤青のF/Rcap各1。色反転/seed交代で順序を事前固定し、初回赤1組を含む6比較組でF先行3/Rcap先行3。通常最大2本、無応答重複込み自3本/全体5枠、CPU4/offline/cold/warmupなし/3秒/7.5GiB/外側1800秒を維持した。

候補ZIP SHA `62d55f46f3ffe59fd009f420c0191782d0bcdaf025d84b5039b08921e6311b7a`、13flat/4,538,975bytes。射撃table末尾0.5→1.0の2 JSON以外11 member・R0 e30重み・NN/worker/計測/圧縮コードは初回と同一。各Kaggleで元F ZIPを全byte再現し、初回API全回収済み候補Inputの実ZIPを展開した。両先行Inputのreceipt/inventory/native検査SHAもnative開始前に再検査した。

実行器の許可カードを残10だけへ拡張し、比較スコアを実際の陣営から読むよう修正・Blue回帰検査を追加。新規の親process wall記録は各試合終了後だけ保存する。新5組とも同CPU/初期物理/公開RNGが一致、実manager/factory設定差分はshotThresholdTable[5]の0.5→1.0だけ、NN/logits37/hidden512・返却消費報酬/物理/終局の健全性とcold制限を検査した。

{chr(10).join(rows)}

この表は事前固定した少数診断で、性能平均/SE・採用判定へ加算しない。初回中立性1対は許容差0を維持し、拡張帯の指令15件/実Shot15発の証拠も継承する。新10戦は通常記録で、追加の詳細中立性対を実行したとは扱わない。

## 全byte無損失記録と実資源

全対戦後だけ新50streamをgzip9へ変換。新stream {before:,}→{after:,}bytes（{100*(1-after/before):.2f}%減）。全解凍byte/行/SHA・圧縮前後の検査結果・API回収後の保存ソースによる独立検査が一致した。初回込み70stream、過去の保存原本の変換/削除0。

{chr(10).join(table)}

表の親wallは子process起動から終了と作業ディレクトリ後処理まで、validator秒はfinishedTime。初回4戦には親wall記録がなく、同じ量として混ぜない。全14戦の最大公式{c['max_official_action_seconds']:.6f}秒、factory＋初回{c['max_factory_plus_first_seconds']:.6f}秒、RSS{c['max_peak_rss_gib']:.6f}GiB。今回controller開始から全回収まで{c['controller_elapsed_seconds']/60:.3f}分。固定期限{c['fixed_deadline_utc']}を延長していない。

現在の全保持は{c['all_retained_bytes']:,}bytes＝{c['all_retained_bytes']/2**30:.5f}GiB。起動時の全予約5,092,983,152bytes＝4.743GiB/5GiBは全将来/再試行を含み、各POST前にlive枠/Input/版/環境を再確認した。

## 後続520戦の資源ゲート

旧予測1,956,011,119bytesを下げず、旧C0/R0条件別gzip9最大と新通常記録最大・親wallの大きい方、さらに新API/実装固定費を用いて全49 job/520カードを再計算した。POST/SSE/preflight/保存Notebook等の付帯記録も実測し、job固定費と今回/初回の既保持へ保守加算した。従来のAPI原本/inventory/ZIP基準と付帯記録の差を資源票へ明記し、作業用source/Gitは対象外。最終資源票/結果等の追加余白2MiBも保持する。1.5倍、jobごと2MiB余白、復元/回収900秒、各段階初回全回収後のみ5並列、探索24h/追試48hを保持する。詳細記録は性能用の通常記録予測から除外した。

- 更新性能予測：{g['updated_performance_forecast_bytes']:,}bytes。
- 初回/今回の付帯記録と最終票余白を含む既保持：{g['retained_with_protocol_and_allowance_bytes']:,}bytes。
- 全保持＋更新性能予測＋将来ZIP/再試行：{g['total_with_updated_future_bytes']:,}bytes＝{g['total_with_updated_future_bytes']/2**30:.5f}GiB/5GiB。容量通過：{g['fits_capacity']}。
- 探索予測{g['exploration_forecast_hours']:.3f}h/24h、追試予測{g['confirmation_forecast_hours']:.3f}h/48h。時間予測通過：{g['fits_stage_time_forecasts']}。queue/retryの上限保証ではない。
- 判定：`{g['status']}`。Rcapの他相手H4/C0/A25/BM×両陣営8条件は未実測。

全14診断でも相手はB26で、他相手/将来軌跡/将来実行器の実容量を保証しない。全520の実行解放は0。次は固定された探索カードの未測定相手で段階疎通し、正確な実装/原票lease・初回回収ゲートを接続してから後続へ進める。容量または時間予測が不通過なら条件/標本/採否を緩めず再設計する。

候補は未採用。性能標本加算/新GPU/学習/Rcap最終実ZIP7/公式投稿/現行ready ZIP変更0。Downloads最新2原票は既回収と同一。既知環境metadata不整合2件、C++内部RNGの直接取得、別CPU全float再現、別training seed/Public汎化・サーバー同一ZIPは未解消/未確認。

[全14完了票](completion.json) / [更新資源ゲート・全job lease予測](resource_gate_final.json) / [初回継承ゲート](inherited_gate.json) / [固定10カード](implementation/plan.json) / [接続回帰11項目](verification.json)
'''
    (HERE/'result.md').write_text(text)


if __name__=='__main__':main()
