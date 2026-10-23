"""確定した原票・固定N判定・選択ZIPから最終記録を生成。"""
import math,statistics
from common import HERE,read,save,sha


def main():
    c=read(HERE/'completion.json');z=read(HERE/'zip_readiness.json');gate=read(HERE/'main_gate.json');rows=read(HERE/'verified_rows_all.json')
    main=[r for r in rows if r['stage']=='main'];means={}
    for variant in ('F','Rcap'):
        values=[statistics.mean(r['score'] for r in main if r['variant']==variant and r['seed']==s) for s in sorted({r['seed'] for r in main})]
        means[variant]=dict(mean=statistics.mean(values),seed_se=statistics.stdev(values)/math.sqrt(len(values)))
    delta=gate['estimates']['Rcap-F/mixture'];assert gate['status']=='not_passed' and c['verified_performance_matches']==96
    official=max(team['official_max_seconds'] for a in c['canonical'] for p in read(HERE/a['attempt']/'independent_checks.json')['pairs'] for case in p['checked'] for team in case['cold']['teams'].values())
    summary=dict(status='fixed_main_failed_R0_zip_ready',main_scores=means,paired_seed_difference=delta,main_matches=80,main_seed_clusters=20,
        resource_pilot_matches=16,duplicate_matches_recovered_not_counted=6,unstarted_guard_matches=64,unstarted_confirmation_matches=360,
        max_official_action_seconds=official,max_factory_plus_first_seconds=c['max_factory_plus_first_seconds'],max_peak_rss_gib=c['max_peak_rss_gib'],
        completion_sha256=sha(HERE/'completion.json'),zip_readiness_sha256=sha(HERE/'zip_readiness.json'),selected_zip=z['package'])
    save(HERE/'final_summary.json',summary)
    text=f'''# Rcap探索の全回収・不採用判定と固定R0 ZIP出力

**主比較80戦で射程拡張案が改善基準を満たさず、現行の固定R0を維持。選択ZIPの出力・Desktopコピー・検査まで完了。**

選択ZIPは `{z['package']['name']}`、13flat/4,538,975bytes、SHA256 `{z['package']['zip_sha256']}`。
submissions/Desktopが同一bytesで、元ready ZIPと同じ方策・重み・設定である。
日付名の変更による性能改善を主張しない。公式投稿は実施していない。

## 主比較と停止理由

主B26、未使用の固定20 seed×赤青×F/Rcap＝80戦（各40戦）を全API回収・独立検査。
各pairは同じCPUのfresh process/cold、初期物理/公開RNG一致。候補の実ZIPを展開し、
実manager/factory設定の差分はshotThresholdTable[5]の0.5→1.0だけ。
重み・NN・観測・報酬・操舵コードは固定した。

|方策|平均スコア|seed単位SE|
|---|---:|---:|
|F（固定R0）|{means['F']['mean']:.6f}|{means['F']['seed_se']:.6f}|
|Rcap（末尾1.0）|{means['Rcap']['mean']:.6f}|{means['Rcap']['seed_se']:.6f}|

赤青平均をseedごとに対応させたRcap−Fは **{delta['mean']:+.6f} ± {delta['se']:.6f} SE**
（{delta['mean']/delta['se']:+.3f} SE、片側対応t p={delta['p_one_sided_student']:.6f}）。
事前固定の正の2SE・片側p<=.025・相手非負の主ゲートを満たさず、不採用。
この結果からRcapの有意な悪化まで確定したとは扱わず、改善の証拠不足として現行R0を維持する。

元specの「fixed-N main pass then guard pass; failure stops unstarted stages」に従い、
未開始guard64戦と独立追試360戦を停止。既定カードの保護pilot16戦は資源確認として全回収し、
部分guardのスコアから採否を計算していない。追加学習を固定重みの単一因子比較へ混ぜていない。

## 実測・全回収

初回14診断を継承して新しい相手別契約を実装し、保護H4/C0/A25/BM×赤青のpilot16を414〜421v1で検証。
元B26診断と合わせ全10相手/陣営の資源を確認、全将来/ZIP/再試行込み4.76835GiB/5GiBで通過後、
主80を422〜429v1で実行した。429が300秒新応答なしとなり同条件で430v1へ再アップロード。
429/430とも全6戦・全原票を回収し、事前のPOST順で429をcanonical、430の6戦は性能標本へ加算0。

正式集計は主80＋資源pilot16＝96戦。重複6を含む実完走102戦、nativeエラー0・失敗保存版0。
全17保存版・{c['raw_files']:,}原本/{c['raw_bytes']:,}bytesを実4セル/CPU4/private/InternetOff/固定image/Input/
配布v1.1.0/実ZIP/全SHAと保存ソースによる独立検査で照合した。失敗/欠損/途中試合の成功加算0。
先行のローカルcontrollerでは依存IDの数値扱いを文字列ID/受理票SHA検査へ修正し、原本を保存・回帰11群合格。
候補/対戦条件/旧原本/探索24h期限は変更していない。

全試合終了後だけ正式96戦の480streamをgzip9へ変換し、
{c['compression_before_bytes']:,}→{c['compression_after_bytes']:,}bytes（{100*(1-c['compression_after_bytes']/c['compression_before_bytes']):.2f}%減）。
解凍後全byte/行/SHA、変換前後の検査結果、API回収後の独立検査が一致。過去原本の再圧縮/削除0。
Notebook埋込sourceもJSON+gzip9+base64で可逆保存し、展開後全source SHAを検査した。

最大公式応答{official:.6f}秒、factory＋初回{c['max_factory_plus_first_seconds']:.6f}秒、
RSS{c['max_peak_rss_gib']:.6f}GiB。3秒/7.5GiB、CPU4、warmupなしを維持。
controller開始から全回収まで{c['controller_elapsed_seconds']/60:.3f}分。
全controller/watch/SSE/無応答検出/caffeinate/attention monitorは終了、実行中/回収待ち/稼働予約0。

## 選択ZIPの確認

固定R0 ZIPのCRC・flat13・全内部SHA・必須4関数・Python3.10構文・64MB以内・両コピーを確認。
同一bytesの実ZIP CPU/offline7戦の142原票を保存4セル/metadata/全SHAで再監査した。
既存の実機4関数/Policy/reset/315有限CPU tensor/cold制限の証拠を継承し、新しい7戦を実行したとは扱わない。
検査済みbytesが同じため再利用し、Rcapへ旧R0の保証を移していない。

API原本/inventory/ZIPの既定集計に今回・初回のPOST/SSE/preflight等付帯記録と最終票余白を含め、
新ZIP2コピー込み{z['all_retained_with_new_zip_copies_bytes']:,}bytes＝{z['all_retained_with_new_zip_copies_bytes']/2**30:.5f}GiB/5GiB。
作業用source/Gitはこの保持予算の対象外。未開始段階の予約は解放し、原本は全保持した。
新GPU/追加学習/Mac ML・Ray/公式投稿0。既知の環境metadata依存不整合2件、C++内部RNG直接取得、
別CPUの全float再現、別training seed/Public汎化、公式サーバーの同一ZIP確認は未解消/未確認。

[完了票](completion.json) / [主ゲート](main_gate.json) / [全正式96行](verified_rows_all.json) /
[ZIP準備票・既存実ZIP7戦の再監査](zip_readiness.json) / [最終集計](final_summary.json) /
[pilot資源ゲート](pilot_resource_gate.json) / [実行計画](PLAN.md) / [軽量回帰](verification.json)
'''
    (HERE/'result.md').write_text(text)
    print('最終集計・結果・ZIP証拠を生成')


if __name__=='__main__':main()
