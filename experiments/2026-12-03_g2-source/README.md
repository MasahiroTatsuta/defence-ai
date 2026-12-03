# G2H（守り役を高度12,000mに保つ）の実装と手元検査（2026-12-03、POST前）

[設計](../2026-12-03_g2-design/design.md) 2章の規則の実装。S3の実装（`experiments/2026-12-01_s3-source`、S3の提出ZIPと同じmembers）に、ひとつの規則「L1の守り役は自機MWSが無い間、高度12,000mを保つ」を足した。

- `helpers/g2_reference.py`：純粋な判定（mathのみ）。`decide_hold(own, nn_pitch, guard, own_mws, altitude, pitch_table)`：自機が守り役（L1の判定の guard）で自機MWSが無いときだけ、pitch をS3(a)と同じ指令（e＝12,000−高度：＞1,500m→+10°、＞250m→+5°、|e|≤250m→0°、≥−1,500m→−5°、それ未満→−10°）の `pitchTable` の番号にする。指令・番号・区切りの定数は `s3_reference` と同じ値（検査で乱数の高度3,000点余りと区切りの両側の一致を確認）。
- `helpers/s1_adapter.py`：S3(a)の後（N1の前）に `_guard_hold` を足した（pitchだけ）。守り役は `decision['l1']['guard']`（L1の記録が invalid なら None。L2の切り替え前は None）。旗 `GUARD_HOLD_ALTITUDE_M`（`g2_reference.HOLD_ALTITUDE_M` と一致しなければ評価の失敗として何も変えない。`GUARD_STATION` が偽でも失敗）。記録は `decision['g2']=dict(applied, nn_pitch, applied_pitch, guard, altitude, command_deg, reason)`。旗が無い・None ならS3のadapterと同じ行動・判断を返す。S3のadapterから消えた行は docstring の閉じ1行だけ（検査で確認）。
- `package.py` → 候補ZIP 2つ（Git対象外、SHAは `candidate_manifest.json`）：
  - **G2H**：土台S3G（S3の旗で `GUARD_AFTER_S` 0.0＝V2の腕S3G）＋守り役の高度保持。S3の提出ZIPと違うのは `s1_adapter.py`・`s1_arm.py`・`g2_reference.py`（追加）だけ。
  - **L1H**：土台L1（L1の候補ZIP＝Q1＋開始から守り役）＋守り役の高度保持。L1の候補ZIPと違うのは `s1_adapter.py`・`s1_arm.py` と、S3系統のadapterが読む `l2/e1/q2/s3_reference.py`（S3の提出ZIPと同一bytes、旗offで使わない）と `g2_reference.py`。
  - どちらを次の案にするかは、V2の判定から設計3章の規則で決める。
- `test_agent.py` → `local_checks.json`：下の「手元検査」。
- `verify/`・`test_verify.py` → `verify_checks.json`：Host検査器（下）。
- native互換性・性能は未確認（探索の先頭jobで確かめる）。

## 手元検査（`test_agent.py` → `local_checks.json`）
S3 adapter（S3 sourceの実bytes）の行動・判断に、検査内で独立に書いたG2Hの規則（守り役＝S1の突破役でなく残弾1以上の支援機のうち自軍護衛＋(40km,0)に水平距離で最も近い1機、同じ距離なら名前の順。切り替え時刻以降・自機MWSが無い行だけ pitch を保持の指令へ）を重ねた期待値と照合した。旗の組は3つ（G2H＝切り替え0秒、S3＋保持＝630秒、L1H＝Q1＋L1の旗でE1/Q2/S3はoff）。結果は `local_checks.json` を参照（README の数値は検査の完了後に追記）。

## Host検査器（`verify/`、`test_verify.py` → `verify_checks.json`、合格）
- `g2_verify.py`（新規）：g2 の記録を全行で g2_reference と照合し（守り役は l1 の記録、高度は記録した合法入力の自機の −z）、pitch を g2 の前の値へ戻した行を土台の検査へ渡す。S3系統は `s3_verify.check_match(·,'S3', switch_time=0.0)`、L1系統は `l1_verify.check_match(·,'L1')`。仕組みの確認の値（g2 の applied 行、その180秒以降の守り役の高度）と、土台の腕でも「守り役で自機MWSが無い行」の数と高度を返す。
- `l2_verify.py`・`s3_verify.py`：L2の切り替え時刻を引数にした（既定630秒）。ほかの検査器と判定モジュールはS3探索のhelpersと同一bytes（`l1_verify.py` はL1探索と同一）。
- 実記録での確認：
  - S3探索の先頭jobの12試合（S3・Q2の腕）で、引数にした `s3_verify` は元の `s3_verify`（別プロセス）と同じ結果。
  - V2の実記録の腕S3G 4試合（切り替え0秒）と腕L1 4試合が通る。元の630秒の検査器はS3Gを拒否する。土台の守り役で自機MWSが無い行は平均146行/試合（116〜177）、その180秒以降の高度の中央値2,497m。
  - その実記録へ独立のG2Hの規則を重ねた行（G2H・L1H）が通り、違反26種（守り役でない行・突破役・自機MWS中への適用、指令の番号・記録の食い違い、記録の欠け・土台への混入など）をすべて拒否する。
