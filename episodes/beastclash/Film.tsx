// Beast Clash Shorts, engine v2 (2026-11-14). Same case.json contract as v1 (build.py from specs/<id>.json):
// face-off (frame 0, both animals already mid-charge) -> 3 stat reveals in the habitat (count-up + bars, animals react)
// -> "Who wins? A or B" -> clash (charge, rear, strike/dodge, impact, counter, finisher) -> verdict -> loop.
// Characters: Rig.tsx. Habitats: 3 parallax layers + foreground + weather. Impact frames last 4 frames and are
// >= 20 frames apart (flash screening: fewer than 3 flash pairs in any second). Previous engine: Film_v5keep.tsx.bak.
import React from 'react';
import {AbsoluteFill,continueRender,delayRender,staticFile,useCurrentFrame,spring} from 'remotion';
import {pose,Kind,P,INK,PAPER,GOLD,RED,TEAL} from './Beasts';
import {Animal,GEO,headPos,PX} from './Rig';
import CH from './choreo.json';
import ABOX from './artbox.json';
import {ExtremeAnimal,Cutaway,CUT_ZOOM,paperFlat} from './fx';
import type {XFx} from './fx';   // measured art extents (Sheet.tsx BoxCal, render.cjs boxcal)
import {noise2D} from '@remotion/noise';

const loading=typeof document==='undefined'?null:delayRender('fonts');
if(loading!==null)Promise.all([['Lilita','LilitaOne-Regular.ttf'],['Quiet Sans','Pretendard-ExtraBold.woff2']].map(async([fam,file])=>{const f=await new FontFace(fam,`url(${staticFile('fonts/'+file)})`).load();document.fonts.add(f);})).then(()=>continueRender(loading));

type Side='a'|'b';type Pt=[number,number];
type Shot={s:string;who?:Side;tank?:boolean;pin?:boolean};
type Line={id:string;mode:string;k?:number;stat?:number;comp?:string;shots?:Shot[];from:number;dur:number;onset:number;offset:number;shown:string|null};
type Val={big:string;small:string;cond?:string;conv?:string};
type Stat={label:string;a?:Val;b?:Val;win:Side;note?:string};
type Bg='ice'|'jungle'|'scrub'|'ocean'|'savanna'|'river';
export type Case={id:string;a:Kind;b:Kind;winner:Side;bg:Bg;title:[string,string];tag?:[string,string];stats:Stat[];verdict:{head:string;name:string;note:string;note2?:string;pop1?:string;pop2?:string};lines:Line[];subs:{s:number;e:number;text:string;line?:string}[];n:number;format?:string;engine?:number;mask?:boolean;keys?:{a:string[];b:string[]}};

const clamp01=(u:number)=>Math.max(0,Math.min(1,u));
const ease=(u:number)=>{u=clamp01(u);return u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2;};
const kf=(t:number,pts:[number,number][],lin=false)=>{if(t<=pts[0][0])return pts[0][1];for(let i=1;i<pts.length;i++){const [a,va]=pts[i-1],[b,vb]=pts[i];if(t<=b){const u=(t-a)/(b-a);return va+(vb-va)*(lin?u:ease(u));}}return pts[pts.length-1][1];};
const pop=(f:number)=>f<0?0:spring({frame:f,fps:30,config:{damping:12,stiffness:240,mass:.7}});
const rnd=(i:number)=>{const x=Math.sin(i*127.1+311.7)*43758.5453;return x-Math.floor(x);};
const GROUND=1240;

// ---------------- engine v3 motion (2026-11-16). Opt-in per case: engine >= 3. A case without it renders exactly as v2. ----------------
// research/animation_absorb_2026-11-16.md #1-3: hit-stop time remap, trauma camera shake (@remotion/noise), anticipation/overshoot
// curves and a second-order follower with the response coefficient r. All closed-form or fixed-window re-integration: frame-pure.
const v3=(c:Case)=>(c.engine??2)>=3;
// engine 4 (owner 11-16, fx/INTEGRATION.md): adult-cartoon extremes. Every impact flattens the receiver (paperFlat) and cuts to a
// reaction insert (Cutaway, CUT_LEN frames after the hit-stop) when the receiver has an extreme face (XK); rage on the attacker in the
// wind-up, dazed after. Other species get the body FX only. mix.py writes the same insert windows to fx_events.json for the gates.
const x4=(c:Case)=>(c.engine??2)>=4;
const pace2=(c:Case)=>((c as {pace?:number}).pace??1)>=2;   // pace 2 (owner 11-18): fewer, longer shots; energy from motion inside the shot
const NO_RAGE=new Set(['hippo']);   // hippo rage brow reads as a black 'hat' at phone size (fx author caveat)
const rage=(c:Case,r:Side):XFx=>NO_RAGE.has(kindOf(c,r))?{}:{expr:'rage',k:1,wobble:.8,steam:.7};
const XK=new Set(['lion','tiger','grizzly','gorilla','hippo','croc','elephant','rhino','orca','shark','polar','jaguar','anaconda']);   // art/extreme.tsx overlays (hippo/croc need the art v3 body: B passes art)
const CUT_LEN=12;
// coordinator 11-16 (bc005v2 sheet): the corner insets read small and cropped. Engine 4 cuts to a full-frame face ECU on the hit-stop
// instead (ECU_LEN frames from contact+1) and drops that contact's impact frames, so the cut count (bg-change ceiling) stays the same.
// silhouette-shot spread per long-bodied species (anaconda: the strike snap stretches the snake ahead of its rig head, so it needs room)
const LOW_SPREAD:Record<string,number>={anaconda:.78,croc:.65,cobra:.78};
const ECU_LEN=7,ECU_Z=3.4,BOIL=true;
const LOWB=new Set(['croc','anaconda']);   // long low bodies: a full 'rear' tips them nose-down off the ground (bc005v2 6.5 s)
const C1=1.70158;
const inBack=(u:number,k=C1)=>{u=clamp01(u);return (k+1)*u*u*u-k*u*u;};          // anticipation: dips below 0 before it goes
const outBack=(u:number,k=C1)=>{u=clamp01(u);const v=u-1;return 1+(k+1)*v*v*v+k*v*v;}; // overshoot past 1, settles back
const stopFrames=(pw:number)=>Math.round(3+5*pw);   // 3..8 frames at 30 fps (light .3, heavy .6, finisher 1)
type Stop=[number,number,number];                    // [real hit frame, stop frames, power]
// action time for real frame T: frozen during each stop, then it catches up so the next hit keeps its real frame and the shot still ends at D
const hitWarp=(T:number,D:number,stops:Stop[])=>{let a0=0,r0=0;
 for(const [h,sf] of stops){if(T<h)return a0+(T-r0)*(h-a0)/Math.max(1,h-r0);if(T<h+sf)return h;a0=h;r0=h+sf;}
 return a0+(T-r0)*(D-a0)/Math.max(1,D-r0);};
const inStop=(T:number,stops:Stop[])=>stops.find(([h,sf])=>T>=h&&T<h+sf);
const stopJitter=(T:number,stops:Stop[],amp=12)=>{const q=inStop(T,stops);if(!q)return 0;const u=T-q[0];return amp*(1-u/q[1])*(u%2?1:-1);};
// Eiserloh trauma: each hit adds trauma when the stop ends (camera holds still during the stop); shake = trauma^2 x noise
const trauma=(T:number,stops:Stop[])=>Math.min(1,stops.reduce((a,[h,sf,pw])=>T<h+sf?a:a+Math.max(0,(.3+.6*pw)-(T-h-sf)*.045),0));
type Shk={x:number;y:number;r:number};
const shakeAt=(T:number,f:number,stops:Stop[],dir:number):Shk=>{if(inStop(T,stops))return {x:0,y:0,r:0};const k=trauma(T,stops)**2,fr=.45;
 const kick=stops.some(([h,sf])=>T>=h+sf&&T<h+sf+2)?.6*30*k*dir:0;
 return {x:30*k*noise2D('bcx',f*fr,0)+kick,y:30*k*noise2D('bcy',f*fr,0),r:2.4*k*noise2D('bcr',f*fr,0)};};
// second-order dynamics (t3ssel8r): f Hz, damping z, response r (r<0 anticipates, r>1 overshoots); re-integrated over a fixed window each frame
const follow2=(x:(t:number)=>number,t:number,f=3,z=.35,r=1.4,win=24)=>{const k1=z/(Math.PI*f),k2=1/((2*Math.PI*f)**2),k3=r*z/(2*Math.PI*f),dt=1/30,k2s=Math.max(k2,dt*dt/2+dt*k1/2,dt*k1);
 let y=x(t-win),yd=0,xp=y;for(let u=t-win+1;u<=t;u++){const xv=x(u),xd=(xv-xp)/dt;xp=xv;y+=dt*yd;yd+=dt*(xv+k3*xd-y-k1*yd)/k2s;}return y;};
const HEAVY=new Set(['elephant','rhino','hippo','croc','walrus']);
// v3 subject rule (owner 11-16): the animal a caption names must be the one on screen. The last animal named in the current line's
// captions so far (case.keys from the compiler) picks the solo framing; null when the line has not named one yet.
const sideIn=(c:Case,text:string):Side|null=>{const s=' '+text.toLowerCase().replace(/[^a-z ]/g,' ')+' ';let best:Side|null=null,at=-1;
 for(const r of ['a','b'] as Side[])for(const k of c.keys?.[r]??[]){const i=s.lastIndexOf(' '+k+' ');if(i>at){at=i;best=r;}}return best;};
const cueSubj=(c:Case,f:number,line:string):Side|null=>{const sec=f/30;let r:Side|null=null;for(const q of c.subs){if(q.s>sec)break;if(q.line!==line)continue;const x=sideIn(c,q.text);if(x)r=x;}return r;};
// v3 framing rule (owner 11-16): every animal on screen is whole. A body box from GEO (+30% sideways for art v3 fins/tails/strikes, rearing
// adds height), fitted into 920 x 980 px (80 px side margin for the trauma shake; captions start at 1330). post.mask_checks measures it.
type Box=[number,number,number,number];
type AB={reach:number;back:number;top:number;top_rear:number;bot:number};
const boxOf=(c:Case,r:Side,x:number,y=0,face?:Side,rear=0,sc=1):Box=>{const k=kindOf(c,r),G={...GEO[k],sc:GEO[k].sc*sc},A=(ABOX as Record<string,AB>)[k],f=(face??r)==='a'?1:-1,w=HAB[c.bg].water?86:0,m=1.04;
 const re=A?A.reach*m:G.reach*1.3,bk=A?A.back*m:G.back*1.3,tp=A?(A.top+(A.top_rear-A.top)*clamp01(rear))*m:G.top*(1.18+.75*rear),bt=A?A.bot*m:30/G.sc;
 const pd=1;   // anaconda / jaguar now have measured boxes in artbox.json (render.cjs boxcal, 11-17)   // the snake's S-curve poses run past its measured box (bc002v2 edge crops)
 return [Math.min(x+f*re*pd*G.sc,x-f*bk*pd*G.sc),GROUND-y-w-tp*G.sc,Math.max(x+f*re*pd*G.sc,x-f*bk*pd*G.sc),GROUND-y-w+bt*G.sc];};
// fit the boxes into 1000 x 980 px (40 px side margin = the 30 px trauma shake + 10); an angled look (Look) shrinks it 7% more
// declared partial framing (CTO 11-17): a long body is framed by its front half (head plus front coils); the tail runs off the tail side
const partBox=(c:Case,q:Side,b:Box,face?:Side):Box=>{if(!((c as {long?:Side[]}).long??[]).includes(q))return b;const f=(face??q)==='a'?1:-1,len=b[2]-b[0];return f>0?[b[2]-len*.85,b[1],b[2],b[3]]:[b[0],b[1],b[0]+len*.85,b[3]];};
// a long body hit in a single-animal shot keeps its head forward: the hit pose's strike -0.4 and rise .5 coil it to ~0.49 of the
// frame (bc002v2 f5-9, f383), under the 55 % solo width
const keepLong=(p:PX):PX=>({...p,strike:Math.max(0,p.strike??0),rise:Math.min(p.rise??0,.2)} as PX);
const LONGS=(c:Case,q:Side)=>((c as {long?:Side[]}).long??[]).includes(q);
const headRegion=(c:Case,q:Side,b:Box,face:Side|undefined,hx:number,sc:number,mh=260,mt=300):Box=>{const A=(ABOX as Record<string,AB>)[kindOf(c,q)],G=GEO[kindOf(c,q)],f=(face??q)==='a'?1:-1;
 const L=((A?A.reach+A.back:G.reach+G.back))*sc,x1=hx+f*mh*sc,x0=hx-f*(L/3+mt*sc);return [Math.min(x0,x1),b[1],Math.max(x0,x1),b[3]];};
// the region at this frame joined with the region 3 frames ahead: the camera leads the head smoothly instead of jumping with it
const headRegions=(c:Case,q:Side,b:Box,face:Side|undefined,hx:number,hx3:number,sc:number,spd=0,mh=260,mt=300):Box=>{const r0=headRegion(c,q,b,face,hx,sc,mh,mt),r1=headRegion(c,q,b,face,hx3,sc,mh,mt),v=Math.abs(hx3-hx)+spd;   // a fast head (strike snap) gets a speed margin
 return [Math.min(r0[0],r1[0])-v,b[1],Math.max(r0[2],r1[2])+v,b[3]];};
const fitBoxes=(bx:Box[],zmax:number,sy=820,tight=1):Cam=>{const l=Math.min(...bx.map(b=>b[0])),t=Math.min(...bx.map(b=>b[1])),r=Math.max(...bx.map(b=>b[2])),b=Math.max(...bx.map(q=>q[3]));
 const z=Math.min(zmax,1000/(1.03*(r-l)),980/(1.03*(b-t)))*tight;return at([(l+r)/2,(t+b)/2],540,sy,z);};
// v3 looks (owner 11-16: no repeated screens): every camera block gets its own background tone and angle by its index in the film.
// rx = perspective tilt (negative = low angle from below, positive = high/overhead), rz = dutch roll. Same look in the mask pass.
type Look={tone?:string;rx:number;rz:number};
const LOOK_TONES=['#7C5CE0','#F2A51E','#22A58A','#DE5B4B','#2E86DE','#E056A0','#8E44AD','#16A085'];
const lookOf=(g:number):Look=>g===0?{rx:0,rz:0}:{tone:LOOK_TONES[g%8],rx:[0,-10,9,-7,12][g%5],rz:[0,-5,5,3,-4,6,-3][g%7]};   // habitat only for the opening/loop two-shot (g 0); every other block a new tone + angle
const lookCss=(L?:Look)=>L&&(L.rx||L.rz)?`perspective(1500px) rotateX(${L.rx}deg) rotateZ(${L.rz}deg)`:'';
const gaitOf=(k:Kind,p:PX):PX=>p.stride>.7?{...p,gait:HEAVY.has(k)?'trot':'gallop'}:p.stride>.15?{...p,gait:'walk'}:p;
const R={strokeLinecap:'round' as const,strokeLinejoin:'round' as const};
const txt:React.CSSProperties={fontFamily:'Lilita',color:PAPER,WebkitTextStroke:`12px ${INK}`,paintOrder:'stroke fill',textAlign:'center',lineHeight:1,whiteSpace:'pre-line'};
const kindOf=(c:Case,r:Side)=>r==='a'?c.a:c.b;
const other=(r:Side):Side=>r==='a'?'b':'a';
const dirOf=(r:Side)=>r==='a'?1:-1;

// ---------------- habitats ----------------
type Hab={sky:string[];far:string;farLit:string;mid:string;midLit:string;g:string;g2:string;edge:string;line:string;dust:string;deb:string[];strip?:string;water?:boolean};
const HAB:Record<Bg,Hab>={
 ice:{sky:['#4F9FDD','#B5DEF6','#EAF7FD'],far:'#9BBCE0',farLit:'#EDF6FC',mid:'#A6CDE9',midLit:'#F4FBFF',g:'#EAF5FC',g2:'#A9CFE8',edge:'#A9D5EE',line:'#A3CBE2',dust:'#FFFFFF',deb:['#FFFFFF','#BFE3F7','#8EC9EE'],strip:'#2F7FB8'},
 jungle:{sky:['#6DBE9A','#C6E8B0','#F2F7C8'],far:'#5FA77A',farLit:'#7DBE8C',mid:'#2C7444',midLit:'#44995A',g:'#8C6A44',g2:'#644A2E',edge:'#6E5235',line:'#5D4429',dust:'#E8DCC0',deb:['#3F9154','#8C6A44','#C9D96A'],strip:'#4E8FA0'},
 scrub:{sky:['#EE8F54','#F8CF8A','#FBE9BE'],far:'#C4835A',farLit:'#DFA574',mid:'#6E5236',midLit:'#8E9A4C',g:'#D7AE6C',g2:'#B0854A',edge:'#BF9455',line:'#A07A40',dust:'#F3E2BC',deb:['#B48A55','#8A6A3C','#E8D29A']},
 savanna:{sky:['#5FAEE6','#C9E7F2','#F6EFC2'],far:'#96AE78',farLit:'#B4C790',mid:'#5E4B30',midLit:'#7C9A44',g:'#D9C26E',g2:'#AE9446',edge:'#C2A955',line:'#9C843C',dust:'#EFE2B0',deb:['#B79C4C','#8E7A3A','#F1E3A5']},
 river:{sky:['#7CC2E6','#D2ECDD','#EEF4C4'],far:'#6FA873',farLit:'#8EBF86',mid:'#3F7C4C',midLit:'#5B9A58',g:'#A1825A',g2:'#6F5336',edge:'#7E6140',line:'#6A5034',dust:'#CFEAF2',deb:['#7FC4D8','#9A7B55','#DFF3F7'],strip:'#3F93B4'},
 ocean:{sky:['#7FD8EA','#2A93C4','#0B3F6B'],far:'#1F79A8',farLit:'#3A97C2',mid:'#125882',midLit:'#1C6E9C',g:'#0D4470',g2:'#082C4C',edge:'#0A3558',line:'#1C6E9C',dust:'#E4F8FF',deb:['#E4F8FF','#A9E4F4','#FFFFFF'],water:true},
};
const ridge=(seed:number,x0:number,x1:number,base:number,amp:number,step:number,jag:boolean)=>{let d=`M${x0} ${base+900}L${x0} ${base}`,px=x0,py=base;
 for(let x=x0+step,i=0;x<=x1;x+=step,i++){const y=base-amp*(.3+.7*rnd(seed+i))*(i%2?1:.45);d+=jag?`L${x} ${y}`:`Q${(px+x)/2} ${Math.min(py,y)-amp*.25} ${x} ${y}`;px=x;py=y;}
 return d+`L${x1} ${base+900}Z`;};
