// traindoor: the vestibule at the end of a limited-express car: a grey door with a small window and a pictogram sign (no text), luggage space. Added 2026-11-17 for ja004.
import React from 'react';
import {BlurSvg} from '../../BLook';
import {S} from '../../../Kit';
import type {SetDef} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
const box=(x:number,y:number,w:number,h:number)=>`M${x} ${y}h${w}v${h}h${-w}Z`;
const Back:SetDef['Back']=()=><SV>
 <path d="M-200 -100H1280V2100H-200Z" fill="#C7C2B2" stroke="none"/>
 <path d={box(-200,180,1480,90)} fill="#A9A390" strokeWidth={7}/>
 <path d={box(330,330,420,1180)} fill="#8E98A2" strokeWidth={10}/><path d={box(380,400,320,330)} fill="#9FC8E0" strokeWidth={8}/><path d="M540 330V1510" stroke="#6E7882" strokeWidth={8}/>
 <path d={box(760,520,120,150)} fill="#3E6E9A" strokeWidth={7}/><circle cx={820} cy={570} r={14} fill="#FFFFFF" stroke="none"/><path d="M820 586v38M805 640l15-16 15 16" stroke="#FFFFFF" strokeWidth={7} fill="none"/>
 <path d={box(-200,1010,420,500)} fill="#6A7F92" strokeWidth={7}/><path d={box(-200,1010,420,40)} fill="#5A6E80" strokeWidth={6}/>
 <path d="M-200 1510H1280V2100H-200Z" fill="#7C7468" stroke="none"/><path d="M-200 1510H1280" strokeWidth={9}/>
</SV>;
export const place:SetDef={light:'court',Back};
