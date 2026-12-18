import sys,re,html,subprocess,json
def get(u): return subprocess.run(["curl","-sSL","-A","Mozilla/5.0",u],capture_output=True).stdout.decode('utf-8','ignore')
out={}
for mid,pages in (("board_huOW41",4),("board_eSkR11",2)):
    srls=[]
    for p in range(1,pages+1):
        s=get(f"https://www.rusports.kr/wp-board/index.php?mid={mid}&page={p}")
        for x in re.findall(r"document_srl=(\d+)",s):
            if x not in srls: srls.append(x)
    posts=[]
    for d in srls:
        s=get(f"https://www.rusports.kr/wp-board/index.php?document_srl={d}")
        t=re.search(r"<title>(.*?)</title>",s,re.S); title=html.unescape(t.group(1)).split(' - ',1)[-1].strip() if t else ''
        date=(re.findall(r"(20\d\d\.\d\d\.\d\d)",s) or [''])[0]
        m=re.search(r'(?is)<div class="rd_body[^>]*>(.*?)<div class="rd_ft',s)
        b=m.group(1) if m else ''
        imgs=[i for i in re.findall(r'<img[^>]+src="([^"]+)"',b) if not i.endswith('.gif')]
        imgs=[i if i.startswith('http') else 'https://www.rusports.kr'+('' if i.startswith('/') else '/wp-board/')+i.lstrip('./') for i in imgs]
        b=re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>","",b)
        b=re.sub(r"(?i)<br\s*/?>|</p>|</div>","\n",b)
        txt=html.unescape(re.sub(r"<[^>]+>","",b))
        txt=re.sub(r"[ \t\u00a0\ufeff]+"," ",txt); txt=re.sub(r"\n\s*\n+","\n",txt).strip()
        txt=re.sub(r"\n?TAG •.*$","",txt,flags=re.S).strip()
        posts.append(dict(id=d,title=title,date=date,body=txt,imgs=imgs))
    out[mid]=posts
json.dump(out,open(sys.argv[1],'w'),ensure_ascii=False,indent=1)
for k,v in out.items():
    print(k,len(v))
    for p in v: print(' ',p['id'],p['date'],p['title'][:50],'| imgs',len(p['imgs']),'| body',len(p['body']))
