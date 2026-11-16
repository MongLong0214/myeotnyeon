// q028s story reenactment (2026-11-15): '한강 몸통시신 사건', told in time order with the narration rewritten as the story.
// Facts on screen only from the spec (S1 연합뉴스, S2 동아일보). The victim never shows a face: he is a black silhouette.
// The killing and the disposal are never drawn: a door closes in a flickering corridor; a silhouette on a bridge; ripples.
// Each scene keeps one set and one blocking; t = frames into the cut, dur = cut length, T = frames since the scene began.
import React from 'react';
import {AbsoluteFill,useCurrentFrame} from 'remotion';
import {PAPER,RED,INK,kf,clamp01,FitText} from '../../../Kit';
import {hand} from '../../BActing';
import {Stage,Layer,Beam,SpeedLines,type Cam} from '../../BLook';
import {CourtOut,CourtWall,CourtDais} from '../../Sets';
import {Actor2,POSE,type Actor2Opt,xAt} from '../Actor2';
import {Motes} from '../Look2';
import {SV,box,on,lerpCam,live,Cap,DOC,GAVEL,type StoryShot} from './q034';

type Sc=React.FC<{T:number;t:number;dur:number;cut:string;f:number}>;
const u=(t:number,dur:number)=>clamp01(t/Math.max(1,dur));
// the guest: a black silhouette (no face, no likeness) with a cold rim
const Sil:React.FC<{o:Actor2Opt}>=({o})=><AbsoluteFill style={{filter:'brightness(0) drop-shadow(0 0 6px rgba(120,170,255,.55))'}}><Actor2 {...o}/></AbsoluteFill>;

// ================= motel lobby at night =================
const Lobby:React.FC<{f:number;flick?:number;sign?:boolean;rack?:boolean}>=({f,flick=1,sign=true,rack=true})=><SV>
 <path d="M-200 -100H1280V1240H-200Z" fill="#2A2436" stroke="none"/>{Array.from({length:10}).map((_,k)=><path key={k} d={`M${-120+k*150} 0V1240`} stroke="#2F2A3C" strokeWidth={16}/>)}
 {sign&&<g transform="translate(820 450)"><rect x={-170} y={-60} width={340} height={120} rx={14} fill="#1A1424" strokeWidth={7}/><text y={26} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={78} fill={Math.floor(f/9)%7===0?'#7A3A5A':'#FF6FA8'} stroke="none" opacity={flick}>MOTEL</text></g>}
 <path d="M40 360H330V1240H40Z" fill="#101826" strokeWidth={8}/><path d="M60 380H310V1220H60Z" fill="#1C2C44" stroke="none"/>{[0,1,2].map(k=><circle key={k} cx={110+k*80} cy={560+k*60} r={8} fill="#F2D27A" opacity={.6} stroke="none"/>)}
 {rack&&<g transform="translate(860 640)"><rect x={-150} y={-120} width={300} height={240} fill="#4A3A2E" strokeWidth={6}/>{Array.from({length:12}).map((_,k)=><g key={k} transform={`translate(${-110+(k%4)*74} ${-80+Math.floor(k/4)*74})`}><circle r={10} fill="#C9A04A" strokeWidth={4}/><path d="M0 10V40" stroke="#C9A04A" strokeWidth={5}/></g>)}</g>}
 <path d="M-200 1240H1280V2100H-200Z" fill="#1E1A24" stroke="none"/><path d="M-200 1240H1280" strokeWidth={9}/>
</SV>;
const Counter:React.FC<{bell?:boolean}>=({bell=true})=><SV><path d="M460 1300H1120V1370H460Z" fill="#7A5A44" strokeWidth={9}/><path d="M480 1370H1100V1920H480Z" fill="#5A4030" strokeWidth={8}/>{bell&&<g transform="translate(560 1300)"><path d="M-34 0A34 34 0 0 1 34 0Z" fill="#D9C27A" strokeWidth={5}/><circle cy={-38} r={7} fill="#D9C27A" strokeWidth={4}/></g>}</SV>;
const clerkO=(f:number,o:Partial<Actor2Opt>):Actor2Opt=>({look:'hoodie',x:800,y:1640,s:1.05,expr:'serious',seed:3,light:'homeNight',cast:false,eye:[-14,2],springs:{props:null},breath:1.2,...o});
const guestO=(o:Partial<Actor2Opt>):Actor2Opt=>({look:'passenger',x:320,y:1640,s:1.05,expr:'normal',seed:8,light:'homeNight',cast:false,eye:[14,0],springs:{props:null},...o});

