// Beast Clash FX parts: line boil, impact debris (teeth, whiskers, dust, spit, sweat spray), power aura, speed-line tunnel,
// zoom + one-frame colour invert. All deterministic functions of the frame number. Nothing gory: no blood, no wounds.
import React,{useId} from 'react';
import {INK} from '../Beasts';
import {TEETH} from '../art/core';
import {boilVariant,ballistic,c01,easeOut,hs} from './physics';

const R={strokeLinecap:'round' as const,strokeLinejoin:'round' as const};
const f1=(n:number)=>Math.round(n*10)/10;
export const GOLD='#FFD45A',HOT='#E77364',WHITE='#FFFDF6',DUST='#EADFC7',DUSTSH='#CDBFA3';

// ---- 3. line boil: per-frame outline jitter, 3 variants cycled every 2..4 frames; wobble raises amplitude and frequency ----
// unit = screen pixels per local unit of the coordinate system the filter lives in (pass the scale s of the enclosing transform)
export const LineBoil:React.FC<{t:number;amp?:number;wobble?:number;seed?:number;unit?:number;box?:[number,number,number,number];children:React.ReactNode}>=({t,amp=1.6,wobble=0,seed=0,unit=1,box=[0,0,1080,1920],children})=>{
 const id='lb'+useId().replace(/:/g,''),v=boilVariant(t,seed),SEEDS=[3,17,41],w=Math.max(0,wobble);
 const scale=amp*(1+w*3.2)/unit,freq=(1/(34-w*12))*unit;
 return <g>
  <defs><filter id={id} filterUnits="userSpaceOnUse" x={box[0]} y={box[1]} width={box[2]} height={box[3]} colorInterpolationFilters="sRGB">
   <feTurbulence type="fractalNoise" baseFrequency={`${f1(freq*1000)/1000} ${f1(freq*1000*1.3)/1000}`} numOctaves={2} seed={SEEDS[v]+seed} result="n"/>
   <feDisplacementMap in="SourceGraphic" in2="n" scale={f1(scale)} xChannelSelector="R" yChannelSelector="G"/>
  </filter></defs>
  <g filter={`url(#${id})`}>{children}</g>
 </g>;
};

// ---- 6. power aura hugging the real silhouette (dilate + flicker displacement) ----
export const AuraGroup:React.FC<{t:number;k:number;c1?:string;c2?:string;unit?:number;box?:[number,number,number,number];children:React.ReactNode}>=({t,k,c1=GOLD,c2=HOT,unit=1,box=[-1200,-1200,2400,1500],children})=>{
 const id='au'+useId().replace(/:/g,'');
 if(k<=0)return <g>{children}</g>;
 const r1=(16+10*Math.sin(t*.9))*k/unit*1.0,r2=(40+16*Math.sin(t*.7+1))*k/unit,seed=1+Math.floor(t/2)%7;
 return <g>
  <defs><filter id={id} filterUnits="userSpaceOnUse" x={box[0]} y={box[1]} width={box[2]} height={box[3]} colorInterpolationFilters="sRGB">
   <feMorphology in="SourceAlpha" operator="dilate" radius={Math.max(.1,f1(r2))} result="d2"/>
   <feTurbulence type="fractalNoise" baseFrequency={`${f1(.012*unit*1000)/1000} ${f1(.03*unit*1000)/1000}`} numOctaves={2} seed={seed} result="n"/>
   <feDisplacementMap in="d2" in2="n" scale={f1(70*k/unit)} xChannelSelector="R" yChannelSelector="G" result="dd2"/>
   <feFlood floodColor={c2} result="f2"/><feComposite in="f2" in2="dd2" operator="in" result="g2"/>
   <feMorphology in="SourceAlpha" operator="dilate" radius={Math.max(.1,f1(r1))} result="d1"/>
   <feDisplacementMap in="d1" in2="n" scale={f1(40*k/unit)} xChannelSelector="R" yChannelSelector="G" result="dd1"/>
   <feFlood floodColor={c1} result="f1"/><feComposite in="f1" in2="dd1" operator="in" result="g1"/>
   <feMerge><feMergeNode in="g2"/><feMergeNode in="g1"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter></defs>
  <g filter={`url(#${id})`}>{children}</g>
 </g>;
};
// spiky starburst behind the beast, redrawn "on twos" (changes every 2 frames) so it flickers like hand animation
export const AuraRays:React.FC<{cx:number;cy:number;t:number;k:number;r0?:number;r1?:number;c1?:string;c2?:string}>=({cx,cy,t,k,r0=150,r1=760,c1=GOLD,c2=HOT})=>{
 if(k<=0)return null;const tt=Math.floor(t/2),N=26,sp=(layer:number,rr:number,col:string)=>{const pts:string[]=[];
  for(let i=0;i<N*2;i++){const a=(i/(N*2))*Math.PI*2+tt*.07*(layer?-1:1),tip=i%2===0,len=tip?rr*(.55+.45*hs(i+layer*50,tt%6))*k:r0*(1+.12*hs(i,tt));pts.push(`${i?'L':'M'}${f1(cx+Math.cos(a)*len)} ${f1(cy+Math.sin(a)*len)}`);}
  return <path d={pts.join('')+'Z'} fill={col} stroke={INK} strokeWidth={6} {...R}/>;};
 return <g opacity={c01(k*2)}>{sp(0,r1,c2)}{sp(1,r1*.72,c1)}</g>;};

