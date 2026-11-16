// usage: node fx/render.cjs still <XSHEET|IMPACT> <kind|-> <frame> <out.png>
//        node fx/render.cjs video IMPACT - 0 <out.mp4>
// Own bundle dir (FX_BUNDLE or the OS tmpdir), so it never collides with ../render.cjs or art/render.cjs.
const path=require('node:path'),fs=require('node:fs'),os=require('node:os');
const W=path.resolve(__dirname,'../../..'),root=path.join(W,'production/compositor');
const req=require('node:module').createRequire(path.join(root,'package.json'));
req('./src/v4/offline.cjs');
const {bundle}=req('@remotion/bundler'),{selectComposition,renderStill,renderMedia}=req('@remotion/renderer');
(async()=>{
 const [mode,id,kind,frame,out]=process.argv.slice(2);fs.mkdirSync(path.dirname(out),{recursive:true});
 const serveUrl=await bundle({entryPoint:path.join(__dirname,'entryN.tsx'),outDir:process.env.FX_BUNDLE||path.join(os.tmpdir(),'bc-fxn-bundle'),publicDir:path.join(__dirname,'../public'),webpackOverride:c=>({...c,cache:false,resolve:{...c.resolve,modules:[path.join(root,'node_modules'),'node_modules']}})});
 const o={serveUrl,browserExecutable:path.join(root,'src/v4spike/chromium.sh'),logLevel:'error',inputProps:kind==='-'?{}:{kind}};const comp=await selectComposition({...o,id});
 if(mode==='still'){await renderStill({...o,composition:comp,frame:Number(frame),output:out,imageFormat:'png'});console.log('still',id,kind,frame);}
 else{await renderMedia({...o,composition:comp,outputLocation:out,codec:'h264',crf:16,pixelFormat:'yuv420p',colorSpace:'bt709',muted:true,concurrency:4});console.log('video',id,comp.durationInFrames);}
})().catch(e=>{console.error(String(e).slice(0,3000));process.exit(1)});
