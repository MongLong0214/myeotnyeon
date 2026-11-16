// Drop-in for <Animal> with opt-in extreme FX. Same props as Animal plus `fx`; with fx undefined it renders exactly <Animal {...props}/>.
// Reads Rig.tsx (Animal, GEO) and art/ without editing them. Species with an overlay: lion, tiger, grizzly, gorilla; any other kind
// still gets squash/flat/boil/aura, just no face overlay.
import React,{useId} from 'react';
import {Animal,GEO,PX} from '../Rig';
import type {Kind} from '../Beasts';
import {ExtremeFace,XExpr,headFrame,FACE} from '../art/extreme';
import type {Pt} from '../art/core';
import {LineBoil,AuraGroup} from './parts';

export type XFx={
 expr?:XExpr;k?:number;                       // face overlay and its amount 0..1 (values above 1 overshoot the pop)
 drool?:number;sweat?:number;sweatSlow?:number;steam?:number;spray?:number;wobble?:number;twitch?:number;look?:number;
 lag?:Pt;                                     // eyes lag behind a whip turn: offset in head-local px (see eyeLag in fx/index helpers)
 facePress?:number;                           // 0..1 face squashed flat against the opponent (use physics.facePress)
 flat?:number;flatAng?:number;                // 0..1 paper flatten (negative = overshoot stretch), axis angle in degrees (0 = along x)
 boil?:boolean;boilAmp?:number;boilSeed?:number;   // line boil; wobble above raises the amplitude
 aura?:{k:number;c1?:string;c2?:string};
};
export type XProps={kind:Kind;x:number;y:number;s:number;flip?:boolean;p:PX;t:number;sq?:number;ghost?:Pt;tilt?:number;vel?:Pt;art?:boolean;fx?:XFx};

const sqAlong=(v:Pt,vmax=60,k=.35)=>{const m=Math.hypot(v[0],v[1]),st=1+k*Math.min(1,m/vmax);return {rot:Math.atan2(v[1],v[0])*180/Math.PI,sx:st,sy:1/st,m};};
const rot2=(v:Pt,a:number):Pt=>[v[0]*Math.cos(a*Math.PI/180)-v[1]*Math.sin(a*Math.PI/180),v[0]*Math.sin(a*Math.PI/180)+v[1]*Math.cos(a*Math.PI/180)];

// head-local point -> screen point (ignores sq/tilt/vel): used to spawn debris at the mouth
export const headPoint=(kind:Kind,p:PX,t:number,o:{x:number;y:number;s:number;flip?:boolean},pt:Pt):Pt=>{const h=headFrame(kind,p,t);if(!h)return [o.x,o.y];
 const r=rot2(pt,h.ha),b:Pt=[h.nb[0]+r[0],h.nb[1]+r[1]],fs=o.flip?-o.s:o.s;return [o.x+fs*b[0],o.y+o.s*b[1]];};
export const mouthPoint=(kind:Kind,p:PX,t:number,o:{x:number;y:number;s:number;flip?:boolean}):Pt=>{const S=FACE[kind];return headPoint(kind,p,t,o,S?S.F:[260,0]);};
// body-local head centre (for close-ups)
export const headCenter=(kind:Kind,p:PX,t:number):Pt=>{const h=headFrame(kind,p,t),S=FACE[kind];if(!h||!S)return [0,-400];const r=rot2(S.hc,h.ha);return [h.nb[0]+r[0],h.nb[1]+r[1]];};
// eye lag for a whip turn: the eyes trail the head's angular velocity. pAt(f) gives the pose at frame f.
export const eyeLag=(kind:Kind,pAt:(f:number)=>PX,t:number,gain=1.6,maxPx=26):Pt=>{const a=headFrame(kind,pAt(t),t),b=headFrame(kind,pAt(t-3),t-3);if(!a||!b)return [0,0];
 const dA=a.ha-b.ha,dx=a.nb[0]-b.nb[0],dy=a.nb[1]-b.nb[1],cl=(v:number)=>Math.max(-maxPx,Math.min(maxPx,v));
 return [cl(-dx*.6*gain+dA*-.2*gain),cl(-dy*.6*gain+dA*1.1*gain)];};

