import json,statistics as st,collections
M=json.load(open('matches.json'))
def qs(x):
    x=sorted(v for v in x if v is not None)
    if not x:return None
    return [round(x[int(p*(len(x)-1))]) for p in (.1,.25,.5,.75,.9)],len(x)
for var in ('R0','S1a'):
    mm=[m for m in M if m['variant']==var]
    print('==',var)
    for t in ('60','120','180','240','300','360','420','480'):
        xs=[m['rank0_prof'][t][0] for m in mm if t in m['rank0_prof']];al=[m['rank0_prof'][t][1] for m in mm if t in m['rank0_prof']];sp=[m['rank0_prof'][t][2] for m in mm if t in m['rank0_prof']]
        print(' t',t,'n',len(xs),'x km',[round(v/1000) for v in qs(xs)[0]],'alt',qs(al)[0],'spd',qs(sp)[0])
    wins=[m for m in mm if m['S']>.5]
    # shots within 80km of escort: distance distribution, and last shot before end
    d_all=[s[2] for m in wins for s in m['shots'] if s[2] is not None and s[2]<120000]
    print(' win: shots with known escort dist<120km: dist q',qs(d_all))
    lastgap=[];lastd=[];lastalt=[];lastspd=[];nclose=[];firstclose_t=[];firstclose_d=[];f2end=[]
    for m in wins:
        cs=[s for s in m['shots'] if s[2] is not None and s[2]<100000]
        nclose.append(len(cs))
        if cs:
            s=cs[-1];lastgap.append(m['t_end']-s[0]);lastd.append(s[2]);lastalt.append(s[3]);lastspd.append(s[4])
            f=cs[0];firstclose_t.append(f[0]);firstclose_d.append(f[2]);f2end.append(m['t_end']-f[0])
    print(' win: n shots<100km of escort per match',qs(nclose),' matches with none',sum(1 for n in nclose if n==0))
    print(' win: first close shot t',qs(firstclose_t),'dist',qs(firstclose_d),'first->end',qs(f2end))
    print(' win: last close shot gap to end',qs(lastgap),'dist',qs(lastd),'alt',qs(lastalt),'spd',qs(lastspd))
    print(' win: reach100',qs([m['reach']['100'] for m in wins]),'reach60',qs([m['reach']['60'] for m in wins]),'reach40',qs([m['reach']['40'] for m in wins]),'t_end',qs([m['t_end'] for m in wins]))
    print(' win: end-reach60',qs([m['t_end']-m['reach']['60'] for m in wins if m['reach']['60']]),'end-reach40',qs([m['t_end']-m['reach']['40'] for m in wins if m['reach']['40']]))
    print(' rank0 death: wins',sum(m['rank0_death'] is not None for m in wins),'/',len(wins),' losses',sum(m['rank0_death'] is not None for m in mm if m['S']<.5),'/',sum(1 for m in mm if m['S']<.5))
    # who shot the last close shot: rank
    print(' win: rank of last close shooter',collections.Counter(s[1] for m in wins for s in [([x for x in m['shots'] if x[2] is not None and x[2]<100000] or [None])[-1]] if s))
