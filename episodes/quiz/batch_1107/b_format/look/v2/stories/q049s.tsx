// q049s story reenactment (2026-11-15): 창원 유흥주점 '원샷하면 500만' 내기 사건, told in time order.
// Facts on screen only from the spec (S1 로이슈, S2 인사이트, S3 위키트리, S4 뉴시스, S5 뉴스1): staff birthday party, two owners
// propose "양주 1병 반을 원샷으로 마시면 현금 500만 원", she drinks about 700 ml in 1 minute and collapses, the owners do not look
// after her properly, she is left alone until about 6 a.m., she dies of acute alcohol poisoning (0.485%), the court's sentence.
// The victim never shows a face: she is a black silhouette (or a drawn silhouette on the floor). Exaggeration goes only to the
// owners' attitude (leaning in, slapping cash, cheering). The death is never played for effect: a dim room, light fading.
// A scene keeps one set and one blocking; t = frames into the cut, dur = cut length; props follow the cut order (not a clock).
import React from 'react';
import {AbsoluteFill,useCurrentFrame} from 'remotion';
import {RED,INK,kf,clamp01,FitText} from '../../../Kit';
import {hand} from '../../BActing';
import {Stage,Layer,SpeedLines,type Cam} from '../../BLook';
import {CourtOut,CourtWall,CourtDais} from '../../Sets';
import {Actor2,POSE,type Actor2Opt} from '../Actor2';
import {Motes} from '../Look2';
import {SV,on,lerpCam,live,GAVEL,type StoryShot} from './q034';

type Sc=React.FC<{t:number;dur:number;cut:string;f:number}>;
const rt=(c:Cam,r:number):Cam=>({...c,rot:r});
const u=(t:number,dur:number)=>clamp01(t/Math.max(1,dur));
const idxOf=(order:string[],cut:string)=>order.indexOf(cut);
// the victim: a black silhouette with a cold rim (no face, no likeness)
const Sil:React.FC<{o:Actor2Opt;sink?:number}>=({o,sink=0})=><AbsoluteFill style={{clipPath:'inset(0px 0px 280px 0px)'}}><AbsoluteFill style={{filter:'brightness(0) drop-shadow(0 0 6px rgba(120,170,255,.55))',transform:`translateY(${sink}px)`}}><Actor2 {...o}/></AbsoluteFill></AbsoluteFill>;

// ---------- props ----------
const GLASSN=<g stroke={INK} strokeWidth={5}><path d="M-30 -70L30 -70L22 22H-22Z" fill="#EFE6D2" opacity={.85}/><path d="M-25 -36L25 -36L20 16H-20Z" fill="#C98A2E"/></g>;
const CASHN=<g stroke={INK} strokeWidth={5}><rect x={-62} y={-30} width={124} height={64} rx={5} fill="#D9E3B4"/><rect x={-12} y={-30} width={24} height={64} fill="#E7B64A"/><path d="M-62 -4H62" stroke="#9AAA70" strokeWidth={3}/></g>;
const JACKET=<g stroke={INK} strokeWidth={5}><path d="M-50 -10Q-60 70 -40 150L40 150Q60 70 50 -10Q0 -40 -50 -10Z" fill="#3A4660"/><path d="M0 -20V150" stroke={INK}/></g>;
const BAGN=<g stroke={INK} strokeWidth={5}><path d="M-46 0H46V70H-46Z" fill="#6A4A3A"/><path d="M-26 0Q0 -42 26 0" fill="none"/></g>;

const Bottle:React.FC<{x:number;y?:number;level?:number;lie?:number}>=({x,y=1420,level=1,lie=0})=><g transform={`translate(${x} ${y}) rotate(${lie})`} stroke={INK} strokeWidth={7}>
 <path d="M-34 0V-170Q-34 -200 -14 -230V-290H14V-230Q34 -200 34 -170V0Z" fill="#9A6A2E"/><path d={`M-30 -4V${-4-166*level}H30V-4Z`} fill="#C98A2E" stroke="none" opacity={.9}/>
 <rect x={-26} y={-150} width={52} height={74} rx={6} fill="#F2EAD2" strokeWidth={5}/><rect x={-16} y={-300} width={32} height={14} fill="#2A2A2A" strokeWidth={4}/></g>;
const Glass:React.FC<{x:number;y?:number;fill?:number}>=({x,y=1420,fill=1})=><g transform={`translate(${x} ${y})`} stroke={INK} strokeWidth={6}>
 <path d="M-34 -96L34 -96L26 0H-26Z" fill="#EFE6D2" opacity={.85}/><path d={`M-28 ${-8-70*fill}H28L24 -6H-24Z`} fill="#C98A2E"/></g>;
