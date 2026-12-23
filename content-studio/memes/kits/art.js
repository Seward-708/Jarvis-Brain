const {chromium}=require('playwright'),fs=require('fs'),R=__dirname+'/../';
const css=fs.readFileSync(R+'app/font.css','utf8'),K=JSON.parse(fs.readFileSync(R+'kits/kits.json')),I='#f4efe6';
const r=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join('');
// every sign: drawn in a box of 800, readable at 40 pixels
const SIGN={
 ring:c=>`<g fill="none" stroke-width="58"><path d="M388 163 A215 215 0 0 0 388 593" stroke="${c.right}"/><path d="M412 207 A215 215 0 0 1 412 637" stroke="${c.wrong}"/></g><circle cx="400" cy="400" r="28" fill="${I}"/>`,
 spring:c=>`<g fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="M210 190H590M210 610H590" stroke="${I}" stroke-width="46"/><path d="M300 250 L500 296 L300 342 L500 388 L300 434 L500 480 L300 526 L500 556" stroke="${c.right}" stroke-width="44"/></g>`,
 stone:c=>`<g fill="${c.gold}"><rect x="170" y="520" width="222" height="112" rx="10"/><rect x="408" y="520" width="222" height="112" rx="10"/></g><rect x="289" y="330" width="222" height="126" rx="10" fill="${c.right}"/><g fill="none" stroke="${I}" stroke-width="24" stroke-linejoin="round"><path d="M336 456V330L400 214L464 330V456"/><path d="M400 214V120"/></g>`,
 depth:c=>`<path d="M400 110V330" stroke="${I}" stroke-width="22"/>${r(3,i=>`<rect x="352" y="${140+i*62}" width="96" height="24" rx="12" fill="${c.right}"/>`)}<path d="M352 340H448L520 620H280Z" fill="${c.gold}"/><circle cx="400" cy="500" r="42" fill="${c.back[1]}"/><path d="M150 662H650" stroke="${c.right}" stroke-width="26" stroke-linecap="round"/>`,
 coins:c=>`<g fill="${c.right}">${[2,4,6].map((n,i)=>r(n,j=>`<rect x="${160+i*132}" y="${592-j*58}" width="114" height="46" rx="16"/>`)).join('')}</g><g fill="${c.wrong}"><rect x="556" y="592" width="114" height="46" rx="16"/><rect x="570" y="508" width="114" height="46" rx="16" transform="rotate(38 627 531)"/><rect x="560" y="398" width="114" height="46" rx="16" transform="rotate(68 617 421)"/></g>`};
const LINE={
 ring:c=>`<g stroke-width="7" stroke-linecap="round"><path d="M0 846H1272" stroke="${c.right}"/><path d="M1288 860H2560" stroke="${c.wrong}"/></g>`,
 spring:c=>`<path fill="none" stroke-width="7" stroke="${c.right}" d="M${Array.from({length:1281},(_,i)=>{const x=i*2,a=20*Math.exp(-(((x-1280)/560)**2));return x+' '+(852+a*Math.sin((x-1280)/15)).toFixed(1)}).join('L')}"/>`,
 stone:c=>{let x=-60,s='',i=0;while(x<2560){const w=150+56*(i*7%3);s+=`<rect x="${x}" y="842" width="${w-12}" height="20" rx="3" fill="${i%5==3?c.right:c.gold}"/>`;x+=w;i++}return s},
 depth:c=>`<path d="M0 852H2560" stroke="${c.right}" stroke-width="5"/>`+r(11,i=>`<circle cx="${1280+(i-5)*140}" cy="852" r="14" fill="${i==10?c.gold:c.right}"/>`),
 coins:c=>`<g fill="none" stroke-width="7" stroke-linejoin="round"><path stroke="${c.right}" d="M0 866L1620 838"/><path stroke="${c.wrong}" d="M1620 838L1660 880H2560"/></g>`};
const bg=c=>`radial-gradient(circle at 50% 44%,${c.back[0]} 0,${c.back[1]} 52%,${c.back[2]} 100%)`;
const page=(c,w,h,b)=>`<style>${css}*{box-sizing:border-box;margin:0}body{background:${c.back[2]};font-family:"Instrument Sans";color:${I}}.b{position:relative;overflow:hidden;width:${w}px;height:${h}px;background:${bg(c)}}svg{position:absolute;inset:0;width:100%;height:100%}</style><div class="b">${b}</div>`;
(async()=>{const b=await chromium.launch();const shot=async(h,w,H,f,q)=>{const p=await b.newPage({viewport:{width:w,height:H}});await p.setContent(h);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:f,...(q?{type:'jpeg',quality:q}:{})});await p.close()};
await Promise.all(K.map(async k=>{const c=k.colors,s=SIGN[k.sign](c);
 await shot(page(c,800,800,`<svg viewBox="0 0 800 800">${s}</svg>`),800,800,`${R}kits/art/${k.id}-profile.png`);
 await shot(page(c,2560,1440,`<svg viewBox="0 0 2560 1440">${[[-60,388,560],[2060,388,560]].map(([x,y,w])=>`<svg x="${x}" y="${y}" width="${w}" height="${w}" viewBox="0 0 800 800" opacity=".34">${s}</svg>`).join('')}${LINE[k.sign](c)}</svg><div style="position:absolute;left:507px;width:1546px;top:572px;text-align:center"><div style="font-size:146px;font-weight:700;letter-spacing:-.03em;line-height:1;white-space:nowrap">${k.name}</div><div style="font-size:46px;font-weight:500;margin-top:38px;opacity:.9">${k.line}</div></div>`),2560,1440,`${R}kits/art/${k.id}-banner.jpg`,90)}));
await b.close()})()
