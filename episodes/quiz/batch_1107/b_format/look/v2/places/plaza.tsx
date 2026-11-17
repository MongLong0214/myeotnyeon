// plaza: a plain paved forecourt in front of a bank-style building (no signs, no text), for ATM / forecourt scenes. Added 2026-11-17 for en006.
import React from 'react';
import {BlurSvg} from '../../BLook';
import {S} from '../../../Kit';
import type {SetDef} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
const box=(x:number,y:number,w:number,h:number)=>`M${x} ${y}h${w}v${h}h${-w}Z`;
const Back:SetDef['Back']=({night})=><SV>
 <path d="M-200 -100H1280V2100H-200Z" fill={night?'#1B2230':'#C9CFD6'} stroke="none"/>
 <path d="M-200 300H1280V1500H-200Z" fill={night?'#2A3345':'#B8BFC8'} strokeWidth={8}/>
 {[0,1,2,3].map(i=><path key={i} d={box(-20+i*300,420,240,520)} fill={night?'#3C4C66':'#9FB4C8'} strokeWidth={8}/>)}
 <path d="M-200 960H1280" stroke={night?'#4A5A78':'#8A96A4'} strokeWidth={14}/>
 {[80,380,680,980].map(x=><path key={x} d={box(x-30,960,60,540)} fill={night?'#34425A':'#A3ADB8'} strokeWidth={7}/>)}
 <path d="M-200 1500H1280V2100H-200Z" fill={night?'#3A3F4A':'#7A7F86'} stroke="none"/><path d="M-200 1500H1280" strokeWidth={9}/><path d="M-200 1560H1280" stroke={night?'#4E5666':'#9AA0A8'} strokeWidth={6}/>
</SV>;
export const place:SetDef={light:'street',Back};
