# FR1（完全ルール化）の試作（2026-12-04、新しい対戦0・Kaggle通信0・POST0・未凍結）

週間リセット前の並列調査（ユーザー承認の4本並列）のC。G2Hを土台に、NNの出力を使わず全機・全次元を決定的な規則で決める候補FR1を設計・実装し、手元検査まで行った。
設計・根拠・危険は [design.md](design.md)。判定式・seedは固定していない。提出の選択は変えない。

## ファイル
| ファイル | 役割 |
|---|---|
| `source/helpers/fr1_reference.py` | FR1の判定（純粋、mathのみ） |
| `source/helpers/s1_adapter.py` | G2Hのadapter＋最後の段 `_full_rule`・旗 `FULL_RULE`／部分の旗4つ |
| `source/helpers/s1_arm.py` | G2Hの旗＋`FULL_RULE = True`・部分の旗（すべてTrue） |
| `package.py` | G2Hの提出ZIPから候補ZIPを作る（scratchpad） |
| `test_replay.py` | G2独立追試の原票（G2H腕）を元のG2H adapter とFR1 adapter（旗off／on）へ再生 |
| `test_units.py` | 判定の単体検査と、NNの行動に依らないことの検査 |
| `results/` | `replay.json`（再生のまとめ）・`replay_part*.json`・`units.json`・`candidate_manifest.json` |
| `common.py` | 共通の小道具（G2 sourceの写し） |

## 再現
```
nice -n 10 python3 -B test_replay.py --part 0 --parts 2 &   # 2プロセスまで
nice -n 10 python3 -B test_replay.py --part 1 --parts 2
python3 -B test_replay.py --merge 2
nice -n 10 python3 -B test_units.py
python3 -B package.py
```

## 結果
[result.md](result.md)。12/05 に再生（400試合・228,179行、旗offでG2Hと全行一致）・単体検査41項目・候補ZIPの作成まで合格。G2Hの護衛への初弾は、FR1が撃てるようになってから中央値3秒で出ており、FR1の主なねらいの効果は小さい見込みのため、いまは次のKaggleの実行に出さない。
