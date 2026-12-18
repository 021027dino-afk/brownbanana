import sys,re,html,subprocess,os,json
out=sys.argv[1]
urls=["company/about-ru","company/history","company/group","company/partner","branch","community/notice","community/withru","sitemap",
"program/ot","program/pt","program/group-pt","program/rehabilitation","program/swim","program/golf","program/gx","program/spinning","program/sqs",
"branch/toonabowling","branch/thekbowling","branch/friendsscreen-gmkia","branch/friendsgolf_sangdong","branch/jd-golf","branch/gd-golf","branch/kia-gm","branch/kia-hs","branch/kia-gj","branch/kia-gj-gdr","branch/gj-gist","branch/gj-kh","branch/inu-sports","branch/dj-hds","branch/hyundai-asan"]
res={}
for u in urls:
    raw=subprocess.run(["curl","-sSL","-A","Mozilla/5.0","https://www.rusports.kr/%s/"%u],capture_output=True).stdout.decode('utf-8','ignore')
    open(os.path.join(out,u.replace('/','_')+'.html'),'w').write(raw)
    s=re.sub(r"(?is)<(script|style|nav|header)[^>]*>.*?</\1>","",raw)
    imgs=[i for i in re.findall(r'<img[^>]+src=["\']([^"\']+)',s) if 'uploads' in i]
    ifr=re.findall(r'<iframe[^>]+src=["\']([^"\']+)',raw)
    ext=[h for h in re.findall(r'href=["\']([^"\']+)',s) if 'rusports.kr' not in h and h.startswith('http')]
    t=html.unescape(re.sub(r"<[^>]+>"," ",s)); t=re.sub(r"\s+"," ",t)
    i=t.find(" Sitemap "); t=t[i+9:] if i>=0 else t
    j=t.find("주식회사 알유스포츠"); t=t[:j] if j>0 else t
    res[u]=dict(text=t.strip(),imgs=sorted(set(imgs)),iframes=ifr,ext=sorted(set(ext)))
json.dump(res,open(os.path.join(out,'..','content.json'),'w'),ensure_ascii=False,indent=1)
for u,v in res.items():
    print("=====",u); print(v['text'][:3500]); print("IMGS",v['imgs'][:20]); print("IFR",v['iframes']); print("EXT",v['ext'][:10])
