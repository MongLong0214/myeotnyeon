import React from 'react';
import {AbsoluteFill,useCurrentFrame} from 'remotion';
import {pose,Kind,PoseName} from './Beasts';
import {Animal,GEO} from './Rig';
const PS:PoseName[]=['idle','roar','charge','hit','dodge','win','tired'];
export const ModelSheet:React.FC<{kind:Kind}>=({kind})=>{const f=useCurrentFrame();const sc=380/Math.max(GEO[kind].top,(GEO[kind].reach+GEO[kind].back)*.75);
 return <AbsoluteFill style={{background:'#BFD8E8'}}><svg width={1080} height={1920}>
 {PS.map((p,i)=>{const x=i%2?800:270,y=400+Math.floor(i/2)*470;return <g key={p}><path d={`M${x-260} ${y}H${x+260}`} stroke="#7A8C99" strokeWidth={4}/><Animal kind={kind} x={x} y={y} s={sc} p={pose(p)} t={f+10}/><text x={x} y={y+44} textAnchor="middle" fontSize={36} fontFamily="sans-serif">{p}</text></g>;})}
 <g><path d="M540 1840H1060" stroke="#7A8C99" strokeWidth={4}/><Animal kind={kind} x={800} y={1840} s={sc} flip p={{...pose('roar'),rear:1,swipe:f/60} as never} t={f}/><text x={800} y={1884} textAnchor="middle" fontSize={36} fontFamily="sans-serif">rear+swipe (flip)</text></g>
 </svg></AbsoluteFill>;};
// art box calibration (engine v3 framing): one animal, solid red, facing right, ground point (540,1500), scale .5; frame = pose index.
// render.cjs boxcal measures the extents -> artbox.json (reach/back/top per kind, flat and rearing) used by Film.tsx boxOf.
const CAL=[pose('idle'),pose('roar'),{...pose('charge'),stride:1},pose('hit'),pose('dodge'),pose('win'),pose('tired'),{...pose('roar'),rear:1,swipe:.6},{...pose('roar'),strike:1,jaw:1},{...pose('charge'),stride:1,gait:'gallop'}];
export const BoxCal:React.FC<{kind:Kind}>=({kind})=>{const f=useCurrentFrame(),p=CAL[f%CAL.length];
 return <AbsoluteFill style={{background:'#000'}}><svg width={1080} height={1920}><defs><filter id="cal" x="-50%" y="-50%" width="200%" height="200%"><feFlood floodColor="#FF0000"/><feComposite in2="SourceAlpha" operator="in"/></filter></defs>
  {[0,7,14,21].map(dt=><g key={dt} filter="url(#cal)"><Animal kind={kind} x={540} y={1500} s={.5} p={p as never} t={f*3+dt} art/></g>)}</svg></AbsoluteFill>;};