const CashStack:React.FC<{x:number;y?:number}>=({x,y=1420})=><g transform={`translate(${x} ${y})`} stroke={INK} strokeWidth={5}>{[0,1,2,3].map(k=><g key={k} transform={`translate(${k*6} ${-k*22})`}><rect x={-70} y={-30} width={140} height={34} rx={4} fill="#D9E3B4"/><rect x={-14} y={-30} width={28} height={34} fill="#E7B64A"/></g>)}</g>;
const Cake:React.FC<{x:number;f:number;y?:number;lit?:boolean}>=({x,f,y=1420,lit=true})=><g transform={`translate(${x} ${y})`} stroke={INK} strokeWidth={6}>
 <ellipse cy={6} rx={120} ry={22} fill="#E8E0D0"/><path d="M-96 0V-70H96V0Z" fill="#F4C8D6"/><path d="M-96 -70Q0 -108 96 -70" fill="#FFF3F6"/>
 {[-48,0,48].map((k,i)=><g key={k} transform={`translate(${k} -84)`}><rect x={-6} y={-44} width={12} height={44} fill="#7FB8E8" strokeWidth={4}/>{lit&&<path d={`M0 -52Q${8+2*Math.sin(f*.4+i)} -66 0 -80Q${-8-2*Math.sin(f*.5+i)} -66 0 -52Z`} fill="#FFC83A" strokeWidth={3}/>}</g>)}</g>;
const Stopwatch:React.FC<{x:number;y:number;f:number}>=({x,y,f})=><g transform={`translate(${x} ${y})`} stroke={INK} strokeWidth={6}><rect x={-12} y={-92} width={24} height={20} fill="#B8BCC4"/><circle r={70} fill="#F4F2EA"/>
 <path d={`M0 0L${60*Math.sin(f*.18)} ${-60*Math.cos(f*.18)}`} stroke="#C8372D" strokeWidth={7}/>{[0,1,2,3].map(k=><path key={k} d={`M0 -66V-52`} transform={`rotate(${k*90})`} strokeWidth={4}/>)}</g>;
const Hand:React.FC<{x:number;y:number;rot?:number;sleeve?:string;grab?:boolean}>=({x,y,rot=0,sleeve='#4A5668',grab})=><g transform={`translate(${x} ${y}) rotate(${rot})`} stroke={INK} strokeWidth={6}>
 <path d="M-50 -10H-300V90H-50Z" fill={sleeve}/><path d={`M-50 -6Q-50 -40 -10 -40H${grab?40:60}Q${grab?70:90} -40 ${grab?70:90} -6V30Q${grab?70:90} 56 ${grab?40:60} 56H-10Q-50 56 -50 30Z`} fill="#E8B996"/></g>;

// ---------- sets ----------
const Room:React.FC<{f:number;dawn?:number;door?:number;banner?:boolean}>=({f,dawn=0,door,banner=true})=>{
 const sky=dawn<.5?`rgb(${16+Math.round(dawn*2*40)},${24+Math.round(dawn*2*30)},${46+Math.round(dawn*2*30)})`:`rgb(${56+Math.round((dawn-.5)*2*170)},${54+Math.round((dawn-.5)*2*110)},${76+Math.round((dawn-.5)*2*60)})`;
 return <SV>
 <path d="M-900 -700H2000V1300H-900Z" fill="#3A2848" stroke="none"/>{Array.from({length:9}).map((_,k)=><path key={k} d={`M${-100+k*160} 0V1300`} stroke="#43304F" strokeWidth={14}/>)}
 <g transform="translate(150 420)"><rect x={-110} y={-130} width={220} height={260} fill={sky} strokeWidth={9}/><path d="M0 -130V130M-110 0H110" strokeWidth={7}/></g>
 {banner&&<g><path d="M60 250Q540 360 1020 250" fill="none" stroke="#E7B64A" strokeWidth={6}/><g transform="translate(540 330) rotate(-1)"><rect x={-250} y={-46} width={500} height={92} rx={10} fill="#F4C8D6" strokeWidth={7}/><text y={22} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={58} fill="#7A2848" stroke="none">생일 축하</text></g></g>}
 {[0,1,2].map(k=><g key={k} transform={`translate(${820+k*80} ${520+k*30})`}><ellipse rx={50} ry={62} fill={['#E8573D','#4DA3E8','#E7B64A'][k]} strokeWidth={6}/><path d="M0 62Q-8 130 6 190" fill="none" strokeWidth={4}/></g>)}
 <path d="M-900 1300H2000V3000H-900Z" fill="#2A2030" stroke="none"/><path d="M-900 1300H2000" strokeWidth={9}/>
 {door!==undefined&&<g><path d="M920 380H1180V1300H920Z" fill="#F2D79A" opacity={.85*(1-door)} stroke="none"/><path d={`M920 380H${920+260*door}V1300H920Z`} fill="#4A3A30" strokeWidth={7}/><path d="M920 380H1180V1300" fill="none" strokeWidth={8}/></g>}
</SV>;};
// dawn clock (about 6 a.m.): hour hand down, minute hand up
const Clock6:React.FC<{x:number;y:number}>=({x,y})=><g transform={`translate(${x} ${y})`} stroke={INK} strokeWidth={7}><circle r={80} fill="#F4F2EA"/><path d="M0 0V-62" strokeWidth={6}/><path d="M0 0V44" strokeWidth={9}/>{[0,1,2,3].map(k=><path key={k} d="M0 -76V-62" transform={`rotate(${k*90})`} strokeWidth={4}/>)}</g>;
const Table:React.FC<{children?:React.ReactNode}>=({children})=><SV><path d="M30 1420H1050V1488H30Z" fill="#8A5A3E" strokeWidth={8}/><path d="M64 1488H1016V1640H64Z" fill="#6A4430" strokeWidth={8}/>{children}</SV>;
// a drawn silhouette lying on the floor (head left); the breath is a slow rise and fall; no face, no detail
const Lying:React.FC<{x:number;y:number;breath?:number;k?:number}>=({x,y,breath=0,k=1})=><g transform={`translate(${x} ${y}) scale(${k})`} fill="#05060A" stroke="#6E8FD8" strokeWidth={4} style={{filter:'drop-shadow(0 0 8px rgba(110,150,230,.45))'}}>
 <circle cx={-250} cy={-36} r={48}/><path d={`M-200 -60Q-60 ${-110-10*breath} 120 -70L150 20Q-60 34 -200 28Z`}/><path d="M130 -60L330 -34L350 22L130 22Z"/><path d="M-150 -20Q-120 40 -60 40" fill="none" strokeWidth={26} stroke="#05060A"/></g>;
