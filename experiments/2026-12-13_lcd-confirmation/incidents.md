# LCD追試：途中の出来事

## 12/13 22:20〜12/14 00:05 JST 新しいPOSTが止まった（空き枠の数え方）

- SPR の試験の先頭job（`defence-ai-spx1`）の拒否された投稿の跡で、一覧の匿名行が5つになり、10 job の回収後（22:20 JST）に5枠すべて実行中と数えて止まった。この間に動いていた job は0。
- ユーザー確認「実行中0件」で addendum3（匿名行ちょうど5つは空き）を足し、controller を入れ直した（`live/state_before_restart_20261214.json`）。confirmation_10 を `defence-ai-ldy11` としてPOSTし受理（12/14 00:05 JST）。
- コード・seed・判定・条件は不変。詳細は [SPR の incidents](../2026-12-13_spr-screen/incidents.md)。
