const { chromium } = require('playwright');
const fs=require('fs'); const path=require('path');
(async()=>{
  const dir=process.argv[2]; const out=process.argv[3]; fs.mkdirSync(out,{recursive:true});
  const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1024,height:1536},deviceScaleFactor:1});
  for(const f of fs.readdirSync(dir).filter(f=>f.endsWith('.svg'))){
    const s=fs.readFileSync(path.join(dir,f),'utf8');
    await p.setContent(`<html><body style="margin:0;background:transparent">${s}</body></html>`);
    await p.screenshot({path:path.join(out,f.replace('.svg','.png')),omitBackground:true,clip:{x:0,y:0,width:1024,height:1536}});
  }
  await b.close();
})();
