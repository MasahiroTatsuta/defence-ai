"""専用起動器の凍結カード。ここには実行・POST機能を持たせない。"""
import copy,json
from pathlib import Path

H=Path(__file__).resolve().parent

def cards():
    result=[]
    for label,offset in (('Ctrain',0),('Pmix',0),('Pmix-route0',0),('Pmix-route4',4)):
        arm='Ctrain' if label=='Ctrain' else 'Pmix'
        mode='smoke' if label in ('Ctrain','Pmix') else 'route'
        config=H/'candidate'/('smoke' if mode=='smoke' else 'route')/(arm if mode=='smoke' else 'Pmix'+str(offset))/'config.json'
        c=json.loads(config.read_text());pool=c['pool']
        if pool['arm']!=arm or pool['mode']!='smoke' or pool['max_issued']!=4 or pool.get('route_index_offset',0)!=offset:
            raise ValueError('config differs from frozen card')
        expected_seed=27810000 if mode=='smoke' else 27810004
        if pool['seed']!=expected_seed or c['match_maker_args']['pool']!=pool or c['match_maker_args']['seed']!=expected_seed:
            raise ValueError('seed binding differs')
        result.append({'card':label,'execution_arm':arm,'mode':mode,'route_offset':offset,'seed_base':expected_seed,
                       'scenario_seeds':[expected_seed+offset+i for i in range(4)],
                       'teacher_arm':'Ctrain','minimum_real_updates':32,'completed_matches':4,
                       'config':str(config.relative_to(H)),'performance_samples_added':0})
    return result

if __name__=='__main__':print(json.dumps(cards(),indent=2))
