// Skeleton math for every quadruped/bear/swimmer body. Single source: Rig.tsx (v2 bodies) and art/ (v3 bodies) both call these,
// so GEO/headPos stay valid and a gait or pose change lands in both at once. The gait tables are in core.tsx.
import {Pt,PA,rot,rad,mix,mixP,c01,gaitFoot,legOf} from './core';

export type QSK={HP:Pt;SH:Pt;NB:Pt;lf:[number,number,number,number];lh:[number,number,number,number];ankle:number;step:number;lift:number;gait:number;rearA:number;crouchY:number;head0:number;legUp?:number};
export const QSKS:Record<'lion'|'tiger'|'hippo'|'croc',QSK>={
 tiger:{legUp:1,HP:[-215,-286],SH:[175,-290],NB:[226,-392],lf:[112,106,80,56],lh:[118,110,96,62],ankle:28,step:110,lift:64,gait:.85,rearA:30,crouchY:70,head0:6},
 lion:{legUp:1,HP:[-215,-286],SH:[175,-290],NB:[226,-392],lf:[112,106,82,58],lh:[118,110,96,62],ankle:28,step:110,lift:64,gait:.85,rearA:30,crouchY:70,head0:6},
 hippo:{legUp:.3,HP:[-200,-175],SH:[170,-180],NB:[225,-315],lf:[88,84,112,98],lh:[88,84,124,102],ankle:34,step:80,lift:44,gait:.7,rearA:12,crouchY:36,head0:4},
 croc:{HP:[-170,-88],SH:[150,-92],NB:[215,-118],lf:[52,50,58,46],lh:[56,52,66,50],ankle:24,step:70,lift:30,gait:.9,rearA:32,crouchY:16,head0:0},
};
export const quadRig=(q:QSK,p:PA,t:number)=>{
 const br=Math.sin(t*.12),ph=t*q.gait,s=p.stride,bob=-12*s*Math.abs(Math.sin(ph))+3*br*(1-s);
 const A=p.lean*.6-p.rear*q.rearA+s*3*Math.sin(ph*2),hp:Pt=[q.HP[0]+p.rear*24+p.strike*50,q.HP[1]+p.crouch*q.crouchY+bob];
 const T=(v:Pt):Pt=>{const r=rot([v[0]-q.HP[0],v[1]-q.HP[1]],A);return [hp[0]+r[0],hp[1]+r[1]];};
 const nb=T(q.NB),ha=A*.4+p.head*.6+2*br+q.head0+p.strike*-14;
 const sh=T(q.SH),hip=T(q.HP),r=Math.min(1,p.rear*1.4),sw=p.swipe??0,fl=q.lf[0]+q.lf[1]-12;
 const gf=(bx:number,phase:number):Pt=>{if(p.gait){const o=gaitFoot(t,p.gait,legOf(phase),2*q.step*s,q.lift*s);return [bx+o[0],-q.ankle+o[1]];}return [bx+q.step*s*Math.cos(ph+phase),-q.ankle-q.lift*s*Math.max(0,Math.sin(ph+phase))];};
 const up=(o:Pt,deg:number):Pt=>[o[0]+fl*Math.cos(rad(deg)),o[1]+fl*Math.sin(rad(deg))];
 const dxF=q.lf[2]*.5,shF:Pt=[sh[0]+dxF,sh[1]+2],hipF:Pt=[hip[0]+dxF,hip[1]+2],th=mix(40,66,sw);
 const rest=q.SH[0]+12,fN=mixP(gf(rest+(sh[0]-q.SH[0])*.5,0),up(sh,th),r*(q.legUp??1)),fF=mixP(gf(rest+dxF+(sh[0]-q.SH[0])*.5,2),up(shF,th-22),r*(q.legUp??1)),hN=gf(hip[0]-8,3.3),hF=gf(hipF[0],4.6);
 const tg=`translate(${hp[0]} ${hp[1]}) rotate(${A}) translate(${-q.HP[0]} ${-q.HP[1]})`,hg=`translate(${nb[0]} ${nb[1]}) rotate(${ha})`;
 const air=(f:Pt)=>c01((-q.ankle-f[1])/50);
 return {A,hp,T,nb,ha,br,s,sh,hip,shF,hipF,fN,fF,hN,hF,tg,hg,air,r,sw,ph};
};

// polar / grizzly (Rig.tsx polarXf + Polar leg placement)
export const PB_HP:Pt=[-185,-245],PB_SH:Pt=[150,-250],PB_NB:Pt=[205,-350];
export const bearRig=(p:PA,t:number)=>{
 const br=Math.sin(t*.13),ph=t*.85,s=p.stride,bob=-16*s*Math.abs(Math.sin(ph))+3*br*(1-s);
 const A=p.lean-p.rear*50+s*4*Math.sin(ph*2),hp:Pt=[PB_HP[0]+p.rear*40,PB_HP[1]+p.crouch*75+bob+p.rear*18];
 const T=(q:Pt):Pt=>{const r=rot([q[0]-PB_HP[0],q[1]-PB_HP[1]],A);return [hp[0]+r[0],hp[1]+r[1]];};
 const nb=T(PB_NB),ha=A*.5+p.head+2*br;
 const sh=T(PB_SH),hip=T([-185,-245]),r=c01(p.rear*1.5),sw=p.swipe??0;
 const gf=(bx:number,phase:number):Pt=>{if(p.gait){const o=gaitFoot(t,p.gait,legOf(phase),240*s,80*s);return [bx+o[0],-40+o[1]];}return [bx+120*s*Math.cos(ph+phase),-40-80*s*Math.max(0,Math.sin(ph+phase))];};
 const up=(o:Pt,deg:number):Pt=>[o[0]+205*Math.cos(rad(deg)),o[1]+205*Math.sin(rad(deg))];
 const shF:Pt=[sh[0]+55,sh[1]+4],hipF:Pt=[hip[0]+62,hip[1]+2],th=mix(-62,38,sw);
 const fN=mixP(gf(sh[0]+18,0),up(sh,th),r),fF=mixP(gf(shF[0]+22,2),up(shF,th-28),r);
 const hN=gf(hip[0]-14,3.3),hF=gf(hipF[0]+4,4.6);
 const tg=`translate(${hp[0]} ${hp[1]}) rotate(${A}) translate(${-PB_HP[0]} ${-PB_HP[1]})`,hg=`translate(${nb[0]} ${nb[1]}) rotate(${ha})`;
 const air=(f:Pt)=>c01((-40-f[1])/60);
 return {A,hp,T,nb,ha,br,s,sh,hip,shF,hipF,fN,fF,hN,hF,tg,hg,air,r,sw,ph};
};

// orca / shark (Rig.tsx swimXf); body group transform about the [0,-300] pivot
export const swimRig=(p:PA,t:number)=>{const s=p.stride,A=p.lean*.8-p.rear*36+p.strike*12+p.head*.25+3*Math.sin(t*.1),o:Pt=[p.strike*70,-p.rear*90+p.crouch*40+10*Math.sin(t*.08)];
 const T=(q:Pt):Pt=>{const r=rot([q[0],q[1]+300],A);return [o[0]+r[0],o[1]+r[1]-300];};   // body point -> rig frame (head targets)
 return {A,o,T,g:`translate(${o[0]} ${o[1]-300}) rotate(${A}) scale(1 ${1-.1*p.crouch}) translate(0 300)`,beat:(9+20*s)*Math.sin(t*(.22+.5*s)),fl:14*Math.sin(t*.12)};};
