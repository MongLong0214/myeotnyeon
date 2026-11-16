// Beast Clash FX: deterministic cartoon-physics curves. Pure functions of the frame number; no randomness, no clock.
export const c01=(u:number)=>Math.max(0,Math.min(1,u));
export const hs=(i:number,seed=0)=>{const x=Math.sin(i*127.1+seed*311.7)*43758.5453;return x-Math.floor(x);};
export const easeOut=(u:number)=>1-Math.pow(1-c01(u),3);
export const easeIn=(u:number)=>Math.pow(c01(u),3);
// damped spring, starts at 1 and settles at 0 with overshoot (negative lobe). freq in cycles over u:0..1, damp = decay
export const ring=(u:number,freq=1.25,damp=4)=>u<0?0:Math.exp(-damp*u)*Math.cos(Math.PI*2*freq*u);
// paper flatten: 0 before t0, 1 for `hold` frames, then snaps back with overshoot (negative = stretched past normal)
export const paperFlat=(f:number,t0:number,hold=3,rec=12,freq=1.25,damp=4)=>{const u=f-t0;return u<0?0:u<hold?1:ring((u-hold)/rec,freq,damp)*(u-hold>rec?0:1);};
// face pressed against the opponent for 2..3 frames (0.7, 1, 0.8), instant release (the head then rebounds by paperFlat/ring on the caller side)
export const facePress=(f:number,t0:number,dur=3)=>{const u=f-t0;return u<0||u>=dur?0:[.7,1,.8][Math.min(2,u)];};
// ballistic point: origin + v*tau + gravity
export const ballistic=(o:[number,number],v:[number,number],g:number,tau:number):[number,number]=>[o[0]+v[0]*tau,o[1]+v[1]*tau+.5*g*tau*tau];
// line boil schedule: block lengths of 2..4 frames, hash chosen; returns the variant 0..2 for frame f
export const boilVariant=(f:number,seed=0)=>{let a=0,i=0;while(true){const L=2+Math.floor(hs(i,seed+5)*3);if(f<a+L)return (i+Math.floor(hs(i,seed+9)*2))%3;a+=L;i++;if(i>4000)return 0;}};
// zoom punch: eases in over `dur` frames toward Z, one inverted frame at the slam, hard cut back to 1
export const zoomPunch=(f:number,t0:number,dur=8,Z=1.9)=>{const u=f-t0;if(u<0||u>dur)return {z:1,invert:false};if(u===dur)return {z:Z*1.06,invert:true};return {z:1+(Z-1)*easeIn(u/dur),invert:false};};
