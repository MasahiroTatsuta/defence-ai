"""準備Source用の保存4セルpreview。起動拒否を含め、公開/POSTはしない。"""
import ast,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def read(p):return json.loads(p.read_bytes())
def build():
    tree=ast.parse((ROOT/'experiments/2026-10-29_o1-main/build.py').read_text());cells={}
    for n in tree.body:
        if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id in ('FIRST','SECOND','THIRD','FOURTH') for x in n.targets):
            cells[n.targets[0].id]=ast.literal_eval(n.value)
    spec=dict(mode='smoke',run_name='o1_raw_smoke_PREVIEW',lease_seconds=3600,launch_allowed=False,
        initial_zip_sha256='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13',
        initial_weight_sha256='c4bf2f5d791814fd50f697bad49e3bee3588fcfd690ae33cfa547533d6de6b14')
    first=cells['FIRST'].replace('o1_learning_sources.zip','o1_raw_learning_sources.zip')
    guard="if SPEC['launch_allowed'] is not True:raise RuntimeError('準備preview: 予算承認・seed監査・Source昇格前は起動不可')\n"
    sources=['SPEC='+repr(spec)+'\nREFERENCE='+repr(read(HERE/'source_reference.json'))+'\nBOOTSTRAP='+repr((ROOT/'kaggle_nb/shared_source.py').read_text())+'\n'+guard+first]+[cells[n] for n in ('SECOND','THIRD','FOURTH')]
    for s in sources:ast.parse(s,feature_version=(3,10))
    nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id='raw-'+str(i),metadata={},source=s,execution_count=None,outputs=[]) for i,s in enumerate(sources)])
    path=HERE/'smoke_preview.ipynb'
    if path.exists():raise FileExistsError('preview上書き禁止')
    path.write_text(json.dumps(nb,ensure_ascii=False,indent=2)+'\n')
    print('起動拒否付き4セルpreview作成、公開/POSTなし')
if __name__=='__main__':build()
