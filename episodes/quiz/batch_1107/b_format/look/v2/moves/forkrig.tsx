// shared drawing for the forklift moves (en006, 2026-11-17): the forklift body, mast and forks, and an ATM prop. Plain ink shapes, no text except the Latin label "ATM".
import React from 'react';
import {S} from '../../../Kit';
import {BlurSvg} from '../../BLook';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
export const GROUND=1500;
// the ATM stands with its bottom-centre at (0,0); rot pivots around the bottom-right corner when `tip` is used by the caller
export const Atm:React.FC<{w?:number;h?:number}>=({w=230,h=340})=><g>
 <path d={`M${-w/2} ${-h}h${w}v${h}h${-w}Z`} fill="#3E5F8C" strokeWidth={8}/>
 <path d={`M${-w/2+22} ${-h+26}h${w-44}v${h*.3}h${-(w-44)}Z`} fill="#BFE3F4" strokeWidth={6}/>
 <path d={`M${-w/2+26} ${-h+h*.42}h${w-52}v${h*.22}h${-(w-52)}Z`} fill="#27405F" strokeWidth={5}/>
 {[0,1,2].map(r=>[0,1,2].map(q=><rect key={r*3+q} x={-w/2+36+q*30} y={-h+h*.45+r*18} width={22} height={11} rx={3} fill="#9AB0C8" stroke="none"/>))}
 <path d={`M${-w/2+40} ${-h*.2}h${w-80}v14h${-(w-80)}Z`} fill="#10151C" strokeWidth={5}/>
 <text x={0} y={-h+h*.2} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={34} fill="#FFFFFF" stroke="none">ATM</text>
</g>;
// the forklift faces right: body centre (fx,GROUND); the forks tip reaches fx+430; fy = fork height above the ground (px)
export const Fork:React.FC<{fx:number;fy:number;spin:number}>=({fx,fy,spin})=><g transform={`translate(${fx} ${GROUND})`}>
 <path d="M-230 -30V-170H-110L-70 -210H126V-30Z" fill="#E8B53A" strokeWidth={9}/>
 <path d="M-230 -170H-150V-90H-230Z" fill="#B88A24" strokeWidth={7}/>
 <path d="M-226 -210V-610M126 -210V-610" strokeWidth={10}/><path d="M-240 -610H140" strokeWidth={14}/>
 <path d="M134 -40V-610M176 -40V-610" strokeWidth={9}/>
 <path d={`M176 ${-fy-70}H216V${-fy+30}H176Z`} fill="#6A6E74" strokeWidth={7}/>
 <path d={`M216 ${-fy-8}H436V${-fy+16}H216Z`} fill="#8A8E94" strokeWidth={8}/>
 {[[60,0,70],[-140,6,52]].map(([x,y,r],i)=><g key={i} transform={`translate(${x} ${y-r})`}><circle r={r} fill="#16181C" strokeWidth={8}/><circle r={r*.45} fill="#9AA0A8" strokeWidth={5}/><path d={`M0 0l${r*.4*Math.cos(spin)} ${r*.4*Math.sin(spin)}`} strokeWidth={5}/></g>)}
</g>;
export {SV};
