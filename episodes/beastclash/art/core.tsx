// Beast Clash art v3: layered SVG drawing system shared by every species in art/.
// Layers per part (Sh): thick outer ink (silhouette pass) / base / pattern (clipped) / texture / 2-tone cel shadow (multiply)
// / ambient occlusion (multiply radial) / rim light / thin inner edge. All geometry is pure functions of (p,t): no randomness,
// no time, no DOM measurement, so every frame renders identically.
import React,{createContext,useContext,useId} from 'react';
import {INK} from '../Beasts';
import type {PX} from '../Rig';

export type Pt=[number,number];
export type Expr='neutral'|'roar'|'hurt'|'smug';
// PA = the rig pose plus two art-only channels: dmg 0..1 (scuffs, scratches, ear nick; never blood) and a forced expression
export type PA=PX&{dmg?:number;expr?:Expr};
export {INK};
export const LWO=11,LWI=4.5,LWD=3;
export const R={strokeLinecap:'round' as const,strokeLinejoin:'round' as const};
export const rad=(a:number)=>a*Math.PI/180;
export const rot=(p:Pt,a:number):Pt=>[p[0]*Math.cos(rad(a))-p[1]*Math.sin(rad(a)),p[0]*Math.sin(rad(a))+p[1]*Math.cos(rad(a))];
export const c01=(u:number)=>Math.max(0,Math.min(1,u));
export const mix=(a:number,b:number,u:number)=>a+(b-a)*u;
export const mixP=(a:Pt,b:Pt,u:number):Pt=>[mix(a[0],b[0],u),mix(a[1],b[1],u)];
export const add=(a:Pt,b:Pt):Pt=>[a[0]+b[0],a[1]+b[1]];
export const sc=(a:Pt,k:number):Pt=>[a[0]*k,a[1]*k];
export const nrm=(a:Pt):Pt=>{const n=Math.hypot(a[0],a[1])||1;return [a[0]/n,a[1]/n];};
export const hs=(i:number,seed=0)=>{const x=Math.sin(i*127.1+seed*311.7)*43758.5453;return x-Math.floor(x);};
export const f1=(n:number)=>Math.round(n*10)/10;
export const P2=(p:Pt)=>`${f1(p[0])} ${f1(p[1])}`;
export const ik=(a:Pt,b:Pt,l1:number,l2:number,bend:number):Pt=>{let dx=b[0]-a[0],dy=b[1]-a[1];const n=Math.hypot(dx,dy)||1,d=Math.max(1,Math.min(n,l1+l2-1));const k=(l1*l1-l2*l2+d*d)/(2*d),h=Math.sqrt(Math.max(0,l1*l1-k*k));dx/=n;dy/=n;return [a[0]+dx*k-dy*h*bend,a[1]+dy*k+dx*h*bend];};
export const bz=(c:[Pt,Pt,Pt,Pt],u:number):Pt=>{const v=1-u;return [v*v*v*c[0][0]+3*v*v*u*c[1][0]+3*v*u*u*c[2][0]+u*u*u*c[3][0],v*v*v*c[0][1]+3*v*v*u*c[1][1]+3*v*u*u*c[2][1]+u*u*u*c[3][1]];};
export const bzT=(c:[Pt,Pt,Pt,Pt],u:number):Pt=>nrm([bz(c,Math.min(1,u+.01))[0]-bz(c,Math.max(0,u-.01))[0],bz(c,Math.min(1,u+.01))[1]-bz(c,Math.max(0,u-.01))[1]]);

// ---- engine v3 gait generator, mirrored from Rig.tsx so the art module has no runtime import cycle with it ----
type Gait='walk'|'trot'|'gallop';
const GAITS:Record<Gait,{T:number;beta:number;off:[number,number,number,number]}>={walk:{T:34,beta:.7,off:[0,.25,.5,.75]},trot:{T:20,beta:.45,off:[0,.5,.5,0]},gallop:{T:12,beta:.28,off:[.13,.37,.63,.87]}};
export const legOf=(phase:number)=>phase<1?1:phase<2.5?3:phase<4?0:2;
export const gaitFoot=(t:number,g:Gait,leg:number,step:number,lift:number):Pt=>{const G=GAITS[g],ph=((t/G.T+G.off[leg])%1+1)%1;
 if(ph<G.beta){const u=ph/G.beta;return [step*(.5-u),0];}
 const u=(ph-G.beta)/(1-G.beta),e=u*u*(3-2*u);return [step*(e-.5),-lift*Math.sin(Math.PI*u)];};

