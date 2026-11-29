// Raster pilot comparison harness (not used by the film).
// CMP  = single sheet: raw variants (a)(b)(c) vs SVG v3, then SVG v3 vs rigged raster in idle / attack / hurt and a 2 s walk strip
// CLIP = 3 s clip (walk -> attack -> hurt) for one renderer: inputProps.who = 'svg' | 'raster' | 'rigid' (no mesh blending)
import React from 'react';
import {AbsoluteFill,Composition,Img,registerRoot,staticFile,useCurrentFrame} from 'remotion';
import {pose} from '../Beasts';
import {Lion,Tiger} from '../art/cats';
import type {PA} from '../art/core';
import {RasterLions,Inst,REST} from './Raster';

const DIR='rp';
const P:Record<string,PA>={idle:pose('idle') as PA,attack:{...pose('roar'),lean:6,strike:.6,swipe:.6,rear:.25} as PA,hurt:pose('hit') as PA};
const walk=(_t:number):PA=>({...pose('idle'),stride:1,gait:'walk'} as PA);
const SC=.78/3;   // in-film wide-shot scale used by art/proof BA sheets ("phone size")
const lab=(x:number,y:number,s:string,z=26)=><text x={x} y={y} textAnchor="middle" fontSize={z} fontFamily="sans-serif" fill="#33414D">{s}</text>;
type Sp='lion'|'tiger';
const Svg:React.FC<{x:number;y:number;s:number;p:PA;t:number;sp?:Sp}>=({x,y,s,p,t,sp})=><g transform={`translate(${x} ${y}) scale(${s})`}>{sp==='tiger'?<Tiger p={p} t={t}/>:<Lion p={p} t={t}/>}</g>;

const CW=1080,CH=1800;
const Cmp:React.FC<{variants:string[]}>=({variants})=>{
 const ys=[700,960,1220],inst:Inst[]=[],svg:React.ReactNode[]=[];
 ['idle','attack','hurt'].forEach((n,i)=>{svg.push(<Svg key={n} x={290} y={ys[i]} s={SC} p={P[n]} t={10}/>);inst.push({x:800,y:ys[i],s:SC,p:P[n],t:10,swap:n==='attack'});});
 const wy=[1480,1720],fr=[0,10,20,30,40,50];
 fr.forEach((f,i)=>{svg.push(<Svg key={'w'+f} x={100+i*176} y={wy[0]} s={SC*.72} p={walk(f)} t={f}/>);inst.push({x:100+i*176,y:wy[1],s:SC*.72,p:walk(f),t:f});});
 const cw=CW/(variants.length+1);
 return <AbsoluteFill style={{background:'#BFD8E8'}}>
  <svg width={CW} height={CH} style={{position:'absolute'}}>
   {lab(CW/2,40,'1) raw generated sheets at phone size (no rig)',30)}
   {lab(cw/2,90,'SVG v3')}{variants.map((v,i)=>lab(cw*(i+1.5),90,v))}
   <Svg x={cw/2} y={330} s={SC*.9} p={P.idle} t={10}/>
   {lab(CW/2,450,'2) rigged, phone size: SVG v3 (left) vs raster (a) (right)',30)}
   <rect x={540} y={470} width={540} height={800} fill="#C9DEEA"/>
   {ys.map((y,i)=><g key={i}><path d={`M20 ${y}H1060`} stroke="#7A8C99" strokeWidth={3}/>{lab(540,y+34,['idle','attack','hurt'][i])}</g>)}
   {lab(CW/2,1330,'3) walk, frames 0/10/20/30/40/50 (2 s cycle at 30 fps): SVG v3 top, raster bottom',26)}
   {wy.map(y=><path key={y} d={`M20 ${y}H1060`} stroke="#7A8C99" strokeWidth={3}/>)}
   {svg}
  </svg>
  {variants.map((v,i)=><Img key={v} src={staticFile(`${DIR}/sheet_${v}.png`)} style={{position:'absolute',left:cw*(i+1)+(cw-210)/2,top:200,width:210}}/>)}
  <RasterLions dir={DIR} w={CW} h={CH} inst={inst}/>
 </AbsoluteFill>;
};

