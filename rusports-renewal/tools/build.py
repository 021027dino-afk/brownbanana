"""index.html + css + js + img 를 한 파일(dist/preview.html)로 묶습니다.
사용: python3 tools/build.py   (rusports-renewal 폴더에서 실행)"""
import base64, io, json, os, re, sys
LITE = "--lite" in sys.argv
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rd = lambda p: open(os.path.join(root, p), encoding="utf-8").read()
html = rd("index.html")
html = html.replace('<link rel="stylesheet" href="css/style.css">', "<style>\n" + rd("css/style.css") + "\n</style>")
imgs = {}
for f in sorted(os.listdir(os.path.join(root, "img"))):
    n, ext = os.path.splitext(f)
    mime = "image/webp" if ext == ".webp" else "image/png"
    raw = open(os.path.join(root, "img", f), "rb").read()
    if LITE and ext == ".webp":  # 가벼운 미리보기용: 폭을 줄이고 화질을 낮춤
        from PIL import Image
        im = Image.open(io.BytesIO(raw)); mw = 960 if n.startswith("hero") else 560
        if im.width > mw: im = im.resize((mw, round(im.height * mw / im.width)), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, "WEBP", quality=48, method=6); raw = b.getvalue()
    data = base64.b64encode(raw).decode()
    imgs[n] = f"data:{mime};base64,{data}"
html = html.replace('href="img/logo.png"', f'href="{imgs["logo"]}"').replace('src="img/logo.png"', f'src="{imgs["logo"]}"')
def inline(m):
    return "<script>\n" + rd(m.group(1)) + "\n</script>"

html = html.replace('<script src="js/data.js"></script>', "<script>window.IMGDATA=" + json.dumps(imgs) + ";</script>\n" + '<script src="js/data.js"></script>')
html = re.sub(r'<script src="(js/[a-z]+\.js)"></script>', inline, html)
os.makedirs(os.path.join(root, "dist"), exist_ok=True)
out = os.path.join(root, "dist", "preview-lite.html" if LITE else "preview.html")
open(out, "w", encoding="utf-8").write(html)
print(out, os.path.getsize(out) // 1024, "KB")