const BG:React.FC<{bg:Bg;cx:number;f:number}>=({bg,cx,f})=>{
 const H=HAB[bg],hz=GROUND-170,p=(k:number)=>`translate(${-cx*k} 0)`,X0=-1500,X1=2600,S7={stroke:INK,strokeWidth:7,...R};
 const tree=(x:number,i:number,sc=1)=><g key={x} transform={`translate(${x} ${hz+30}) scale(${sc})`}><path d={`M-14 0C-8 -120 -30 -200 -50 -270M-6 -150C20 -200 50 -230 80 -250`} fill="none" stroke={INK} strokeWidth={34} {...R}/><path d={`M-14 0C-8 -120 -30 -200 -50 -270M-6 -150C20 -200 50 -230 80 -250`} fill="none" stroke={H.mid} strokeWidth={20} {...R}/>
  <path d={`M-260 -270C-240 -350 -120 -380 -20 -360C80 -390 200 -350 230 -280C150 -262 -160 -250 -260 -270Z`} fill={H.midLit} {...S7}/><path d={`M-230 -282C-120 -296 110 -300 210 -288C150 -266 -160 -256 -230 -282Z`} fill={H.mid} opacity={.45}/></g>;
 return <svg width={1080} height={1920} style={{position:'absolute',overflow:'visible'}}>
  <defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={H.sky[0]}/><stop offset=".6" stopColor={H.sky[1]}/><stop offset="1" stopColor={H.sky[2]}/></linearGradient>
   <linearGradient id="gr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={H.g}/><stop offset="1" stopColor={H.g2}/></linearGradient></defs>
  <rect x={X0} y={-1400} width={X1-X0} height={H.water?4400:hz+1420} fill="url(#sky)"/>
  {H.water?<>
   <g transform={p(.06)} opacity={.5}>{[0,1,2,3,4,5,6].map(i=><path key={i} d={`M${-300+i*300+40*Math.sin(f*.02+i)} -300L${-520+i*330+60*Math.sin(f*.017+i*2)} 1700h${150+i%3*50}L${-180+i*300+40*Math.sin(f*.02+i)} -300Z`} fill="#D9F6FF" opacity={.16+.06*(i%2)}/>)}</g>
   <g transform={p(.12)}><path d={ridge(3,X0,X1,GROUND+150,420,210,true)} fill={H.far}/><path d={ridge(9,X0,X1,GROUND+200,280,150,true)} fill={H.farLit} opacity={.5}/></g>
   <g transform={p(.4)}><path d={ridge(21,X0,X1,GROUND+210,230,150,false)} fill={H.mid} {...S7}/><path d={ridge(21,X0+30,X1,GROUND+250,170,150,false)} fill={H.midLit} opacity={.5}/></g>
   <g transform={p(.7)}>{[-1300,-860,-430,10,450,890,1320,1760,2200].map((x,i)=><g key={x}>{[0,1,2].map(j=>{const bx=x+j*70-70,hh=330+((i+j)%3)*120,sw=26*Math.sin(f*.05+i+j);return <g key={j}>
     <path d={`M${bx} ${GROUND+420}C${bx-30+sw} ${GROUND+420-hh*.4} ${bx+40+sw} ${GROUND+420-hh*.7} ${bx+sw} ${GROUND+420-hh}`} fill="none" stroke={INK} strokeWidth={26} {...R}/><path d={`M${bx} ${GROUND+420}C${bx-30+sw} ${GROUND+420-hh*.4} ${bx+40+sw} ${GROUND+420-hh*.7} ${bx+sw} ${GROUND+420-hh}`} fill="none" stroke={j%2?'#2E8C6A':'#1F7458'} strokeWidth={14} {...R}/>
     {[.3,.5,.7,.9].map((u,q)=><ellipse key={q} cx={bx+sw*u+(q%2?34:-34)} cy={GROUND+420-hh*u} rx={38} ry={13} fill={q%2?'#3DA57C':'#2E8C6A'} stroke={INK} strokeWidth={6} transform={`rotate(${q%2?-28:28} ${bx+sw*u+(q%2?34:-34)} ${GROUND+420-hh*u})`}/>)}</g>;})}</g>)}</g>
   <g transform={p(1)}><path d={ridge(40,X0,X1,GROUND+330,110,170,false)} fill="url(#gr)" {...S7}/>{Array.from({length:14}).map((_,i)=>{const x=X0+i*300+rnd(i)*120,y=GROUND+330-20*rnd(i+3);return <g key={i}>{i%2?<path d={`M${x} ${y}q-34 -100 10 -170q34 56 24 170M${x+56} ${y+8}q34 -80 0 -136q-34 44 -24 136M${x-50} ${y+6}q-10 -70 20 -100q20 40 10 100`} fill={i%4===1?'#E8776C':'#F2B24E'} {...S7}/>:<><path d={`M${x-90} ${y+20}q20 -110 100 -120q90 -6 110 120Z`} fill={H.midLit} {...S7}/><path d={`M${x+10} ${y+16}q30 -70 90 -40q14 20 20 44Z`} fill={H.mid}/></>}</g>;})}</g>
  </>:<>
   <g transform={p(.05)}><circle cx={790} cy={hz-560} r={210} fill="#FFF8DC" opacity={.3}/><circle cx={790} cy={hz-560} r={118} fill="#FFF8DC"/>
    {[[-200,hz-640,1.2],[420,hz-470,.9],[1150,hz-700,1.4],[1700,hz-520,1]].map(([x,y,s],i)=><g key={i} transform={`translate(${x+f*.25} ${y}) scale(${s})`} fill="#FFFFFF" opacity={.75}><ellipse cx={0} cy={0} rx={150} ry={34}/><ellipse cx={-50} cy={-26} rx={70} ry={36}/><ellipse cx={46} cy={-34} rx={86} ry={46}/></g>)}</g>
   <g transform={p(.12)}><path d={ridge(3,X0,X1,hz,bg==='ice'?360:bg==='scrub'?260:230,bg==='ice'?170:260,bg==='ice'||bg==='scrub')} fill={H.far}/><path d={ridge(3,X0+26,X1,hz,bg==='ice'?360:bg==='scrub'?260:230,bg==='ice'?170:260,bg==='ice'||bg==='scrub')} fill={H.farLit} opacity={bg==='ice'?.85:.45} transform="translate(0 44)"/><path d={ridge(11,X0,X1,hz,120,140,false)} fill={H.far} opacity={.7}/></g>
   {H.strip&&<g><rect x={X0} y={hz-16} width={X1-X0} height={90} fill={H.strip} {...S7}/>{Array.from({length:22}).map((_,i)=><path key={i} d={`M${X0+i*190+((f*1.4)%190)} ${hz+10+(i%3)*20}h${60+(i%2)*40}`} stroke="#FFFFFF" strokeWidth={6} opacity={.55} {...R}/>)}</g>}
   <g transform={p(.38)}>{bg==='ice'?[-1100,-640,-150,330,830,1300,1800].map((x,i)=>{const w=300+(i%3)*90,h=250+(i%2)*150,y=hz+34;return <g key={x}><path d={`M${x} ${y}L${x+w*.18} ${y-h*.7}L${x+w*.42} ${y-h}L${x+w*.62} ${y-h*.78}L${x+w*.8} ${y-h*.9}L${x+w} ${y}Z`} fill={H.midLit} {...S7}/><path d={`M${x+w*.42} ${y-h}L${x+w*.62} ${y-h*.78}L${x+w*.8} ${y-h*.9}L${x+w} ${y}L${x+w*.5} ${y}Z`} fill={H.mid}/><path d={`M${x+w*.42} ${y-h}L${x+w*.5} ${y}`} stroke={INK} strokeWidth={5} opacity={.5}/><path d={`M${x} ${y}L${x+w*.18} ${y-h*.7}L${x+w*.42} ${y-h}L${x+w*.62} ${y-h*.78}L${x+w*.8} ${y-h*.9}L${x+w} ${y}Z`} fill="none" {...S7}/></g>;})
    :bg==='jungle'||bg==='river'?[-1200,-800,-380,60,470,900,1330,1760,2150].map((x,i)=><g key={x}><path d={`M${x} ${hz+40}C${x+20} ${hz-300} ${x-20} ${hz-520} ${x+10} ${hz-760}`} stroke={INK} strokeWidth={bg==='river'?40:64} fill="none" {...R}/><path d={`M${x} ${hz+40}C${x+20} ${hz-300} ${x-20} ${hz-520} ${x+10} ${hz-760}`} stroke="#5B4A33" strokeWidth={bg==='river'?26:50} fill="none" {...R}/>
      {[0,1,2].map(j=><ellipse key={j} cx={x+(j-1)*150} cy={hz-(bg==='river'?520:700)-j%2*90+8*Math.sin(f*.04+i+j)} rx={190} ry={130} fill={j%2?H.mid:H.midLit} {...S7}/>)}
      {bg==='river'&&[0,1,2,3].map(j=><path key={'r'+j} d={`M${x+180+j*34} ${hz+40}q${10*Math.sin(f*.05+j+i)} -90 ${-6+j*6} -${150+j%2*50}`} stroke={H.mid} strokeWidth={12} fill="none" {...R}/>)}</g>)
    :[-1150,-560,40,610,1220,1840].map((x,i)=>tree(x,i,.9+(i%2)*.35))}</g>
   <g transform={p(1)}>
    <path d={`M${X0} ${hz+52}${Array.from({length:28}).map((_,i)=>`L${X0+i*150+60} ${hz+52+(i%2?10:-8)*rnd(i+5)}`).join('')}L${X1} ${hz+52}V3400H${X0}Z`} fill="url(#gr)" {...S7}/>
    <path d={`M${X0} ${hz+52}H${X1}`} stroke={H.edge} strokeWidth={26} opacity={.6}/>
    {Array.from({length:11}).map((_,i)=>{const x=X0+i*380+rnd(i+90)*160,y=hz+330+rnd(i+95)*300,s=.8+rnd(i+97)*.7;return bg==='ice'?<g key={'b'+i} transform={`translate(${x} ${y}) scale(${s})`}><path d="M-130 0L-100 -90L-20 -130L70 -100L140 0Z" fill={H.midLit} {...S7}/><path d="M-20 -130L70 -100L140 0L10 0Z" fill={H.mid}/><path d="M-130 0H140" stroke={H.g2} strokeWidth={14} opacity={.8}/></g>:<g key={'b'+i} transform={`translate(${x} ${y}) scale(${s})`}><path d="M-110 0q10 -90 100 -96q100 -2 116 96Z" fill={H.edge} {...S7}/><path d="M10 -4q30 -60 80 -40q20 16 24 40Z" fill={H.g2} opacity={.7}/></g>;})}
    {Array.from({length:12}).map((_,i)=><ellipse key={'s'+i} cx={X0+i*350+rnd(i+70)*200} cy={hz+260+rnd(i+80)*520} rx={300+rnd(i)*160} ry={34+rnd(i+3)*24} fill={H.g2} opacity={.45}/>)}
    {Array.from({length:60}).map((_,i)=>{const x=X0+i*70+rnd(i)*90,y=hz+120+rnd(i+40)*640,k=[0,1,0,2,1,0,3,1][i%8];
     return bg==='ice'?(k<2?<path key={i} d={`M${x} ${y}l${90+rnd(i)*80} ${22}l${50} -18l${110} ${30}`} fill="none" stroke={H.line} strokeWidth={7} {...R}/>:k===2?<g key={i}><path d={`M${x} ${y}q70 -64 150 0Z`} fill="#FFFFFF" {...S7}/><path d={`M${x+60} ${y-4}q50 -30 84 2Z`} fill={H.g2}/></g>:<g key={i}><path d={`M${x} ${y}l26 -110l34 60l24 -84l40 134Z`} fill={H.midLit} {...S7}/><path d={`M${x+60} ${y-50}l24 -84l40 134Z`} fill={H.mid}/></g>)
      :bg==='jungle'||bg==='river'?(k<2?<path key={i} d={`M${x} ${y}q-34 -70 -70 -70M${x} ${y}q0 -90 10 -100M${x} ${y}q40 -64 76 -60`} fill="none" stroke={H.midLit} strokeWidth={14} {...R}/>:k===2?<ellipse key={i} cx={x} cy={y} rx={70} ry={26} fill={H.edge} {...S7}/>:<path key={i} d={`M${x} ${y}h150`} stroke={H.line} strokeWidth={8} {...R}/>)
      :(k<2?<path key={i} d={`M${x} ${y}l-16 -46M${x} ${y}l4 -58M${x} ${y}l22 -44`} stroke={H.line} strokeWidth={8} {...R}/>:k===2?<path key={i} d={`M${x} ${y}q10 -44 60 -40q50 -6 56 40Z`} fill={H.edge} {...S7}/>:<path key={i} d={`M${x} ${y}h120`} stroke={H.line} strokeWidth={7} opacity={.7} {...R}/>);})}
   </g>
  </>}
 </svg>;
};
const Weather:React.FC<{bg:Bg;f:number;near?:boolean}>=({bg,f,near})=>{const n=near?10:34,H=HAB[bg];
 return <svg width={1080} height={1920} style={{position:'absolute',filter:near?'blur(5px)':undefined}}>{Array.from({length:n}).map((_,i)=>{const k=near?2.4:1,sp=(2+(i%4))*k;
  const x=((i*157+f*(bg==='ice'?2.2:1.1)*(i%2?1:-.5)*k)%1240+1240)%1240-80,dn=bg==='ice'||bg==='jungle',y0=((i*263+f*sp*(dn?1:-.6))%2000+2000)%2000-40,r=(near?16:5)+(i%3)*(near?8:3);
  return bg==='ocean'?<circle key={i} cx={x+10*Math.sin(f*.1+i)} cy={y0} r={r*.9} fill="none" stroke="#E4F8FF" strokeWidth={near?6:3} opacity={.7}/>
   :bg==='ice'?<circle key={i} cx={x} cy={y0} r={r} fill="#FFFFFF" opacity={.92}/>
   :bg==='jungle'?<path key={i} d={`M${x} ${y0}q${r*2} ${-r*2} ${r*4} 0q${-r*2} ${r*2} ${-r*4} 0Z`} fill={i%2?'#C9D96A':'#5DAA5E'} opacity={.85} transform={`rotate(${f*3+i*40} ${x} ${y0})`}/>
   :<circle key={i} cx={x} cy={y0} r={r*.8} fill={H.dust} opacity={.6}/>;})}
  {bg==='ice'&&!near&&[0,1,2,3].map(i=><path key={'w'+i} d={`M${((f*26+i*420)%1700)-400} ${380+i*310}h${220+i*40}`} stroke="#FFFFFF" strokeWidth={7} opacity={.5} {...R}/>)}
 </svg>;};
const Fore:React.FC<{bg:Bg;cx:number}>=({bg,cx})=>{const H=HAB[bg],o=-cx*1.5;
 return <svg width={1080} height={1920} style={{position:'absolute',overflow:'visible',filter:'blur(4px)'}}><g transform={`translate(${o} 0)`}>
  {[-1400,-700,0,700,1400,2100].map((x,i)=>bg==='jungle'||bg==='river'?<path key={x} d={`M${x} 1960C${x+60} 1760 ${x+200} 1700 ${x+330} 1690C${x+280} 1790 ${x+240} 1880 ${x+260} 1960Z`} fill="#1E5233" opacity={.9}/>
   :bg==='ocean'?<path key={x} d={`M${x} 1960C${x+20} 1800 ${x+110} 1730 ${x+90} 1640C${x+170} 1740 ${x+190} 1850 ${x+210} 1960Z`} fill="#062640" opacity={.85}/>
   :<path key={x} d={`M${x} 1960C${x+90} 1790 ${x+330} 1760 ${x+520} 1960Z`} fill={bg==='ice'?'#FFFFFF':H.g2} opacity={.95}/>)}</g></svg>;};