const CounterSc:Sc=({T,t,dur,cut,f})=>{ // open: the guest walks in, the clerk looks up
 const t0=f-T;
 if(cut==='slam'){ // cold open (11-15: the first second must hit): the guest slams the counter and points; snap to the clerk's eyes
  const hit=Math.round(dur*.22),snap=Math.round(dur*.55);
  const g=guestO({x:420,expr:'angry',eye:[16,-2],pose:(r,ff)=>{const s=ff-(f-t),up=kf(s,[[0,0],[hit-3,1]]),dn=s>=hit?1:0,pt=kf(s,[[hit+4,0],[hit+10,1]]);
   r.hands=[[-78,-118],dn?[200+60*pt,-300-60*pt]:[120,-300-200*up]];r.handProps=[hand(0,'relaxed'),hand(1,pt>.5?'point':'fist')];r.torso+=dn?6:-4*up;r.hip[0]+=dn?14:0;}});
  const c=clerkO(f,{expr:t>=hit+2?'angry':'serious',eye:[-16,0],take:[{at:f-t+hit+1,from:'serious',amt:.35}],pose:(r)=>{r.hands=[[-60,-300],[60,-300]];}});
  const cm=t<snap?lerpCam(on(610,1120,1.08,540,900),on(620,1110,1.16,540,890),t/snap):lerpCam(on(800,1095,1.75,540,860),on(800,1095,1.9,540,855),(t-snap)/Math.max(1,dur-snap));
  return <Stage cam={live(cm,f,[[f-t+hit,20]],1,2)} light="homeNight">
   <Layer depth={.9}><Lobby f={f} sign={false} rack={t<snap}/></Layer>
   <Layer depth={1}>{t<snap&&<Sil o={g}/>}<Actor2 {...c}/><Counter/></Layer>
   {t>=hit&&t<hit+6&&<SpeedLines t={t-hit} dur={6} center={[560,1300]} inner={200} n={18} color="#FFFFFF" opacity={.7}/>}
  </Stage>;}
 const g=guestO({walk:{x0:-160,v:9,from:t0,to:t0+52,cycle:20,stance:.5,lift:20,arms:14}});
 const c=clerkO(f,{lookAt:ff=>kf(ff-t0,[[10,0],[20,-1]])+.4*Math.sin((ff-t0)*.09),expr:ff=>ff-t0<40?'serious':'concern',pose:(r,ff)=>{const s=ff-t0;r.hands=[[-60+30*Math.sin(s*.12),-300],[60,-300+20*Math.sin(s*.17)]];r.head=3*Math.sin(s*.11);r.torso=2*Math.sin(s*.07);}});
 const cams:Record<string,Cam>={wide:lerpCam(on(560,1150,1.0,540,960),on(600,1120,1.1,540,940),u(t,dur)),ots:lerpCam(on(700,1095,1.3,620,860),on(820,1095,1.62,600,830),u(t,dur)),stare:lerpCam(on(760,1095,1.4,500,860),on(800,1095,1.82,560,850),u(t,dur))};
 return <Stage cam={live(cams[cut]??cams.wide,f,[],.8,2)} light="homeNight">
  <Layer depth={.9}><Lobby f={f} sign={cut==='wide'} rack={cut==='wide'}/></Layer>
  <Layer depth={1}><Actor2 {...c}/><Counter/>{cut!=='stare'&&<Sil o={g}/>}</Layer>
  {cut==='ots'&&<Layer depth={1.3}><SV><g opacity={.95}><circle cx={180} cy={760} r={190} fill="#05060A" stroke="none"/><path d="M-200 1000Q60 820 400 960V2100H-200Z" fill="#05060A" stroke="none"/></g></SV></Layer>}
 </Stage>;
};
const Counter2Sc:Sc=({T,t,dur,cut,f})=>{ // guess+twist: he talks down and jabs a finger, the money tray stays empty, he turns away; the clerk hardens
 const t0=f-T,talk=(ff:number)=>Math.max(0,Math.sin((ff-t0)*.32));
 const leave=cut==='turn'||cut==='glare';
 const g=guestO({x:420,expr:'angry',eye:[16,-2],walk:leave?{x0:420,v:-7,from:f-t+6,cycle:22,stance:.5,lift:18,arms:10}:undefined,
  pose:(r,ff)=>{if(leave)return;const p=talk(ff);POSE.point(r,.25+.35*p,1);r.torso+=-4-3*p;r.head+=4*Math.sin((ff-t0)*.5);r.hip[0]+=10*p;}});
 const anger=cut==='glare'?1:cut==='turn'?.6:cut==='tray'?.4:.15;
 const c=clerkO(f,{expr:anger>.5?'angry':'concern',eye:[-16,2],pose:(r)=>{r.hands=[[-60,-300],[60,-300]];r.handProps=[hand(0,anger>.5?'fist':'relaxed'),hand(1,anger>.5?'fist':'relaxed')];r.head=-4*anger;}});
 if(cut==='lean'){ // overhead insert: the guest's black hand slaps the bell on the counter top
  const hit=Math.round(dur*.45),hx=kf(t,[[0,-300],[hit-4,430],[hit,430],[dur,640]]),jolt=t>=hit&&t<hit+26?Math.sin((t-hit)*1.2)*14*(1-(t-hit)/26):0,ring=t>=hit?clamp01((t-hit)/14):0;
  return <Stage cam={live(lerpCam(on(540,960,1.0,540,960),on(540,960,1.1,540,960),u(t,dur)),f,[[f-t+hit,18]],.6,4)} light="homeNight"><Layer depth={1}><SV>
   <path d="M-200 -100H1280V2100H-200Z" fill="#7A5A44" stroke="none"/>{[0,1,2,3,4,5,6].map(k=><path key={k} d={`M-200 ${200+k*270}H1280`} stroke="#6A4C38" strokeWidth={8}/>)}
   <path d="M-200 1700H1280V2100H-200Z" fill="#3A2C22" strokeWidth={8}/>
   <g transform={`translate(0 ${jolt})`}><circle cx={640} cy={980} r={150} fill="#D9C27A" strokeWidth={9}/><circle cx={640} cy={980} r={96} fill="none" stroke="#B49A52" strokeWidth={8}/><circle cx={640} cy={980} r={36} fill="#8A6A2E" strokeWidth={7}/></g>
   {ring>0&&[0,1,2].map(k=><circle key={k} cx={640} cy={980} r={170+ring*(70+k*45)} fill="none" stroke="#FFF2C8" strokeWidth={8} opacity={(1-ring)*(.9-.2*k)}/>)}
   <g style={{filter:'brightness(0) drop-shadow(0 0 6px rgba(120,170,255,.55))'}} transform={`translate(${hx} 960)`}><path d="M-420 -70H-60V70H-420Z" fill="#000"/><ellipse cx={20} cy={0} rx={110} ry={86} fill="#000"/>{[-62,-22,18,58].map(y=><ellipse key={y} cx={120} cy={y} rx={62} ry={19} fill="#000"/>)}</g>
  </SV></Layer></Stage>;}
 if(cut==='turn'){ // low angle over the counter edge: the clerk's hand pushes the unpaid bill away while the guest walks off toward the door
  const push=kf(t,[[0,0],[dur*.55,1]]),gw=guestO({x:600,y:1300,s:1.15,walk:{x0:640,v:-6,from:f-t,cycle:22,stance:.5,lift:18,arms:10}});
  return <Stage cam={live(lerpCam(on(540,1150,1.0,540,960),on(520,1150,1.04,540,960),u(t,dur)),f,[],.9,4)} light="homeNight">
   <Layer depth={.9}><Lobby f={f} sign={false} rack={false}/></Layer>
   <Layer depth={1}><Sil o={gw}/></Layer>
   <Layer depth={1.1}><SV><path d="M-200 1480H1280V2100H-200Z" fill="#7A5A44" strokeWidth={10}/><path d="M-200 1480H1280" stroke="#9A7A60" strokeWidth={14}/>
    <g transform={`translate(${760-330*push} 1640) rotate(${-6+8*push})`}>{DOC('숙박비 4만원',300)}</g>
    <g transform={`translate(${1010-330*push} 1700)`}><path d="M60 -50H520V60H60Z" fill="#3A3F4E" strokeWidth={8}/><path d="M-70 -62Q-70 -96 -20 -96H70Q120 -96 120 -50V50Q120 96 70 96H-20Q-70 96 -70 62Z" fill="#E8B996" strokeWidth={8}/>{[-48,-18,12,42].map(y=><path key={y} d={`M-70 ${y}H-120`} stroke="#111" strokeWidth={7}/>)}</g>
   </SV></Layer></Stage>;}
 if(cut==='tray'||cut==='bell'){ // inserts on the counter top
  const pull=kf(t,[[dur*.3,0],[dur*.7,1]]);
  return <Stage cam={live(lerpCam(on(540,960,1.0,540,960),on(600,1000,1.18,540,960),u(t,dur)),f,[],1.4,4)} light="homeNight"><Layer depth={1}><SV><path d="M-200 -100H1280V2100H-200Z" fill="#3A2C22" stroke="none"/><path d="M-200 900H1280V1500H-200Z" fill="#7A5A44" strokeWidth={10}/>
   {cut==='tray'?<g><g transform="translate(540 1100)"><rect x={-260} y={-90} width={520} height={180} rx={20} fill="#2A2E36" strokeWidth={8}/><text y={20} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={44} fill="#5A6070" stroke="none">비어 있는 계산대</text></g>
     <g transform={`translate(${300+60*pull} ${760}) rotate(-6)`}>{DOC('숙박비 4만원',210)}</g>
     <g style={{filter:'brightness(0)'}} transform={`translate(${880+400*pull} ${1180})`}><path d="M-60 -40Q-80 -100 0 -110Q70 -100 60 -40L120 200H-120Z" fill="#000"/></g></g>
   :<g><g transform={`translate(${560+14*Math.sin(t*1.3)} ${1080-40*Math.abs(Math.sin(t*.55))}) rotate(${12*Math.sin(t*1.1)})`}><path d="M-120 0A120 120 0 0 1 120 0Z" fill="#D9C27A" strokeWidth={8}/><circle cy={-128} r={20} fill="#D9C27A" strokeWidth={6}/><path d="M-150 0H150" strokeWidth={10}/></g>
     {(()=>{const hit=Math.max(0,Math.sin(t*.55)),sh=hit>.9?8*Math.sin(t*3):0;return <g transform={`translate(${sh} 0)`}>{hit>.85&&[0,1,2,3,4].map(k=><path key={k} d="M0 -150V-230" stroke="#FFF2C8" strokeWidth={10} transform={`translate(560 1080) rotate(${-60+30*k})`}/>)}</g>;})()}</g>}
  </SV></Layer></Stage>;}
 const rt=(c:Cam,r:number):Cam=>({...c,rot:r});
 const cams:Record<string,Cam>={lean:rt(lerpCam(on(600,1200,1.0,540,780),on(620,1190,1.08,540,770),u(t,dur)),8),ots2:lerpCam(on(800,1095,1.45,640,820),on(800,1095,1.55,640,810),u(t,dur)),
  turn:rt(lerpCam(on(600,1150,1.02,540,900),on(560,1150,1.0,540,900),u(t,dur)),4),glare:rt(lerpCam(on(800,1095,1.5,540,800),on(800,1095,1.7,540,790),u(t,dur)),-12)};
 const flick=1; // no full-frame flicker: gate flash_black_frames (q028s first build)
 return <Stage cam={live(cams[cut]??cams.lean,f,[],.8,3)} light="homeNight">
  <Layer depth={.9}><Lobby f={f} flick={flick} sign={false} rack={cut==='lean'||cut==='turn'}/></Layer>
  <Layer depth={1}>{cut!=='glare'&&cut!=='ots2'&&<Sil o={g}/>}<Actor2 {...c}/><Counter/></Layer>
  {cut==='ots2'&&<Layer depth={1.3}><SV><g opacity={.95}><circle cx={140} cy={760} r={180} fill="#05060A" stroke="none"/><path d="M-200 1000Q60 820 360 960V2100H-200Z" fill="#05060A" stroke="none"/></g></SV></Layer>}
  {flick<1&&<AbsoluteFill style={{background:'rgba(0,0,0,.45)'}}/>}
 </Stage>;
};

