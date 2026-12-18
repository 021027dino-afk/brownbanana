const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const out = process.argv[2], file = 'file://' + process.argv[3];
  const shot = async (name, hash, vp, opts = {}) => {
    const pg = await b.newPage({ viewport: vp, deviceScaleFactor: opts.dsf || 1 });
    await pg.goto(file + (hash ? '#' + hash : ''), { waitUntil: 'load' }); await pg.waitForTimeout(700);
    await pg.evaluate(() => { const g = document.querySelector('#galsec'); if (g) g.hidden = true; const m = document.querySelector('iframe.map'); if (m) m.closest('section') && m.previousElementSibling.remove(), m.remove(); });
    if (opts.before) await opts.before(pg);
    await pg.screenshot({ path: `${out}/${name}.png`, fullPage: !!opts.full }); await pg.close();
  };
  const D = { width: 1366, height: 860 }, M = { width: 390, height: 844 };
  await shot('01-메인-PC-첫화면', '', D, { dsf: 2 });
  await shot('02-메인-PC-전체', '', D, { full: true });
  await shot('03-메인-모바일', '', M, { dsf: 2 });
  await shot('04-모바일-메뉴', '', M, { dsf: 2, before: async pg => { await pg.click('#burger'); await pg.waitForTimeout(200); } });
  await shot('05-지점안내-지점찾기', 'branches', D, { full: true });
  await shot('06-지점상세-기아광주점', 'branch-kgj', D, { full: true });
  await shot('07-지점상세-모바일', 'branch-kgm', M, { full: true });
  await shot('08-프로그램-PT', 'program-pt', D, { full: true });
  await shot('09-RU소개', 'about', D, { full: true });
  await shot('10-연혁', 'history', D, { dsf: 2 });
  await shot('11-조직도', 'organization', D, { full: true });
  await shot('12-공지사항', 'notice', D, { full: true });
  await shot('13-공지-상세', 'notice-8305', D, { full: true });
  await b.close();
})();
