// usage: node render.cjs <qid> stills <f1,f2,...> | video | cover
const path=require('node:path'),fs=require('node:fs');
const W=path.resolve(__dirname,'../../../..'),root=path.join(W,'production/compositor');
const req=require('node:module').createRequire(path.join(root,'package.json'));
req('./src/v4/offline.cjs');
const {bundle}=req('@remotion/bundler'),{selectComposition,renderStill,renderMedia}=req('@remotion/renderer');
(async()=>{
 const [q,mode,list]=process.argv.slice(2),p=path.join(W,'upload/pkg',q+'_B'),c=JSON.parse(fs.readFileSync(path.join(p,'case.json')));
 // B3 prop cards must never render empty: fail the render before it starts
 const empty=[];for(const u of c.utterances||[])for(const sh of u.shots||[]){
  if(sh.s==='calendar'&&!String(sh.year||'').trim())empty.push(u.id+':calendar.year');
  if(['paper','stamp','bubble'].includes(sh.s)&&!(sh.lines||[]).some(l=>String(l).trim()))empty.push(u.id+':'+sh.s+'.lines');
  if(sh.s==='stamp'&&!String(sh.stamp||'').trim())empty.push(u.id+':stamp.stamp');
  if(sh.s==='tally'&&(!String(sh.label||'').trim()||!((sh.n??5)>=1)))empty.push(u.id+':tally.label/n');
  if(sh.s==='phone'&&!(sh.msgs||[]).some(l=>String(l).trim()))empty.push(u.id+':phone.msgs');}
 if(empty.length){console.error('EMPTY CARD TEXT',empty.join(' '));process.exit(2);}
 // a line that names its actor ("actor": look id) may only show that character in react/cell shots,
 // unless the shot is marked "other":true (e.g. a victim's reaction on a line that names the victim)
 const wrong=[];for(const u of c.utterances||[])if(u.actor)for(const sh of u.shots||[])
  if(['react','cell'].includes(sh.s)&&sh.look&&sh.look!==u.actor&&!sh.other)wrong.push(`${u.id}:${sh.s}=${sh.look}≠${u.actor}`);
 if(c.b3&&(c.utterances||[]).some(u=>(u.shots||[]).some(sh=>['react','cell'].includes(sh.s))&&!u.actor&&!['opinion','choices','options','answer'].includes(u.mode)))
  wrong.push('lines with react/cell shots must declare "actor": '+c.utterances.filter(u=>(u.shots||[]).some(sh=>['react','cell'].includes(sh.s))&&!u.actor&&!['opinion','choices','options','answer'].includes(u.mode)).map(u=>u.id).join(','));
 if(wrong.length){console.error('ACTOR MISMATCH',wrong.join(' '));process.exit(3);}
 const serveUrl=await bundle({entryPoint:path.join(__dirname,'entry.tsx'),outDir:path.join(__dirname,process.env.B3_BUNDLE||'bundle'),publicDir:path.join(__dirname,'public'),webpackOverride:config=>({...config,cache:false,resolve:{...config.resolve,modules:[path.join(root,'node_modules'),'node_modules']}})});
 const opts={serveUrl,browserExecutable:path.join(root,'src/v4spike/chromium.sh'),inputProps:{c},logLevel:'error'};
 if(mode==='cover'){const comp=await selectComposition({...opts,id:'COVER',inputProps:{c,cover:true}});await renderStill({...opts,inputProps:{c,cover:true},composition:comp,frame:0,output:path.join(p,'cover.jpg'),imageFormat:'jpeg',jpegQuality:93});console.log('COVER');return;}
 const seek=req('./node_modules/@remotion/renderer/dist/seek-to-frame.js'),orig=seek.seekToFrame,hands={};
 seek.seekToFrame=async o=>{await orig(o);if(o.composition!=='VIDEO')return;hands[o.frame]=await o.page.evaluate(()=>{const c=document.querySelector('[data-owner-canvas]').getBoundingClientRect();return Array.from(document.querySelectorAll('[data-hand]')).map(el=>{const b=el.getBoundingClientRect();return [Math.round(b.x-c.x),Math.round(b.y-c.y),Math.round(b.width),Math.round(b.height),el.getAttribute('data-hand')];}).filter(h=>h[2]>2&&h[3]>2&&h[0]<1080&&h[1]<1920&&h[0]+h[2]>0&&h[1]+h[3]>0);});};
 const composition=await selectComposition({...opts,id:'VIDEO'});
 if(mode==='stills'){const out=path.join(__dirname,'stills',q);fs.mkdirSync(out,{recursive:true});for(const frame of list.split(',').map(Number))await renderStill({...opts,composition,frame,output:path.join(out,`f${String(frame).padStart(4,'0')}.png`),imageFormat:'png'});console.log('STILLS',list);return;}
 await renderMedia({...opts,composition,outputLocation:path.join(p,'video_muted.mp4'),codec:'h264',crf:16,pixelFormat:'yuv420p',colorSpace:'bt709',muted:true,concurrency:4,onProgress:x=>{if(x.renderedFrames%150===0||x.progress===1)console.log(q,x.renderedFrames);}});
 fs.writeFileSync(path.join(p,'hand_boxes.json'),JSON.stringify(hands));
 console.log('DONE',q,composition.durationInFrames);
})().catch(e=>{console.error(e);process.exit(1)});
