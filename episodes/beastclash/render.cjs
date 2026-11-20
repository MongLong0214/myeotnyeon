// usage: node render.cjs sheet <kind,...> | <id> stills <f1,f2,...> | <id> video | <id> cover
const path=require('node:path'),fs=require('node:fs');
const W=path.resolve(__dirname,'../..'),root=path.join(W,'production/compositor');
const req=require('node:module').createRequire(path.join(root,'package.json'));
req('./src/v4/offline.cjs');
const {bundle}=req('@remotion/bundler'),{selectComposition,renderStill,renderMedia}=req('@remotion/renderer');
(async()=>{
 const [q,mode,list]=process.argv.slice(2),SUF=process.env.SUF||'';
 const serveUrl=await bundle({entryPoint:path.join(__dirname,'entry.tsx'),outDir:path.join(__dirname,'bundle'),publicDir:path.join(__dirname,'public'),webpackOverride:config=>({...config,cache:false,resolve:{...config.resolve,modules:[path.join(root,'node_modules'),'node_modules']}})});
 const base={serveUrl,browserExecutable:path.join(root,'src/v4spike/chromium.sh'),logLevel:'error'};
 if(q==='sheet'){const out=path.join(__dirname,'stills/model');fs.mkdirSync(out,{recursive:true});for(const kind of mode.split(',')){const o={...base,inputProps:{kind}};const comp=await selectComposition({...o,id:'SHEET'});await renderStill({...o,composition:comp,frame:Number(list||0),output:path.join(out,kind+'.png'),imageFormat:'png'});}console.log('SHEET',mode);return;}
 if(q==='boxcal'){const out=path.join(__dirname,'stills/boxcal');fs.mkdirSync(out,{recursive:true});for(const kind of mode.split(',')){const o={...base,inputProps:{kind}};const comp=await selectComposition({...o,id:'BOXCAL'});for(let fr=0;fr<10;fr++)await renderStill({...o,composition:comp,frame:fr,output:path.join(out,`${kind}_${fr}.png`),imageFormat:'png'});}console.log('BOXCAL',mode);return;}   // engine v3 framing calibration (Sheet.tsx BoxCal)
 const p=path.join(W,'upload/pkg',q+'_B'),c=JSON.parse(fs.readFileSync(process.env.CASE||path.join(p,'case.json')));   // CASE=<file>: render another case (engine A/B proofs) without touching the package
 const opts={...base,inputProps:{c}};
 if(mode==='cover'){const o={...base,inputProps:{c,cover:true}};const comp=await selectComposition({...o,id:'COVER'});await renderStill({...o,composition:comp,frame:0,output:path.join(p,`cover${SUF}.jpg`),imageFormat:'jpeg',jpegQuality:93});console.log('COVER');return;}
 // render-time DOM boxes for the gates, measured in the SAME pass as the video (mode video) so words, heads and animals are the engine that drew it
 const hookBoxes=(out)=>{const seek=req('./node_modules/@remotion/renderer/dist/seek-to-frame.js'),orig=seek.seekToFrame;
  seek.seekToFrame=async o=>{await orig(o);if(o.composition!=='VIDEO')return;out[o.frame]=await o.page.evaluate(()=>{const R=e=>{const b=e.getBoundingClientRect();return [b.left,b.top,b.right,b.bottom].map(Math.round);};
   const h={};for(const e of document.querySelectorAll('[data-head]'))h[e.getAttribute('data-head')]=R(e);
   // subject boxes: union of the painted shapes of each [data-subject] animal, from the rendered transform (camera, dutch roll, silhouette filter);
   // shapes under a mask / clip-path / defs and full-screen washes are not the animal
   const P=g=>{let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;const eff=el=>{let o=1;for(let n=el;n&&n!==g.parentNode;n=n.parentElement)o*=+getComputedStyle(n).opacity;return o;};   // effective opacity: faded parents and smear/ghost copies (.16-.26) are not the animal
    for(const ch of g.querySelectorAll('path,circle,ellipse,rect,polygon,polyline')){if(ch.closest('defs,clipPath,mask,filter,title,[data-fx]')||ch.hasAttribute('mask')||ch.hasAttribute('clip-path'))continue;const st=getComputedStyle(ch);if(st.display==='none'||st.visibility==='hidden'||(st.fill==='none'&&st.stroke==='none'))continue;if(eff(ch)<.5)continue;const b=ch.getBoundingClientRect();if(b.width<1||b.height<1||b.width>1500)continue;if((b.width>700||b.height>1100)&&ch.closest('[mask],[clip-path]'))continue;   // a big shape under a mask / clip-path parent is a sheen or shade wash laid over the body, not its outline
      x0=Math.min(x0,b.left);y0=Math.min(y0,b.top);x1=Math.max(x1,b.right);y1=Math.max(y1,b.bottom);}
    x0=Math.max(0,x0);y0=Math.max(0,y0);x1=Math.min(1080,x1);y1=Math.min(1920,y1);   // the mask only sees what is on screen
    return x1>x0&&y1>y0?[x0,y0,x1,y1].map(Math.round):null;};
   const sj={};for(const e of document.querySelectorAll('[data-subject]')){const b=P(e);if(b)sj[e.getAttribute('data-subject')]=b;}
   const U=es=>{let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(const e of es){const b=e.getBoundingClientRect();x0=Math.min(x0,b.left);y0=Math.min(y0,b.top);x1=Math.max(x1,b.right);y1=Math.max(y1,b.bottom);}return [x0,y0,x1,y1].map(Math.round);};   // glyph extent: the word's own div is 1080 wide
   const w=Array.from(document.querySelectorAll('[data-word]')).map(e=>U(Array.from(e.querySelectorAll('span'))).concat([e.getAttribute('data-word')]));
   const k=Array.from(document.querySelectorAll('[data-card]')).map(e=>R(e)),cm=document.querySelector('[data-cam]');return {h,w,k,s:sj,z:cm?Number(cm.getAttribute('data-cam')):null};});};};   // z: the camera zoom (camera_rate)
 const composition=await selectComposition({...opts,id:'VIDEO'});
 // boxes: render-time DOM boxes for the gates (head_overlap, impact_text_over_subject). Same hook the quiz render.cjs uses: after every seek, read the
 // browser's own bounding boxes ([data-head] = head disk per animal, [data-word] = impact word), canvas px 1080x1920, camera transforms included.
 // The video it renders (1/16 of the pixels) is thrown away; the result is <pkg>/boxes.json {frame: {h:{a:[x0,y0,x1,y1],b:[..]}, w:[[x0,y0,x1,y1,text]]}}
 // boxstills <f1,f2,...>: the same boxes for a few frames only (checks the measurement without a 5-minute pass) -> <pkg>/boxes_stills.json
 if(mode==='boxstills'){const out={};hookBoxes(out);for(const frame of list.split(',').map(Number))await renderStill({...opts,composition,frame,output:path.join(require('node:os').tmpdir(),`bs_${q}_${frame}.png`),imageFormat:'png'});fs.writeFileSync(path.join(p,'boxes_stills.json'),JSON.stringify(out));console.log('BOXSTILLS',list);return;}
 if(mode==='boxes'){const out={};hookBoxes(out);
  const o={...base,inputProps:{c:{...c,boxes:true}}},comp=await selectComposition({...o,id:'VIDEO'});
  await renderMedia({...o,composition:comp,outputLocation:path.join(require('node:os').tmpdir(),`boxes_${q}.mp4`),codec:'h264',crf:40,pixelFormat:'yuv420p',scale:.25,muted:true,concurrency:Number(process.env.CONC||2)});
  fs.writeFileSync(path.join(p,'boxes.json'),JSON.stringify({_meta:{pass:'boxes'},...out}));console.log('BOXES',q,Object.keys(out).length);return;}
 if(mode==='dry'){const db={};hookBoxes(db);const comp=await selectComposition({...opts,id:'VIDEO'});await renderMedia({...opts,composition:comp,outputLocation:path.join(__dirname,'stills','dry_'+q+'.mp4'),codec:'h264',crf:18,pixelFormat:'yuv420p',scale:Number(process.env.DRY_SCALE||.25),muted:true,concurrency:Number(process.env.CONC||4)});fs.writeFileSync(path.join(__dirname,'stills','dry_boxes_'+q+'.json'),JSON.stringify({_meta:{pass:'dry'},...db}));console.log('DRY',q);return;}   // pre-render checks: the real video at low resolution
 if(mode==='mask'){const o={...base,inputProps:{c:{...c,mask:true}}};const comp=await selectComposition({...o,id:'VIDEO'});await renderMedia({...o,composition:comp,outputLocation:path.join(p,'mask.mp4'),codec:'h264',crf:12,pixelFormat:'yuv420p',scale:.25,muted:true,concurrency:Number(process.env.CONC||4)});console.log('MASK',q);return;}   // engine v3 gates: animals as solid red (a) / blue (b) on black
 if(mode==='stills'){const out=path.join(__dirname,'stills',q);fs.mkdirSync(out,{recursive:true});for(const frame of list.split(',').map(Number))await renderStill({...opts,composition,frame,output:path.join(out,`f${String(frame).padStart(4,'0')}.png`),imageFormat:'png'});console.log('STILLS',list);return;}
 const vb={};hookBoxes(vb);
 const RS=Number(process.env.BC_RENDER_SCALE||1);
 await renderMedia({...opts,composition,outputLocation:path.join(p,`video_muted${SUF}.mp4`),codec:'h264',crf:RS<1?20:16,scale:RS,...(RS<1?{x264Preset:'veryfast'}:{}),pixelFormat:'yuv420p',colorSpace:'bt709',muted:true,concurrency:Number(process.env.CONC||4),onProgress:x=>{if(x.renderedFrames%150===0||x.progress===1)console.log(q,x.renderedFrames);}});
 if(RS<1){const vm=path.join(p,`video_muted${SUF}.mp4`),tmp=vm+'.up.mp4';require('node:child_process').execFileSync('ffmpeg',['-v','error','-y','-i',vm,'-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',tmp]);fs.renameSync(tmp,vm);}   // draft: back to 1080x1920 so the pixel gates keep their geometry
 fs.writeFileSync(path.join(p,`boxes${SUF}.json`),JSON.stringify({_meta:{pass:'video',frames:composition.durationInFrames},...vb}));   // boxes.json: measured by the pass that rendered video_muted.mp4
 console.log('DONE',q,composition.durationInFrames);
})().catch(e=>{console.error(String(e).slice(0,2000));process.exit(1)});
