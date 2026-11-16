// Beast Clash FX: deadpan-to-chaos timing presets. Hold perfectly still for 8..12 frames, then an explosive move.
import {c01,easeOut,hs} from './physics';
export type Timing={hold:number;burst:number};
export const TIMING:Record<'snappy'|'standard'|'slow',Timing>={snappy:{hold:8,burst:10},standard:{hold:10,burst:14},slow:{hold:12,burst:18}};
// f = frames since the beat started. phase 'hold': frozen deadpan (only micro twitches); 'burst': chaos; move = 0..1 explosive progress
export const deadpanToChaos=(f:number,T:Timing=TIMING.standard)=>{
 const hold=f<T.hold,u=hold?0:c01((f-T.hold)/T.burst),move=easeOut(u*1.6),after=f>=T.hold+T.burst;
 return {phase:(hold?'hold':after?'after':'burst') as 'hold'|'burst'|'after',hold,u,move,
  shake:hold?0:(1-u)*(hs(f,31)>.5?1:-1),   // +-1 decaying screen shake multiplier
  wobble:hold?0:Math.max(0,1-u*.8),
  freeze:hold};};
// eye twitch pulses: 1 on the listed frames and a 1-frame echo, else 0
export const twitchAt=(f:number,at:number[])=>at.some(a=>f===a)?1:at.some(a=>f===a+1)?.45:0;
// slow sweat drop: u in 0..1 across the hold, starting at `from`
export const slowDrop=(f:number,from:number,len:number)=>f<from?-1:c01((f-from)/len);