// ================= that night: a door closes; a bridge; ripples (nothing else is shown) =================
const NightSc:Sc=({t,dur,cut,f})=>{
 if(cut==='doorslam'){const shut=kf(t,[[2,0],[8,1]]),dark=kf(t,[[8,0],[16,.6]]);
  return <Stage cam={live(on(600+80*u(t,dur),960,1.15+.45*u(t,dur),540,960),f,[[f-t+8,26]],.8,5)} light="homeNight"><Layer depth={1}><SV>
   <path d="M-200 -100H1280V2100H-200Z" fill="#24202C" stroke="none"/><path d="M200 300L880 300L1280 -100H-200Z" fill="#2E2838" stroke="none"/><path d="M-200 2100L200 1500H880L1280 2100Z" fill="#1A1620" stroke="none"/>
   <rect x={420} y={240} width={240} height={30} rx={8} fill="#F4EEC8" opacity={.8} stroke="none"/><path d="M200 300V1500" strokeWidth={8}/><path d="M880 300V1500" strokeWidth={8}/>
   <path d="M610 560H840V1340H610Z" fill="#F2D79A" opacity={.9*(1-shut)} stroke="none"/><path d={`M610 560H${610+230*shut}V1340H610Z`} fill="#4A3A30" strokeWidth={7}/>
   <text x={725} y={530} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={34} fill="#C9B88A" stroke="none">객실</text></SV></Layer>
   <Layer depth={1.05}><Sil o={clerkO(f,{x:480,y:1395,s:.88,walk:{x0:330,v:9,from:f-t,to:f-t+Math.round(dur*.5),cycle:16,stance:.5,lift:16,arms:12}})}/></Layer>
   {shut>=1&&t<14&&<SpeedLines t={t-8} dur={6} center={[725,950]} inner={260} n={20} color="#FFF2C8" opacity={.6}/>}
   {dark>0&&<AbsoluteFill style={{background:'#000',opacity:dark}}/>}
   {t>=14&&(()=>{const w=clamp01((t-14)/Math.max(1,dur-14))*170-35;return <AbsoluteFill style={{background:`linear-gradient(100deg,transparent ${w}%,rgba(255,242,200,.22) ${w+12}%,transparent ${w+26}%)`}}/>;})()}</Stage>;}
 if(cut==='door'){const shut=kf(t,[[0,0],[dur*.6,1]]),dark=kf(t,[[dur*.55,0],[dur,.75]]),fl=Math.floor(f/2)%7===0?.5:1;
  return <Stage cam={live(lerpCam(on(540,1000,1.05,540,960),on(560,980,1.3,540,940),u(t,dur)),f,[],.6,5)} light="homeNight"><Layer depth={1}><SV>
   <path d="M-200 -100H1280V2100H-200Z" fill="#24202C" stroke="none"/><path d="M200 300L880 300L1280 -100H-200Z" fill="#2E2838" stroke="none"/><path d="M-200 2100L200 1500H880L1280 2100Z" fill="#1A1620" stroke="none"/>
   <rect x={420} y={240} width={240} height={30} rx={8} fill="#F4EEC8" opacity={.8*fl} stroke="none"/>
   <path d="M200 300V1500" strokeWidth={8}/><path d="M880 300V1500" strokeWidth={8}/>
   {[0,1].map(k=><g key={k}><path d={box(100-20*k,520+k*220,90,560-k*120)} fill="#3A3040" strokeWidth={6}/></g>)}
   <path d="M610 560H840V1340H610Z" fill="#F2D79A" opacity={.85*(1-shut)} stroke="none"/><path d={`M610 560H${610+230*shut}V1340H610Z`} fill="#4A3A30" strokeWidth={7}/>
   <text x={725} y={530} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={34} fill="#C9B88A" stroke="none">객실</text>
   <path d={`M560 1500Q${600-40*shut} 1100 ${650-60*shut} 900`} stroke="#000" strokeWidth={60} opacity={.35*(1-shut)} fill="none"/>
  </SV></Layer><Layer depth={1.05}><Sil o={clerkO(f,{x:480,y:1395,s:.88,walk:{x0:270,v:7,from:f-t,to:f-t+Math.round(dur*.55),cycle:16,stance:.5,lift:16,arms:12}})}/></Layer>{dark>0&&<AbsoluteFill style={{background:'#000',opacity:dark*.8}}/>}</Stage>;}
 if(cut==='bridge'){const s=u(t,dur);
  return <Stage cam={live(lerpCam(on(500,960,1.0,540,960),on(600,900,1.25,540,920),s),f,[],1.4,6)} light="nightStreet"><Layer depth={1}><SV>
   <path d="M-200 -100H1280V900H-200Z" fill="#0A1024" stroke="none"/>{Array.from({length:14}).map((_,k)=><rect key={k} x={-100+k*90} y={560+(k%3)*60} width={60} height={340-(k%3)*60} fill="#141C34" stroke="none"/>)}
   {Array.from({length:30}).map((_,k)=><rect key={'w'+k} x={-80+(k*37)%1200} y={600+(k*53)%260} width={10} height={10} fill="#F2D27A" opacity={.5} stroke="none"/>)}
   <path d="M-200 900H1280V2100H-200Z" fill="#0C1430" stroke="none"/>{Array.from({length:16}).map((_,k)=><path key={k} d={`M${-100+(k*83)%1300} ${980+(k*67)%800}h${60+k%3*30}`} stroke="#F2D27A" strokeWidth={4} opacity={.25+.2*Math.sin(f*.2+k)}/>)}
   <path d="M-200 1080H1280V1120H-200Z" fill="#1A1E2A" strokeWidth={6}/>{Array.from({length:14}).map((_,k)=><path key={k} d={`M${-160+k*100} 1080V980`} stroke="#1A1E2A" strokeWidth={10}/>)}<path d="M-200 980H1280" stroke="#1A1E2A" strokeWidth={12}/>
   <g transform={`translate(${kf(t,[[0,180],[dur*.7,640],[dur,640]])} ${1080+6*Math.abs(Math.sin(t*.45))*(t<dur*.7?1:0)})`}><circle cy={-250} r={42} fill="#000" stroke="none"/><path d="M-60 -200Q0 -220 60 -200L70 0H-70Z" fill="#000" stroke="none"/></g>
  </SV></Layer></Stage>;}
 // ripple
 const s=u(t,dur);
 return <Stage cam={live(on(540,960,1.0+.08*s,540,960),f,[],.5,7)} light="nightStreet"><Layer depth={1}><SV>
  <path d="M-200 -100H1280V2100H-200Z" fill="#081028" stroke="none"/>
  {Array.from({length:22}).map((_,k)=><path key={k} d={`M${-100+(k*61)%1300} ${200+(k*97)%1600}h${80+(k%4)*40}`} stroke="#F2D27A" strokeWidth={5} opacity={.2+.25*Math.sin(f*.25+k)}/>)}
  <circle cx={kf(t,[[0,60],[dur,980]])} cy={760} r={12} fill="#FFE9A8" stroke="none"/><path d={`M${kf(t,[[0,60],[dur,980]])-40} 790H${kf(t,[[0,60],[dur,980]])+40}`} stroke="#FFE9A8" strokeWidth={5} opacity={.5}/>
  {[0,1,2,3].map(k=>{const r=((t*5+k*70)%300);return <ellipse key={k} cx={540} cy={1000} rx={r*1.8} ry={r*.5} fill="none" stroke="#9FB8E8" strokeWidth={6} opacity={Math.max(0,1-r/300)}/>;})}
 </SV></Layer></Stage>;
};

