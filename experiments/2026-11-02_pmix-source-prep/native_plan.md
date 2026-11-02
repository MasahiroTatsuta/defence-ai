# native検証の準備と起動条件

この候補のrun_native.pyは即時拒否する。旧O1_raw launcherを流用してCtrain/Pmixを起動すると、旧教師・旧gate・4試合だけの疎通で偽合格になり得る。native実行器、B26配置、Input公開・回収、Source SHAに束縛した独立監査を新規実装するまでは解放しない。

実Kaggleで確認する順：Source全memberとB26の13 member SHA、R0重み、seed、公開版/環境・同GPU UUIDを固定。Ctrain/Pmixとも通常勝敗教師を使用し、各4完走・32更新・正常終了、同GPU、学習条件・replay除外を確認する。4試合PmixはH4/C0のみなので、別のnative経路検査としてPmix index0..7の8試合を全回収し、H4/C0/B26×赤青をすべて実測する。Ctrain index0..3と合わせた12件をnative_gate.pyの構造検査へ渡す。8試合の経路検査は32更新や性能標本に加算しない。C0/B26は実model.pth SHA・提出Policy呼出回数・外側sampling0・各4自機のreplay混入0を原票から照合。実物理RNG、行動、教師値、同GPU/seed、API全回収と独立監査も必須。

native_gate.pyは所定の原票のpath/SHA/バイト数とケース構造を検査する予備検査器であり、受理票の真偽やGPU UUIDを自らAPIに問い合わせない。Sourceとreceiptの二つのフィールドが同じというだけではSourceの実真正性を証明できないため、公開版と全API原票を別経路で照合する実装・票が別途必要。現状この検査器はSource公開/学習への解放票ではない。

未実装：native実行器、相手パッケージ配置・署名固定、両教師をCtrainへ束縛する起動器、8ケース独立検証器、API回収・seed/物理RNG照合、予算・承認・イベント監視接続。公式配布の最新版・live枠・GPU quotaも未確認。B26の追加入力や8試合の時間・容量は暫定予算に上乗せして検証し、足りない場合は停止する。4完走32更新や採否条件を緩めない。