// ---- colour ----
const hx=(c:string)=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16));
const toHex=(v:number[])=>'#'+v.map(x=>Math.max(0,Math.min(255,Math.round(x))).toString(16).padStart(2,'0')).join('');
// multiply colour that turns `base` into `shade` (so shading also darkens stripes and texture painted on top of the base)
export const mulOf=(base:string,shade:string)=>{const b=hx(base),s=hx(shade);return toHex(b.map((x,i)=>s[i]*255/Math.max(1,x)));};
export const darken=(c:string,k:number)=>toHex(hx(c).map(x=>x*k));
export const lighten=(c:string,k:number)=>toHex(hx(c).map(x=>x+(255-x)*k));
export type Tone={base:string;shade:string;deep:string;rim:string;line:string};
export const tone=(base:string,shade:string,rim:string,deep?:string,line?:string):Tone=>({base,shade,rim,deep:deep??darken(shade,.62),line:line??darken(shade,.55)});

// ---- two-pass rendering: 'sil' paints every part as fat ink (thick outer line), 'col' paints the coloured layers with thin edges ----
export const Pass=createContext<'sil'|'col'>('col');
export const Two:React.FC<{children:React.ReactNode}>=({children})=><g><Pass.Provider value="sil">{children}</Pass.Provider><Pass.Provider value="col">{children}</Pass.Provider></g>;
export const Col:React.FC<{children:React.ReactNode}>=({children})=>useContext(Pass)==='sil'?null:<>{children}</>;
export const Sil:React.FC<{children:React.ReactNode}>=({children})=>useContext(Pass)==='sil'?<>{children}</>:null;

type ShP={d:string;tn:Tone;sh?:Pt;rim?:Pt;ao?:[number,number,number][];lw?:number;out?:number;edge?:boolean;pat?:React.ReactNode;children?:React.ReactNode;over?:React.ReactNode;noSil?:boolean;rimK?:number};
// one layered part. sh = cel-shadow offset (shadow is the part of the shape NOT covered by itself moved by sh),
// rim = rim offset (lit sliver on the opposite edge), ao = [x,y,r] soft occlusion blobs at joints/creases
export const Sh:React.FC<ShP>=({d,tn,sh=[12,-30],rim=[-8,9],ao,lw=LWI,out=LWO,edge=true,pat,children,over,noSil,rimK=.95})=>{
 const pass=useContext(Pass),id=useId().replace(/:/g,'');
 if(pass==='sil')return noSil?null:<path d={d} fill={INK} stroke={INK} strokeWidth={out*2} {...R}/>;
 const B=2400,big={x:-B,y:-B,width:2*B,height:2*B};
 return <g>
  <defs>
   <clipPath id={'c'+id}><path d={d}/></clipPath>
   <mask id={'m'+id} maskUnits="userSpaceOnUse" {...big}><rect {...big} fill="#fff"/><path d={d} transform={`translate(${sh[0]} ${sh[1]})`} fill="#000"/></mask>
   <mask id={'r'+id} maskUnits="userSpaceOnUse" {...big}><rect {...big} fill="#fff"/><path d={d} transform={`translate(${rim[0]} ${rim[1]})`} fill="#000"/></mask>
   {ao&&<radialGradient id={'g'+id}><stop offset="0" stopColor={tn.deep} stopOpacity={.85}/><stop offset=".55" stopColor={tn.deep} stopOpacity={.35}/><stop offset="1" stopColor={tn.deep} stopOpacity={0}/></radialGradient>}
  </defs>
  <g clipPath={`url(#c${id})`}>
   <rect {...big} fill={tn.base}/>
   {pat}{children}
   <rect {...big} fill={mulOf(tn.base,tn.shade)} mask={`url(#m${id})`} style={{mixBlendMode:'multiply'}}/>
   {ao?.map(([x,y,r],i)=><circle key={i} cx={x} cy={y} r={r} fill={`url(#g${id})`} style={{mixBlendMode:'multiply'}}/>)}
   <rect {...big} fill={tn.rim} opacity={rimK} mask={`url(#r${id})`}/>
   {over}
  </g>
  {edge&&<path d={d} fill="none" stroke={INK} strokeWidth={lw} {...R}/>}
 </g>;
};
// colored inner line (crease, muscle contour) with tapered ends: drawn as a filled crescent along a quadratic
export const Crease:React.FC<{a:Pt;c:Pt;b:Pt;w:number;col:string;op?:number}>=({a,c,b,w,col,op=1})=>{
 const m=bz([a,c,c,b],.5),n=nrm([-(b[1]-a[1]),b[0]-a[0]]),c2=add(c,sc(n,w));
 return <Col><path d={`M${P2(a)}Q${P2(c)} ${P2(b)}Q${P2(c2)} ${P2(a)}Z`} fill={col} opacity={op}/>{void m}</Col>;
};
export const Line:React.FC<{d:string;w?:number;col?:string;op?:number}>=({d,w=LWI,col=INK,op=1})=><Col><path d={d} fill="none" stroke={col} strokeWidth={w} opacity={op} {...R}/></Col>;

