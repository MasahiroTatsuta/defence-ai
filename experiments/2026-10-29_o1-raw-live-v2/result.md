GPU472はCtrain4完走/32更新/正常終了後、人工loser_multihit:terminalのcritic変更必須条件で停止。O1_rawは未開始。Source471を含む183原票29,194,923bytesを全回収、全SHA/保存4セル/Input/metadataを独立照合。失敗を成功pairや性能へ加算しない。GPU累計15,065.989秒、API予約/未精算0。詳細はcompletion.jsonとindependent_verification.json。

人工loser_multihitは勝者hit/shot=1、600秒の時間点でS=0.9999999999999999、U=0.9999999999999998。float32では1.0となり、従来勝者値1と同一。旧原票は不変。Source v3では実float32教師batchの同値/非同値に対応したcritic応答と、同値時の全結果一致を要求する。範囲外正負教師/原版raw損失数学/全勾配/clip/Adam/RNG/密報酬不変/非有限拒否/CPU315tensor再ロードは維持する。
