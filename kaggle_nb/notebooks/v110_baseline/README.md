# 新版1.1.0のH4・Learner-50基準評価

[事前計画](../../../experiments/2026-10-12_v110-baseline/plan.md)、
[実行記録](../../../experiments/2026-10-12_v110-baseline/result.md)を正本として使う。
10 Notebook各30戦、計300戦。固定Inputのdefence-ai226保存版1と新版Private Dataset版1を追加する。
CPU/GPU・TPU Off/Internet Off/Private・固定image、各4時間、全4セル。
最初job01の保存版を独立回収・原票検査してから後続を最大2並列で開始する。
開始と回収はcontrollerが行う。実行中の重複Save/手動再開始は不要。

| Notebook | 新規slug | seed（両端を含む） | 試合数 |
|---|---|---|---:|
| [job01](job01.ipynb) | defence-ai227 | 26101210〜26101214 | 30 |
| [job02](job02.ipynb) | defence-ai228 | 26101215〜26101219 | 30 |
| [job03](job03.ipynb) | defence-ai229 | 26101220〜26101224 | 30 |
| [job04](job04.ipynb) | defence-ai230 | 26101225〜26101229 | 30 |
| [job05](job05.ipynb) | defence-ai231 | 26101230〜26101234 | 30 |
| [job06](job06.ipynb) | defence-ai232 | 26101235〜26101239 | 30 |
| [job07](job07.ipynb) | defence-ai233 | 26101240〜26101244 | 30 |
| [job08](job08.ipynb) | defence-ai234 | 26101245〜26101249 | 30 |
| [job09](job09.ipynb) | defence-ai235 | 26101250〜26101254 | 30 |
| [job10](job10.ipynb) | defence-ai236 | 26101255〜26101259 | 30 |