// ---- smooth closed curve through points (Catmull-Rom -> cubic Bezier) ----
export const cr=(pts:Pt[],closed=true)=>{const n=pts.length,g=(i:number)=>closed?pts[(i+n)%n]:pts[Math.max(0,Math.min(n-1,i))];
 let d=`M${P2(pts[0])}`;for(let i=0;i<(closed?n:n-1);i++){const p0=g(i-1),p1=g(i),p2=g(i+1),p3=g(i+2);
  d+=`C${P2([p1[0]+(p2[0]-p0[0])/6,p1[1]+(p2[1]-p0[1])/6])} ${P2([p2[0]-(p3[0]-p1[0])/6,p2[1]-(p3[1]-p1[1])/6])} ${P2(p2)}`;}
 return d+(closed?'Z':'');};
// limb / tail tube: centreline points + widths -> closed smooth outline; also returns both side polylines for contour lines
export const tube=(pts:Pt[],ws:number[])=>{const n=pts.length,L:Pt[]=[],Rt:Pt[]=[];
 for(let i=0;i<n;i++){const a=pts[Math.max(0,i-1)],b=pts[Math.min(n-1,i+1)],t=nrm([b[0]-a[0],b[1]-a[1]]),q:Pt=[-t[1],t[0]];L.push(add(pts[i],sc(q,ws[i]/2)));Rt.push(add(pts[i],sc(q,-ws[i]/2)));}
 return {d:cr([...L,...[...Rt].reverse()]),L,R:Rt};};
// fur clump: a tapered leaf from base point q along direction a (deg), length l, width w, curl c
export const clump=(q:Pt,a:number,l:number,w:number,c=.25)=>{const d:Pt=[Math.cos(rad(a)),Math.sin(rad(a))],n:Pt=[-d[1],d[0]],tip=add(q,sc(d,l)),cu=sc(n,l*c);
 const m=add(add(q,sc(d,l*.5)),cu);return `M${P2(add(q,sc(n,w/2)))}Q${P2(add(m,sc(n,w*.35)))} ${P2(add(tip,cu))}Q${P2(add(m,sc(n,-w*.35)))} ${P2(add(q,sc(n,-w/2)))}Z`;};
// fur clumps strewn along a bezier guide (deterministic jitter from seed)
export const clumpsAlong=(c:[Pt,Pt,Pt,Pt],n:number,l:number,w:number,a0:number,seed:number,curl=.25)=>Array.from({length:n}).map((_,i)=>{const u=(i+.5)/n+(hs(i,seed)-.5)*.5/n,q=bz(c,u),tg=bzT(c,u),base=Math.atan2(tg[1],tg[0])*180/Math.PI;
 return clump(q,base+a0+(hs(i,seed+1)-.5)*16,l*(.75+.5*hs(i,seed+2)),w*(.8+.4*hs(i,seed+3)),curl);}).join('');
// jagged fur silhouette along a bezier: alternating tips and valleys, tips swept by `sweep` (deg) relative to the outward normal
export const furEdge=(c:[Pt,Pt,Pt,Pt],n:number,depth:number,sweep:number,seed:number):Pt[]=>{const out:Pt[]=[];
 for(let i=0;i<=n*2;i++){const u=i/(n*2),q=bz(c,u),tg=bzT(c,u),no:Pt=[tg[1],-tg[0]];
  if(i%2===0)out.push(q);else{const k=depth*(.7+.6*hs(i,seed)),dir=rot(no,sweep);out.push(add(q,sc(dir,k)));}}
 return out;};
// tiger-style stripe: tapered leaf from q along a (deg), optional fork
export const stripe=(q:Pt,a:number,l:number,w:number,bend:number,fork=0)=>{const d:Pt=[Math.cos(rad(a)),Math.sin(rad(a))],n:Pt=[-d[1],d[0]],tip=add(q,sc(d,l)),m=add(add(q,sc(d,l*.45)),sc(n,bend));
 let s=`M${P2(add(q,sc(n,w/2)))}Q${P2(add(m,sc(n,w*.45)))} ${P2(tip)}Q${P2(add(m,sc(n,-w*.45)))} ${P2(add(q,sc(n,-w/2)))}Z`;
 if(fork){const fq=add(add(q,sc(d,l*.3)),sc(n,bend*.3));s+=clump(fq,a+fork,l*.45,w*.6,.1);}return s;};