// ---- 6. exaggerated speed-line tunnel (radial streaks converging on a point; no rings, no swirl) ----
export const SpeedTunnel:React.FC<{cx:number;cy:number;t:number;k:number;r0?:number;r1?:number;n?:number;speed?:number;dark?:number}>=({cx,cy,t,k,r0=210,r1=1300,n=84,speed=.09,dark=.5})=>{
 if(k<=0)return null;const id='st'+useId().replace(/:/g,'');
 return <g opacity={c01(k*2)}>
  <defs><radialGradient id={id} cx={cx} cy={cy} r={r1} gradientUnits="userSpaceOnUse"><stop offset={r0/r1*.8} stopColor="#000" stopOpacity={0}/><stop offset="1" stopColor="#000" stopOpacity={dark}/></radialGradient></defs>
  <rect x={cx-2400} y={cy-2400} width={4800} height={4800} fill={`url(#${id})`}/>
  {Array.from({length:n}).map((_,i)=>{const a=(i/n)*Math.PI*2+(hs(i,7)-.5)*.05,ph=(((hs(i,2)+t*speed*(.55+.9*hs(i,3)))%1)+1)%1,rr=r0+(r1-r0)*Math.pow(ph,1.7),ln=(60+300*hs(i,4))*(.3+ph),w=(3+16*hs(i,5))*(.3+ph*.9)*k,
   c=Math.cos(a),s=Math.sin(a),p0:[number,number]=[cx+c*rr,cy+s*rr],p1:[number,number]=[cx+c*(rr+ln),cy+s*(rr+ln)];
   return <path key={i} d={`M${f1(p0[0]-s*w*.15)} ${f1(p0[1]+c*w*.15)}L${f1(p1[0]-s*w)} ${f1(p1[1]+c*w)}L${f1(p1[0]+s*w)} ${f1(p1[1]-c*w)}L${f1(p0[0]+s*w*.15)} ${f1(p0[1]-c*w*.15)}Z`} fill={i%3===0?GOLD:WHITE} stroke={INK} strokeWidth={2.5} opacity={.55+.45*ph} {...R}/>;})}
 </g>;};

// ---- 6. dramatic zoom + one-frame colour invert ----
export const ZoomInvert:React.FC<{cx:number;cy:number;z:number;invert:boolean;children:React.ReactNode}>=({cx,cy,z,invert,children})=>{
 const id='iv'+useId().replace(/:/g,'');
 return <g>
  <defs><filter id={id} filterUnits="userSpaceOnUse" x={-4000} y={-4000} width={9000} height={9000} colorInterpolationFilters="sRGB"><feColorMatrix type="matrix" values="-1 0 0 0 1  0 -1 0 0 1  0 0 -1 0 1  0 0 0 1 0"/></filter></defs>
  <g filter={invert?`url(#${id})`:undefined}><g transform={`translate(${cx} ${cy}) scale(${f1(z*1000)/1000}) translate(${-cx} ${-cy})`}>{children}</g></g>
 </g>;};

// ---- 2/5. impact debris ----
type Ev={x:number;y:number;t:number;t0:number;dir?:1|-1;seed?:number;n?:number;s?:number;life?:number};
const fade=(tau:number,life:number)=>tau>life-6?c01((life-tau)/6):1;
// teeth knocked loose (white teeth, comedic, no blood): flung forward + up, spinning, falling
export const Teeth:React.FC<Ev>=({x,y,t,t0,dir=1,seed=1,n=3,s=1,life=44})=>{const tau=t-t0;if(tau<0||tau>life)return null;
 return <g opacity={fade(tau,life)}>{Array.from({length:n}).map((_,i)=>{const v:[number,number]=[dir*(9+9*hs(i,seed)),-(16+12*hs(i,seed+1))],p=ballistic([x,y],v,2.1,tau),rt=(hs(i,seed+2)>.5?1:-1)*tau*(18+14*hs(i,seed+3));
  return <path key={i} d="M-9 -16Q-14 6 -5 18Q0 22 5 18Q14 6 9 -16Z" fill={TEETH} stroke={INK} strokeWidth={4} {...R} transform={`translate(${f1(p[0])} ${f1(p[1])}) rotate(${f1(rt)}) scale(${s*(1.1+.5*hs(i,seed+4))})`}/>;})}</g>;};