// 3 s: 0-59 walk across, 60-74 attack wind-up, 75-89 hurt recoil
const clipPose=(f:number):{p:PA;x:number}=>{
 if(f<60)return {p:walk(f),x:250+f*4.2};
 const u=Math.min(1,(f-60)/8);
 if(f<75)return {p:{...pose('idle','roar',u),lean:6*u,strike:.6*u,swipe:.6*u,rear:.25*u} as PA,x:502};
 const v=Math.min(1,(f-75)/5);return {p:pose('roar','hit',v) as PA,x:502-v*30};
};
const Clip:React.FC<{who:'svg'|'raster'|'rigid'}>=({who})=>{
 const f=useCurrentFrame(),{p,x}=clipPose(f),s=.78/2,y=820;
 return <AbsoluteFill style={{background:'#BFD8E8'}}>
  <svg width={1080} height={1080} style={{position:'absolute'}}><path d={`M0 ${y}H1080`} stroke="#7A8C99" strokeWidth={4}/>{who==='svg'&&<Svg x={x} y={y} s={s} p={p} t={f}/>}
   {lab(540,60,who==='svg'?'SVG v3':who==='raster'?'raster pilot (mesh skinning)':'raster pilot (rigid parts, no blending)',34)}{lab(540,1040,`frame ${f}`)}</svg>
  {who!=='svg'&&<RasterLions dir={DIR} w={1080} h={1080} inst={[{x,y,s,p,t:f,mode:who==='rigid'?'rigid':'lbs',swap:f>=60&&f<75}]}/>}
 </AbsoluteFill>;
};
// close-up joint inspection: one renderer at 2x film scale, used for the frame-by-frame joint audit
const Joint:React.FC<{mode:'lbs'|'rigid';rest?:boolean;debug?:boolean}>=({mode,rest,debug})=>{const f=useCurrentFrame(),{p}=clipPose(f);
 return <AbsoluteFill style={{background:'#BFD8E8'}}><RasterLions dir={DIR} w={1080} h={1080} inst={[{x:470,y:900,s:.95,p:rest?REST:p,t:rest?0:f,mode,swap:!rest&&f>=60&&f<75,debug}]}/></AbsoluteFill>;};



// ---- pose library (experiment 2): one generated sheet per key pose; skinning only for motion inside a beat ----
const LIB=['idle','stalk','lunge','roar','hurt'] as const;
type Lib=typeof LIB[number];
const libDir=(k:Lib,sp:Sp='lion')=>sp==='tiger'?`rp_tiger_${k}`:k==='idle'?'rp':`rp_${k}`;
const SVGP:Record<Lib,PA>={idle:P.idle,stalk:{...pose('charge'),stride:0,crouch:.7,head:12} as PA,lunge:P.attack,roar:pose('roar') as PA,hurt:P.hurt};
const hold=(k:Lib,t:number):PA=>({...REST,head:k==='roar'?-4*Math.sin(t*.2):3*Math.sin(t*.07)} as PA);   // breathing (rig br), small head turn, tail
const Cmp2:React.FC<{sp:Sp}>=({sp})=>{const y0=330,dy=330;
 return <AbsoluteFill style={{background:'#BFD8E8'}}>
  <svg width={1080} height={1900} style={{position:'absolute'}}>
   <rect x={540} y={60} width={540} height={1840} fill="#C9DEEA"/>
   {lab(270,40,'SVG v3',30)}{lab(810,40,`raster pose library: ${sp}`,30)}
   {LIB.map((k,i)=><g key={k}><path d={`M20 ${y0+i*dy}H1060`} stroke="#7A8C99" strokeWidth={3}/>{lab(540,y0+i*dy+32,k)}<Svg sp={sp} x={290} y={y0+i*dy} s={SC} p={SVGP[k]} t={10}/></g>)}
  </svg>
  {LIB.map((k,i)=><RasterLions key={k} dir={libDir(k,sp)} w={1080} h={1900} inst={[{x:800,y:y0+i*dy,s:SC,p:hold(k,10),t:10}]}/>)}
 </AbsoluteFill>;};
