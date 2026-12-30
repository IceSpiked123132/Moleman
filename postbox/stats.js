// The Benefactor's counter: the private dashboard at /stats (Ops). A plain page that asks for the token, then reads
// /runner/visits. The token lives in memory only, until the tab closes. No third-party scripts, nothing stored; the
// pictures and fonts are inside the page (stats_art.js, made by tools/make_stats_art.py).
// The street is drawn with one rabbit per visitor of today; below it the page digs down through the soil layers.
// SCRIPT is String.raw: no backticks and no ${ in it.
import { STREET, SPRITES, PIXEL, TEXT, BOLD } from "./stats_art.js";

const CSS = `
@font-face{font-family:Pixel;src:url(data:font/woff2;base64,${PIXEL}) format("woff2")}
@font-face{font-family:Text;src:url(data:font/woff2;base64,${TEXT}) format("woff2")}
@font-face{font-family:Text;font-weight:700;src:url(data:font/woff2;base64,${BOLD}) format("woff2")}
:root{--ink:#1b1423;--night:#2a2338;--stone:#5a5672;--paper:#f4ecd6;--light:#fffaea;--clay:#5e3a2e;--loam:#8c5234;--sand:#e6b876;--lamp:#ffe48f;--gold:#f0b13b;--berry:#a8384a;
--people:#2c5cb0;--loads:#b96a30;--unsplit:#b3a184;--track:#e4d8b8;--t1:#86ab4e;--t2:#5f9147;--t3:#3e6a3e;--t4:#22432b;
--px:0 -3px 0 0 var(--ink),0 3px 0 0 var(--ink),-3px 0 0 0 var(--ink),3px 0 0 0 var(--ink)}
*{box-sizing:border-box}[hidden]{display:none!important}
html{background:#53739f}
body{margin:0;display:flex;flex-direction:column;font:16px/1.4 Text,system-ui,sans-serif;color:var(--ink);background:var(--night);min-height:100vh;overflow-x:hidden}
h1,h2,.pix{font-family:Pixel,monospace;font-weight:400;font-variant-ligatures:none;margin:0}
canvas{image-rendering:pixelated;display:block}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.wrap{width:min(1240px,100%);margin:0 auto;padding:0 24px}
:focus-visible{outline:3px solid var(--lamp);outline-offset:3px}
.card :focus-visible{outline-color:var(--people)}
/* the street */
.street{position:relative;overflow:hidden}
.street canvas{position:absolute;left:0;top:0}
.street .wrap{position:relative;display:flex;gap:16px;align-items:flex-start;justify-content:space-between;padding-top:22px}
h1{font-size:38px;line-height:1.05;color:var(--paper);text-shadow:0 3px 0 var(--ink),3px 0 0 var(--ink),-3px 0 0 var(--ink),0 -3px 0 var(--ink),3px 3px 0 var(--ink),-3px 3px 0 var(--ink),3px -3px 0 var(--ink),-3px -3px 0 var(--ink),0 6px 0 var(--ink)}
.bubble{position:absolute;width:max-content;max-width:min(250px,64vw);text-wrap:balance;background:var(--light);padding:8px 12px;box-shadow:var(--px);font-size:15px;line-height:1.3}
.bubble::after{content:"";position:absolute;right:36px;top:100%;width:9px;height:9px;background:var(--light);box-shadow:-3px 0 0 var(--ink),3px 0 0 var(--ink),0 3px 0 var(--ink)}
.range{display:flex;box-shadow:var(--px);background:var(--ink);gap:3px}
.range button{font:700 15px/1 Text,sans-serif;border:0;margin:0;padding:12px 16px;min-height:44px;background:var(--sand);color:var(--ink);cursor:pointer;box-shadow:inset 0 3px 0 var(--lamp),inset 0 -3px 0 var(--loads)}
.range button:hover{background:var(--lamp)}
.range button[aria-pressed=true]{background:var(--clay);color:var(--paper);box-shadow:inset 0 3px 0 var(--ink)}
/* the soil */
.soil{position:relative;overflow:hidden;flex:1}
.soil>canvas{position:absolute;left:0;top:0}
.soil>.wrap{position:relative;padding-top:30px;padding-bottom:60px}
#out{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:26px;transition:opacity .15s}
#out.wait{opacity:.55}
.card{position:relative;margin:3px;background:var(--paper);padding:18px 20px 20px;box-shadow:var(--px),inset 0 3px 0 var(--light),0 9px 0 0 rgba(27,20,35,.38);min-width:0}
.stack{display:flex;flex-direction:column;gap:26px;min-width:0}.stack .card:last-child{flex:1}
.s3{grid-column:span 3}.s4{grid-column:span 4}.s8{grid-column:span 8}.s12{grid-column:span 12}
.card h2{display:flex;align-items:center;gap:10px;font-size:22px;line-height:1.1;margin-bottom:4px}
.card h2 canvas{width:22px;height:22px;flex:none}
.sub{margin:0 0 14px;color:var(--stone);font-size:14px}
.book{border:9px solid var(--clay);box-shadow:var(--px),inset 0 0 0 3px var(--ink),0 9px 0 0 rgba(27,20,35,.38)}
/* headline numbers */
.kpi{display:grid;grid-template-columns:auto 1fr;column-gap:14px;align-items:center;padding:16px 18px}
.kpi .ic{width:58px;height:58px;display:grid;place-items:center;background:var(--sand);box-shadow:inset 0 3px 0 var(--lamp),inset 0 -3px 0 var(--loads)}
.kpi .ic canvas{width:33px;height:33px}
.kpi h2{font:400 15px/1.2 Text,sans-serif;color:var(--stone);margin:0;display:block}
.kpi b{display:block;font-size:42px;line-height:1.05;letter-spacing:-.5px}
.kpi p{grid-column:1/-1;margin:10px 0 0;padding-top:9px;border-top:3px solid var(--track);font-size:14px;color:var(--stone)}
/* the chart */
.key{display:flex;flex-wrap:wrap;gap:4px 18px;margin:0 0 8px;padding:0;list-style:none;font-size:14px}
.key li{display:flex;align-items:center;gap:7px}.key i{width:12px;height:12px;flex:none}
.plot{position:relative}.plot svg{display:block;width:100%;overflow:visible;touch-action:pan-y}
.plot text{font:13px Text,sans-serif;fill:var(--stone);font-variant-numeric:tabular-nums}.plot text.hi{font-weight:700;fill:var(--ink)}
.tip{position:absolute;z-index:3;top:0;pointer-events:none;background:var(--ink);color:var(--paper);padding:9px 12px;font-size:14px;line-height:1.45;white-space:nowrap}
.tip div{display:flex;align-items:center;gap:8px}.tip i{width:12px;height:3px}.tip b{font-size:16px}.tip .d{color:var(--sand)}
.note{margin:12px 0 0;font-size:13px;color:var(--stone)}
/* rows with a bar */
.rows{list-style:none;margin:0;padding:0;display:grid;gap:11px}
.rows li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:5px 10px;align-items:baseline}
.rows li.ic{align-items:center}.rows b{font-variant-numeric:tabular-nums}.rows .nm{overflow-wrap:anywhere;display:flex;gap:9px;align-items:center}
.rows .nm canvas{width:22px;height:22px;flex:none}
.rows .sh{color:var(--stone);font-size:14px;font-weight:400;margin-left:8px;display:inline-block;min-width:34px;text-align:right}
.bar{grid-column:1/-1;height:10px;background:var(--track)}.bar i{display:block;height:100%;min-width:3px;background:var(--loads)}.bar i.z{min-width:0}
.ppl .bar i{background:var(--people)}
details summary{cursor:pointer;color:var(--people);font-weight:700;font-size:14px;padding:6px 0;width:max-content;max-width:100%}
.rows+details{margin-top:8px}details .rows{margin-top:8px}
h3{font:700 15px/1.3 Text,sans-serif;margin:20px 0 8px;padding-top:14px;border-top:3px solid var(--track)}
/* how long they stay */
.split{display:flex;gap:2px;height:28px;margin:4px 0 16px}.split i{font:700 14px/28px Text,sans-serif;padding-left:7px;color:#fff;overflow:hidden;min-width:3px}
.split i:first-child{color:var(--ink)}
.split i.n{padding:0}
.lens li{grid-template-columns:auto minmax(0,1fr) auto}.lens .sw{width:12px;height:12px;align-self:center}
/* deep down */
.deep{background:var(--night);color:var(--paper);box-shadow:var(--px),inset 0 3px 0 #3b3552,0 9px 0 0 rgba(27,20,35,.38);display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) minmax(0,1fr);gap:14px 30px;align-items:center}
.deep .sub{color:#b9b5c9;margin:0}.deep div>b{display:block;font-size:34px;line-height:1.1}.deep div>span{font-size:14px;color:#b9b5c9}
.tbl{overflow:auto;max-height:420px;margin-top:8px}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{padding:6px 12px 6px 0;text-align:right;border-bottom:1px solid var(--track);white-space:nowrap}th:first-child,td:first-child{text-align:left}
thead th{position:sticky;top:0;background:var(--paper);color:var(--stone)}tbody th{font-weight:400}
.foot{display:flex;flex-wrap:wrap;gap:12px 18px;align-items:center;margin:26px 3px 0;color:var(--paper);font-size:14px}.foot p{margin:0;flex:1 1 340px;max-width:75ch;background:var(--night);padding:10px 14px}
.btn{font:700 15px/1 Text,sans-serif;min-height:44px;padding:12px 18px;border:0;background:var(--sand);color:var(--ink);cursor:pointer;box-shadow:var(--px),inset 0 3px 0 var(--lamp),inset 0 -3px 0 var(--loads)}.btn:hover{background:var(--lamp)}
/* the door */
.door{max-width:430px;margin:10px auto 60px;padding:24px}.door h2{font-size:26px}.door form{display:flex;gap:12px;margin-top:4px}
.door input{font:inherit;flex:1;min-width:0;min-height:44px;padding:8px 12px;border:3px solid var(--ink);border-radius:0;background:var(--light);color:var(--ink)}
#say{margin:12px 0 0;min-height:1.4em;color:var(--berry);font-weight:700}#err{margin:0 3px 20px;background:var(--berry);color:#fff;padding:10px 14px;font-weight:700}
@media(max-width:1000px){.s3{grid-column:span 6}.s4,.s8{grid-column:span 12}#out .half{grid-column:span 6}}
@media(min-width:641px) and (max-width:1000px){.stack{flex-direction:row}.stack .card{flex:1 1 0}}
@media(max-width:640px){.wrap{padding:0 12px}#out{gap:18px 12px}#out .half{grid-column:span 12}#out .kpi{grid-column:span 6}.stack{gap:18px}.street .wrap{flex-direction:column;gap:14px;padding-top:16px}h1{font-size:27px}
.range button{padding:10px 14px}.card{padding:14px 14px 16px}.card h2{font-size:20px}.book{border-width:6px}.soil>.wrap{padding-top:20px}
.kpi{padding:12px;column-gap:10px}.kpi .ic{width:36px;height:36px}.kpi .ic canvas{width:22px;height:22px}.kpi b{font-size:30px}.kpi h2{grid-column:1/-1;font-size:14px;margin-bottom:6px}.kpi p{font-size:13px;margin-top:8px}
.bubble{font-size:14px;padding:6px 10px}.deep{grid-template-columns:1fr 1fr}.deep>:first-child{grid-column:1/-1}}
`;

