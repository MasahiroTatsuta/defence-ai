# HG 設計の根拠（新しい対戦0、既存記録の再集計）

記録：E2L・EVL・RCL探索のGブロックのL2の腕の合法記録 `s1_legal.jsonl.xz`（880試合）。

| スクリプト | 出力 | 内容 |
|---|---|---|
| `hg_trigger_l2.py` | `hg_trigger_l2.out`（1試合1行は `hg_trigger_l2.jsonl`） | 規則の参照実装 `hg_reference.step` を各行へ順に当てた引き金の割合・時刻、負けの試合で引き金から終わりまでの時間、引き金の時点の守り役の候補の位置、高度保持が当たる行の見込み（design.md 0〜2章・3章の見込み） |
| `trigger3.py`・`sum3.py` | `trigger3.out` | 「高く速い航跡」に、自軍護衛からの距離・x座標・接近速度を足した候補（BMR でも約9割で立つ） |
| `trigger4.py`・`sum4.py`・`sum4_low.py` | `trigger4.out`・`trigger4_low.out` | 同時に見える高い航跡の数・低い航跡の有無を足した候補（低い航跡2つ・300秒までで BMR 20%） |
| `trigger5.py` | `trigger5.out` | 自軍護衛への最接近距離・狙いの角度（BMR の戦闘機もこちらの護衛へ向かうので分けられない） |

`trigger3〜5` の1試合1行の出力（数MB）は Git に入れていない（スクリプトで作り直せる）。`trigger4` と `trigger3` は時刻ごとに全機の行の最大を取った近似で、`hg_trigger_l2.py` は行ごとの正確な規則。