// ---------------- camera + world ----------------
type Cam={cx:number;fy:number;sy:number;z:number};
const at=(P:readonly [number,number],px:number,py:number,z:number):Cam=>({cx:P[0]-540-(px-540)/z,fy:P[1],sy:py,z});
type Imp={k:number;x:number;y:number;sil?:boolean;gold?:boolean}|null;   // gold (v3): all 4 frames are ink silhouettes on one gold ground with ink rays, so a hit reads as one impact beat (2 picture changes, not 3)   // impact frame: k 0,1 = ink silhouettes on white; 2,3 = colour burst
const World:React.FC<{c:Case;cam:Cam;sh?:number;sk?:Shk;imp?:Imp;ik?:boolean;whip?:number;over?:React.ReactNode;burst?:string;look?:Look;children:React.ReactNode}>=({c,cam,sh=0,sk,imp=null,ik=false,whip=0,over,burst:burst0,look,children})=>{
 const burst=burst0??look?.tone,lk=lookCss(look);
 const f=useCurrentFrame(),dx=sk?sk.x+6*Math.sin(f*.09):sh*Math.sin(f*2.3)*(f%2?1:-1)+6*Math.sin(f*.09),dy=sk?sk.y+4*Math.cos(f*.07):sh*.7*Math.cos(f*1.7)+4*Math.cos(f*.07),rz=sk?.4*Math.sin(f*.05)+sk.r:.4*Math.sin(f*.05)+sh*.06*Math.sin(f*3.1),wb=Math.abs(whip);
 const sil=!!imp&&!!imp.sil;
 if(c.mask)return <AbsoluteFill style={{overflow:'hidden',background:'#000'}}>{(()=>{const ti=look?.tone?LOOK_TONES.indexOf(look.tone):-1,g=imp||ik?250:ti>=0?60+ti*18:look?.tone?215:30;   // shot key (mask pass only): the camera block, for the pre-render cut-rate / shot checks
   return <div data-fx="shotkey" style={{position:'absolute',left:0,top:0,width:24,height:24,background:`rgb(${g},${g},${g})`,zIndex:99}}/>;})()}<AbsoluteFill style={{transform:lk,transformOrigin:'540px 960px'}}><AbsoluteFill style={{transform:`translate(${dx}px,${dy+cam.sy-cam.fy}px) rotate(${rz}deg) scale(${cam.z*1.03})`,transformOrigin:`540px ${cam.fy}px`}}>
  <svg width={1080} height={1920} style={{position:'absolute',overflow:'visible'}}><defs>{(['a','b'] as Side[]).map(r=><filter key={r} id={'mk'+r} x="-50%" y="-50%" width="200%" height="200%"><feFlood floodColor={r==='a'?'#FF0000':'#0000FF'}/><feComposite in2="SourceAlpha" operator="in"/></filter>)}</defs>
   <g transform={`translate(${-cam.cx} 0)`}>{children}</g></svg></AbsoluteFill></AbsoluteFill></AbsoluteFill>;
 return <AbsoluteFill data-cam={cam.z.toFixed(4)} style={{overflow:'hidden',background:INK}}><AbsoluteFill style={{transform:lk||undefined,transformOrigin:'540px 960px'}}>
  <AbsoluteFill style={{transform:`translate(${dx+whip*40}px,${dy+cam.sy-cam.fy}px) rotate(${rz}deg) scale(${cam.z*1.03})`,transformOrigin:`540px ${cam.fy}px`,filter:wb>.05?`blur(${wb*7}px)`:undefined}}>
   {imp?<svg width={1080} height={1920} style={{position:'absolute',overflow:'visible'}}><rect x={-3000} y={-3000} width={7000} height={8000} fill={sil&&!imp.gold?'#FFFFFF':GOLD}/>
     <g transform={`translate(${imp.x-cam.cx} ${imp.y})`}>{Array.from({length:26}).map((_,i)=>{const a=i*13.85*Math.PI/180,r0=sil?230+rnd(i)*160:120,w=.035+.05*rnd(i+9);return <path key={i} d={`M${Math.cos(a)*r0} ${Math.sin(a)*r0}L${Math.cos(a-w)*3600} ${Math.sin(a-w)*3600}L${Math.cos(a+w)*3600} ${Math.sin(a+w)*3600}Z`} fill={sil||imp.gold?INK:(i%2?RED:'#FFFFFF')}/>;})}</g></svg>
    :<><BG bg={c.bg} cx={cam.cx} f={f}/><Weather bg={c.bg} f={f}/>{burst&&<svg width={1080} height={1920} style={{position:'absolute',overflow:'visible'}}><rect x={-3000} y={-3000} width={7000} height={8000} fill={burst} opacity={.86}/><g transform={`translate(540 ${cam.fy})`} opacity={.22}>{Array.from({length:18}).map((_,i)=>{const a=(i*20+f*.8)*Math.PI/180;return <path key={i} d={`M0 0L${Math.cos(a)*3200} ${Math.sin(a)*3200}L${Math.cos(a+.17)*3200} ${Math.sin(a+.17)*3200}Z`} fill="#FFFFFF"/>;})}</g></svg>}</>}
   <svg width={1080} height={1920} style={{position:'absolute',overflow:'visible',filter:sil?'brightness(0)':undefined}}><g transform={`translate(${-cam.cx} 0)`}>{children}</g></svg>
   {!imp&&<Fore bg={c.bg} cx={cam.cx}/>}
  </AbsoluteFill></AbsoluteFill>
  {!imp&&<Weather bg={c.bg} f={f} near/>}
  {over}
  {wb>.05&&<svg width={1080} height={1920} style={{position:'absolute'}}>{Array.from({length:16}).map((_,i)=><path key={i} d={`M-50 ${120*i+40}H1130`} stroke="#FFFFFF" strokeWidth={14} opacity={.35*wb}/>)}</svg>}
 </AbsoluteFill>;
};
// one animal on stage: x = body-centre ground x, y = lift above the ground line
// v3 only: art v3 bodies, plus the art channels dmg (0..1 scuffs, never blood) and expr (forced expression) on top of the pose
type Art={dmg?:number;expr?:'neutral'|'roar'|'hurt'|'smug'};
const B:React.FC<{c:Case;r:Side;x:number;p:PX;t:number;y?:number;sq?:number;ghost?:Pt;face?:Side;tilt?:number;s?:number;vel?:Pt;fx?:Art;xf?:XFx;dark?:boolean}>=({c,r,x,p,t,y=0,sq,ghost,face,tilt,s=1,vel,fx,xf,dark})=>{
 const X4=x4(c)&&!!xf,fl0=(face??r)==='b',cl=(v:number)=>Math.max(-26,Math.min(26,v));
 const xg:XFx|undefined=X4?{boil:BOIL&&!c.mask,boilSeed:r==='a'?3:7,boilAmp:1.4,...xf,lag:xf!.lag??(vel?[cl(-vel[0]*(fl0?-1:1)*.9),cl(-vel[1]*.9)]:undefined)}:undefined;
 const k=kindOf(c,r),G=GEO[k],flip=(face??r)==='b',w=HAB[c.bg].water,fl=w?70+16*Math.sin(t*.09+(r==='a'?0:2)):0;
 // invisible head marker for render.cjs `boxes` (gates: head_overlap): a disk of HEAD_R local units at headPos, in the animal's own frame; paints nothing
 const hp=c.mask?[0,0] as Pt:headPos(k,{...gaitOf(k,p),...fx} as PX,t),hx=x+(flip?-1:1)*hp[0]*G.sc*s,hy=GROUND-y-fl+hp[1]*G.sc*s,hm=Number.isFinite(hx+hy)?<circle data-head={r} cx={hx} cy={hy} r={HEAD_R*G.sc*s} fill="none" stroke="none"/>:null;
 const LB=((c as {long?:Side[]}).long??[]).includes(r);
 if(c.mask&&LB){const d=flip?-1:1,hp=headPos(k,p,t),A=(ABOX as Record<string,AB>)[k],sc=G.sc*s,hx=x+d*hp[0]*sc,hy=GROUND-y-fl+hp[1]*sc,hr=120*sc,L=A?A.reach+A.back:G.reach+G.back,tx=hx-d*(L/3)*sc;   // a third of the body length back from the head
  return <g><g filter={`url(#mk${r})`}>{X4?<ExtremeAnimal kind={k} x={x} y={GROUND-y-fl} s={G.sc*s} flip={flip} p={{...gaitOf(k,p),...fx} as PX} t={t} sq={sq} tilt={tilt} vel={vel} art fx={xg}/>:<Animal kind={k} x={x} y={GROUND-y-fl} s={G.sc*s} flip={flip} p={{...gaitOf(k,p),...fx} as PX} t={t} sq={sq} tilt={tilt} vel={vel} art/>}</g>
   <rect x={hx-hr} y={hy-hr} width={2*hr} height={2*hr} fill="#00FF00"/><circle cx={tx} cy={GROUND-y-fl-60*sc} r={40*sc} fill="#00FFFF"/></g>;}   // head box (green) and front-third point (cyan) for the partial-framing gate
 if(c.mask)return <g filter={`url(#mk${r})`}>{X4?<ExtremeAnimal kind={k} x={x} y={GROUND-y-fl} s={G.sc*s} flip={flip} p={{...gaitOf(k,p),...fx} as PX} t={t} sq={sq} tilt={tilt} vel={vel} art fx={xg}/>:<Animal kind={k} x={x} y={GROUND-y-fl} s={G.sc*s} flip={flip} p={{...gaitOf(k,p),...fx} as PX} t={t} sq={sq} tilt={tilt} vel={vel} art/>}</g>;
 if(dark)return <g><g data-subject={r} style={{filter:'brightness(0.08)'}}>{X4?<ExtremeAnimal kind={k} x={x} y={GROUND-y-fl} s={G.sc*s} flip={flip} p={{...gaitOf(k,p),...fx} as PX} t={t} sq={sq} tilt={tilt} vel={vel} art fx={xg}/>:<Animal kind={k} x={x} y={GROUND-y-fl} s={G.sc*s} flip={flip} p={{...gaitOf(k,p),...fx} as PX} t={t} sq={sq} tilt={tilt} vel={vel} art/>}</g>{hm}</g>;   // low angle: silhouettes against the light
 return <g>{!w&&<ellipse cx={x+(flip?-1:1)*G.cx*G.sc*s} cy={GROUND+10} rx={(G.reach+G.back)*.42*G.sc*s*(1-Math.min(.5,y/500))} ry={26*s} fill="#0B1E33" opacity={.2*(1-Math.min(.6,y/400))}/>}
  <g data-subject={r}>{X4?<ExtremeAnimal kind={k} x={x} y={GROUND-y-fl} s={G.sc*s} flip={flip} p={{...gaitOf(k,p),...fx} as PX} t={t} sq={sq} ghost={ghost} tilt={tilt} vel={vel} art fx={xg}/>:<Animal kind={k} x={x} y={GROUND-y-fl} s={G.sc*s} flip={flip} p={v3(c)?{...gaitOf(k,p),...fx} as PX:p} t={t} sq={sq} ghost={ghost} tilt={tilt} vel={v3(c)?vel:undefined} art={v3(c)}/>}</g>{hm}</g>;};
const HEAD_R=105;   // head radius, local units (gate head_overlap)
const headAt=(c:Case,r:Side,x:number,p:PX,t:number,face?:Side,y=0):Pt=>{const k=kindOf(c,r),d=(face??r)==='a'?1:-1,h=headPos(k,p,t),fl=HAB[c.bg].water?70:0;return [x+d*h[0]*GEO[k].sc,GROUND-y-fl+h[1]*GEO[k].sc];};
// snouts meet at x=540 when both back-off distances are 0; idle keeps 120 each
const X0=(c:Case,r:Side)=>{const G=GEO[kindOf(c,r)];return r==='a'?540-G.reach*G.sc+10:540+G.reach*G.sc-10;};
const posOf=(c:Case,r:Side,d:number)=>X0(c,r)-dirOf(r)*d;
const IDLE=120;

// ---------------- effects ----------------
const Dust:React.FC<{c:Case;x:number;y?:number;t:number;n?:number;s?:number;dir?:number;life?:number}>=({c,x,y=GROUND,t,n=5,s=1,dir=-1,life=24})=>{if(t<0||t>life)return null;const u=t/life,H=HAB[c.bg];
 return <g>{Array.from({length:n}).map((_,i)=>{const a=(i/Math.max(1,n-1)-.5)*1.9,up=H.water?-180*u*rnd(i+3):0;return <circle key={i} cx={x+dir*Math.cos(a)*190*Math.sqrt(u)*s+i*12} cy={y-Math.abs(Math.sin(a))*110*Math.sqrt(u)*s-14+up} r={(26+46*u)*s*(.65+.35*(i%2))*(H.water?.5:1)} fill={H.water?'none':H.dust} stroke={H.water?H.dust:INK} strokeWidth={H.water?6:5} opacity={.95*(1-u*u)}/>;})}
  {Array.from({length:Math.ceil(n/2)}).map((_,i)=>{const a=(i/Math.max(1,Math.ceil(n/2)-1)-.5)*1.5;return <circle key={'n'+i} cx={x+dir*Math.cos(a)*330*Math.sqrt(u)*s+i*30} cy={y+46-Math.abs(Math.sin(a))*70*Math.sqrt(u)*s} r={(48+84*u)*s*(H.water?.28:1)} fill={H.water?'none':H.dust} stroke={H.water?H.dust:INK} strokeWidth={H.water?8:6} opacity={.85*(1-u)}/>;})}</g>;};
const Debris:React.FC<{c:Case;x:number;y?:number;t:number;n?:number;s?:number}>=({c,x,y=GROUND,t,n=12,s=1})=>{if(t<0||t>30)return null;const H=HAB[c.bg],g=H.water?-.4:2.1;
 return <g>{Array.from({length:n}).map((_,i)=>{const a=-Math.PI*(.12+.76*rnd(i+1)),v=(17+20*rnd(i+7))*s,px=x+Math.cos(a)*v*t,py=y+Math.sin(a)*v*t+g*t*t*.5,r=(12+20*rnd(i+13))*s;
  return py>GROUND+30&&!H.water?null:H.water?<circle key={i} cx={px} cy={py} r={r*.7} fill="none" stroke={H.deb[i%3]} strokeWidth={5} opacity={1-t/30}/>:<path key={i} d={`M${px} ${py-r}L${px+r*.8} ${py+r*.3}L${px-r*.2} ${py+r}L${px-r} ${py}Z`} fill={H.deb[i%3]} stroke={INK} strokeWidth={5} transform={`rotate(${t*(14+i*5)} ${px} ${py})`} {...R}/>;})}</g>;};
const Ring:React.FC<{x:number;y?:number;t:number;s?:number}>=({x,y=GROUND,t,s=1})=>{if(t<0||t>14)return null;const u=t/14;return <ellipse cx={x} cy={y} rx={(80+620*u)*s} ry={(22+150*u)*s} fill="none" stroke="#FFFFFF" strokeWidth={26*(1-u)+4} opacity={1-u}/>;};
const Speed:React.FC<{t:number;dir:number;x0:number;y0:number;y1:number}>=({t,dir,x0,y0,y1})=><g>{Array.from({length:16}).map((_,i)=>{const y=y0+(i*97)%(y1-y0),len=200+(i*53)%220,x=x0+((i*211-t*90*dir)%1900+1900)%1900-400;return <path key={i} d={`M${x} ${y}h${len}`} stroke="#FFFFFF" strokeWidth={8+(i%3)*5} opacity={.8} {...R}/>;})}</g>;
const Star:React.FC<{x:number;y:number;t:number;s?:number}>=({x,y,t,s=1})=>{if(t<0||t>9)return null;const g=1-t/10;return <g transform={`translate(${x} ${y}) scale(${s*Math.min(1.4,.3+.3*t)}) rotate(${t*6})`} opacity={g}><path d="M0 -120L28 -40L110 -66L54 0L120 50L36 50L40 130L-8 60L-76 116L-60 32L-136 8L-60 -22L-88 -98L-18 -52Z" fill={GOLD} stroke={INK} strokeWidth={9} {...R}/></g>;};
// hand-lettered impact word in the channel's lettering: every letter has its own tilt, size and baseline; lands on the hit frame
const Word:React.FC<{t:number;text:string;y?:number;color?:string;size?:number}>=({t,text,y=470,color=GOLD,size=200})=>{if(t<0||t>24)return null;const sc=Math.min(1,.3+.24*t)*(1+(t>=3?.08*Math.exp(-(t-3)/3):0)),o=t>18?1-(t-18)/6:1,fs=Math.min(size,1500/text.length);
 return <div data-word={text} style={{position:'absolute',left:0,top:y-size/2,width:1080,display:'flex',justifyContent:'center',alignItems:'center',transform:`scale(${sc}) rotate(${-7+2*Math.sin(t*1.3)}deg)`,opacity:o,zIndex:20}}>
  {text.split('').map((ch,i)=><span key={i} style={{...txt,display:'inline-block',fontSize:fs*(1+.22*(rnd(i+text.length)-.4)),color:i%2?color:'#FFFFFF',WebkitTextStroke:`18px ${INK}`,textShadow:`10px 12px 0 ${INK}`,transform:`translateY(${(rnd(i*3+1)-.5)*fs*.22}px) rotate(${(rnd(i*7+2)-.5)*22}deg)`,margin:`0 ${-fs*.02}px`}}>{ch}</span>)}</div>;};

// ---------------- face-off (frame 0 = both already charging in, title up) ----------------
const twoCam=(ha:Pt,hb:Pt,sy:number,zmax:number,pad=640,push=1):Cam=>{const span=Math.abs(hb[0]-ha[0]),z=Math.max(.62,Math.min(zmax,1080/(span+pad)))*push;return at([(ha[0]+hb[0])/2,(ha[1]+hb[1])/2+40],540,sy,z);};
// framing rule: a solo shot shows the main animal at >= 40% of frame height; a two-shot fills the frame width with both bodies
const fitCam=(c:Case,xa:number,xb:number,ha:Pt,hb:Pt,sy:number,zmax=1.3,push=1,bk=.55):Cam=>{const A=GEO[c.a],Bk=GEO[c.b],l=xa-A.back*A.sc*bk,r=xb+Bk.back*Bk.sc*bk,z=Math.min(zmax,1080/Math.max(400,r-l))*push;return at([(l+r)/2,(ha[1]+hb[1])/2+60],540,sy,z);};
// v3 two-shot: both whole bodies AND both heads (with a head-sized margin) stay inside the frame, also while one is blown back
const fitCam3=(c:Case,xa:number,xb:number,ha:Pt,hb:Pt,sy:number,zmax=1.4,push=1):Cam=>{const A=GEO[c.a],Bk=GEO[c.b],m=380;
 const l=Math.min(xa-A.back*A.sc*.75,ha[0]-m,hb[0]-m),r=Math.max(xb+Bk.back*Bk.sc*.75,ha[0]+m,hb[0]+m),z=Math.min(zmax,1000/Math.max(400,r-l))*push;
 return at([(l+r)/2,(ha[1]+hb[1])/2+60],540,sy,z);};
