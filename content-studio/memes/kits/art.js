// node kits/art.js: draws the pictures of all built-in kits again (needs Playwright)
const {chromium}=require('playwright'),fs=require('fs'),R=__dirname+'/../',draw=require('./draw.js');
const css=fs.readFileSync(R+'app/font.css','utf8'),K=JSON.parse(fs.readFileSync(R+'kits/kits.json')).filter(k=>k.sign!=='goose')   // the cartoon draws itself: python3 brands.py draw history;
(async()=>{const b=await chromium.launch();const shot=async(h,w,H,f,q)=>{const p=await b.newPage({viewport:{width:w,height:H}});await p.setContent(h);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:f,...(q?{type:'jpeg',quality:q}:{})});await p.close()};
await Promise.all(K.flatMap(k=>[shot(draw(k,'profile',css),800,800,`${R}kits/art/${k.id}-profile.png`),shot(draw(k,'banner',css),2560,1440,`${R}kits/art/${k.id}-banner.jpg`,90)]));
await b.close()})()
