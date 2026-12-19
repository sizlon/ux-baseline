// docs/palette-generator.md 명세만 보고 쓴 독립 JavaScript 구현 — 정본(scripts/palette_gen.py)과 시험 벡터가 같은지 다른 언어로 확인한다.
// 고르기 도구 등 다른 구현의 참고 코드로 써도 된다.  node scripts/palette_gen.check.mjs [tests/vectors/palette-generator.json]
import { readFileSync } from "node:fs";
const STEPS=["5","10","20","30","40","50","60","70","80","90","95"];
const TW=Object.fromEntries(STEPS.map(s=>[s,String(+s*10)]));
const LT={5:.975,10:.935,20:.88,30:.81,40:.72,50:.64,60:.57,70:.5,80:.43,90:.37,95:.27};
const RC={5:.6,10:.7,20:.8,30:.9,40:.95,50:1,60:1,70:1,80:.95,90:.9,95:.85};
const VAR={muted:.8,default:1,vivid:1.2};
const toLin=c=>c<=0.04045?c/12.92:((c+0.055)/1.055)**2.4;
const toSrgb=x=>x<=0.0031308?12.92*x:1.055*x**(1/2.4)-0.055;
function lab(r,g,b){const l=0.4122214708*r+0.5363325363*g+0.0514459929*b,m=0.2119034982*r+0.6806995451*g+0.1073969566*b,s=0.0883024619*r+0.2817188376*g+0.6299787005*b;
 const l_=Math.cbrt(l),m_=Math.cbrt(m),s_=Math.cbrt(s);
 return [0.2104542553*l_+0.7936177850*m_-0.0040720468*s_,1.9779984951*l_-2.4285922050*m_+0.4505937099*s_,0.0259040371*l_+0.7827717662*m_-0.8086757660*s_];}
function lin(L,a,b){const l_=L+0.3963377774*a+0.2158037573*b,m_=L-0.1055613458*a-0.0638541728*b,s_=L-0.0894841775*a-1.2914855480*b;
 const l=l_*l_*l_,m=m_*m_*m_,s=s_*s_*s_;
 return [4.0767416621*l-3.3077115913*m+0.2309699292*s,-1.2684380046*l+2.6097574011*m-0.3413193965*s,-0.0041960863*l-0.7034186147*m+1.7076147010*s];}
const lch2lin=(L,C,H)=>{const r=H*Math.PI/180;return lin(L,C*Math.cos(r),C*Math.sin(r));};
const inG=v=>v.every(x=>x>=-1e-9&&x<=1+1e-9);
const hex=v=>"#"+v.map(x=>Math.floor(Math.min(1,Math.max(0,toSrgb(x)))*255+0.5).toString(16).padStart(2,"0")).join("");
function bis(L,H,hi){let lo=0;for(let i=0;i<30;i++){const mid=(lo+hi)/2;if(inG(lch2lin(L,mid,H)))lo=mid;else hi=mid;}return lo;}
function gen(input,variant,anchorOpt){
 let h=input.replace("#","");const rgb=[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)/255);
 const base="#"+rgb.map(c=>Math.round(c*255).toString(16).padStart(2,"0")).join("");
 const [L0,a0,b0]=lab(...rgb.map(toLin));const C0=Math.hypot(a0,b0);const H0=C0<1e-4?0:(((Math.atan2(b0,a0)*180/Math.PI)%360)+360)%360;
 let a; if(anchorOpt==="auto"){a=STEPS.reduce((best,s)=>Math.abs(LT[s]-L0)<Math.abs(LT[best]-L0)?s:best,STEPS[0]);} else a=STEPS.includes(anchorOpt)?anchorOpt:STEPS.find(s=>TW[s]===anchorOpt);
 const ai=STEPS.indexOf(a);const Ls={};
 STEPS.forEach((s,i)=>{Ls[s]=i===ai?L0:i<ai?.975+(LT[s]-.975)*(L0-.975)/(LT[a]-.975):.27+(LT[s]-.27)*(L0-.27)/(LT[a]-.27);});
 const cm0=bis(L0,H0,0.5);const r0=cm0>0?Math.min(1,C0/cm0):0;const out={};
 for(const s of STEPS){const rel=Math.min(1,r0*RC[s]/RC[a]*VAR[variant]);let C=rel*bis(Ls[s],H0,0.5);
  if(s===a&&variant==="default"){out[s]=base;continue;}
  if(!inG(lch2lin(Ls[s],C,H0)))C=bis(Ls[s],H0,C);
  out[s]=hex(lch2lin(Ls[s],C,H0));}
 return out;}
const v=JSON.parse(readFileSync(process.argv[2]||new URL("../tests/vectors/palette-generator.json",import.meta.url),"utf8"));let bad=0,n=0;
for(const c of v.cases){const g=gen(c.input,c.variant,c.anchor_option);for(const s of STEPS){n++;if(g[s]!==c.steps[s].hex){bad++;console.log("차이",c.input,c.variant,c.anchor_option,s,g[s],c.steps[s].hex);}}}
console.log(`경우 ${v.cases.length}개, 색 ${n}개 중 다른 것 ${bad}개`);
process.exit(bad?1:0);