const Shadow:React.FC<{x:number;y:number;w?:number}>=({x,y,w=520})=><ellipse cx={x} cy={y} rx={w/2} ry={26} fill="#000" opacity={.4} stroke="none"/>;

// ---------- the cast ----------
const ownerA=(o:Partial<Actor2Opt>):Actor2Opt=>({look:'hoodie',x:305,y:1540,s:1.0,expr:'smug',seed:3,light:'homeNight',cast:false,eye:[16,0],springs:{props:null},breath:1.4,...o});
const ownerB=(o:Partial<Actor2Opt>):Actor2Opt=>({look:'suit',x:810,y:1540,s:1.0,expr:'smug',seed:6,light:'homeNight',cast:false,eye:[-16,0],springs:{props:null},breath:1.4,...o});
const staffO=(o:Partial<Actor2Opt>):Actor2Opt=>({look:'B',x:560,y:1540,s:1.0,expr:'normal',seed:9,light:'homeNight',cast:false,eye:[0,4],springs:{props:null},...o});
const clap=(f:number,k=1)=>Math.abs(Math.sin(f*.42*k));

// ================= 1. the party: the bet =================
const PARTY=['cake','lean','slap','bottle','ots','cash','cheer','point'];
const PartySc:Sc=({t,dur,cut,f})=>{
 const i=idxOf(PARTY,cut),p=u(t,dur),t0=f-t;
 const cashDown=i>PARTY.indexOf('slap')||(cut==='slap'&&p>.55),bottleOn=i>=PARTY.indexOf('bottle');
 const slapP=cut==='slap'?p:i>2?1:0,lean=cut==='cake'?0:cut==='lean'?kf(p,[[0,0],[.7,1]]):1;
 const A=ownerA({expr:cut==='cheer'||cut==='point'?'talk':'smug',
  pose:(r,ff)=>{const c=clap(ff);
   if(cut==='cake'){r.hands=[[-18-18*c,-390],[18+18*c,-390]];r.handProps=[hand(0,'open'),hand(1,'open')];return;}
   POSE.lean(r,lean*.9,1);
   if(cut==='slap'){const s=ff-t0,up=kf(s,[[0,0],[dur*.45,1]]),dn=s>=dur*.55?1:0;r.hands=[[-70,-330],dn?[150,-165]:[110+30*up,-330-250*up]];r.handProps=[hand(0,'fist'),hand(1,'grip',cashDown?undefined:CASHN,0)];return;}
   if(cut==='point'){r.hands=[[-70,-330],[250,-350]];r.handProps=[hand(0,'fist'),hand(1,'point')];POSE.point(r,.9,1);return;}
   if(cut==='ots'){POSE.point(r,.8,1);return;}
   if(cut==='cheer'){const b=Math.abs(Math.sin(ff*.4));r.hands=[[-100,-470-140*b],[100,-430-100*b]];r.handProps=[hand(0,'fist'),hand(1,'fist')];return;}
   r.hands=[[-60,-330],[120,-330]];},
  take:cut==='slap'?[{at:t0+Math.round(dur*.55),from:'smug',amt:.4}]:undefined});
 const B=ownerB({expr:cut==='cheer'||cut==='point'?'talk':'smug',
  pose:(r,ff)=>{const c=clap(ff,1.1);
   if(cut==='cake'){r.hands=[[-18-18*c,-390],[18+18*c,-390]];r.handProps=[hand(0,'open'),hand(1,'open')];return;}
   POSE.lean(r,lean*.9,-1);
   if(cut==='bottle'){r.hands=[[-130,-200-20*Math.sin(t*.3)],[60,-300]];r.handProps=[hand(0,'fist'),hand(1,'relaxed')];return;}
   if(cut==='ots'){POSE.point(r,.8,-1);return;}
   if(cut==='point'){const s=ff-t0,sl=s%16<5?1:0;r.hands=[[-70,-330-60*sl*0],[100,-330+0*sl]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.hands[0]=[-90,-340-120*(sl?1:0)];return;}
   if(cut==='cheer'){const b=Math.abs(Math.sin(ff*.4+1));r.hands=[[-100,-430-100*b],[100,-470-140*b]];r.handProps=[hand(0,'fist'),hand(1,'fist')];return;}
   r.hands=[[-120,-330],[60,-330]];}});
 const G=staffO({eye:cut==='cake'?[0,4]:[8,4],pose:(r,ff)=>{r.hands=cut==='point'?[[-40,-300],[70,-336-20*u(ff-t0,dur)]]:[[-58,-118],[58,-118]];if(cut==='point')r.handProps=[hand(0,'relaxed'),hand(1,'open')];r.head+=cut==='cake'?0:-4;}});
 const camOf=():Cam=>{const m:Record<string,Cam>={cake:lerpCam(on(560,1040,1.0,540,880),on(560,1040,1.06,540,870),p),lean:rt(lerpCam(on(560,1060,1.1,540,890),on(560,1060,1.16,540,880),p),4),slap:p<.55?lerpCam(on(330,1060,1.3,470,980),on(350,1060,1.45,480,980),p/.55):on(350,1060,1.5,480,980),bottle:lerpCam(on(780,1060,1.4,640,760),on(740,1060,1.3,620,760),p),ots:lerpCam(on(560,1040,1.02,540,780),on(560,1040,1.1,540,770),p),cheer:rt(lerpCam(on(560,1100,1.0,540,720),on(560,1100,1.04,540,710),p),-5),point:lerpCam(on(620,1040,.9,540,820),on(600,1040,.95,540,810),p)};return m[cut]??on(560,1040,1,540,770);};
 if(cut==='cash'){ // insert: hands on the table; cash slapped down, bottle and glass slid toward her
  const slam=kf(p,[[0,0],[.35,1],[1,1]]),push=kf(p,[[.3,0],[.9,1]]);
  return <Stage cam={live(lerpCam(on(560,1220,1.1,540,900),on(560,1180,1.3,540,880),p),f,[[t0+Math.round(dur*.35),14]],1,2)} light="homeNight"><Layer depth={1}><SV>
   <path d="M-900 -700H2000V3000H-900Z" fill="#3A2848" stroke="none"/><path d="M-900 1000H2000V3000H-900Z" fill="#8A5A3E" strokeWidth={9}/></SV>
   <SV><Bottle x={800} y={1300}/><Glass x={620+push*60} y={1340}/><g transform={`translate(0 ${-(1-slam)*220})`}><CashStack x={420} y={1330}/></g>
   <Hand x={480} y={1180-(1-slam)*260} grab sleeve="#5A6A7A"/><Hand x={1030-push*80} y={1260} rot={180} sleeve="#2A3040"/></SV>
   {slam>.95&&p<.5&&<SpeedLines t={Math.round((p-.35)*dur)} dur={8} center={[430,1250]} inner={140} n={16} color="#FFFFFF" opacity={.6}/>}</Layer></Stage>;}
 return <Stage cam={live(camOf(),f,cut==='slap'?[[t0+Math.round(dur*.55),22]]:[],.8,2)} light="homeNight">
  <Layer depth={.9}><Room f={f} banner={!(cut==='cake'||cut==='lean'||cut==='slap')}/></Layer>
  <Layer depth={1}>{cut!=='ots'?<Sil o={G}/>:null}<Actor2 {...A}/><Actor2 {...B}/></Layer>
  <Layer depth={1.02}><Table><Cake x={430} f={f}/>{cashDown&&<CashStack x={560}/>}{bottleOn&&<Bottle x={cut==='bottle'?kf(p,[[0,830],[.6,700]]):700}/>}{bottleOn&&<Glass x={cut==='bottle'?kf(p,[[.3,640],[.8,600]]):600}/>}</Table></Layer>
  {cut==='ots'&&<Layer depth={1.3}><SV><g opacity={.97}><circle cx={20} cy={1000} r={120} fill="#05060A" stroke="none"/><path d="M-200 1200Q0 1050 230 1130V2100H-200Z" fill="#05060A" stroke="none"/></g></SV></Layer>}
  {cut==='slap'&&p>.55&&p<.7&&<SpeedLines t={Math.round((p-.55)*dur)} dur={6} center={[470,1260]} inner={200} n={18} color="#FFFFFF" opacity={.7}/>}
 </Stage>;
};
// the staff member is drawn standing in the middle of the owners; in the OTS and the cheer close-up she is a silhouette

// ================= 2. the drink: one minute, then the fall =================
const DRINK=['count','gulp','faces','fall','floor'];
const DrinkSc:Sc=({t,dur,cut,f})=>{
 const i=idxOf(DRINK,cut),p=u(t,dur),t0=f-t;
 const level=cut==='count'?1:cut==='gulp'?kf(p,[[0,1],[1,.55]]):cut==='faces'?kf(p,[[0,.55],[1,.15]]):.05,glassLvl=cut==='count'?1:cut==='gulp'?kf(p,[[0,1],[.9,.1]]):cut==='faces'?kf(p,[[0,.1],[1,0]]):0;
 const shock=cut==='fall'&&p>.3;
 const A=ownerA({expr:shock?'shock':'talk',pose:(r,ff)=>{
   if(shock){POSE.recoil(r,kf(ff-t0,[[dur*.3,0],[dur*.3+8,1]]),-1);return;}
   const b=Math.abs(Math.sin(ff*.4));r.hands=[[-100,-470-140*b],[100,-430-100*b]];r.handProps=[hand(0,'fist'),hand(1,'fist')];}});
 const B=ownerB({expr:shock?'shock':'talk',pose:(r,ff)=>{
   if(shock){POSE.recoil(r,kf(ff-t0,[[dur*.3+3,0],[dur*.3+11,1]]),1);return;}
   const b=Math.abs(Math.sin(ff*.4+1));r.hands=[[-100,-430-100*b],[100,-470-140*b]];r.handProps=[hand(0,'fist'),hand(1,'fist')];}});
 const drinkUp=cut==='count'?kf(p,[[0,0],[.6,.5]]):cut==='gulp'||cut==='faces'?1:0;
 const wob=cut==='fall'?kf(p,[[0,0],[.3,1]]):0,down=cut==='fall'?kf(p,[[.28,0],[.8,1]]):0;
 const G=staffO({sit:ff=>cut==='fall'?kf(ff-t0,[[dur*.3,0],[dur*.75,1]]):0,
  pose:(r,ff)=>{const s=ff-t0;
   if(cut==='fall'){const sw=Math.sin(s*.5)*wob;r.hip[0]+=14*sw;r.torso+=7*sw-8*down;r.head+=-10*down+5*sw;r.hands=[[-58,-118],[58,-118]];r.handProps=[hand(0,'relaxed'),hand(1,'relaxed')];return;}
   const tip=cut==='count'?drinkUp*.6:1;r.torso+=-14*tip;r.head+=-18*tip*(cut==='count'?.4:1);r.hands=[[-58,-118],[60+20*tip,-330-290*tip]];r.handProps=[hand(0,'relaxed'),hand(1,'grip',GLASSN,-10-50*tip)];}});
 const camOf=():Cam=>{const m:Record<string,Cam>={count:lerpCam(on(560,1040,1.0,540,780),on(560,1040,1.06,540,770),p),gulp:rt(lerpCam(on(560,1080,1.02,540,770),on(560,1060,1.1,540,750),p),4),faces:lerpCam(on(305,1040,1.5,540,800),on(330,1040,1.6,540,790),p),fall:rt(lerpCam(on(520,1100,.99,540,800),on(520,1120,1.0,540,800),p),2)};return m[cut]??lerpCam(on(560,1100,.98,540,800),on(560,1120,1.0,540,800),p);};
 if(cut==='floor'){ // insert at floor level: she lies at the foot of the table, the owners' legs stand frozen behind
  return <Stage cam={live(lerpCam(on(400,1730,1.7,540,800),on(330,1730,1.9,540,800),p),f,[],.7,3)} light="homeNight"><Layer depth={1}><SV>
   <path d="M-900 -700H2000V3000H-900Z" fill="#3A2848" stroke="none"/><path d="M-900 1100H2000V3000H-900Z" fill="#2A2030" stroke="none"/><path d="M-900 1100H2000" strokeWidth={9}/>
   <g opacity={.9}><path d={`M${230-30*p} 1100V1560M${350-30*p} 1100V1560`} stroke="#0E0A14" strokeWidth={70}/><path d={`M${740+30*p} 1100V1560M${860+30*p} 1100V1560`} stroke="#0E0A14" strokeWidth={70}/></g>
   <path d="M64 1100H1016V1170H64Z" fill="#6A4430" strokeWidth={8}/>
   <Shadow x={560} y={1760}/><Lying x={470} y={1730} breath={Math.sin(f*.18)}/><g transform={`translate(${860+10*kf(p,[[0,0],[1,1]])} 1790) rotate(${kf(p,[[0,0],[.5,50],[1,70]])})`}><Glass x={0} y={0} fill={0}/></g>
  </SV></Layer></Stage>;}
 return <AbsoluteFill><Stage cam={live(camOf(),f,cut==='fall'?[[t0+Math.round(dur*.3),12]]:[],.8,2)} light="homeNight">
  <Layer depth={.9}><Room f={f}/><SV><Stopwatch x={150} y={880} f={f}/></SV></Layer>
  <Layer depth={1}><Sil o={G} sink={cut==="fall"?down*60:0}/><Actor2 {...A}/><Actor2 {...B}/></Layer>
  <Layer depth={1.02}><Table><Cake x={330} f={f}/><CashStack x={560}/><Bottle x={700} level={level}/><Glass x={600} fill={glassLvl}/></Table></Layer>
 </Stage><AbsoluteFill style={{background:cut==='gulp'?'rgba(235,120,40,.42)':cut==='faces'?'rgba(190,40,70,.36)':'transparent'}}/></AbsoluteFill>;
};

// ================= 3. the floor: nobody kneels =================
const FLOOR=['sit','turn','still'];
const FloorSc:Sc=({t,dur,cut,f})=>{
 const p=u(t,dur),t0=f-t;
 const A=ownerA({x:330,expr:'serious',eye:[40,6],sit:()=>1,seat:100,pose:(r,ff)=>{const s=ff-t0;
   if(cut==='turn'){const w=kf(s,[[0,0],[10,1]]);r.hands=[[-70,-330],[110+80*w,-330-80*w]];r.handProps=[hand(0,'fist'),hand(1,'open')];r.head+=4*Math.sin(s*.3);return;}
   r.hands=[[-150,-520],[150,-520]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.torso+=-6;}});
 const B=ownerB({x:790,expr:'serious',eye:[-40,4],pose:(r,ff)=>{const s=ff-t0;r.hands=[[-100,-300],[100,-300]];r.handProps=[hand(0,'fist'),hand(1,'fist')];
   POSE.armsCrossed(r,1);r.hands[1]=[110+60*Math.max(0,Math.sin(s*.25)),-330-60*Math.max(0,Math.sin(s*.25))];r.torso+=3*Math.sin(s*.15);r.head+=cut==='turn'?-6+3*Math.sin(s*.2):-3;r.hip[0]+=cut==='turn'?8*kf(s,[[0,0],[12,1]]):0;}});
 const camOf=():Cam=>{const m:Record<string,Cam>={sit:rt(lerpCam(on(560,1250,1.02,540,760),on(560,1250,1.08,540,750),p),-6),turn:lerpCam(on(790,1040,1.5,540,790),on(770,1040,1.6,540,780),p)};return m[cut]??on(560,1560,1,540,820);};
 if(cut==='still'){
  return <Stage cam={live(rt(lerpCam(on(700,1500,.8,540,760),on(620,1500,.9,540,760),p),-12),f,[],.7,3)} light="homeNight"><Layer depth={1}><SV>
   <path d="M-900 -700H2000V3000H-900Z" fill="#3A2848" stroke="none"/><path d="M-900 1100H2000V3000H-900Z" fill="#2A2030" stroke="none"/><path d="M-900 1100H2000" strokeWidth={9}/>
   <path d="M64 1100H1016V1170H64Z" fill="#6A4430" strokeWidth={8}/>
   <path d="M300 1100V1540M420 1100V1540" stroke="#0E0A14" strokeWidth={70}/><path d={`M${700+700*kf(p,[[.1,0],[1,1]])} 1100V1540M${820+700*kf(p,[[.1,0],[1,1]])} 1100V1540`} stroke="#0E0A14" strokeWidth={70}/>
   <Shadow x={560} y={1760}/><Lying x={470} y={1730} breath={Math.sin(f*.14)}/></SV></Layer></Stage>;}
 return <Stage cam={live(camOf(),f,[],.8,2)} light="homeNight">
  <Layer depth={.9}><Room f={f}/></Layer>
  <Layer depth={1}><Actor2 {...A}/><Actor2 {...B}/></Layer>
  <Layer depth={1.02}><Table><Cake x={330} f={0} lit={false}/><Bottle x={700} level={.05}/><Glass x={600} fill={0}/></Table></Layer>
  {cut==='sit'&&<Layer depth={1.04}><SV><Shadow x={560} y={1770}/><Lying x={470} y={1740} breath={Math.sin(f*.18)} k={.9}/></SV></Layer>}
 </Stage>;
};

// ================= 4. about 6 a.m.: they leave her alone; the room goes quiet =================
const LEAVE=['coat','door','alone','dim','dawn','dark'];
const LeaveSc:Sc=({t,dur,cut,f})=>{
 const i=idxOf(LEAVE,cut),p=u(t,dur),t0=f-t;
 const dawn=kf(i+p,[[0,.1],[3,.3],[4,.7],[5,.7]]),fade=cut==='dark'?kf(p,[[0,0],[1,.85]]):0;
 const gone=i>=2;
 if(cut==='coat'||cut==='door'){
  const walkOn=cut==='door';
  const A=ownerA({expr:'normal',eye:[30,2],x:345,
   walk:walkOn?{x0:345,v:16,from:t0,cycle:20,stance:.5,lift:18,arms:12}:undefined,
   pose:(r,ff)=>{if(walkOn)return;const s=ff-t0,up=kf(s,[[0,0],[dur*.6,1]]);r.hands=[[-90,-330-120*up],[90,-330-120*up]];r.handProps=[hand(0,'grip',JACKET,0),hand(1,'grip',JACKET,0)];r.torso+=-4*up;}});
  const B=ownerB({expr:'normal',eye:[30,2],x:790,
   walk:walkOn?{x0:790,v:15,from:t0+2,cycle:20,stance:.5,lift:18,arms:12}:undefined,
   pose:(r,ff)=>{if(walkOn)return;const s=ff-t0,up=kf(s,[[4,0],[dur*.6,1]]);r.hands=[[-100,-330-120*up],[70,-300-80*up]];r.handProps=[hand(0,'grip',BAGN,0),hand(1,'relaxed')];r.torso+=3*Math.sin(s*.2);}});
  const cm=cut==='coat'?rt(lerpCam(on(550,1250,1.08,540,780),on(550,1250,1.12,540,770),p),3):lerpCam(on(620,1250,1.1,540,760),on(820,1250,1.14,540,750),p);
  return <AbsoluteFill><Stage cam={live(cm,f,[],.8,2)} light="homeNight">
   <Layer depth={.9}><Room f={f} dawn={dawn} door={cut==='door'?0:undefined} banner/><SV><Clock6 x={540} y={560}/></SV></Layer>
   <Layer depth={1}><Actor2 {...A}/><Actor2 {...B}/></Layer>
   <Layer depth={1.02}><Table><Cake x={330} f={0} lit={false}/><Bottle x={700} level={.05}/></Table></Layer>
   <Layer depth={1.04}><SV><Shadow x={560} y={1770}/><Lying x={470} y={1740} breath={Math.sin(f*.18)} k={.9}/></SV></Layer>
  </Stage><AbsoluteFill style={{background:cut==='coat'?'rgba(255,150,70,.2)':'rgba(255,215,150,.3)'}}/></AbsoluteFill>;}
 // alone, dim, dawn, dark: nobody is in the room but her; she lies still, the light changes, her breathing slows and stops
 const breath=cut==='alone'?Math.sin(f*.14):cut==='dim'?kf(p,[[0,1],[1,.3]])*Math.sin(f*.08):cut==='dawn'?kf(p,[[0,.2],[.5,0]])*Math.sin(f*.05):0;
 const cm=cut==='alone'?rt(lerpCam(on(470,1740,1.35,540,800),on(520,1740,1.45,540,800),p),-6):cut==='dim'?lerpCam(on(250,1700,2.0,540,780),on(560,1700,1.2,540,780),p):cut==='dawn'?lerpCam(on(330,700,1.0,540,700),on(420,1100,.95,540,800),p):lerpCam(on(560,1500,.8,540,800),on(330,1700,1.6,540,780),p);
 const showClock=cut==='dawn';
 return <AbsoluteFill><Stage cam={live(cm,f,[],.6,3)} light="nightStreet">
  <Layer depth={.9}><Room f={f} dawn={cut==='dawn'?.8:cut==='alone'?.2:cut==='dim'?.35:.3} door={cut==='alone'?kf(p,[[0,.4],[.5,1]]):1} banner={false}/>{showClock&&<SV><Clock6 x={540} y={560}/></SV>}</Layer>
  <Layer depth={1}><SV><path d="M64 1100H1016V1170H64Z" fill="#4A3020" strokeWidth={8} opacity={.0}/></SV></Layer>
  <Layer depth={1.02}><Table><Cake x={330} f={0} lit={false}/></Table></Layer>
  <Layer depth={1.04}><SV><Shadow x={560} y={1770}/><Lying x={470} y={1740} breath={breath} k={.9}/></SV></Layer>
  <Layer depth={1.1}><Motes box={[0,500,1080,1500]} n={60}/></Layer>
  {fade>0&&<AbsoluteFill style={{background:'#000',opacity:fade}}/>}
 </Stage><AbsoluteFill style={{background:cut==='alone'?'rgba(0,0,10,.3)':'transparent'}}/></AbsoluteFill>;
};

// ================= 5. the court: the sentence (closing line only) =================
const CourtSc:Sc=({t,dur,cut,f})=>{
 const p=u(t,dur),t0=f-t,slam=Math.round(dur*.45),hit=cut==='gavel',dn=hit&&t>=slam?1:0,raise=hit?kf(t,[[0,0],[slam-4,1]]):0;
 const judge:Actor2Opt={look:'judge',x:540,y:1040,s:.78,expr:dn?'angry':'serious',seed:7,light:'court',eye:[-6,6],springs:{hands:null,props:null},
  pose:(r)=>{r.hands=[[-78,-200],[150,-240-260*raise*(1-dn)+40*dn]];r.handProps=[hand(0,'relaxed'),hand(1,'grip',GAVEL,dn?-80:-20+30*raise)];}};
 const defA:Actor2Opt={look:'hoodie',x:355,y:1640,s:1.0,expr:'serious',seed:3,light:'court',eye:[10,8],springs:{props:null},breath:1.3,
  pose:(r,ff)=>{const s=ff-t0;r.hands=[[-60,-150],[60,-150]];const bow=kf(s,[[0,0],[dur*.9,1]]);r.head+=-4-18*bow+2*Math.sin(s*.2);r.torso+=-2-7*bow;r.hands=[[-30,-190],[30,-190]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.hip[0]+=3*Math.sin(s*.1);}};
 const defB:Actor2Opt={look:'suit',x:720,y:1640,s:1.0,expr:'serious',seed:6,light:'court',eye:[-10,8],springs:{props:null},breath:1.3,
  pose:(r,ff)=>{const s=ff-t0;r.hands=[[-60,-150],[60,-150]];const bow=kf(s,[[4,0],[dur*.95,1]]);r.head+=-4-18*bow+2*Math.sin(s*.17+1);r.torso+=-2-7*bow;r.hands=[[-30,-190],[30,-190]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.hip[0]+=4*Math.sin(s*.12);}};
 const cams:Record<string,Cam>={gavel:lerpCam(on(600,760,1.42,560,990),on(600,760,1.5,560,985),p),dock:rt(lerpCam(on(520,1230,.93,540,900),on(520,1220,.98,540,890),p),-5),stamp:lerpCam(on(730,1130,1.5,540,800),on(730,1130,1.6,540,790),p)};
 const st=cut==='stamp'?kf(p,[[.2,0],[.45,1]]):0;
 return <AbsoluteFill><Stage cam={live(cams[cut]??cams.dock,f,hit?[[t0+slam,22]]:[],.8,3)} light="court">
  <Layer depth={.3}><CourtOut/></Layer><Layer depth={.86}><CourtWall/></Layer>
  <Layer depth={.88}><Actor2 {...judge}/><CourtDais/></Layer><Layer depth={.92}><Motes box={[150,200,700,900]} n={14}/></Layer>
  {cut!=='gavel'&&<Layer depth={1}><Actor2 {...defA}/><Actor2 {...defB}/><SV><path d="M120 1450H820V1510H120Z" fill="#8A6A4E" strokeWidth={7}/></SV></Layer>}
  {hit&&t>=slam&&t<slam+6&&<SpeedLines t={t-slam} dur={6} center={[660,780]} inner={260} n={22} color="#FFFFFF" opacity={.7}/>}
 </Stage>
 {st>.99&&<div style={{position:'absolute',left:660,top:470,width:300,height:130,transform:'rotate(-10deg)'}}><svg width={300} height={130} viewBox="0 0 300 130"><g data-fitgroup=""><g transform="translate(150 65)"><rect data-fitbox="" x={-144} y={-59} width={288} height={118} rx={12} fill="rgba(255,255,255,.88)" stroke={RED} strokeWidth={10}/><FitText text="확정" y={30} boxW={250} max={86} min={56} fill={RED}/></g></g></svg></div>}
 </AbsoluteFill>;
};

const SCENES:Record<string,Sc>={party:PartySc,drink:DrinkSc,floor:FloorSc,leave:LeaveSc,court:CourtSc};
export const Q049sShot:React.FC<{p:StoryShot;t:number;dur?:number}>=({p,t,dur=60})=>{const f=useCurrentFrame(),Sc=SCENES[p.scene];if(!Sc)throw new Error('q049s story: unknown scene '+p.scene);
 return <AbsoluteFill style={{overflow:'hidden'}}><Sc t={Math.max(0,t)} dur={dur} cut={p.cut} f={f}/></AbsoluteFill>;};