// whiskers knocked off: thin arcs that spin as they fly
export const Whiskers:React.FC<Ev>=({x,y,t,t0,dir=1,seed=2,n=5,s=1,life=40})=>{const tau=t-t0;if(tau<0||tau>life)return null;
 return <g opacity={fade(tau,life)}>{Array.from({length:n}).map((_,i)=>{const v:[number,number]=[dir*(7+13*hs(i,seed)),-(9+16*hs(i,seed+1))],p=ballistic([x,y],v,1.2,tau),rt=(hs(i,seed+2)-.5)*tau*30,L=70*s*(.8+.4*hs(i,seed+3)),d=`M0 0Q${f1(L*.5)} ${f1(-L*.22)} ${f1(L)} ${f1(L*.1)}`;
  return <g key={i} transform={`translate(${f1(p[0])} ${f1(p[1])}) rotate(${f1(rt)})`}><path d={d} stroke={INK} strokeWidth={7*s} fill="none" {...R}/><path d={d} stroke={WHITE} strokeWidth={3.4*s} fill="none" {...R}/></g>;})}</g>;};
// dust clouds: scalloped puffs that roll out along the ground and rise, ink outlined
export const Dust:React.FC<Ev&{spread?:number}>=({x,y,t,t0,seed=3,n=7,s=1,life=22,spread=1})=>{const tau=t-t0;if(tau<0||tau>life)return null;const u=tau/life;
 return <g>{Array.from({length:n}).map((_,i)=>{const side=i%2?1:-1,d=(.5+.9*hs(i,seed))*side*spread,px=x+d*easeOut(u)*210*s,py=y-easeOut(u)*(30+50*hs(i,seed+1))*s,r=(26+30*hs(i,seed+2))*s*(.5+easeOut(u)*.9),op=u>.6?c01((1-u)/.4):1;
  return <g key={i} opacity={op} transform={`translate(${f1(px)} ${f1(py)})`}><circle r={r} fill={DUST} stroke={INK} strokeWidth={5}/><circle cx={-r*.25} cy={-r*.2} r={r*.55} fill={DUST}/><path d={`M${f1(-r*.7)} ${f1(r*.35)}Q0 ${f1(r*.95)} ${f1(r*.7)} ${f1(r*.35)}`} stroke={DUSTSH} strokeWidth={r*.18} fill="none" {...R}/></g>;})}</g>;};
// spit flecks on a roar: small bright flecks with a short motion streak, forward and slightly down
export const Spit:React.FC<Ev>=({x,y,t,t0,dir=1,seed=4,n=10,s=1,life=14})=>{const tau=t-t0;if(tau<0||tau>life)return null;
 return <g>{Array.from({length:n}).map((_,i)=>{const delay=Math.floor(hs(i,seed)*4),k=tau-delay;if(k<0)return null;const v:[number,number]=[dir*(14+16*hs(i,seed+1)),-4+10*(hs(i,seed+2)-.3)],p=ballistic([x,y],v,.9,k),r=(3+4*hs(i,seed+3))*s;
  return <g key={i} opacity={fade(k,life)}><path d={`M${f1(p[0])} ${f1(p[1])}l${f1(-v[0]*.9)} ${f1(-v[1]*.9)}`} stroke="#E4F4FA" strokeWidth={r*.9} {...R}/><circle cx={p[0]} cy={p[1]} r={r} fill="#E4F4FA" stroke={INK} strokeWidth={2.4}/></g>;})}</g>;};
// sweat spray off the head: teardrops flung in a fan
export const SweatSpray:React.FC<Ev>=({x,y,t,t0,seed=5,n=8,s=1,life=26})=>{const tau=t-t0;if(tau<0||tau>life)return null;
 return <g opacity={fade(tau,life)}>{Array.from({length:n}).map((_,i)=>{const a=-Math.PI*(.12+.76*(i+hs(i,seed)*.5)/n),sp=9+9*hs(i,seed+1),p=ballistic([x,y],[Math.cos(a)*sp,Math.sin(a)*sp],1.3,tau);
  return <path key={i} d="M0 -18Q11 5 0 14Q-11 5 0 -18Z" fill="#9FD8F0" stroke={INK} strokeWidth={3.5} {...R} transform={`translate(${f1(p[0])} ${f1(p[1])}) rotate(${f1(a*57.3+90)}) scale(${s*(.8+.5*hs(i,seed+2))})`}/>;})}</g>;};