const SCRIPT = String.raw`
(()=>{
const $=(i)=>document.getElementById(i);
// ---- the sums. Days run on UTC, as the Worker counts them.
// Before 22 Dec 2026 only page loads were counted, and machines in data centres were still among them.
const PEOPLE_FROM="2026-12-22",FULL_FROM="2026-12-23";
const addDays=(d,n)=>new Date(Date.parse(d+"T00:00:00Z")+n*864e5).toISOString().slice(0,10);
const LEN=[["d10","Under 10 seconds"],["d60","10 to 60 seconds"],["d300","1 to 5 minutes"],["dlong","Over 5 minutes"]];
const BLANK=()=>({loads:0,people:0,talk:0,write:0,letter:0,workshop:0,support:0,d10:0,d60:0,d300:0,dlong:0,bot:0,dc:0});
function digest(rep,n,today){
  const by={},at=(d)=>by[d]||(by[d]=BLANK());
  rep.rows.forEach((r)=>{at(r.day).loads+=r.n});
  (rep.uniques||[]).forEach((r)=>{at(r.day).people+=r.n});
  (rep.events||[]).forEach((r)=>{const x=at(r.day);if(r.step in x)x[r.step]+=r.n});
  const known=Object.keys(by).sort(),from=addDays(today,1-n);
  const start=known.length&&known[0]>from?known[0]:from;
  const days=[];
  for(let d=start;d<=today;d=addDays(d,1))days.push(Object.assign({day:d,split:d>=PEOPLE_FROM},by[d]||BLANK()));
  const sum=(list)=>list.reduce((a,x)=>{for(const k in a)a[k]+=x[k];return a},BLANK());
  const pFrom=addDays(from,-n),prev=[];
  for(let d=pFrom;d<from;d=addDays(d,1))prev.push(by[d]||BLANK());
  const best=days.reduce((a,x)=>x.loads>(a?a.loads:0)?x:a,null);
  return {days,total:sum(days),best,today:by[today]||BLANK(),split:days.filter((x)=>x.split).length,
    prev:n*2<=90&&pFrom>=FULL_FROM?sum(prev):null,rows:rep.rows.filter((r)=>r.day>=start&&r.day<=today)};
}
function tally(rows,key){const m={};rows.forEach((r)=>{const k=r[key]||"";m[k]=(m[k]||0)+r.n});return Object.entries(m).sort((a,b)=>b[1]-a[1])}
window.counter={digest,tally};

// ---- small pictures, one letter a pixel (the site's own icons, plus a few drawn for this page)
const INK={k:"#1b1423",p:"#f4ecd6",c:"#5e3a2e",l:"#8c5234",L:"#c07a42",s:"#e6b876",y:"#ffe48f",g:"#f0b13b",b:"#a8384a",r:"#d9533b",n:"#ea8f9b",m:"#3e6a3e",f:"#74a84e",u:"#5c8fca",d:"#2f4f86",i:"#8fe0d4",t:"#5a5672",w:"#8d8aa3"};
const ART={
rabbit:["..kk...kk..",".kppk.kppk.",".kpnk.kpnk.",".kpnkkkpnk.",".kppppppppk","kppppppppk.","kpkppppkpk.","kppppnpppk.",".kppppppk..","..kkkkkk...","..........."],
door:[".kkkkkkkkk.",".kLLLLLLLk.",".kLlllllLk.",".kLlLLLlLk.",".kLlLLLlLk.",".kLlllllLk.",".kLLLLLgLk.",".kLlllllLk.",".kLlLLLlLk.",".kLlllllLk.","kkkkkkkkkkk"],
clock:["...kkkkk...",".kkpppppkk.",".kpppkpppk.","kppppkppppk","kppppkppppk","kppppkkkppk","kpppppppppk","kpppppppppk",".kpppppppk.",".kkpppppkk.","...kkkkk..."],
letters:["...........","kkkkkkkkkkk","kspppppppsk","kpspppppspk","kppspppsppk","kpppsbspppk","kppsbbbsppk","kpsppbppspk","ksppppppppk","kkkkkkkkkkk","..........."],
paw:["...........",".kk.kk.kk..","kbbkbbkbbk.","kbbkbbkbbk.",".kk.kk.kk..","..kkkkkk...",".kbbbbbbk..",".kbbbbbbbk.",".kbbbbbbbk.","..kbbbbkk..","...kkkk...."],
talk:[".kkkkkkkkk.","kpppppppppk","kpppppppppk","kpbbpbbpbbk","kpbbpbbpbbk","kpppppppppk","kpppppppppk",".kkkppkkkk.","...kpk.....","...kk......","..........."],
write:["........kk.",".......kddk","......kduk.",".....kduk..","....kduk...","...kduk....","..kpuk.....","..kpk......",".kkk.......","...........",".kkkkkkkkk."],
works:["kkkkkkkkkkk","ksssssssssk","kskkkkkkksk","kskuuuyuksk","kskuuuuuksk","kskuufuuksk","kskfffffksk","kskmffmmksk","kskkkkkkksk","ksssssssssk","kkkkkkkkkkk"],
cup:["...i..i....","....i..i...","...i..i....","...........","kkkkkkkkk..","kpmmmmmpkk.","kppppppsksk","kppppppskk.",".kppppsk...","kkkkkkkkkk.",".kssssssk.."],
sign:["...........","kkkkkkkkk..","kssssssssk.","ksllllllssk","kssssssssk.","kkkkkkkkk..","....klk....","....klk....","....klk....","....klk....","...kkkkk..."],
globe:["...kkkkk...",".kkuufukkk.",".kuuffffuk.","kuufffffuuk","kuuufffuuuk","kuuuffuuuuk","kfuuufuuffk","kffuuuuufuk",".kfuuuuuuk.",".kkuuuuukk.","...kkkkk..."],
page:[".kkkkkkkk..",".kpppppkkk.",".kpttppkppk",".kppppppppk",".kpttttttpk",".kppppppppk",".kpttttttpk",".kppppppppk",".kpttttpppk",".kppppppppk",".kkkkkkkkkk"],
phone:["..kkkkkkk..","..kwwkwwk..","..kuuuuuk..","..kuyuuuk..","..kuuuuuk..","..kuufuuk..","..kfffffk..","..kfmmffk..","..kwwwwwk..","..kwwkwwk..","..kkkkkkk.."],
desktop:["kkkkkkkkkkk","kwwwwwwwwwk","kwuuuuuuuwk","kwuyuuuuuwk","kwuuuufuuwk","kwfffffffwk","kwwwwwwwwwk","kkkkkkkkkkk","....kwk....","...kwwwk...","..kkkkkkk.."],
tablet:[".kkkkkkkkk.",".kwwwwwwwk.",".kwuuuuuwk.",".kwuyuuuwk.",".kwuuuuuwk.",".kwuufuuwk.",".kwfffffwk.",".kwfmmffwk.",".kwwwwwwwk.",".kwwwkwwwk.",".kkkkkkkkk."],
robot:[".....r.....",".....w.....",".wwwwwwwww.",".wkkkkkkkw.","rwkikkkikwr","rwkkkkkkkwr",".wkwkwkwkw.",".wwwwwwwww.","...w...w...","..www.www..","..........."]};
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e}
function icon(name){const c=el("canvas"),x=c.getContext("2d");c.width=c.height=11;c.setAttribute("aria-hidden","true");
  ART[name].forEach((row,j)=>[...row].forEach((ch,i)=>{if(INK[ch]){x.fillStyle=INK[ch];x.fillRect(i,j,1,1)}}));return c}
const num=(v)=>v.toLocaleString("en-GB"),pct=(a,b)=>b?Math.round(a/b*100):0,share=(a,b)=>a&&a/b<.005?"<1%":pct(a,b)+"%";
const many=(n,one,more)=>num(n)+" "+(n===1?one:more||one+"s");
const nice=(d,o)=>new Date(d+"T12:00:00Z").toLocaleDateString("en-GB",Object.assign({timeZone:"UTC"},o));
const long=(d)=>nice(d,{weekday:"long",day:"numeric",month:"long"}),short=(d)=>nice(d,{day:"numeric",month:"short"});

// ---- the street and the soil
let calm={matches:false};
const img=(id)=>$(id),HE={x:430,count:44,stare:76,dance:108,sleep:140};
let mood="sleep",crowd=0,here=null,frame=0;
const scale=()=>innerWidth>900?3:2,sky=()=>innerWidth>900?30:innerWidth>640?40:62;
const DIGIT=["111101101101111","010110010010111","111001111100111","111001111001111","101101111001001","111100111001111","111100111101111","111001010010010","111101111101111","111101111001111"];
function drawStreet(){
  const c=$("town"),s=scale(),w=Math.ceil(innerWidth/s),up=sky(),h=68+up,x=c.getContext("2d");
  if(c.width!==w||c.height!==h){c.width=w;c.height=h;c.style.width=w*s+"px";c.style.height=h*s+"px"}
  const mid=w<330?442:460,x0=Math.max(0,Math.min(960-w,Math.round(mid-w/2)));
  x.fillStyle="#53739f";x.fillRect(0,0,w,h);
  if(w<=960)x.drawImage(img("street-img"),x0,0,w,68,0,up,w,68);
  else for(let i=0;i<w;i+=960)x.drawImage(img("street-img"),i,up);
  const left=w<=960?x0:0,sp=img("sprite-img");
  if(here!=null){const t=String(Math.min(here,99999));x.fillStyle="#d9533b";let bx=402-left-Math.floor((t.length*4-1)/2);
    for(const ch of t){[...DIGIT[+ch]].forEach((b,k)=>{if(b==="1")x.fillRect(bx+k%3,up+50+Math.floor(k/3),1,1)});bx+=4}}
  const slow=mood==="dance"?2:mood==="sleep"?6:4;
  x.drawImage(sp,(Math.floor(frame/slow)%4)*32,HE[mood],32,32,HE.x-left,up+36,32,32);
  // one rabbit for each visitor of today, as many as the pavement holds
  const lane=Math.min(w,960)+24;
  for(let i=0;i<crowd;i++){
    const right=i%2===0,pace=.35+(i*7%5)*.09,p=((i*61.8)%100/100*lane+frame*pace)%lane,px=Math.round(right?p-12:lane-p-12);
    const f=Math.floor((frame+i*3)/2)%4;
    x.save();x.translate(px+(right?0:12),up+53);if(!right)x.scale(-1,1);x.drawImage(sp,f*12,14,12,14,0,0,12,14);x.restore();
  }
  $("street").style.height=h*s+"px";
  const b=$("bubble");b.style.left=Math.max(12,Math.min((HE.x+22-left)*s-b.offsetWidth+40,innerWidth-b.offsetWidth-15))+"px";b.style.bottom=(68-36+3)*s+"px";
}
// Soil in the site's four colours, dithered where one layer meets the next, with things left in it.
const BAYER=[0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5],LAYER=[[192,122,66],[140,82,52],[94,58,46],[59,53,82],[42,35,56]];
let soilKey="";
function drawSoil(){
  const c=$("dirt"),s=scale(),w=Math.ceil(innerWidth/s),h=Math.ceil($("soil").offsetHeight/s),key=w+"x"+h;
  if(key===soilKey)return;soilKey=key;
  c.width=w;c.height=h;c.style.width=w*s+"px";c.style.height=h*s+"px";
  const x=c.getContext("2d"),im=x.createImageData(w,h),a=im.data;let seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
  for(let j=0;j<h;j++){const deep=Math.min(3.999,Math.pow(j/h,.9)*4.3),n=Math.floor(deep),part=Math.max(0,(deep-n-.62)/.38);
    for(let i=0;i<w;i++){const q=LAYER[part>(BAYER[(j%4)*4+i%4]+.5)/16?n+1:n],k=(j*w+i)*4;a[k]=q[0];a[k+1]=q[1];a[k+2]=q[2];a[k+3]=255}}
  x.putImageData(im,0,0);
  const speck=[["#8c5234","#e6b876"],["#5e3a2e","#5a5672"],["#3b3552","#5a5672"],["#2a2338","#8fe0d4"]],at=(j)=>Math.min(3,Math.floor(Math.pow(j/h,.9)*4.3));
  for(let i=0;i<w*h/420;i++){const px=Math.floor(rnd()*w),py=Math.floor(rnd()*h),k=speck[at(py)][rnd()<.75?0:1];x.fillStyle=k;x.fillRect(px,py,rnd()<.4?2:1,1);if(rnd()<.25)x.fillRect(px+1,py+1,1,1)}
  const things=[[0,1,2],[2,1,5],[4,2,7],[3,4,6]];
  for(let i=0;i<w*h/9000;i++){const px=Math.floor(rnd()*(w-16)),py=Math.floor(12+rnd()*(h-30)),t=things[at(py)];x.drawImage(img("sprite-img"),t[Math.floor(rnd()*3)]*16,28,16,16,px,py,16,16)}
}
function redraw(){drawStreet();drawSoil()}

// ---- the cards
function card(cls,ic,title,sub){const c=el("section","card "+cls),h=el("h2");if(ic)h.append(icon(ic));h.append(title);c.append(h);if(sub)c.append(el("p","sub",sub));return c}
function kpi(ic,label,value,line){const c=el("section","card kpi s3 half"),i=el("div","ic"),d=el("div");i.append(icon(ic));d.append(el("h2","",label),el("b","",value));c.append(i,d,el("p","",line));return c}
function rows(list,of,cls,whole){if(!list.length)return el("p","note","Nothing yet.");const u=el("ul","rows "+(cls||""));
  list.forEach(([name,v,ic])=>{const li=el("li"),nm=el("span","nm"),b=el("b","",num(v)),bar=el("div","bar"),i=el("i",v?"":"z");if(ic){nm.append(icon(ic));li.className="ic"}nm.append(name);
    if(whole)b.append(el("span","sh",share(v,whole)));i.style.width=Math.min(100,v/Math.max(1,of)*100)+"%";bar.append(i);li.append(nm,b,bar);u.append(li)});return u}
function ranked(box,list,whole,most=6){box.append(rows(list.slice(0,most),whole,"",whole));
  if(list.length>most){const d=el("details"),r=list.slice(most);d.append(el("summary","",many(r.length,"more","more")+", "+many(r.reduce((a,x)=>a+x[1],0),"load")),rows(r,whole,"",whole));box.append(d)}}
const NS="http://www.w3.org/2000/svg";
function S(tag,at,text){const e=document.createElementNS(NS,tag);for(const k in at)e.setAttribute(k,at[k]);if(text!=null)e.textContent=text;return e}
let last=null,at=-1;
function drawChart(){
  const box=$("plot");if(!box||!last)return;const D=last.days,W=box.clientWidth,H=W<500?220:338,mx=Math.max(4,...D.map((d)=>d.loads)),L=mx>=1000?48:34,B=26,T=22,n=D.length,band=(W-L)/n;
  const step=[1,2,5,10,20,25,50,100,200,250,500,1000,2000,5000,1e4,2e4,5e4,1e5].find((s)=>mx/s<=4)||Math.ceil(mx/4),yMax=Math.ceil(mx/step)*step,y=(v)=>Math.round(H-B-v/yMax*(H-B-T));
  const wide=Math.max(1,Math.min(24,Math.round(band*(band<8?.75:.66)))),X=(i)=>Math.round(L+i*band+(band-wide)/2);
  const s=S("svg",{viewBox:"0 0 "+W+" "+H,height:H,tabindex:0,role:"img","shape-rendering":"crispEdges","aria-label":"Page loads per day. Left and right arrow keys read one day at a time. The table at the foot of the page has every number."});
  const hl=S("rect",{y:T-8,height:H-B-T+8,width:Math.ceil(band),fill:"#e6b876",opacity:0});s.append(hl);
  for(let v=0;v<=yMax;v+=step){s.append(S("line",{x1:L,x2:W,y1:y(v)+.5,y2:y(v)+.5,stroke:v?"#dccfae":"#5a5672"}),S("text",{x:L-8,y:y(v)+4,"text-anchor":"end"},num(v)))}
  const every=Math.max(1,Math.ceil((W<500?54:66)/band));
  D.forEach((d,i)=>{const x=X(i),y0=H-B;
    if(d.loads){if(!d.split)s.append(S("rect",{x,width:wide,y:y(d.loads),height:y0-y(d.loads),fill:"var(--unsplit)"}));
      else{const p=Math.min(d.people,d.loads),yp=y(p);if(p)s.append(S("rect",{x,width:wide,y:yp,height:y0-yp,fill:"var(--people)"}));
        const top=y(d.loads),base=p?yp-2:y0;if(d.loads>p)s.append(S("rect",{x,width:wide,y:Math.min(top,base-1),height:Math.max(1,base-top),fill:"var(--loads)"}))}}
    if(last.best&&d.day===last.best.day){const edge=x+wide/2>W-24;s.append(S("text",{x:edge?W:x+wide/2,y:y(d.loads)-7,"text-anchor":edge?"end":"middle",class:"hi"},num(d.loads)))}
    if((n-1-i)%every===0){const end=i===n-1&&n>7;s.append(S("text",{x:end?W:x+wide/2,y:H-6,"text-anchor":end?"end":"middle"},i===n-1?"today":n<=7&&W>420?nice(d.day,{weekday:"short",day:"numeric"}):short(d.day)))}});
  const tip=el("div","tip");tip.hidden=true;tip.setAttribute("role","status");
  const show=(i)=>{at=i;if(i<0){tip.hidden=true;hl.setAttribute("opacity",0);return}const d=D[i];tip.replaceChildren(el("div","d",long(d.day)));
    const line=(c,v,t)=>{const r=el("div"),k=el("i");k.style.background=c;r.append(k,el("b","",num(v)),t);tip.append(r)};
    line(d.split?"transparent":"var(--unsplit)",d.loads,d.loads===1?"page load":"page loads");
    if(d.split){line("#7ea6e8",d.people,d.people===1?"visitor":"visitors");line("#e08a48",Math.max(0,d.loads-d.people),"looked again")}
    hl.setAttribute("x",Math.round(L+i*band));hl.setAttribute("opacity",.45);tip.hidden=false;const tw=tip.offsetWidth,cx=L+(i+.5)*band;tip.style.left=Math.max(0,Math.min(W-tw,cx+band/2+8+tw>W?cx-band/2-8-tw:cx+band/2+8))+"px"};
  const find=(e)=>{const r=s.getBoundingClientRect();return Math.max(0,Math.min(n-1,Math.floor((e.clientX-r.left-L)/band)))};
  s.addEventListener("pointermove",(e)=>show(find(e)));s.addEventListener("pointerdown",(e)=>show(find(e)));s.addEventListener("pointerleave",(e)=>{if(e.pointerType==="mouse")show(-1)});
  s.addEventListener("focus",()=>{if(at<0&&s.matches(":focus-visible"))show(n-1)});s.addEventListener("blur",()=>show(-1));
  s.addEventListener("keydown",(e)=>{const m={ArrowLeft:-1,ArrowRight:1}[e.key];if(m){e.preventDefault();show(Math.max(0,Math.min(n-1,(at<0?n:at)+m)))}else if(e.key==="Escape")show(-1)});
  box.replaceChildren(s,tip);
}
function change(now,then,n){if(then==null)return"";const d=now-then;return d===0?"Same as the "+n+" days before":num(Math.abs(d))+(d>0?" more":" fewer")+" than the "+n+" days before"}
const LAND=(()=>{try{return new Intl.DisplayNames(["en"],{type:"region"})}catch(_){return null}})();
const PAGES={"/":"The town (home page)","/how.html":"Is he real?","/legal.html":"The small print"};
function speech(n,best){
  if(!n)return"Nobody yet today. I am not looking at the door.";
  if(best)return"Best day on the chart. I always knew.";
  if(n===1)return"One rabbit today. I behaved as if it were a crowd.";
  if(n<10)return many(n,"rabbit")+" today. I noticed every one of them.";
  if(n<30)return many(n,"rabbit")+" today. The pavement will never recover.";
  return many(n,"rabbit")+" today. I should be charging for this.";
}
function render(v,n){
  last=v;at=-1;const t=v.total,ppl=t.people,timed=LEN.reduce((a,[k])=>a+t[k],0),stay=t.d300+t.dlong,out=$("out"),p=v.prev,isBest=v.best&&v.days.length>1&&v.best===v.days[v.days.length-1]&&v.today.people>1;
  here=v.today.people;crowd=Math.min(here,innerWidth>900?24:10);mood=!here?"stare":isBest?"dance":"count";$("bubble").textContent=speech(here,isBest);
  out.replaceChildren();
  const avg=v.split?ppl/v.split:0;
  out.append(
    kpi("rabbit","Visitors",num(ppl),change(ppl,p&&p.people,n)||"About "+num(avg<10?Math.round(avg*10)/10:Math.round(avg))+" a day"),
    kpi("door","Page loads",num(t.loads),change(t.loads,p&&p.loads,n)||(v.best?"Busiest: "+short(v.best.day)+", with "+num(v.best.loads):"None yet")),
    kpi("clock","Stayed over a minute",timed?pct(stay,timed)+"%":"–",timed?num(stay)+" of "+many(timed,"timed visit"):"No visit timed yet"),
    kpi("letters","Sent him a letter",num(t.letter),ppl?share(t.letter,ppl)+" of visitors":"No visitors yet"));
  // per day
  const c=card("book s8","paw","Who came by",v.best?"Busiest day: "+long(v.best.day)+", "+many(v.best.loads,"page load")+".":"Nobody yet. The street is swept and ready.");
  const key=el("ul","key"),k=(col,txt)=>{const li=el("li"),i=el("i");i.style.background=col;li.append(i,txt);key.append(li)};
  if(v.split){k("var(--people)","Visitors");k("var(--loads)","The same people looking again")}
  if(v.split<v.days.length)k("var(--unsplit)","Page loads, before visitors were counted");
  const plot=el("div","plot");plot.id="plot";c.append(key,plot);
  if(v.split<v.days.length)c.append(el("p","note","Visitors have been counted since the afternoon of 22 December. The days before that show page loads only, and some of those were machines."));
  out.append(c);
  // how long
  const h=card("","clock","How long they stay",timed?"Share of "+many(timed,"timed visit")+".":"No visit has been timed yet.");
  if(timed){const sp=el("div","split"),ls=el("ul","rows lens");sp.setAttribute("aria-hidden","true");
    LEN.forEach(([key2,l],i)=>{const v2=t[key2],s=pct(v2,timed),col="var(--t"+(i+1)+")";if(v2){const b=el("i",s<13?"n":"",s<13?"":s+"%");b.style.cssText="flex:"+v2+" 1 0;background:"+col;b.title=l+": "+num(v2)+" ("+s+"%)";sp.append(b)}
      const li=el("li"),sw=el("i","sw"),b2=el("b","",num(v2));sw.style.background=col;b2.append(el("span","sh",s+"%"));li.append(sw,el("span","",l),b2);ls.append(li)});h.append(sp,ls)}
  const dv=card("","phone","What they hold","Page loads, by device."),DV={phone:"Phone",desktop:"Computer",tablet:"Tablet"},col=(...x)=>{const d=el("div","stack s4");d.append(...x);return d};
  dv.append(rows(tally(v.rows,"device").map(([a,b])=>[DV[a]||a,b,ART[a]?a:"page"]),t.loads,"",t.loads));out.append(col(h,dv));
  // how far
  const f=card("","sign","How far they get",ppl?"Out of "+many(ppl,"visitor")+".":"No visitors counted yet.");
  f.append(rows([["Talked to a neighbour",t.talk,"talk"],["Looked at his works",t.workshop,"works"],["Opened “Write to him”",t.write,"write"],["Sent a letter",t.letter,"letters"],["Clicked the coffee link",t.support,"cup"]],ppl,"ppl",ppl));
  const pg=card("","page","What they open","Page loads, by page.");ranked(pg,tally(v.rows,"path").map(([a,b])=>[PAGES[a]||a,b]),t.loads,4);out.append(col(f,pg));
  // where from
  const w=card("s4 half","door","How they found him","Page loads, by the site they came from."),named=(k2)=>k2==="direct"||!k2?"Straight to the site":k2==="other"?"Somewhere else":k2;
  ranked(w,tally(v.rows,"ref").map(([a,b])=>[named(a),b]),t.loads);w.append(el("h3","","Your tagged links"));
  const tags=tally(v.rows,"src").filter(([a])=>a);if(tags.length)ranked(w,tags,t.loads);else{const q=el("p","sub","None used yet. Put ?s=bio behind a link you share and it gets its own line here.");q.style.margin=0;w.append(q)}out.append(w);
  const g=card("s4 half","globe","Where they live","Page loads, by country.");ranked(g,tally(v.rows,"country").map(([a,b])=>{let nm=a;try{nm=a==="??"||!a?"Unknown":LAND&&LAND.of(a)||a}catch(_){}return[nm,b]}),t.loads,9);out.append(g);
  // deep down
  const dp=el("section","card deep s12"),a1=el("div"),h2=el("h2");h2.append(icon("robot"),"Things in the dark");
  const m=t.bot+t.dc;a1.append(h2,el("p","sub","Machines that crawl every site there is. They are left out of everything above."+(ppl&&m>ppl?" For each visitor, about "+num(Math.round(m/ppl))+" of these.":"")));
  const b1=el("div"),b2=el("div");b1.append(el("b","",num(t.bot)),el("span","","robots that say so"));b2.append(el("b","",num(t.dc)),el("span","","machines in data centres"));dp.append(a1,b1,b2);out.append(dp);
  // every number
  const tb=card("s12","page","Every day in numbers"),de=el("details"),bx=el("div","tbl"),ta=el("table"),th=el("thead"),bd=el("tbody"),tr=el("tr");
  ["Day","Page loads","Visitors","Talked","Saw his works","Opened the letter","Sent a letter","Coffee","Over a minute"].forEach((x)=>{const e=el("th","",x);e.scope="col";tr.append(e)});th.append(tr);
  v.days.slice().reverse().forEach((d)=>{const r=el("tr"),e=el("th","",nice(d.day,{weekday:"short",day:"numeric",month:"short"}));e.scope="row";r.append(e,el("td","",num(d.loads)));
    [d.people,d.talk,d.workshop,d.write,d.letter,d.support,d.d300+d.dlong].forEach((x)=>r.append(el("td","",d.split?num(x):"–")));bd.append(r)});
  ta.append(th,bd);bx.append(ta);bx.tabIndex=0;bx.setAttribute("role","region");bx.setAttribute("aria-label","Every day in numbers");de.append(el("summary","","Show the table"),bx);de.addEventListener("toggle",redraw);tb.append(de);out.append(tb);
  out.querySelectorAll("details").forEach((d)=>d.addEventListener("toggle",redraw));
  drawChart();redraw();
}

// ---- the door
let token="",span=30,asked=0;
async function load(){
  const mine=++asked,n=span,err=(x)=>{$("say").textContent=x;$("err").textContent=x;$("err").hidden=!last||!x};
  $("out").classList.add("wait");
  try{
    const r=await fetch("/runner/visits?limit="+Math.min(90,n*2),{headers:{authorization:"Bearer "+token}});
    if(mine!==asked)return;
    if(r.status===401){err("That token is not right.");return}
    if(!r.ok)throw 0;
    const j=await r.json();if(mine!==asked)return;
    $("door").hidden=true;$("board").hidden=false;$("range").hidden=false;err("");
    render(digest(j,n,new Date().toISOString().slice(0,10)),n);
    $("when").textContent="Counted at "+new Date().toLocaleTimeString("en-GB",{hour:"2-digit",minute:"2-digit"})+". ";
  }catch(_){if(mine===asked)err("Could not reach the counter. Try again in a moment.")}
  finally{if(mine===asked)$("out").classList.remove("wait")}
}
$("f").onsubmit=(e)=>{e.preventDefault();token=$("t").value;$("say").textContent="Counting on his claws...";load()};
if(document.querySelectorAll){
  calm=matchMedia("(prefers-reduced-motion: reduce)");
  document.querySelectorAll("#range button").forEach((b)=>b.addEventListener("click",()=>{span=+b.value;document.querySelectorAll("#range button").forEach((o)=>o.setAttribute("aria-pressed",o===b));load()}));
  $("again").addEventListener("click",load);
  addEventListener("resize",()=>{drawChart();redraw()});
  Promise.all([...document.images].map((i)=>i.decode())).then(()=>{redraw();setInterval(()=>{if(document.hidden||calm.matches)return;frame++;drawStreet()},110)});
  document.fonts.ready.then(redraw);
}
})();
`;

