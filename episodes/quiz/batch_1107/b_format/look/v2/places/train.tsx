// train: inside a limited-express car (window strip with passing hills, rows of seats, luggage rack). Added 2026-11-17 for ja004.
import React from 'react';
import {BlurSvg} from '../../BLook';
import {S} from '../../../Kit';
import type {SetDef} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
const box=(x:number,y:number,w:number,h:number)=>`M${x} ${y}h${w}v${h}h${-w}Z`;
const Back:SetDef['Back']=({f})=><SV>
 <path d="M-200 -100H1280V2100H-200Z" fill="#D9D4C4" stroke="none"/>
 {[0,1,2].map(k=><g key={k}><path d={box(-80+k*400,300,340,360)} fill="#9FC8E0" strokeWidth={8}/><path d={`M${-80+k*400} 560Q${40+k*400} 470 ${140+k*400} 540T${260+k*400} 500V660H${-80+k*400}Z`} fill="#6E9A74" stroke="none" opacity={.85} transform={`translate(${-((f*12+k*90)%400)+200} 0)`}/><path d={box(-80+k*400,300,340,360)} fill="none" strokeWidth={8}/></g>)}
 <path d="M-200 150H1280V230H-200Z" fill="#B9B29E" strokeWidth={7}/>{[60,300,540,780,1020].map(x=><path key={x} d={`M${x} 150V230`} strokeWidth={5}/>)}
 <path d="M-200 700H1280V1060H-200Z" fill="#6A7F92" strokeWidth={6}/>{[40,380,720,1060].map(x=><g key={x}><path d={box(x,740,260,300)} fill="#4A6E96" strokeWidth={6}/><path d={box(x+30,720,200,40)} fill="#5A7EA6" strokeWidth={5}/></g>)}
 <path d="M-200 1060H1280V2100H-200Z" fill="#7C7468" stroke="none"/><path d="M-200 1060H1280" strokeWidth={9}/><path d="M-200 1420H1280" stroke="#9A9284" strokeWidth={6}/>
</SV>;
export const place:SetDef={light:'court',Back};