const soloZ=(k:Kind)=>Math.max(1.15,Math.min(2.4,820/(GEO[k].top*GEO[k].sc)));
const soloCam=(c:Case,r:Side,h:Pt,fd:number,sy:number,k=1):Cam=>{const G=GEO[kindOf(c,r)];return at([h[0]-fd*G.reach*G.sc*.22,h[1]+G.top*G.sc*.16],540,sy,soloZ(kindOf(c,r))*k);};
const scr=(cam:Cam,p:Pt):Pt=>[540+(p[0]-cam.cx-540)*cam.z*1.03,cam.sy+(p[1]-cam.fy)*cam.z*1.03];
const Bang:React.FC<{x:number;y:number;t:number;s?:number}>=({x,y,t,s=1})=>{if(t<0||t>16)return null;const k=pop(t);return <g transform={`translate(${x} ${y}) scale(${s*(.4+.6*k)}) rotate(${10*Math.sin(t)})`}><path d="M-22 -150L26 -150L12 -36L-10 -36Z" fill={RED} stroke={INK} strokeWidth={12} {...R}/><circle cx={0} cy={6} r={22} fill={RED} stroke={INK} strokeWidth={12}/></g>;};
const Dizzy:React.FC<{x:number;y:number;t:number;s?:number}>=({x,y,t,s=1})=>{if(t<0)return null;return <g>{[0,1,2].map(i=>{const a=t*.5+i*2.094;return <path key={i} d="M0 -26L8 -8L26 0L8 8L0 26L-8 8L-26 0L-8 -8Z" fill={GOLD} stroke={INK} strokeWidth={6} transform={`translate(${x+Math.cos(a)*110*s} ${y+Math.sin(a)*34*s}) scale(${s*(1+.3*Math.sin(a))})`} {...R}/>;})}</g>;};
// frame 0: both animals large and already lunging; they collide at frame 5 (impact frame), recoil and roar. The title is a small top label.
const FaceOff:React.FC<{c:Case;t:number;title:number;big?:boolean;flash?:boolean}>=({c,t:t0,title,big,flash})=>{
 const hit=5,V=v3(c)&&!big,FS:Stop[]=V&&t0>=0?[[hit,stopFrames(.5),.8]]:[],t=FS.length?hitWarp(t0,400,FS):t0,f=useCurrentFrame(),jit=stopJitter(t0,FS,14);   // v3: the collision freezes, then both recoil with overshoot
 const d=t<0?70+(-t)*3:t<hit?70*(1-t/hit):V?64*outBack((t-hit)/10,2):kf(t,[[hit,0],[hit+10,64]]),W=HAB[c.bg].water;
 const mk=(t0:number):PX=>{const roar=kf(t,[[t0,0],[t0+5,1],[t0+14,1],[t0+20,0]]);return t<hit?pose('charge',undefined,0,{jaw:.8,grit:0}):t<hit+8?pose('hit','roar',(t-hit)/8):pose('idle','roar',Math.max(roar,.2),{rear:.15*roar,head:-6});};
 const pa=mk(13),pb=mk(26),xa=posOf(c,'a',d)+jit,xb=posOf(c,'b',d)-jit,ha=headAt(c,'a',xa,pose('idle'),0),hb=headAt(c,'b',xb,pose('idle'),0),iy=(ha[1]+hb[1])/2;
 const cam=fitCam(c,xa,xb,ha,hb,1060,1.4,(1+.03*clamp01(t/44))*(1+(t>=hit?.07*Math.exp(-(t-hit)/4):0)),.3);
 const imp:Imp=flash&&t0>=hit&&t0<hit+4?{k:t0-hit,x:540,y:iy,sil:true,gold:true}:null;
 return <AbsoluteFill><World c={c} cam={cam} imp={imp} sk={V?shakeAt(t0,f,FS,1):undefined} sh={t>=hit&&t<hit+12?16*(1-(t-hit)/12):t>14&&t<40?3:0}>
  {t<hit&&!imp&&<Speed t={t} dir={1} x0={-600} y0={GROUND-620} y1={GROUND-30}/>}
  <B c={c} r="a" fx={t>=hit?{expr:'roar'}:undefined} x={xa} p={pa} t={t+100} ghost={t<hit?[60,0]:undefined} sq={t>=hit?-.1*Math.exp(-(t-hit)/4):.06}/><B c={c} r="b" fx={t>=hit?{expr:'roar'}:undefined} x={xb} p={pb} t={t+117} ghost={t<hit?[-60,0]:undefined} sq={t>=hit?-.1*Math.exp(-(t-hit)/4):.06}/>
  {!imp&&<><Ring x={540} y={W?iy:GROUND} t={t-hit} s={.9}/><Debris c={c} x={540} y={W?iy:GROUND} t={t-hit} n={12}/><Dust c={c} x={xa-60} t={t-hit-2} n={5} dir={-1}/><Dust c={c} x={xb+60} t={t-hit-2} n={5} dir={1}/></>}
 </World>
 {title>0&&(big?<TitleCard c={c} o={title} t={t}/>:<div style={{position:'absolute',left:0,top:118,width:1080,display:'flex',justifyContent:'center',opacity:title,zIndex:22}}><div style={{background:INK,borderRadius:50,padding:'14px 36px',border:`6px solid ${PAPER}`,transform:`scale(${t>=0?1+.1*Math.exp(-t/3):1})`}}>
   <span style={{fontFamily:'Lilita',fontSize:Math.min(66,1500/(c.title[0].length+c.title[1].length+4)),color:PAPER,whiteSpace:'nowrap'}}>{c.title[0]} <span style={{color:RED}}>VS</span> <span style={{color:GOLD}}>{c.title[1]}</span></span></div></div>)}
 </AbsoluteFill>;
};
// v3 opening (owner 11-16): real contact and 2 angle changes in the first 3 s. P1 wide two-shot, contact on frame 5 (hit-stop, impact
// frames); P2 the captioned animal alone, full body, winding up; P3 wide again, it drives in: contact 2 (hit-stop, impact frames), the
// other is shoved back. t<0 = the loop line's approach (wide). mix.py mirrors the contact frames (faceBeats).
const faceBeats=(dur:number)=>{const a2=Math.max(26,Math.round(dur*.3)),a3=Math.max(a2+18,Math.round(dur*.58));return {hit:5,a2,a3,h2:a3+8};};
const FaceOff3:React.FC<{c:Case;t:number;dur:number;title:number;line:string;probe?:{cam?:Cam};camIn?:Cam}>=({c,t:t0,dur,title,line,probe,camIn})=>{   // looks g 0 (P1 + loop), 1 (P2), 3 (P3, toned: P1 and P3 must not read as the same screen)
 const f=useCurrentFrame(),{hit,a2,a3,h2}=faceBeats(dur),w=c.winner,l=other(w),S:Stop[]=t0>=0?[[hit,stopFrames(.5),.8],[h2,stopFrames(.5),.8]]:[],t=S.length?hitWarp(t0,Math.max(dur,h2+30),S):t0,jit=stopJitter(t0,S,14);
 const W=HAB[c.bg].water,d:Dist={a:0,b:0};
 if(t<0){d.a=d.b=70+(-t)*3;}else if(t<hit){d.a=d.b=70*(1-t/hit);}else if(t<a3){const r=(x4(c)?30:64)*outBack((t-hit)/10,2);d.a=d.b=r;}
 else{const u=clamp01((t-a3)/(h2-a3)),kb=t>=h2?outBack((t-h2)/12,1.3):0;d[w]=64*(1-u*u)-30*kb;d[l]=64-20*u+(pace2(c)?60:150)*kb;}
 const P=(r:Side):PX=>{if(t<hit)return pose('charge',undefined,0,{jaw:.8,grit:0});if(t<hit+8)return pose('hit','roar',(t-hit)/8);
  if(t<a2)return pose('idle','roar',.7,{rear:.12,head:-6});
  if(r===w){if(t<h2)return pose('roar',undefined,0,{crouch:.5*clamp01((t-a2)/10),rear:.2,strike:inBack(clamp01((t-a3)/(h2-a3)),2),jaw:.9});return pose('charge','roar',clamp01((t-h2)/10),{strike:Math.exp(-(t-h2)/6),jaw:.8});}
  return t<h2?pose('idle','charge',.5,{grit:1}):pose('hit','tired',clamp01((t-h2-8)/12),{sweat:1});};
 const x={a:posOf(c,'a',d.a)+(t0>=0&&t0<hit+6?jit:0)+(l==='a'&&t>=h2?jit:0),b:posOf(c,'b',d.b)-(t0>=0&&t0<hit+6?jit:0)-(l==='b'&&t>=h2?jit:0)};
 const LONG=x4(c)&&((c as {long?:Side[]}).long??[]).length>0,solo1=LONG&&t0<a2,open2=false,solo=(t0>=a2&&t0<a3)||solo1,sub=(solo?cueSubj(c,pace2(c)&&!solo1?f-Math.max(0,t0-a2):f,line):null)??w,run=solo&&!solo1?clamp01((t0-a2)/(a3-a2)):0,ps:PX=pose('charge',undefined,0,{stride:1,jaw:.6});   // P2: the captioned animal charges (tracked), trail behind
 if(solo&&!solo1)x[sub]=posOf(c,sub,64+180*(1-run));
 const nth=solo1?c.subs.filter(q=>q.line===line&&q.s<=f/30&&sideIn(c,q.text)===sub).length:0;   // the n-th caption naming this animal
 const look=lookOf(solo1&&sub==='b'?5:t0<0||t0<a2?0:solo?1:t0>=h2&&!pace2(c)?2:3),   // the opening's b solo gets its own tone (two habitat solos back to back read as a jump cut)   // after contact 2 a new angle: the impact frames split the shot and the halves must differ
tg=look.rx||look.rz?.93:1;
 const P3=!solo&&t0>=a3,yl=(r:Side)=>P3&&r===l&&!x4(c)?GEO[kindOf(c,l)].top*GEO[kindOf(c,l)].sc*.28:0,big3=P3&&x4(c)?(cueSubj(c,f,line)??w):w,sl=(r:Side)=>P3&&x4(c)?(LONG&&pace2(c)?1.1:r===big3?1.25:.85):open2?(LONGS(c,r)?1.25:.9):1;   // the caption animal is the big one   // engine 4: both feet on the ground, near/far by size
 if(P3&&!x4(c)){const m=(x.a+x.b)/2;x.a=m+(x.a-m)*.1-40;x.b=m+(x.b-m)*.1+40;}
 const subBox=(()=>{const b=boxOf(c,sub,x[sub],0,undefined,0);if(!(solo1&&LONGS(c,sub)))return b;const hx=(u:number)=>headAt(c,sub,x[sub],solo?ps:P(sub),u,undefined,0)[0];return headRegions(c,sub,b,undefined,hx(t+(sub==='a'?100:117)),hx(t+(sub==='a'?103:120)),GEO[kindOf(c,sub)].sc);})();   // a long body's opening solo: its head and front (the reach box made the coiled snake < 55 % wide)
 const cam=solo?fitBoxes([subBox],solo1?2.1:2.4,solo1?(nth>1?1000:sub==='a'?900:740):LONG?1020:820,solo1?tg*(LONGS(c,sub)&&pace2(c)?1.12:1):tg):fitBoxes([boxOf(c,'a',x.a,yl('a'),undefined,P('a').rear,sl('a')),boxOf(c,'b',x.b,yl('b'),undefined,P('b').rear,sl('b'))].map((b,i)=>{const q:Side=i?'b':'a';if(!(P3&&(sl(q)>=1||pace2(c)))&&!open2||!LONGS(c,q))return b;const tt=t+(q==='a'?100:117),hd=(u:number)=>{const h=headAt(c,q,x[q],P(q),u,undefined,yl(q));return x[q]+(h[0]-x[q])*sl(q);};return headRegions(c,q,b,undefined,hd(tt),hd(tt+3),GEO[kindOf(c,q)].sc*sl(q));}),pace2(c)?4.5:x4(c)?2.5:2,P3&&x4(c)?1080:open2?900:820,tg);
 const camF0=solo1&&nth>1?{...cam,cx:cam.cx+120/cam.z}:cam;   // the repeat solo sits off-centre (composition_repeat)
 if(probe){probe.cam=camF0;return null;}
 const camF=camIn??camF0;
 const ha=headAt(c,'a',x.a,pose('idle'),0),hb=headAt(c,'b',x.b,pose('idle'),0),iy=(ha[1]+hb[1])/2,cx=(x.a+x.b)/2+(GEO[c.a].reach*GEO[c.a].sc-GEO[c.b].reach*GEO[c.b].sc)/2;
 const XE=x4(c)&&XK.has(kindOf(c,l))&&!pace2(c),fh=(pace2(c)?[]:[hit,...(XE?[]:[h2])]).find(h=>t0>=h&&t0<h+4),imp:Imp=fh!==undefined&&!c.mask?{k:t0-fh,x:cx,y:iy,sil:true,gold:true}:null;
 // engine 4 faces (coordinator 11-16: a readable face in every shot): mad on the charge, shock on the bounce, the captioned animal
 // smug (winner) or mad in its solo, the loser shocked as the winner winds up, dazed after contact 2, the winner smug
 const X=x4(c),xf=(r:Side):XFx|undefined=>!X?undefined:{flat:((solo||LONG)&&pace2(c)?.3:1)*(r===l?Math.max(paperFlat(t0,hit,3,10),paperFlat(t0,h2,3,12)):paperFlat(t0,hit,2,8)*.5),
  ...(t0<hit?{expr:'mad',k:1}:t0<a2?{expr:'shock',k:1,sweat:1}:solo?(r===w?{expr:'smug',k:1}:{expr:'mad',k:1}):t0<h2?(r===w?hardX(c,r):{expr:'shock',k:1.1,sweat:1,twitch:f%5<1?1:0}):r===l?{expr:'dazed',k:clamp01((t0-h2)/4)}:{expr:'smug',k:1})};
 const panel=XE&&t0>=h2&&t0<h2+ECU_LEN?<Ecu c={c} r={l} p={P(l)} t={t+(l==='a'?100:117)} f={f} u={t0-h2} win={false}/>:null;
 const ly=yl,ls=sl;   // P3 is a vertical stack: a different layout from P1
 const one=(r:Side)=><B key={r} c={c} r={r} xf={xf(r)} y={ly(r)} s={ls(r)} fx={t>=hit?{expr:r===l&&t>=h2?'hurt':'roar',dmg:r===l&&t>=h2?.25:0}:undefined} x={x[r]} p={solo1?(LONGS(c,r)&&pace2(c)?keepLong(P(r)):P(r)):solo?ps:P(r)} t={t+(r==='a'?100:117)} ghost={c.mask?undefined:t>=0&&t<hit?[r==='a'?60:-60,0]:undefined} sq={t>=hit?-.1*Math.exp(-(t-Math.max(hit,t>=h2?h2:hit))/4):.06}/>;
 return <AbsoluteFill><World c={c} cam={camF} imp={imp} ik={fh!==undefined} look={look} sk={shakeAt(t0,f,S,dirOf(w))}>
  {!imp&&!c.mask&&(t<hit||solo)&&<Speed t={t} dir={solo?dirOf(sub):1} x0={(solo?x[sub]:540)-900} y0={GROUND-620} y1={GROUND-30}/>}
  {solo?one(sub):<>{one(l)}{one(w)}</>}
  {!imp&&!c.mask&&!solo&&<><Ring x={cx} y={W?iy:GROUND} t={t-hit} s={.9}/><Debris c={c} x={cx} y={W?iy:GROUND} t={t-hit} n={12}/><Ring x={cx} y={W?iy:GROUND} t={t-h2} s={1}/><Debris c={c} x={cx} y={W?iy:GROUND} t={t-h2} n={12}/><Dust c={c} x={x[l]} t={t-h2-1} n={6} s={1.2} dir={-dirOf(w)}/></>}
  {!imp&&!c.mask&&solo&&[0,6,12,18,24].map(q=><Dust key={q} c={c} x={x[sub]-dirOf(sub)*150} t={t0-a2-q} n={4} s={.9} dir={-dirOf(sub)} life={18}/>)}
 </World>
 {!c.mask&&t0>=0&&t0>=h2&&t0<h2+24&&<Word t={t0-h2} text={w==='a'?'WHAM!':'BAM!'} {...(F=>({y:F.y,size:200*F.k}))(wordFit(cam,[boxOf(c,'a',x.a,yl('a'),undefined,P('a').rear,sl('a')),boxOf(c,'b',x.b,yl('b'),undefined,P('b').rear,sl('b'))],{w:5*200*.62,h:230,card:cardBot(c,c.lines.find(x=>x.id===line)?.stat,236)}))}/>}{panel}
 {!c.mask&&title>0&&<div style={{position:'absolute',left:0,top:118,width:1080,display:'flex',justifyContent:'center',opacity:title,zIndex:22}}><div style={{background:INK,borderRadius:50,padding:'14px 36px',border:`6px solid ${PAPER}`}}>
   <span style={{fontFamily:'Lilita',fontSize:Math.min(66,1500/(c.title[0].length+c.title[1].length+4)),color:PAPER,whiteSpace:'nowrap'}}>{c.title[0]} <span style={{color:RED}}>VS</span> <span style={{color:GOLD}}>{c.title[1]}</span></span></div></div>}
 </AbsoluteFill>;
};
const fit=(s:string,max=160)=>Math.min(max,1700/Math.max(1,s.length));
const TitleCard:React.FC<{c:Case;o:number;t:number}>=({c,o,t})=>{const k=t>=0?1+.12*Math.exp(-t/3):1;return <div style={{position:'absolute',left:0,top:130,width:1080,opacity:o,zIndex:22,transform:`scale(${k})`,transformOrigin:'50% 40%'}}>
 <div style={{...txt,fontSize:fit(c.title[0]),color:PAPER,transform:'rotate(-2deg)'}}>{c.title[0]}</div>
 <div style={{...txt,fontSize:130,color:RED,margin:'2px 0'}}>VS</div>
 <div style={{...txt,fontSize:fit(c.title[1]),color:GOLD,transform:'rotate(2deg)'}}>{c.title[1]}</div>
</div>;};

// ---------------- stats ride on action: no card, no band. The number counts up as a big caption while the animals act:
// first two-sided stat = shove (the bigger number drives the other back), later two-sided = the winner towers up,
// one-sided = that animal shows the weapon (two chomps/strikes) in close-up. One reaction cut inside each stat.
const numOf=(s:string)=>{const m=s.match(/[\d,]*\.?\d+/);return m?parseFloat(m[0].replace(/,/g,'')):NaN;};
const countUp=(big:string,_u:number)=>big;   // the number is shown at its sourced value from its first frame (a paused frame must never show a wrong figure); it pops in by scale
const BigNum:React.FC<{v:{big:string;small:string};name:string;win:boolean;t:number;x:number;y:number;size:number;al:'left'|'right'|'center'}>=({v,name,win,t,x,y,size,al})=>{if(t<0)return null;const s=pop(t),fs=Math.min(size,(al==='center'?1500:1150)/v.big.length);
 return <div style={{position:'absolute',left:al==='left'?x:al==='right'?undefined:0,right:al==='right'?1080-x:undefined,width:al==='center'?1080:undefined,top:y,zIndex:14,textAlign:al,transform:`scale(${.5+.5*s}) rotate(${al==='right'?3:-3}deg)`,transformOrigin:al==='left'?'0% 100%':al==='right'?'100% 100%':'50% 100%'}}>
  <div style={{fontFamily:'Lilita',fontSize:44,color:PAPER,WebkitTextStroke:`9px ${INK}`,paintOrder:'stroke fill',lineHeight:1}}>{name}</div>
  <div style={{...txt,textAlign:al,fontSize:fs,color:win?GOLD:PAPER,WebkitTextStroke:`${fs>130?16:13}px ${INK}`,whiteSpace:'nowrap',textShadow:`8px 10px 0 ${INK}`}}>{countUp(v.big,clamp01(t/11))}</div>
  {v.small&&<div style={{fontFamily:'Quiet Sans',fontWeight:800,fontSize:36,color:PAPER,WebkitTextStroke:`7px ${INK}`,paintOrder:'stroke fill'}}>{v.small}</div>}</div>;};
const StatScene:React.FC<{c:Case;k:number;t:number;dur:number}>=({c,k,t,dur})=>{
 const st=c.stats[k],both=!!(st.a&&st.b),w=st.win,l=other(w),f=useCurrentFrame(),only:Side=st.a?'a':'b',lab=pop(t);
 const mode=!both?'weapon':c.stats.findIndex(s=>s.a&&s.b)===k?'shove':'rise',hit=9,cutT=Math.max(hit+12,Math.round(dur*.6));
 const lock=clamp01(t/hit),push=kf(t,[[hit,0],[hit+16,1]]),up=kf(t,[[3,0],[6,-.2],[14,1]]),ch=Math.abs(Math.sin(Math.max(0,t-3)*.3)),d:Dist={a:60,b:60};
 let pw:PX,pl:PX,sqw=0,sql=0;
 if(mode==='shove'){d[w]=60-60*lock*lock-140*push;d[l]=60-60*lock*lock+140*push;pw=t<hit?pose('charge'):pose('charge',undefined,0,{stride:push<1?1:0,jaw:.05});pl=t<hit?pose('charge'):pose('hit','tired',push,{sweat:1,stride:.3});sqw=t<hit?.06:0;sql=t>=hit?-.1*Math.exp(-(t-hit)/5):.06;}
 else if(mode==='rise'){const r=Math.max(0,up);d[l]=60+70*r;pw=pose('idle','roar',r,{rear:r,crouch:up<0?.5:0});pl=pose('idle','dodge',r,{sweat:r>.6?1:0});sqw=up<0?up*.4:.08*Math.exp(-(t-14)/5)*(t>=14?1:0);sql=-.06*r;}
 else{pw=pose('roar',undefined,0,{jaw:ch,strike:.35*ch,rear:.12,head:-8+10*ch});pl=pose('idle');}
 const P=(r:Side)=>both?(r===w?pw:pl):pw,x={a:posOf(c,'a',d.a),b:posOf(c,'b',d.b)},H=(r:Side)=>headAt(c,r,x[r],P(r),f);
 const react=both&&mode==='shove'&&t>=cutT,foc:Side=mode==='shove'?l:w;
 const cam=!both?at([H(only)[0]+dirOf(only)*10,H(only)[1]+40],540,930,Math.min(2.4,soloZ(kindOf(c,only))*1.15)*(1+.05*t/dur)*(1+.06*ch))
  :react?soloCam(c,foc,H(foc),dirOf(foc),960,1+.04*(t-cutT)/Math.max(1,dur-cutT))
  :fitCam(c,x.a,x.b,H('a'),H('b'),1060,1.3,(1+.03*t/dur)*(1+(t>=hit?.05*Math.exp(-(t-hit)/4):0)),.4);
 const ho=H(only),hw=H(w),ix=(x.a+x.b)/2+ (GEO[c.a].reach*GEO[c.a].sc-GEO[c.b].reach*GEO[c.b].sc)/2;
 return <AbsoluteFill><World c={c} cam={cam} burst={react||!both?CARD[k%3]:undefined} sh={mode==='shove'?(t>=hit&&t<hit+18?8:0):mode==='rise'?(t>=14&&t<22?9:0):4*ch}>
  {(both||only==='a')&&<B c={c} r="a" x={x.a} p={P('a')} t={f} sq={'a'===w||!both?sqw:sql} ghost={mode==='shove'&&t<hit?[50,0]:undefined}/>}{(both||only==='b')&&<B c={c} r="b" x={x.b} p={P('b')} t={f+17} sq={'b'===w||!both?sqw:sql} ghost={mode==='shove'&&t<hit?[-50,0]:undefined}/>}
  {mode==='shove'&&<><Star x={ix} y={hw[1]+40} t={t-hit} s={.9}/>{[0,5,10].map(q=><Dust key={q} c={c} x={x[l]} t={t-hit-q} n={4} s={.9} dir={-dirOf(l)} life={16}/>)}</>}
  {mode==='rise'&&<><Dust c={c} x={x[w]} t={t-14} n={6} s={1.2} dir={-dirOf(w)}/><Bang x={H(l)[0]} y={H(l)[1]-150} t={t-12} s={1.1}/></>}
  {!both&&[0,1,2,3,4].map(i=>{const tt=(t+i*7)%24,a=-Math.PI*(.1+.8*rnd(i+k));return <path key={i} d="M0 -22L7 -7L22 0L7 7L0 22L-7 7L-22 0L-7 -7Z" fill={i%2?GOLD:'#FFFFFF'} stroke={INK} strokeWidth={4} transform={`translate(${ho[0]+dirOf(only)*70+Math.cos(a)*(80+tt*6)} ${ho[1]+50+Math.sin(a)*(80+tt*6)}) scale(${1.5-tt/24})`} opacity={1-tt/24}/>;})}
 </World>
 <div style={{position:'absolute',left:0,top:112,width:1080,display:'flex',justifyContent:'center',zIndex:14}}><div style={{background:CARD[k%3],border:`8px solid ${INK}`,borderRadius:50,padding:'8px 40px',transform:`scale(${.5+.5*lab}) rotate(-2deg)`,boxShadow:`0 8px 0 ${INK}`}}><span style={{fontFamily:'Lilita',fontSize:64,color:INK,whiteSpace:'nowrap'}}>{st.label}</span></div></div>
 {both?<><BigNum v={st.a!} name={c.title[0]} win={w==='a'} t={t-2} x={50} y={236} size={w==='a'?170:120} al="left"/><BigNum v={st.b!} name={c.title[1]} win={w==='b'} t={t-7} x={1030} y={452} size={w==='b'?170:120} al="right"/></>
  :<BigNum v={(st.a??st.b)!} name={c.title[only==='a'?0:1]} win t={t-2} x={540} y={250} size={230} al="center"/>}
 </AbsoluteFill>;
};
const CARD=['#F2A51E','#22A58A','#DE5B4B'];
// fight format: a stat rides the move it explains as ONE line (label chip, name + source condition, number, conversion); no card, no pause
const StatTag:React.FC<{c:Case;k:number;t:number;top:number}>=({c,k,t,top})=>{const st=c.stats[k];if(t<0||!st)return null;const s=pop(t);
 const seg=(['a','b'] as Side[]).filter(r=>st[r]).map(r=>({name:c.title[r==='a'?0:1],v:st[r]!,win:st.win===r}));
 // one row per animal: NAME, condition, number, conversion; the smallest text is 36 px (phone-legible, text-size gate)
 const w=Math.max(...seg.map(x=>(x.name.length+1)*.6*44+(x.v.cond?(x.v.cond.length+1)*.5*36:0)+x.v.big.length*.62*84+(x.v.conv?(x.v.conv.length+1)*.5*36:0))),z=Math.min(1,960/Math.max(1,w));
 return <div style={{position:'absolute',left:0,top,width:1080,display:'flex',justifyContent:'center',zIndex:24,transform:`scale(${.55+.45*s})`,transformOrigin:'50% 0%'}}>
  <div data-card="stat" style={{display:'flex',flexDirection:'column',alignItems:'flex-start',gap:4*z,background:INK,border:`6px solid ${PAPER}`,borderRadius:28,padding:`${10*z}px ${22*z}px`,boxShadow:`0 8px 0 rgba(0,0,0,.35)`,whiteSpace:'nowrap'}}>
   <span style={{fontFamily:'Lilita',fontSize:Math.max(36,44*z),color:INK,background:CARD[k%3],borderRadius:12,padding:'0 14px'}}>{st.label}</span>
   {seg.map((x,i)=><div key={i} style={{display:'flex',alignItems:'baseline',gap:12*z}}>
    <span style={{fontFamily:'Lilita',fontSize:Math.max(36,44*z),color:PAPER}}>{x.name}</span>
    {x.v.cond&&<span style={{fontFamily:'Lilita',fontSize:Math.max(36,36*z),color:'#D8CFBD'}}>{x.v.cond}</span>}
    <span style={{fontFamily:'Lilita',fontSize:Math.max(60,84*z),color:x.win?GOLD:PAPER,lineHeight:1}}>{x.v.big}</span>
    {x.v.conv&&<span style={{fontFamily:'Quiet Sans',fontWeight:800,fontSize:Math.max(36,36*z),color:'#D8CFBD'}}>{x.v.conv}</span>}</div>)}
  </div></div>;};

