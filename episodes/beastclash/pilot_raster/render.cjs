// usage: node pilot_raster/render.cjs still <ID> <out.png> [propsJSON] [frame]
//        node pilot_raster/render.cjs video <ID> <out.mp4> [propsJSON]
//        node pilot_raster/render.cjs frames <ID> <outdir> [propsJSON] [from-to]   (PNG per frame, prints ms/frame)
// Assets are read from pilot_raster/public/rp (built by split.py, gitignored). Own bundle dir, never collides with the film.
const path=require('node:path'),fs=require('node:fs');
const W=path.resolve(__dirname,'../../..'),root=path.join(W,'production/compositor');
const req=require('node:module').createRequire(path.join(root,'package.json'));
req('./src/v4/offline.cjs');
const {bundle}=req('@remotion/bundler'),{selectComposition,renderStill,renderMedia,renderFrames}=req('@remotion/renderer');
(async()=>{
 const [mode,id,out,props,rng]=process.argv.slice(2);
 const serveUrl=await bundle({entryPoint:path.join(__dirname,'entry.tsx'),outDir:path.join(require('node:os').tmpdir(),'bc-raster-bundle'),publicDir:path.join(__dirname,'public'),webpackOverride:c=>({...c,cache:false,resolve:{...c.resolve,modules:[path.join(root,'node_modules'),'node_modules']}})});
 const base={serveUrl,browserExecutable:path.join(root,'src/v4spike/chromium.sh'),logLevel:'error',chromiumOptions:{gl:'swiftshader'},inputProps:props?JSON.parse(props):{}};
 const comp=await selectComposition({...base,id});
 const t0=Date.now();
 if(mode==='still'){await renderStill({...base,composition:comp,frame:Number(rng||0),output:out,imageFormat:'png'});}
 else if(mode==='video'){await renderMedia({...base,composition:comp,codec:'h264',outputLocation:out,concurrency:1,crf:18});}
 else{fs.mkdirSync(out,{recursive:true});const [a,b]=(rng||`0-${comp.durationInFrames-1}`).split('-').map(Number);
  await renderFrames({...base,composition:{...comp},frameRange:[a,b],outputDir:out,imageFormat:'png',concurrency:1,onStart:()=>{},onFrameUpdate:()=>{}});
  console.log(`frames ${a}-${b}: ${((Date.now()-t0)/(b-a+1)).toFixed(0)} ms/frame (incl. browser start)`);}
 console.log(mode,id,out,`${Date.now()-t0} ms`);
})().catch(e=>{console.error(String(e.stack||e).slice(0,3000));process.exit(1)});
