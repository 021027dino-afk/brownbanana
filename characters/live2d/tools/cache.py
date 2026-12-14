import sys, json, pickle
sys.path.insert(0,'/tmp/scripts')
import l2d
OV=json.load(open('/tmp/scripts/l2d_overrides.json'))
for i in map(int,sys.argv[1:]):
    a,res,info=l2d.run(i,OV.get(str(i),{}))
    pickle.dump((a,res,info),open(f'/tmp/l2d/cache/{i:02d}.pkl','wb'))
    print(i,flush=True)