// ---------------- "Who wins? Comment A or B" ----------------
const Prompt:React.FC<{c:Case;t:number;dur:number;line:Line}>=({c,t,line})=>{
 const f=useCurrentFrame(),bA=Math.round(line.onset*30)+24-line.from,bB=bA+12,lit=(r:Side)=>r==='a'?t>=bA&&t<bB:t>=bB&&t<bB+24;
 const x={a:posOf(c,'a',IDLE-60),b:posOf(c,'b',IDLE-60)},P=(r:Side):PX=>lit(r)?pose('roar',undefined,0,{rear:.6}):pose('idle','charge',.4+.3*Math.sin(t*.3+(r==='a'?0:2)),{stride:0});
 const H=(r:Side)=>headAt(c,r,x[r],P(r),f),foc=lit('a')?'a':lit('b')?'b':null;
 const cam=fitCam(c,x.a,x.b,H('a'),H('b'),1060,1.3,1+.05*t/40,.3);void foc;
 const badge=(r:Side)=>{const h=H(r),sx=540+(h[0]-cam.cx-540)*cam.z*1.03,on=lit(r),s=(.6+.4*pop(t-(r==='a'?2:6)))*(on?1.25:1);return <div key={r} style={{position:'absolute',left:r==='a'?120+0*sx:740,top:470,width:220,height:220,borderRadius:110,background:r==='a'?GOLD:TEAL,border:`12px solid ${on?'#FFFFFF':INK}`,boxShadow:`0 12px 0 ${INK}`,display:'flex',alignItems:'center',justifyContent:'center',transform:`scale(${s}) rotate(${r==='a'?-6:6}deg)`,zIndex:13}}><span style={{fontFamily:'Lilita',fontSize:170,color:INK}}>{r.toUpperCase()}</span></div>;};
 return <AbsoluteFill><World c={c} cam={cam} sh={foc?3:0}><B c={c} r="a" x={x.a} p={P('a')} t={f}/><B c={c} r="b" x={x.b} p={P('b')} t={f+17}/></World>
  <AbsoluteFill style={{background:'linear-gradient(rgba(45,42,58,.92) 0%,rgba(45,42,58,.75) 30%,rgba(45,42,58,0) 60%)'}}/>
  <div style={{...txt,position:'absolute',left:0,top:150,width:1080,fontSize:156,color:GOLD,transform:`scale(${.5+.5*pop(t)}) rotate(-3deg)`,zIndex:12}}>WHO WINS?</div>
  {badge('a')}{badge('b')}
 </AbsoluteFill>;
};

// reaction insert as a comic inset panel under the captions (a full-frame cutaway would add 2 picture changes per hit and break the
// 75/min bg-change ceiling); the main frame keeps running, so the animals stay whole. Not drawn in the mask pass.
const Insert:React.FC<{c:Case;r:Side;p:PX;t:number;f:number;u:number;face?:Side}>=({c,r,p,t,f,u,face})=>{if(c.mask)return null;const k=pop(u*3),left=r==='b';
 return <div style={{position:'absolute',left:left?36:1080-36-440,top:1530,width:440,height:360,zIndex:26,transform:`scale(${.4+.6*k}) rotate(${left?-3:3}deg)`,transformOrigin:left?'0% 100%':'100% 100%'}}>
  <svg width={440} height={360} style={{position:'absolute',overflow:'hidden',borderRadius:8}}><Cutaway kind={kindOf(c,r)} p={p} t={t} f={f} fx={{expr:'shock',k:1,sweat:1,spray:.7,twitch:f%4<1?1:0}} flip={(face??r)==='b'} shake={8} W={440} H={360} zoom={(CUT_ZOOM[kindOf(c,r)]??2.4)*.42}/></svg></div>;};
const Ecu:React.FC<{c:Case;r:Side;p:PX;t:number;f:number;u:number;face?:Side;win:boolean;vi?:number;hitter?:boolean}>=({c,r,p,t,f,u,face,win,vi=0,hitter})=>c.mask?<div style={{position:'absolute',left:0,top:0,width:1080,height:1920,zIndex:26,background:'#000'}}/>:
 <div style={{position:'absolute',left:0,top:0,width:1080,height:1920,zIndex:26}}><svg width={1080} height={1920}>{(()=>{const k=kindOf(c,r),fl=(face??r)==='b',Z=GEO[k].sc*ECU_Z*[1,1.15,.8][vi%3]*(1+.01*u),h=headPos(k,p,t),j=u<3?(u%2?14:-14):(f%2?4:-4);
  return <g><rect width={1080} height={1920} fill={["#F6E7B4","#BFE3F7","#F7C6D9"][vi%3]}/>{Array.from({length:24*14}).map((_,i)=>{const x=i%14,y=Math.floor(i/14),d=Math.hypot(x-7,y-12)/14;return <circle key={i} cx={x*80+(y%2)*40} cy={y*80} r={3+9*d*d} fill="#E4CF8E"/>;})}
   <ExtremeAnimal kind={k} x={540+j-(fl?-1:1)*h[0]*Z} y={[720,780,660][vi%3]-h[1]*Z} s={Z} flip={fl} p={p} t={t} art fx={hitter?{expr:'smug',k:1,boil:true}:u<3?{expr:'shock',k:1.25,sweat:1,spray:1,twitch:1}:{expr:win?'cry':'dazed',k:1,sweat:1,twitch:f%3<1?1:0,boil:true}}/>
   <rect width={1080} height={1920} fill="none" stroke={INK} strokeWidth={26}/></g>;})()}</svg></div>;
const hardX=(c:Case,r:Side):XFx=>NO_RAGE.has(kindOf(c,r))?{expr:'deadpan',k:1}:rage(c,r);   // wind-up face (hippo: deadpan, its rage brow reads as a hat)
// impact word centre: above the animals' boxes (screen), else below them, else the top band
const cardBot=(c:Case,k:number|null|undefined,top:number)=>k==null||!c.stats[k]?0:top+90+(['a','b'] as Side[]).filter(r=>c.stats[k]![r]).length*110;
// impact word centre y (CTO 11-17): the word box (+ its tilt) clears every subject box, the stat card and the caption band by 24 px
const wordY=(cam:Cam,bs:Box[],o:{w?:number;h?:number;card?:number}={})=>wordFit(cam,bs,o).y;
// -> centre y and the word scale k (CTO 11-17 rule: a word that has no clear slot at full size is drawn smaller, never over a subject or card)
const wordFit=(cam:Cam,bs:Box[],o:{w?:number;h?:number;card?:number}={}):{y:number;k:number}=>{for(const k of [1,.85,.7,.58,.48,.4]){const y=wordY1(cam,bs,{...o,w:(o.w??620)*k,h:(o.h??230)*k});if(y!==null)return {y,k};}const hh=((o.h??230)*.4*1.15+(o.w??620)*.4*.13)/2+24;return {y:Math.max(20,o.card??0)+hh,k:.4};};
const wordY0=(cam:Cam,bs:Box[])=>{const top=cam.sy+(Math.min(...bs.map(q=>q[1]))-cam.fy)*cam.z*1.03,bot=cam.sy+(Math.max(...bs.map(q=>q[3]))-cam.fy)*cam.z*1.03;return top-170>=330?top-170:bot+150<=1040?bot+150:320;};
const wordY1=(cam:Cam,bs:Box[],o:{w?:number;h?:number;card?:number}):number|null=>{const W=(o.w??620)*1.15,hh=((o.h??230)*1.15+W*.13)/2+24,ww=W/2+24;   // x1.15: the pop-in overshoot and glyph jitter
 const rs=bs.map(b=>{const p=scr(cam,[b[0],b[1]]),q=scr(cam,[b[2],b[3]]);return [Math.min(p[0],q[0]),Math.min(p[1],q[1]),Math.max(p[0],q[0]),Math.max(p[1],q[1])];});
 const ok=(y:number)=>y-hh>=Math.max(20,o.card??0)&&y+hh<=1330&&rs.every(r=>r[2]+40<540-ww||r[0]-40>540+ww||r[3]+40<y-hh||r[1]-40>y+hh);   // +40: the look tilt moves subjects
 for(let y=Math.max(20,o.card??0)+hh;y+hh<=1330;y+=6)if(ok(y))return y;
 return null;};
// ---------------- clash ----------------
type Dist={a:number;b:number};
type St={d:Dist;y?:Partial<Dist>;p:{a:PX;b:PX};sq?:Partial<Dist>;tilt?:Partial<Dist>;ghost?:{a?:Pt;b?:Pt};face?:{a?:Side;b?:Side};front:Side;fx?:React.ReactNode;word?:React.ReactNode;emote?:[string,Side];snap?:number;pre?:number;sh?:number;imp?:number;impAt?:Pt;big?:boolean;victim?:Side};
const endDist=(s:Shot,d0:Dist):Dist=>{const w=s.who??'a',o=other(w),d={...d0};
 if(s.s==='charge')d[w]=20;else if(s.s==='strike')d[o]=d0[o]+90;else if(s.s==='impact'){if(s.tank)d[w]=-d0[o]+170;else{d[w]=-d0[o];if(!s.pin)d[o]=d0[o]+220;}}else if(s.s==='retreat')d[w]=d0[w]+150;return d;};