export const STATS = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><meta name="theme-color" content="#53739f"><title>The Benefactor's counter</title>
<style>${CSS}</style></head><body>
<img id="street-img" alt="" hidden src="data:image/png;base64,${STREET}"><img id="sprite-img" alt="" hidden src="data:image/png;base64,${SPRITES}">
<header class="street" id="street"><canvas id="town" aria-hidden="true"></canvas><div class="wrap"><h1>The Benefactor's counter</h1>
<div class="range" id="range" role="group" aria-label="Period" hidden><button type="button" value="7" aria-pressed="false">7 days</button><button type="button" value="30" aria-pressed="true">30 days</button><button type="button" value="90" aria-pressed="false">90 days</button></div></div>
<div class="bubble" id="bubble">The counter is closed. Unless you have a token.</div></header>
<main class="soil" id="soil"><canvas id="dirt" aria-hidden="true"></canvas><div class="wrap">
<section class="card door" id="door"><h2>Who goes there?</h2><p class="sub">The token, please. It is not kept anywhere.</p>
<form id="f"><label class="sr" for="t">Token</label><input id="t" name="password" type="password" autocomplete="current-password" required><button class="btn">Let me in</button></form><p id="say" role="status"></p></section>
<div id="board" hidden><p id="err" role="alert" hidden></p><div id="out"></div>
<div class="foot"><p><span id="when"></span>Nobody is identified or followed. A visitor is counted once a day, so the same person on two days counts twice. Days start at midnight UTC, and today is still going.</p><button class="btn" id="again" type="button">Count again</button></div></div>
</div></main>
<script>${SCRIPT}</script></body></html>`;
