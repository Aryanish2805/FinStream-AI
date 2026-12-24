"""Export model paths for the portable JavaScript scorer."""
import gzip,json,math
from pathlib import Path
from risk import Engine

def export():
    engine=Engine()
    cfg=json.loads(engine.model.save_config())['learner']['learner_model_param']
    p=float(cfg['base_score'].strip('[]'))
    bias=math.log(p/(1-p))
    leaves=[]
    def visit(n,path):
        if 'leaf' in n:
            leaves.append([n['leaf'],path])
            return
        for child in n['children']:
            visit(child,path+[[int(n['split'][1:]),n['split_condition'],child['nodeid']==n['yes'],child['cover']/n['cover']]])
    for tree in engine.model.get_dump(dump_format='json',with_stats=True):
        visit(json.loads(tree),[])
    def length(n):
        return 0 if n<=1 else 1 if n==2 else 2*(math.log(n-1)+0.5772156649015329)-2*(n-1)/n
    trees=[]
    for est in engine.detector.estimators_:
        t=est.tree_
        trees.append([[int(f),float(x),int(l),int(r)] if l>=0 else [length(n)]
                      for f,x,l,r,n in zip(t.feature,t.threshold,t.children_left,t.children_right,t.n_node_samples)])
    obj=dict(info=engine.info,bias=bias,leaves=leaves,trees=trees,norm=length(engine.detector.max_samples_))
    Path('cloud/model.gz').write_bytes(gzip.compress(json.dumps(obj,separators=(',',':')).encode(),mtime=0))

if __name__=='__main__':
    export()
