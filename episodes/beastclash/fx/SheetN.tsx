// Expression sheet: art v3 stock expressions (before) vs the extreme set (after), full size and phone size.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {pose,Kind} from '../Beasts';
import {Animal,GEO,PX} from '../Rig';
import type {Expr} from '../art/core';
import {XEXPRS,XExpr} from '../art/extreme';
import {ExtremeAnimal,headCenter} from './ExtremeAnimal';

const POSE:Record<string,PX>={neutral:pose('idle'),roar:{...pose('roar'),lean:6,strike:.6,swipe:.6,rear:.25} as PX,hurt:pose('hit'),smug:pose('win'),
 shock:pose('hit','idle',.5,{head:-6}),rage:pose('charge'),deadpan:pose('idle',undefined,0,{smile:0,brow:0}),dazed:pose('hit'),cry:pose('tired'),mad:pose('charge','roar',.5),smash:pose('charge')};
const SPAN:Record<string,number>={lion:470,tiger:400,grizzly:440,gorilla:350,hippo:520,croc:460,elephant:600,rhino:520,orca:560,shark:560,polar:440,jaguar:420,anaconda:520};
const lab=(x:number,y:number,s:string,z=26,col='#33414D')=><text x={x} y={y} textAnchor="middle" fontSize={z} fontFamily="sans-serif" fill={col}>{s}</text>;
const T=10;
const Win:React.FC<{kind:Kind;x:number;y:number;w:number;h:number;p:PX;before?:Expr;x2?:XExpr;k?:number;fx?:Record<string,unknown>;name:string}>=({kind,x,y,w,h,p,before,x2,k=1,fx,name})=>{
 const hc=headCenter(kind,p,T),z=w/(SPAN[kind]??440),id=('w'+kind+name+x+y).replace(/[^a-zA-Z0-9]/g,'_'),pp=before?{...p,expr:before} as PX:p;
 return <g><clipPath id={id}><rect x={x} y={y} width={w} height={h} rx={16}/></clipPath><rect x={x} y={y} width={w} height={h} rx={16} fill="#E1EEF5"/>
  <g clipPath={`url(#${id})`}><ExtremeAnimal kind={kind} x={x+w*.44-z*hc[0]} y={y+h*.5-z*hc[1]} s={z} p={pp} t={T} art fx={x2?{expr:x2,k,drool:x2==='mad'||x2==='dazed'?1:0,sweat:x2==='shock'||x2==='deadpan'?1:0,steam:x2==='rage'?1:0,spray:x2==='cry'?.2:0,facePress:x2==='smash'?1:0,...fx}:undefined}/></g>
  {lab(x+w/2,y+h+24,name,22)}</g>;};
const fit=(kind:string,w:number,h:number)=>{const G=GEO[kind as Kind];return Math.min(w/(G.reach+G.back),h/G.top);};
const cx=(kind:string,x:number,s:number)=>{const G=GEO[kind as Kind];return x+(G.back-G.reach)/2*s;};
export const XSheet:React.FC<{kind:Kind}>=({kind})=>{
 const G=GEO[kind],ph=G.sc/3,xs=XEXPRS,BEF:Expr[]=['neutral','roar','hurt','smug'];
 return <AbsoluteFill style={{background:'#BFD8E8'}}><svg width={1080} height={2700}>
  {lab(540,44,`${kind.toUpperCase()} — expression sheet`,34)}
  {lab(270,86,'BEFORE (art v3: roar)',26)}{lab(810,86,'AFTER (extreme: shock)',26)}
  <Win kind={kind} x={20} y={100} w={500} h={560} p={POSE.roar} before="roar" name="art v3 roar, full size"/>
  <Win kind={kind} x={560} y={100} w={500} h={560} p={POSE.shock} x2="shock" name="shock, full size"/>
  {lab(540,716,'BEFORE: art v3 neutral / roar / hurt / smug',26)}
  {BEF.map((e,i)=><Win key={e} kind={kind} x={14+i*265} y={730} w={250} h={290} p={POSE[e]} before={e} name={e}/>)}
  {lab(540,1076,'AFTER: extreme set (8)',26)}
  {xs.map((e,i)=><Win key={e} kind={kind} x={14+(i%4)*265} y={1090+Math.floor(i/4)*340} w={250} h={290} p={POSE[e]} x2={e} name={e}/>)}
  {lab(540,1790,'PHONE SIZE (in-film wide-shot scale): before x4, after x8',26)}
  {BEF.map((e,i)=>{const s=ph;return <g key={e}><Animal kind={kind} x={cx(kind,140+i*265,s)} y={1990} s={s} p={{...POSE[e],expr:e} as PX} t={T} art/></g>;})}
  {xs.map((e,i)=>{const s=ph,X=cx(kind,140+(i%4)*265,s),Y=2230+Math.floor(i/4)*250;return <ExtremeAnimal key={e} kind={kind} x={X} y={Y} s={s} p={POSE[e]} t={T} art fx={{expr:e,k:1,drool:e==='mad'||e==='dazed'?1:0,sweat:e==='shock'||e==='deadpan'?1:0,steam:e==='rage'?1:0,facePress:e==='smash'?1:0}}/>;})}
  {xs.map((e,i)=><g key={e}>{lab(140+(i%4)*265,2230+Math.floor(i/4)*250+26,e,20)}</g>)}
  {BEF.map((e,i)=>lab(140+i*265,2016,e,20))}
  {void fit}
 </svg></AbsoluteFill>;};
