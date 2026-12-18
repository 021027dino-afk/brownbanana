import json,re,sys
c=json.load(open('content.json')); b=json.load(open('boards.json'))
icon=re.compile(r'(_c_01|kakao_talkchannel|sport\.inu_01|friendgf_sangdong\.png|gist_sport_001|modoo)')
slug={'toonabowling':'toona','thekbowling':'thek','friendsscreen-gmkia':'fsgm','friendsgolf_sangdong':'fasd','jd-golf':'jd','gd-golf':'gd','kia-gm':'kgm','kia-hs':'khs','kia-gj':'kgj','kia-gj-gdr':'gdr','gj-gist':'gist','gj-kh':'kh','inu-sports':'inu','dj-hds':'dj','hyundai-asan':'asan'}
gal={}
for k,v in c.items():
    if k.startswith('branch/'):
        s=slug[k.split('/')[1]]
        gal[s]=[u.replace('http://','https://') for u in v['imgs'] if not icon.search(u)]
maps={slug[k.split('/')[1]]:v['iframes'][0] for k,v in c.items() if k.startswith('branch/') and v['iframes']}
progimg={}
for k,v in c.items():
    if k.startswith('program/'): progimg[k.split('/')[1]]=v['imgs']
def fix(p):
    p=dict(p); p['imgs']=[u.replace('http://','https://') for u in p['imgs']]; return p
out="// 자동 생성: tools/gen.py (기존 사이트에서 수집한 갤러리·지도·게시판 데이터)\n"
out+="window.GALLERY="+json.dumps(gal,ensure_ascii=False)+";\n"
out+="window.MAPS="+json.dumps(maps,ensure_ascii=False)+";\n"
out+="window.PROGRAM_IMAGES="+json.dumps(progimg,ensure_ascii=False)+";\n"
out+="window.NOTICES="+json.dumps([fix(p) for p in b['board_huOW41']],ensure_ascii=False,indent=0)+";\n"
out+="window.WITHRU="+json.dumps([fix(p) for p in b['board_eSkR11']],ensure_ascii=False,indent=0)+";\n"
open(sys.argv[1],'w').write(out)
print({k:len(v) for k,v in gal.items()}, len(out)//1024,'KB')
