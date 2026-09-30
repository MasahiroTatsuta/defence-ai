"""import位置だけの候補と元試合の全経路一致。タイミング以外の差は許容しない。"""
import json
from pathlib import Path
from check_outputs import check_pair


def read(p):return json.loads(Path(p).read_text())


def check_full_replay(original,replay):
    original,replay=Path(original),Path(replay)
    assert check_pair(original,replay), '初期条件/乱数が不一致'
    a,b=(read(p/'trace_manifest.json') for p in (original,replay))
    assert a['completed'] and b['completed']
    # check_outputsで両原本からhashを再計算した後、全フレームの完全一致を要求する。
    assert {k:v for k,v in a.items() if k!='recording_seconds'}=={k:v for k,v in b.items() if k!='recording_seconds'}, '行動/機体/ミサイル/判断の経路が不一致'
    a,b=(read(p/'decision_manifest.json') for p in (original,replay))
    assert {k:v for k,v in a.items() if k not in ('recording_seconds','note')}=={k:v for k,v in b.items() if k not in ('recording_seconds','note')}, '方策/制御判断が不一致'
    a,b=(read(p/'0/validation_results.json') for p in (original,replay))
    keys=('own','status','win','loss','draw')
    assert {k:a[k] for k in keys}=={k:b[k] for k in keys}
    a,b=(next(iter(x['details'].values())) for x in (a,b))
    assert {k:v for k,v in a.items() if k!='finishedTime'}=={k:v for k,v in b.items() if k!='finishedTime'}, 'スコア/終了条件/試合結果が不一致'
    return dict(status='passed',full_trajectory_equal=True,policy_decisions_equal=True,results_equal=True,
        note='この固定カードの再現一致。未実行カードを含む方策同値性の保証ではない。')
