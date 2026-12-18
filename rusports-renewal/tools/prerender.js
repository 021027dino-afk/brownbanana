// 첫 화면(홈)을 미리 그려 넣어, 스크립트가 막힌 뷰어에서도 내용이 보이게 합니다.
const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const f = process.argv[2]; const b = await chromium.launch(); const pg = await b.newPage();
  await pg.goto('file://' + f, { waitUntil: 'load' }); await pg.waitForTimeout(500);
  const html = await pg.evaluate(() => {
    const view = document.querySelector('#view').innerHTML, gnb = document.querySelector('#gnb').innerHTML,
      fmap = document.querySelector('#fmap').innerHTML, finfo = document.querySelector('#finfo').innerHTML;
    const strip = s => s.replace(/src="data:image\/webp;base64,[^"]*"/g, "src=\"data:image/gif;base64,R0lGODlhAQABAAAAACw=\"");
    return { view: strip(view), gnb, fmap, finfo };
  });
  let src = fs.readFileSync(f, 'utf8');
  const put = (id, tag, inner) => { const a = `id="${id}"`; const i = src.indexOf(a); const j = src.indexOf('>', i) + 1; const k = src.indexOf(`</${tag}>`, j); src = src.slice(0, j) + inner + src.slice(k); };
  put('view', 'main', html.view); put('gnb', 'nav', html.gnb); put('fmap', 'div', html.fmap); put('finfo', 'div', html.finfo);
  fs.writeFileSync(f, src); await b.close(); console.log('prerendered', (src.length / 1024 | 0) + 'KB');
})();