// 3 s lunge-and-hit beat: stalk -> anticipation -> LUNGE (smear) -> roar on impact (shake) -> hit back, recoil (smear)
const BEATS:{k:Lib;f:number}[]=[{k:'stalk',f:0},{k:'lunge',f:28},{k:'roar',f:50},{k:'hurt',f:70}];
const beatAt=(f:number)=>{let i=0;for(let j=0;j<BEATS.length;j++)if(f>=BEATS[j].f)i=j;return i;};
const xAt=(f:number)=>f<22?260+f*1.2:f<28?286-(f-22)*4:f<40?262+(f-28)*22:f<70?526:526-Math.min(1,(f-70)/4)*70;
const Beat:React.FC<{sp:Sp}>=({sp})=>{const f=useCurrentFrame(),i=beatAt(f),B=BEATS[i],s=.78/2,y=820,x=xAt(f),vx=x-xAt(f-1);
 const shake=f>=50&&f<55?(f%2?1:-1)*(55-f)*3:0,u=f-B.f;   // impact shake, frames since the cut
 const cur:Inst={x:x+shake,y:y+(B.k==='stalk'&&f>=22?8:0),s,p:{...hold(B.k,f),crouch:B.k==='stalk'&&f>=22?.25:0} as PA,t:f,
  smear:u<3&&i>0?[vx*3*(1-u/3),0,6]:undefined};
 const prev=i>0&&u<2?{...cur,p:hold(BEATS[i-1].k,f),alpha:.5*(1-u/2),smear:[vx*3,0,6] as [number,number,number]}:null;
 return <AbsoluteFill style={{background:'#BFD8E8'}}>
  <svg width={1080} height={1080} style={{position:'absolute'}}><path d={`M0 ${y}H1080`} stroke="#7A8C99" strokeWidth={4}/>{lab(540,60,`raster ${sp}: lunge-and-hit beat`,34)}{lab(540,1040,`frame ${f}  ${B.k}`)}</svg>
  {prev&&<RasterLions dir={libDir(BEATS[i-1].k,sp)} w={1080} h={1080} inst={[prev]}/>}
  {LIB.filter(k=>k!=='idle').map(k=><RasterLions key={k} dir={libDir(k,sp)} w={1080} h={1080} inst={k===B.k?[cur]:[]}/>)}
 </AbsoluteFill>;};
const BeatSvg:React.FC<{sp:Sp}>=({sp})=>{const f=useCurrentFrame(),k=BEATS[beatAt(f)].k,x=xAt(f);
 return <AbsoluteFill style={{background:'#BFD8E8'}}><svg width={1080} height={1080}><path d="M0 820H1080" stroke="#7A8C99" strokeWidth={4}/>{lab(540,60,'SVG v3: same beat',34)}<Svg sp={sp} x={x} y={820} s={.78/2} p={SVGP[k]} t={f}/></svg></AbsoluteFill>;};
registerRoot(()=><>
 <Composition id="CMP" component={Cmp} width={CW} height={CH} fps={30} durationInFrames={1} defaultProps={{variants:['a','b','c']}}/>
 <Composition id="CLIP" component={Clip} width={1080} height={1080} fps={30} durationInFrames={90} defaultProps={{who:'raster' as 'svg'|'raster'|'rigid'}}/>
 <Composition id="JOINT" component={Joint} width={1080} height={1080} fps={30} durationInFrames={90} defaultProps={{mode:'lbs' as 'lbs'|'rigid',rest:false,debug:false}}/>

 <Composition id="CMP2" component={Cmp2} width={1080} height={1900} fps={30} durationInFrames={1} defaultProps={{sp:'lion' as Sp}}/>
 <Composition id="BEAT" component={Beat} width={1080} height={1080} fps={30} durationInFrames={90} defaultProps={{sp:'lion' as Sp}}/>
 <Composition id="BEATSVG" component={BeatSvg} width={1080} height={1080} fps={30} durationInFrames={90} defaultProps={{sp:'lion' as Sp}}/>
</>);