// ================= police station: he walks in and turns himself in; cold close-up as his words are read =================
const StationSc:Sc=({T,t,dur,cut,f})=>{
 const t0=f-T,offer=kf(T,[[40,0],[52,1]]);
 const c=clerkO(f,{x:300,y:1620,s:1.05,light:'court',expr:'serious',eye:[16,2],lookAt:ff=>cut==='face'?.8*Math.sin((ff-t0)*.08):0,walk:{x0:270,v:1.2,from:t0,to:t0+40,cycle:20,stance:.5,lift:18,arms:12},
  pose:(r)=>{r.hands=[[-60+120*offer,-140-140*offer],[60+150*offer,-140-140*offer]];r.handProps=[hand(0,offer>.5?'fist':'relaxed'),hand(1,offer>.5?'fist':'relaxed')];r.head=-2;}});
 const cop:Actor2Opt={look:'cop',x:780,y:1620,s:1.05,expr:T<46?'normal':'shock',seed:6,light:'court',eye:[-16,0],springs:{props:null},sit:ff=>ff-t0<46?1:1-kf(ff-t0,[[46,0],[64,1]]),
  pose:(r)=>{r.hands=[[-90,-300],[90,-300]];}};
 const cams:Record<string,Cam>={enter:lerpCam(on(540,1150,1.0,540,960),on(560,1130,1.1,540,940),u(t,dur)),desk:lerpCam(on(560,1110,1.0,540,920),on(560,1100,1.04,540,915),u(t,dur)),face:lerpCam(on(xAt(c,f)-40,1075,1.45,460,760),on(xAt(c,f)+30,1075,1.8,480,735),u(t,dur)),cop:lerpCam(on(780,1130,1.7,600,760),on(780,1130,1.9,600,740),u(t,dur))};
 return <Stage cam={live(cams[cut]??cams.enter,f,[],.7,4)} light="court">
  <Layer depth={.9}><SV><path d="M-200 -100H1280V1200H-200Z" fill="#DDE4EA" stroke="none"/><path d="M-200 700H1280V1200H-200Z" fill="#B9C6D2" stroke="none"/>
   <g transform="translate(540 300)"><rect x={-230} y={-64} width={460} height={128} rx={12} fill="#1F3A5A" strokeWidth={7}/><text y={22} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={64} fill="#FFFFFF" stroke="none">경찰서 민원실</text></g>
   <path d="M-200 1200H1280V2100H-200Z" fill="#8A96A2" stroke="none"/><path d="M-200 1200H1280" strokeWidth={9}/></SV></Layer>
  <Layer depth={1}>{cut!=='face'&&<Actor2 {...cop}/>}<SV><path d="M560 1330H1100V1400H560Z" fill="#6A7A88" strokeWidth={8}/><path d="M580 1400H1080V1920H580Z" fill="#55626E" strokeWidth={8}/></SV>{cut!=='cop'&&<Actor2 {...c}/>}</Layer>
  {cut==='face'&&<Layer depth={1.3}><SV><g opacity={.95}><circle cx={1000} cy={720} r={190} fill="#0A1220" stroke="none"/><path d="M1280 980Q1000 800 720 940V2100H1280Z" fill="#0A1220" stroke="none"/></g></SV></Layer>}
 </Stage>;
};

