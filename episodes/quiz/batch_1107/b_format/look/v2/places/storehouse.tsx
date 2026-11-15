// storehouse: the inside of the salt shed (plank walls, stacked salt sacks, roof beam, a bright door gap). Added 2026-11-15 for q055.
import React from 'react';
import {BlurSvg} from '../../BLook';
import {S} from '../../../Kit';
import type {SetDef} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
const Back:SetDef['Back']=({night})=><SV>
 <path d="M-200 -100H1280V1100H-200Z" fill={night?'#241A14':'#6A5440'} stroke="none"/>
 {Array.from({length:10}).map((_,k)=><path key={k} d={`M${-100+k*130} -100V1100`} stroke={night?'#3A2A20':'#5A4632'} strokeWidth={9}/>)}
 <path d="M-100 190H1180V260H-100Z" fill="#4A3524" strokeWidth={9}/>
 <path d="M760 330H1000V1100H760Z" fill={night?'#6E7C96':'#F2E2B0'} strokeWidth={8}/><path d="M880 330V1100" stroke="#B9A878" strokeWidth={4}/>
 {[[100,1010],[310,1010],[200,880],[880,1040]].map(([x,y],i)=><g key={i}><path d={`M${x-110} ${y}Q${x-130} ${y-120} ${x-70} ${y-150}H${x+70}Q${x+130} ${y-120} ${x+110} ${y}Z`} fill="#E9E4D6" strokeWidth={6}/><path d={`M${x-50} ${y-150}Q${x} ${y-185} ${x+50} ${y-150}`} fill="none" strokeWidth={5}/></g>)}
 <path d="M-200 1100H1280V2100H-200Z" fill={night?'#3A3028':'#8A7A62'} stroke="none"/><path d="M-200 1100H1280" strokeWidth={9}/>
</SV>;
export const place:SetDef={light:'homeNight',night:true,Back};
