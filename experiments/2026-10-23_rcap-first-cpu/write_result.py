"""初回CPU完了票から実測の表を生成する。"""
from common import HERE,read


def main():
    c=read(HERE/'completion.json');r=read(HERE/'resources.json')
    assert c['status']=='initial_four_cpu_and_lossless_recording_verified'
    table=['|試合|validator経過秒|公式最大秒|factory＋初回最大秒|RSS GiB|gzip1→gzip9 bytes|','|---|---:|---:|---:|---:|---:|']
    for case in r['cases']:
        card=case['card'];label=card['variant']+' '+card['measurement']
        table.append(f"|{label}|{case['validator_elapsed_seconds']:.3f}|{case['max_official_action_seconds']:.6f}|{case['max_factory_plus_first_seconds']:.6f}|{case['peak_rss_gib']:.6f}|{case['gzip1_bytes']:,}→{case['gzip9_bytes']:,}|")
    text=f'''# 射程候補と無損失記録の実装・初回CPU検証

**初回4戦の全回収・独立検査完了（2026-10-23）。** defence-ai407/408 v1はいずれもcomplete、4完走・error0・再POST0。全350原本24,362,366bytesとinventory込み24,431,681bytesを保存4セル/CPU4/private/InternetOff/固定image/Input/配布v1.1.0/全SHAで照合した。全監視・SSE・300秒検出・caffeinateは終了し、実行中・回収待ち0。

これはR診断14戦の先行4戦で、B26/Red/seed26400000だけ。残10診断と性能520戦は未起動、性能標本加算0、候補は未採用。位置取りP・新GPU/学習・公式投稿・Rcapの最終実ZIP7戦も未実施。

## 実装と実ZIP

変更前8a6510c4、実装保存653fd532。固定R0 e30/update13855の重み・NN・観測・報酬・操舵コードを保持し、6要素のshotThresholdTableの最後だけ0.5→1.0へ変更。実際に読むagent_config.jsonと同内容のconfig.jsonだけを更新し、他11 memberは元ZIPと同一bytes。重みSHAはc4bf2f5d791814fd50f697bad49e3bee3588fcfd690ae33cfa547533d6de6b14。旧checkpoint証明書は重みの来歴として保持し、変更後設定で訓練済みの証明へ書き換えていない。

実験候補 `learnerr0_rcap1p0_e30_20261023_experimental.zip` は13flat/4,538,975bytes、SHA `62d55f46f3ffe59fd009f420c0191782d0bcdaf025d84b5039b08921e6311b7a`。submissions/Desktop/407実ZIPが一致。Kaggleでは固定Input226/270/294/295から元ZIPを全header/member込みで再現し、候補実ZIPを展開したパッケージでfresh/cold対戦した。408は407の全API回収票とInput原票を再検査してから同じ候補を実行した。呼ばれたgetUserAgentModelConfigの設定も記録・検査し、返却オブジェクトの置換や追加forwardをしていない。

## 先行比較と記録中立性

407のF→Rcapは同CPU/初期物理/公開RNGが一致し、実manager/factory設定の差分もshotThresholdTable[5]の0.5→1.0だけ。共通3,392行の一致後、198秒の制御出力で初めて差を観測した。スコアF 0.2000、Rcap 0.6554167は1条件の診断値で、平均差/SE・強さの採否へ使わない。

408のRcap通常→詳細は共通22,946行・物理491フレーム・Shot29行・全イベント31行が厳密一致。NN/logits37/hidden512/公開RNG/行動/返却消費報酬/物理/終局を許容差0で照合した。詳細は味方1,618判断/forwardと観測1,621件を保存、4戦の両軍NNは合計12,750呼出しで健全性検査を通過した。

詳細の末尾index選択278回中、拡張帯0.5＜RNorm≦1.0で射程subgate通過19回、全ゲートを満たした発射指令15回、対応する実Shot15発を確認。最初は198秒/RedF4/RNorm0.9153714744の指令→201秒のShotで、実設定の承認遅延3秒と一致した。射程subgateの通過だけと実発射を分けて数えた。味方の実Shot全体は16発、承認指令のうち実Shot未観測1件は発射済みに加算していない。真値の役割判定は事後診断だけに使用した。

## 無損失圧縮と実資源

対戦中は元のgzip1記録を維持。全対戦とnative原票検査の終了後だけ、新記録20streamをgzip9へ変換した。全解凍byte/行数/SHAを前後一致し、変換後のnative検査結果も一致、API回収後は保存ソースから独立再検査した。既回収原本やinventory確定済み記録は変更していない。

全streamは21,847,706→16,146,032bytes、削減率{100*r['gzip_stream_reduction_fraction']:.2f}%。この合計には大きな詳細記録1戦を含む。通常Rcapのstreamは約3.413→1.993MBで、詳細記録と性能比較用の通常記録を混同しない。

{chr(10).join(table)}

表の経過時間はvalidatorのfinishedTime。親processの起動/終了を含む試合別wallは別計測していない。通常/詳細のvalidator差は{r['detailed_logging_validator_extra_seconds']:.3f}秒（+{100*r['detailed_logging_validator_extra_fraction']:.2f}%）で、記録の時間負荷はあるが試合挙動は一致した。公式3秒/7.5GiB、CPU4/offline/cold/warmupなしを維持し、最大公式{c['max_official_action_seconds']:.6f}秒、factory＋初回{c['max_factory_plus_first_seconds']:.6f}秒、RSS{c['max_peak_rss_gib']:.6f}GiB。controller開始から全回収まで{c['controller_elapsed_seconds']/60:.3f}分（準備前半は含めない）。

既保持＋候補2コピー＋新全原本/inventoryは2,690,278,657bytes＝2.5055GiB。残10診断・性能520戦・将来実ZIP検査・再試行を足して4,983,931,248bytes＝4.64165GiB/5GiB。今回の各全回収lease内に収まった。520戦の旧条件別最大×1.5予測1,956,011,119bytesは引き下げていない。今回の実測はB26/Red/1 seedなので、他相手/陣営/将来軌跡の資源確認や全520戦の解放としない。

## 保持した境界と次の作業

現行ready ZIPはSHA62b9283d…のまま、submissions/Desktop双方を再確認。Downloads最新2原票も既回収原本と同一だった。MacでのML/Ray起動0。既知環境metadata依存不整合2件、C++内部RNGの直接取得、別CPUでの全float再現、別training seed/Public汎化、公式サーバーの同一ZIP確認は未解消/未確認。

次は未実行10診断の接続と全体資源ゲート確認。元のseed/相手/採否境界を保持し、初回の好結果を根拠に採用・標本変更・追加学習へ進めない。

[完了票](completion.json) / [実資源](resources.json) / [候補票](package.json) / [軽量15項目](verification.json) / [全4カード](implementation/plan.json) / [再開条件](next_steps.md) / [Downloads照合](downloads_check.json)
'''
    (HERE/'result.md').write_text(text)


if __name__=='__main__':main()
