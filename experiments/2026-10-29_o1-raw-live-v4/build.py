"""承認/新seed束縛済みSourceと初回疎通の保存4セル。"""
import ast,base64
from common import HERE,ROOT,read,save

def assignments(path,names):
    t=ast.parse(path.read_text());return {n.targets[0].id:ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in names}

def notebook(kind,dest,spec):
    ref=read(HERE/'source_reference.json');bootstrap=(ROOT/'kaggle_nb/shared_source.py').read_text()
    if kind=='sources':
        cells=assignments(ROOT/'experiments/2026-10-27_o1-generator-native/build.py',{'PUB_CELLS'})['PUB_CELLS']
        cells=[s.replace('o1_generator_shared_sources','o1_raw_learning_shared_sources').replace('shared_generator_sources.zip','o1_raw_learning_sources.zip') for s in cells]
        cells[0]='PAYLOAD='+repr(base64.b64encode((HERE/'bundles/o1_raw_learning_sources.zip').read_bytes()).decode())+'\nREFERENCE='+repr(ref)+'\nBOOTSTRAP='+repr(bootstrap)+'\n'+cells[0]
    else:
        values=assignments(ROOT/'experiments/2026-10-29_o1-main/build.py',{'FIRST','SECOND','THIRD','FOURTH'})
        first=values['FIRST'].replace('o1_learning_sources.zip','o1_raw_learning_sources.zip')
        first+="\nwrite(OUT/'host_gpu_reservation.json',SPEC['gpu_reservation'])\n"
        second=values['SECOND'].replace('(900 if SPEC[\'mode\']==\'main\' else 1500)','900')
        # Smoke: setup900 + env300, 両群selftest120/train600/fixed600, CPU300。
        second=second.replace("(900 if SPEC['mode']=='main' else 1500)", '900')
        cells=['SPEC='+repr(spec)+'\nREFERENCE='+repr(ref)+'\nBOOTSTRAP='+repr(bootstrap)+'\n'+first,second,values['THIRD'],values['FOURTH']]
    for s in cells:ast.parse(s,feature_version=(3,10))
    save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id='raw-live-'+str(i),metadata={},source=s,execution_count=None,outputs=[]) for i,s in enumerate(cells)]))