// ================= courtroom (flash-forward on the hook; full on the ending) =================
const CourtSc=(flash:boolean):Sc=>({t,dur,cut,f})=>{
 const slam=Math.round(dur*.4),hitCut=cut==='gavel'||cut==='slam',dn=hitCut&&t>=slam?1:0,raise=hitCut?kf(t,[[0,0],[slam-4,1]]):0,up=cut==='pros'?kf(t,[[2,0],[12,1]]):0;
 const judge:Actor2Opt={look:'judge',x:540,y:1040,s:.78,expr:dn?'angry':'serious',seed:7,light:'court',eye:[-6,6],springs:{hands:null,props:null},
  pose:(r)=>{r.hands=cut==='judge'?[[-120,-330],[120,-330]]:[[-78,-200],[150,-240-260*raise*(1-dn)+40*dn]];r.handProps=cut==='judge'?[hand(0,'grip',DOC('판결문',110)),hand(1,'relaxed')]:[hand(0,'relaxed'),hand(1,'grip',GAVEL,dn?-80:-20+30*raise)];r.head=cut==='judge'?4*Math.sin(t*.3):0;}};
 const pros:Actor2Opt={look:'suit',x:840,y:1560,s:.95,expr:'angry',seed:4,light:'court',eye:[-16,0],springs:{props:null},pose:(r)=>{r.hands=[[-78-60*up,-118-260*up],[78,-118]];r.handProps=[hand(0,'grip',DOC('사형 구형',130)),hand(1,'relaxed')];}};
if(cut==='hands'||cut==='gallery'){
  const p=u(t,dur);
  if(cut==='hands'){const pulse=Math.sin(t*.35)*3,tr=14*Math.sin(t*.9),grip=.5+.5*Math.sin(t*.45);
   const hand=(x:number,d:number)=><g transform={`translate(${x+tr*d} ${960+6*pulse})`}><path d={`M${-d*40} 260Q${-d*60} 120 ${-d*30} 40H${d*160}Q${d*190} 80 ${d*170} 150V260Z`} fill="#3A3F4E" strokeWidth={8}/><path d={`M${-d*60} 40Q${-d*70} -40 0 -50H${d*170}Q${d*230} -40 ${d*230} 20Q${d*230} 70 ${d*170} 80H0Z`} fill="#E8B996" strokeWidth={8}/>{[0,1,2,3].map(k=><path key={k} d={`M${d*(20+k*46)} -48V${50+8*grip}`} stroke={INK} strokeWidth={7}/>)}</g>;
   return <Stage cam={live(lerpCam(on(420,1000,1.0,540,960),on(660,1000,1.25,540,950),p),f,[],.9,4)} light="court"><Layer depth={1}><SV><path d="M-200 -100H1280V2100H-200Z" fill="#3A2C22" stroke="none"/><path d="M-200 1000H1280V1160H-200Z" fill="#8A6A4E" strokeWidth={10}/><path d="M-200 1160H1280V2100H-200Z" fill="#5A4030" strokeWidth={8}/>{hand(300,1)}{hand(780,-1)}</SV></Layer></Stage>;}
  const bob=(k:number)=>22*Math.sin(t*.5+k*1.7),bow=kf(t,[[dur*.3,0],[dur*.8,1]]);
  const person=(x:number,y:number,k:number,sc:number,bowed:boolean)=><g key={k} transform={`translate(${x} ${y+bob(k)}) scale(${sc})`} style={{filter:'brightness(0) drop-shadow(0 0 5px rgba(120,170,255,.5))'}}><path d="M-90 0Q-90 -110 0 -120Q90 -110 90 0V120H-90Z" fill="#000" stroke="none"/><g transform={`translate(0 -150) rotate(${bowed?22*bow:0} 0 70)`}><circle r={62} fill="#000" stroke="none"/></g></g>;
  return <Stage cam={live(lerpCam(on(380,1000,1.05,540,960),on(700,980,1.3,540,950),p),f,[],.8,3)} light="court"><Layer depth={1}><SV>
   <path d="M-200 -100H1280V1000H-200Z" fill="#D7CCB3" stroke="none"/><path d="M-200 1000H1280V2100H-200Z" fill="#A98B6A" stroke="none"/>{[300,560,820].map(x=><path key={x} d={`M${x} -100V1000`} stroke="#EDE2C9" strokeWidth={50}/>)}
   <path d="M-200 1020H1280V1100H-200Z" fill="#8A6A4E" strokeWidth={8}/><path d="M-200 1560H1280V1650H-200Z" fill="#7A5A44" strokeWidth={8}/>
   {[200,620,1040].map((x,k)=>person(x,1100,k,1.3,k===1))}{[420,900].map((x,k)=>person(x,1620,k+4,1.9,k===0))}
   <path d="M-200 1700H1280V2100H-200Z" fill="#3A2C22" strokeWidth={8}/><path d="M-200 1700H1280" stroke="#8A6A4E" strokeWidth={16}/>
  </SV></Layer></Stage>;}
  const isDock=cut==='dock'||cut==='dock2';
 const def=clerkO(f,{x:300,y:1600,s:1.0,light:'court',expr:'serious',eye:[10,2],pose:(r)=>{r.hands=[[-60,-150+(isDock?8*Math.sin(t*.2):0)],[60,-150]];r.head=-3+(isDock?3*Math.sin(t*.18):0);}});
 if(cut==='confirm'||cut==='paper'){const cardBg=flash?'#1F2733':cut==='paper'?'#8A6A4E':'#B9C0CC',cardAt:[number,number,number,number]=flash?[420,820,8,1.0]:cut==='paper'?[690,760,-7,.9]:[540,880,0,1.25];const st=kf(t,[[dur*.25,0],[dur*.45,1]]),lbl=cut==='confirm'?'대법원 판결':'자수 감경',stamp=cut==='confirm'?'확정':'불인정';
  return <Stage cam={live(lerpCam(on(540,960,1.0,540,960),on(560,920,1.15,540,960),u(t,dur)),f,[[f-t+Math.round(dur*.45),12]],1.4,8)} light="court"><Layer depth={1}><SV><path d="M-200 -100H1280V2100H-200Z" fill={cardBg} stroke="none"/>
   <g transform={`translate(${cardAt[0]} ${cardAt[1]}) rotate(${cardAt[2]}) scale(${cardAt[3]})`}>{DOC(lbl,380)}
    {st>.99&&<g data-fitgroup="" transform="translate(60 150) rotate(-12)"><rect data-fitbox="" x={-150} y={-62} width={300} height={124} rx={12} fill="none" stroke={RED} strokeWidth={12}/><FitText text={stamp} y={30} boxW={260} max={90} min={56} fill={RED}/></g>}</g>
   {st<.99&&<g transform={`translate(600 ${560-220*(1-st)})`}><rect x={-60} y={-200} width={120} height={160} rx={16} fill="#6A3E1E" strokeWidth={7}/><rect x={-110} y={-44} width={220} height={50} rx={8} fill={RED} strokeWidth={7}/></g>}</SV></Layer></Stage>;}
 const cams:Record<string,Cam>={gavel:lerpCam(on(600,760,1.42,560,990),on(600,760,1.5,560,985),u(t,dur)),slam:on(600,760,1.6,560,800),judge:lerpCam(on(540,640,1.7,540,720),on(560,600,2.3,540,700),u(t,dur)),
  dock:flash?lerpCam(on(520,1030,1.0,540,900),on(500,1030,1.08,540,895),u(t,dur)):lerpCam(on(300,1081,1.4,440,760),on(300,1081,1.58,440,750),u(t,dur)),dock2:{...lerpCam(on(330,1081,1.2,460,810),on(340,1081,1.28,460,800),u(t,dur)),rot:-7},pros:lerpCam(on(560,1150,1.0,540,960),on(560,1120,1.04,540,940),u(t,dur))};
 const showFloor=cut==='pros'||isDock;
 const txt=hitCut&&t>=slam?1+.25*Math.exp(-(t-slam)/3):0;
 return <AbsoluteFill><Stage cam={live(cams[cut]??cams.pros,f,hitCut?[[f-t+slam,22]]:[],.8,3)} light="court">
  <Layer depth={.3}><CourtOut/></Layer><Layer depth={.86}><CourtWall/><CourtWallClean/></Layer>
  <Layer depth={.88}>{(cut!=='dock')&&<Actor2 {...judge}/>}<CourtDais/><DaisPlateClean/></Layer><Layer depth={.92}><Motes box={[150,200,700,900]} n={16}/></Layer>
  {showFloor&&<Layer depth={1}>{!isDock&&<Actor2 {...pros}/>}<SV><path d="M700 1380H1000V1440H700Z" fill="#8A6A4E" strokeWidth={7}/><path d="M80 1440H420V1500H80Z" fill="#8A6A4E" strokeWidth={7}/></SV><Actor2 {...def}/></Layer>}
  {cut==='dock'&&<Layer depth={1.3}><SV><g opacity={.95}><circle cx={1000} cy={700} r={190} fill="#2A2E3A" stroke="none"/><path d="M1280 980Q1000 800 720 940V2100H1280Z" fill="#2A2E3A" stroke="none"/></g></SV></Layer>}
  {hitCut&&t>=slam&&t<slam+6&&<SpeedLines t={t-slam} dur={6} center={[660,780]} inner={260} n={22} color="#FFFFFF" opacity={.7}/>}
 </Stage>
  {cut==='dock2'&&<AbsoluteFill style={{background:'rgba(20,30,64,.4)'}}/>}
 {cut==='pros'&&up>.9&&<Cap y={240} s={100} c={PAPER}>검찰 사형 구형</Cap>}
 </AbsoluteFill>;
};

