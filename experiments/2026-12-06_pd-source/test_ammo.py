"""Host検査器 pd_verify の「発射済みの数＝搭載の数−残弾」（Fighter の remMsls と、弾の hasLaunched）が、deploy の行で成り立つかを実記録で確かめる。新しい対戦0。
- 配布のシミュレータでは、武器の制御（WeaponController::control）が弾へ発射を送ると同時に remMsls を1減らし、弾は自分の control で hasLaunched を立てる
  （simulator/src/Fighter.cpp・Missile.cpp）。2つの control の順序に依存関係は無いので、1刻みずれる余地がある（ずれれば deploy の行で一致しない）。
- そこで、EVL探索のGブロックのL2の全試合で、陣営の合計の残弾の減り（deploy の時刻 a→b、味方が落ちた区間は除く）と、
  NNの入力 friend_missile（R0 の Agent が hasLaunched かつ isAlive の弾から作る）から数えた、発射時刻が [a, b) の弾の数を比べる。
  同じ発射時刻の弾の数は、1行の中で数えた最大（撃った機体の推定は使わない）。
- ずれがあれば「ちょうど b に発射した弾が、b の行の残弾の減りに入る」形で見える。その数も数える。
- NNの入力には生きている弾しか載らないので、撃ってから次の deploy までに消えた弾は見えない（残弾の減りが、見えた弾の数より多くなる）。
  これはずれではないので別に数え、少数であることだけを確かめる。見えた弾の数が残弾の減りより多い区間は、どちらの理由でも起きないので0であること。
出力 ammo_checks.json。"""
import glob,sys
from collections import Counter
from pathlib import Path
from common import HERE,save,sha
import test_verify as V


def main():
    matches=sorted(Path(p).parent for p in glob.glob(str(V.EVL/'runs/exploration_*_01/job01/recovered/files/*/matches/*_G_*_L2_normal/s1_legal.jsonl.xz')))
    assert len(matches)>=100,len(matches)
    c=Counter();bad=[]
    for m in matches:
        legal=V.rows_of(m/'s1_legal.jsonl.xz');actors={r['agent'] for r in legal}
        calls=V.calls_of(m/'calls.jsonl.xz',actors);k=Counter()
        team_ammo={};names={};launch=Counter()
        for r in legal:
            call=calls[r['agent']][k[r['agent']]];k[r['agent']]+=1
            entries,_=V.nn_entries(call);t=r['input']['t']
            if t not in team_ammo:
                team_ammo[t]=sum(f['ammo'] for f in r['input']['friends']);names[t]=sorted(f['name'] for f in r['input']['friends'])
            for L,n in Counter(round(t-e['ft'],3) for e in entries).items():launch[L]=max(launch[L],n)
        c['matches']+=1
        times=sorted(team_ammo)
        for a,b in zip(times,times[1:]):
            if names[a]!=names[b]:c['intervals_with_a_friendly_loss_skipped']+=1;continue
            drop=team_ammo[a]-team_ammo[b];n=sum(v for L,v in launch.items() if a<=L<b);at_b=sum(v for L,v in launch.items() if L==b)
            c['intervals']+=1;c['launches']+=n;c['launches_exactly_at_the_next_deploy']+=at_b
            if drop==n:c['equal']+=1
            else:
                key='drop_includes_the_launch_at_b' if at_b and drop==n+at_b else 'drop_exceeds_seen_launches' if drop>n else 'seen_launches_exceed_drop'
                c[key]+=1
                if len(bad)<10:bad.append(dict(match=m.name,a=a,b=b,drop=drop,launched=n,at_b=at_b,kind=key))
    ok=c['drop_includes_the_launch_at_b']==0 and c['seen_launches_exceed_drop']==0 and c['drop_exceeds_seen_launches']<=0.001*c['intervals'] and c['launches_exactly_at_the_next_deploy']>=100
    out=dict(status='passed' if ok else 'failed',counts=dict(c),examples=bad,
             note='team ammunition drop between consecutive deploys equals the number of team launches in [a, b) read from the NN friend_missile input; a one-step lag between remMsls and hasLaunched would show as a launch at b counted in the drop',
             source='EVL exploration G block L2 matches',files_sha256={n:sha(HERE/n) for n in ('test_ammo.py','test_verify.py')})
    save(HERE/'ammo_checks.json',out);print(out['status'],dict(c),bad[:3])
    assert out['status']=='passed'


if __name__=='__main__':main()
