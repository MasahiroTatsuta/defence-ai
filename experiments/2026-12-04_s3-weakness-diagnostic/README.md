# 2026-12-04 S3系統の公開での弱さの診断

S3（と同じ突破役の規則を持つ G2H）は手元の探索・追試を通ったが、公開の1秒ごとの相手には2勝14敗だった。
その負け方を手元の原票から機構まで調べ、G2H に載せる1因子の修正案と、手元で弱さを測る相手・判定への入れ方を提案する。
新しい対戦0、Kaggleへの通信・POST0、判定ではなく診断。結果は [result.md](result.md)。

## 再実行

中間データは `/private/tmp/claude-501/s/948434886420/scratchpad/s3weak/` に置く（消えていたら 1 から）。どれも `nice -n 10`、1プロセスで読む。

```bash
cd experiments/2026-12-04_s3-weakness-diagnostic
# 1. 原票を縮める（xz を1行ずつ読む）
nice -n 10 python3 -B extract.py v1 ../2026-12-03_v1-screen/runs
nice -n 10 python3 -B extract.py v2 ../2026-12-03_v2-screen/runs
nice -n 10 python3 -B extract.py s3x ../2026-12-01_s3-exploration/runs
nice -n 10 python3 -B extract.py s3c ../2026-12-02_s3-confirmation/runs
nice -n 10 python3 -B extract.py g2x ../2026-12-04_g2-exploration/runs
nice -n 10 python3 -B extract.py g2c ../2026-12-04_g2-confirmation/runs
nice -n 10 python3 -B extract.py zip7 ../2026-12-02_s3-zip7 ../2026-12-04_g2h-zip7 ../2026-11-30_q2-zip7
# 2. 集計
python3 -B public_alive.py
python3 -B losses.py v1 v2 zip7 g2x g2c s3x s3c
python3 -B episodes.py v1; python3 -B episodes.py v2; python3 -B episodes.py g2x g2c; python3 -B episodes.py s3x s3c
nice -n 10 python3 -B evasion_natural.py v1 v2 g2x g2c s3x s3c
nice -n 10 python3 -B approach.py v1 v2 g2x g2c s3x s3c > approach.out
nice -n 10 python3 -B chain.py v1 v2 g2x g2c s3x s3c
nice -n 10 python3 -B f1_projection.py v1 v2 g2x g2c s3x s3c > f1_projection.out
```

## 注意

- 1秒ごとの相手（BMF・BMR・BMA）の試合は step_count＝秒。こちらが全滅した後も試合は続くので、最後の行の時刻を試合の終わりにしない。
- 自機MWS中の上下・左右はNNのほぼ一様な乱択のまま（どの規則も差し替えない）なので、最初の行だけを使って自然の無作為化として読む。区間の平均を使うと、短い区間（落ちて終わる）ほど極端になる偏りが出る。
- 修正案は設計案で、判定式・seed・実装は未固定。
