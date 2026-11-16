// art v3 proof harness (not used by the film): AUDIT = current rig in idle / attack / hurt; BA = before|after sheet.
import React from 'react';
import {AbsoluteFill,Composition,registerRoot} from 'remotion';
import {pose,Kind} from '../Beasts';
import {Animal,GEO,PX} from '../Rig';
import {ART} from './index';
import {ART_GEO} from './extra';
import type {PA,Expr} from './core';
const POSE:Record<string,PA>={idle:pose('idle'),attack:{...pose('roar'),lean:6,strike:.6,swipe:.6,rear:.25} as PA,hurt:pose('hit'),charge:pose('charge'),win:pose('win'),tired:pose('tired')};
const geo=(k:string)=>(GEO as Record<string,{reach:number;back:number;top:number;sc:number}>)[k]??ART_GEO[k];
const Old:React.FC<{k:string;x:number;y:number;s:number;p:PA;t:number}>=({k,x,y,s,p,t})=>(GEO as Record<string,unknown>)[k]?<Animal kind={k as Kind} x={x} y={y} s={s} p={p as PX} t={t}/>:<text x={x} y={y-80} textAnchor="middle" fontSize={34} fill="#7A8C99" fontFamily="sans-serif">(no rig)</text>;
const New:React.FC<{k:string;x:number;y:number;s:number;p:PA;t:number;flip?:boolean}>=({k,x,y,s,p,t,flip})=>{const A=ART[k];return A?<g transform={`translate(${x} ${y}) scale(${flip?-s:s} ${s})`}><A p={p} t={t}/></g>:null;};
const fit=(k:string,w:number,h:number)=>{const G=geo(k);return Math.min(w/(G.reach+G.back),h/G.top);};
const cx=(k:string,x:number,s:number)=>{const G=geo(k);return x+(G.back-G.reach)/2*s;};
const lab=(x:number,y:number,s:string,z=30)=><text x={x} y={y} textAnchor="middle" fontSize={z} fontFamily="sans-serif" fill="#33414D">{s}</text>;
const Audit:React.FC<{kind:string}>=({kind})=>{const ps=['idle','attack','hurt'],s=fit(kind,900,520);
 return <AbsoluteFill style={{background:'#BFD8E8'}}><svg width={1080} height={1920}>{ps.map((n,i)=>{const y=600+i*620;return <g key={n}><path d={`M40 ${y}H1040`} stroke="#7A8C99" strokeWidth={4}/><Old k={kind} x={cx(kind,540,s)} y={y} s={s} p={POSE[n]} t={10}/>{lab(540,y+44,`${kind} — ${n}`)}</g>;})}</svg></AbsoluteFill>;};
// head close-up window (expression read): head centre from GEO.head, 250x330 window
const Close:React.FC<{k:string;x:number;y:number;p:PA}>=({k,x,y,p})=>{const G=geo(k) as unknown as {head:[number,number];top:number},z=Math.min(.9,200/(G.top*.55)),id='w'+k+x;
 return <g><clipPath id={id}><rect x={x-125} y={y-165} width={250} height={330} rx={18}/></clipPath><rect x={x-125} y={y-165} width={250} height={330} rx={18} fill="#D8E8F1"/><g clipPath={`url(#${id})`}><g transform={`translate(${x} ${y}) scale(${z}) translate(${-G.head[0]+20} ${-G.head[1]+30})`}><New k={k} x={0} y={0} s={1} p={p} t={10}/></g></g></g>;};
const EXS:Expr[]=['neutral','roar','hurt','smug'];
const BA:React.FC<{kind:string}>=({kind})=>{const G=geo(kind),big=fit(kind,500,560),mid=fit(kind,500,300),ph=G.sc/3;
 const pair=(n:string,y:number,s:number,t=10)=><g><path d={`M20 ${y}H520M560 ${y}H1060`} stroke="#7A8C99" strokeWidth={3}/><Old k={kind} x={cx(kind,270,s)} y={y} s={s} p={POSE[n]} t={t}/><New k={kind} x={cx(kind,810,s)} y={y} s={s} p={POSE[n]} t={t}/></g>;
 return <AbsoluteFill style={{background:'#BFD8E8'}}><svg width={1080} height={2700}>
  <rect x={540} y={0} width={540} height={2700} fill="#C9DEEA"/>
  {lab(270,46,'BEFORE',36)}{lab(810,46,'AFTER (art v3)',36)}
  {pair('idle',690,big)}{lab(540,730,`${kind} — idle, full size`)}
  {pair('attack',1100,mid)}{lab(540,1136,'attack')}
  {pair('hurt',1480,mid)}{lab(540,1516,'hurt')}
  <g>{lab(540,1580,'phone size (in-film wide-shot scale, 1/3)')}{['idle','attack','hurt'].map((n,i)=><g key={n}><Old k={kind} x={cx(kind,90+i*160,ph)} y={1760} s={ph} p={POSE[n]} t={10}/><New k={kind} x={cx(kind,630+i*160,ph)} y={1760} s={ph} p={POSE[n]} t={10}/></g>)}</g>
  {lab(810,1830,'expressions: neutral / roar / hurt / smug, + damage')}
  {EXS.map((e,i)=><Close key={e} k={kind} x={150+i*260} y={2060} p={{...POSE[e==='roar'?'attack':e==='hurt'?'hurt':e==='smug'?'win':'idle'],expr:e} as PA}/>)}
  {[['charge',0],['win',0],['tired',1],['idle',1]].map(([n,d],i)=><New key={i} k={kind} x={cx(kind,150+i*260,fit(kind,240,260))} y={2560} s={fit(kind,240,260)} p={{...POSE[n as string],dmg:d as number} as PA} t={10}/>)}
  {lab(540,2600,'charge / win / tired+damage / idle+damage')}
 </svg></AbsoluteFill>;};
registerRoot(()=><>
 <Composition id="AUDIT" component={Audit} width={1080} height={1920} fps={30} durationInFrames={30} defaultProps={{kind:'lion'}}/>
 <Composition id="BA" component={BA} width={1080} height={2700} fps={30} durationInFrames={30} defaultProps={{kind:'lion'}}/>
</>);