// background signs that the camera would cut at a frame edge, and the 재판장 desk plate that lands in the subtitle band, are painted over with the wall/desk colours
const CourtWallClean:React.FC=()=><SV><path d="M410 464H670V546H410Z" fill="#B48C62" stroke="none"/>{[466,540,614].map(x=><path key={x} d={`M${x} 464V546`} stroke="#9C7651" strokeWidth={6}/>)}<path d="M835 780H975V945H835Z" fill="#D7CCB3" stroke="none"/></SV>;
const DaisPlateClean:React.FC=()=><SV><path d="M456 912H624V966H456Z" fill="#8A6040" stroke="none"/><path d="M540 910V966" stroke="#6E4A31" strokeWidth={8}/></SV>;
const SCENES:Record<string,Sc>={counter:CounterSc,flash:CourtSc(true),counter2:Counter2Sc,night:NightSc,station:StationSc,court:CourtSc(false)};
export const Q028sShot:React.FC<{p:StoryShot;t:number;dur?:number}>=({p,t,dur=60})=>{const f=useCurrentFrame(),T=t<0?0:f-p.from,Sc=SCENES[p.scene];if(!Sc)throw new Error('q028s story: unknown scene '+p.scene);
 const lp=t<0?-t:0;
 return <AbsoluteFill style={{overflow:'hidden'}}><AbsoluteFill style={lp?{transform:`rotate(${-.22*lp}deg) scale(${1+.01*lp})`,transformOrigin:'50% 50%'}:undefined}><Sc T={T} t={Math.max(0,t)} dur={dur} cut={p.cut} f={f}/></AbsoluteFill></AbsoluteFill>;};