export const ExtremeAnimal:React.FC<XProps>=props=>{
 const {kind,x,y,s,flip=false,p,t,sq=0,ghost,tilt=0,vel,art,fx}=props,id=useId().replace(/:/g,'');
 if(!fx)return <Animal kind={kind} x={x} y={y} s={s} flip={flip} p={p} t={t} sq={sq} ghost={ghost} tilt={tilt} vel={vel} art={art}/>;
 const fs=flip?-s:s,fp=fx.facePress??0,expr:XExpr|undefined=fx.expr??(fp>0?'smash':undefined),k=expr?(fx.expr?fx.k??1:Math.max(fx.k??0,fp)):0,on=!!expr&&k>0;
 const pp:PX=on?{...p,jaw:p.jaw*(1-Math.min(1,k)),grit:0,tongue:0,sweat:0}:p;   // stock mouth/sweat step aside while the overlay draws its own
 const hf=headFrame(kind,pp,t),G=GEO[kind],unit=s;
 const gl=ghost?[(flip?-ghost[0]:ghost[0])/s,ghost[1]/s] as Pt:undefined;
 const animal=<Animal kind={kind} x={0} y={0} s={1} flip={false} p={pp} t={t} ghost={gl} art={art}/>;
 const overlay=on&&hf?<g transform={hf.hg}><ExtremeFace kind={kind} expr={expr!} k={k} t={t} drool={fx.drool} sweat={fx.sweat} sweatSlow={fx.sweatSlow} steam={fx.steam} spray={fx.spray} wobble={fx.wobble} twitch={fx.twitch} lag={fx.lag} look={fx.look} ha={hf.ha}/></g>:null;
 let content:React.ReactNode;
 if(fp>0&&hf){
  // face pressed flat: head region re-rendered squashed toward the back of the head, cross-faded with the normal body through soft radial masks
  const c=rot2([100,-40],hf.ha),cx=hf.nb[0]+c[0],cy=hf.nb[1]+c[1],Rr=340,B=3000;
  const sqT=`translate(${hf.nb[0]} ${hf.nb[1]}) rotate(${hf.ha}) translate(-60 -10) scale(${1-.46*fp} ${1+.24*fp}) translate(60 10) rotate(${-hf.ha}) translate(${-hf.nb[0]} ${-hf.nb[1]})`;
  content=<g>
   <defs>
    <radialGradient id={'gi'+id} gradientUnits="userSpaceOnUse" cx={cx} cy={cy} r={Rr}><stop offset=".8" stopColor="#fff"/><stop offset="1" stopColor="#000"/></radialGradient>
    <radialGradient id={'go'+id} gradientUnits="userSpaceOnUse" cx={cx} cy={cy} r={Rr}><stop offset=".8" stopColor="#000"/><stop offset="1" stopColor="#fff"/></radialGradient>
    <mask id={'mi'+id} maskUnits="userSpaceOnUse" x={-B} y={-B} width={2*B} height={2*B}><rect x={-B} y={-B} width={2*B} height={2*B} fill={`url(#gi${id})`}/></mask>
    <mask id={'mo'+id} maskUnits="userSpaceOnUse" x={-B} y={-B} width={2*B} height={2*B}><rect x={-B} y={-B} width={2*B} height={2*B} fill={`url(#go${id})`}/></mask>
   </defs>
   <g mask={`url(#mo${id})`}>{animal}</g>
   <g mask={`url(#mi${id})`}><g transform={sqT}>{animal}{overlay}</g></g>
  </g>;
 }else content=<g>{animal}{overlay}</g>;
 if(fx.boil)content=<LineBoil t={t} amp={fx.boilAmp??1.7} wobble={fx.wobble??0} seed={fx.boilSeed??0} unit={unit} box={[-1300,-1100,2600,1300]}>{content}</LineBoil>;
 if(fx.aura&&fx.aura.k>0)content=<AuraGroup t={t} k={fx.aura.k} c1={fx.aura.c1} c2={fx.aura.c2} unit={unit} box={[-1300,-1100,2600,1300]}>{content}</AuraGroup>;
 const cyv=y-G.top*s*.45,fl=fx.flat??0,fa=fx.flatAng??0;
 let out=<g transform={`translate(${x} ${y}) scale(${fs*(1-sq*.55)} ${s*(1+sq)}) rotate(${tilt})`}>{content}</g>;
 if(vel){const v=sqAlong(vel);if(v.m>=4)out=<g transform={`translate(${x} ${cyv}) rotate(${v.rot}) scale(${v.sx} ${v.sy}) rotate(${-v.rot}) translate(${-x} ${-cyv})`}>{out}</g>;}
 if(fl!==0)out=<g transform={`translate(${x} ${cyv}) rotate(${fa}) scale(${1-.82*fl} ${1+.12*fl}) rotate(${-fa}) translate(${-x} ${-cyv})`}>{out}</g>;
 return out;
};