// ---- expression channels from the pose numbers (continuous so pose blends stay smooth) ----
export const exprOf=(p:PA)=>{
 if(p.expr){const e=p.expr;return {snarl:e==='roar'?1:0,hurt:e==='hurt'?1:0,smug:e==='smug'?1:0,grit:0,tired:0};}
 const hurt=c01(p.squeeze),snarl=c01((p.jaw-.25)*1.6)*c01(p.brow)*(1-hurt),grit=c01(p.grit)*(1-hurt),smug=c01((p.smile-.55)*2.2)*(1-hurt)*(1-snarl),tired=c01(p.sweat)*(1-hurt);
 return {snarl,hurt,smug,grit,tired};};
export type EX=ReturnType<typeof exprOf>;

// ---- eye: almond with species iris, expression-driven upper lid + brow ridge; facing right, inner corner on the right ----
export const Eye3:React.FC<{x:number;y:number;r:number;p:PA;t:number;iris:string;skin:string;brow?:string;slit?:boolean;look?:number;tilt?:number;white?:number}>=({x,y,r,p,t,iris,skin,brow,slit=false,look=.28,tilt=-6,white=.35})=>{
 const pass=useContext(Pass),id=useId().replace(/:/g,'');if(pass==='sil')return null;
 const e=exprOf(p),blink=((t%97)+97)%97<3,ang=c01(Math.max(0,p.brow-.4))*(1-e.hurt)+e.snarl*.4+e.grit*.4,worry=c01(-p.brow)+e.hurt*.5;
 const close=blink?1:c01(Math.max(p.lid*.9,e.smug*.56,e.tired*.45)),wide=e.snarl*.12;
 const g=`rotate(${tilt+ang*14-worry*6} ${x} ${y})`;
 const al=`M${x-r} ${y}C${x-r*.55} ${y-r*(.95+wide)} ${x+r*.45} ${y-r*(.95+wide)} ${x+r} ${y+r*.12}C${x+r*.45} ${y+r*.8} ${x-r*.5} ${y+r*.75} ${x-r} ${y}Z`;
 const by=y-r*1.05-r*.25*p.browUp;
 const browD=`M${x-r*1.25} ${by-r*.15+worry*r*.25-ang*r*.3}C${x-r*.4} ${by-r*.55-ang*r*.1+worry*r*0} ${x+r*.5} ${by-r*.35+ang*r*.35-worry*r*.5} ${x+r*1.25} ${by+ang*r*1.15-worry*r*.55}`;
 if(e.hurt>.5)return <g transform={g}>
  <path d={`M${x-r*1.05} ${y-r*.45}Q${x+r*.1} ${y+r*.05} ${x+r*.95} ${y-r*.05}`} fill="none" stroke={INK} strokeWidth={r*.34} {...R}/>
  <path d={`M${x-r*.9} ${y+r*.35}Q${x} ${y+r*.05} ${x+r*.95} ${y+r*.15}`} fill="none" stroke={INK} strokeWidth={r*.22} {...R}/>
  <path d={`M${x-r*1.2} ${by+r*.4}Q${x} ${by-r*.6} ${x+r*1.2} ${by-r*.5}`} fill="none" stroke={brow??INK} strokeWidth={r*.42} {...R}/>
  <path d={`M${x+r*.2} ${y-r*.75}l${r*.3} ${-r*.2}M${x-r*.25} ${y-r*.82}l${r*.1} ${-r*.3}`} stroke={INK} strokeWidth={r*.14} {...R}/>
 </g>;
 const lidY=mix(y-r*1.05,y+r*.5,close),lL=lidY+worry*r*-.15,lR=lidY+ang*r*.85-worry*r*.25;
 const lid=`M${x-r*1.6} ${y-r*2.2}H${x+r*1.6}V${lR}C${x+r*.4} ${mix(lR,lL,.4)-r*.18} ${x-r*.4} ${mix(lR,lL,.6)-r*.18} ${x-r*1.6} ${lL}Z`;
 const pr=r*(.32+.18*(1-c01(p.pupil)))*(1-e.snarl*.25),lk=r*look;
 return <g transform={g}>
  <path d={al} fill={lighten(iris,.8)} opacity={1}/>
  <clipPath id={'e'+id}><path d={al}/></clipPath>
  <g clipPath={`url(#e${id})`}>
   <circle cx={x+lk} cy={y+r*.08} r={r*(.62+white*(.0))} fill={iris}/>
   <circle cx={x+lk} cy={y+r*.08} r={r*.62} fill="none" stroke={darken(iris,.55)} strokeWidth={r*.12}/>
   <path d={`M${x+lk-r*.5} ${y+r*.25}A${r*.62} ${r*.62} 0 0 0 ${x+lk+r*.5} ${y+r*.25}`} fill={lighten(iris,.35)} opacity={.7}/>
   {slit?<ellipse cx={x+lk} cy={y+r*.08} rx={pr*.42} ry={r*.58} fill={INK}/>:<circle cx={x+lk} cy={y+r*.08} r={pr} fill={INK}/>}
   <circle cx={x+lk-r*.22} cy={y-r*.18} r={r*.17} fill="#fff"/><circle cx={x+lk+r*.22} cy={y+r*.32} r={r*.07} fill="#fff" opacity={.8}/>
   <path d={lid} fill={skin}/>
   <path d={`M${x-r*1.6} ${lL}C${x-r*.4} ${mix(lR,lL,.6)-r*.18} ${x+r*.4} ${mix(lR,lL,.4)-r*.18} ${x+r*1.6} ${lR}`} fill="none" stroke={darken(skin,.6)} strokeWidth={r*.3} opacity={.5} transform={`translate(0 ${-r*.18})`}/>
  </g>
  <path d={al} fill="none" stroke={INK} strokeWidth={r*.13} {...R}/>
  <path d={`M${x-r*1.05} ${lL+r*.02}C${x-r*.4} ${mix(lR,lL,.6)-r*.18} ${x+r*.4} ${mix(lR,lL,.4)-r*.18} ${x+r*1.08} ${Math.max(lR,y+r*.1)}`} fill="none" stroke={INK} strokeWidth={r*.3} {...R}/>
  <path d={browD} fill="none" stroke={brow??INK} strokeWidth={r*.5} {...R}/>
  {ang>.5&&<path d={`M${x+r*.3} ${by-r*.9}q${r*.4} ${r*.3} ${r*.5} ${r*.8}M${x+r*.75} ${by-r*.6}q${r*.25} ${r*.2} ${r*.3} ${r*.6}`} fill="none" stroke={brow??INK} strokeWidth={r*.13} opacity={c01((ang-.5)*2)} {...R}/>}
 </g>;
};