const arc=(u:number)=>Math.sin(Math.PI*clamp01(u));
const land=(t:number)=>t<0?0:-.1*Math.sin(Math.PI*clamp01(t/9));   // landing squash that eases in (an instant squash reads as a jump cut)
const shotState=(c:Case,s:Shot,T:number,D:number,d0:Dist,rt?:number):St=>{   // rt = real shot frame (v3 hit-stop): impact words keep popping while the action is frozen
 const RT=rt??T;
 const w=s.who??'a',o=other(w),dw=dirOf(w),d={...d0},e=endDist(s,d0),V=v3(c);
 const P2=(pw:PX,po:PX)=>(w==='a'?{a:pw,b:po}:{b:pw,a:po}) as St['p'];
 const one=<V,>(r:Side,v:V)=>({[r]:v}) as Partial<Record<Side,V>>;
 const xw=()=>posOf(c,w,d[w]),xo=()=>posOf(c,o,d[o]);
 if(s.s==='charge'){const L=CH.charge.launch,an=clamp01(T/L),go=clamp01((T-L)/(D-L));d[w]=d0[w]+40*ease(an)-(d0[w]+40-e[w])*go*go;
  const pw=T<L?pose('idle','dodge',an,{brow:1}):pose('charge'),ro=kf(T,[[D*.5,0],[D*.62,1]]);
  return {d,p:P2(pw,pose('idle','roar',ro,{rear:.3*ro})),sq:one(w,T<L?-.12*an:(.1*Math.min(1,(T-L)/3)-.12*Math.max(0,1-(T-L)/3))*Math.exp(-(T-L)/6)) as St['sq'],ghost:one(w,T>=L+2?[dw*Math.min(70,(T-L-2)*18),0] as Pt:undefined) as St['ghost'],front:w,sh:T>=L?3:0,victim:o,
   fx:<>{T>=L&&<g opacity={clamp01((T-L)/5)}><Speed t={T} dir={dw} x0={xw()-900} y0={GROUND-560} y1={GROUND-30}/></g>}{[0,6,12,18,24,30,36,42].map(k=><Dust key={k} c={c} x={posOf(c,w,d0[w]+40-(d0[w]+40-e[w])*clamp01((k)/(D-L))**2)-dw*170} t={T-L-k} n={3} s={.8} dir={-dw} life={18}/>)}<Debris c={c} x={xw()-dw*200} t={T-L} n={6} s={.6}/></>};}
 if(s.s==='rear'){const RU=V?CH.rear.up_v3:CH.rear.up,up=kf(T,[[0,0],[V?6:5,-.25],[RU,1]]),r=Math.max(0,up),sk=clamp01(T/10);if(d0[o]<70)d[o]=d0[o]+(70-d0[o])*ease(sk);
  return {d,p:P2(pose('idle','roar',r,{rear:r,crouch:up<0?-up*1.6:0,swipe:0}),pose('charge','dodge',sk,{stride:1-sk})),sq:{[w]:up<0?up*.3:.1*Math.exp(-(T-RU)/5)*(T>=RU?1:0),[o]:-.08*arc(sk)} as St['sq'],front:w,sh:T>=RU&&T<RU+8?8:2,victim:o,
   fx:<><Dust c={c} x={xo()+dw*150} t={T-2} n={5} dir={dw}/><Dust c={c} x={xw()} t={T-RU+2} n={4} s={.7} dir={-dw}/></>};}
 if(s.s==='strike'){const hit=CH.strike.hit,dn=V?(T<3?0:T>=hit?1:inBack((T-3)/(hit-3),2.2)):kf(T,[[3,0],[hit,1]]),rec=V?(T<hit+10?0:outBack((T-hit-10)/Math.max(1,D-hit-10),1.4)):kf(T,[[hit+10,0],[D,1]]),hop=clamp01((T-2)/(hit+1));
  d[w]=d0[w]-80*dn*(1-rec);d[o]=d0[o]+90*ease(hop);const ix=posOf(c,w,d0[w]-80-GEO[kindOf(c,w)].reach*GEO[kindOf(c,w)].sc*.9);
  const pw=pose('roar','idle',rec,{rear:(1-dn)*(1-rec),strike:dn*(1-rec),swipe:dn*(1-rec),jaw:1-rec});
  return {d,y:one(o,60*arc(hop)) as St['y'],p:P2(pw,pose('dodge',undefined,0,{squeeze:T>=hit&&T<hit+5?1:0})),sq:{[w]:T>=hit?-.1*Math.exp(-(T-hit)/4):.08*dn,[o]:hop<1?.1*arc(hop):land(T-hit-1)} as St['sq'],
   ghost:one(w,T>3&&T<hit?[dw*60,70] as Pt:undefined) as St['ghost'],front:w,sh:T>=hit&&T<hit+14?15*(1-(T-hit)/14):0,snap:T>=hit?Math.exp(-(T-hit)/5):0,pre:T<hit?dn:0,imp:T-hit,impAt:[ix,GROUND-40],victim:o,
   fx:<><Ring x={ix} t={T-hit}/><Debris c={c} x={ix} t={T-hit} n={14}/><Dust c={c} x={ix} t={T-hit} n={6} s={1.3} dir={1}/><Dust c={c} x={ix} t={T-hit} n={6} s={1.3} dir={-1}/><Dust c={c} x={xo()} t={T-hit-1} n={4} s={.7} dir={dw}/></>,
   word:<Word t={RT-hit} text="MISS!" y={430} color={PAPER} size={170}/>};} // no 'bang' emote: its "!" landed on MISS! and clipped the top edge (bc004 v3 sheets f392-432)
 if(s.s==='impact'){const hit=CH.impact.hit,ct=Math.round(D*CH.impact.counter),ap=clamp01(T/hit),gapx=d0[w]+d0[o];d[w]=d0[w]-gapx*ap*ap;
  const kw=kindOf(c,w),ko=kindOf(c,o),ix=posOf(c,o,d0[o]-20),iy=GROUND-GEO[ko].top*GEO[ko].sc*.5;
  if(s.tank){const bo=kf(T,[[hit,0],[hit+10,1]]),fl=clamp01((T-ct)/11),an=kf(T,[[ct-9,0],[ct-2,1],[ct,0]]),lun=kf(T,[[ct-5,0],[ct,1],[ct+12,0]]);
   d[w]=T<hit?d[w]:-d0[o]+70*bo+100*(V?outBack(fl,1.3):1-(1-fl)*(1-fl));d[o]=d0[o]+30*an-70*lun;
   const po=T<hit?pose('idle','charge',ap,{stride:0,grit:1}):T<ct-9?pose('charge','win',clamp01((T-hit-6)/8),{stride:0,rear:0}):pose('win','charge',Math.max(an,lun),{stride:0,crouch:.5*an,strike:lun,rear:.3*an});
   const pw=T<hit?pose('charge'):T<ct?pose('hit','tired',clamp01((T-hit-8)/10)):pose('tired','hit',clamp01((T-ct+1)/4),{sweat:1});
   return {d,y:one(w,T>=ct?80*arc(fl):30*arc(bo)) as St['y'],p:P2(pw,po),tilt:one(w,T>=ct?-22*arc(fl)*1:-8*arc(bo)) as St['tilt'],
    sq:{[o]:T>=hit&&T<ct-9?-.14*Math.exp(-(T-hit)/7)*Math.cos((T-hit)*.95):T>=ct?.08*Math.exp(-(T-ct)/4):-.1*an,[w]:T<hit?.08*ap:T>=ct&&fl>=1?land(T-ct-11):0} as St['sq'],
    ghost:{[w]:T>2&&T<hit?[dw*80,0]:T>=ct+2&&T<ct+7?[-dw*40,-10]:undefined} as St['ghost'],front:T<ct?o:w,
    sh:T>=ct&&T<ct+14?18*(1-(T-ct)/14):T>=hit&&T<hit+12?13*(1-(T-hit)/12):0,snap:T>=ct?Math.exp(-(T-ct)/5):T>=hit?Math.exp(-(T-hit)/5):0,pre:T<hit?ap:T<ct?an:0,imp:T>=ct?T-ct:T-hit,big:false,impAt:[ix,iy],victim:w,
    fx:<><Star x={ix} y={iy} t={T-hit} s={1}/><Dust c={c} x={ix} t={T-hit} n={6} s={1.2} dir={dw}/><Debris c={c} x={ix} t={T-hit} n={8} s={.8}/><Star x={ix-dw*40} y={iy} t={T-ct} s={1.1}/><Ring x={ix} y={iy} t={T-ct} s={.8}/><Debris c={c} x={ix} y={iy+100} t={T-ct} n={12}/><Dust c={c} x={posOf(c,w,d[w])} t={T-ct-11} n={4} s={.8} dir={-dw}/></>,
    word:<><Word t={RT-hit} text={w==='a'?'BAM!':'WHAM!'} y={420}/><Word t={RT-ct} text={w==='a'?'WHAM!':'BAM!'} y={420} color={RED}/></>,emote:T>=ct+11?['dizzy',w]:undefined};}
  const kb=clamp01((T-hit)/14);if(!s.pin)d[o]=d0[o]+(pace2(c)&&((c as {long?:Side[]}).long??[]).length?90:220)*(V?outBack(kb,1.3):1-(1-kb)*(1-kb));
  const po=T<hit?pose('idle','roar',ap):pose('hit','tired',clamp01((T-hit-16)/14)),pw=T<hit?pose('charge'):s.pin?pose('charge','win',clamp01((T-hit)/8),{rear:.6,jaw:.7,grit:0}):pose('charge','roar',clamp01((T-hit)/10),{rear:.5*clamp01((T-hit)/10)});
  return {d,y:one(o,s.pin?0:70*arc(kb)) as St['y'],p:P2(pw,po),tilt:one(o,s.pin?0:-18*arc(kb)) as St['tilt'],sq:{[w]:T<hit?.08*ap:0,[o]:s.pin?-.15*clamp01((T-hit)/6):kb>=1?land(T-hit-14):0} as St['sq'],
   ghost:one(w,T>2&&T<hit?[dw*80,0] as Pt:undefined) as St['ghost'],front:w,sh:T>=hit&&T<hit+14?17*(1-(T-hit)/14):0,snap:T>=hit?Math.exp(-(T-hit)/5):0,pre:T<hit?ap:0,imp:T-hit,big:true,impAt:[ix,iy],victim:o,
   fx:<><Star x={ix} y={iy} t={T-hit} s={1.8}/><Ring x={ix} y={iy} t={T-hit} s={.8}/><Debris c={c} x={ix} y={iy+100} t={T-hit} n={12}/><Dust c={c} x={posOf(c,o,d[o])} t={T-hit-13} n={6} s={1.2} dir={dw}/></>,
   word:<Word t={RT-hit} text={w==='a'?'BAM!':'WHAM!'} y={420}/>};}
 // retreat: the winner (o) lands a finisher ground slam, the loser (w) is blown back, then turns and trudges off
 const sl=CH.retreat.slam,ld=CH.retreat.land,an=kf(T,[[0,0],[5,1]]),up=kf(T,[[4,0],[sl-2,1],[sl,0]]),bl=clamp01((T-sl)/(ld-sl)),walk=clamp01((T-ld-4)/Math.max(1,D-ld-4));
 const X4=x4(c),run=X4?clamp01((T-ld-2)/Math.max(1,D-ld-2)):0;   // engine 4 (coordinator 11-16: 13.5 s read static): the loser runs off frame, the winner struts after it
 d[w]=d0[w]+(X4&&LONGS(c,w)?55:90)*(V?outBack(bl,1.6):1-(1-bl)*(1-bl))+(X4?(pace2(c)?20:120)*run*run:60*walk);if(X4)d[o]=d0[o]-150*ease(run);const ix=posOf(c,o,d0[o]-GEO[kindOf(c,o)].reach*GEO[kindOf(c,o)].sc*.8);
 const po=T<sl?pose('idle','roar',up,{crouch:.5*an*(1-up),rear:up}):pose('roar','win',clamp01((T-sl-10)/10),{strike:Math.exp(-(T-sl)/6),jaw:.6+.4*Math.abs(Math.sin(T*.3)),rear:.5*clamp01((T-sl-8)/10)});
 const pw=T<sl?pose('tired','dodge',up):T<ld?pose('hit'):X4?pose('charge',undefined,0,{stride:1,sweat:1}):pose('tired',undefined,0,{stride:.4});
 const po2=X4&&T>=ld+2?pose('charge','win',.4,{stride:clamp01(run*3),jaw:.5+.4*Math.abs(Math.sin(T*.35))}):null;
 return {d,y:one(w,(pace2(c)?25:90)*arc(bl)) as St['y'],p:P2(pw,po2??po),tilt:one(w,(pace2(c)?-6:-20)*arc(bl)) as St['tilt'],sq:{[o]:T<sl?.1*up-.1*an*(1-up):-.12*Math.exp(-(T-sl)/4),[w]:land(T-ld)} as St['sq'],
  ghost:one(w,T>=sl&&T<sl+6?[-dw*70,-20] as Pt:undefined) as St['ghost'],face:(T>=ld?{[w]:o}:{}) as St['face'],front:o,sh:T>=sl&&T<sl+16?20*(1-(T-sl)/16):0,snap:T>=sl?Math.exp(-(T-sl)/5):0,pre:T<sl?up:0,imp:T-sl,big:true,impAt:[ix,GROUND-40],victim:w,
  word:<Word t={RT-sl} text="CRUNCH!" y={430} color={RED} size={190}/>,
  fx:<><Ring x={ix} t={T-sl} s={1.2}/><Ring x={ix} t={T-sl-4} s={.9}/><Debris c={c} x={ix} t={T-sl} n={16} s={1.2}/><Dust c={c} x={ix} t={T-sl} n={7} s={1.5} dir={1}/><Dust c={c} x={ix} t={T-sl} n={7} s={1.5} dir={-1}/><Dust c={c} x={posOf(c,w,d[w])} t={T-ld} n={3} s={.5} dir={-dw}/><Dust c={c} x={posOf(c,w,d[w])+dw*80} t={(T-ld-8)%20} n={3} s={.6} dir={dw} life={20}/></>};
};
// camera plan per shot: [start fraction, framing]; framings: two, close:<w|o|v>, low:<w|o>
// camera plan per shot, in frames: wind-up close on the attacker, two-shot on the hit, close on the reaction
const planOf=(s:Shot,D:number):[number,string][]=>{const h=CH.impact.hit,ct=Math.round(D*CH.impact.counter);
 return s.s==='charge'?[[0,'low:w']]:s.s==='rear'?[[0,'close:w']]:s.s==='strike'?[[0,'two'],[CH.strike.hit+5,'close:v']]
  :s.s==='impact'?(s.tank?(D>=48?[[0,'two'],[h+5,'close:o'],[ct-7,'two'],[ct+11,'close:v']]:[[0,'two'],[ct+11,'close:v']]):[[0,'two'],[h+5,'close:v']])
  :s.s==='retreat'?[[0,'two'],[CH.retreat.land,'close:v']]:[[0,'two']];};
const TONES=['#F2A51E','#7C5CE0','#22A58A','#DE5B4B'];
// v3 hit-stops per shot (real frame of the contact, stop length, power) and the contacts that get impact frames.
// Impact frames stay >= 20 frames apart (flash screening): a tank's first hit flashes only when the counter is 20+ frames later.
const stopsOf=(s:Shot,D:number):Stop[]=>{const h=CH.impact.hit,ct=Math.round(D*CH.impact.counter);
 if(s.s==='strike')return [[CH.strike.hit,stopFrames(.2),.3]];
 if(s.s==='impact')return s.tank?(ct-h>=16?[[h,stopFrames(.3),.45],[ct,stopFrames(.6),.75]]:[[ct,stopFrames(.6),.75]]):[[h,stopFrames(.6),.75]];
 if(s.s==='retreat')return [[CH.retreat.slam,stopFrames(1),1]];
 return [];};
const hitsOn=(s:Shot,D:number):[number,Side,number][]=>{const w=s.who??'a',o=other(w),h=CH.impact.hit,ct=Math.round(D*CH.impact.counter);   // [frame, victim, damage]
 return s.s==='impact'?(s.tank?[[h,o,.12],[ct,w,.3]]:[[h,o,.35]]):s.s==='retreat'?[[CH.retreat.slam,w,.35]]:[];};
const flashesOf=(s:Shot,D:number):number[]=>{const h=CH.impact.hit,ct=Math.round(D*CH.impact.counter);
 return s.s==='impact'?(s.tank?[ct]:[h]):s.s==='retreat'?[CH.retreat.slam]:[];};   // a tank's first hit gets the stop and shake, the counter gets the impact frames
