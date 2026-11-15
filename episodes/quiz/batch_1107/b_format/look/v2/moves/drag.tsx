// q056 core act: the faceless officer's arm is inside the driver's window; the car floors it and drags him a few steps, he is flung off and rolls on the road
// while the car leaves the frame to the right (all in ONE shot: car and officer together). Phases of the shot length T: drag 0-.38, fling .38-.5, roll .5-1.
import React from 'react';
import {kf} from '../../../Kit';
import {hand} from '../../BActing';
import {xAt} from '../Actor2';
import {Sedan} from '../Sedan';
import {Actor2,SV,driverIn,officerAt,reach} from '../CarKit';
import {at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const T=c.dur,k1=T*.72,k2=T*.85,t=c.tt;
 const carX=kf(t,[[0,0],[k1,70],[k2,220],[T,1450]]),spin=c.f*(26+10*kf(t,[[0,0],[T,1]])),speed=kf(t,[[0,.6],[k2,1],[T,1]]);
 const dragX=430+carX*.93,slide=kf(t,[[k1,0],[k2,50],[T,190]]);
 const ox=t<k1?dragX:430+70*.93+slide;
 const run=t<k1;
 const o0=officerAt(c,ox,(r,ff)=>{const s=ff-c.t0;
  if(s<k1){reach(r,1);r.torso+=-44;r.head+=10;r.hip[0]+=-16+-8*Math.sin(s*.9);return;}
  const f1=kf(s,[[k1,0],[k2,1]]),roll=kf(s,[[k2,0],[k2+14,1]]);
  r.hands=[[-120*f1-100*roll,-380+80*roll],[260-160*f1,-330+120*roll]];r.handProps=[hand(0,'open'),hand(1,'open')];
  r.torso+=20-60*f1+roll*(34*Math.sin((s-k2)*.35));r.head+=-6*f1;r.hip[1]+=roll*8;r.hip[0]+=-30*f1;},1440-roll(t,k2)*45);
 const o={...o0,s:1.0};
 const o2=run?{...o,walk:{x0:ox,v:0,from:c.t0-10,cycle:10,stance:.6,lift:34,arms:8}}:o;
 const d=driverIn(c,carX,{sway:2});
 const skid=t<=k1?<SV><g>{[0,1,2,3,4].map(k=><circle key={k} cx={ox-90-((c.f*9+k*46)%230)} cy={1432-k*6+4*Math.sin(c.f+k)} r={22+k*9} fill="#C9B898" stroke="none" opacity={.62-.1*k}/>)}<path d={`M${ox-330} 1450H${ox-60}`} stroke="#8A7A5E" strokeWidth={10} opacity={.5}/></g></SV>:null;
 const dust=t>k2?<SV><g opacity={kf(t,[[k2,.8],[T,0]])}>{[0,1,2,3].map(k=><circle key={k} cx={ox-60+k*50-(t-k2)*2} cy={1450-k*8} r={34+k*10} fill="#C9B898" stroke="none" opacity={.6}/>)}</g></SV>:null;
 return {actors:[d],car:true,hits:[],focus:[560,1250],key:Math.round(k2),pair:[430,790],
  front:<><Sedan f={c.f} dx={carX} speed={speed} spin={spin} bob={2*Math.sin(c.f*.8)}/>{skid}{dust}<Actor2 {...o2}/></>};
};
function roll(t:number,k:number){return t>k?1:0;}
