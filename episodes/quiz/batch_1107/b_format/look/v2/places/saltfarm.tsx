// saltfarm: a solar salt farm (염전) — flat brine pans to the horizon, white salt heaps, a wooden salt shed with a roof beam on the right.
// Added 2026-11-15 for q055 (REENACT.md "New place"). Geometry like the other sets: floor line y 1100, feet at y ~1560.
import React from 'react';
import {BlurSvg} from '../../BLook';
import {S} from '../../../Kit';
import type {SetDef} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
const Back:SetDef['Back']=({f,night})=><SV>
 <path d="M-200 -100H1280V760H-200Z" fill={night?'#141C32':'#CDE6F2'} stroke="none"/>
 <path d="M-200 700Q200 640 540 700T1280 690V780H-200Z" fill={night?'#1C2640':'#A9C4A8'} stroke="none"/>
 {[0,1,2].map(k=><path key={k} d={`M${((k*420-f*3)%1500+1500)%1500-260} 330q60 -30 120 0q60 -26 100 6`} fill="none" stroke="#FFFFFF" strokeWidth={10} opacity={.55}/>)}
 <path d="M-200 760H1280V1100H-200Z" fill="#8FB4BE" stroke="none"/>
 {[0,1,2,3].map(k=><g key={k}><path d={`M${-200+k*40} ${790+k*80}H${1280-k*40}V${850+k*80}H${-200+k*40}Z`} fill="#BCD9E2" strokeWidth={5} opacity={.9}/><path d={`M${-120+k*40} ${806+k*80}H${1200-k*40}`} stroke="#EAF4F8" strokeWidth={4} opacity={.8}/></g>)}
 {[[130,820,.8],[420,900,1],[700,830,.7]].map(([x,y,k],i)=><path key={i} d={`M${x-120*k} ${y+40}L${x-20*k} ${y-60*k}L${x+40*k} ${y-40*k}L${x+130*k} ${y+40}Z`} fill="#F4F6F6" strokeWidth={5}/>)}
 <g transform="translate(790 300)"><path d="M0 300H460V780H0Z" fill="#8A6A4E" strokeWidth={8}/>{[1,2,3].map(k=><path key={k} d={`M${k*115} 300V780`} stroke="#6A4C34" strokeWidth={5}/>)}<path d="M-40 300L230 120L500 300Z" fill="#5A4636" strokeWidth={8}/><path d="M-20 740H480" stroke="#4A3626" strokeWidth={8}/><path d="M140 480H320V780H140Z" fill="#2A1E16" strokeWidth={6}/></g>
 <path d="M-200 1100H1280V2100H-200Z" fill="#B9AE98" stroke="none"/><path d="M-200 1100H1280" strokeWidth={9}/>
 {[1250,1420,1600,1760].map((y,i)=><path key={y} d={`M-200 ${y}H1280`} stroke="#A09680" strokeWidth={6} strokeDasharray={`${50+i*10} 60`}/>)}
</SV>;
export const place:SetDef={light:'street',Back};
