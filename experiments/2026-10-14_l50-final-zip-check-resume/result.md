# L50 ZIP最終検査の参照修正・再開

旧246は対戦前Probeファイル名参照の不備で停止、実戦0/4。原本保持。ZIP/重み/制限無変更、修正後247/248へ再開する。

16群軽量検査（欠損helper拒否とNotebook実ZIP再現を含む）合格、実装8c06785。旧246のZIP/重み/原票/失敗/lockを保持し、247の最初1戦を開始。監視92454/caffeinate92455、現在0/4・実ZIP offline未完了・未提出。

## 247も対戦前の検査器依存で停止

Probeファイルの呼出し名は修正済み。probe_l50.pyのfrom runtime import saveがpsutilへ間接依存し、固定CPU venvには入っていなかったためimport時に停止。Native4関数呼出し/実戦には未到達、実戦0。95出力＋API6原本と失敗/lockを保持し、検査器のJSON保存だけをstdlibへ修正する。ZIPや実CPU方策への依存追加は行わない。