// v3 camera plan: hold the two-shot through the hit and the knockback, cut to the reaction once the victim has landed
// v3: one camera block per shot (each shot has its own look); only the charge keeps its tracking solo. Fewer cuts: the bg-change
// ceiling (75/min) leaves room for the opening's angle changes and the verdict.
const planV3=(s:Shot,D:number):[number,string][]=>s.s==='charge'?planOf(s,D):[[0,'two']];
const Clash:React.FC<{c:Case;s:Shot;t:number;dur:number;seed:number;d0:Dist;dm0?:Dist;line?:string;gi?:number;comp?:string;probe?:{cam?:Cam};camIn?:Cam}>=({c,s,t,dur,seed,d0,dm0={a:0,b:0},line='',gi=0,comp:cmp,probe,camIn})=>{
 const V=v3(c),S=V?stopsOf(s,dur):[],A=S.length?hitWarp(t,dur,S):t,f=useCurrentFrame();
 const st=shotState(c,s,A,dur,d0,t),w=s.who??'a',o=other(w),plan=V?planV3(s,dur):planOf(s,dur);let bi=0;const pf=(v:number)=>v;for(let i=0;i<plan.length;i++)if(A>=pf(plan[i][0]))bi=i;
 const b0=pf(plan[bi][0]),b1=bi+1<plan.length?pf(plan[bi+1][0]):dur,bt=A-b0,u=bt/Math.max(1,b1-b0),[k,who]=plan[bi][1].split(':');
 const jit=V?stopJitter(t,S):0,r:Side=who==='w'?w:who==='o'?o:who==='v'?(st.victim??o):w,x=(q:Side)=>posOf(c,q,st.d[q])+(q===st.victim?jit:0),tq=(q:Side)=>q===st.front?A*1.2:A+7;
 const H=(q:Side)=>headAt(c,q,x(q),st.p[q],tq(q),st.face?.[q],st.y?.[q]??0),push=(1+.06*u)*(1+.14*(st.pre??0)),sn=1+(st.big?.3:.1)*(st.snap??0);
 const G=GEO[kindOf(c,r)],fd=(st.face?.[r]??r)==='a'?1:-1;void G;
 // v3 (owner 11-16): whole bodies only. 'two' fits both body boxes; 'close'/'low' become a solo full-body shot of the animal the
 // current caption names (else the plan's pick), drawn alone (the other is off screen, never half in frame)
 // v3 compositions (owner 11-16: real framing changes, not palette swaps). The compiler gives every clash line one: chase (the mover
 // big and near, the other small and far), low (from below: silhouettes against the light), ecu (head-on bite close-up, a declared
 // insert the framing gate exempts), vertical / diag (one above the other: long animals fill the portrait frame), two (side by side).
 const X4c=x4(c),comp=V?(cmp??'two'):'two',ms0=(posOf(c,'a',d0.a)+posOf(c,'b',d0.b))/2,ms=X4c&&comp==='diag'?ms0:(x('a')+x('b'))/2,G2=(q:Side)=>GEO[kindOf(c,q)];
 const near:Side=comp==='chase'||(X4c&&comp==='low')?(cueSubj(c,f,line)??w):w;   // the animal the caption names is the near, big one (engine 4: silhouettes too)
 // engine 4: nobody hangs in the air. 'dive' / 'diag' put the raised animal on a ledge it jumps down from (the lunge starts and ends on ground)
 const lift=(q:Side)=>X4c?0:comp==='dive'&&q===w?G2(q).top*G2(q).sc*.4:comp==='diag'&&q===o?G2(q).top*G2(q).sc*1.2:0;
 const jmp=comp==='dive'?clamp01(A/CH.impact.hit):clamp01((A-4)/(CH.retreat.slam-4)),liftY=(q:Side)=>X4c?((comp==='dive'&&q===w)||(comp==='diag'&&q===o)?200*arc(jmp):0):lift(q);
 const ledgeX=(q:Side)=>comp==='dive'?ms0+(posOf(c,q,d0[q])-ms0)*.1+(q==='a'?-40:40):ms0+(posOf(c,q,d0[q])-ms0)*.55;
 const ledge=(q:Side)=>{const h=lift(q);if(!X4c||!h||c.mask)return null;const W=(G2(q).reach+G2(q).back)*G2(q).sc*.9,x0=ledgeX(q),H=HAB[c.bg];
  return <path key={'ledge'+q} d={`M${x0-W/2-60} ${GROUND+40}L${x0-W/2} ${GROUND-h+18}Q${x0} ${GROUND-h-14} ${x0+W/2} ${GROUND-h+18}L${x0+W/2+60} ${GROUND+40}Z`} fill={H.mid} stroke={INK} strokeWidth={9} strokeLinejoin="round"/>;};
 // engine 4 layouts (coordinator 11-17): each clash line's comp (compiled in order from one fixed list) is a fixed staging held for the
 // whole shot: [x spread, far-animal rise, near scale, far scale]. The far animal stands higher up the ground plane and apart from the
 // near one (never overlapping its head), so no layout shares the opening's side-by-side read. near = the caption animal (chase/low),
 // the receiver (dive, 'stacked': the attacker looms above and behind), the winner (diag), or the loser in the retreat.
 const L4:Record<string,[number,number,number,number]>={chase:[.82,340,1.4,1.25],low:[1.05,380,1.45,.95],dive:[.8,460,1.45,1.2],diag:[.82,300,1.35,1.25]};
 const nearOf:Side=comp==='dive'?o:comp==='diag'?(s.s==='retreat'?w:o):near;
 const st4=(q:Side,xx:number,yy:number):[number,number,number]=>{const [k0,up,sn,sf]=L4[comp],k=LONGP&&comp==='low'?k0*(LOW_SPREAD[kindOf(c,((c as {long?:Side[]}).long??['a'])[0])]??.78):LONGP&&pace2(c)&&(comp==='diag'||comp==='dive')?k0*(comp==='diag'?.62:.75):k0;return [ms+(xx-ms)*k,yy+(q===nearOf?0:up),q===nearOf?sn:sf];};
 // long-body pairs (CTO 11-17, bc002v2): two whole long bodies in one frame read small. The charge plays as a single-animal shot of
 // the caption animal; the retreat keeps the two-shot through the slam, then
 // cuts to whichever animal the caption names. Whole bodies only (the framing gates), each at least ~55% of the frame width.
 const LONGP=X4c&&((c as {long?:Side[]}).long??[]).length>0,cs0=cueSubj(c,f,line);
 // long-pair contact (CTO 11-20): an impact or retreat line is one single-animal reaction shot, the struck animal framed large (a
// two-shot of an overlapping long pair spans < 70 % at contact); the whole line, so no shot drops under 0.8 s. If the line's caption
// names only the other animal, that one is shown (caption_subject)
 const contactX=LONGP&&pace2(c)&&(s.s==='impact'||s.s==='retreat'),struck:Side=s.s==='retreat'||s.tank?w:o;
 const named=new Set(c.subs.filter(q=>q.line===line).map(q=>sideIn(c,q.text)).filter((x):x is Side=>!!x)),reactS:Side=named.has(struck)||!named.size?struck:other(struck);
 const soloX=LONGP&&(s.s==='charge'?true:contactX?true:s.s==='retreat'&&!pace2(c)?A>=CH.retreat.slam+1:false);
 const stg=(q:Side,xx:number,yy:number):[number,number,number]=>soloX?[xx,yy,1.2]:X4c&&L4[comp]?st4(q,xx,yy):comp==='chase'?(X4c?[ms+(xx-ms)*.72,yy+(q===near?0:260),q===near?1.5:.95]:q===near?[xx,yy,1.35]:[xx,yy+380,.72])
  :comp==='low'?(X4c?[ms+(xx-ms)*.75,yy+(q===near?0:240),q===near?1.5:.95]:[xx,yy+(q===o?150:0),1])
  :comp==='dive'?(X4c?[xx,yy+liftY(q),q===w?1.3:.9]:[ms+(xx-ms)*.1+(q==='a'?-40:40),yy+(q===w?liftY(q):0),1])   // the mover dives from above
  :comp==='vertical'?[ms+(xx-ms)*.1+(q==='a'?-40:40),yy+(q===o?G2(q).top*G2(q).sc*.4:0),1]
  :comp==='diag'?(X4c?[ms+(xx-ms)*.72,yy+liftY(q)+(q===o?0:250),q===o?1.45:.95]:[ms+(xx-ms)*.55,yy+(q===o?liftY(q):0),1]):[xx,yy,1];
 const SG=(q:Side)=>stg(q,x(q),st.y?.[q]??0);
 const solo=(V&&comp==='two'&&(k==='close'||k==='low'))||soloX,rs:Side=contactX?(named.size>1?(cueSubj(c,f,line)??reactS):reactS):solo?(cueSubj(c,f,line)??r):r,bx=(q:Side)=>{const g=SG(q),sp=Math.abs(posOf(c,q,ah.d[q])-posOf(c,q,st.d[q]))/3;return boxOf(c,q,g[0],g[1],st.face?.[q],st.p[q].rear,g[2]*(1+(contactX?.15:.35)*Math.min(1,sp/60)));};   // + the velocity stretch (Animal sqAlong)
 const ah=V?shotState(c,s,S.length?hitWarp(Math.min(dur,t+3),dur,S):Math.min(dur,t+3),dur,d0):st,bxA=(q:Side)=>{const g=stg(q,posOf(c,q,ah.d[q]),ah.y?.[q]??0);return boxOf(c,q,g[0],g[1],ah.face?.[q],ah.p[q].rear,g[2]);};   // 3 frames ahead
 const ah6=V?shotState(c,s,S.length?hitWarp(Math.min(dur,t+6),dur,S):Math.min(dur,t+6),dur,d0):st,bxB=(q:Side)=>{const g=stg(q,posOf(c,q,ah6.d[q]),ah6.y?.[q]??0);return boxOf(c,q,g[0],g[1],ah6.face?.[q],ah6.p[q].rear,g[2]);};   // and 6 ahead (knockback overshoot)
 const HS=(q:Side):Pt=>{const g=SG(q),h=headAt(c,q,g[0],st.p[q],tq(q),st.face?.[q],g[1]);return [g[0]+(h[0]-g[0])*g[2],GROUND-g[1]+(h[1]-GROUND+g[1])*g[2]];};
 const fl0=V&&!(x4(c)&&s.tank)?flashesOf(s,dur)[0]:undefined,look0=V?lookOf(4+2*gi+(pace2(c)?0:bi+(fl0!==undefined&&t>=fl0?1:0)+(x4(c)&&s.s==='retreat'&&A>=CH.retreat.land+14&&!LONGP?3:0)+(soloX?1:0))):undefined,look=comp==='low'?{tone:'#FFF1C9',rx:-20,rz:look0?.rz??0}:look0,tg=look&&(look.rx||look.rz)?.93:1;   // a new angle after the impact frames;   // gi = clash line index in the film (Film root)
 const HSA=(q:Side):Pt=>{const g=stg(q,posOf(c,q,ah.d[q]),ah.y?.[q]??0),h=headAt(c,q,g[0],ah.p[q],tq(q)+3,ah.face?.[q],g[1]);return [g[0]+(h[0]-g[0])*g[2],GROUND-g[1]+(h[1]-GROUND+g[1])*g[2]];};
 const PR=(q:Side,b:Box,mv=true):Box=>X4c&&comp!=='ecu'&&LONGS(c,q)&&!(s.s==='strike'&&q===w)?headRegions(c,q,b,st.face?.[q],HS(q)[0],ah.face?.[q]===st.face?.[q]?HSA(q)[0]:HS(q)[0],GEO[kindOf(c,q)].sc*SG(q)[2],mv?Math.abs(posOf(c,q,ah.d[q])-posOf(c,q,st.d[q]))*2:0,contactX?200:260,contactX?120:300):b;   // the stretch and smear copies of a fast body   // declared partial (mix.py / compiler)
 const hb=():Box=>{const A=HS('a'),Bh=HS('b');return [Math.min(A[0],Bh[0])-230,Math.min(A[1],Bh[1])-230,Math.max(A[0],Bh[0])+230,Math.max(A[1],Bh[1])+200];};
 const flee=X4c&&s.s==='retreat',bxC=(q:Side)=>{const dd=Math.min(st.d[q],d0[q]+140),g=stg(q,posOf(c,q,dd),0);return boxOf(c,q,g[0],g[1],undefined,0,g[2]);};
 const cam3=V?(comp==='ecu'?fitBoxes([hb()],3.4,760,tg):solo?fitBoxes((contactX?[bx(rs),...(ah.face?.[rs]===st.face?.[rs]?[bxA(rs)]:[]),...(ah6.face?.[rs]===st.face?.[rs]?[bxB(rs)]:[])]:[bx(rs),bxA(rs)]).map(b=>PR(rs,b,false)),contactX?4.5:soloX&&LONGS(c,rs)?3.4:2.4,soloX?(s.s==='charge'?620:440):820,contactX?tg*(rs===w?.86:.92):tg):flee?fitBoxes([bx(o),bxA(o),bx(w),bxA(w)].map((b,i)=>PR(i<2?o:w,b)),pace2(c)?4.5:3.2,A<CH.retreat.land||pace2(c)?900:420,tg):fitBoxes((X4c&&(comp==='chase'||comp==='diag')?[bx('a'),bx('b'),bxA('a'),bxA('b')]:[bx('a'),bx('b'),bxA('a'),bxA('b'),bxB('a'),bxB('b')]).map((b,i)=>PR(i%2?'b':'a',b)),comp==='two'?2:X4c?(pace2(c)?4.5:3.2):2.6,X4c?(LONGP&&comp==='low'?600:({chase:560,low:720,dive:760,diag:900} as Record<string,number>)[comp]??820):comp==='low'?620:820,X4c&&comp==='low'?tg*.92:tg)):null as unknown as Cam;   // low: 8% margin, the strike snap stretches the body for a frame (bc002v2 f233)
 const cam0=V?cam3:k==='close'?at([H(r)[0]+fd*20,H(r)[1]+50],540,900,Math.min(2.6,soloZ(kindOf(c,r))*1.25)*push*Math.min(sn,1.1)):k==='low'?soloCam(c,r,H(r),fd,950,push*Math.min(sn,1.1)):fitCam(c,x('a'),x('b'),H('a'),H('b'),1040,1.55,push*sn,.12);   // v3: more room behind each body (art v3 bodies are fuller; a blown-back animal stays in frame)
 if(probe){probe.cam=cam0;return null;}
 const cam=camIn??cam0;
 let imp:Imp=null;
 const ecuOn=(h:number)=>{const v=hitsOn(s,dur).find(q=>q[0]===h)?.[1];return X4c&&!s.tank&&!!v&&XK.has(kindOf(c,v))&&!pace2(c);};   // 3 ECUs a film (coordinator 11-16): opening hit, the clean impact, the finisher; the tank counter gets neither ECU nor flash
 if(V){const fh=flashesOf(s,dur).find(h=>t>=h&&t<h+4&&!ecuOn(h)&&!(X4c&&s.tank)&&!pace2(c));if(fh!==undefined&&st.impAt){const A=HS('a'),Bh=HS('b'),pt:Pt=comp==='two'?st.impAt:[(A[0]+Bh[0])/2,(A[1]+Bh[1])/2];imp={k:t-fh,x:pt[0],y:pt[1],sil:true,gold:true};}}
 else imp=st.big&&st.imp!==undefined&&st.imp>=0&&st.imp<4&&st.impAt?{k:st.imp,x:st.impAt[0],y:st.impAt[1],sil:st.big}:null;
 const whip=0*seed,dep=X4c&&(comp==='chase'||comp==='low'||comp==='diag'),bigS:Side=SG('a')[2]>=SG('b')[2]?'a':'b',back=dep?other(bigS):other(st.front),frontS=dep?bigS:st.front;
 // v3: screen velocity -> area-preserving stretch along the motion, smear copies on fast moves, follow-through on body tilt (r>1 overshoots)
 const prev=V?shotState(c,s,S.length?hitWarp(Math.max(0,t-1),dur,S):Math.max(0,t-1),dur,d0):st;
 const vel=(q:Side):Pt=>[posOf(c,q,st.d[q])-posOf(c,q,prev.d[q]),-((st.y?.[q]??0)-(prev.y?.[q]??0))];   // world units/frame: a close-up must not magnify the stretch
 const smear=(q:Side):Pt|undefined=>{const v=vel(q),g=clamp01((Math.abs(v[0])-12)/24)*1.6;return g>0?[v[0]*g,v[1]*g]:undefined;};   // grows with speed (no on/off threshold: that flickered)
 const tiltOf=(q:Side)=>V?follow2(tau=>{const a=S.length?hitWarp(Math.max(0,tau),dur,S):Math.max(0,tau);return shotState(c,s,a,dur,d0).tilt?.[q]??0;},t,3,.5,1.2,20):st.tilt?.[q];
 const H3=V?hitsOn(s,dur):[],dmg=(q:Side)=>Math.min(1,dm0[q]+H3.reduce((a,[h,v,k])=>a+(v===q&&t>=h?k:0),0));
 const exprOf=(q:Side):Art['expr']=>{const got=H3.find(([h,v])=>v===q&&t>=h&&t<h+24),gave=H3.find(([h,v])=>v!==q&&t>=h-6&&t<h+10);return got?'hurt':gave?'roar':undefined;};
 // engine 4 faces (coordinator 11-16: every shot a readable face): the newest event wins - a hit received (dazed; the winner cries),
 // a hit given (wind-up face, then smug) - else the shot's base: the mover mad (the winner smug on its charge), whoever it comes at shocked
 const X=X4c,E=(e:XFx['expr'],k=1,ex:XFx={}):XFx=>({expr:e,k,...ex}),SH=():XFx=>({expr:'shock',k:1.1,sweat:1,twitch:f%5<1?1:0});
 const baseX=(q:Side):XFx=>{const me=q===w,win=q===c.winner;
  if(s.s==='charge')return me?E(win?'smug':'mad'):SH();
  if(s.s==='rear')return me?E('mad'):win?E('deadpan'):SH();
  if(s.s==='strike')return A<CH.strike.hit?(me?E('mad'):win?E('smug'):SH()):me?E('shock',1.2,{sweat:1}):E('smug');
  if(s.s==='impact')return me?hardX(c,q):SH();
  if(s.s==='retreat')return me?SH():hardX(c,q);
  return E(win?'smug':'mad');};
 const xfOf=(q:Side):XFx|undefined=>{if(!X)return undefined;const got=H3.filter(([,v])=>v===q),gave=H3.filter(([,v])=>v!==q);
  const fl=Math.max(0,...got.map(([h])=>paperFlat(t,h,3,12)));
  const ev:[number,XFx][]=[...got.filter(([h])=>t>=h&&t<h+40).map(([h]):[number,XFx]=>[h,E(q===c.winner?'cry':'dazed',clamp01((t-h)/4),{sweat:1})]),
   ...gave.filter(([h])=>t>=h-14&&t<h+30).map(([h]):[number,XFx]=>[h-14,t<h?hardX(c,q):E('smug')])].sort((a,b)=>b[0]-a[0]);
  const ld=CH.retreat.land,run=s.s==='retreat'&&q===w&&A>=ld;   // the loser turns (eye-lag whip) and runs off crying
  return {flat:fl*(contactX?.3:1),flatAng:0,...(run?E('cry',1,{sweat:1}):ev[0]?.[1]??baseX(q)),...(run&&A<ld+8?{lag:[30*(1-(A-ld)/8),-12] as Pt,twitch:1}:{})};};
 const ecuH=X?flashesOf(s,dur).map(h=>{const v=H3.find(q=>q[0]===h)?.[1];return v&&ecuOn(h)&&t>=h&&t<h+ECU_LEN?{v,u:t-h}:null;}).find(v=>v):null;
 const er:Side=ecuH?cueSubj(c,f,line)??ecuH.v:'a',panel=ecuH?<Ecu c={c} r={er} p={st.p[er]} t={tq(er)} f={f} u={ecuH.u} face={st.face?.[er]} win={er===c.winner} hitter={er!==ecuH.v} vi={s.s==='retreat'?2:1}/>:null;
 const pq=(q:Side):PX=>X&&comp==='low'&&LOWB.has(kindOf(c,q))?{...st.p[q],rear:(st.p[q].rear??0)*.3}:contactX&&LONGS(c,q)?keepLong(st.p[q]):st.p[q];
 const one=(q:Side)=><B key={q} c={c} r={q} xf={xfOf(q)} dark={comp==='low'&&!c.mask} s={SG(q)[2]} fx={V?{dmg:dmg(q),expr:exprOf(q)}:undefined} x={SG(q)[0]} p={pq(q)} t={tq(q)} y={SG(q)[1]} sq={st.sq?.[q]} ghost={st.ghost?.[q]??(V?smear(q):undefined)} face={st.face?.[q]} tilt={tiltOf(q)} vel={V?vel(q):undefined}/>;
 // impact words sit above the animals, or below them when the animals reach the top (owner 11-16: no word on a silhouette)
 const LN=c.lines.find(x=>x.id===line),WS:[number,number]=s.s==='strike'?[5*170*.62,170]:s.s==='retreat'?[7*190*.62,190]:[5*200*.62,200];
 const WF=V?wordFit(cam,solo?[bx(rs)]:[bx('a'),bx('b')],{w:WS[0],h:WS[1]*1.15,card:cardBot(c,LN?.stat,120)}):{y:430,k:1},wy=WF.y-430;   // low: animals sit high, the word goes under them (not on the stat card)   // impact words off the animals (owner 11-16)
 return <AbsoluteFill><World c={c} cam={cam} sh={V?0:st.sh} sk={V?(k0=>contactX?{x:k0.x*.4,y:k0.y*.4,r:k0.r*.4}:k0)(shakeAt(t,f,S,dirOf(w))):undefined} imp={imp} whip={whip} burst={V?undefined:k==='close'?TONES[(seed+bi)%4]:undefined} look={look}>{X4c&&L4[comp]&&comp!=='low'&&!soloX&&!c.mask&&(()=>{const up=L4[comp][1],H=HAB[c.bg],gy=GROUND-up+14;return <g key="floor"><rect x={-5000} y={gy} width={11000} height={8000} fill={H.g} opacity={.9}/><rect x={-5000} y={gy} width={11000} height={10} fill={H.line??INK} opacity={.55}/>{[0,1,2].map(i=><rect key={i} x={-5000} y={gy+(up+40)*(i+1)/3.4} width={11000} height={6} fill={H.line??INK} opacity={.18}/>)}</g>;})()}{X4c&&comp==='low'&&!c.mask&&<rect x={-1500} y={GROUND+8} width={4200} height={1400} fill="#4A3524"/>}{ledge('a')}{ledge('b')}{(!solo||rs===back)&&one(back)}{!imp&&!c.mask&&(comp==='two'||comp==='low')&&st.fx}{(!solo||rs===frontS)&&one(frontS)}{!imp&&!c.mask&&st.emote&&(st.emote[0]==='bang'?<Bang x={H(st.emote[1])[0]} y={H(st.emote[1])[1]-170} t={bt} s={1.2}/>:<Dizzy x={H(st.emote[1])[0]} y={H(st.emote[1])[1]-150} t={A}/>)}</World>{!c.mask&&(V?<div style={{position:'absolute',left:0,top:wy,width:1080,height:1920,transform:`scale(${WF.k})`,transformOrigin:'540px 430px'}}>{st.word}</div>:st.word)}{panel}</AbsoluteFill>;
};

// ---------------- verdict: one line + one image (the winner's hero shot under the stamped heading), then the loop ----------------
const Verdict:React.FC<{c:Case;t:number;dur:number;k:number}>=({c,t,dur,k})=>{
 const w=c.winner,l=other(w),f=useCurrentFrame(),V=c.verdict,head=/HYPOTHETICAL/i.test(V.head)?V.head:'HYPOTHETICAL '+V.head;   // never a bare "WINNER"
 const T=k===0?t:t+90,beat=Math.floor(T/40),bt=T-beat*40,flex=kf(bt,[[0,0],[7,1],[26,1],[38,.3]]);
 const x={[w]:posOf(c,w,60),[l]:posOf(c,l,230+Math.min(140,T*1.2))} as Record<Side,number>;
 const pw=pose('win','roar',flex*.8,{rear:.5+.35*flex,swipe:.5+.5*Math.sin(T*.25)}),pl=pose('tired',undefined,0,{stride:.35});
 const hw=headAt(c,w,x[w],pw,T+5),cam=k===0?soloCam(c,w,hw,dirOf(w),1010,(1+.03*T/90)*(1+.1*Math.exp(-bt/3))):at([hw[0]+dirOf(w)*20,hw[1]+50],540,1040,Math.min(2.6,soloZ(kindOf(c,w))*1.25)*(1+.04*t/Math.max(1,dur)));   // a second verdict line gets its own image: close-up on a colour backdrop
 const txt2=k===0?null:(V.pop2??V.note2??null);
 return <AbsoluteFill><World c={c} cam={cam} sh={bt<8?10*(1-bt/8):0} burst={k===0&&!v3(c)?undefined:'#7C5CE0'}>
  <g opacity={.5}>{Array.from({length:14}).map((_,i)=>{const a=(i*25.7+f*1.2)*Math.PI/180;return <path key={i} d={`M${hw[0]} ${hw[1]+60}L${hw[0]+Math.cos(a)*1700} ${hw[1]+60+Math.sin(a)*1700}L${hw[0]+Math.cos(a+.16)*1700} ${hw[1]+60+Math.sin(a+.16)*1700}Z`} fill="#FFF3B0"/>;})}</g>
  <B c={c} r={l} x={x[l]} p={pl} t={T} face={w} fx={{dmg:.6,expr:'hurt'}}/>
  <B c={c} r={w} x={x[w]} p={pw} t={T+5} sq={.06*flex} fx={{dmg:.3,expr:'smug'}}/>
  {bt<30&&<><Ring x={x[w]} t={bt-2} s={1.2}/><Debris c={c} x={x[w]+dirOf(w)*100} t={bt-2} n={12}/></>}
  {Array.from({length:16}).map((_,i)=>{const tt=(T+i*7)%46,a=-Math.PI*(.15+.7*rnd(i));return <path key={i} d="M0 -16L5 -5L16 0L5 5L0 16L-5 5L-16 0L-5 -5Z" fill={i%2?GOLD:'#FFFFFF'} stroke={INK} strokeWidth={3} transform={`translate(${hw[0]+Math.cos(a)*tt*13} ${hw[1]+Math.sin(a)*tt*13+tt*tt*.12}) scale(${1.6-tt/46}) rotate(${tt*9})`} opacity={1-tt/46}/>;})}
 </World>
 <div style={{position:'absolute',left:0,top:112,width:1080,zIndex:15,transform:`scale(${k===0?1.12-.12*pop(t):1}) rotate(-3deg)`}}>
  <div style={{...txt,fontSize:Math.min(96,950/(.62*head.length)),color:PAPER}}>{head}</div>
  <div style={{...txt,fontSize:fit(V.name,190),color:GOLD,marginTop:6,WebkitTextStroke:`16px ${INK}`,textShadow:`8px 10px 0 ${INK}`}}>{V.name}</div></div>
 <div style={{position:'absolute',left:0,top:468,width:1080,display:'flex',justifyContent:'center',zIndex:16}}><div style={{fontFamily:'Quiet Sans',fontWeight:800,fontSize:36,color:PAPER,background:INK,borderRadius:30,padding:'8px 26px',letterSpacing:1}}>{txt2??V.note}</div></div>
 </AbsoluteFill>;
};

