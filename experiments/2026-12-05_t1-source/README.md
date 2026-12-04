# T1（高い相手機が近い間だけ突破役を降ろす）の実装と手元検査

2026-12-05。設計は [V3設計の1章](../2026-12-05_v3-design/design.md)、根拠は [診断A](../2026-12-04_s3-weakness-diagnostic/result.md) です。
新しい対戦は0、POSTも0です。Kaggleでの動作（native）と性能は、まだ確かめていません。

## 中身

**T1 ＝ G2Hの提出ZIP（実ZIP7合格、SHA a5a5dace…）＋1因子（旗 `STRIKER_THREAT_DESCENT=True`）。**

- **当てる行：** S3(a)の高度保持が当たった行（介入中の突破役）だけです。
- **条件：** 相手護衛と識別できない航跡で、3次元距離80km以内・高度6,000m以上のものが1本でもあること。
- **指令：** 条件が成り立てば、pitch を高度6,000m保持の指令にします。降下の大きい側は −30° です。
- **変えないもの：** turn・target・射撃設定は変えません。
- **adapterの順：** S3(a) → **T1** → G2H。

## ファイル

| ファイル | 役割 |
|---|---|
| `helpers/t1_reference.py` | T1の純粋な判定（mathのみ）。`decide` が記録の dict を返す |
| `helpers/s1_adapter.py` | G2Hのadapterに、T1の段を S3(a) の後・G2H の前へ足したもの。G2Hから消えた行は docstring の閉じ1行だけ。旗が無ければ G2H と同じ |
| `helpers/*`（ほか） | G2Hの提出ZIPのmemberと同一bytes |
| `package.py` | G2Hの提出ZIPから `T1_candidate.zip` を作る。G2Hとの違いは `s1_adapter.py`・`s1_arm.py`（旗を足しただけ）・`t1_reference.py`（新規）だけ |
| `test_agent.py` → `local_checks.json` | adapterの手元検査 |
| `verify/t1_verify.py` | Hostの規則検査器。T1の記録を再計算して照合し、T1の前へ戻した行を `g2_verify` の G2H へ渡す |
| `test_verify.py` → `verify_checks.json` | 検査器の検査（実記録への当てはめ・違反の拒否・見込み） |

**候補ZIP：** `T1_candidate.zip`。SHA 3df26da3d56f7ab49adaebfcf8c956922dc4bd16f25dc6d6c2efd2cc212551b2、4,032,137 bytes、Git対象外です。SHAは `candidate_manifest.json` にあります。

## 手元検査の結果

**adapter（`local_checks.json`、status passed）**
- **規則との一致：** stubの場面24,528通りで、G2Hのadapterの出力に、独立に書いたT1の規則を重ねたものと一致しました。T1が当たったのは824通りで、指令5種（+10・+5・0・−5・−30°）がすべて出ます。
- **実R0のdeployを通した確認：** 1,728通りで一致しました。差し替え228件はすべて出力まで届きます。
- **変異の検出：** 11種をすべて検出しました（距離79/81km、高度5,900/6,100m、降下先7,000/5,000m、大きい降下−10°、護衛の特徴の航跡を数える、水平距離、最寄りの1本だけ、S3(a)の無い行にも当てる）。
- **旗off：** G2Hのadapterと6,528通りで、行動・判断とも完全一致しました。
- **失敗の切り分け：** 判定の例外、S3(a)の旗off、合法snapshotなしのとき、直前の行動のまま返すことを確かめました。
- **参照の単体検査：** 38項目に合格しました。importはmathだけで、track truth・IRSTの順序は参照していません。

**Hostの検査器（`verify_checks.json`、status passed）**
- **実記録への当てはめ：** G2追試の実記録（G2Hの腕）40試合・24,180行にT1を当てはめた行で合格しました。G2Hの部分の集計は、元の `g2_verify` と完全一致です。T1が当たった行は829です。
- **違反の拒否：** 13種をすべて拒否しました（S3(a)の無い行での降下、脅威の無い降下、降下の抜け、指令の誤り、脅威の数、pitchの食い違い、G2Hの入力がT1の出力でない、記録の欠落、S3(a)のpitchの食い違い、表の外、最寄り距離の改ざん、targetの変更、自機MWS中の降下）。
- **見込み**（判定には使いません）：V1のS3の腕の実記録へ当てはめると、T1が当たる行はBMR 58.9行/試合（最小31）、BMF 72.1行でした。G2追試の当てはめでは、HS3 27.3行、HK2 32.6行、B26 10.0行、A25 1.4行、対S3G 32.4行です。

## 主張しないこと

- **Kaggleでの動作と性能は未確認です。** 確かめるのはV3（[実行dir](../2026-12-05_v3-screen/README.md)）からです。
- **提出の候補ではありません。** 提出するには、探索・追試・実ZIP7が要ります。