// ---- damage (no gore): parted-fur claw scratches, dust smudge, bruise tint ----
export const Scratch:React.FC<{x:number;y:number;a:number;l:number;k:number;tn:Tone}>=({x,y,a,l,k,tn})=>k<=0?null:<g opacity={c01(k*1.6)} transform={`translate(${x} ${y}) rotate(${a})`}>
 {[-1,0,1].map(i=><g key={i} transform={`translate(${i*l*.16} ${i*l*.05})`}><path d={`M0 0Q${l*.1} ${l*.5} ${-l*.04} ${l}`} fill="none" stroke={tn.deep} strokeWidth={l*.075} {...R}/><path d={`M0 0Q${l*.1} ${l*.5} ${-l*.04} ${l}`} fill="none" stroke={lighten(tn.base,.55)} strokeWidth={l*.03} transform={`translate(${-l*.018} 0)`} {...R}/></g>)}
</g>;
export const Smudge:React.FC<{x:number;y:number;r:number;k:number}>=({x,y,r,k})=>k<=0?null:<g opacity={.32*c01(k*1.4)} style={{mixBlendMode:'multiply'}}>{[0,1,2,3].map(i=><ellipse key={i} cx={x+(hs(i,x)-.5)*r} cy={y+(hs(i,y)-.5)*r*.6} rx={r*(.35+.3*hs(i,7))} ry={r*(.2+.15*hs(i,9))} fill="#6B5A48"/>)}</g>;

// ---- shared mouth pieces ----
export const fang=(x:number,y:number,l:number,w:number,dir:1|-1,lean=0)=>`M${f1(x-w/2)} ${f1(y)}Q${f1(x-w*.35+lean*.3)} ${f1(y+dir*l*.6)} ${f1(x+lean)} ${f1(y+dir*l)}Q${f1(x+w*.42+lean*.3)} ${f1(y+dir*l*.5)} ${f1(x+w/2)} ${f1(y)}Z`;
export const TEETH='#FFF8E6',GUM='#C94D63',MOUTH='#4A1420',TONGUE='#E8798C';