// v3 verdict (owner 11-16): the decisive action, the beaten animal flees out of frame (an exit: the framing gate exempts the loser in
// VERDICT_EXIT), then the winner's pose alone. Land: a lunging bite with a head shake; water: a ram. One short honest line on screen.
const VERDICT_EXIT:[number,number]=[14,34];
const Verdict3:React.FC<{c:Case;t:number;dur:number;k:number;g:number;off?:number}>=({c,t:t0,dur,k,g,off=0})=>{
 const w=c.winner,l=other(w),f=useCurrentFrame(),V=c.verdict,hit=8,S:Stop[]=k===0?[[hit,stopFrames(.6),.8]]:[],t=k===0?(S.length?hitWarp(t0,Math.max(dur,40),S):t0):t0+60,W=!!HAB[c.bg].water;
 const [e0,e1]=VERDICT_EXIT,pose2=t>=e1;
 const lg=kf(t,[[0,0],[hit,1],[hit+10,.6]]),shake=t>=hit&&t<hit+12&&!W?14*Math.sin((t-hit)*1.9)*(1-(t-hit)/12):0;
 const pw=pose2?pose('win','roar',.6+.4*Math.sin(t*.2),{rear:.45,jaw:.7}):t<hit?pose('roar',undefined,0,{crouch:.4*(1-lg),strike:inBack(t/hit,2),jaw:.9}):pose('charge','roar',clamp01((t-hit)/10),{strike:W?.9:.5,jaw:1,head:shake});
 const dw=pose2?40:t<hit?60-80*lg:-20,flee=clamp01((t-e0)/(e1-e0)),dl=t<hit?40:t<e0?40+120*outBack((t-hit)/6,1.4):160+1500*flee*flee;
 const xw=posOf(c,w,dw),xl=posOf(c,l,dl),pl=t<e0?pose('hit','tired',clamp01((t-hit)/8),{sweat:1}):pose('charge',undefined,0,{stride:1,sweat:1});
 const look=lookOf(g+(pose2?1:0)),tg=look.rx||look.rz?.93:1,bw=boxOf(c,w,xw,0,undefined,pw.rear);
 const ly=GEO[kindOf(c,l)].top*GEO[kindOf(c,l)].sc*1.1;   // loser far and high, winner near and big: not the opening's side-by-side
 const cam=pose2?(cm=>({...cm,cx:cm.cx+off/cm.z}))(fitBoxes([bw],2.6,1060,tg)):fitBoxes([boxOf(c,w,posOf(c,w,60),0,undefined,.5,1.35),boxOf(c,l,posOf(c,l,40),ly,undefined,0,.75)],2,860,tg*.95);   // held: the loser is knocked out of it
 const ix=(xw+xl)/2,iy=headAt(c,l,xl,pl,t)[1],imp:Imp=null;   // no impact frames here: hit-stop + shake + word carry it (bg-change ceiling)
 const panel=x4(c)&&k===0&&S.length&&t0>=hit+S[0][1]&&t0<hit+S[0][1]+CUT_LEN&&XK.has(kindOf(c,l))?<Insert c={c} r={l} p={pl} t={t} f={f} u={t0-hit-S[0][1]}/>:null;
 return <AbsoluteFill><World c={c} cam={cam} imp={imp} look={look} sk={shakeAt(t0,f,S,dirOf(w))}>
  {!pose2&&<B c={c} r={l} x={xl} y={ly} s={.75} p={pl} t={t} face={t>=e0?l===('a' as Side)?'b':'a':undefined} fx={{dmg:.6,expr:'hurt'}} xf={x4(c)?{flat:paperFlat(t0,hit,3,12),...(t>=hit?{expr:'shock',k:1,sweat:1}:{})}:undefined}/>}
  {!imp&&!c.mask&&!pose2&&<><Star x={ix} y={iy} t={t-hit} s={1.4}/><Ring x={ix} y={W?iy:GROUND} t={t-hit} s={1}/><Debris c={c} x={ix} y={W?iy:GROUND} t={t-hit} n={12}/>{[0,5,10].map(q=><Dust key={q} c={c} x={xl+dirOf(l)*120} t={t-e0-q} n={4} s={.9} dir={dirOf(l)} life={16}/>)}</>}
  <B c={c} r={w} x={xw} s={pose2?1:1.35} p={pw} t={t+5} sq={t>=hit&&t<hit+6?-.12:0} fx={{dmg:.3,expr:pose2?'smug':'roar'}} xf={x4(c)?(pose2?{expr:'smug',k:1}:t<hit?rage(c,w):{}):undefined}/>
  {!imp&&!c.mask&&pose2&&<><Ring x={xw} t={t-e1} s={1.2}/>{Array.from({length:12}).map((_,i)=>{const tt=(t+i*7)%40,a=-Math.PI*(.15+.7*rnd(i)),h=headAt(c,w,xw,pw,t+5);return <path key={i} d="M0 -16L5 -5L16 0L5 5L0 16L-5 5L-16 0L-5 -5Z" fill={i%2?GOLD:'#FFFFFF'} stroke={INK} strokeWidth={3} transform={`translate(${h[0]+Math.cos(a)*tt*12} ${h[1]+Math.sin(a)*tt*12}) scale(${1.5-tt/40})`} opacity={1-tt/40}/>;})}</>}
 </World>
 {!c.mask&&t0>=hit&&t0<hit+24&&!pose2&&<Word t={t0-hit} text={verdictWord(c,W)} y={wordY(cam,[boxOf(c,w,xw,0,undefined,pw.rear,1.35),boxOf(c,l,xl,ly,undefined,0,.75)])} color={RED}/>}{panel}
 {!c.mask&&pose2&&<><div style={{position:'absolute',left:0,top:118,width:1080,zIndex:15,transform:`scale(${1.1-.1*pop(t0-e1)}) rotate(-3deg)`}}>
  <div style={{...txt,fontSize:50,color:PAPER,WebkitTextStroke:`10px ${INK}`}}>HYPOTHETICAL WINNER</div>
  <div style={{...txt,fontSize:fit(V.name,190),color:GOLD,marginTop:6,WebkitTextStroke:`16px ${INK}`,textShadow:`8px 10px 0 ${INK}`}}>{V.name}</div></div>
  <div style={{position:'absolute',left:0,top:420,width:1080,display:'flex',justifyContent:'center',zIndex:16}}><div style={{fontFamily:'Quiet Sans',fontWeight:800,fontSize:40,color:PAPER,background:INK,borderRadius:30,padding:'8px 28px'}}>{k===0?V.note:(V.note2??V.note)}</div></div></>}
 </AbsoluteFill>;
};

// ---------------- frame ----------------
// one size for every caption: captions.py keeps each caption <= 18 characters, which fits 1020 px at CAP_FONT
const CAP_FONT=92;
// engine 4 verdict (coordinator 11-16, as bc004 r3): an ECU of the winner's jaws clamping the loser (hit-stop, CHOMP), a head toss that
// flings the loser out of frame, then the winner alone (Verdict3's hero pose and stamped heading, entered at its exit frame).
const VX_FLING=16,VX_HERO=28,VX_HERO2=22;
// verdict impact by species (coordinator 11-17): only jaw animals bite; tusk/horn/head animals ram and flip the loser out of frame
const BITERS=new Set(['lion','tiger','grizzly','polar','hippo','croc','shark','orca','wolf','hyena','leopard','jaguar','cheetah','komodo','anaconda']);
const verdictWord=(c:Case,W:boolean)=>W?'WHAM!':BITERS.has(kindOf(c,c.winner))?'CHOMP!':'SMASH!';
const VerdictX:React.FC<{c:Case;t:number;dur:number;g:number}>=({c,t:t0,dur,g})=>{
 const w=c.winner,l=other(w),f=useCurrentFrame(),hit=8,S:Stop[]=[[hit,stopFrames(.6),.8]],t=hitWarp(t0,Math.max(dur,40),S);
 const VH=pace2(c)?VX_HERO2:VX_HERO;   // pace 2: the hero pose gets >= 0.8 s
 if(t0>=VH)return <Verdict3 c={c} t={t0-VH+40} dur={dur} k={0} g={g} off={((c as {long?:Side[]}).long??[]).length&&pace2(c)?160:0}/>;
 if(!BITERS.has(kindOf(c,w)))return <VerdictRam c={c} t={t0} dur={dur} g={g}/>;
 // nape bite (coordinator 11-17): the loser stands ahead facing away, the winner comes down on its neck/shoulders from behind, so
 // the loser's whole body stays readable in front of the jaws; then a head toss flings it up and out of frame
 const dw=dirOf(w),ln=clamp01(t/hit),fl=clamp01((t-VX_FLING)/10),shk=t>=hit&&t<VX_FLING?10*Math.sin((t-hit)*2.3):0;
 const bite=(a:number)=>pose('roar',undefined,0,{rear:.35*(1-a),strike:a,jaw:1-a*.9});
 const pw=t<hit?bite(inBack(ln,2)):pose('roar',undefined,0,{strike:1,jaw:t<VX_FLING?.1:.1+.8*fl,head:shk-35*arc(fl*1.4)});   // jaws stay on the nape (the charge pose pushed the head over the loser's face)
 const xw=posOf(c,w,40-80*ease(ln)),hwH=headAt(c,w,posOf(c,w,-40),bite(1),hit+5),hw=headAt(c,w,xw,pw,t+5);
 const lb=boxOf(c,l,0,0,w),hx=dw>0?lb[2]:lb[0],neck=hx-dw*.45*(lb[2]-lb[0]);   // loser facing the winner's way: neck 30% back from its head
 const xl0=hwH[0]-neck,xl=xl0+dw*1700*fl*fl+(t<hit?dw*40*(1-ln):0),yl=fl>0?1600*fl-900*fl*fl:0,tl=-dw*500*fl;
 const mx=hw[0],my=hw[1]+30,look=lookOf(g),tg=look.rx||look.rz?.93:1;
 const cam=fitBoxes([boxOf(c,l,xl0,0,w),boxOf(c,w,posOf(c,w,-40),0,undefined,.35)],2.6,820,tg);
 const xfl:XFx=t<hit?{expr:'shock',k:1.1,sweat:1,twitch:f%4<1?1:0}:{expr:'cry',k:1,sweat:1,flat:paperFlat(t0,hit,4,12)*.5,twitch:f%3<1?1:0};
 const xfw:XFx=t<hit?hardX(c,w):{expr:'smug',k:1};
 return <AbsoluteFill><World c={c} cam={cam} look={look} sk={shakeAt(t0,f,S,dw)}>
  <B c={c} r={l} x={xl} y={yl} s={1.05} face={w} p={t<hit?pose('charge',undefined,0,{stride:.6,sweat:1}):pose('hit','tired',.5,{sweat:1})} t={t} tilt={tl} xf={xfl} fx={{dmg:.6,expr:'hurt'}}/>
  <B c={c} r={w} x={xw} y={200*Math.min(1,ln*1.3)*(1-fl)} s={.9} p={pw} t={t+5} sq={t>=hit&&t<hit+6?-.12:0} xf={xfw} fx={{dmg:.3,expr:'roar'}}/>
  {!c.mask&&<Debris c={c} x={mx} y={my+80} t={t-hit} n={12}/>}
 </World>
 {!c.mask&&t0>=hit&&<Word t={t0-hit} text="CHOMP!" y={330} color={RED} size={250}/>}
 </AbsoluteFill>;
};
// ram verdict: the winner drives in head-down (tusks / horn / head), the loser is launched spinning up and out of frame, SMASH!
const VerdictRam:React.FC<{c:Case;t:number;dur:number;g:number}>=({c,t:t0,dur,g})=>{
 const w=c.winner,l=other(w),f=useCurrentFrame(),hit=8,S:Stop[]=[[hit,stopFrames(.6),.8]],t=hitWarp(t0,Math.max(dur,40),S),dw=dirOf(w);
 const ln=clamp01(t/hit),fl=clamp01((t-hit-2)/14),fo=clamp01((t-hit)/6);
 const pw=t<hit?pose('charge',undefined,0,{crouch:.3,strike:inBack(ln,2),jaw:0}):pose('charge','roar',fo*.6,{strike:1-fo*.5,head:-25*arc(fo),jaw:.4});
 const xw=posOf(c,w,90-110*ease(ln)+(t>=hit?-30*fo:0)),hw=headAt(c,w,xw,pw,t+5);
 const bl0=boxOf(c,l,0,0),mx=hw[0]+dw*40,my=hw[1];
 const xl0=mx-(dw>0?bl0[0]:bl0[2])-dw*20,xl=xl0+dw*1500*fl*fl,yl=fl>0?1700*fl-1100*fl*fl:0,tl=-dw*560*fl;
 const look=lookOf(g),tg=look.rx||look.rz?.93:1,bw=boxOf(c,w,xw,0,undefined,0),cam=fitBoxes([[mx-340,my-300,mx+340,my+240]],3.4,700,tg);   // a declared ECU line: tight on the ram (not the opening's two-shot)
 const xfl:XFx=t<hit?{expr:'shock',k:1.1,sweat:1,twitch:f%4<1?1:0}:{expr:'cry',k:1,sweat:1,flat:paperFlat(t0,hit,4,12)*.6,twitch:f%3<1?1:0};
 return <AbsoluteFill><World c={c} cam={cam} look={look} sk={shakeAt(t0,f,S,dw)}>
  <B c={c} r={l} x={xl} y={yl} p={pose('hit','tired',.5,{sweat:1})} t={t} tilt={tl} xf={xfl} fx={{dmg:.6,expr:'hurt'}}/>
  <B c={c} r={w} x={xw} p={pw} t={t+5} sq={t>=hit&&t<hit+6?-.12:.06*ln} xf={t<hit?hardX(c,w):{expr:'smug',k:1}} fx={{dmg:.3,expr:'roar'}}/>
  {!c.mask&&<><Ring x={mx} t={t-hit} s={1.2}/><Debris c={c} x={mx} t={t-hit} n={14}/><Dust c={c} x={mx} t={t-hit} n={6} s={1.3} dir={dw}/></>}
 </World>
 {!c.mask&&t0>=hit&&<Word t={t0-hit} text="SMASH!" y={330} color={RED} size={240}/>}
 </AbsoluteFill>;
};
// camera ease (owner 11-18 pace 2: change carried inside the shot): the camera of this frame and the 8 before it, fed through a rate
// limiter (zoom <= 6 %/frame, pan <= 60 px/frame on screen); during a hit-stop the target zoom is pushed in 12 % (contact push-in).
const CAM_ZRATE=.06,CAM_PAN=60,CAM_PUSH=1.12,CAM_PUSH_LONG=1.2,CAM_WIN=8;
// zoom-in is rate limited (no snap-in), zoom-out is immediate (a lagging camera loses the subject); pan follows the subject
const easeCam=(cams:Cam[]):Cam=>{const last=cams[cams.length-1];let z=cams[0].z;for(const n of cams.slice(1))z=Math.min(n.z,z*(1+CAM_ZRATE));
 if(z===last.z)return last;const k=z/last.z,cx=last.cx+540/last.z-540/z;return {...last,z,cx};};   // zoom about the frame centre
// contact push-in as a bell (in over 4 frames, held 6, out over 8): the zoom never snaps back out (camera_rate)
const pushW=(tt:number,hs:number[])=>Math.max(0,...hs.map(h=>{const u=tt-h;return u<-4?0:u<0?(u+4)/4:u<6?1:u<14?1-(u-6)/8:0;}));
const camsOf=(probeAt:(tt:number)=>Cam|undefined,t:number,hs:number[],pz=CAM_PUSH):Cam[]=>{const out:Cam[]=[];
 for(let k=CAM_WIN;k>=0;k--){const tt=Math.max(0,t-k),cm=probeAt(tt);if(cm)out.push({...cm,z:cm.z*(1+(pz-1)*pushW(tt,hs))});}return out;};
const ClashE:React.FC<React.ComponentProps<typeof Clash>>=p=>{if(!pace2(p.c))return <Clash {...p}/>;const S=stopsOf(p.s,p.dur),hs=hitsOn(p.s,p.dur).map(h=>h[0]);
 const probeAt=(tt:number)=>{const o:{cam?:Cam}={};(Clash as unknown as (q:React.ComponentProps<typeof Clash>)=>null)({...p,t:tt,probe:o});return o.cam;};
 const lp=((p.c as {long?:Side[]}).long??[]).length>0,cams=camsOf(probeAt,p.t,(p.s.s==='strike'&&((p.c as {long?:Side[]}).long??[]).includes(p.s.who??'a'))||(lp&&(p.s.s==='impact'||p.s.s==='retreat'))?[]:[...hs,...S.map(q=>q[0])],((p.c as {long?:Side[]}).long??[]).length?CAM_PUSH_LONG:CAM_PUSH);void S;return <Clash {...p} camIn={cams.length?easeCam(cams):undefined}/>;};
const FaceOffE:React.FC<React.ComponentProps<typeof FaceOff3>>=p=>{if(!pace2(p.c)||p.t<0)return <FaceOff3 {...p}/>;const {hit,h2}=faceBeats(p.dur);
 const probeAt=(tt:number)=>{const o:{cam?:Cam}={};(FaceOff3 as unknown as (q:React.ComponentProps<typeof FaceOff3>)=>null)({...p,t:tt,probe:o});return o.cam;};
 const {a2,a3}=faceBeats(p.dur),b0=p.t<a2?0:p.t<a3?a2:a3,cams=camsOf(tt=>probeAt(Math.max(b0,tt)),p.t,((p.c as {long?:Side[]}).long??[]).length?[]:[h2],CAM_PUSH);return <FaceOff3 {...p} camIn={cams.length?easeCam(cams):undefined}/>;};
const Caption:React.FC<{text:string}>=({text})=>{const s=text.replace(/\n/g,' '),fs=Math.min(CAP_FONT,1000/(.58*s.length));return <div data-narration style={{...txt,fontFamily:'Quiet Sans',fontWeight:800,position:'absolute',left:30,top:1330,width:1020,height:170,display:'flex',alignItems:'center',justifyContent:'center',fontSize:fs,lineHeight:1,WebkitTextStroke:`15px ${INK}`,zIndex:30,whiteSpace:'nowrap'}}>{s}</div>;};
export const Film:React.FC<{c:Case;cover?:boolean}>=({c,cover})=>{
 const f=useCurrentFrame();
 if(!c||!c.lines)return null;
 if(cover)return <AbsoluteFill><FaceOff c={c} t={22} title={1} big/><div style={{...txt,position:'absolute',left:0,top:1330,width:1080,fontSize:150,color:GOLD,transform:'rotate(-4deg)',zIndex:30}}>WHO WINS?</div></AbsoluteFill>;
 const L=c.lines,u=L.find(x=>f>=x.from&&f<x.from+x.dur)??L[L.length-1],t=f-u.from;
 let scene:React.ReactNode=null;
 const V=v3(c);
 if(u.mode==='face')scene=V?<FaceOffE c={c} t={t} dur={u.dur} title={1} line={u.id}/>:<FaceOff c={c} t={t} title={1} flash={false}/>;
 else if(u.mode==='loop')scene=V?<FaceOff3 c={c} t={t-u.dur} dur={u.dur} title={clamp01((t-u.dur+16)/8)} line={u.id}/>:<FaceOff c={c} t={t-u.dur} title={clamp01((t-u.dur+16)/8)}/>;
 else if(u.mode==='stat')scene=<StatScene c={c} k={u.k??0} t={t} dur={u.dur}/>;
 else if(u.mode==='prompt')scene=<Prompt c={c} t={t} dur={u.dur} line={u}/>;
 else if(u.mode==='verdict'&&x4(c)&&(u.k??0)===0)scene=<VerdictX c={c} t={t} dur={u.dur} g={4+2*L.filter(x=>x.mode==='clash').length}/>;
 else if(u.mode==='verdict')scene=V?<Verdict3 c={c} t={t} dur={u.dur} k={u.k??0} g={4+2*L.filter(x=>x.mode==='clash').length+2*(u.k??0)}/>:<Verdict c={c} t={t} dur={u.dur} k={u.k??0}/>;
 else if(u.mode==='clash'){let d:Dist={a:IDLE,b:IDLE},hit:React.ReactNode=null;
  const dm:Dist={a:0,b:0};let gi=0;   // v3 damage carried from earlier shots; gi = clash LINE index: shots of one line share a look (no cut between them)
  for(const ln of L){if(ln.mode!=='clash')continue;const sh=ln.shots??[{s:'charge'}],n=sh.length,seg=Math.floor(ln.dur/n);
   for(let i=0;i<n;i++){const Di=i===n-1?ln.dur-i*seg:seg;if(ln===u&&i===Math.min(n-1,Math.floor(t/seg))){hit=<ClashE c={c} s={sh[i]} t={t-i*seg} dur={Di} seed={L.indexOf(u)+i} d0={d} dm0={{...dm}} line={u.id} gi={gi} comp={ln.comp}/>;break;}d=endDist(sh[i],d);for(const [,v,k] of hitsOn(sh[i],Di))dm[v]=Math.min(1,dm[v]+k);}
   if(hit)break;gi++;}
  scene=hit;}
 const sec=f/30,cue=c.subs.find(s=>sec>=s.s&&sec<s.e);
 const tag=u.stat!=null?<StatTag c={c} k={u.stat} t={t-2} top={u.mode==='face'?236:120}/>:null;   // fight format only: legacy lines carry no stat
 if(c.mask)return <AbsoluteFill style={{background:'#000'}}>{scene}</AbsoluteFill>;   // mask pass: animals only (framing + subject gates)
 return <AbsoluteFill style={{background:INK}}>{scene}{tag}{cue&&<Caption text={cue.text}/>}</AbsoluteFill>;
};
